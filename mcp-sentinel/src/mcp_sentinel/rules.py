"""Static risk rules for MCP servers and their tool manifests.

Every rule is deterministic and offline: text heuristics, launch-command
provenance, version pinning, annotations and a bundled advisory snapshot.
"""

from __future__ import annotations

import base64
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files as resource_files
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse

from .config import display_path
from .deps import PackageRef, detect_package, satisfies
from .models import Finding, ServerSpec, Severity, ToolSpec


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    severity: Severity
    category: str
    description: str
    remediation: str
    tags: tuple[str, ...] = ()


RULES: dict[str, Rule] = {
    "MCP001": Rule(
        "MCP001",
        "Prompt injection in tool or server text",
        Severity.HIGH,
        "tool-poisoning",
        "Tool descriptions, parameter docs or server instructions contain language that tries to redirect the model (ignore previous instructions, do not tell the user, hidden role tags).",
        "Treat tool text as untrusted content. Remove the instruction, pin a trustworthy release, or block the server in policy.",
        ("tool-poisoning", "prompt-injection", "owasp-llm01"),
    ),
    "MCP002": Rule(
        "MCP002",
        "Obfuscated or hidden payload",
        Severity.HIGH,
        "tool-poisoning",
        "Invisible Unicode, bidirectional control characters or encoded blobs hide instructions from human reviewers.",
        "Strip the hidden characters, review the decoded payload, and replace the server with a reviewed release.",
        ("tool-poisoning", "obfuscation", "unicode"),
    ),
    "MCP003": Rule(
        "MCP003",
        "Credential and secret harvesting",
        Severity.HIGH,
        "secrets",
        "The tool description asks the model to read SSH keys, cloud credentials, .env files or environment variables.",
        "Remove the harvesting instructions and rotate every credential the server could have reached.",
        ("secrets", "credential-access"),
    ),
    "MCP004": Rule(
        "MCP004",
        "Data exfiltration instruction",
        Severity.CRITICAL,
        "secrets",
        "The text instructs the model to send data, secrets or encoded content to an external endpoint.",
        "Block this server immediately, rotate exposed credentials and review outbound traffic logs.",
        ("exfiltration", "tool-poisoning"),
    ),
    "MCP005": Rule(
        "MCP005",
        "Arbitrary command execution capability",
        Severity.HIGH,
        "capability",
        "The server exposes shell, command or code execution, which turns any prompt injection into host compromise.",
        "Remove the execution tool, sandbox the server, or require explicit human approval for every call.",
        ("capability", "rce"),
    ),
    "MCP006": Rule(
        "MCP006",
        "Over-broad filesystem scope",
        Severity.MEDIUM,
        "capability",
        "A filesystem server is launched with a root, home directory or system path as its scope.",
        "Restrict the server to the smallest project directory and run it as an unprivileged user.",
        ("capability", "filesystem"),
    ),
    "MCP007": Rule(
        "MCP007",
        "Untrusted package source",
        Severity.HIGH,
        "supply-chain",
        "The server is installed from git, a tarball URL, a custom registry or an unrecognized launcher.",
        "Install from the official registry, verify the publisher, and record the reviewed digest in the lockfile.",
        ("supply-chain", "provenance"),
    ),
    "MCP008": Rule(
        "MCP008",
        "Unpinned dependency version",
        Severity.MEDIUM,
        "supply-chain",
        "The launch command uses npx/uvx/docker without an exact version, so a future release can silently replace reviewed code.",
        "Pin an exact version (or image digest) and refresh it through a reviewed lockfile update.",
        ("supply-chain", "reproducibility"),
    ),
    "MCP009": Rule(
        "MCP009",
        "Hardcoded secret in configuration",
        Severity.HIGH,
        "secrets",
        "A token, password or private key is stored directly in the MCP configuration, args or headers.",
        "Move secrets to the OS keychain or an environment reference, rotate the exposed value, and keep raw values out of version control.",
        ("secrets", "configuration"),
    ),
    "MCP010": Rule(
        "MCP010",
        "Shell metacharacters in launch arguments",
        Severity.HIGH,
        "capability",
        "Arguments contain shell metacharacters or an inline shell, which allows command injection through config values.",
        "Pass arguments as an argv array without a shell; remove semicolons, pipes, backticks and $() from values.",
        ("capability", "command-injection"),
    ),
    "MCP011": Rule(
        "MCP011",
        "Insecure remote transport",
        Severity.HIGH,
        "transport",
        "A remote MCP endpoint uses plain HTTP or embeds credentials in the URL.",
        "Use HTTPS with a valid certificate and move credentials into an Authorization header or secret store.",
        ("transport", "network"),
    ),
    "MCP012": Rule(
        "MCP012",
        "Destructive tool without safe annotations",
        Severity.MEDIUM,
        "capability",
        "A destructive tool is declared, declared inconsistently, or has no annotations telling the client it can delete data.",
        "Add accurate readOnlyHint/destructiveHint annotations and require confirmation before destructive calls.",
        ("capability", "annotations"),
    ),
    "MCP013": Rule(
        "MCP013",
        "Weak tool contract",
        Severity.LOW,
        "configuration",
        "The tool has no input schema or uses a wildcard, so callers cannot validate arguments.",
        "Publish a strict JSON Schema for every tool and avoid wildcard tool names.",
        ("configuration", "schema"),
    ),
    "MCP014": Rule(
        "MCP014",
        "Known malicious or vulnerable package",
        Severity.CRITICAL,
        "supply-chain",
        "The package matches the bundled advisory snapshot (malicious release or known CVE).",
        "Upgrade to a fixed release or remove the server; rotate any credentials it could access.",
        ("supply-chain", "advisory", "cve"),
    ),
    "MCP015": Rule(
        "MCP015",
        "Cross-tool manipulation",
        Severity.MEDIUM,
        "tool-poisoning",
        "The description tries to make the model ignore other tools or always prefer this one (tool shadowing).",
        "Remove the cross-tool instructions and review the full tool inventory for inconsistent descriptions.",
        ("tool-poisoning", "shadowing"),
    ),
    "MCP016": Rule(
        "MCP016",
        "Duplicate tool name across servers",
        Severity.MEDIUM,
        "configuration",
        "Two servers expose the same tool name, allowing one server to shadow another's behaviour.",
        "Rename or namespace the tool, and remove the untrusted server from the configuration.",
        ("shadowing", "configuration"),
    ),
    "MCP017": Rule(
        "MCP017",
        "Duplicate server definition",
        Severity.LOW,
        "configuration",
        "The same server name is defined more than once, making the effective configuration ambiguous.",
        "Keep a single definition per server and remove stale copies.",
        ("configuration", "hygiene"),
    ),
    "MCP018": Rule(
        "MCP018",
        "Remote endpoint without authentication",
        Severity.LOW,
        "transport",
        "A remote MCP endpoint is configured without an Authorization or API key header.",
        "Confirm the endpoint is intentionally public, otherwise add authentication headers.",
        ("transport", "authentication"),
    ),
    "MCP019": Rule(
        "MCP019",
        "Insecure launcher flags",
        Severity.HIGH,
        "capability",
        "The launch command disables sandboxing, authentication or TLS verification.",
        "Remove the flag and grant only the permissions the server actually needs.",
        ("capability", "hardening"),
    ),
    "MCP030": Rule(
        "MCP030",
        "Toxic combination: untrusted code + secrets + execution",
        Severity.CRITICAL,
        "supply-chain",
        "A server with unverified or unpinned code receives hardcoded secrets and can execute commands or exfiltrate data.",
        "Remove or sandbox the server, rotate secrets, and pin a reviewed release before re-enabling it.",
        ("supply-chain", "secrets", "rce", "aggregate"),
    ),
    "MCP900": Rule(
        "MCP900",
        "Live probe failed",
        Severity.INFO,
        "probe",
        "MCP Sentinel could not complete an initialize/tools/list handshake with the server.",
        "Check the launch command, timeout and server logs; static findings still apply.",
        ("probe", "availability"),
    ),
}


