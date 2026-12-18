"""Quiz bank data model and normalisation.

The loader accepts a deliberately forgiving schema: options may be plain
strings or objects, answer keys may be letters, 1-based indexes, 0-based
indexes, booleans, answer texts or lists of those. Normalisation happens once,
so every rule sees the same predictable representation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .textutil import BLOOM_ALIASES, closest_match, normalize_text

__all__ = [
    "CHOICE_TYPES",
    "QUESTION_TYPES",
    "ImageRef",
    "Option",
    "Question",
    "Bank",
    "BankFormatError",
    "normalize_bank",
    "option_keys",
]

CHOICE_TYPES = ("single_choice", "multiple_choice", "true_false")
QUESTION_TYPES = CHOICE_TYPES + ("short_answer",)

_TYPE_ALIASES = {
    "single": "single_choice",
    "single_choice": "single_choice",
    "single-choice": "single_choice",
    "singlechoice": "single_choice",
    "one_answer": "single_choice",
    "one-answer": "single_choice",
    "mcq": "single_choice",
    "multiple": "multiple_choice",
    "multiple_choice": "multiple_choice",
    "multiple-choice": "multiple_choice",
    "multiplechoice": "multiple_choice",
    "multi": "multiple_choice",
    "multi_select": "multiple_choice",
    "multi-select": "multiple_choice",
    "multi_select_question": "multiple_choice",
    "select_all": "multiple_choice",
    "checkbox": "multiple_choice",
    "true_false": "true_false",
    "true-false": "true_false",
    "truefalse": "true_false",
    "tf": "true_false",
    "boolean": "true_false",
    "short_answer": "short_answer",
    "short-answer": "short_answer",
    "open": "short_answer",
    "open_ended": "short_answer",
    "free_response": "short_answer",
    "free-response": "short_answer",
    "essay": "short_answer",
}

_IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(
    r"""([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))"""
)
_IMG_MARKDOWN_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")

_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class BankFormatError(ValueError):
    """Raised when a bank document cannot be interpreted at all."""


@dataclass(frozen=True)
class ImageRef:
    src: str
    alt: Optional[str]
    where: str
    has_alt_attribute: bool = True


@dataclass(frozen=True)
class Option:
    key: str
    text: str
    index: int
    image: Optional[ImageRef] = None


@dataclass
class Question:
    index: int
    id: str
    type: str
    type_raw: str
    stem: str
    options: List[Option]
    answer_raw: Any
    answer_keys: List[str]
    answer_texts: List[str]
    answer_unresolved: Optional[str]
    answer_detail: str
    explanation: str
    bloom_raw: str
    bloom: Optional[str]
    bloom_invalid: bool
    difficulty: str
    grade: Optional[float]
    tags: List[str]
    images: List[ImageRef]
    metadata: Dict[str, Any]
    malformed: Optional[str] = None
    missing_id: bool = False
    option_raw: Any = None
    source: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_choice(self) -> bool:
        return self.type in CHOICE_TYPES

    @property
    def option_texts(self) -> List[str]:
        return [option.text for option in self.options]

    def option_by_key(self, key: str) -> Optional[Option]:
        lowered = key.casefold()
        for option in self.options:
            if option.key.casefold() == lowered:
                return option
        return None

    def label(self) -> str:
        return "%s (%s)" % (self.id, self.type.replace("_", " "))


@dataclass
class Bank:
    title: str
    path: str
    format: str
    questions: List[Question]
    grade: Optional[float]
    language: str
    metadata: Dict[str, Any]
    raw: Any = None

    def __len__(self) -> int:
        return len(self.questions)


def option_keys(count: int) -> List[str]:
    """Return stable option labels: A..Z, then A1..Z1, A2.."""
    keys: List[str] = []
    for index in range(count):
        cycle, position = divmod(index, 26)
        keys.append(_LETTERS[position] + ("" if cycle == 0 else str(cycle)))
    return keys


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _as_float(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def _first(data: Dict[str, Any], names: Sequence[str], default: Any = None) -> Any:
    for name in names:
        if name in data and data[name] is not None:
            return data[name]
    return default


def _image_from_mapping(raw: Any, where: str) -> Optional[ImageRef]:
    if isinstance(raw, str) and raw.strip():
        return ImageRef(src=raw.strip(), alt=None, where=where, has_alt_attribute=False)
    if isinstance(raw, dict):
        src = _as_text(_first(raw, ("src", "url", "path", "href", "image")))
        if not src:
            return None
        if "alt" in raw:
            return ImageRef(src=src, alt=_as_text(raw.get("alt")), where=where, has_alt_attribute=True)
        return ImageRef(src=src, alt=None, where=where, has_alt_attribute=False)
    return None


def _images_in_text(text: str, where: str) -> Tuple[List[ImageRef], str]:
    found: List[ImageRef] = []

    def markdown(match: re.Match) -> str:
        found.append(
            ImageRef(src=match.group(2), alt=match.group(1), where=where, has_alt_attribute=True)
        )
        return match.group(1) or " "

    stripped = _IMG_MARKDOWN_RE.sub(markdown, text or "")

    def tag(match: re.Match) -> str:
        attrs = {
            (m.group(1) or "").lower(): m.group(2) if m.group(2) is not None else (m.group(3) or m.group(4) or "")
            for m in _ATTR_RE.finditer(match.group(0))
        }
        src = _as_text(attrs.get("src"))
        if src:
            has_alt = "alt" in attrs
            found.append(
                ImageRef(src=src, alt=_as_text(attrs.get("alt")) if has_alt else None, where=where, has_alt_attribute=has_alt)
            )
        return " "

    stripped = _IMG_TAG_RE.sub(tag, stripped)
    return found, stripped


def _parse_options(raw_options: Any, qtype: str) -> List[Option]:
    entries: List[Any] = []
    if isinstance(raw_options, dict):
        for key, value in raw_options.items():
            if isinstance(value, dict):
                entry = dict(value)
                entry.setdefault("key", str(key))
                entries.append(entry)
            else:
                entries.append({"key": str(key), "text": value})
    elif isinstance(raw_options, list):
        entries = raw_options
    elif raw_options is not None:
        raise ValueError("options must be a list or a mapping")

    options: List[Option] = []
    parsed: List[Tuple[str, str, Optional[ImageRef]]] = []
    reserved_keys = set()
    for entry in entries:
        image: Optional[ImageRef] = None
        explicit_key = ""
        if isinstance(entry, dict):
            text = _as_text(_first(entry, ("text", "label", "content", "value", "option")))
            explicit_key = _as_text(_first(entry, ("key", "id", "letter"), "")).upper()
            image = _image_from_mapping(_first(entry, ("image", "img", "picture")), "option")
            if "image_alt" in entry and image is not None:
                image = ImageRef(src=image.src, alt=_as_text(entry.get("image_alt")), where="option", has_alt_attribute=True)
        else:
            text = _as_text(entry)
        if explicit_key and explicit_key not in reserved_keys:
            reserved_keys.add(explicit_key)
        else:
            explicit_key = ""
        parsed.append((text, explicit_key, image))

    used_keys = set()
    for text, explicit_key, image in parsed:
        key = explicit_key if explicit_key and explicit_key not in used_keys else ""
        if not key:
            key = next(
                candidate
                for candidate in option_keys(len(entries) + 26)
                if candidate not in used_keys and candidate not in reserved_keys
            )
        used_keys.add(key)
        options.append(Option(key=key, text=text, index=len(options), image=image))

    if qtype == "true_false" and not options:
        options = [
            Option(key="A", text="True", index=0),
            Option(key="B", text="False", index=1),
        ]
    return options


def _resolve_answer(
    raw: Any, options: Sequence[Option], qtype: str
) -> Tuple[List[str], List[str], Optional[str], str]:
    """Return (keys, texts, problem, detail).

    ``problem`` is one of ``missing``, ``invalid_key``, ``text_mismatch``,
    ``unsupported`` or ``None``.
    """
    if raw is None or raw == "" or raw == []:
        return [], [], "missing", "No answer key is present."
    entries = list(raw) if isinstance(raw, (list, tuple, set)) else [raw]
    if not entries:
        return [], [], "missing", "The answer list is empty."

    keys: List[str] = []
    texts: List[str] = []
    problems: List[Tuple[str, str]] = []
    option_texts = [option.text for option in options]

    def add_key(key: str, detail_source: str) -> None:
        option = next((item for item in options if item.key.casefold() == key.casefold()), None)
        if option is None:
            problems.append(("invalid_key", "%r is not one of the available keys (%s)." % (detail_source, ", ".join(o.key for o in options))))
            return
        if option.key not in keys:
            keys.append(option.key)
        if option.text not in texts:
            texts.append(option.text)

    for entry in entries:
        if isinstance(entry, bool):
            wanted = "true" if entry else "false"
            match = next((option for option in options if normalize_text(option.text) == wanted), None)
            if match is None:
                problems.append(("unsupported", "Boolean answer %r does not map to a true/false option." % entry))
            else:
                if match.key not in keys:
                    keys.append(match.key)
                if match.text not in texts:
                    texts.append(match.text)
            continue
        if isinstance(entry, int):
            if entry == 0 and options:
                option = options[0]
            elif 1 <= entry <= len(options):
                option = options[entry - 1]
            else:
                problems.append(("invalid_key", "Answer index %d is outside 1..%d." % (entry, len(options))))
                continue
            if option.key not in keys:
                keys.append(option.key)
            if option.text not in texts:
                texts.append(option.text)
            continue
        if not isinstance(entry, str):
            problems.append(("unsupported", "Answer value of type %s is not supported." % type(entry).__name__))
            continue

        value = entry.strip()
        if not value:
            problems.append(("missing", "The answer key contains an empty value."))
            continue
        lowered = value.casefold()
        if lowered in ("true", "false") and qtype == "true_false":
            match = next((option for option in options if normalize_text(option.text) == lowered), None)
            if match is not None:
                if match.key not in keys:
                    keys.append(match.key)
                if match.text not in texts:
                    texts.append(match.text)
                continue

        # Letter list: "A", "A,C", "A; C", "A and C"
        parts = [part.strip() for part in re.split(r"\s*(?:,|;|/|&|\band\b)\s*", value) if part.strip()]
        if parts and all(len(part) == 1 and part.isalpha() for part in parts):
            for part in parts:
                add_key(part.upper(), value)
            continue

        # Numeric string: treat as 1-based index, with 0 mapping to the first option.
        if re.fullmatch(r"\d+", value):
            number = int(value)
            if number == 0 and options:
                option = options[0]
            elif 1 <= number <= len(options):
                option = options[number - 1]
            else:
                problems.append(("invalid_key", "Answer index %s is outside 1..%d." % (value, len(options))))
                continue
            if option.key not in keys:
                keys.append(option.key)
            if option.text not in texts:
                texts.append(option.text)
            continue

        # Answer text (exact, normalised) for choice questions.
        match = next(
            (option for option in options if normalize_text(option.text) == normalize_text(value)),
            None,
        )
        if match is not None:
            if match.key not in keys:
                keys.append(match.key)
            if match.text not in texts:
                texts.append(match.text)
            continue

        if qtype in CHOICE_TYPES:
            best = closest_match(value, option_texts) if option_texts else None
            hint = ""
            if best and best[1] >= 0.4:
                hint = ' Closest option: "%s" (%.0f%% similar).' % (best[0], best[1] * 100)
            problems.append(("text_mismatch", 'No option text matches "%s".%s' % (value, hint)))
        else:
            texts.append(value)

    if problems:
        # Missing keys take precedence, then structurally invalid keys, then text.
        priority = {"missing": 0, "invalid_key": 1, "unsupported": 2, "text_mismatch": 3}
        problems.sort(key=lambda item: priority[item[0]])
        problem, detail = problems[0]
        return keys, texts, problem, detail
    if not keys and qtype in CHOICE_TYPES:
        return [], [], "unsupported", "The answer did not resolve to any option."
    return keys, texts, None, ""


def _normalize_type(raw: Any, has_options: bool, answer_raw: Any) -> Tuple[str, str]:
    raw_text = _as_text(raw)
    if raw_text:
        mapped = _TYPE_ALIASES.get(raw_text.casefold().replace(" ", "_"))
        if mapped:
            return mapped, raw_text
    answer_is_list = isinstance(answer_raw, (list, tuple)) and len(answer_raw) > 1
    if not has_options:
        return "short_answer", raw_text
    if answer_is_list:
        return "multiple_choice", raw_text
    return "single_choice", raw_text


def _normalize_question(raw: Any, index: int) -> Question:
    if not isinstance(raw, dict):
        return Question(
            index=index,
            id="Q%d" % index,
            type="short_answer",
            type_raw="",
            stem="",
            options=[],
            answer_raw=None,
            answer_keys=[],
            answer_texts=[],
            answer_unresolved="missing",
            answer_detail="Question entry is not an object.",
            explanation="",
            bloom_raw="",
            bloom=None,
            bloom_invalid=False,
            difficulty="",
            grade=None,
            tags=[],
            images=[],
            metadata={},
            malformed="Question entry #%d is %s, not an object." % (index, type(raw).__name__),
            source={"raw": raw},
        )

    stem_raw = _first(raw, ("stem", "question", "prompt", "text", "question_text"), "")
    stem = _as_text(stem_raw)
    question_id = _as_text(_first(raw, ("id", "question_id", "qid"), ""))
    missing_id = not bool(question_id)
    if not question_id:
        question_id = "Q%d" % index

    if not stem:
        return Question(
            index=index,
            id=question_id,
            type="short_answer",
            type_raw=_as_text(_first(raw, ("type", "question_type"), "")),
            stem="",
            options=[],
            answer_raw=_first(raw, ("answer", "answer_key", "correct_answer", "correct")),
            answer_keys=[],
            answer_texts=[],
            answer_unresolved="missing",
            answer_detail="Question has no stem.",
            explanation="",
            bloom_raw="",
            bloom=None,
            bloom_invalid=False,
            difficulty="",
            grade=None,
            tags=[],
            images=[],
            metadata={},
            malformed="Question #%d has an empty or missing stem." % index,
            missing_id=missing_id,
            source=raw,
        )

    option_error = ""
    try:
        options = _parse_options(_first(raw, ("options", "choices"), None), "single_choice")
    except ValueError as exc:
        options = []
        option_error = str(exc)

    answer_raw = _first(raw, ("answer", "answer_key", "correct_answer", "correct"))
    qtype, type_raw = _normalize_type(_first(raw, ("type", "question_type"), ""), bool(options), answer_raw)
    if not option_error and qtype == "true_false" and not options:
        options = _parse_options(None, "true_false")

    answer_keys, answer_texts, answer_unresolved, answer_detail = _resolve_answer(answer_raw, options, qtype)

    explanation = _as_text(_first(raw, ("explanation", "rationale", "solution", "why")))
    bloom_raw = _as_text(_first(raw, ("bloom", "bloom_level", "cognitive_level"), ""))
    bloom_key = bloom_raw.casefold().replace(" ", "_").strip()
    bloom = BLOOM_ALIASES.get(bloom_key)
    bloom_invalid = bool(bloom_raw) and bloom is None

    grade = _as_float(_first(raw, ("grade", "grade_level", "target_grade", "reading_grade")))

    tags_raw = _first(raw, ("tags", "topics", "keywords"), [])
    if isinstance(tags_raw, str):
        tags = [part.strip() for part in tags_raw.split(",") if part.strip()]
    elif isinstance(tags_raw, (list, tuple)):
        tags = [_as_text(tag) for tag in tags_raw if _as_text(tag)]
    else:
        tags = []

    images: List[ImageRef] = []
    for field_name in ("image", "images", "figure"):
        raw_image = raw.get(field_name)
        if isinstance(raw_image, list):
            for entry in raw_image:
                image = _image_from_mapping(entry, "stem")
                if image:
                    images.append(image)
        elif raw_image is not None:
            image = _image_from_mapping(raw_image, "stem")
            if image:
                images.append(image)

    for where, text in (("stem", stem), ("explanation", explanation)):
        found, _ = _images_in_text(text, where)
        images.extend(found)
    for option in options:
        if option.image:
            images.append(
                ImageRef(
                    src=option.image.src,
                    alt=option.image.alt,
                    where="option %s" % option.key,
                    has_alt_attribute=option.image.has_alt_attribute,
                )
            )
        found, _ = _images_in_text(option.text, "option %s" % option.key)
        images.extend(found)

    seen = set()
    unique_images: List[ImageRef] = []
    for image in images:
        marker = (image.src, image.where, image.alt)
        if marker not in seen:
            seen.add(marker)
            unique_images.append(image)

    metadata = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}

    malformed = None
    if option_error:
        malformed = "Question %s has invalid options: %s" % (question_id, option_error)

    return Question(
        index=index,
        id=question_id,
        type=qtype,
        type_raw=type_raw,
        stem=stem,
        options=options,
        answer_raw=answer_raw,
        answer_keys=answer_keys,
        answer_texts=answer_texts,
        answer_unresolved=answer_unresolved,
        answer_detail=answer_detail,
        explanation=explanation,
        bloom_raw=bloom_raw,
        bloom=bloom,
        bloom_invalid=bloom_invalid,
        difficulty=_as_text(_first(raw, ("difficulty", "level"), "")),
        grade=grade,
        tags=tags,
        images=unique_images,
        metadata=metadata,
        malformed=malformed,
        missing_id=missing_id,
        option_raw=_first(raw, ("options", "choices"), None),
        source=raw,
    )


def normalize_bank(data: Any, path: str = "<memory>", fmt: str = "json") -> Bank:
    if not isinstance(data, dict):
        raise BankFormatError(
            "A quiz bank must be a mapping with a 'questions' list, got %s." % type(data).__name__
        )
    raw_questions = data.get("questions", data.get("items"))
    if not isinstance(raw_questions, list):
        raise BankFormatError("The bank must contain a 'questions' list.")
    if not raw_questions:
        raise BankFormatError("The bank contains no questions.")

    questions = [_normalize_question(raw, index + 1) for index, raw in enumerate(raw_questions)]
    title = _as_text(_first(data, ("title", "name"), ""))
    if not title:
        title = "Quiz bank"
    grade = _as_float(_first(data, ("grade", "grade_level", "target_grade")))
    language = _as_text(_first(data, ("language", "lang"), "en")) or "en"
    metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
    return Bank(
        title=title,
        path=path,
        format=fmt,
        questions=questions,
        grade=grade,
        language=language,
        metadata=metadata,
        raw=data,
    )
