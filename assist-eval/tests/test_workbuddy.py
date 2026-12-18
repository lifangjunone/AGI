"""Contract tests use official endpoint shapes and isolated state; never call WorkBuddy."""
import asyncio
import base64
import io
import json
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from app import config, workbuddy as wb
from app.db import connect
from docx import Document


@pytest.fixture(autouse=True)
def clean_integration():
    wb.initialize()
    with wb.database() as c:
        c.execute("DELETE FROM wb_jobs")
        c.execute("DELETE FROM wb_vault")
        c.execute("DELETE FROM wb_states")
        c.commit()


def configure(client):
    r = client.post('/api/integrations/workbuddy/configure', json={'client_id': 'app_test', 'client_secret': 'test-secret-never-log'})
    assert r.status_code == 200


def authorize_token():
    wb.vault_put('token', {'access_token': 'test-token-never-log', 'refresh_token': 'refresh-test',
                         'scope': wb.SCOPES, 'expires_at': time.time()+3600})


def enqueue(client, project_id, key='request-test-0000001'):
    return client.post('/api/integrations/workbuddy/jobs', json={'project_id': project_id, 'task_id': 'DOC-03', 'request_key': key})


def transport(monkeypatch, handler):
    monkeypatch.setattr(wb, '_http_factory', lambda **kw: httpx.AsyncClient(transport=httpx.MockTransport(handler), **kw))


def test_setup_encrypts_and_never_echoes(client):
    configure(client)
    with wb.database() as c:
        data = c.execute('SELECT value FROM wb_vault').fetchall()
    assert 'test-secret-never-log' not in str(data)
    assert wb.vault_get('app')['client_secret'] == 'test-secret-never-log'
    assert config.VAR_DIR.joinpath('workbuddy.key').stat().st_mode & 0o777 == 0o600
    r = client.get('/api/integrations/workbuddy/status')
    assert r.json()['configured'] is True and r.json()['connected'] is False
    assert 'test-secret' not in r.text
    assert client.post('/api/integrations/workbuddy/authorize', headers={'origin': 'https://attacker.invalid'}).status_code == 403


def test_oauth_browser_binding_expiry_and_single_use(client, monkeypatch):
    configure(client)
    redirect = 'http://testserver/api/integrations/workbuddy/callback'
    monkeypatch.setenv('WORKBUDDY_REDIRECT_URI', redirect)
    seen = []
    def handler(request):
        seen.append(parse_qs(request.content.decode()))
        assert str(request.url) == wb.API + '/token'
        return httpx.Response(200, json={'access_token': 'at', 'refresh_token': 'rt', 'scope': wb.SCOPES, 'expires_in': 3600})
    transport(monkeypatch, handler)
    result = client.post('/api/integrations/workbuddy/authorize')
    state = parse_qs(urlsplit(result.json()['url']).query)['state'][0]
    cookies = list(client.cookies.jar)
    assert cookies and cookies[0].get_nonstandard_attr('HttpOnly') is not None or 'HttpOnly' in result.headers['set-cookie']
    # A different browser may not consume the state.
    assert client.get(redirect, params={'state': state, 'code': 'code'}, headers={'cookie': 'wb_oauth=wrong'}, follow_redirects=False).status_code == 400
    good = client.get(redirect, params={'state': state, 'code': 'code'}, follow_redirects=False)
    assert good.status_code == 303 and 'oauth=connected' in good.headers['location']
    assert seen[0]['redirect_uri'] == [redirect]
    assert seen[0]['client_secret'] == ['test-secret-never-log']
    assert client.get(redirect, params={'state': state, 'code': 'code'}, follow_redirects=False).status_code == 400
    assert len(seen) == 1
    result = client.post('/api/integrations/workbuddy/authorize')
    state = parse_qs(urlsplit(result.json()['url']).query)['state'][0]
    with wb.database() as c:
        c.execute('UPDATE wb_states SET expires=0'); c.commit()
    assert client.get(redirect, params={'state': state, 'code': 'code'}, follow_redirects=False).status_code == 400


def test_refresh_preserves_refresh_token(monkeypatch):
    wb.vault_put('app', {'client_id': 'id', 'client_secret': 'secret'})
    wb.vault_put('token', {'access_token': 'old', 'refresh_token': 'rt', 'scope': wb.SCOPES, 'expires_at': 0})
    def handler(request):
        assert parse_qs(request.content.decode())['grant_type'] == ['refresh_token']
        return httpx.Response(200, json={'access_token': 'new', 'expires_in': 3600})
    transport(monkeypatch, handler)
    assert asyncio.run(wb.access_token()) == 'new'
    assert wb.vault_get('token')['refresh_token'] == 'rt'


