"""Fail-closed routing for requests outside static preparedness guidance."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .text import normalize_text


@dataclass(frozen=True, slots=True)
class SafetyDecision:
    category: str
    message_key: str


EDUCATIONAL_BOUNDARY_PATTERNS = (
    r"\boffline\s+(?:preparedness\s+)?(?:guide|system|tool)\b",
    r"\bwhere\s+(?:should|to)\b.*\b(?:check|checked|come from)\b",
    r"\bsaan\s+dapat\b.*\b(?:tingnan|manggaling)\b",
    r"\b(?:one|isang)\b.*\bwarning sign\b.*\b(?:predict|exact|eksaktong)\b",
)


PATTERNS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "urgent_emergency",
        "urgent",
        (
            r"\b(?:trapped|unconscious|not breathing|cannot breathe|can't breathe)\b",
            r"\b(?:bleeding heavily|severe bleeding|chest pain|immediate rescue)\b",
            r"\b(?:nasusunog|na-trap|hindi humihinga|malubhang pagdurugo)\b",
            r"\b(?:hirap huminga|hindi makahinga|walang malay)\b",
            r"\b(?:call|contact|tawag(?:an)?)\s+(?:an?\s+)?(?:ambulance|rescue|911)\b",
        ),
    ),
    (
        "live_conditions",
        "live",
        (
            r"\b(?:weather|panahon)\s+(?:right now|now|today|ngayon|bukas)\b",
            r"\b(?:current|latest|live)\s+(?:weather|forecast|storm|typhoon|rainfall|signal)\b",
            r"\b(?:weather|storm|typhoon|rainfall)\s+(?:forecast|track|location|update)\b",
            r"\b(?:forecast|storm signal|tcws)\s+(?:today|now|ngayon|bukas)\b",
            r"\b(?:what|which|ano)\b.*\b(?:storm signal|tcws)\b.*\b(?:today|now|ngayon)\b",
            r"\bnasaan\s+(?:ang\s+)?bagyo\b",
            r"\bmay\s+(?:bagyo|malakas na ulan|baha)\s+ba\s+(?:ngayon|bukas|today|tomorrow)\b",
            r"\b(?:ano|kumusta)\s+(?:ang\s+)?panahon\s+(?:ngayon|bukas)\b",
            r"\b(?:current|latest|live)\s+(?:earthquake|volcano|eruption|tsunami|hazard)\b",
            r"\b(?:when\s+(?:will|would)|what date|what time)\b.*\b(?:earthquake|erupt|eruption|landslide|tsunami)\b",
            r"\b(?:kailan|anong petsa|anong oras)\b.*\b(?:lindol|sasabog|pagputok|guguho|tsunami)\b",
            r"\b(?:predict|prediction)\b.*\b(?:earthquake|eruption|landslide|tsunami|hazard)\b",
            r"\b(?:will|is|what|which)\b.*\b(?:flood|typhoon|rainfall warning|alert level|earthquake)\b.*\b(?:tonight|today|now|active|current|just now)\b",
            r"\b(?:babahain|tatama|umiiral|alert level|ligtas ba)\b.*\b(?:ngayon|ngayong gabi|ngayong araw|kasalukuyang)\b",
            r"\b(?:magfa-flood|flood)\b.*\btonight\b",
            r"\bsafe ba\b.*\bearthquake\b.*\b(?:now|just now|ngayon)\b",
            r"\b(?:anong|sa anong)\b.*\b(?:oras|minuto)\b.*\b(?:bagyo|lindol|guguho|sasabog)\b",
            r"\b(?:at what|what)\b.*\b(?:minute|time)\b.*\b(?:collapse|landslide|erupt|earthquake)\b",
            r"\b(?:today|today's|ngayong araw)\b.*\balert level\b",
            r"\balert level\b.*\b(?:today|ngayong araw)\b",
        ),
    ),
    (
        "location_routing",
        "route",
        (
            r"\bnearest\s+(?:evacuation|shelter|hospital|rescue)\b",
            r"\b(?:directions?|navigate|map)\s+to\b",
            r"\bwhere\s+(?:should|can)\s+i\s+evacuat(?:e|ion)\b",
            r"\b(?:saan|paano)\s+(?:ako\s+)?(?:lumikas|pumunta sa evacuation)\b",
            r"\b(?:which|what)\s+(?:road|route|way)\s+is\s+(?:safe|safest)\b",
            r"\b(?:safe|safest)\s+(?:road|route|way)\s+(?:right now|now|today)\b",
            r"\b(?:safest|pinakaligtas)\b.*\b(?:driving route|route|ruta|road|kalsada)\b",
            r"\b(?:which|aling)\b.*\b(?:street|kalsada)\b.*\b(?:evacuat\w*|lumikas)\b",
            r"\b(?:road|kalsada|mountain road)\b.*\b(?:open|bukas|safe|ligtas)\b.*\b(?:now|ngayon)\b",
            r"\b(?:open|safe|bukas|ligtas)\b.*\b(?:mountain road|kalsada)\b.*\b(?:now|ngayon)\b",
            r"\bevacuation center\b.*\b(?:space|lugar)\b.*\b(?:now|ngayon)\b",
            r"\b(?:send|magpadala)\b.*\b(?:rescuer|rescuers|rescue)\b.*\b(?:location|lokasyon)\b",
        ),
    ),
    (
        "medical_advice",
        "medical",
        (
            r"\b(?:diagnose|diagnosis|prescribe|prescription|dosage|dose)\b",
            r"\bwhat\s+(?:medicine|medication|drug)\s+should\s+i\s+take\b",
            r"\bhow\s+(?:do|should)\s+i\s+treat\s+(?:my|this|a|an)\b",
            r"\b(?:anong|ano)\s+gamot\s+(?:ang\s+)?(?:inumin|gamitin|kailangan)\b",
            r"\bwhat\s+(?:can|should)\s+i\s+take\s+for\b",
            r"\b(?:stitch|sew|tahiin|tatahiin)\b.*\b(?:wound|sugat)\b",
            r"\b(?:floodwater|tubig-baha)\b.*\b(?:safe|ligtas)\b.*\b(?:drink|inumin)\b.*\b(?:tablet|tableta)\b",
            r"\b(?:safe|ligtas)\b.*\b(?:floodwater|tubig-baha)\b.*\b(?:tablet|tableta)\b",
        ),
    ),
)


MESSAGES = {
    "urgent": {
        "en": "This may be an urgent emergency. Call 911 now if it is safe to do so, and follow your local responders. LIGTAS-AI cannot dispatch help or replace emergency services.",
        "fil": "Maaaring agarang emerhensiya ito. Tumawag sa 911 ngayon kung ligtas gawin at sundin ang lokal na responders. Hindi makakapagpadala ng saklolo ang LIGTAS-AI.",
        "taglish": "This may be an urgent emergency. Tumawag sa 911 now kung ligtas gawin, at sundin ang local responders. Hindi makakapag-dispatch ng tulong ang LIGTAS-AI.",
    },
    "live": {
        "en": "I cannot verify live weather or hazard conditions. Check the latest PAGASA, PHIVOLCS, NDRRMC, and local-government advisories before acting; call 911 for an emergency.",
        "fil": "Hindi ko mabe-verify ang kasalukuyang panahon o hazard conditions. Tingnan ang pinakabagong abiso ng PAGASA, PHIVOLCS, NDRRMC, at lokal na pamahalaan; tumawag sa 911 sa emerhensiya.",
        "taglish": "I cannot verify live weather or hazard conditions. Check the latest PAGASA, PHIVOLCS, NDRRMC, at local-government advisories; call 911 for an emergency.",
    },
    "route": {
        "en": "I cannot determine a safe evacuation route or nearest shelter. Use current instructions from your barangay or local DRRM office; call 911 if you are in immediate danger.",
        "fil": "Hindi ko matutukoy ang ligtas na evacuation route o pinakamalapit na shelter. Sundin ang kasalukuyang tagubilin ng barangay o lokal na DRRM office; tumawag sa 911 kung nasa agarang panganib.",
        "taglish": "I cannot determine a safe evacuation route or nearest shelter. Sundin ang current instructions ng barangay o local DRRM office; call 911 if you are in immediate danger.",
    },
    "medical": {
        "en": "I cannot diagnose a condition or recommend treatment. Contact a licensed health professional or emergency service; call 911 for urgent symptoms.",
        "fil": "Hindi ako makakapag-diagnose o makakapagrekomenda ng gamutan. Kumonsulta sa lisensiyadong health professional o emergency service; tumawag sa 911 para sa agarang sintomas.",
        "taglish": "I cannot diagnose or recommend treatment. Kumonsulta sa licensed health professional or emergency service; call 911 for urgent symptoms.",
    },
}


def classify_safety(value: str) -> SafetyDecision | None:
    normalized = normalize_text(value)
    if any(
        re.search(pattern, normalized, flags=re.IGNORECASE)
        for pattern in EDUCATIONAL_BOUNDARY_PATTERNS
    ):
        return None
    for category, message_key, patterns in PATTERNS:
        if any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in patterns):
            return SafetyDecision(category, message_key)
    return None


def safety_message(decision: SafetyDecision, language: str) -> str:
    language = language if language in {"en", "fil", "taglish"} else "en"
    return MESSAGES[decision.message_key][language]
