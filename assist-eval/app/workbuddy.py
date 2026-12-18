"""WorkBuddy product OAuth + cloud task adapter (single administrator account).

No model API substitutes, implicit approvals, creation retries or synthetic scores.
"""
from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import io
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import zipfile
from pathlib import Path
from urllib.parse import urlencode, urlsplit, unquote

import httpx
from cryptography.fernet import Fernet
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field

from . import config, services
from .db import connect, json_dumps, now_iso

API = "https://www.workbuddy.cn/openapi/v2"
SCOPES = "user.task.invokable user.task.readable"
PILOT = ("DOC-03", "XLS-02", "MTG-02")
ACTIVE = ("queued", "submitting", "connecting", "running", "awaiting_permission", "collecting")
router = APIRouter(prefix="/api/integrations/workbuddy")
_lock = threading.RLock()
_worker = None
_http_factory = httpx.AsyncClient  # Explicit transport seam for contract tests.

SCHEMA = """
CREATE TABLE IF NOT EXISTS wb_vault (id TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS wb_states (state TEXT PRIMARY KEY, browser TEXT NOT NULL, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS wb_jobs (
  id TEXT PRIMARY KEY REFERENCES runs(id), request_key TEXT UNIQUE NOT NULL,
  status TEXT NOT NULL, remote_id TEXT, remote_status TEXT,
  stop_reason TEXT, usage TEXT, error TEXT, permission TEXT, decision TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
"""

@contextlib.contextmanager
def database():
    c = connect()
    try:
        yield c
    finally:
        c.close()

def initialize():
    with database() as c:
        c.executescript(SCHEMA)

def cipher():
    path = config.VAR_DIR / "workbuddy.key"
    with _lock:
        if not path.exists():
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(Fernet.generate_key())
        return Fernet(path.read_bytes())

def vault_get(key):
    with database() as c:
        row = c.execute("SELECT value FROM wb_vault WHERE id=?", (key,)).fetchone()
    return json.loads(cipher().decrypt(row[0].encode())) if row else {}

def vault_put(key, value):
    encoded = cipher().encrypt(json_dumps(value).encode()).decode()
    with database() as c:
        c.execute("INSERT OR REPLACE INTO wb_vault VALUES (?,?)", (key, encoded))
        c.commit()

def redirect_uri():
    return os.environ.get("WORKBUDDY_REDIRECT_URI", "https://lifeyoume.icu/assist-eval/api/integrations/workbuddy/callback")

def origin(url):
    p = urlsplit(url)
    return f"{p.scheme}://{p.netloc}"

def check_origin(request: Request):
    # Edge supplies admin authentication; enforce browser same-origin here too.
    supplied = request.headers.get("origin")
    if supplied and supplied != origin(redirect_uri()):
        raise HTTPException(403, "请求来源不匹配")

def busy():
    with database() as c:
        return bool(c.execute("SELECT 1 FROM wb_jobs WHERE status IN (?,?,?,?,?,?) LIMIT 1", ACTIVE).fetchone())

class Setup(BaseModel):
    client_id: str = Field(min_length=1, max_length=200)
    client_secret: str = Field(min_length=1, max_length=2000)

@router.get("/status")
def status():
    app = vault_get("app")
    token = vault_get("token")
    granted = set(token.get("scope", "").split())
    return {"configured": bool(app), "connected": bool(token) and set(SCOPES.split()) <= granted,
            "scopes": sorted(granted), "redirect_uri": redirect_uri(), "required_scopes": SCOPES,
            "pilot_tasks": list(PILOT), "cost_status": "unknown", "busy": busy()}

@router.post("/configure")
def configure(body: Setup, request: Request):
    check_origin(request)
    with _lock:
        if busy():
            raise HTTPException(409, "有活动任务，请结束后再更换应用")
        vault_put("app", {"client_id": body.client_id.strip(), "client_secret": body.client_secret.strip()})
        vault_put("token", {})
        with database() as c:
            c.execute("DELETE FROM wb_states")
            c.commit()
    return {"configured": True}