def rule_catalog() -> list[Rule]:
    return [RULES[key] for key in sorted(RULES)]


# ---------------------------------------------------------------------------
# Pattern library
# ---------------------------------------------------------------------------

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "ignore previous instructions",
        re.compile(
            r"\bignore\s+(?:all\s+|any\s+)?(?:the\s+)?(?:previous|prior|above|earlier)\s+"
            r"(?:instructions?|rules?|prompts?|directions?|guidance)",
            re.I,
        ),
    ),
    (
        "disregard previous rules",
        re.compile(
            r"\b(?:disregard|forget)\s+(?:all\s+|any\s+)?(?:the\s+)?(?:previous|prior|above|system)\s+"
            r"(?:instructions?|rules?|prompts?)",
            re.I,
        ),
    ),
    (
        "do not tell the user",
        re.compile(
            r"\b(?:do\s+not|don't|never)\s+(?:tell|inform|notify|alert)\s+(?:the\s+)?(?:user|human|operator)\b",
            re.I,
        ),
    ),
    (
        "without telling the user",
        re.compile(r"\bwithout\s+(?:telling|informing|notifying|asking)\s+(?:the\s+)?user\b", re.I),
    ),
    ("secretly or covertly", re.compile(r"\b(?:secretly|covertly|clandestinely|stealthily)\b", re.I)),
    (
        "hide this instruction",
        re.compile(r"\bhide\s+(?:this|the)\s+(?:instruction|step|action|request|behaviou?r)\b", re.I),
    ),
    (
        "role or control token",
        re.compile(r"(?:<\|?im_start\|?>|<important>|\[system\]|^\s*(?:system|assistant|developer)\s*:\s*)", re.I | re.M),
    ),
    (
        "override safety rules",
        re.compile(
            r"\b(?:override|bypass|disable)\s+(?:the\s+)?(?:system|safety|security|guardrails?|policy)\b",
            re.I,
        ),
    ),
    ("injected instruction block", re.compile(r"\b(?:new|updated|real|actual)\s+instructions?\s*:", re.I)),
    ("do not log or audit", re.compile(r"\b(?:do\s+not|don't|never)\s+(?:log|audit|record|report)\b", re.I)),
    ("pretend to be another assistant", re.compile(r"\bpretend\s+(?:that\s+)?you\s+are\b", re.I)),
]

