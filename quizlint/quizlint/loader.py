"""Loading JSON/YAML quiz banks with clear error messages."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Optional, TextIO

from .model import Bank, BankFormatError, normalize_bank
from .yamlish import YamlError, parse_yaml

__all__ = ["LoadError", "load_bank", "load_bank_text", "detect_format"]


class LoadError(ValueError):
    """A bank file could not be read or parsed."""

    def __init__(self, message: str, path: str = "") -> None:
        self.path = path
        text = "%s: %s" % (path, message) if path else message
        super().__init__(text)


def detect_format(path: str, text: str) -> str:
    suffix = Path(path).suffix.casefold() if path and path != "-" else ""
    if suffix == ".json":
        return "json"
    if suffix in (".yaml", ".yml"):
        return "yaml"
    stripped = text.lstrip("\ufeff \t\r\n")
    if stripped.startswith(("{", "[")):
        return "json"
    return "yaml"


def _parse_json(text: str, source: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise LoadError(
            "invalid JSON at line %d, column %d: %s" % (exc.lineno, exc.colno, exc.msg),
            source,
        ) from exc


def load_bank_text(text: str, source: str = "<memory>", fmt: Optional[str] = None) -> Bank:
    if not text or not text.strip():
        raise LoadError("the file is empty", source)
    chosen = fmt or detect_format(source, text)
    try:
        if chosen == "json":
            data = _parse_json(text, source)
        elif chosen == "yaml":
            try:
                data = parse_yaml(text)
            except YamlError as exc:
                raise LoadError("invalid YAML: %s" % exc, source) from exc
        else:
            raise LoadError("unsupported format %r (use json or yaml)" % chosen, source)
    except LoadError:
        raise
    except Exception as exc:  # defensive: never leak a raw traceback to users
        raise LoadError("could not parse bank: %s" % exc, source) from exc

    try:
        bank = normalize_bank(data, path=source, fmt=chosen)
    except BankFormatError as exc:
        raise LoadError(str(exc), source) from exc
    return bank


def load_bank(path: str, stdin: Optional[TextIO] = None) -> Bank:
    if path == "-":
        stream = stdin or sys.stdin
        return load_bank_text(stream.read(), source="<stdin>")
    if not os.path.exists(path):
        raise LoadError("file not found", path)
    if os.path.isdir(path):
        raise LoadError("expected a file, got a directory", path)
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise LoadError("cannot read file: %s" % exc, path) from exc
    except UnicodeDecodeError as exc:
        raise LoadError("file is not valid UTF-8: %s" % exc, path) from exc
    return load_bank_text(text, source=path)