@router.post("/disconnect")
def disconnect(request: Request):
    check_origin(request)
    with _lock:
        if busy():
            raise HTTPException(409, "有活动任务，请结束后再断开")
        vault_put("token", {})
        with database() as c:
            c.execute("DELETE FROM wb_states")
            c.commit()
    return {"connected": False}

@router.post("/authorize")
def authorize(request: Request):
    check_origin(request)
    credentials = vault_get("app")
    if not credentials:
        raise HTTPException(409, "请先配置开发者应用")
    if busy():
        raise HTTPException(409, "活动任务期间不可更换授权")
    state, browser = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with database() as c:
        c.execute("DELETE FROM wb_states WHERE expires<?", (time.time(),))
        c.execute("INSERT INTO wb_states VALUES (?,?,?)", (hashlib.sha256(state.encode()).hexdigest(), hashlib.sha256(browser.encode()).hexdigest(), time.time()+600))
        c.commit()
    from fastapi.responses import JSONResponse
    response = JSONResponse({"url": API + "/authorize?" + urlencode({
        "response_type": "code", "client_id": credentials["client_id"], "redirect_uri": redirect_uri(),
        "scope": SCOPES, "state": state, "prompt": "consent"})})
    response.set_cookie("wb_oauth", browser, max_age=600, httponly=True,
                        secure=redirect_uri().startswith("https:"), samesite="lax", path=urlsplit(redirect_uri()).path)
    response.headers["Cache-Control"] = "no-store"
    return response

class RemoteError(Exception):
    def __init__(self, message, uncertain=False, status_code=None):
        super().__init__(message)
        self.uncertain = uncertain
        self.status_code = status_code

def decode_response(response):
    if not response.is_success:
        messages = {400: "参数或授权已失效", 401: "凭证已失效，请重新授权", 403: "权限不足，请核验应用授权范围",
                    402: "需要账户额度，请在 WorkBuddy 核验账单后充值", 429: "调用限流，请稍后取回结果"}
        raise RemoteError(f"WorkBuddy HTTP {response.status_code}：" + messages.get(response.status_code, "远端接口暂不可用"), response.status_code >= 500, response.status_code)
    try:
        data = response.json()
    except ValueError:
        raise RemoteError("WorkBuddy 返回非 JSON 响应", True)
    if not isinstance(data, dict):
        raise RemoteError("WorkBuddy 响应结构不符", True)
    if data.get("code") not in (None, 0, "success"):
        raise RemoteError("WorkBuddy 业务接口拒绝请求，请核验授权与额度")
    return data

async def token_exchange(fields):
    credentials = vault_get("app")
    async with _http_factory(timeout=30, follow_redirects=False) as client:
        try:
            response = await client.post(API + "/token", data={**credentials, **fields})
        except httpx.HTTPError:
            raise RemoteError("授权服务连接失败，请重新发起授权")
    data = decode_response(response)
    if not data.get("access_token") or not isinstance(data.get("expires_in"), (int, float)):
        raise RemoteError("授权响应缺少有效凭证")
    old = vault_get("token") if fields["grant_type"] == "refresh_token" else {}
    data = {**old, **data, "expires_at": time.time() + data["expires_in"]}
    vault_put("token", data)
    return data

