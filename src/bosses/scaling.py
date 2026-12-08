"""The last fights grow with the player (playtest 2026-12-08).

With the gear of a strong run the evil selves and the Ober-Cloita fell in seconds. So
a final boss watches the first seconds of the fight: if the player would beat her much
faster than ``target`` seconds at that pace, her health (and her bite) grow to match.
This happens once per boss and keeps the share of health she has left, so her phases
stay where they were.
"""

from __future__ import annotations

import math
from typing import Any

MEASURE_TIME = 6.0  # seconds of fighting that are measured
MAX_FACTOR = 4.0  # never more than this much tougher
TARGET_TIME = {"ober_cloita": 75.0}  # seconds a fight should last at least
DEFAULT_TARGET = 50.0
TAUNT_DE = "Du bist stark geworden. Ich auch."


def mark(boss: Any) -> None:
    """Let ``boss`` adapt to the player's strength."""
    boss.adapt_target = TARGET_TIME.get(boss.spec.key, DEFAULT_TARGET)
    boss.adapt_clock = 0.0
    boss.adapt_start_hp = None


def update(run: Any, dt: float) -> None:
    for boss in run.enemies.creatures:
        target = getattr(boss, "adapt_target", 0.0)
        if not target or boss.dead:
            continue
        if boss.adapt_start_hp is None:
            if boss.hp < boss.max_hp:  # the fight starts with the first hit
                boss.adapt_start_hp = boss.max_hp
            else:
                continue
        boss.adapt_clock += dt
        if boss.adapt_clock < MEASURE_TIME:
            continue
        boss.adapt_target = 0.0  # once only
        dealt = boss.adapt_start_hp - boss.hp
        if dealt <= 0:
            continue
        projected = boss.max_hp / (dealt / boss.adapt_clock)
        factor = min(MAX_FACTOR, target / projected)
        if factor <= 1.1:
            continue
        boss.max_hp *= factor
        boss.hp *= factor
        boss.power = getattr(boss, "power", 1.0) * math.sqrt(factor)
        cx, cy = boss.center
        run.say(boss.spec.name_de, TAUNT_DE, cx, cy - boss.height)
