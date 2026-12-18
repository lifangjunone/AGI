"""A small, dependency-free YAML subset parser.

QuizLint needs to read YAML quiz banks without pulling in PyYAML, so this
module implements the subset of YAML 1.2 that quiz banks realistically use:

* block mappings and block sequences, nested arbitrarily
* inline mappings/sequences (``{a: 1}`` / ``[a, b]``), including nested forms
* plain, single-quoted and double-quoted scalars
* literal (``|``) and folded (``>``) block scalars with ``-``/``+`` chomping
* comments, ``---`` document start and ``...`` document end markers
* booleans (true/false/yes/no), null (~, null), integers and floats

Deliberately unsupported (a clear error is raised instead of guessing):
anchors/aliases, tags, merge keys, complex ``?`` keys, multiple documents and
block scalar indentation indicators. Multi-line plain scalars must use a block
scalar.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

__all__ = ["YamlError", "parse_yaml", "load_yaml"]

_INT_RE = re.compile(r"^[-+]?(?:0|[1-9][0-9]*)$")
_FLOAT_RE = re.compile(r"^[-+]?(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?$")
_SCI_RE = re.compile(r"^[-+]?[0-9]+[eE][-+]?[0-9]+$")


class YamlError(ValueError):
    """Raised when the YAML subset parser cannot understand the input."""

    def __init__(self, message: str, line: Optional[int] = None) -> None:
        self.message = message
        self.line = line
        prefix = "line %d: " % line if line else ""
        super().__init__(prefix + message)


class _Line:
    __slots__ = ("indent", "content", "number", "raw")

    def __init__(self, indent: int, content: str, number: int, raw: str) -> None:
        self.indent = indent
        self.content = content
        self.number = number
        self.raw = raw


def _leading_spaces(raw: str, number: int) -> int:
    count = 0
    for char in raw:
        if char == " ":
            count += 1
        elif char == "\t":
            raise YamlError("tab characters are not allowed in indentation", number)
        else:
            break
    return count


def _strip_comment(text: str) -> str:
    """Remove a trailing comment, respecting quoted strings."""
    quote: Optional[str] = None
    index = 0
    while index < len(text):
        char = text[index]
        if quote == '"':
            if char == "\\":
                index += 2
                continue
            if char == '"':
                quote = None
        elif quote == "'":
            if char == "'":
                if index + 1 < len(text) and text[index + 1] == "'":
                    index += 2
                    continue
                quote = None
        else:
            if char in ("'", '"'):
                quote = char
            elif char == "#" and (index == 0 or text[index - 1] in " \t"):
                return text[:index].rstrip()
        index += 1
    return text.rstrip()


def _is_seq_item(content: str) -> bool:
    return content == "-" or content.startswith("- ")


def _split_key(text: str) -> Optional[Tuple[str, str]]:
    """Split ``key: value`` at the first top-level colon.

    Returns ``(key, value)`` or ``None`` when the line is not a mapping entry.
    A mapping colon must be followed by whitespace or end-of-line, so URLs and
    ``12:30`` remain plain scalars.
    """
    quote: Optional[str] = None
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if quote == '"':
            if char == "\\":
                index += 2
                continue
            if char == '"':
                quote = None
        elif quote == "'":
            if char == "'":
                if index + 1 < len(text) and text[index + 1] == "'":
                    index += 2
                    continue
                quote = None
        else:
            if char in ("'", '"'):
                quote = char
            elif char in "[{":
                depth += 1
            elif char in "]}":
                depth -= 1
            elif char == ":" and depth == 0:
                following = text[index + 1 : index + 2]
                if following == "" or following in " \t":
                    return text[:index].strip(), text[index + 1 :].strip()
        index += 1
    return None


def _parse_quoted(text: str, line: int) -> str:
    quote = text[0]
    if len(text) < 2 or not text.endswith(quote):
        raise YamlError("unterminated quoted string", line)
    body = text[1:-1]
    if quote == '"':
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Fall back to a permissive unescape for YAML-only escapes.
            return (
                body.replace("\\n", "\n")
                .replace("\\t", "\t")
                .replace('\\"', '"')
                .replace("\\\\", "\\")
            )
    return body.replace("''", "'")


def _parse_plain_scalar(text: str) -> Any:
    text = text.strip()
    lowered = text.lower()
    if lowered in ("null", "~", ""):
        return None
    if lowered in ("true", "yes"):
        return True
    if lowered in ("false", "no"):
        return False
    if _INT_RE.match(text):
        try:
            return int(text)
        except ValueError:  # pragma: no cover - regex already guards
            return text
    if _FLOAT_RE.match(text) or _SCI_RE.match(text):
        try:
            return float(text)
        except ValueError:  # pragma: no cover
            return text
    return text


class _FlowParser:
    def __init__(self, text: str, line: int) -> None:
        self.text = text
        self.pos = 0
        self.line = line

    def parse(self) -> Any:
        value = self._value()
        self._ws()
        if self.pos != len(self.text):
            raise YamlError(
                "unexpected trailing characters in flow value: %r" % self.text[self.pos :],
                self.line,
            )
        return value

    def _ws(self) -> None:
        while self.pos < len(self.text) and self.text[self.pos] in " \t":
            self.pos += 1

    def _value(self) -> Any:
        self._ws()
        if self.pos >= len(self.text):
            return None
        char = self.text[self.pos]
        if char == "[":
            return self._sequence()
        if char == "{":
            return self._mapping()
        if char in ("'", '"'):
            return self._quoted()
        return _parse_plain_scalar(self._plain(",]}"))

    def _quoted(self) -> str:
        quote = self.text[self.pos]
        start = self.pos
        self.pos += 1
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if quote == '"' and char == "\\":
                self.pos += 2
                continue
            if char == quote:
                if quote == "'" and self.pos + 1 < len(self.text) and self.text[self.pos + 1] == "'":
                    self.pos += 2
                    continue
                self.pos += 1
                return _parse_quoted(self.text[start : self.pos], self.line)
            self.pos += 1
        raise YamlError("unterminated quoted string in flow value", self.line)

    def _plain(self, stop_chars: str) -> str:
        start = self.pos
        while self.pos < len(self.text) and self.text[self.pos] not in stop_chars:
            self.pos += 1
        return self.text[start : self.pos].strip()

    def _sequence(self) -> List[Any]:
        self.pos += 1  # [
        items: List[Any] = []
        self._ws()
        if self.pos < len(self.text) and self.text[self.pos] == "]":
            self.pos += 1
            return items
        while True:
            items.append(self._value())
            self._ws()
            if self.pos >= len(self.text):
                raise YamlError("unterminated flow sequence", self.line)
            char = self.text[self.pos]
            if char == ",":
                self.pos += 1
                self._ws()
                if self.pos < len(self.text) and self.text[self.pos] == "]":
                    self.pos += 1
                    return items
                continue
            if char == "]":
                self.pos += 1
                return items
            raise YamlError("expected ',' or ']' in flow sequence", self.line)

    def _mapping(self) -> Dict[str, Any]:
        self.pos += 1  # {
        result: Dict[str, Any] = {}
        self._ws()
        if self.pos < len(self.text) and self.text[self.pos] == "}":
            self.pos += 1
            return result
        while True:
            self._ws()
            if self.pos < len(self.text) and self.text[self.pos] in ("'", '"'):
                key = self._quoted()
            else:
                key = self._plain(":,}")
            key = str(key).strip()
            self._ws()
            if self.pos >= len(self.text) or self.text[self.pos] != ":":
                raise YamlError("expected ':' in flow mapping", self.line)
            self.pos += 1
            if key in result:
                raise YamlError("duplicate key %r in flow mapping" % key, self.line)
            result[key] = self._value()
            self._ws()
            if self.pos >= len(self.text):
                raise YamlError("unterminated flow mapping", self.line)
            char = self.text[self.pos]
            if char == ",":
                self.pos += 1
                self._ws()
                if self.pos < len(self.text) and self.text[self.pos] == "}":
                    self.pos += 1
                    return result
                continue
            if char == "}":
                self.pos += 1
                return result
            raise YamlError("expected ',' or '}' in flow mapping", self.line)


class _Parser:
    def __init__(self, text: str) -> None:
        if text.startswith("\ufeff"):
            text = text[1:]
        self.lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        self.index = 0

    # -- line helpers -------------------------------------------------
    def _line_at(self, index: int) -> Optional[_Line]:
        raw = self.lines[index]
        stripped_raw = _strip_comment(raw)
        content = stripped_raw.strip()
        if content == "" or content in ("---", "...") or content.startswith("--- "):
            return None
        indent = _leading_spaces(stripped_raw, index + 1)
        return _Line(indent, content, index + 1, raw)

    def _peek(self) -> Optional[_Line]:
        while self.index < len(self.lines):
            line = self._line_at(self.index)
            if line is not None:
                return line
            self.index += 1
        return None

    # -- blocks -------------------------------------------------------
    def parse(self) -> Any:
        line = self._peek()
        if line is None:
            raise YamlError("empty YAML document")
        node = self._parse_node(line.indent)
        if self._peek() is not None:
            extra = self._peek()
            raise YamlError("unexpected content %r" % extra.content, extra.number)  # type: ignore[union-attr]
        return node

    def _parse_node(self, indent: int) -> Any:
        line = self._peek()
        if line is None:
            return None
        if line.indent != indent:
            raise YamlError("unexpected indentation", line.number)
        if _is_seq_item(line.content):
            return self._parse_sequence(indent)
        if _split_key(line.content) is None:
            # A bare scalar document is valid YAML, though not a valid bank.
            self.index += 1
            return self._parse_scalar_text(line.content, line.number)
        return self._parse_mapping(indent)

    def _parse_mapping(self, indent: int) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        while True:
            line = self._peek()
            if line is None or line.indent < indent:
                break
            if line.indent > indent:
                raise YamlError("unexpected indentation", line.number)
            if _is_seq_item(line.content):
                break
            split = _split_key(line.content)
            if split is None:
                raise YamlError("expected 'key: value'", line.number)
            key_text, rest = split
            if not key_text:
                raise YamlError("empty mapping key", line.number)
            if key_text.startswith(("&", "*", "!")):
                raise YamlError("anchors, aliases and tags are not supported", line.number)
            key = _parse_quoted(key_text, line.number) if key_text[0] in ("'", '"') else key_text
            key = str(key)
            if key in result:
                raise YamlError("duplicate key %r" % key, line.number)
            self.index += 1
            if rest == "":
                result[key] = self._parse_child(indent)
            elif rest[0] in ("|", ">"):
                result[key] = self._parse_block_scalar(indent, rest, line.number)
            else:
                result[key] = self._parse_scalar_text(rest, line.number)
        return result

    def _parse_child(self, parent_indent: int) -> Any:
        line = self._peek()
        if line is None:
            return None
        if line.indent > parent_indent:
            return self._parse_node(line.indent)
        if line.indent == parent_indent and _is_seq_item(line.content):
            return self._parse_sequence(parent_indent)
        return None

    def _parse_sequence(self, indent: int) -> List[Any]:
        items: List[Any] = []
        while True:
            line = self._peek()
            if line is None or line.indent != indent or not _is_seq_item(line.content):
                break
            content = line.content[1:].lstrip(" ")
            column = indent + (len(line.content) - len(content))
            if content == "":
                self.index += 1
                child = self._peek()
                if child is not None and child.indent > indent:
                    items.append(self._parse_node(child.indent))
                else:
                    items.append(None)
                continue
            if content[0] in ("|", ">"):
                self.index += 1
                items.append(self._parse_block_scalar(indent, content, line.number))
                continue
            if _is_seq_item(content):
                raise YamlError("nested inline sequences are not supported", line.number)
            if _split_key(content) is not None:
                # Re-indent the mapping entry to its true column so that the
                # regular mapping parser can handle nested values and siblings.
                self.lines[self.index] = " " * column + content
                items.append(self._parse_mapping(column))
                continue
            self.index += 1
            items.append(self._parse_scalar_text(content, line.number))
        return items

    def _parse_scalar_text(self, text: str, line: int) -> Any:
        text = text.strip()
        if text.startswith(("&", "*", "!")):
            raise YamlError("anchors, aliases and tags are not supported", line)
        if text[0] in ("'", '"'):
            if not text.endswith(text[0]) or len(text) < 2:
                raise YamlError("unterminated quoted string", line)
            return _parse_quoted(text, line)
        if text[0] in ("[", "{"):
            return _FlowParser(text, line).parse()
        return _parse_plain_scalar(text)

    def _parse_block_scalar(self, parent_indent: int, indicator: str, line: int) -> str:
        style = indicator[0]
        header = indicator[1:].strip()
        chomp = "clip"
        for char in header:
            if char == "-":
                chomp = "strip"
            elif char == "+":
                chomp = "keep"
            else:
                raise YamlError(
                    "unsupported block scalar header %r (indentation indicators are not supported)"
                    % indicator,
                    line,
                )
        collected: List[str] = []
        while self.index < len(self.lines):
            raw = self.lines[self.index]
            if raw.strip() == "":
                collected.append("")
                self.index += 1
                continue
            indent = _leading_spaces(raw, self.index + 1)
            if indent <= parent_indent:
                break
            collected.append(raw)
            self.index += 1
        non_empty_indents = [
            _leading_spaces(raw, line) for raw in collected if raw.strip() != ""
        ]
        if not non_empty_indents:
            return ""
        block_indent = min(non_empty_indents)
        dedented = [raw[block_indent:] if raw.strip() else "" for raw in collected]
        if style == "|":
            text = "\n".join(dedented)
        else:
            pieces: List[str] = []
            previous_text = False
            for entry in dedented:
                if entry.strip() == "":
                    pieces.append("\n")
                    previous_text = False
                else:
                    if previous_text:
                        pieces.append(" " + entry.lstrip())
                    else:
                        pieces.append(entry.lstrip())
                    previous_text = True
            text = "".join(pieces)
        if chomp == "strip":
            return text.rstrip("\n")
        if chomp == "keep":
            return text + "\n" if text else text
        return (text.rstrip("\n") + "\n") if text else ""


def parse_yaml(text: str) -> Any:
    """Parse YAML text into Python objects."""
    if not isinstance(text, str):
        raise TypeError("parse_yaml expects str")
    return _Parser(text).parse()


def load_yaml(stream: Any) -> Any:
    """Parse YAML from a file-like object."""
    return parse_yaml(stream.read())