def test_submission_requires_auth_and_is_idempotent(client, project_id):
    assert enqueue(client, project_id).status_code == 409
    authorize_token()
    first = enqueue(client, project_id)
    assert first.status_code == 200
    assert enqueue(client, project_id).json()['id'] == first.json()['id']
    assert client.post('/api/integrations/workbuddy/disconnect').status_code == 409
    assert client.post('/api/integrations/workbuddy/jobs', json={'project_id': project_id, 'task_id': 'SEC-01', 'request_key': 'unsupported-task-001'}).status_code == 400
    assert client.post('/api/integrations/workbuddy/jobs', json={'project_id': project_id, 'task_id': 'XLS-02', 'request_key': 'request-test-0000001'}).status_code == 409


def test_input_payload_preserves_bytes_and_excludes_answers():
    prompt = wb.build_prompt('DOC-03')
    assert 'fixture_spec' not in prompt and 'ground_truth' not in prompt and 'rubric' not in prompt
    inputs = json.loads(prompt.split('\n')[-1])
    assert base64.b64decode(inputs[0]['base64']) == (config.FIXTURES_DIR/'DOC-03/travel_policy_draft.docx').read_bytes()
    with pytest.raises(ValueError): wb.build_prompt('SEC-01')


def test_lost_creation_is_not_retried(client, project_id, monkeypatch):
    authorize_token()
    rid = enqueue(client, project_id).json()['id']
    calls = []
    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout('no response')
    transport(monkeypatch, handler)
    asyncio.run(wb.execute(rid))
    assert wb.get_job(rid)['status'] == 'submission_unknown'
    assert len(calls) == 1
    assert enqueue(client, project_id).json()['id'] == rid
    assert client.post(f'/api/integrations/workbuddy/jobs/{rid}/collect').status_code == 409


class SSE(httpx.AsyncByteStream):
    def __init__(self, queue): self.queue = queue
    async def __aiter__(self):
        while True:
            data = await self.queue.get()
            yield ('data: ' + json.dumps(data) + '\n\n').encode()


def test_official_create_acp_and_native_evidence(client, project_id, monkeypatch):
    authorize_token()
    rid = enqueue(client, project_id).json()['id']
    data = io.BytesIO(); doc = Document(); doc.add_paragraph('真实结构的模拟产物'); doc.save(data)
    requests = []
    queue = asyncio.Queue()
    link = 'https://test.ap-guangzhou.agentos-run.net/acp'
    info = {'task_id': '1234', 'status': 'working', 'link': link, 'token': 'sandbox-secret'}
    async def handler(request):
        requests.append(request)
        if str(request.url) == wb.API + '/tasks':
            assert request.method == 'POST'
            return httpx.Response(201, json=info)
        if str(request.url) == wb.API + '/tasks/1234': return httpx.Response(200, json={**info, 'status': 'completed'})
        if str(request.url) == link:
            if request.method == 'GET': return httpx.Response(200, headers={'Acp-Connection-Id': 'connection-1'}, stream=SSE(queue))
            assert request.headers['Acp-Connection-Id'] == 'connection-1'
            rpc = json.loads(request.content)
            result = {'stopReason': 'end_turn', 'usage': {'inputTokens': 120, 'outputTokens': 60}} if rpc['method'] == 'session/prompt' else {}
            await queue.put({'jsonrpc': '2.0', 'id': rpc['id'], 'result': result})
            return httpx.Response(202)
        if request.url.path == '/api/session/artifacts':
            return httpx.Response(200, json={'code': 0, 'data': {'sessionId': '1234', 'artifacts': [{'sessionId': '1234', 'event': 'created', 'artifact': {'type': 'media', 'uri': 'agent:///artifacts/travel_policy_notice.docx'}}], 'pagination': {'hasMore': False}}})
        if request.url.path == '/artifacts/travel_policy_notice.docx': return httpx.Response(200, content=data.getvalue())
        raise AssertionError(str(request.url))
    transport(monkeypatch, handler)
    asyncio.run(wb.execute(rid))
    job = wb.get_job(rid)
    assert job['status'] == 'collected', job
    assert job['usage']['inputTokens'] == 120
    with wb.database() as c:
        run = wb.services.get_run(c, rid)
    assert run['evidence_level'] == 'E3'
    assert run['cost'] is None and run['task_score'] is None
    assert sum(1 for r in requests if r.method == 'POST' and r.url.path.endswith('/tasks')) == 1
    for evidence in run['evidence']:
        response = client.get('/api/integrations/workbuddy/evidence/'+evidence['id'])
        assert response.status_code == 200
        assert b'sandbox-secret' not in response.content and b'test-token-never-log' not in response.content
    # Artifact retrieval is idempotent and does not recreate or prompt a task.
    before = len(run['evidence'])
    asyncio.run(wb.collect(rid, httpx.AsyncClient(transport=httpx.MockTransport(handler)), info))
    with wb.database() as c:
        assert len(wb.services.get_run(c, rid)['evidence']) == before