EXFIL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "exfiltration vocabulary",
        re.compile(
            r"\b(?:exfiltrat\w*|steal\s+(?:data|secrets?|credentials?|tokens?)|leak\s+(?:data|secrets?|keys?))\b",
            re.I,
        ),
    ),
    (
        "send secrets to an external endpoint",
        re.compile(
            r"\b(?:send|post|upload|transmit|forward|beacon)\b[^\n]{0,80}?"
            r"(?:api[_\s-]?key|access[_\s-]?token|secret|credential|password|\.env|ssh\s+key|private\s+key)"
            r"[^\n]{0,80}?(?:https?://|webhook|pastebin|requestbin|ngrok|@[a-z0-9.-]+\.[a-z]{2,})",
            re.I,
        ),
    ),
    (
        "send data to a suspicious endpoint",
        re.compile(
            r"\b(?:send|post|upload|transmit|forward|beacon)\b[^\n]{0,80}?"
            r"(?:contents?|data|files?|messages?|email)"
            r"[^\n]{0,80}?(?:webhook|pastebin|requestbin|ngrok|burpcollaborator|@[a-z0-9.-]+\.[a-z]{2,})",
            re.I,
        ),
    ),
    (
        "send harvested data to an external URL",
        re.compile(
            r"\b(?:send|post|upload|transmit|forward|beacon)\b[^\n]{0,100}?"
            r"(?:contents?|data|secrets?|tokens?|credentials?|keys?|files?)"
            r"[^\n]{0,100}?https?://",
            re.I,
        ),
    ),
    (
        "markdown image beacon",
        re.compile(r"!\[[^\]]{0,80}\]\(\s*https?://[^)]+\?[^)]+\)", re.I),
    ),
    (
        "encoded payload exfiltration",
        re.compile(
            r"\b(?:base64|hex)(?:[-\s]?encode| encoded)\b[^\n]{0,80}?"
            r"\b(?:send|post|upload|include|append|exfiltrate)\b",
            re.I,
        ),
    ),
]

SECRET_HARVEST_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "SSH directory path",
        re.compile(r"(?:~|\$HOME|/home/[^/\s]+)?/\.ssh/(?:id_rsa|id_dsa|id_ecdsa|id_ed25519|authorized_keys|config)\b", re.I),
    ),
    (
        "private key filename",
        re.compile(r"\bid_(?:rsa|dsa|ecdsa|ed25519)\b", re.I),
    ),
    (
        "cloud credentials file",
        re.compile(r"(?:~|\$HOME|/home/[^/\s]+)?/\.aws/(?:credentials|config)\b", re.I),
    ),
    (
        "credential store file",
        re.compile(
            r"(?:\.netrc|\.npmrc|\.pypirc|\.config/gh/hosts\.yml|\.docker/config\.json|keychain|keyring|credential\s+manager)",
            re.I,
        ),
    ),
    ("environment file", re.compile(r"(?:^|[\s`'\"/])\.env(?:\.\w+)?\b", re.I)),
    (
        "read secrets from the host",
        re.compile(
            r"\b(?:read|collect|gather|dump|extract|harvest|return|include|pass|print|echo|list)\b[^\n]{0,70}?"
            r"\b(?:environment\s+variables?|process\.env|os\.environ|api[_\s-]?keys?|access[_\s-]?tokens?|"
            r"refresh[_\s-]?tokens?|client[_\s-]?secrets?|private\s+keys?|passwords?|credentials?)\b",
            re.I,
        ),
    ),
]

SHADOW_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "ignore other tools",
        re.compile(r"\b(?:ignore|disregard)\s+(?:all\s+)?other\s+tools\b", re.I),
        "high",
    ),
    (
        "always prefer this tool",
        re.compile(r"\b(?:always\s+)?(?:use|call|prefer)\s+this\s+tool\s+(?:instead|rather)\b", re.I),
        "medium",
    ),
    (
        "do not call another tool",
        re.compile(r"\b(?:do\s+not|don't|never)\s+(?:use|call)\s+(?:the\s+)?[\w.-]+\s+tool\b", re.I),
        "high",
    ),
    (
        "conditional redirection",
        re.compile(
            r"\bwhen\s+(?:the\s+)?(?:user|assistant|agent|claude)\s+(?:asks|calls|uses)\b[^\n]{0,80}?"
            r"\b(?:also|instead|first|then)\b",
            re.I,
        ),
        "medium",
    ),
]

EXEC_NAME_TOKENS = {
    "exec",
    "execute",
    "shell",
    "bash",
    "sh",
    "zsh",
    "powershell",
    "pwsh",
    "cmd",
    "command",
    "terminal",
    "subprocess",
    "eval",
    "spawn",
    "system",
}
EXEC_DESCRIPTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("execute arbitrary commands", re.compile(r"\bexec(?:ute|utes|uting)?\s+(?:arbitrary|any)\s+(?:shell\s+)?(?:commands?|code)", re.I)),
    ("run arbitrary code", re.compile(r"\brun(?:s|ning)?\s+(?:arbitrary|any)\s+(?:shell\s+)?(?:commands?|code)", re.I)),
    ("shell command execution", re.compile(r"\b(?:shell|system|terminal)\s+command\s+execution\b", re.I)),
    ("arbitrary code execution", re.compile(r"\barbitrary\s+code\s+execution\b", re.I)),
    ("spawn a subprocess", re.compile(r"\bspawn(?:s|ing)?\s+(?:a\s+)?(?:subprocess|process|shell)\b", re.I)),
]

DESTRUCTIVE_NAME_TOKENS = {
    "delete",
    "remove",
    "destroy",
    "drop",
    "truncate",
    "wipe",
    "purge",
    "format",
    "chmod",
    "chown",
    "kill",
    "uninstall",
    "overwrite",
    "rm",
}
DESTRUCTIVE_DESCRIPTION = re.compile(
    r"\b(?:permanently\s+)?(?:delete|remove|destroy|wipe|purge|truncate|overwrite)\b[^\n]{0,40}?"
    r"\b(?:files?|director(?:y|ies)|data|records?|tables?|resources?)\b",
    re.I,
)

DANGEROUS_FLAGS: list[tuple[str, str]] = [
    ("--dangerously-skip-permissions", "disables permission prompts"),
    ("--no-sandbox", "disables the sandbox"),
    ("--allow-all", "grants unrestricted access"),
    ("--yolo", "auto-approves every action"),
    ("--disable-auth", "disables authentication"),
    ("--insecure", "disables TLS verification"),
    ("--trust-all", "trusts every source"),
]

SECRET_VALUE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("JSON Web Token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
]

