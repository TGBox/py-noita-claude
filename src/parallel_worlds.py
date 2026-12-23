"""Wobble Parallel Worlds & Toxic Bureaucracy Border Hazard (Phase L03)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from src.body import Body
from src.klonita_expansion import ParallelKlonita
from src.world import World

TOXIC_BORDER_DPS = 18.0
BORDER_ZONE_WIDTH = 24
# plan "Verbesserungen" 2026-12: parallel worlds on foot, as in Noita
BORDER_GATE = 6  # px from the world edge at which the player crosses over
GATE_HEIGHT = 22  # px of the tunnel carved to each world edge
GATE_OPENING = 8  # free cells a cave row needs to count as the tunnel's other end
PARALLEL_HP_MULTIPLIER = 1.5
PARALLEL_LOOT_BONUS = 1.5


def carve_border_gates(
    world: World, vault: tuple[int, int] | None = None
) -> dict[int, tuple[int, int]]:
    """Carve a tunnel from the cave nearest to each side edge out to the world's frame.

    Returns ``{-1: (x, y), 1: (x, y)}``: the floor point of each tunnel just inside the
    border zone (west and east), where a player arriving from that side stands. The sealed
    treasure ``vault`` lies right at an edge: its rows are left out on that side, or the
    tunnel opens it and you arrive beside its guardian (playtest 2026-12-23).
    """
    from src.materials import KIND, LIQUID
    from src.world import BORDER
    from src.worldgen import VAULT_RY, VAULT_SHELL

    w, h = world.width, world.height
    grid = world.grid
    opening = bytes(GATE_OPENING)  # AIR is 0
    reach = VAULT_RY + VAULT_SHELL + 3
    found: dict[int, list[tuple[int, int, int]]] = {-1: [], 1: []}  # (distance, end, y)
    for y in range(max(GATE_HEIGHT + BORDER + 2, h * 15 // 100), h * 85 // 100, 4):
        row = bytes(grid[y * w : (y + 1) * w])
        sealed = 0
        if vault is not None and -reach <= y - vault[1] <= reach + GATE_HEIGHT:
            sealed = -1 if vault[0] < w // 2 else 1
        left = row.find(opening, BORDER)
        if left > 0 and sealed != -1:
            found[-1].append((left, left, y))
        right = row.rfind(opening, 0, w - BORDER)
        if right > 0 and sealed != 1:
            found[1].append((w - right, right + GATE_OPENING, y))
    liquids = bytes(m for m in range(len(KIND)) if KIND[m] == LIQUID)

    def span(side: int, end: int) -> tuple[int, int]:
        stand = BORDER_ZONE_WIDTH + 10 if side < 0 else w - BORDER_ZONE_WIDTH - 10
        # the tunnel always reaches past the arrival point
        return (BORDER, max(end, stand + 16)) if side < 0 else (min(end, stand - 16), w - BORDER)

    def dry(x0: int, x1: int, y: int) -> bool:
        """No liquid in or around the tunnel: it must not drain a lake or an air bell."""
        for yy in range(y - GATE_HEIGHT - 1, min(h, y + 3)):
            cells = set(grid[yy * w + max(0, x0 - 2) : yy * w + min(w, x1 + 2)])
            if cells.intersection(liquids):
                return False
        return True

    gates: dict[int, tuple[int, int]] = {}
    air = bytes(1)
    for side in (-1, 1):
        candidates = sorted(found[side])
        choice = next((c for c in candidates if dry(*span(side, c[1]), c[2])), None)
        end, y = (choice[1], choice[2]) if choice else (w // 2, h // 2)
        stand = BORDER_ZONE_WIDTH + 10 if side < 0 else w - BORDER_ZONE_WIDTH - 10
        x0, x1 = span(side, end)
        for yy in range(y - GATE_HEIGHT + 1, y + 1):
            grid[yy * w + x0 : yy * w + x1] = air * (x1 - x0)
        gates[side] = (stand, y)
    world.wake_all()
    return gates


@dataclass(frozen=True)
class ParallelCreatureModifier:
    """Scales creature toughness (+50% HP) and rarity for parallel-world spawns."""

    parallel_index: int
    hp_multiplier: float = PARALLEL_HP_MULTIPLIER
    loot_bonus: float = PARALLEL_LOOT_BONUS

    def apply(self, body: Body) -> Body:
        body.max_hp *= self.hp_multiplier
        body.hp = body.max_hp
        body.parallel_index = self.parallel_index  # type: ignore[attr-defined]
        return body


@dataclass(frozen=True)
class ParallelWorldState:
    """Descriptor returned when entering a West/East parallel world."""

    parallel_index: int
    seed: int
    mirrored: bool
    modifier: ParallelCreatureModifier
    parallel_klonita: ParallelKlonita


@dataclass
class ParallelWorldManager:
    """Manages toxic world-border crossing and clean buffer transitions into parallel worlds."""

    parallel_index: int = 0
    visited_indices: tuple[int, ...] = (0,)

    def check_border_hazard(self, x: float, world_width: int, dt: float, body: Body) -> float:
        """Apply toxic bureaucracy barrier damage when close to outer world edge."""
        if x < BORDER_ZONE_WIDTH or x > world_width - BORDER_ZONE_WIDTH:
            dmg = TOXIC_BORDER_DPS * dt
            body.hurt(dmg, "Toxische Bürokratie-Barriere")
            return dmg
        return 0.0

    def enter_parallel(
        self,
        base_seed: int,
        direction: int,
        world: World,
        bodies: Sequence[Body] = (),
    ) -> ParallelWorldState:
        """Transition cleanly into West (-1) or East (+1) parallel world without memory leak."""
        step = -1 if direction < 0 else 1
        self.parallel_index += step
        if self.parallel_index not in self.visited_indices:
            self.visited_indices = (*self.visited_indices, self.parallel_index)

        # Unload previous chunk buffers by cleanly resetting world storage
        world.reset()
        derived_seed = (base_seed ^ ((self.parallel_index & 0xFFFF) * 0x9E3779B1)) & 0x7FFFFFFF
        modifier = ParallelCreatureModifier(self.parallel_index)
        for body in bodies:
            modifier.apply(body)

        pk = ParallelKlonita(x=float(world.width // 2), y=float(world.height // 2))
        return ParallelWorldState(
            parallel_index=self.parallel_index,
            seed=derived_seed,
            mirrored=(self.parallel_index % 2 != 0),
            modifier=modifier,
            parallel_klonita=pk,
        )
