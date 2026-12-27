"""Reusable, city-agnostic location resolution, fuzzy matching, and query parsing service.

Resolves locality/city coordinates using:
1. Live database Hall records (with fuzzy spelling correction via difflib).
2. Optional Nominatim (OpenStreetMap) geocoding when GEOCODING_ENABLED=true.
3. Minimal local reference coordinates for fast offline development.
Never invents venues, prices, or distances.
"""
from difflib import get_close_matches
import json
import os
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# Known city/locality aliases and common misspellings (extensible, not hard-gated)
ALIASES: dict[str, str] = {
    "bangalore": "bengaluru",
    "banglore": "bengaluru",
    "blr": "bengaluru",
    "bengalore": "bengaluru",
    "bombay": "mumbai",
    "madras": "chennai",
    "calcutta": "kolkata",
    "marathalli": "marathahalli",
    "marathahali": "marathahalli",
    "whitfield": "whitefield",
    "koramangla": "koramangala",
    "indranagar": "indiranagar",
    "jayanagr": "jayanagar",
    "rajajinagr": "rajajinagar",
}

# Offline fallback reference coordinates (lat, lng)
REFERENCE_COORDS: dict[str, tuple[float, float]] = {
    "whitefield": (12.9698, 77.7499),
    "marathahalli": (12.9591, 77.6974),
    "electronic city": (12.8452, 77.6602),
    "jayanagar": (12.9308, 77.5838),
    "sarjapur road": (12.9107, 77.6849),
    "sarjapur": (12.9107, 77.6849),
    "rajajinagar": (12.9982, 77.5530),
    "indiranagar": (12.9719, 77.6412),
    "koramangala": (12.9352, 77.6245),
    "hebbal": (13.0358, 77.5970),
    "hsr layout": (12.9121, 77.6446),
    "bellandur": (12.9250, 77.6762),
    "brookefield": (12.9675, 77.7176),
    "btm layout": (12.9166, 77.6101),
    "yelahanka": (13.1007, 77.5963),
}

EVENT_KEYWORDS = (
    "wedding",
    "reception",
    "banquet",
    "conference",
    "birthday",
    "corporate",
    "auditorium",
    "function",
    "community",
    "engagement",
    "workshop",
    "cultural",
    "meeting",
)


def normalize_location_text(raw: str | None) -> str:
    if not raw:
        return ""
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", raw.strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if cleaned in ALIASES:
        return ALIASES[cleaned]
    return cleaned


def correct_location_spelling(raw: str | None, known_names: list[str] | None = None) -> str:
    """Correct common misspellings against aliases, reference places, and DB localities."""
    norm = normalize_location_text(raw)
    if not norm:
        return ""
    if norm in ALIASES:
        return ALIASES[norm]

    candidates = set(REFERENCE_COORDS.keys())
    if known_names:
        candidates.update(normalize_location_text(n) for n in known_names if n)

    if norm in candidates:
        return norm

    matches = get_close_matches(norm, sorted(candidates), n=1, cutoff=0.76)
    return matches[0] if matches else norm


def geocode_nominatim(query: str) -> tuple[float, float] | None:
    """Optional external OpenStreetMap geocoding (enabled via GEOCODING_ENABLED=true)."""
    if os.getenv("GEOCODING_ENABLED", "false").lower() != "true":
        return None
    if not query:
        return None
    try:
        params = urlencode({"q": query, "format": "json", "limit": 1})
        req = Request(
            f"https://nominatim.openstreetmap.org/search?{params}",
            headers={"User-Agent": "VenueNest-LocationService/1.0"},
        )
        with urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data:
            return (float(data[0]["lat"]), float(data[0]["lon"]))
    except Exception:
        return None
    return None


def resolve_coordinates(
    place: str | None, known_names: list[str] | None = None
) -> tuple[float, float] | None:
    """Resolve (lat, lng) for any locality/city without requiring hardcoded prompt rules."""
    corrected = correct_location_spelling(place, known_names=known_names)
    if not corrected:
        return None
    if corrected in REFERENCE_COORDS:
        return REFERENCE_COORDS[corrected]
    return geocode_nominatim(corrected)


def extract_query_intent(text: str, known_names: list[str] | None = None) -> dict:
    """Extract location, event_type, guest_count, budget, and event_date from natural text."""
    lower = (text or "").strip().lower()
    intent: dict = {}

    event_type = next((k for k in EVENT_KEYWORDS if k in lower), None)
    if event_type:
        intent["event_type"] = event_type

    guests_match = re.search(r"(\d{2,4})\s*(?:guests|people|pax|persons)?", lower)
    if guests_match and "budget" not in lower[max(0, guests_match.start() - 10) : guests_match.start()]:
        val = int(guests_match.group(1))
        if val < 5000:
            intent["guest_count"] = val

    budget_match = re.search(r"(?:under|below|budget|max)\s*(?:rs\.?|inr|₹)?\s*(\d{4,7})", lower)
    if budget_match:
        intent["budget"] = float(budget_match.group(1))

    date_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", lower)
    if date_match:
        intent["event_date"] = date_match.group(1)

    if re.search(r"\b(near|around|close to)\s+me\b", lower):
        intent["near_me"] = True
    else:
        loc_match = re.search(
            r"\b(?:near|around|close\s+to|in|at)\s+([a-zA-Z\s]{3,35})", lower
        )
        if loc_match:
            raw_loc = re.sub(
                r"\b(for|with|on|under|below|budget|hall|halls|venue|venues|please|me)\b.*$",
                "",
                loc_match.group(1),
            ).strip()
            if raw_loc:
                intent["location"] = correct_location_spelling(raw_loc, known_names=known_names)

    return intent