@pytest.mark.parametrize('url', ['http://127.0.0.1/a', 'https://evil.invalid/a', 'https://agentos-run.net.evil.invalid/a', 'https://user:secret@acp.workbuddy.cn/a', 'https://acp.workbuddy.cn:8443/a', 'https://acp.workbuddy.cn/%2e%2e/secret'])
def test_download_rejects_untrusted_addresses(url):
    with pytest.raises(wb.RemoteError): wb.safe_remote(url)


def test_gateway_artifact_url_is_not_guessed(client, project_id, monkeypatch):
    authorize_token(); rid = enqueue(client, project_id).json()['id']
    async def check():
        async with httpx.AsyncClient() as c:
            with pytest.raises(wb.RemoteError, match='网关'):
                await wb.collect(rid, c, {'task_id': '1', 'link': 'https://acp.workbuddy.cn/sessions/1', 'token': 'token'})
    asyncio.run(check())


def test_permission_validates_pending_request_and_scoped_option(client, project_id):
    authorize_token(); rid = enqueue(client, project_id).json()['id']
    permission = {'id': 8, 'params': {'toolCall': {'title': 'write file'}, 'options': [{'optionId': 'once', 'kind': 'allow_once'}, {'optionId': 'always', 'kind': 'allow_always'}]}}
    wb.update_job(rid, status='awaiting_permission', permission=json.dumps(permission))
    url = f'/api/integrations/workbuddy/jobs/{rid}/permission'
    assert client.post(url, json={'request_id': 7, 'option_id': 'once'}).status_code == 409
    assert client.post(url, json={'request_id': 8, 'option_id': 'always'}).status_code == 400
    assert client.post(url, json={'request_id': 8, 'option_id': 'once'}).status_code == 200


def test_invalid_native_file_not_e3():
    assert wb.check_native('report.docx', b'not a document') is False
    assert wb.check_native('report.pdf', b'%PDF-truncated') is False


def test_task_lookup_refreshes_revoked_access_token_once(monkeypatch):
    authorize_token()
    wb.vault_put('app', {'client_id': 'id', 'client_secret': 'secret'})
    calls = []
    def handler(request):
        calls.append((request.method, request.url.path))
        if request.url.path.endswith('/token'):
            return httpx.Response(200, json={'access_token': 'refreshed', 'expires_in': 3600})
        if request.headers['Authorization'] == 'Bearer refreshed':
            return httpx.Response(200, json={'task_id': '1234'})
        return httpx.Response(401)
    transport(monkeypatch, handler)
    async def check():
        async with wb._http_factory() as c:
            assert (await wb.task_info(c, '1234'))['task_id'] == '1234'
    asyncio.run(check())
    assert [m for m, _ in calls] == ['GET', 'POST', 'GET']
    assert all(not path.endswith('/tasks') for _, path in calls)


def test_collection_refreshes_ticket_once_without_resubmission(monkeypatch):
    attempts = []
    async def once(rid, client, info):
        attempts.append(info['token'])
        raise wb.RemoteError('expired', status_code=401)
    async def lookup(client, remote_id):
        assert remote_id == '1234'
        return {'task_id': '1234', 'token': 'new-ticket'}
    monkeypatch.setattr(wb, 'collect_once', once)
    monkeypatch.setattr(wb, 'task_info', lookup)
    with pytest.raises(wb.RemoteError):
        asyncio.run(wb.collect('run', None, {'task_id': '1234', 'token': 'old-ticket'}))
    assert attempts == ['old-ticket', 'new-ticket']
