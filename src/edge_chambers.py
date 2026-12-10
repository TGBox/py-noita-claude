"""Small sealed chambers near the left and right world edge (plan "Verbesserungen" 2026-12).

They reward exploring the wide levels out to their edges, on the way to the parallel
worlds: a module stash, a gold hoard (both sealed in rock: dig in), or a liquid puzzle
sealed in bedrock that opens once the right liquid touches the pressure plate on top.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from src import materials as mat
from src.world import BORDER, World

CHAMBER_W, CHAMBER_H = 30, 20  # inner size in cells
SHELL = 3  # wall thickness
EDGE_SHARE = 0.15  # chambers lie in the outer 15 % of the width on each side ...
FALLBACK_SHARE = 0.3  # ... or, where the edge is all open terrain, in the outer 30 %
BASIN_W = 12  # width of the puzzle's basin above the plate
MIN_START_DISTANCE = 200.0  # not in the start zone
PUZZLE_LIQUIDS: tuple[tuple[str, str], ...] = (("water", "Wasser"), ("oil", "Öl"))
KINDS = ("modulkiste", "goldhort", "raetsel")


@dataclass
class EdgeChamber:
    x0: int  # inner room, [x0, x1) x [y0, y1)
    y0: int
    x1: int
    y1: int
    kind: str  # "modulkiste", "goldhort" or "raetsel"
    need: str = ""  # puzzle: material key that opens it
    need_de: str = ""
    plate: tuple[int, int, int] = (0, 0, 0)  # puzzle: (x0, y, width) of the plate row
    opened: bool = False

    @property
    def centre(self) -> tuple[int, int]:
        return ((self.x0 + self.x1) // 2, (self.y0 + self.y1) // 2)

    @property
    def floor(self) -> int:
        return self.y1 - 1


def place_edge_chambers(
    world: World,
    rng: random.Random,
    keep: list[tuple[int, int, int]],
    count: int | None = None,
    *,
    avoid_rows: Sequence[tuple[int, int]] = (),
    liquids: tuple[tuple[str, str], ...] = PUZZLE_LIQUIDS,
) -> list[EdgeChamber]:
    """Build 2-3 chambers near the side edges, away from ``keep`` discs (x, y, radius)
    and from the rows ``avoid_rows`` (the border tunnels)."""
    count = rng.randint(2, 3) if count is None else count
    kinds = ["raetsel", rng.choice(("modulkiste", "goldhort"))]
    kinds += [rng.choice(KINDS) for _ in range(count - 2)]
    from src.parallel_worlds import BORDER_ZONE_WIDTH

    chambers: list[EdgeChamber] = []
    side = rng.choice((-1, 1))
    lo = BORDER_ZONE_WIDTH + SHELL + 12
    # open terrain (islands) has little solid rock at the edge: then look further in
    for kind in kinds[:count]:
        chamber = _place_one(world, rng, kind, side, chambers, keep, avoid_rows, liquids, lo)
        if chamber is not None:
            chambers.append(chamber)
            side = -side  # spread them over both edges
    world.wake_all()
    return chambers


def _place_one(
    world: World,
    rng: random.Random,
    kind: str,
    side: int,
    chambers: list[EdgeChamber],
    keep: list[tuple[int, int, int]],
    avoid_rows: Sequence[tuple[int, int]],
    liquids: tuple[tuple[str, str], ...],
    lo: int,
) -> EdgeChamber | None:
    """One chamber on ``side``; open terrain (islands) has little solid rock at the edge,
    so it looks further in before it gives up."""
    w, h = world.width, world.height
    for share in (EDGE_SHARE, FALLBACK_SHARE):
        outer = max(CHAMBER_W + 2 * SHELL + 8, int(w * share))
        for _attempt in range(300):
            if side < 0:
                x0 = rng.randint(lo, max(lo, outer - CHAMBER_W))
            else:
                x0 = rng.randint(min(w - lo - CHAMBER_W, w - outer), w - lo - CHAMBER_W)
            y0 = rng.randint(BORDER + 40, max(BORDER + 41, h - CHAMBER_H - 40))
            cx, cy = x0 + CHAMBER_W // 2, y0 + CHAMBER_H // 2
            if any(math.dist((cx, cy), (kx, ky)) < kr + 40 for kx, ky, kr in keep):
                continue
            if any(_overlaps(c, x0, y0) for c in chambers):
                continue
            top, bottom = y0 - SHELL - 40, y0 + CHAMBER_H + SHELL  # basin and its shaft
            if any(top < r1 and bottom > r0 for r0, r1 in avoid_rows):
                continue
            if not _solid(world, x0 - SHELL - 2, top, x0 + CHAMBER_W + SHELL + 2, bottom + 2):
                continue  # only in solid ground: a chamber never cuts a passage
            chamber = EdgeChamber(x0, y0, x0 + CHAMBER_W, y0 + CHAMBER_H, kind)
            _build(world, chamber, rng, liquids)
            return chamber
    return None


def _solid(world: World, x0: int, y0: int, x1: int, y1: int) -> bool:
    """Is every cell of the box solid (no air, no liquid) and inside the frame?"""
    if x0 < BORDER or y0 < BORDER or x1 > world.width - BORDER or y1 > world.height - BORDER:
        return False
    w, grid = world.width, world.grid
    solid = mat.SOLID
    kind = mat.KIND
    for y in range(y0, y1):
        row = grid[y * w + x0 : y * w + x1]
        if any(kind[cell] != solid or cell == mat.BEDROCK for cell in set(row)):
            return False
    return True


def _overlaps(c: EdgeChamber, x0: int, y0: int) -> bool:
    pad = 2 * SHELL + BASIN_W
    return not (
        x0 + CHAMBER_W + pad < c.x0 or x0 > c.x1 + pad or y0 + CHAMBER_H + pad < c.y0
        or y0 > c.y1 + pad
    )  # fmt: skip


def _build(
    world: World, c: EdgeChamber, rng: random.Random, liquids: tuple[tuple[str, str], ...]
) -> None:
    w = world.width
    grid = world.grid
    puzzle = c.kind == "raetsel"
    wall = mat.BEDROCK if puzzle else mat.id_of("rock")
    shell = bytes([wall])
    for y in range(c.y0 - SHELL, c.y1 + SHELL):
        x0, x1 = c.x0 - SHELL, c.x1 + SHELL
        grid[y * w + x0 : y * w + x1] = shell * (x1 - x0)
    for y in range(c.y0, c.y1):
        grid[y * w + c.x0 : y * w + c.x1] = bytes(c.x1 - c.x0)
    if not puzzle:
        return
    key, name = rng.choice(liquids)
    c.need, c.need_de = key, name
    # an open basin on the roof: bedrock walls, the plate is its floor row
    bx0 = (c.x0 + c.x1) // 2 - BASIN_W // 2
    plate_y = c.y0 - SHELL - 1
    for y in range(plate_y - 8, plate_y + 1):
        grid[y * w + bx0 - 2 : y * w + bx0] = shell * 2
        grid[y * w + bx0 + BASIN_W : y * w + bx0 + BASIN_W + 2] = shell * 2
        grid[y * w + bx0 : y * w + bx0 + BASIN_W] = bytes(BASIN_W)
    # the way to the basin from above stays open, so liquid can be poured in
    for y in range(max(BORDER, plate_y - 30), plate_y - 8):
        row = y * w
        for x in range(bx0, bx0 + BASIN_W):
            if grid[row + x] == mat.BEDROCK:
                grid[row + x] = 0
    c.plate = (bx0, plate_y, BASIN_W)


def plate_touched(world: World, chamber: EdgeChamber) -> bool:
    """Does the needed liquid lie on the puzzle's plate?"""
    if chamber.kind != "raetsel" or chamber.opened:
        return False
    need = mat.MAT_ID.get(chamber.need)
    if need is None:
        return False
    x0, y, width = chamber.plate
    return any(world.get(x, y) == need for x in range(x0, x0 + width))


def open_chamber(world: World, chamber: EdgeChamber) -> None:
    """The plate gave way: the bedrock shell crumbles to rock rubble you can dig through,
    and the roof under the plate breaks open."""
    chamber.opened = True
    rubble = mat.id_of("rock")
    x0, x1 = chamber.x0 - SHELL, chamber.x1 + SHELL
    for y in range(chamber.y0 - SHELL, chamber.y1 + SHELL):
        for x in range(x0, x1):
            if world.get(x, y) == mat.BEDROCK:
                world.set_cell(x, y, rubble, force=True)
    px, py, width = chamber.plate
    for y in range(py - 8, chamber.y0):
        for x in range(px - 2, px + width + 2):
            if world.get(x, y) in (mat.BEDROCK, rubble):
                world.set_cell(x, y, 0, force=True)