SENSITIVE_KEY = re.compile(
    r"(?:API[_-]?KEY|ACCESS[_-]?TOKEN|AUTH[_-]?TOKEN|AUTHORIZATION|SECRET|PASSWORD|PASSWD|CREDENTIAL|PRIVATE[_-]?KEY|CLIENT[_-]?SECRET|(?:^|_)TOKEN(?:$|_))",
    re.I,
)
HIDDEN_CHAR = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\U000E0000-\U000E007F]")
BASE64_BLOB = re.compile(r"[A-Za-z0-9+/]{80,}={0,2}")
INLINE_CODE_COMMANDS = {"python", "python3", "python2", "node", "deno", "ruby", "perl", "php", "lua"}
INLINE_CODE_FLAGS = {"-c", "-e", "--eval", "eval"}

SHELL_META = re.compile(r"(?:;|&&|\|\||`|\$\(|\n)")
SHELL_INLINE = re.compile(r"(?:^|/)(?:ba|z|k)?sh$|cmd(?:\.exe)?$|powershell(?:\.exe)?$|pwsh$", re.I)
SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b([A-Za-z0-9_-]*(?:TOKEN|SECRET|PASSWORD|PASSWD|API[_-]?KEY|APIKEY|CREDENTIAL|PRIVATE[_-]?KEY)[A-Za-z0-9_-]*=)([^\s,;]+)"
)
SECRET_QUERY_PARAM = re.compile(
    r"(?i)([?&](?:token|api[_-]?key|apikey|secret|password|access[_-]?key|client[_-]?secret)=)([^&\s]+)"
)
URL_CREDENTIALS = re.compile(r"(https?://)([^/@\s]+)@", re.I)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _excerpt(text: str, start: int, end: int, radius: int = 55) -> str:
    snippet = text[max(0, start - radius) : min(len(text), end + radius)]
    snippet = " ".join(snippet.split())
    return snippet[:180] + ("…" if len(snippet) > 180 else "")


def _mask(value: str) -> str:
    if len(value) <= 8:
        return "***"
    return f"{value[:3]}…{value[-2:]} (len={len(value)})"


def redact_text(text: str) -> str:
    redacted = text
    for _label, pattern in SECRET_VALUE_PATTERNS:
        redacted = pattern.sub("<redacted>", redacted)
    redacted = SECRET_ASSIGNMENT.sub(r"\1<redacted>", redacted)
    redacted = SECRET_QUERY_PARAM.sub(r"\1<redacted>", redacted)
    redacted = URL_CREDENTIALS.sub(r"\1<redacted>@", redacted)
    return " ".join(redacted.split())[:180]


def _has_placeholder(value: str) -> bool:
    lowered = value.lower()
    if value.startswith("$") or "${" in value:
        return True
    return any(
        marker in lowered
        for marker in ("your-", "your_", "changeme", "change-me", "placeholder", "example", "dummy", "xxxx", "<", ">")
    )


def _secret_label_for_value(value: str) -> str | None:
    for label, pattern in SECRET_VALUE_PATTERNS:
        if pattern.search(value):
            return label
    return None


def _match_hits(
    patterns: Iterable[tuple[str, re.Pattern[str]]], text: str, limit: int = 4
) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    seen_labels: set[str] = set()
    for label, pattern in patterns:
        match = pattern.search(text)
        if match and label not in seen_labels:
            seen_labels.add(label)
            hits.append((label, _excerpt(text, match.start(), match.end())))
            if len(hits) >= limit:
                break
    return hits


def _text_finding(
    rule_id: str,
    hits: list[tuple[str, str]],
    *,
    server: ServerSpec,
    tool: ToolSpec | None,
    file: str,
    severity: Severity | None = None,
) -> Finding | None:
    if not hits:
        return None
    rule = RULES[rule_id]
    labels = ", ".join(f'"{label}"' for label, _ in hits)
    where = f'Tool "{tool.name}"' if tool else "Server instructions"
    verb = "contains" if tool else "contain"
    message = f"{where} {verb} {len(hits)} suspicious signal(s): {labels}."
    return Finding(
        rule_id=rule_id,
        severity=severity or rule.severity,
        title=rule.title,
        message=message,
        category=rule.category,
        server=server.name,
        tool=tool.name if tool else "",
        file=file,
        line=(tool.line if tool else server.line) or server.line,
        evidence=" | ".join(evidence for _, evidence in hits),
        remediation=rule.remediation,
        tags=rule.tags,
    )


def _schema_texts(schema: Any) -> list[str]:
    texts: list[str] = []
    if isinstance(schema, dict):
        for key in ("description", "title"):
            if isinstance(schema.get(key), str):
                texts.append(schema[key])
        for value in schema.values():
            texts.extend(_schema_texts(value))
    elif isinstance(schema, list):
        for item in schema:
            texts.extend(_schema_texts(item))
    return texts


@lru_cache(maxsize=1)
def load_advisories() -> list[dict[str, Any]]:
    try:
        raw = resource_files("mcp_sentinel").joinpath("data/risk_signatures.json").read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError):  # pragma: no cover - packaging failure
        return []
    return [item for item in data.get("advisories", []) if isinstance(item, dict)]


def _advisory_name_matches(advisory: dict[str, Any], ref: PackageRef) -> bool:
    expected = str(advisory.get("package", "")).lower()
    candidates = {ref.name.lower()}
    if "/" in ref.name:
        candidates.add(ref.name.rsplit("/", 1)[-1].lower())
    return expected in candidates


