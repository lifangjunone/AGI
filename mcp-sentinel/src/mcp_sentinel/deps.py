"""Identify the package / source a server is launched from and how it is pinned."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from .models import ServerSpec

_EXACT_VERSION = re.compile(r"^v?\d+(?:\.\d+){0,3}(?:[-+][0-9A-Za-z.-]+)?$")
_RANGE = re.compile(r"[\^~><=*|]|\s-\s|\.x$|^x$", re.IGNORECASE)
_DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$", re.IGNORECASE)
_GIT_SHA = re.compile(r"#[0-9a-f]{7,40}$", re.IGNORECASE)
_URL_SPEC = re.compile(r"^(https?://|git\+|git://|github:|gitlab:|bitbucket:|file:|link:)", re.IGNORECASE)

_LAUNCHERS = {
    "npx": "npm",
    "npm": "npm",
    "pnpm": "npm",
    "yarn": "npm",
    "bunx": "npm",
    "bun": "npm",
    "uvx": "pypi",
    "pipx": "pypi",
    "uv": "pypi",
    "pip": "pypi",
    "docker": "docker",
    "podman": "docker",
    "python": "python",
    "python3": "python",
    "node": "local",
    "deno": "local",
    "bash": "local",
    "sh": "local",
}


@dataclass(frozen=True)
class PackageRef:
    ecosystem: str
    name: str
    version: str | None
    pinning: str  # exact | range | unpinned | local | unknown
    registry: str  # official | third-party | git | url | local | unknown
    spec: str = ""

    @property
    def is_pinned(self) -> bool:
        return self.pinning == "exact"

    @property
    def is_untrusted_registry(self) -> bool:
        return self.registry in {"third-party", "git", "url", "unknown"}

    def label(self) -> str:
        if self.ecosystem == "pypi":
            return f"pypi:{self.name}" + (f"=={self.version}" if self.pinning == "exact" and self.version else "")
        if self.ecosystem == "npm":
            return f"npm:{self.name}" + (f"@{self.version}" if self.pinning == "exact" and self.version else "")
        if self.ecosystem == "docker":
            return f"docker:{self.name}" + (f":{self.version}" if self.version else "")
        return f"{self.ecosystem}:{self.name}"


def _flag_value(args: list[str], index: int, flags_with_value: set[str]) -> int:
    """Return how many tokens a flag consumes after the flag itself."""
    token = args[index]
    base = token.split("=", 1)[0]
    if "=" in token:
        return 0
    if base in flags_with_value:
        return 1
    return 0


def _first_positional(args: list[str], flags_with_value: set[str], start: int = 0) -> tuple[int, str] | None:
    index = start
    while index < len(args):
        token = args[index]
        if token == "--":
            return (index + 1, args[index + 1]) if index + 1 < len(args) else None
        if token.startswith("-"):
            index += 1 + _flag_value(args, index, flags_with_value)
            continue
        return index, token
    return None


def _npm_spec(raw: str, registry: str) -> PackageRef:
    if _URL_SPEC.match(raw):
        kind = "git" if re.match(r"^(git\+|git://|github:|gitlab:|bitbucket:)", raw, re.I) else "url"
        return PackageRef("npm", raw, None, "unpinned", kind, raw)

    name = raw
    version: str | None = None
    if raw.startswith("@"):
        at = raw.find("@", 1)
        if at > 0:
            name, version = raw[:at], raw[at + 1 :]
    elif "@" in raw:
        name, version = raw.rsplit("@", 1)

    if version:
        if _DIGEST.search(raw) or _EXACT_VERSION.match(version):
            pinning = "exact"
        elif version.lower() in {"latest", "next", "beta", "canary", "*", "x"}:
            pinning = "unpinned"
            version = version if version.lower() != "latest" else "latest"
        elif _RANGE.search(version):
            pinning = "range"
        else:
            pinning = "unpinned"
    else:
        pinning = "unpinned"
    return PackageRef("npm", name, version, pinning, registry, raw)


def _pypi_spec(raw: str, registry: str) -> PackageRef:
    if _URL_SPEC.match(raw):
        kind = "git" if re.match(r"^(git\+|git://|github:|gitlab:|bitbucket:)", raw, re.I) else "url"
        return PackageRef("pypi", raw, None, "unpinned", kind, raw)

    match = re.match(r"^([A-Za-z0-9._-]+)\s*(==|>=|<=|~=|>|<|!=)?\s*(.+)?$", raw)
    if not match:
        return PackageRef("pypi", raw, None, "unpinned", registry, raw)
    name, operator, version = match.group(1), match.group(2), match.group(3)
    if operator == "==" and version and _EXACT_VERSION.match(version.strip()):
        return PackageRef("pypi", name, version.strip(), "exact", registry, raw)
    if operator:
        return PackageRef("pypi", name, version, "range", registry, raw)
    return PackageRef("pypi", name, None, "unpinned", registry, raw)


def _docker_spec(raw: str, registry: str) -> PackageRef:
    if "@sha256:" in raw:
        name = raw.split("@", 1)[0]
        return PackageRef("docker", name, "sha256", "exact", registry, raw)
    name, version = raw, None
    if ":" in raw.rsplit("/", 1)[-1]:
        name, version = raw.rsplit(":", 1)
    if version and _EXACT_VERSION.match(version) and version.lower() not in {"latest"}:
        pinning = "exact"
    elif version and version.lower() == "latest":
        pinning = "unpinned"
    else:
        pinning = "unpinned"
    return PackageRef("docker", name, version, pinning, registry, raw)


def _custom_registry(args: list[str]) -> str | None:
    for index, token in enumerate(args):
        if token.startswith("--registry="):
            return token.split("=", 1)[1]
        if token == "--registry" and index + 1 < len(args):
            return args[index + 1]
        if token.startswith("--index-url="):
            return token.split("=", 1)[1]
        if token == "--index-url" and index + 1 < len(args):
            return args[index + 1]
        if token.startswith("--extra-index-url="):
            return token.split("=", 1)[1]
    return None


def detect_package(server: ServerSpec) -> PackageRef | None:
    """Best-effort identification of the package behind a stdio server."""
    if not server.command:
        return None
    command = Path(server.command).name.lower()
    ecosystem = _LAUNCHERS.get(command)
    if ecosystem is None:
        return PackageRef("unknown", server.command, None, "unknown", "unknown", server.command)

    args = list(server.args)
    custom_registry = _custom_registry(args)
    registry = "third-party" if custom_registry else "official"

    if command in {"npx", "bunx", "npm", "pnpm", "yarn", "bun"}:
        if args and args[0] in {"exec", "dlx", "x"}:
            args = args[1:]
        flags = {"--package", "-p", "--registry", "--cache", "--node-options", "--call", "-c", "--workspace", "-w"}
        package_flag = None
        for index, token in enumerate(args):
            if token.startswith("--package="):
                package_flag = token.split("=", 1)[1]
                break
            if token in {"--package", "-p"} and index + 1 < len(args):
                package_flag = args[index + 1]
                break
        found = _first_positional(args, flags)
        if package_flag:
            return _npm_spec(package_flag, registry)
        if not found:
            return PackageRef("npm", "unknown", None, "unpinned", registry, " ".join(args))
        return _npm_spec(found[1], registry)

    if command in {"uvx"}:
        flags = {"--from", "--with", "--python", "--index-url", "--extra-index-url", "--isolated", "--index"}
        found = _first_positional(args, flags)
        if not found:
            return PackageRef("pypi", "unknown", None, "unpinned", registry, " ".join(args))
        return _pypi_spec(found[1], registry)

    if command in {"pipx"}:
        if args and args[0] == "run":
            args = args[1:]
        flags = {"--python", "--spec", "--index-url", "--pip-args"}
        found = _first_positional(args, flags)
        if not found:
            return PackageRef("pypi", "unknown", None, "unpinned", registry, " ".join(args))
        return _pypi_spec(found[1], registry)

    if command in {"uv", "pip"}:
        if args and args[0] == "run":
            args = args[1:]
            for index, token in enumerate(args):
                if token in {"--with", "-w"} and index + 1 < len(args):
                    return _pypi_spec(args[index + 1], registry)
                if token.startswith("--with="):
                    return _pypi_spec(token.split("=", 1)[1], registry)
            found = _first_positional(args, {"--python", "--index-url", "--extra-index-url"})
            if found and not found[1].endswith(".py"):
                return _pypi_spec(found[1], registry)
        return PackageRef("pypi", "unknown", None, "unpinned", registry, " ".join(args))

    if command in {"docker", "podman"}:
        args = args[1:] if args and args[0] in {"run", "create", "exec"} else args
        flags_with_value = {
            "-e",
            "--env",
            "--env-file",
            "-v",
            "--volume",
            "-p",
            "--publish",
            "--name",
            "--network",
            "--mount",
            "--workdir",
            "-w",
            "--user",
            "-u",
            "--entrypoint",
            "--add-host",
            "--platform",
        }
        found = _first_positional(args, flags_with_value)
        if not found:
            return None
        image = found[1]
        host = image.split("/", 1)[0] if "/" in image else "docker.io"
        if "." in host or ":" in host or host == "localhost":
            registry = "official" if host in {"ghcr.io", "docker.io", "mcr.microsoft.com", "public.ecr.aws"} else "third-party"
        return _docker_spec(image, registry)

    if command in {"python", "python3", "node", "deno", "bash", "sh"}:
        if args and args[0] == "-m" and len(args) > 1:
            return PackageRef("local", args[1], None, "local", "local", " ".join(args))
        if args and args[0].startswith("-"):
            return PackageRef("local", server.command, None, "local", "local", " ".join(args))
        script = args[0] if args else ""
        exists = False
        if script:
            candidate = Path(script)
            if candidate.is_absolute():
                exists = candidate.exists()
            else:
                bases = [Path(server.source_file).parent, Path.cwd()]
                if server.cwd:
                    bases.insert(0, Path(server.cwd))
                exists = any((base / script).exists() for base in bases)
        return PackageRef("local", script or command, None, "local", "local" if exists else "unknown", " ".join(args))

    return PackageRef("unknown", server.command, None, "unknown", "unknown", server.command)


def version_tuple(version: str | None) -> tuple[int, ...] | None:
    if not version:
        return None
    cleaned = version.strip().lstrip("v=")
    match = re.match(r"^(\d+(?:\.\d+)*)", cleaned)
    if not match:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def version_lt(left: str | None, right: str | None) -> bool | None:
    left_tuple, right_tuple = version_tuple(left), version_tuple(right)
    if left_tuple is None or right_tuple is None:
        return None
    length = max(len(left_tuple), len(right_tuple))
    left_tuple += (0,) * (length - len(left_tuple))
    right_tuple += (0,) * (length - len(right_tuple))
    return left_tuple < right_tuple


def _compare_versions(left: str, right: str) -> int | None:
    left_tuple, right_tuple = version_tuple(left), version_tuple(right)
    if left_tuple is None or right_tuple is None:
        return None
    length = max(len(left_tuple), len(right_tuple))
    left_tuple += (0,) * (length - len(left_tuple))
    right_tuple += (0,) * (length - len(right_tuple))
    return (left_tuple > right_tuple) - (left_tuple < right_tuple)


def satisfies(version: str | None, constraint: str) -> bool:
    """Small helper for the bundled advisory set (``*``, ``<``, ``<=``, ``=``, ``>=``)."""
    constraint = (constraint or "*").strip()
    if constraint in {"*", "", "all"}:
        return True
    if version is None:
        return False
    for alternative in constraint.split("||"):
        parts = [part.strip() for part in alternative.split(",") if part.strip()]
        if not parts:
            continue
        matched_all = True
        for part in parts:
            match = re.match(r"^(<=|>=|<|>|==|=)?\s*(.+)$", part)
            if not match:
                matched_all = False
                break
            operator, target = match.group(1) or "=", match.group(2).strip()
            comparison = _compare_versions(version, target)
            if comparison is None:
                matched_all = False
                break
            checks = {
                "=": comparison == 0,
                "==": comparison == 0,
                "<": comparison < 0,
                "<=": comparison <= 0,
                ">": comparison > 0,
                ">=": comparison >= 0,
            }
            if not checks[operator]:
                matched_all = False
                break
        if matched_all:
            return True
    return False


def remote_host(server: ServerSpec) -> str | None:
    if not server.url:
        return None
    parsed = urlparse(server.url)
    return parsed.hostname
