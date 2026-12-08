"""The player's own spell lists, valid for every run (playtest 2026-12).

Grey list ("Grauliste"): spells the player rather does not want. They still turn up,
but one button in the inventory throws all of them out of the bag at once.
Black list ("Schwarze Liste"): spells the player never wants. Loot and shops no longer
offer them, and one that still lands in the inventory is deleted on the spot.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from src.records import data_dir, write_json

FILE_NAME = "zauberfilter.json"
STATES: tuple[str, ...] = ("", "grau", "schwarz")  # cycle order
STATE_DE = {"": "erlaubt", "grau": "Grauliste", "schwarz": "Schwarze Liste"}
STATE_COLOR = {"": (150, 200, 140), "grau": (170, 170, 176), "schwarz": (235, 90, 80)}


@dataclass
class SpellFilter:
    grey: set[str] = field(default_factory=set)
    black: set[str] = field(default_factory=set)

    def state(self, key: str) -> str:
        if key in self.black:
            return "schwarz"
        if key in self.grey:
            return "grau"
        return ""

    def set_state(self, key: str, state: str) -> None:
        self.grey.discard(key)
        self.black.discard(key)
        if state == "grau":
            self.grey.add(key)
        elif state == "schwarz":
            self.black.add(key)

    def cycle(self, key: str, step: int = 1) -> str:
        """erlaubt -> grau -> schwarz -> erlaubt (``step`` -1 goes backwards)."""
        index = (STATES.index(self.state(key)) + step) % len(STATES)
        self.set_state(key, STATES[index])
        return STATES[index]

    def to_data(self) -> dict[str, list[str]]:
        return {"grau": sorted(self.grey), "schwarz": sorted(self.black)}

    @classmethod
    def from_data(cls, data: object) -> SpellFilter:
        result = cls()
        if not isinstance(data, dict):
            return result
        from src.spells import CATALOG

        for state, target in (("grau", result.grey), ("schwarz", result.black)):
            keys = data.get(state)
            if isinstance(keys, list):
                target.update(k for k in keys if isinstance(k, str) and k in CATALOG)
        result.grey -= result.black
        return result


def load(path: Path | None = None) -> SpellFilter:
    path = path or data_dir() / FILE_NAME
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return SpellFilter()
    return SpellFilter.from_data(raw)


def save(spell_filter: SpellFilter, path: Path | None = None) -> bool:
    return write_json(spell_filter.to_data(), path or data_dir() / FILE_NAME)
