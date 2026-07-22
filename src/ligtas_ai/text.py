"""Multilingual text helpers shared by retrieval and answer extraction."""

from __future__ import annotations

import re
import unicodedata


TOKEN_RE = re.compile(r"[^\W_]+(?:['’-][^\W_]+)?", re.UNICODE)
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")

# Canonical concepts make the deterministic fallback useful across English,
# Filipino and common Taglish phrases. This is a retrieval aid, not a translator.
CONCEPT_ALIASES = {
    "bagyo": "typhoon",
    "unos": "typhoon",
    "baha": "flood",
    "pagbaha": "flood",
    "lindol": "earthquake",
    "pagyanig": "earthquake",
    "bulkan": "volcano",
    "pagputok": "eruption",
    "abo": "ashfall",
    "pagguho": "landslide",
    "lupa": "land",
    "sunog": "fire",
    "sakuna": "disaster",
    "panganib": "hazard",
    "kaligtasan": "safety",
    "ligtas": "safety",
    "paghahanda": "preparedness",
    "maghanda": "prepare",
    "handa": "prepare",
    "gawin": "action",
    "gagawin": "action",
    "bago": "before",
    "habang": "during",
    "pagkatapos": "after",
    "lumikas": "evacuate",
    "paglikas": "evacuation",
    "go-bag": "emergencykit",
    "gamot": "medicine",
    "tubig": "water",
    "pagkain": "food",
    "bahay": "home",
    "pamilya": "family",
    "babala": "warning",
    "abiso": "advisory",
}

HAZARD_TAG_GROUPS = {
    "typhoon": {"typhoon"},
    "flood": {"flood"},
    "earthquake": {"earthquake"},
    "tsunami": {"tsunami"},
    "volcano": {"volcano"},
    "eruption": {"volcano", "eruption"},
    "ashfall": {"volcano", "ashfall"},
    "landslide": {"landslide"},
}

STOPWORDS = {
    "a", "an", "ang", "ano", "at", "ay", "ba", "dapat", "do", "does",
    "for", "i", "in", "is", "it", "ko", "kung", "mga", "my", "ng",
    "ni", "of", "on", "po", "sa", "should", "the", "to", "what", "when",
    "where", "which", "who", "why", "with", "you", "your", "ako", "kami",
}


def normalize_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).lower().replace("–", "-")
    return " ".join(value.split())


def tokens(value: str, *, canonical: bool = True, remove_stopwords: bool = True) -> list[str]:
    found = [token.replace("’", "'") for token in TOKEN_RE.findall(normalize_text(value))]
    if canonical:
        found = [CONCEPT_ALIASES.get(token, token) for token in found]
    if remove_stopwords:
        found = [token for token in found if token not in STOPWORDS and len(token) > 1]
    return found


def token_coverage(query: str, passage: str, *, canonical: bool = True) -> float:
    query_tokens = set(tokens(query, canonical=canonical))
    if not query_tokens:
        return 0.0
    passage_tokens = set(tokens(passage, canonical=canonical))
    return len(query_tokens & passage_tokens) / len(query_tokens)


def explicit_hazard_tags(value: str) -> set[str]:
    """Return normalized hazard tags explicitly named in a multilingual query."""

    found: set[str] = set()
    for token in tokens(value, canonical=True, remove_stopwords=False):
        found.update(HAZARD_TAG_GROUPS.get(token, ()))
    return found


def split_sentences(value: str) -> list[str]:
    sentences = [part.strip(" \t\r\n•-") for part in SENTENCE_RE.split(value)]
    return [sentence for sentence in sentences if len(sentence) >= 12]