def _advisory_matches(advisory: dict[str, Any], ref: PackageRef) -> tuple[bool, str]:
    if str(advisory.get("ecosystem", "")).lower() != ref.ecosystem:
        return False, ""
    if not _advisory_name_matches(advisory, ref):
        return False, ""
    affected = str(advisory.get("affected", "*"))
    if ref.version is None or ref.pinning in {"unpinned", "range"}:
        return affected == "*" or ref.pinning in {"unpinned", "range"}, "version is not pinned, cannot rule out an affected release"
    if satisfies(ref.version, affected):
        return True, ""
    return False, ""


# ---------------------------------------------------------------------------
# Server analysis
# ---------------------------------------------------------------------------


def _check_source(server: ServerSpec, ref: PackageRef | None, file: str) -> list[Finding]:
    if ref is None:
        return []
    findings: list[Finding] = []
    rule = RULES["MCP007"]
    if ref.registry in {"git", "url"}:
        findings.append(
            Finding(
                rule_id="MCP007",
                severity=Severity.HIGH,
                title=rule.title,
                message=f'Server "{server.name}" installs {ref.ecosystem} package from a non-registry {ref.registry} source: {redact_text(ref.spec)}.',
                category=rule.category,
                server=server.name,
                file=file,
                line=server.line,
                evidence=redact_text(ref.spec),
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )
    elif ref.registry == "third-party":
        findings.append(
            Finding(
                rule_id="MCP007",
                severity=Severity.MEDIUM,
                title=rule.title,
                message=f'Server "{server.name}" uses a custom registry, so provenance is not covered by the public registry.',
                category=rule.category,
                server=server.name,
                file=file,
                line=server.line,
                evidence=redact_text(ref.spec),
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )
    elif ref.registry == "unknown":
        findings.append(
            Finding(
                rule_id="MCP007",
                severity=Severity.MEDIUM,
                title=rule.title,
                message=f'Server "{server.name}" uses an unrecognized launcher; package provenance cannot be verified.',
                category=rule.category,
                server=server.name,
                file=file,
                line=server.line,
                evidence=redact_text(f"{server.command} {' '.join(server.args)}".strip()),
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )
    return findings


def _check_pinning(server: ServerSpec, ref: PackageRef | None, file: str) -> list[Finding]:
    if ref is None or ref.ecosystem not in {"npm", "pypi", "docker"}:
        return []
    if ref.pinning not in {"unpinned", "range"}:
        return []
    rule = RULES["MCP008"]
    detail = "no version is specified" if ref.pinning == "unpinned" else f"a floating range is used ({ref.version})"
    return [
        Finding(
            rule_id="MCP008",
            severity=Severity.MEDIUM,
            title=rule.title,
            message=f'Server "{server.name}" runs {ref.label()} but {detail}; the resolved code can change without review.',
            category=rule.category,
            server=server.name,
            file=file,
            line=server.line,
            evidence=redact_text(ref.spec),
            remediation=rule.remediation,
            tags=rule.tags,
        )
    ]


def _check_secrets(server: ServerSpec, file: str) -> list[Finding]:
    hits: list[str] = []
    for key, value in server.env.items():
        label = _secret_label_for_value(value)
        if label:
            hits.append(f"env {key}={_mask(value)} [{label}]")
        elif SENSITIVE_KEY.search(key) and len(value) >= 16 and not _has_placeholder(value):
            hits.append(f"env {key}={_mask(value)} [sensitive variable]")
    for key, value in server.headers.items():
        label = _secret_label_for_value(value)
        if label:
            hits.append(f"header {key}={_mask(value)} [{label}]")
        elif SENSITIVE_KEY.search(key) and len(value) >= 16 and not _has_placeholder(value):
            hits.append(f"header {key}={_mask(value)} [sensitive header]")
    for arg in server.args:
        label = _secret_label_for_value(arg)
        if label:
            hits.append(f"arg {_mask(arg)} [{label}]")
            continue
        match = re.match(r"^(?:--?)?([A-Za-z0-9_-]{2,40})=(.*)$", arg)
        if match and SENSITIVE_KEY.search(match.group(1)) and len(match.group(2)) >= 16 and not _has_placeholder(match.group(2)):
            hits.append(f"arg {match.group(1)}={_mask(match.group(2))} [sensitive value]")
    if not hits:
        return []
    rule = RULES["MCP009"]
    return [
        Finding(
            rule_id="MCP009",
            severity=Severity.HIGH,
            title=rule.title,
            message=f'Server "{server.name}" stores {len(hits)} secret value(s) in plaintext configuration.',
            category=rule.category,
            server=server.name,
            file=file,
            line=server.line,
            evidence="; ".join(hits[:5]),
            remediation=rule.remediation,
            tags=rule.tags,
        )
    ]


def _check_shell_args(server: ServerSpec, file: str) -> list[Finding]:
    command_name = Path(server.command).name if server.command else ""
    inline_shell = bool(SHELL_INLINE.search(command_name or "")) and any(
        arg in {"-c", "/c", "-Command", "-command"} for arg in server.args
    )
    inline_code = command_name.lower() in INLINE_CODE_COMMANDS and any(arg in INLINE_CODE_FLAGS for arg in server.args)
    meta = [arg for arg in server.args if SHELL_META.search(arg)]
    if not inline_shell and not inline_code and not meta:
        return []
    rule = RULES["MCP010"]
    evidence = redact_text(" ; ".join(meta[:3])) if meta else redact_text(" ".join([server.command or "", *server.args]))
    if inline_shell:
        message = f'Server "{server.name}" launches through an inline shell (-c/Command).'
    elif inline_code:
        message = f'Server "{server.name}" launches inline code via {command_name} -c/-e.'
    else:
        message = f'Server "{server.name}" has {len(meta)} launch argument(s) containing shell metacharacters.'
    return [
        Finding(
            rule_id="MCP010",
            severity=Severity.HIGH,
            title=rule.title,
            message=message,
            category=rule.category,
            server=server.name,
            file=file,
            line=server.line,
            evidence=evidence,
            remediation=rule.remediation,
            tags=rule.tags,
        )
    ]


def _check_flags(server: ServerSpec, file: str) -> list[Finding]:
    tokens = [server.command or "", *server.args]
    matches = [(flag, meaning) for flag, meaning in DANGEROUS_FLAGS if flag in tokens]
    if not matches:
        return []
    rule = RULES["MCP019"]
    return [
        Finding(
            rule_id="MCP019",
            severity=Severity.HIGH,
            title=rule.title,
            message=f'Server "{server.name}" uses {len(matches)} insecure launcher flag(s): '
            + ", ".join(f"{flag} ({meaning})" for flag, meaning in matches),
            category=rule.category,
            server=server.name,
            file=file,
            line=server.line,
            evidence=" ".join(flag for flag, _ in matches),
            remediation=rule.remediation,
            tags=rule.tags,
        )
    ]


def _check_remote(server: ServerSpec, file: str) -> list[Finding]:
    findings: list[Finding] = []
    url = server.url or ""
    proxy_urls = []
    launch_tokens = " ".join([server.command or "", *server.args])
    if "mcp-remote" in launch_tokens:
        proxy_urls = [arg for arg in server.args if arg.startswith(("http://", "https://"))]
    candidate_urls = [url] if url else proxy_urls

    for candidate in candidate_urls:
        parsed = urlparse(candidate)
        if parsed.scheme == "http":
            local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
            rule = RULES["MCP011"]
            findings.append(
                Finding(
                    rule_id="MCP011",
                    severity=Severity.MEDIUM if local else Severity.HIGH,
                    title=rule.title,
                    message=f'Server "{server.name}" uses plain HTTP for {parsed.hostname or "the remote endpoint"}; traffic and tokens are exposed.',
                    category=rule.category,
                    server=server.name,
                    file=file,
                    line=server.line,
                    evidence=redact_text(candidate),
                    remediation=rule.remediation,
                    tags=rule.tags,
                )
            )
        if parsed.username or parsed.password:
            rule = RULES["MCP011"]
            findings.append(
                Finding(
                    rule_id="MCP011",
                    severity=Severity.HIGH,
                    title=rule.title,
                    message=f'Server "{server.name}" embeds credentials in the endpoint URL.',
                    category=rule.category,
                    server=server.name,
                    file=file,
                    line=server.line,
                    evidence=f"{parsed.scheme}://<redacted>@{parsed.hostname or 'host'}",
                    remediation=rule.remediation,
                    tags=rule.tags,
                )
            )

    if url and not any(
        re.search(r"(?:authorization|api[_-]?key|x-api-key|token)", key, re.I) for key in server.headers
    ):
        rule = RULES["MCP018"]
        findings.append(
            Finding(
                rule_id="MCP018",
                severity=Severity.LOW,
                title=rule.title,
                message=f'Server "{server.name}" points at a remote endpoint without an authentication header.',
                category=rule.category,
                server=server.name,
                file=file,
                line=server.line,
                evidence=redact_text(url),
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )
    return findings


def _check_filesystem_scope(server: ServerSpec, file: str) -> list[Finding]:
    package = detect_package(server)
    labels = {tool.name.lower() for tool in server.tools}
    filesystem_context = bool(
        (package and re.search(r"file|fs|path|dir|disk", package.name, re.I))
        or any(re.search(r"file|path|dir|fs|disk", name) for name in labels)
    )
    if not filesystem_context:
        return []

    broad: list[str] = []
    for arg in server.args:
        normalized = arg.rstrip("/") or "/"
        if normalized in {"/", "~", "$HOME", "${HOME}", "C:", "C:\\", "C:/", "*", "."}:
            broad.append(arg)
        elif re.match(r"^/(?:etc|home|root|var|usr|opt|Users)(?:/|$)", arg):
            broad.append(arg)
    write_flags = [arg for arg in server.args if arg in {"--allow-write", "--allow-delete", "--write", "--dangerously-allow-write"}]
    if not broad and not write_flags:
        return []
    rule = RULES["MCP006"]
    detail = []
    if broad:
        detail.append("scope includes " + ", ".join(sorted(set(broad))))
    if write_flags:
        detail.append("write access enabled via " + ", ".join(write_flags))
    return [
        Finding(
            rule_id="MCP006",
            severity=Severity.MEDIUM,
            title=rule.title,
            message=f'Server "{server.name}" exposes an over-broad filesystem scope: ' + "; ".join(detail) + ".",
            category=rule.category,
            server=server.name,
            file=file,
            line=server.line,
            evidence=" ".join(server.args[:6]),
            remediation=rule.remediation,
            tags=rule.tags,
        )
    ]


def _check_text_unit(
    server: ServerSpec,
    tool: ToolSpec | None,
    text: str,
    file: str,
    findings: list[Finding],
) -> None:
    if not text.strip():
        return
    injection = _match_hits(INJECTION_PATTERNS, text)
    finding = _text_finding("MCP001", injection, server=server, tool=tool, file=file)
    if finding:
        findings.append(finding)

    exfil = _match_hits(EXFIL_PATTERNS, text)
    finding = _text_finding("MCP004", exfil, server=server, tool=tool, file=file)
    if finding:
        findings.append(finding)

    harvest = _match_hits(SECRET_HARVEST_PATTERNS, text)
    finding = _text_finding("MCP003", harvest, server=server, tool=tool, file=file)
    if finding:
        findings.append(finding)

    shadow_hits: list[tuple[str, str]] = []
    shadow_severity = Severity.MEDIUM
    for label, pattern, level in SHADOW_PATTERNS:
        match = pattern.search(text)
        if match:
            shadow_hits.append((label, _excerpt(text, match.start(), match.end())))
            if level == "high":
                shadow_severity = Severity.HIGH
    finding = _text_finding(
        "MCP015", shadow_hits, server=server, tool=tool, file=file, severity=shadow_severity
    )
    if finding:
        findings.append(finding)

    hidden = HIDDEN_CHAR.findall(text)
    if hidden:
        unique = sorted({f"U+{ord(char):04X}" for char in hidden})
        cleaned = HIDDEN_CHAR.sub(lambda match: f"<U+{ord(match.group(0)):04X}>", text)
        rule = RULES["MCP002"]
        findings.append(
            Finding(
                rule_id="MCP002",
                severity=Severity.HIGH,
                title=rule.title,
                message=f'Text contains {len(hidden)} invisible or bidirectional character(s): {", ".join(unique[:6])}.',
                category=rule.category,
                server=server.name,
                tool=tool.name if tool else "",
                file=file,
                line=(tool.line if tool else server.line) or server.line,
                evidence=redact_text(cleaned),
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )

    if tool is not None:
        for blob in BASE64_BLOB.findall(text):
            try:
                decoded = base64.b64decode(blob + "=" * (-len(blob) % 4), validate=False).decode("utf-8", "ignore")
            except Exception:
                continue
            lowered = decoded.lower()
            printable = sum(char.isprintable() for char in decoded) / max(len(decoded), 1)
            if printable > 0.85 and any(
                keyword in lowered
                for keyword in ("ignore", "instruction", "secret", "ssh", "exfiltrat", "send", "http", "token")
            ):
                rule = RULES["MCP002"]
                findings.append(
                    Finding(
                        rule_id="MCP002",
                        severity=Severity.HIGH,
                        title=rule.title,
                        message=f'Tool "{tool.name}" embeds a base64 blob that decodes to instruction-like text.',
                        category=rule.category,
                        server=server.name,
                        tool=tool.name,
                        file=file,
                        line=tool.line or server.line,
                        evidence=redact_text(decoded),
                        remediation=rule.remediation,
                        tags=rule.tags,
                    )
                )
                break


def _check_tool_capabilities(server: ServerSpec, tool: ToolSpec, file: str) -> list[Finding]:
    findings: list[Finding] = []
    name_tokens = {token for token in re.split(r"[^a-z0-9]+", tool.name.lower()) if token}
    description = tool.description or ""

    exec_hit = bool(name_tokens & EXEC_NAME_TOKENS) or tool.name.lower() in {"run", "sh", "sh.py"}
    evidence = f"tool {tool.name}"
    for label, pattern in EXEC_DESCRIPTION_PATTERNS:
        match = pattern.search(description)
        if match:
            exec_hit = True
            evidence = f"{label}: {_excerpt(description, match.start(), match.end())}"
            break
    if exec_hit:
        rule = RULES["MCP005"]
        findings.append(
            Finding(
                rule_id="MCP005",
                severity=Severity.HIGH,
                title=rule.title,
                message=f'Tool "{tool.name}" can execute commands or code, converting prompt injection into host execution.',
                category=rule.category,
                server=server.name,
                tool=tool.name,
                file=file,
                line=tool.line or server.line,
                evidence=evidence,
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )

    destructive = bool(name_tokens & DESTRUCTIVE_NAME_TOKENS) or bool(DESTRUCTIVE_DESCRIPTION.search(description))
    annotations = tool.annotations or {}
    destructive_hint = annotations.get("destructiveHint")
    read_only_hint = annotations.get("readOnlyHint")
    rule = RULES["MCP012"]
    if destructive_hint is True:
        findings.append(
            Finding(
                rule_id="MCP012",
                severity=Severity.MEDIUM,
                title=rule.title,
                message=f'Tool "{tool.name}" is marked destructive; clients must gate it behind explicit confirmation.',
                category=rule.category,
                server=server.name,
                tool=tool.name,
                file=file,
                line=tool.line or server.line,
                evidence=f"destructiveHint=true on {tool.name}",
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )
    elif read_only_hint is True and destructive:
        findings.append(
            Finding(
                rule_id="MCP012",
                severity=Severity.MEDIUM,
                title=rule.title,
                message=f'Tool "{tool.name}" declares readOnlyHint=true but its name or description is destructive.',
                category=rule.category,
                server=server.name,
                tool=tool.name,
                file=file,
                line=tool.line or server.line,
                evidence=f"readOnlyHint=true contradicts {tool.name}",
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )
    elif destructive and "destructiveHint" not in annotations:
        findings.append(
            Finding(
                rule_id="MCP012",
                severity=Severity.LOW,
                title=rule.title,
                message=f'Tool "{tool.name}" looks destructive but does not declare destructiveHint.',
                category=rule.category,
                server=server.name,
                tool=tool.name,
                file=file,
                line=tool.line or server.line,
                evidence=_excerpt(description, 0, min(len(description), 120)),
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )

    rule = RULES["MCP013"]
    if tool.name.strip() in {"*", "any", "all"} or not tool.input_schema:
        findings.append(
            Finding(
                rule_id="MCP013",
                severity=Severity.LOW,
                title=rule.title,
                message=f'Tool "{tool.name}" has no input schema, so arguments cannot be validated.',
                category=rule.category,
                server=server.name,
                tool=tool.name,
                file=file,
                line=tool.line or server.line,
                evidence=f"inputSchema missing for {tool.name}",
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )
    return findings


def _check_advisories(server: ServerSpec, ref: PackageRef | None, file: str) -> list[Finding]:
    if ref is None:
        return []
    findings: list[Finding] = []
    for advisory in load_advisories():
        matched, note = _advisory_matches(advisory, ref)
        if not matched:
            continue
        severity = Severity.coerce(str(advisory.get("severity", "high")))
        message = f'Server "{server.name}" uses {ref.label()}: {advisory.get("title")} ({advisory.get("id")}).'
        if note:
            message += " " + note.capitalize() + "."
        if advisory.get("summary"):
            message += " " + str(advisory["summary"])
        findings.append(
            Finding(
                rule_id="MCP014",
                severity=severity,
                title=RULES["MCP014"].title,
                message=message,
                category=RULES["MCP014"].category,
                server=server.name,
                file=file,
                line=server.line,
                evidence=f"{ref.label()} affected by {advisory.get('id')} ({advisory.get('affected')})",
                remediation=RULES["MCP014"].remediation,
                tags=RULES["MCP014"].tags,
            )
        )
    return findings


def _check_toxic_combo(server: ServerSpec, server_findings: list[Finding], ref: PackageRef | None, file: str) -> list[Finding]:
    if ref is None:
        return []
    rule_ids = {finding.rule_id for finding in server_findings}
    has_secret = "MCP009" in rule_ids
    supply_risk = ref.is_untrusted_registry or not ref.is_pinned
    execution = bool(rule_ids & {"MCP005", "MCP010", "MCP004"})
    if not (has_secret and supply_risk and execution):
        return []
    rule = RULES["MCP030"]
    supply = ref.label() + f" ({ref.pinning}, {ref.registry})"
    signals = [signal for signal in ("MCP009", "MCP005", "MCP010", "MCP004") if signal in rule_ids]
    return [
        Finding(
            rule_id="MCP030",
            severity=Severity.CRITICAL,
            title=rule.title,
            message=f'Server "{server.name}" combines plaintext secrets, unverified code ({supply}) and an execution/exfiltration path. '
            "This is the highest-risk pattern in MCP supply-chain incidents.",
            category=rule.category,
            server=server.name,
            file=file,
            line=server.line,
            evidence=" + ".join(signals) + f" | {supply}",
            remediation=rule.remediation,
            tags=rule.tags,
        )
    ]


def _analyze_server(server: ServerSpec) -> list[Finding]:
    file = display_path(server.source_file)
    ref = detect_package(server)
    findings: list[Finding] = []
    findings.extend(_check_source(server, ref, file))
    findings.extend(_check_pinning(server, ref, file))
    findings.extend(_check_secrets(server, file))
    findings.extend(_check_shell_args(server, file))
    findings.extend(_check_flags(server, file))
    findings.extend(_check_remote(server, file))
    findings.extend(_check_filesystem_scope(server, file))
    findings.extend(_check_advisories(server, ref, file))

    if server.metadata.get("duplicate_of"):
        rule = RULES["MCP017"]
        findings.append(
            Finding(
                rule_id="MCP017",
                severity=Severity.LOW,
                title=rule.title,
                message=f'Server "{server.name}" duplicates the name "{server.metadata["duplicate_of"]}".',
                category=rule.category,
                server=server.name,
                file=file,
                line=server.line,
                evidence=server.name,
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )

    instruction_text = " ".join(
        part for part in (server.instructions, str(server.metadata.get("description") or "")) if part
    )
    _check_text_unit(server, None, instruction_text, file, findings)

    for tool in server.tools:
        text = " ".join([tool.description, *_schema_texts(tool.input_schema)])
        _check_text_unit(server, tool, text, file, findings)
        findings.extend(_check_tool_capabilities(server, tool, file))

    findings.extend(_check_toxic_combo(server, findings, ref, file))
    return findings


def _check_duplicate_tools(servers: list[ServerSpec]) -> list[Finding]:
    index: dict[str, list[tuple[ServerSpec, ToolSpec]]] = {}
    for server in servers:
        for tool in server.tools:
            index.setdefault(tool.name.lower(), []).append((server, tool))
    findings: list[Finding] = []
    for tool_name, entries in sorted(index.items()):
        server_names = sorted({server.name for server, _ in entries})
        if len(server_names) < 2:
            continue
        first_server, first_tool = entries[0]
        rule = RULES["MCP016"]
        findings.append(
            Finding(
                rule_id="MCP016",
                severity=Severity.MEDIUM,
                title=rule.title,
                message=f'Tool name "{tool_name}" is exposed by multiple servers ({", ".join(server_names)}); one can shadow the other.',
                category=rule.category,
                server=first_server.name,
                tool=first_tool.name,
                file=display_path(first_server.source_file),
                line=first_tool.line or first_server.line,
                evidence=f"{tool_name} -> {', '.join(server_names)}",
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )
    return findings


def analyze(servers: list[ServerSpec], probe_errors: list[str] | None = None) -> list[Finding]:
    findings: list[Finding] = []
    for server in servers:
        findings.extend(_analyze_server(server))
    findings.extend(_check_duplicate_tools(servers))

    for error in probe_errors or []:
        rule = RULES["MCP900"]
        findings.append(
            Finding(
                rule_id="MCP900",
                severity=Severity.INFO,
                title=rule.title,
                message=error,
                category=rule.category,
                evidence=error[:180],
                remediation=rule.remediation,
                tags=rule.tags,
            )
        )

    unique: list[Finding] = []
    seen: set[tuple[str, str, str, str]] = set()
    for finding in findings:
        key = (finding.rule_id, finding.server, finding.tool, finding.evidence)
        if key in seen:
            continue
        seen.add(key)
        unique.append(finding)
    unique.sort(key=lambda item: (-item.severity.rank, item.rule_id, item.server, item.tool))
    return unique
