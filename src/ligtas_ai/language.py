"""Transparent lightweight language identification for UI presentation."""

from __future__ import annotations

from .text import normalize_text, tokens


FILIPINO_MARKERS = {
    "ako", "alin", "ano", "ang", "bago", "bakit", "dapat", "gagawin", "gawin",
    "habang", "handa", "kapag", "kailangan", "ko", "kung", "lindol", "maghanda",
    "mga", "ng", "pagkatapos", "paano", "para", "po", "sa", "saan", "sakuna",
    "tayo", "tuwing", "bagyo", "baha", "bulkan", "ligtas", "kaligtasan",
}
ENGLISH_MARKERS = {
    "after", "before", "can", "during", "emergency", "how", "is", "prepare",
    "should", "the", "to", "what", "when", "where", "which", "why", "with",
    "earthquake", "flood", "typhoon", "volcano", "safe", "safety",
}


def detect_language(value: str) -> str:
    raw_tokens = set(tokens(normalize_text(value), canonical=False, remove_stopwords=False))
    filipino = len(raw_tokens & FILIPINO_MARKERS)
    english = len(raw_tokens & ENGLISH_MARKERS)
    if filipino and english:
        return "taglish"
    if filipino >= 1:
        return "fil"
    return "en"