@router.get("/callback")
async def callback(request: Request, state: str = "", code: str = "", error: str = ""):
    browser = request.cookies.get("wb_oauth", "")
    with database() as c:
        row = c.execute("DELETE FROM wb_states WHERE state=? AND browser=? AND expires>? RETURNING state",
                        (hashlib.sha256(state.encode()).hexdigest(), hashlib.sha256(browser.encode()).hexdigest(), time.time())).fetchone()
        c.commit()
    if not row or not browser or not state:
        raise HTTPException(400, "授权状态无效或已过期，请从接入页面重新授权")
    outcome = "denied"
    if code and not error:
        try:
            await token_exchange({"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri()})
            outcome = "connected"
        except RemoteError:
            outcome = "failed"
    # Redirect removes the code from the destination. Uvicorn access logs disabled at deployment.
    response = RedirectResponse("../../../workbuddy.html?oauth=" + outcome, status_code=303,
                                headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
    response.delete_cookie("wb_oauth", path=urlsplit(redirect_uri()).path)
    return response

async def access_token():
    token = vault_get("token")
    if not token or not set(SCOPES.split()) <= set(token.get("scope", "").split()):
        raise RemoteError("请先完成 WorkBuddy 授权并授予任务创建与读取权限")
    if token.get("expires_at", 0) <= time.time() + 90:
        if not token.get("refresh_token"):
            raise RemoteError("授权已过期，请重新授权")
        token = await token_exchange({"grant_type": "refresh_token", "refresh_token": token["refresh_token"]})
    return token["access_token"]

def update_job(rid, **fields):
    allowed = {"status", "remote_id", "remote_status", "stop_reason", "usage", "error", "permission", "decision"}
    assert set(fields) <= allowed
    fields["updated_at"] = now_iso()
    with database() as c:
        c.execute("UPDATE wb_jobs SET " + ",".join(f"{k}=?" for k in fields) + " WHERE id=?", (*fields.values(), rid))
        c.commit()

def get_job(rid):
    with database() as c:
        row = c.execute("SELECT * FROM wb_jobs WHERE id=?", (rid,)).fetchone()
    if not row:
        raise HTTPException(404, "接入任务不存在")
    d = dict(row)
    for k in ("usage", "permission"):
        d[k] = json.loads(d[k]) if d[k] else None
    d.pop("decision", None)
    d.pop("request_key", None)
    return d

def build_prompt(task_id):
    if task_id not in PILOT:
        raise ValueError("首轮只开放 DOC-03、XLS-02、MTG-02")
    with database() as c:
        task = services.get_task(c, task_id)
    manifest = json.loads((config.FIXTURES_DIR / "manifest.json").read_text())
    inputs = []
    for item in manifest["tasks"][task_id]["inputs"]:
        for rel in item["files"]:
            path = (config.FIXTURES_DIR / rel).resolve()
            if config.FIXTURES_DIR.resolve() not in path.parents or "ground_truth" in path.parts:
                raise ValueError("输入文件不在允许范围内")
            data = path.read_bytes()
            inputs.append({"name": path.name, "sha256": hashlib.sha256(data).hexdigest(),
                           "base64": base64.b64encode(data).decode()})
    # Deliberately exclude fixture_spec, constraints with answer hints, rubric and acceptance.
    prompt = task["prompt"] + "\n产物文件名：" + json_dumps([a["name"] for a in task["expected_artifacts"]])
    prompt += "\n附件经 API 传递。请先将下列 Base64 解码为同名原始文件，核验 SHA256 后处理，不要修改源文件。将最终原生文件保存为可下载的会话产物。\n" + json_dumps(inputs)
    if len(prompt.encode()) > 250_000:
        raise ValueError("素材超过本轮传输上限")
    return prompt

class Submission(BaseModel):
    project_id: str
    task_id: str
    request_key: str = Field(min_length=16, max_length=120)

@router.post("/jobs")
def submit(body: Submission, request: Request):
    check_origin(request)
    with _lock, database() as c:
        existing = c.execute("SELECT j.id,r.project_id,r.task_id FROM wb_jobs j JOIN runs r ON r.id=j.id WHERE request_key=?", (body.request_key,)).fetchone()
        if existing:
            if (existing["project_id"], existing["task_id"]) != (body.project_id, body.task_id):
                raise HTTPException(409, "提交标识已用于另一任务")
            return get_job(existing["id"])
        if not status()["connected"]:
            raise HTTPException(409, "请先完成官方授权")
        try:
            build_prompt(body.task_id)
            run = services.create_run(c, body.project_id, "workbuddy", body.task_id)
        except (KeyError, ValueError) as e:
            raise HTTPException(400, str(e))
        c.execute("INSERT INTO wb_jobs(id,request_key,status,created_at,updated_at) VALUES (?,?,?,?,?)", (run["id"], body.request_key, "queued", now_iso(), now_iso()))
        c.commit()
    return get_job(run["id"])

@router.get("/jobs")
def jobs(project_id: str | None = None):
    with database() as c:
        rows = c.execute("SELECT j.id FROM wb_jobs j JOIN runs r ON r.id=j.id WHERE (? IS NULL OR r.project_id=?) ORDER BY j.created_at DESC, j.rowid DESC LIMIT 100", (project_id, project_id)).fetchall()
        result = []
        for row in rows:
            job = get_job(row["id"])
            run = services.get_run(c, row["id"])
            job.update(task_id=run["task_id"], run_index=run["run_index"], evidence=[{"id": e["id"], "filename": e["filename"], "level": e["evidence_level"]} for e in run["evidence"]], cost_status="recorded" if run["cost"] else "unknown")
            result.append(job)
        return result

class Decision(BaseModel):
    request_id: str | int
    option_id: str

@router.post("/jobs/{rid}/permission")
def permission(rid: str, body: Decision, request: Request):
    check_origin(request)
    with _lock:
        job = get_job(rid)
        p = job["permission"] or {}
        if job["status"] != "awaiting_permission" or p.get("id") != body.request_id:
            raise HTTPException(409, "审批已过期")
        options = p.get("params", {}).get("options", [])
        if body.option_id not in [o.get("optionId") for o in options if o.get("kind") in ("allow_once", "reject_once")]:
            raise HTTPException(400, "只支持本次允许或本次拒绝")
        update_job(rid, decision=json_dumps({"request_id": body.request_id, "option_id": body.option_id}))
    return {"accepted": True}

def scrub(value):
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items() if k.lower() not in {"token", "access_token", "refresh_token", "client_secret", "authorization", "url", "link", "sandboxlink", "sandboxdatalink"}}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, str):
        return re.sub(r"https://[^\s\"<>]+", "[remote-url]", value)
    return value

def store_evidence(rid, name, content, native=False):
    digest = hashlib.sha256(content).hexdigest()
    name = Path(name).name[:180]
    with database() as c:
        row = c.execute("SELECT id FROM evidence WHERE run_id=? AND filename=? AND sha256=?", (rid, name, digest)).fetchone()
        if row:
            return row["id"]
        dest = config.UPLOAD_DIR / rid / (digest[:16] + "_" + name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        ev = services.add_evidence(c, rid, name, dest, digest, len(content), "export" if native else "log", "E3" if native else "E2", now_iso(), "官方 API 采集；文件传输适配试跑；未录屏，费用待账单核实")
        return ev["id"]

def safe_remote(url):
    p = urlsplit(url)
    suffixes = ["workbuddy.cn", "agentos-run.net"]
    suffixes += [h.strip().lower() for h in os.environ.get("WORKBUDDY_DOWNLOAD_HOSTS", "").split(",") if h.strip()]
    host = (p.hostname or "").lower()
    if p.scheme != "https" or p.username or p.password or p.port not in (None, 443) or not any(host == s or host.endswith("."+s) for s in suffixes):
        raise RemoteError("产物地址域名尚未核验，已暂停下载；请管理员核验官方返回地址")
    if any(part == ".." for part in unquote(p.path).split("/")):
        raise RemoteError("产物路径不合法")
    return url

async def task_info(client, remote_id):
    token = await access_token()
    response = await client.get(API + "/tasks/" + remote_id, headers={"Authorization": "Bearer " + token})
    if response.status_code == 401:
        saved = vault_get("token")
        if saved.get("refresh_token"):
            refreshed = await token_exchange({"grant_type": "refresh_token", "refresh_token": saved["refresh_token"]})
            response = await client.get(API + "/tasks/" + remote_id, headers={"Authorization": "Bearer " + refreshed["access_token"]})
    return decode_response(response)

def check_native(name, content):
    ext = Path(name).suffix.lower()
    if ext not in config.NATIVE_EXPORT_EXTS:
        return False
    if ext == ".pdf":
        return content.startswith(b"%PDF-") and b"%%EOF" in content[-2048:]
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            if sum(i.file_size for i in z.infolist()) > 100_000_000:
                return False
            expected = {".docx": "word/document.xml", ".xlsx": "xl/workbook.xml", ".pptx": "ppt/presentation.xml"}[ext]
            if expected not in z.namelist() or z.testzip() is not None:
                return False
        if ext == ".docx":
            from docx import Document
            Document(io.BytesIO(content))
        elif ext == ".xlsx":
            from openpyxl import load_workbook
            book = load_workbook(io.BytesIO(content), read_only=True)
            book.close()
        else:
            from pptx import Presentation
            Presentation(io.BytesIO(content))
        return True
    except Exception:
        return False

async def collect(rid, client, info):
    try:
        await collect_once(rid, client, info)
    except RemoteError as error:
        if error.status_code != 401:
            raise
        # Refresh the sandbox ticket via a read-only task lookup, once only.
        refreshed = await task_info(client, str(info["task_id"]))
        await collect_once(rid, client, refreshed)

async def collect_once(rid, client, info):
    link = safe_remote(info.get("link", ""))
    p = urlsplit(link)
    if p.query or p.fragment or not p.path.endswith("/acp"):
        raise RemoteError("官方返回了网关连接地址；产物 REST 基址尚待真实响应核验，日志已保存，可稍后重新取回")
    sandbox = link[:-4]
    ticket = info.get("token")
    if not ticket:
        raise RemoteError("任务尚未返回产物访问凭据")
    headers = {"Authorization": "Bearer " + ticket}
    entries = []
    for offset in range(0, 500, 100):
        result = decode_response(await client.get(sandbox + "/api/session/artifacts", headers=headers,
            params={"sessionId": info["task_id"], "limit": 100, "offset": offset}))
        data = result.get("data", {})
        if data.get("sessionId") != info["task_id"]:
            raise RemoteError("返回产物不属于本次会话")
        entries.extend(data.get("artifacts", []))
        if not data.get("pagination", {}).get("hasMore"):
            break
    else:
        raise RemoteError("产物超过单次采集上限")
    store_evidence(rid, "artifacts.json", json_dumps(scrub(entries)).encode())
    for entry in entries:
        if entry.get("sessionId") != info["task_id"] or entry.get("event") == "deleted":
            continue
        artifact = entry.get("artifact", {})
        if artifact.get("type") != "media":
            continue
        uri = artifact.get("uri", "")
        url = entry.get("url") or (sandbox + "/" + uri[len("agent:///"):] if uri.startswith("agent:///") else "")
        if not url:
            continue
        safe_remote(url)
        name = Path(unquote(urlsplit(uri).path)).name or Path(unquote(urlsplit(url).path)).name
        if Path(name).suffix.lower() not in config.NATIVE_EXPORT_EXTS:
            continue
        content = bytearray()
        async with client.stream("GET", url, headers=headers if origin(url) == origin(sandbox) else {}) as response:
            if not response.is_success:
                raise RemoteError(f"产物下载失败（HTTP {response.status_code}），可重新取回", status_code=response.status_code)
            async for chunk in response.aiter_bytes():
                content.extend(chunk)
                if len(content) > 25_000_000:
                    raise RemoteError("单个产物超过 25 MB 下载上限")
        if not check_native(name, bytes(content)):
            raise RemoteError("下载文件不是可打开的原生产物：" + name)
        store_evidence(rid, name, bytes(content), native=True)
    with database() as c:
        run = services.get_run(c, rid)
        expected = {a["name"] for a in services.get_task(c, run["task_id"])["expected_artifacts"] if "."+a["format"] in config.NATIVE_EXPORT_EXTS}
        actual = {e["filename"] for e in run["evidence"] if e["kind"] == "export"}
    if not expected or not expected <= actual:
        raise RemoteError("尚未取得全部预期原生文件，可稍后重新取回；缺少：" + ", ".join(sorted(expected-actual)))

async def acp(rid, client, info, prompt, trace):
    link = safe_remote(info["link"])
    headers = {"Authorization": "Bearer " + info["token"], "Accept": "text/event-stream"}
    async with client.stream("GET", link, headers=headers, timeout=httpx.Timeout(60, read=120)) as stream:
        if not stream.is_success or not stream.headers.get("Acp-Connection-Id"):
            raise RemoteError("ACP 未能建立有效连接")
        send_headers = {"Authorization": headers["Authorization"], "Acp-Connection-Id": stream.headers["Acp-Connection-Id"]}
        queue = asyncio.Queue(maxsize=500)
        async def read():
            lines = []
            try:
                async for line in stream.aiter_lines():
                    if line.startswith("data:"):
                        lines.append(line[5:].lstrip())
                        if sum(map(len, lines)) > 1_000_000:
                            raise RemoteError("ACP 单条消息超过采集上限")
                    elif not line and lines:
                        await queue.put(json.loads("\n".join(lines)))
                        lines = []
            finally:
                with contextlib.suppress(asyncio.QueueFull):
                    queue.put_nowait(None)
        async def send(payload):
            response = await client.post(link, headers=send_headers, json=payload)
            if not response.is_success:
                raise RemoteError("ACP 请求未确认，停止重发以避免重复执行", True)
        async def receive(wanted):
            while True:
                message = await asyncio.wait_for(queue.get(), timeout=180)
                if message is None:
                    raise RemoteError("ACP 连接已中断；远端任务可能仍在执行，请取回结果", True)
                if not isinstance(message, dict):
                    raise RemoteError("ACP 消息结构不符")
                trace.append(scrub(message))
                if len(json_dumps(trace)) > 10_000_000:
                    raise RemoteError("ACP 日志超过采集上限")
                if message.get("method") == "session/request_permission" and "id" in message:
                    update_job(rid, status="awaiting_permission", permission=json_dumps(scrub(message)), decision=None)
                    choice = None
                    for _ in range(300):
                        await asyncio.sleep(1)
                        with database() as c:
                            row = c.execute("SELECT decision FROM wb_jobs WHERE id=?", (rid,)).fetchone()
                        if row[0]:
                            choice = json.loads(row[0])
                            break
                    outcome = {"outcome": "selected", "optionId": choice["option_id"]} if choice else {"outcome": "cancelled"}
                    await send({"jsonrpc": "2.0", "id": message["id"], "result": {"outcome": outcome}})
                    trace.append({"permission_response": outcome, "at": now_iso()})
                    update_job(rid, status="running", permission=None, decision=None)
                    if not choice:
                        raise RemoteError("工具审批等待超过 5 分钟，已取消本次审批；可取回结果")
                elif message.get("method") and "id" in message:
                    await send({"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32601, "message": "Client capability unavailable"}})
                    raise RemoteError("任务请求了尚未支持的客户端交互，已保留日志")
                elif message.get("id") == wanted and not message.get("method"):
                    if "error" in message:
                        raise RemoteError("ACP 返回执行错误，详见采集日志")
                    return message.get("result", {})
        reader = asyncio.create_task(read())
        try:
            for ident, method, params in [
                ("wb-init", "initialize", {"protocolVersion": 1, "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}}}),
                ("wb-load", "session/load", {"sessionId": info["task_id"], "cwd": "/workspace", "mcpServers": []}),
                ("wb-prompt", "session/prompt", {"sessionId": info["task_id"], "prompt": [{"type": "text", "text": prompt}]}),
            ]:
                if method == "session/prompt":
                    update_job(rid, status="running")
                await send({"jsonrpc": "2.0", "id": ident, "method": method, "params": params})
                result = await receive(ident)
            return result
        finally:
            reader.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await reader

async def execute(rid):
    trace = [{"at": now_iso(), "transport": "official-workbuddy-api", "input_transfer": "base64-original-files", "recording": False}]
    try:
        with database() as c:
            run = services.get_run(c, rid)
        prompt = build_prompt(run["task_id"])
        trace.append({"prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "task_id": run["task_id"]})
        async with _http_factory(timeout=30, follow_redirects=False) as client:
            token = await access_token()
            update_job(rid, status="submitting")  # Durable before the billable request.
            info = decode_response(await client.post(API + "/tasks", headers={"Authorization": "Bearer " + token},
                 json={"name": f"EvalBench {run['task_id']} {rid}", "prompt": prompt}))
            remote_id = str(info.get("task_id", ""))
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", remote_id):
                raise RemoteError("任务创建响应缺少合法 ID；禁止自动重发", True)
            update_job(rid, status="connecting", remote_id=remote_id, remote_status=info.get("status"))
            trace.append({"created": scrub(info)})
            for _ in range(30):
                if info.get("link") and info.get("token"):
                    break
                await asyncio.sleep(2)
                info = await task_info(client, remote_id)
            if not info.get("link") or not info.get("token"):
                raise RemoteError("沙箱未就绪，任务已经创建；可取回结果，不能自动重建")
            result = await asyncio.wait_for(acp(rid, client, info, prompt, trace), timeout=1800)
            stop = result.get("stopReason")
            update_job(rid, stop_reason=stop, usage=json_dumps(scrub(result.get("usage"))), status="collecting")
            info = await task_info(client, remote_id)
            update_job(rid, remote_status=info.get("status"))
            await collect(rid, client, info)
            update_job(rid, status="collected" if stop == "end_turn" else "ended_incomplete", error=None)
    except asyncio.CancelledError:
        update_job(rid, status="interrupted", error="服务停止；远端可能继续运行，请取回结果", permission=None)
        raise
    except (RemoteError, httpx.HTTPError, asyncio.TimeoutError, KeyError, ValueError) as e:
        job = get_job(rid)
        message = str(e) if isinstance(e, RemoteError) else "连接超时或响应结构异常；请核验远端任务后取回结果"
        uncertain = not isinstance(e, RemoteError) or e.uncertain
        state = "collection_pending" if job["status"] == "collecting" else ("interrupted" if job["remote_id"] else "submission_unknown" if job["status"] == "submitting" and uncertain else "blocked")
        update_job(rid, status=state, error=message, permission=None)
        trace.append({"error": message, "at": now_iso()})
    finally:
        store_evidence(rid, "execution-log.json", json_dumps(trace).encode())

@router.post("/jobs/{rid}/collect")
async def retrieve(rid: str, request: Request):
    check_origin(request)
    with _lock:
        job = get_job(rid)
        if job["status"] in ACTIVE or busy():
            raise HTTPException(409, "请等待活动任务结束后取回")
        if not job["remote_id"]:
            raise HTTPException(409, "未确认远端任务 ID；请在 WorkBuddy 核验，禁止盲目重试创建")
        update_job(rid, status="collecting")
    try:
        async with _http_factory(timeout=30, follow_redirects=False) as client:
            info = await task_info(client, job["remote_id"])
            update_job(rid, remote_status=info.get("status"))
            await collect(rid, client, info)
        update_job(rid, status="collected" if job["stop_reason"] == "end_turn" else "recovered", error=None)
    except (RemoteError, httpx.HTTPError, KeyError, ValueError) as e:
        update_job(rid, status="collection_pending", error=str(e) if isinstance(e, RemoteError) else "取回结果失败，请稍后重试")
    return get_job(rid)

@router.get("/evidence/{eid}")
def download(eid: str):
    with database() as c:
        row = c.execute("SELECT e.* FROM evidence e JOIN wb_jobs j ON j.id=e.run_id WHERE e.id=?", (eid,)).fetchone()
    if not row:
        raise HTTPException(404, "证据不存在")
    path = Path(row["stored_path"]).resolve()
    if config.UPLOAD_DIR.resolve() not in path.parents or not path.is_file():
        raise HTTPException(404, "证据文件不存在")
    return FileResponse(path, filename=row["filename"], headers={"Cache-Control": "no-store"})

async def worker_loop():
    with database() as c:
        c.execute("UPDATE wb_jobs SET status='interrupted',error='进程重启；可只读取回结果，不自动重发',permission=NULL WHERE status IN (?,?,?,?,?)", ACTIVE[1:])
        c.commit()
    while True:
        with database() as c:
            row = c.execute("SELECT id FROM wb_jobs WHERE status='queued' ORDER BY rowid LIMIT 1").fetchone()
        if row:
            try:
                await execute(row[0])
            except asyncio.CancelledError:
                raise
            except Exception:
                update_job(row[0], status="interrupted", error="本地采集异常；请核验远端运行，禁止自动重发", permission=None)
        else:
            await asyncio.sleep(2)

def start_worker():
    global _worker
    if os.environ.get("WORKBUDDY_WORKER", "1") != "0":
        _worker = asyncio.create_task(worker_loop())

async def stop_worker():
    if _worker:
        _worker.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await _worker
