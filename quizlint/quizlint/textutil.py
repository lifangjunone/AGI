"""Deterministic text analysis helpers (no NLP models, no network)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

__all__ = [
    "Readability",
    "BLOOM_LEVELS",
    "BLOOM_RANK",
    "BLOOM_ALIASES",
    "BLOOM_VERBS",
    "normalize_text",
    "normalize_stem",
    "tokens",
    "content_tokens",
    "jaccard",
    "similarity",
    "closest_match",
    "contains_token_run",
    "syllables",
    "readability",
    "visible_text",
    "negation_cues",
    "vague_quantifiers",
    "infer_bloom",
]

BLOOM_LEVELS: Tuple[str, ...] = ("remember", "understand", "apply", "analyze", "evaluate", "create")
BLOOM_RANK: Dict[str, int] = {name: index + 1 for index, name in enumerate(BLOOM_LEVELS)}
BLOOM_ALIASES: Dict[str, str] = {
    "remember": "remember",
    "knowledge": "remember",
    "recall": "remember",
    "understand": "understand",
    "comprehension": "understand",
    "apply": "apply",
    "application": "apply",
    "analyze": "analyze",
    "analyse": "analyze",
    "analysis": "analyze",
    "evaluate": "evaluate",
    "evaluation": "evaluate",
    "create": "create",
    "synthesis": "create",
    "creation": "create",
}

BLOOM_VERBS: Dict[str, Tuple[str, ...]] = {
    "remember": (
        "define", "list", "name", "recall", "identify", "state", "label",
        "match", "recognize", "spell", "memorize", "repeat",
    ),    "understand": (
        "explain", "describe", "summarize", "summarise", "classify",
        "interpret", "paraphrase", "discuss", "illustrate", "restate",
    ),
    "apply": (
        "apply", "solve", "use", "compute", "calculate", "demonstrate",
        "implement", "measure", "complete", "show", "operate",
    ),
    "analyze": (
        "analyze", "analyse", "compare", "contrast", "differentiate",
        "examine", "infer", "categorize", "categorise", "investigate",
        "distinguish", "organize", "deconstruct",
    ),
    "evaluate": (
        "evaluate", "judge", "critique", "justify", "assess", "argue",
        "defend", "prioritize", "recommend", "decide", "rank", "rate",
    ),
    "create": (
        "create", "design", "compose", "construct", "develop", "formulate",
        "plan", "produce", "write", "invent", "generate", "devise",
    ),
}
_VERB_TO_LEVEL: Dict[str, str] = {
    verb: level for level, verbs in BLOOM_VERBS.items() for verb in verbs
}

_STOPWORDS: Set[str] = {
    "a", "an", "the", "and", "or", "but", "if", "then", "than", "that", "this",
    "these", "those", "of", "in", "on", "at", "to", "for", "from", "with",
    "by", "as", "is", "are", "was", "were", "be", "been", "being", "do",
    "does", "did", "has", "have", "had", "it", "its", "they", "them", "their",
    "we", "you", "your", "he", "she", "his", "her", "i", "not", "no", "can",
    "could", "should", "would", "will", "may", "might", "must", "which",
    "what", "who", "whom", "whose", "when", "where", "why", "how", "all",
    "any", "both", "each", "more", "most", "some", "such", "only", "very",
    "into", "about", "over", "under", "between", "during", "after", "before",
    "also", "there", "here", "up", "down", "out", "off", "again", "further",
    "once", "so", "because", "while", "although", "though", "upon", "per",
}

_TOKEN_RE = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)?", re.UNICODE)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_TAG_RE = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)

_NEGATION_RE = re.compile(
    r"\b(?:not|never|no|none|nobody|nothing|neither|nor|without|except|excluding|cannot)\b"
    r"|\b[a-z]+n't\b",
    re.IGNORECASE,
)
_VAGUE_FREQ_RE = re.compile(
    r"\b(?:often|usually|rarely|seldom|sometimes|frequently|generally|occasionally)\b",
    re.IGNORECASE,
)
_VAGUE_QTY_RE = re.compile(
    r"\b(?:some|many|most|several|few)\s+(?:of\s+(?:the\s+)?)?[A-Za-z][A-Za-z'\u2019-]*s\b",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:
    """Casefold, unify whitespace and strip edge punctuation."""
    text = unicodedata.normalize("NFKC", text or "")
    text = (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u201e", '"')
    )
    text = re.sub(r"\s+", " ", text).strip().casefold()
    text = text.strip(" \t\"'`.,;:!?()[]{}")
    return text


def normalize_stem(text: str) -> str:
    """Normalisation used for duplicate detection (keeps inner punctuation)."""
    return normalize_text(text)


def tokens(text: str) -> List[str]:
    return [match.group(0).casefold() for match in _TOKEN_RE.finditer(text or "")]


def content_tokens(text: str) -> List[str]:
    return [token for token in tokens(text) if token not in _STOPWORDS and len(token) > 1]


def jaccard(left: Iterable[str], right: Iterable[str]) -> float:
    left_items = tokens(left) if isinstance(left, str) else left
    right_items = tokens(right) if isinstance(right, str) else right
    left_set, right_set = set(left_items), set(right_items)
    if not left_set and not right_set:
        return 1.0
    if not left_set or not right_set:
        return 0.0
    return len(left_set & right_set) / len(left_set | right_set)


def similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, normalize_text(left), normalize_text(right)).ratio()


def closest_match(value: str, candidates: Sequence[str]) -> Optional[Tuple[str, float]]:
    best: Optional[Tuple[str, float]] = None
    for candidate in candidates:
        score = similarity(value, candidate)
        if best is None or score > best[1]:
            best = (candidate, score)
    return best


def contains_token_run(shorter: str, longer: str) -> bool:
    """True when ``shorter`` appears as a contiguous token run inside ``longer``.

    A single-token run is allowed, so "Paris" is contained in "Paris, France";
    this is a classic test-wiseness cue.
    """
    short_tokens = tokens(shorter)
    long_tokens = tokens(longer)
    if not short_tokens or len(short_tokens) >= len(long_tokens):
        return False
    width = len(short_tokens)
    for start in range(len(long_tokens) - width + 1):
        if long_tokens[start : start + width] == short_tokens:
            return True
    return False


def visible_text(text: str) -> str:
    """Strip markup/URLs so readability is measured on what learners read."""
    text = _IMAGE_RE.sub(lambda match: match.group(1) or " ", text or "")
    text = _LINK_RE.sub(lambda match: match.group(1), text)
    text = _URL_RE.sub(" ", text)
    text = _TAG_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def _words(text: str) -> List[str]:
    return [word for word in _TOKEN_RE.findall(visible_text(text)) if re.search(r"[A-Za-z]", word)]


def syllables(word: str) -> int:
    """Heuristic English syllable count, good enough for readability screening."""
    word = re.sub(r"[^a-z]", "", word.casefold())
    if not word:
        return 0
    if len(word) <= 3:
        return 1
    groups = re.findall(r"[aeiouy]+", word)
    count = len(groups)
    if word.endswith("e") and not word.endswith(("le", "ee", "ye")) and count > 1:
        count -= 1
    if word.endswith("ed") and not word.endswith(("ted", "ded")) and count > 1:
        count -= 1
    return max(1, count)


@dataclass(frozen=True)
class Readability:
    words: int
    sentences: int
    syllable_count: int
    grade_level: float
    reading_ease: float

    def as_dict(self) -> Dict[str, float]:
        return {
            "words": self.words,
            "sentences": self.sentences,
            "syllables": self.syllable_count,
            "grade_level": round(self.grade_level, 2),
            "reading_ease": round(self.reading_ease, 2),
        }


def readability(text: str) -> Readability:
    words = _words(text)
    word_count = len(words)
    sentence_count = max(1, len([part for part in _SENTENCE_SPLIT_RE.split(visible_text(text)) if part.strip()]))
    if word_count == 0:
        return Readability(0, sentence_count, 0, 0.0, 100.0)
    syllable_count = sum(syllables(word) for word in words)
    grade = 0.39 * (word_count / sentence_count) + 11.8 * (syllable_count / word_count) - 15.59
    ease = 206.835 - 1.015 * (word_count / sentence_count) - 84.6 * (syllable_count / word_count)
    return Readability(
        words=word_count,
        sentences=sentence_count,
        syllable_count=syllable_count,
        grade_level=max(0.0, grade),
        reading_ease=max(0.0, min(100.0, ease)),
    )


def negation_cues(text: str) -> List[str]:
    cues: List[str] = []
    for match in _NEGATION_RE.finditer(text or ""):
        phrase = match.group(0)
        tail = text[match.end() : match.end() + 6].lower()
        if phrase.lower() == "not" and tail.startswith(" only"):
            continue
        cues.append(phrase)
    return cues


def vague_quantifiers(text: str) -> List[str]:
    found = [match.group(0) for match in _VAGUE_FREQ_RE.finditer(text or "")]
    found.extend(match.group(0) for match in _VAGUE_QTY_RE.finditer(text or ""))
    return found


def infer_bloom(stem: str) -> Tuple[Optional[str], List[str], str]:
    """Infer the cognitive demand of a stem.

    Returns ``(level, verbs, confidence)`` where confidence is ``"high"`` for an
    explicit imperative task verb, ``"low"`` for a short definitional question,
    and ``""`` when no signal was found.
    """
    words = tokens(stem)
    if not words:
        return None, [], ""
    first = words[0]
    verbs: List[str] = []
    if first in _VERB_TO_LEVEL:
        verbs.append(first)
        # Capture coordinated directives such as "Evaluate ... and justify".
        for index, word in enumerate(words[1:], start=1):
            if word in _VERB_TO_LEVEL and index < 12 and words[index - 1] in ("and", "then"):
                verbs.append(word)
        level = max((_VERB_TO_LEVEL[verb] for verb in verbs), key=lambda name: BLOOM_RANK[name])
        return level, verbs, "high"

    cleaned = re.sub(r"[^a-z0-9\s']", " ", stem.casefold())
    if re.match(r"^(what|which|who|whom|when|where|how many|how much)\b", cleaned):
        if len(words) <= 20 and not re.search(r"\b(best|why|justify|evaluate|critique)\b", cleaned):
            return "remember", [], "low"
    return None, [], ""
