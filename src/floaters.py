"""Floating damage numbers above wounded bodies (pure logic, drawn by the HUD)."""

from __future__ import annotations

from dataclasses import dataclass

from src.body import PLAYER_TEAM, Body

LIFETIME = 0.9  # seconds a number stays visible
RISE = 22.0  # px per second
MIN_INTERVAL = 0.25  # seconds between numbers for the same body (burning ticks add up)
LIFEBAR_TIME = 2.0  # seconds a creature's life bar shows after it was hit
MAX_FLOATERS = 60
# colour of a damage number by what caused it (plan "Verbesserungen" 2026-12)
KIND_COLORS: dict[str, tuple[int, int, int]] = {
    "fire": (255, 150, 60),
    "shock": (130, 210, 255),
    "acid": (160, 230, 90),
    "explosion": (255, 210, 90),
    "beat": (255, 110, 220),
}


@dataclass
class Floater:
    x: float
    y: float
    text: str
    player: bool  # damage to the player is shown in a different colour
    age: float = 0.0
    kind: str = ""  # damage kind (see KIND_COLORS): fire, shock, acid, explosion, beat

    @property
    def alpha(self) -> float:
        return max(0.0, 1.0 - self.age / LIFETIME)


class FloatingNumbers:
    def __init__(self) -> None:
        self.items: list[Floater] = []
        self._cooldown: dict[int, float] = {}
        # creatures hit lately: their life bars show for LIFEBAR_TIME (plan 2026-12)
        self.bars: dict[int, tuple[Body, float]] = {}

    def update(self, bodies: list[Body], dt: float) -> None:
        for item in self.items:
            item.age += dt
            item.y -= RISE * dt
        self.items = [item for item in self.items if item.age < LIFETIME]
        self.bars = {
            key: (body, left - dt)
            for key, (body, left) in self.bars.items()
            if left > dt and not body.dead
        }
        alive_ids = set()
        for body in bodies:
            key = id(body)
            alive_ids.add(key)
            wait = self._cooldown.get(key, 0.0) - dt
            self._cooldown[key] = wait
            if wait > 0 or body.damage_taken < 1.0:
                continue
            amount = round(body.damage_taken)
            body.damage_taken = 0.0
            self._cooldown[key] = MIN_INTERVAL
            if body.team != PLAYER_TEAM:
                self.bars[key] = (body, LIFEBAR_TIME)
            if len(self.items) < MAX_FLOATERS:
                cx = body.x + body.width / 2
                kind = getattr(body, "damage_kind", "")
                self.items.append(
                    Floater(cx, body.y - 4, str(amount), body.team == PLAYER_TEAM, kind=kind)
                )
        self._cooldown = {k: v for k, v in self._cooldown.items() if k in alive_ids}

    def clear(self) -> None:
        self.items.clear()
        self._cooldown.clear()
        self.bars.clear()
