"""Object naming rules shared by Blender scripts, export checks and (by convention) the web viewer.

See docs/conventions.md, section "Object naming".
"""
from __future__ import annotations

import re
from typing import Dict, List

# room_id -> display label. Derived from the original HTML room list (docs/source-scene-notes.md).
ROOMS: Dict[str, str] = {
    "living": "Living",
    "entry": "Entry",
    "dining": "Dining",
    "kitchen": "Kitchen",
    "hall": "Hall",
    "bedroom_2": "Bedroom 2",
    "guest_bath": "Guest bath",
    "primary_bath": "Primary bath",
    "primary_bedroom": "Primary bedroom",
    "bedroom_3": "Bedroom 3",
    "laundry_storage": "Laundry / storage",
    "covered_porch": "Covered porch",
    "carport": "Carport",
    "covered_patio": "Covered patio",
    "uncovered_patio": "Uncovered patio",
}

# style_id -> display name. Order matches the original page (?s=0|1|2).
STYLES: Dict[str, str] = {
    "oxblood_olive": "Oxblood & Olive",
    "teal_rust": "Teal & Rust",
    "sage_sand": "Sage & Sand",
}

CATEGORIES = ("furn", "fix", "cab", "deco", "site")

_SEG = r"[a-z0-9_]+"
_ROOM = "(?P<room>" + _SEG + ")"
_N = r"(?P<n>[0-9]+)"

PATTERNS: Dict[str, "re.Pattern[str]"] = {
    "room": re.compile(rf"^room\.{_ROOM}$"),
    "door_pivot": re.compile(rf"^door\.{_ROOM}\.{_N}\.pivot$"),
    "door_leaf": re.compile(rf"^door\.{_ROOM}\.{_N}\.leaf$"),
    "door_clip": re.compile(rf"^door\.{_ROOM}\.{_N}\.open$"),
    "wall": re.compile(rf"^wall\.(ext|int)\.{_N}$"),
    "window": re.compile(rf"^window\.{_ROOM}\.{_N}$"),
    "item": re.compile(rf"^(?P<cat>{'|'.join(CATEGORIES)})\.{_ROOM}\.{_SEG}(\.[0-9]+)?$"),
    "collision": re.compile(rf"^col(\.{_SEG})+$"),
    "camera": re.compile(rf"^cam\.{_ROOM}$"),
    "spawn": re.compile(rf"^spawn\.{_SEG}$"),
    "material": re.compile(rf"^mat(\.{_SEG})+$"),
}

ROOM_SCOPED = {"room", "door_pivot", "door_leaf", "door_clip", "window", "item", "camera"}


def classify(name: str) -> str | None:
    """Return the kind of a conforming name, or None."""
    for kind, pat in PATTERNS.items():
        if pat.match(name):
            return kind
    return None


def validate_name(name: str) -> List[str]:
    """Return a list of problems with `name` (empty list = valid)."""
    kind = classify(name)
    if kind is None:
        return [f"{name!r}: does not match any naming pattern"]
    errors: List[str] = []
    if kind in ROOM_SCOPED:
        room = PATTERNS[kind].match(name).group("room")
        if room not in ROOMS:
            errors.append(f"{name!r}: unknown room_id {room!r} (add it to walkthrough.naming.ROOMS first)")
    return errors


def door_names(room_id: str, n: int) -> Dict[str, str]:
    """Canonical pivot/leaf/clip names for one door."""
    base = f"door.{room_id}.{n}"
    names = {"pivot": f"{base}.pivot", "leaf": f"{base}.leaf", "clip": f"{base}.open"}
    for v in names.values():
        errs = validate_name(v)
        if errs:
            raise ValueError("; ".join(errs))
    return names
