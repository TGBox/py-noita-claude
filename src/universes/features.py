"""Signature terrain of the six MVP universes on top of the organism caves (bible 03).

The organism generator builds the caves (proven in play); this module gives every
universe the few things that make it recognisable. It works in two phases:

- ``shape`` runs right after the caves exist: it carves and builds solid features
  (islands, the kitchen floor, the dance floor, the bell tower ...). Arenas and the
  quest giver are chosen afterwards on the final terrain.
- ``flood`` runs after the paths are guaranteed: it pours the liquids (syrup sea,
  flooded nave, ink lakes, acid pools) that the player swims or wades through.

``keep`` lists (x, y, radius) circles that stay untouched: spawn, anchor point,
arenas, quest giver. All writes go straight into ``world.grid`` (the native core
views that buffer); the caller wakes the world afterwards.
"""

from __future__ import annotations

import math
import random
from collections import deque
from typing import Any

from src import materials as mat
from src.world import BORDER

Keep = list[tuple[int, int, int]]
SKIN = 6  # Aktenhalde: burnable paper only this deep behind any open cell


class _Cells:
    """Small helper around the world buffer (bounds, solid test, keep-out circles)."""

    def __init__(self, world: Any, keep: Keep) -> None:
        self.w, self.h, self.g = world.width, world.height, world.grid
        self.keep = keep
        self.world = world
        self.level: Any = None

    def inside(self, x: int, y: int) -> bool:
        return BORDER <= x < self.w - BORDER and BORDER <= y < self.h - BORDER

    def get(self, x: int, y: int) -> int:
        return self.g[y * self.w + x] if self.inside(x, y) else mat.BEDROCK

    def put(self, x: int, y: int, value: int) -> None:
        """Write a cell; keep circles only refuse matter (carving air buries nobody)."""
        if self.inside(x, y) and (value == mat.AIR or not self.kept(x, y)):
            self.g[y * self.w + x] = value

    def kept(self, x: int, y: int) -> bool:
        return any((x - kx) ** 2 + (y - ky) ** 2 < r * r for kx, ky, r in self.keep)

    def solid(self, x: int, y: int) -> bool:
        return mat.KIND[self.get(x, y)] in (mat.SOLID, mat.POWDER)

    def air(self, x: int, y: int) -> bool:
        return self.inside(x, y) and self.get(x, y) == mat.AIR

    def ellipse(
        self, cx: int, cy: int, rx: int, ry: int, value: int, only: set[int] | None = None
    ) -> None:
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / max(1, ry)
            half = int(rx * math.sqrt(max(0.0, 1 - dy * dy)))
            for x in range(cx - half, cx + half + 1):
                if only is None or self.get(x, y) in only:
                    self.put(x, y, value)

    def rect(
        self, x0: int, y0: int, x1: int, y1: int, value: int, only: set[int] | None = None
    ) -> None:
        for y in range(y0, y1):
            for x in range(x0, x1):
                if only is None or self.get(x, y) in only:
                    self.put(x, y, value)

    def floors(self, x0: int, y0: int, x1: int, y1: int, step: int = 3) -> list[tuple[int, int]]:
        """Air cells with solid ground right below (every ``step``-th column)."""
        found = []
        for x in range(max(BORDER, x0), min(self.w - BORDER, x1), step):
            for y in range(max(BORDER, y0), min(self.h - BORDER - 1, y1)):
                if self.air(x, y) and self.solid(x, y + 1):
                    found.append((x, y))
        return found

    def ceilings(self, x0: int, y0: int, x1: int, y1: int, step: int = 3) -> list[tuple[int, int]]:
        """Air cells with solid rock right above."""
        found = []
        for x in range(max(BORDER, x0), min(self.w - BORDER, x1), step):
            for y in range(max(BORDER + 1, y0), min(self.h - BORDER, y1)):
                if self.air(x, y) and self.solid(x, y - 1):
                    found.append((x, y))
        return found

    def pool(self, x: int, y: int, depth: int, liquid: int) -> int:
        """Fill the hollow around floor cell (x, y) up to ``depth`` cells with ``liquid``.
        Returns how many cells were filled."""
        filled = 0
        level = y - depth + 1
        for dx in (1, -1):
            cx = x if dx == 1 else x - 1
            while self.inside(cx, y) and self.air(cx, y) and abs(cx - x) < depth * 6:
                fy = y
                while fy + 1 < self.h - BORDER and self.air(cx, fy + 1) and fy - y < depth:
                    fy += 1
                if not self.solid(cx, fy + 1):
                    break  # the hollow is open below here: stop instead of leaking
                for yy in range(max(level, BORDER), fy + 1):
                    if self.air(cx, yy):
                        self.put(cx, yy, liquid)
                        filled += self.get(cx, yy) == liquid
                cx += dx
        return filled


def _id(key: str) -> int:
    return mat.MAT_ID[key]


# --------------------------------------------------------------------------- shape


def shape(
    world: Any, key: str, rng: random.Random, keep: Keep, level: Any = None
) -> dict[str, Any]:
    """Build the solid signature features of ``key``; returns state for ``flood``.

    The first two ``keep`` circles are spawn and exit: after the big carving they get a
    ledge to stand on, so nobody starts or ends on a floating leftover of the caves."""
    builder = _SHAPERS.get(key)
    if builder is None:
        return {}
    cells = _Cells(world, keep)
    cells.level = level  # the organism level under the features (spawn, exit, arena, vault)
    state = builder(cells, rng)
    ledge = _id(PERCH.get(key, "rock"))
    for x, y, r in keep[:2]:
        _perch(cells, x, y, r, ledge)
    return state


PERCH = {
    "fleischwelt": "bone",
    "aktenhalde": "aktendeckel",
    "glibbria": "zuckerguss",
    "kruemelreich": "kruemel",
    "sporenklub": "pilzhut",
    "abtei": "mauerwerk",
}


def _perch(c: _Cells, x: int, y: int, r: int, ledge: int) -> None:
    """Give the body at (x, y) ground: a ledge right under it if the carving left air."""
    for fy in range(y, y + r + 4):
        if c.solid(x, fy):
            return  # standing on something already
    feet = y + r // 2 + 3  # just below the feet of a body centred at (x, y)
    for yy in range(feet, feet + 4):
        for xx in range(x - 16, x + 17):
            if c.inside(xx, yy) and c.get(xx, yy) == mat.AIR:
                c.g[yy * c.w + xx] = ledge


def _shape_fleischwelt(c: _Cells, rng: random.Random) -> dict[str, Any]:
    """One organ per storey: the Schlund with rows of teeth and fangs as gates, the Magen
    with acid lakes between villi, the Knochenmark with bone columns and the round hall."""
    enamel = _id("enamel")
    band = c.h // 3
    for x, y in c.ceilings(0, 0, c.w, band, step=7):
        if rng.random() < 0.55:
            _tooth(c, x, y, 1, rng.randint(4, 9), enamel)
    for x, y in c.floors(0, 0, c.w, band, step=9):
        if rng.random() < 0.3:
            _tooth(c, x, y, -1, rng.randint(3, 6), enamel)
    level = c.level
    avoid = [(kx, ky, r + 60) for kx, ky, r in c.keep]
    spots = ((getattr(level, "arena", None), 160), (getattr(level, "vault", None), 100))
    for spot, radius in spots:
        if spot:
            avoid.append((spot[0], spot[1], radius))

    def clear(x: int, y: int, reach: int) -> bool:
        return all(math.dist((x, y), (ax, ay)) > reach + r for ax, ay, r in avoid)

    state: dict[str, Any] = {"caches": []}
    bone, flesh = _id("bone"), _id("flesh")
    for attempt in range(1500):  # Magen: the stomach lakes (flood pours the acid)
        rx, ry = rng.randint(90, 120), rng.randint(38, 48)
        cx = rng.randint(rx + 30, c.w - rx - 30)
        cy = rng.randint(int(c.h * 0.42), int(c.h * 0.6))
        if not clear(cx, cy, rx):
            continue
        rim = [  # the basin must be tight: no cave or shaft right under the acid
            (cx + round((rx + 5) * math.cos(a / 24 * math.pi)),
             cy + 8 + round((ry - 2) * math.sin(a / 24 * math.pi)))
            for a in range(25)
        ]  # fmt: skip
        if not all(c.solid(x, y) for x, y in rim):
            continue
        # it widens a cave of the storey; a sealed bubble only if nothing else fits at all
        above = [c.air(x, cy - dy) for dy in (4, 14, 24) for x in range(cx - rx, cx + rx, 12)]
        if sum(above) < len(above) * 0.3 and (attempt < 1200 or state.get("lakes")):
            continue
        c.ellipse(cx, cy, rx, ry, mat.AIR)
        for x in range(cx - rx + 24, cx + rx - 30, 36):  # rib stones across the acid
            if abs(x + 6 - cx) > 22:
                c.rect(x, cy + 6, x + 12, cy + 9, bone)
        c.rect(cx - 9, cy + 4, cx + 9, cy + ry, bone, only={mat.AIR})  # islet with the cache
        state.setdefault("lakes", []).append((cx, cy, rx, ry))
        state["caches"].append((cx, cy + 2))
        avoid.append((cx, cy, rx + 30))
        if len(state["lakes"]) == STOMACH_LAKES:
            break
    spawn = c.keep[0][:2] if c.keep else (c.w // 2, 0)
    for _ in range(200):  # Knochenmark: the round bone hall of the mid-boss
        r = BONE_HALL_RADIUS
        cx = rng.randint(r + 30, c.w - r - 30)
        cy = rng.randint(int(c.h * 0.68), c.h - r - 24)
        if not clear(cx, cy, r) or math.dist((cx, cy), spawn) < c.w * 0.3:
            continue
        c.ellipse(cx, cy, r + 5, r + 5, bone)
        c.ellipse(cx, cy, r, r, mat.AIR)
        floor = cy + int(r * 0.55)
        c.ellipse(cx, cy, r, r, flesh, only={mat.AIR})  # refill ...
        for y in range(cy - r, floor):  # ... and hollow out above the flesh floor
            half = int(r * math.sqrt(max(0.0, 1 - ((y - cy) / r) ** 2)))
            c.rect(cx - half, y, cx + half + 1, y + 1, mat.AIR)
        for side in (-1, 1):  # two doors at floor level, each a passage to the next cave
            edge = cx + side * int(r * 0.83)
            reach = next((d for d in range(16, 220) if c.air(edge + side * d, floor - 10)), 16)
            far = edge + side * reach
            c.rect(min(edge, far), floor - 24, max(edge, far) + 1, floor, mat.AIR)
        state["mid_arena"] = (cx - r + 8, floor - 60, cx + r - 8, floor)
        avoid.append((cx, cy, r + 30))
        break
    rects = [(ax - r, ay - r, ax + r, ay + r) for ax, ay, r in avoid]

    def fang(c: _Cells, rng: random.Random, x: int, root: int, reach: int, way: int) -> None:
        for k in range(-8, reach):  # a canine as thick as a tree, one to climb over
            half = max(1, round((reach - k) * 0.24))
            for dx in range(-half, half + 1):
                if c.air(x + dx, root + k * way):
                    c.put(x + dx, root + k * way, enamel)

    def villus(c: _Cells, rng: random.Random, x: int, root: int, reach: int, way: int) -> None:
        for dx in (-9, 0, 9):
            _pillar(c, x + dx, root, reach - abs(dx), way, 5, flesh)

    def marrow(c: _Cells, rng: random.Random, x: int, root: int, reach: int, way: int) -> None:
        _pillar(c, x, root, reach, way, 7, bone)  # a bone column, soft inside
        _pillar(c, x, root, reach - 5, way, 3, flesh)
        c.rect(x - 11, root - 2, x + 12, root + 3, bone, only={mat.AIR})

    _furnish_caves(c, rng, 0, band, (85, 125), fang, rects)
    _furnish_caves(c, rng, band, c.h * 2 // 3, (75, 110), villus, rects)
    _furnish_caves(c, rng, c.h * 2 // 3, c.h, (75, 110), marrow, rects)
    return state


STOMACH_LAKES = 2  # Fleischwelt: acid lakes in the middle storey


BONE_HALL_RADIUS = 52  # Fleischwelt: the mid-boss's round bone hall


def _tooth(c: _Cells, x: int, y: int, direction: int, length: int, value: int) -> None:
    """A pointed tooth growing from (x, y) downwards (1) or upwards (-1)."""
    for k in range(length):
        half = max(0, (length - k) // 3)
        for dx in range(-half, half + 1):
            if c.air(x + dx, y + k * direction):
                c.put(x + dx, y + k * direction, value)


def _shape_aktenhalde(c: _Cells, rng: random.Random) -> dict[str, Any]:
    """Three storeys, one per region, walked from left to right and back (same idea as the
    Kruemelreich, playtest 2026-12-09):

    - Registratur (top, start): a low aisle between filing shelves, hanging registers and
      paper avalanches; above it a narrow service crawl with filing cabinets full of loot.
    - Grossraumbuero (middle): cubicle walls, copiers and desks; the Sitzungssaal in its
      middle is the mid-boss arena.
    - Archivkeller (bottom): the organism's own caves, dark, with shelf boards and ink
      lakes (``flood``); the anchor point lies here.

    Stairwells are staggered (right half down to the office, left half down to the cellar);
    two Rohrpost shafts are the quick way. Aktenschraenke hide loot behind paper doors.
    """
    board, paper, ink = _id("aktendeckel"), _id("papier"), _id("tintenpapier")
    third = c.w // 3
    spawn = c.keep[0] if c.keep else (BORDER + 60, int(c.h * 0.3), 14)
    floor = spawn[1] + 9  # right under the feet of the starting player
    top = max(BORDER + 96, floor - REGISTRY_HIGH)
    office = floor + int((c.h - floor) * 0.45)
    office_top = office - OFFICE_HIGH
    state: dict[str, Any] = {"storeys": ((top, floor), (office_top, office))}

    # solid paper instead of the caves of the two upper storeys (the cellar keeps its own)
    pad = _save_lump(c, spawn[:2], 16, 16)
    _fill_band(c, BORDER, office + 10, paper, (floor + FLOOR_THICK + office_top) // 2, state)

    margin = BORDER + 24
    for y0, y1 in state["storeys"]:
        c.rect(margin, y0, c.w - margin, y1, mat.AIR)
        c.rect(BORDER, y1, c.w - BORDER, y1 + FLOOR_THICK, board)
    _restore_lump(c, pad)

    left = c.w // 2 - HALL_SIZE[0] // 2 + rng.randint(-24, 24)
    hall = _conference_hall(c, rng, left, office - HALL_SIZE[1], office_top, board, paper)
    state["mid_arena"] = hall
    shafts = [x + rng.randint(-8, 8) for x in (third, 2 * third)]
    down = rng.randint(int(c.w * 0.72), int(c.w * 0.82))  # Registratur -> Grossraumbuero
    cellar = _stairwell_spot(c, int(c.w * 0.12), int(c.w * 0.26), office + FLOOR_THICK)

    # furniture first, then the ways through it: a shaft is never blocked by a shelf
    ways = [(x - 16, x + 16) for x in shafts]
    _furnish(c, rng, _registry_piece, spawn[0] + rng.randint(45, 65), c.w - margin - 40,
             top, floor, [*ways, (down - 24, down + 24)])  # fmt: skip
    office_ways = [*ways, (cellar - 24, cellar + 24), (down - 30, down + 30)]
    office_ways.append((hall[0] - 34, hall[2] + 34))
    _furnish(c, rng, _office_piece, margin + 30, c.w - margin - 40,
             office_top, office, office_ways)  # fmt: skip
    caches = _service_crawl(c, rng, top, spawn[0], [*shafts, down], board, paper)
    for x in shafts:
        _tube(c, x, c.h // 9, c.h - c.h // 9, board, avoid=hall)
    c.rect(down - STAIR_WIDE // 2, floor, down + STAIR_WIDE // 2, office_top, mat.AIR)
    _landings(c, down, floor, office_top, board)
    _shelf_boards(c, rng, office + 40, c.h - 20, board, paper)
    _open_cellar(c, cellar, office + FLOOR_THICK + 10)
    _stairs_down(c, cellar, office, office + FLOOR_THICK + 10)

    _desks(c, rng, (margin, office - 2, c.w - margin, office + 1), board, paper, hall)
    state["pads"] = _stamp_pads(c, rng, office, [*office_ways, hall[0::2]], ink)
    state["caches"] = caches + _lockers(c, rng, board, paper, hall)
    return state


REGISTRY_HIGH = 118  # Aktenhalde: height of the aisle between the filing shelves
OFFICE_HIGH = 104  # Aktenhalde: height of the open-plan office
FLOOR_THICK = 6  # cardboard floors of both storeys
CRAWL_ABOVE, CRAWL_HIGH = 26, 28  # service crawl: wall between it and the aisle, height
STAIR_WIDE = 32  # stairwells between the storeys
CELLAR_SHAFT_MAX = 190  # the cellar stairwell digs at most this far down to the caves
PIECE_REACH = 0.62  # share of a storey's height a standing or hanging piece covers
VAULT_LUMP = (56, 36)  # half size of the treasure vault with its shell
VAULT_START_DISTANCE = 260  # the vault keeps this far from the start (as worldgen._vault)
HALL_SIZE = (208, 62)  # Sitzungssaal interior (cells): well below one screen (640 x 360)
GLAZE_STONES = 18  # Glibbria: sugar-glaze stepping stones between the islands
TUBE_WIDTH = 14  # Rohrpost shaft interior
LOCKER_SIZE = (14, 10)  # Aktenschrank interior
LOCKERS = 5  # hidden in the walls, besides the three cabinets in the service crawl
# Aktenhalde "Brandabschnitte": ink-paper lines cut the paper into sections (cells)
FIREBREAK_CELL = (160, 120)
FIREBREAK_THICKNESS = 3
INK_PER_THIRD = 700  # cells of ink in each third of the Archivkeller at least


def _furnish(
    c: _Cells, rng: random.Random, piece: Any, x: int, end: int, top: int, floor: int,
    ways: list[tuple[int, int]],
) -> None:  # fmt: skip
    """Line a storey with pieces, in turn standing and hanging, so nobody sees (or bombs)
    from one end to the other. ``ways`` (x ranges of shafts and halls) stay free."""
    hanging = False
    while x < end:
        wide = rng.randint(*PIECE_WIDE)
        blocked = next((b for a, b in ways if x < b and a < x + wide), None)
        if blocked is not None:
            x = blocked
            continue
        if x + wide > end:
            return
        piece(c, rng, x, x + wide, top, floor, hanging)
        hanging = not hanging
        x += wide + rng.randint(*PIECE_GAP)


PIECE_WIDE = (38, 62)
PIECE_GAP = (30, 52)  # room to stand, land and fight between two pieces


def _file_shelf(c: _Cells, rng: random.Random, x0: int, y0: int, x1: int, y1: int) -> None:
    """A filing shelf: cardboard frame and boards, upright files of uneven height between
    them. The gaps above the files keep the fire hopping from board to board."""
    board, files = _id("aktendeckel"), (_id("papier"), _id("papier"), _id("tintenpapier"))
    c.rect(x0, y0, x1, y1, mat.AIR)
    for wall in (x0, x1 - 2):
        c.rect(wall, y0, wall + 2, y1, board)
    c.rect(x0, y0, x1, y0 + 2, board)
    shelf = y1
    while shelf - y0 >= 10:
        c.rect(x0, shelf - 2, x1, shelf, board)
        room = min(SHELF_STEP, shelf - y0) - 4
        x = x0 + 2
        while x < x1 - 2:
            wide = min(rng.randint(3, 6), x1 - 2 - x)
            if rng.random() < 0.85:
                high = rng.randint(max(2, room - 5), max(2, room - 1))
                c.rect(x, shelf - 2 - high, x + wide, shelf - 2, rng.choice(files))
            x += wide
        shelf -= SHELF_STEP


SHELF_STEP = 14  # height of one shelf compartment


def _registry_piece(
    c: _Cells, rng: random.Random, x0: int, x1: int, top: int, floor: int, hanging: bool
) -> None:
    """Registratur: shelves on the floor or on legs, avalanches of paper; hanging registers."""
    board, paper = _id("aktendeckel"), _id("papier")
    reach = int((floor - top) * PIECE_REACH)
    if hanging:
        _file_shelf(c, rng, x0, top, x1, top + reach)
        return
    kind = rng.choice(("shelf", "shelf", "legs", "avalanche"))
    if kind == "avalanche":
        half = (x1 - x0) // 2
        c.ellipse(x0 + half, floor, half, reach, paper, only={mat.AIR})
    elif kind == "legs":  # walk under it or over it
        _file_shelf(c, rng, x0, floor - reach, x1, floor - LEG_ROOM)
        for leg in (x0, x1 - 3):
            c.rect(leg, floor - LEG_ROOM, leg + 3, floor - LEG_ROOM + 5, board)
    else:
        _file_shelf(c, rng, x0, floor - reach, x1, floor)


HALL_DOOR = 36  # doorways of the Sitzungssaal: the mid-boss stays, the player walks in
DESKS = 9  # free-standing desks in the office, besides the ones in the cubicles
LEG_ROOM = 27  # headroom under a shelf on legs (the player is 18 cells tall)


def _office_piece(
    c: _Cells, rng: random.Random, x0: int, x1: int, top: int, floor: int, hanging: bool
) -> None:
    """Grossraumbuero: cubicle walls, copiers with paper piles; hanging cabinets, lamps."""
    board, paper = _id("aktendeckel"), _id("papier")
    reach = int((floor - top) * PIECE_REACH)
    mid = (x0 + x1) // 2
    if hanging:
        if rng.random() < 0.6:
            _file_shelf(c, rng, x0, top, x1, top + reach)
            return
        c.rect(mid - 3, top, mid + 3, top + reach - 6, board)  # a thick lamp post
        c.rect(x0, top + reach - 6, x1, top + reach, board)
        return
    if rng.random() < 0.6:  # a cubicle: two walls, a desk in between
        for wall in (x0, x1 - 4):
            c.rect(wall, floor - reach, wall + 4, floor, board)
        c.rect(x0 + 4, floor - 12, x1 - 4, floor - 10, board)
        c.rect(mid - 5, floor - 12 - rng.randint(4, 9), mid + 5, floor - 12, paper)
        return
    high = rng.randint(30, 38)  # the copier, buried under its own output
    c.rect(x0, floor - high, x1, floor, board)
    c.rect(x0 + 4, floor - high + 6, x1 - 4, floor - 8, _id("tintenpapier"))
    c.ellipse(mid, floor - high, (x1 - x0) // 2 - 2, reach - high, paper, only={mat.AIR})


def _service_crawl(
    c: _Cells, rng: random.Random, top: int, spawn_x: int, avoid: list[int],
    board: int, paper: int,
) -> list[tuple[int, int]]:  # fmt: skip
    """The side route above the Registratur: a crawl space reached through three hatches,
    with a filing cabinet (loot behind a paper door) in each of its three nooks."""
    floor = top - CRAWL_ABOVE
    roof = floor - CRAWL_HIGH
    x0, x1 = int(c.w * 0.14), int(c.w * 0.94)
    c.rect(x0, roof, x1, floor, mat.AIR)
    c.rect(x0, floor, x1, floor + 3, board)
    part = (x1 - x0) // 3
    caches = []
    wide, high = LOCKER_SIZE
    for i in range(3):
        lo = x0 + i * part
        spots = [x for x in range(lo + 30, lo + part - 30) if all(abs(x - a) > 40 for a in avoid)]
        hatch = rng.choice([x for x in spots if abs(x - spawn_x) > 60] or spots)
        c.rect(hatch - 12, floor, hatch + 12, top + 1, mat.AIR)
        # no ink line (it does not burn) in the door, whichever side it is on
        far = [
            x for x in spots
            if abs(x - hatch) > 60 and all(
                xx % FIREBREAK_CELL[0] >= FIREBREAK_THICKNESS
                for xx in (x - 2, x - 1, x + wide, x + wide + 1)
            )
        ]  # fmt: skip
        x = rng.choice(far or spots)  # left inner edge of the cabinet
        c.rect(x - 14, roof - 18, x + wide + 14, roof, mat.AIR)  # a body fits over it
        c.rect(x - 2, floor - high - 4, x + wide + 2, floor, board)
        c.rect(x, floor - high - 2, x + wide, floor - 2, mat.AIR)
        door = x - 2 if rng.random() < 0.5 else x + wide
        c.rect(door, floor - high - 1, door + 2, floor - 2, paper)
        caches.append((x + wide // 2, floor - 3))
    return caches


def _fill_band(
    c: _Cells, y0: int, y1: int, value: int, vault_y: int, state: dict[str, Any]
) -> None:
    """Close the organism's caves between rows ``y0`` and ``y1`` with ``value``. A treasure
    vault in there moves to row ``vault_y`` (thick rock between two storeys)."""
    vault = getattr(c.level, "vault", None)
    lump = None
    if vault and vault[1] - VAULT_LUMP[1] < y1 and vault[1] + VAULT_LUMP[1] > y0:
        lump = _save_lump(c, vault, *VAULT_LUMP)
    row = bytes([value]) * (c.w - 2 * BORDER)
    for y in range(y0, y1):
        c.g[y * c.w + BORDER : (y + 1) * c.w - BORDER] = row
    if lump:
        shift = vault_y - vault[1]
        vault_x = _vault_column(c, vault[0], vault_y)
        aside = vault_x - vault[0]
        _restore_lump(c, [(x + aside, y + shift, cell) for x, y, cell in lump if cell != value])
        state["vault"] = (vault_x, vault_y)


def _vault_column(c: _Cells, x: int, y: int) -> int:
    """Column for a vault moved to row ``y``: the other edge of the map if it would now lie
    beside the start with its guardian (playtest 2026-12-23) and there is room over there."""
    if not c.keep or math.dist((x, y), c.keep[0][:2]) >= VAULT_START_DISTANCE:
        return x
    other = c.w - 1 - x
    near = [(kx, ky, 100) for kx, ky, _r in c.keep[1:]]
    arena = getattr(c.level, "arena", None)
    if arena:
        near.append((arena[0], arena[1], 216))
    return x if any(math.dist((other, y), (ax, ay)) < r for ax, ay, r in near) else other


def _stairs_down(c: _Cells, x: int, y0: int, open_from: int) -> None:
    """A stairwell from row ``y0`` down into the first open cave below row ``open_from``."""
    cells = range(x - STAIR_WIDE // 2, x + STAIR_WIDE // 2)
    for y in range(y0, min(c.h - BORDER, y0 + CELLAR_SHAFT_MAX)):
        if y > open_from and all(c.air(xx, y) for xx in cells):
            return
        c.rect(cells.start, y, cells.stop, y + 1, mat.AIR)


def _stairs_up(c: _Cells, x0: int, x1: int, y: int) -> int:
    """A stairwell from row ``y`` up into the caves above, where they lie closest between
    ``x0`` and ``x1``. Returns its middle column."""
    half = STAIR_WIDE // 2

    def rise(x: int) -> int:
        cells = (x - half, x, x + half - 1)
        return next((d for d in range(1, y) if all(c.air(xx, y - d) for xx in cells)), y)

    best = min(range(x0, x1, 6), key=rise)
    c.rect(best - half, y - min(rise(best), CELLAR_SHAFT_MAX), best + half, y + 1, mat.AIR)
    return best


def _furnish_caves(
    c: _Cells, rng: random.Random, y0: int, y1: int, step: tuple[int, int], piece: Any,
    avoid: list[tuple[int, int, int, int]],
) -> None:  # fmt: skip
    """Set pieces into the organism's own caves between ``y0`` and ``y1``, in turn standing
    and hanging. Each covers about half of the open height and leaves PASS_ROOM free, so it
    breaks the view but never the way. ``piece(c, rng, x, root, reach, direction)``."""
    hanging = False
    x = BORDER + 60
    while x < c.w - BORDER - 60:
        y = y0
        while y < y1:
            if not c.air(x, y):
                y += 1
                continue
            roof = y
            while y < c.h - BORDER and c.air(x, y):
                y += 1
            high = y - roof
            if not PASS_ROOM + 14 <= high <= CAVE_HIGH_MAX or roof <= y0 or not c.solid(x, y + 3):
                continue  # a crack, a shaft or a hall: leave it
            if any(_in_rect(rect, x, roof + high // 2, 34) for rect in avoid):
                continue
            if any(abs(x - kx) < r + 46 and roof - 20 < ky < y + 20 for kx, ky, r in c.keep):
                continue
            tight = _clearance(c, x, roof + high // 2, 16)  # lumpy roofs, sloping floors
            reach = min(int(high * 0.55), tight - PASS_ROOM + (6 if hanging else 0))
            if reach < 14:
                continue
            piece(c, rng, x, roof if hanging else y - 1, reach, 1 if hanging else -1)
            hanging = not hanging
        x += rng.randint(*step)


def _clearance(c: _Cells, x: int, y: int, half: int) -> int:
    """Open height around row ``y`` that all columns within ``half`` of ``x`` share."""
    up = down = CAVE_HIGH_MAX
    for xx in range(x - half, x + half + 1, 4):
        up = min(up, next((d for d in range(up) if not c.air(xx, y - d)), up))
        down = min(down, next((d for d in range(down) if not c.air(xx, y + d)), down))
    return up + down


PASS_ROOM = 38  # free height a piece in a cave always leaves (the player is 18 cells tall)
CAVE_HIGH_MAX = 135  # taller open columns are shafts


def _pillar(
    c: _Cells, x: int, root: int, reach: int, direction: int, half: int, value: int
) -> None:
    """A round-ended column growing from cell (x, root) down (1) or up (-1); it reaches a
    little into the rock so it stands on uneven ground too."""
    for k in range(-8, reach):
        tip = reach - k
        wide = half if tip > half else round(math.sqrt(max(0, half * half - (half - tip) ** 2)))
        for dx in range(-wide, wide + 1):
            if c.air(x + dx, root + k * direction):
                c.put(x + dx, root + k * direction, value)


def _stairwell_spot(c: _Cells, x0: int, x1: int, y: int) -> int:
    """The column between ``x0`` and ``x1`` where the caves lie closest below row ``y``."""

    def drop(x: int) -> int:
        cells = (x - STAIR_WIDE // 2, x, x + STAIR_WIDE // 2 - 1)
        start = y + 10
        return next(
            (yy for yy in range(start, c.h - BORDER) if all(c.air(xx, yy) for xx in cells)), c.h
        )

    return min(range(x0, x1, 6), key=drop)


def _open_cellar(c: _Cells, x: int, y: int) -> None:
    """Make the cellar caves one connected walk from the stairwell to the anchor point. The
    organism guaranteed that way only through the storeys that were filled in; repairing it
    later would dig a shortcut from the office straight down to the anchor point."""
    from src.worldgen import ensure_path  # worldgen imports the universes itself

    exit_point = getattr(c.level, "exit", None)
    cells = range(x - STAIR_WIDE // 2, x + STAIR_WIDE // 2)
    foot = next((yy for yy in range(y, c.h - BORDER) if all(c.air(xx, yy) for xx in cells)), None)
    if exit_point and foot is not None:
        ensure_path(c.world, (x - 4, foot + 8), exit_point)


def _landings(c: _Cells, x: int, y0: int, y1: int, board: int) -> None:
    """Small ledges on alternating sides of a stairwell: rest on the way back up."""
    half = STAIR_WIDE // 2
    for i, y in enumerate(range(y0 + 30, y1 - 10, 30)):
        lx = x - half if i % 2 else x + half - 9
        c.rect(lx, y, lx + 9, y + 2, board)


def _stamp_pads(
    c: _Cells, rng: random.Random, floor: int, ways: list[tuple[int, int]], rim: int
) -> list[tuple[int, int, int]]:
    """Shallow basins in the office floor (``flood`` fills them with stamp ink to drink)."""
    pads: list[tuple[int, int, int]] = []
    for _ in range(300):
        if len(pads) == 3:
            break
        x, half = rng.randint(60, c.w - 60), rng.randint(9, 13)
        if any(x + half + 6 > a and x - half - 6 < b for a, b in ways):
            continue
        if any(abs(x - px) < 120 for px, _y, _h in pads):
            continue
        if not all(c.air(xx, floor - 1) for xx in range(x - half, x + half + 1)):
            continue
        c.rect(x - half - 2, floor, x + half + 2, floor + FLOOR_THICK, rim)
        c.rect(x - half, floor, x + half, floor + 4, mat.AIR)
        pads.append((x, floor, half))
    return pads


def _shelf_boards(
    c: _Cells, rng: random.Random, y0: int, y1: int, board: int, paper: int
) -> None:
    """Shelf boards with stacks of files across the open caves of the cellar."""
    for y in range(y0, y1, 34):
        x = BORDER + rng.randint(0, 30)
        while x < c.w - 40:
            length, gap = rng.randint(18, 28), rng.randint(40, 90)
            probes = (x, x + length // 2, x + length)
            # only where a body still fits above and below the board (a shelf across a low
            # passage would wall it off - playtest 2026-12-05, sideways caves)
            if all(c.air(xx, y + dy) for xx in probes for dy in (-24, -12, 0, 12, 24)):
                c.rect(x, y, x + length, y + 2, board, only={mat.AIR})
                for _ in range(rng.randint(1, 2)):  # stacks of files on the board
                    sx, wide = x + rng.randint(1, length - 7), rng.randint(3, 6)
                    c.rect(sx, y - rng.randint(3, 8), sx + wide, y, paper, only={mat.AIR})
            x += length + gap


def _conference_hall(
    c: _Cells, rng: random.Random, left: int, top: int, ceiling: int, board: int, paper: int
) -> tuple[int, int, int, int]:
    """The Sitzungssaal inside the office: a lowered ceiling and side walls with a doorway
    make it a room of its own. Paper floor on cardboard, tables and galleries."""
    wide, high = HALL_SIZE
    right, floor = left + wide, top + high
    c.rect(left - 6, ceiling, right + 6, top, paper)
    c.rect(left - 6, top - 3, right + 6, top, board)  # ceiling beam
    for wall in (left - 6, right):
        c.rect(wall, top, wall + 6, floor - HALL_DOOR, board)
    c.rect(left, top, right, floor, mat.AIR)
    c.rect(left - 2, floor + 2, right + 2, floor + FLOOR_THICK, board)  # cardboard under ...
    c.rect(left - 2, floor, right + 2, floor + 2, paper)  # ... a paper floor that can burn
    tables = max(2, wide // 62)
    for i in range(tables):  # conference tables: hop on, fight from, hide behind
        tx = left + (i + 1) * wide // (tables + 1) + rng.randint(-6, 6)
        half = rng.randint(11, 15)
        c.rect(tx - half, floor - 10, tx + half, floor - 8, board)
        for leg in (tx - half + 2, tx + half - 4):
            c.rect(leg, floor - 8, leg + 2, floor, board)
        if rng.random() < 0.7:  # a stack of files on the table
            sx = tx + rng.randint(-half + 2, half - 7)
            c.rect(sx, floor - 10 - rng.randint(3, 6), sx + rng.randint(3, 5), floor - 10, paper)
    for side, gy in ((0, floor - HALL_DOOR), (1, floor - HALL_DOOR)):
        length = rng.randint(20, 28)  # ends before the first table: the way in stays open
        gx = left if side == 0 else right - length
        c.rect(gx, gy, gx + length, gy + 2, board)  # galleries along both walls
    return (left, top, right, floor)


def _solids() -> set[int]:
    return {i for i, kind in enumerate(mat.KIND) if kind in (mat.SOLID, mat.POWDER)}


def _in_rect(rect: tuple[int, int, int, int] | None, x: int, y: int, pad: int = 0) -> bool:
    return rect is not None and (
        rect[0] - pad <= x < rect[2] + pad and rect[1] - pad <= y < rect[3] + pad
    )


def _tube(
    c: _Cells, x: int, y0: int, y1: int, board: int,
    avoid: tuple[int, int, int, int] | None = None,
) -> None:  # fmt: skip
    """A Rohrpost shaft: a straight vertical way through the paper with cardboard walls
    (only where there was paper: caves it crosses stay open) and rest ledges for
    levitating up."""
    half = TUBE_WIDTH // 2
    solid = _solids() - {mat.BEDROCK}
    for y in range(y0, y1):
        if _in_rect(avoid, x, y, half + 4):
            continue
        for wx in (*range(x - half - 2, x - half), *range(x + half, x + half + 2)):
            if c.get(wx, y) in solid:
                c.put(wx, y, board)
        c.rect(x - half, y, x + half, y + 1, mat.AIR)
        if (y - y0) % 30 == 29:
            left = ((y - y0) // 30) % 2 == 0
            if not c.solid(x - half - 1 if left else x + half, y):
                continue  # crossing an open storey: no ledge hanging in mid-air
            lx = x - half if left else x + half - 5
            c.rect(lx, y, lx + 5, y + 2, board)


def _desks(
    c: _Cells, rng: random.Random, area: tuple[int, int, int, int], board: int, paper: int,
    hall: tuple[int, int, int, int] | None,
) -> None:  # fmt: skip
    """Grossraumbuero: desks on the floors of ``area`` (small platforms, some with files)."""
    floors = c.floors(*area, step=11)
    rng.shuffle(floors)
    placed: list[tuple[int, int]] = []
    for x, y in floors:
        if len(placed) >= DESKS:
            break
        if _in_rect(hall, x, y, 12):
            continue
        if any(abs(x - px) < 40 and abs(y - py) < 24 for px, py in placed):
            continue
        room = [(xx, yy) for xx in range(x - 9, x + 10, 3) for yy in range(y - 30, y - 6, 4)]
        if not all(c.air(xx, yy) for xx, yy in room):
            continue  # needs room for the desk and a standing body on it
        feet = [next((d for d in range(1, 8) if c.solid(lx, y + d)), 0) for lx in (x - 8, x + 8)]
        if not all(feet):
            continue  # too steep for a desk
        c.rect(x - 9, y - 9, x + 10, y - 7, board)
        for leg, drop in zip((x - 8, x + 7), feet, strict=True):
            c.rect(leg, y - 7, leg + 2, y + drop, board, only={mat.AIR})
        if rng.random() < 0.5:
            sx = x + rng.randint(-7, 3)
            c.rect(sx, y - 9 - rng.randint(2, 5), sx + rng.randint(3, 5), y - 9, paper)
        placed.append((x, y))


def _lockers(
    c: _Cells, rng: random.Random, board: int, paper: int,
    hall: tuple[int, int, int, int] | None,
) -> list[tuple[int, int]]:  # fmt: skip
    """Aktenschraenke: cardboard boxes inside the paper walls right next to a cave, closed
    by a paper door towards the cave. Returns the floor centre inside each locker."""
    wide, high = LOCKER_SIZE
    found: list[tuple[int, int]] = []
    for _ in range(12000):  # the sideways caves have fewer steep walls to hide them in
        if len(found) >= LOCKERS:
            break
        x, y = rng.randint(BORDER + 8, c.w - BORDER - wide - 8), rng.randint(40, c.h - 40 - high)
        box = (x - 2, y - 2, x + wide + 2, y + high + 2)
        if any(abs(x - fx) < 120 and abs(y - fy) < 90 for fx, fy in found):
            continue
        if _in_rect(hall, x + wide // 2, y + high // 2, 30):
            continue
        # the door must not sit on a firebreak line (ink paper does not burn)
        if any((yy % FIREBREAK_CELL[1]) < FIREBREAK_THICKNESS for yy in range(y + 1, y + high)):
            continue
        cells = [(xx, yy) for yy in range(box[1], box[3], 2) for xx in range(box[0], box[2], 2)]
        if any(c.get(xx, yy) != paper or c.kept(xx, yy) for xx, yy in cells):
            continue
        side = rng.choice((-1, 1))
        edge = box[0] if side == -1 else box[2] - 1
        gap = next((d for d in range(1, 7) if c.air(edge + side * d, y + high - 2)), 0)
        if not gap or not all(c.air(edge + side * gap, yy) for yy in range(y + 2, y + high)):
            continue
        cave = edge + side * gap
        if any((xx % FIREBREAK_CELL[0]) < FIREBREAK_THICKNESS
               for xx in range(min(edge, cave) - 2, max(edge, cave) + 3)):  # fmt: skip
            continue
        c.rect(*box, board)
        c.rect(x, y, x + wide, y + high, mat.AIR)
        door = edge if side == -1 else edge - 1  # the two frame columns facing the cave
        c.rect(door, y + 1, door + 2, y + high, paper)
        found.append((x + wide // 2, y + high - 1))
    return found


def _shape_glibbria(c: _Cells, rng: random.Random) -> dict[str, Any]:
    """Floating jelly islands over the syrup sea (bible 03) instead of jelly caves.

    The organism caves are wiped (only the treasure vault survives as a lump); then:
    a start island under the spawn, a bowl island as mid-boss arena ("Gelee-Schuessel"),
    an exit island far from the start (in a boss slot: the boss bowl), islands on several
    heights to bounce between, a few big ones with a chewing-gum cave and a cache inside,
    domes rising out of the sea as shores, and sugar-glaze stepping stones.
    """
    jelly, red, glaze = _id("glibber"), _id("glibber_rot"), _id("zuckerguss")
    line = int(c.h * SEA_LEVEL)
    level = c.level
    vault = getattr(level, "vault", None)
    lump = _save_lump(c, vault, 56, 36) if vault else None
    table = bytes(mat.BEDROCK if i == mat.BEDROCK else mat.AIR for i in range(256))
    for y in range(BORDER, c.h - BORDER):
        c.g[y * c.w : (y + 1) * c.w] = c.g[y * c.w : (y + 1) * c.w].translate(table)
    keep, c.keep = c.keep, []  # islands are built below feet: nobody gets buried
    boxes: list[tuple[int, int, int, int]] = []
    if lump:
        boxes.append((vault[0] - 56, vault[1] - 36, vault[0] + 56, vault[1] + 36))

    def free(cx: int, top: int, rx: int, depth: int) -> bool:
        box = (cx - rx - 22, top - 44, cx + rx + 22, top + depth + 20)
        if box[0] < BORDER + 4 or box[2] > c.w - BORDER - 4 or box[1] < BORDER + 4:
            return False
        return not any(box[0] < o[2] and o[0] < box[2] and box[1] < o[3] and o[1] < box[3]
                       for o in boxes)  # fmt: skip

    def add(cx: int, top: int, rx: int, depth: int, flat: bool = False) -> None:
        boxes.append((cx - rx, top - 24, cx + rx, top + depth))
        _island(c, rng, cx, top, rx, depth, jelly, flat)

    state: dict[str, Any] = {"caches": []}
    sx, sy = (keep[0][0], keep[0][1] + 9) if keep else (c.w // 2, c.h // 5)  # spawn feet
    add(sx + rng.randint(-20, 20), sy, rng.randint(64, 80), rng.randint(30, 36), flat=True)
    far = 1 if sx < c.w // 2 else -1  # the side with more room: exit there, mid-boss opposite
    if abs(sx - c.w // 2) < c.w // 8:
        far = rng.choice((-1, 1))
    boss_slot = getattr(level, "arena", None) is not None
    # from left to right: start, the mid-boss's bowl in the middle, the anchor point far away
    places = (("mid", 95, (-0.08, 0.12)), ("exit", 120 if boss_slot else 60, (0.28, 0.4)))
    for role, radius, reach in places:
        for _ in range(120):
            cx = c.w // 2 + far * rng.randint(int(c.w * reach[0]), int(c.w * reach[1]))
            top = rng.randint(int(c.h * 0.42), line - 110)
            if not free(cx, top, radius, 48):
                continue
            if role == "exit" and not boss_slot:
                add(cx, top, radius, 34, flat=True)
                state["exit"] = (cx, top - 12)
            else:
                add(cx, top, radius, 48, flat=True)
                floor = _bowl(c, cx, top, radius)
                rect = (cx - radius + 16, floor - 60, cx + radius - 16, floor)
                if role == "mid":
                    state["mid_arena"] = rect
                else:  # the boss waits in the bowl, the anchor point is behind it
                    state["arena"] = (cx, floor - 30)
                    state["exit"] = (cx, floor - 12)
            break
    if "exit" in state and len(keep) > 1:
        keep[1] = (*state["exit"], keep[1][2])
        state["quest_target"] = state["exit"]  # the cow escort ends on the anchor island
    tiers = (0.2, 0.37, 0.54, 0.7)
    columns = list(enumerate(range(90, c.w - 90, 135)))
    rng.shuffle(columns)
    for column, x0 in columns:
        for tier in tiers:
            if rng.random() < 0.12:
                continue
            caves = len(state["caches"])  # at least two gum caves, at most four
            big = caves < 2 or (caves < 4 and rng.random() < 0.2)
            rx = rng.randint(86, 104) if big else rng.randint(44, 78)
            depth = rng.randint(50, 58) if big else rng.randint(22, 40)
            cx = x0 + rng.randint(-30, 30)
            top = int(c.h * tier) + (column % 2) * 58 + rng.randint(-26, 26)
            if top > line - 75 or not free(cx, top, rx, depth):
                continue
            add(cx, top, rx, depth)
            if big:
                state["caches"].append(_gum_cave(c, rng, cx, top, rx))
    for _ in range(40):  # Sirupkueste: domes rising out of the sea, the way back up
        rx, ry = rng.randint(80, 130), rng.randint(50, 70)
        cx, peak = rng.randint(BORDER + rx, c.w - BORDER - rx), line - int(ry * 0.55)
        if free(cx, peak, rx, ry):
            boxes.append((cx - rx, peak - 24, cx + rx, c.h))
            c.ellipse(cx, line + int(ry * 0.45), rx, ry, jelly)
    stones = 0
    for _ in range(400):  # sugar-glaze stepping stones in the gaps (hard: no bounce)
        x, y = rng.randint(40, c.w - 40), rng.randint(90, line - 60)
        length = rng.randint(18, 30)
        if stones < GLAZE_STONES and free(x, y, length // 2 + 30, 3):
            stones += 1
            boxes.append((x - length // 2, y - 24, x + length // 2, y + 3))
            c.rect(x - length // 2, y, x + length // 2, y + 3, glaze)
    for _ in range(60):  # raspberry jelly lumps
        x, y = rng.randint(BORDER, c.w - BORDER), rng.randint(BORDER, line)
        if c.get(x, y) == jelly:
            c.ellipse(x, y, rng.randint(6, 14), rng.randint(5, 10), red, only={jelly})
    _icicles(c, rng, line, glaze, jelly)
    if lump:
        _restore_lump(c, lump)
    sirup = _id("brausesirup")  # the sea is part of the terrain: arenas never end up in it
    sea = bytes(sirup if i == mat.AIR else i for i in range(256))
    for y in range(line, c.h - BORDER):
        c.g[y * c.w : (y + 1) * c.w] = c.g[y * c.w : (y + 1) * c.w].translate(sea)
    c.keep = keep
    for kx, ky, _r in keep[:2]:  # room for the body at spawn and anchor point
        c.rect(kx - 7, ky - 12, kx + 8, ky + 9, mat.AIR)
    return state


def _island(
    c: _Cells, rng: random.Random, cx: int, top: int, rx: int, depth: int, value: int,
    flat: bool = False,
) -> None:  # fmt: skip
    """A floating island: gently hilly top (flat on request), rounded belly."""
    p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    for x in range(cx - rx, cx + rx + 1):
        t = (x - cx) / rx
        edge = math.sqrt(max(0.0, 1 - t * t))
        hill = 0.0 if flat else 3.5 * math.sin(x * 0.06 + p1) + 1.5 * math.sin(x * 0.17 + p2)
        y0 = top + round(hill * edge + (1 - edge) * 8)
        y1 = top + round(depth * edge**0.7) + 2
        for y in range(y0, y1):
            c.put(x, y, value)


def _icicles(c: _Cells, rng: random.Random, line: int, glaze: int, jelly: int) -> None:
    """Glaze and jelly dripping from the islands' bellies: cover in the open sky, so nobody
    sees from one end of Glibbria to the other."""
    bellies = c.ceilings(BORDER, BORDER, c.w, line - 60, step=31)
    rng.shuffle(bellies)
    placed = 0
    for x, y in bellies:
        if placed >= ICICLES:
            break
        if c.get(x, y - 1) != jelly or not c.air(x, y + 4):
            continue
        room = next((d for d in range(1, 150) if not c.air(x, y + d)), 150)
        reach = min(rng.randint(26, 62), room - 56)  # a body and a hop fit below
        if reach < 20:
            continue
        thick, value = rng.uniform(0.16, 0.26), rng.choice((glaze, jelly))
        for k in range(-6, reach):  # pointed, like something that dripped for ages
            half = round((reach - k) * thick)
            c.rect(x - half, y + k, x + half + 1, y + k + 1, value, only={mat.AIR})
        placed += 1


ICICLES = 34


def _bowl(c: _Cells, cx: int, top: int, radius: int) -> int:
    """Carve the "Gelee-Schuessel" into a flat island: a wide floor between jelly rims.
    Returns the floor row."""
    floor = top + 22
    half = radius - 16
    jelly = _id("glibber")
    for side in (-1, 1):  # raised rims: the bowl's bouncing walls
        c.ellipse(cx + side * (half + 7), top - 2, 9, 14, jelly)
    for y in range(top - 12, floor):
        inset = max(0, 6 - (floor - y)) * 2  # rounded corners at the floor
        c.rect(cx - half + inset, y, cx + half - inset, y + 1, mat.AIR)
    return floor


def _gum_cave(c: _Cells, rng: random.Random, cx: int, top: int, rx: int) -> tuple[int, int]:
    """Kaugummi-Hoehle inside a big island: a shaft from the top, chewing gum on the floor
    and a sugar pedestal in the middle. Returns where the cache lies."""
    cy, half = top + 27, int(rx * 0.45)
    c.ellipse(cx, cy, half, 13, mat.AIR)
    shaft = cx + rng.choice((-1, 1)) * int(half * 0.6)
    c.rect(shaft - 7, top - 10, shaft + 7, cy, mat.AIR)
    c.rect(cx - half, cy + 9, cx + half, cy + 14, _id("kaugummi"), only={mat.AIR})
    c.rect(cx - 6, cy + 8, cx + 7, cy + 14, _id("zuckerguss"))
    return (cx, cy + 7)


def _save_lump(c: _Cells, centre: tuple[int, int], rx: int, ry: int) -> list[tuple[int, int, int]]:
    """Remember the cells of an ellipse (the treasure vault) across the wipe."""
    cx, cy = centre
    cells = []
    for y in range(cy - ry, cy + ry + 1):
        half = int(rx * math.sqrt(max(0.0, 1 - ((y - cy) / ry) ** 2)))
        for x in range(cx - half, cx + half + 1):
            if c.inside(x, y):
                cells.append((x, y, c.g[y * c.w + x]))
    return cells


def _restore_lump(c: _Cells, cells: list[tuple[int, int, int]]) -> None:
    for x, y, value in cells:
        c.g[y * c.w + x] = value


def _shape_kruemelreich(c: _Cells, rng: random.Random) -> dict[str, Any]:
    """Noita-style, horizontal (playtest 2026-12-09: the open kitchen hall made one bomb
    win the level): a low kitchen strip along the tile floor, walled in by the tiled
    kitchen wall with a few cupboards to climb into, crossed by things that stand on the
    floor or hang from above, the fridge's dark crawl space at its end. Holes in the tiles
    drop into the ant colony in the caves below, which runs on to the anchor point."""
    tile, crumb, sugar = _id("fliese"), _id("kruemel"), _id("zucker")
    fluff, brosel, pea = _id("staubfluse"), _id("brosel"), _id("rock")
    air = {mat.AIR}
    floor = int(c.h * 0.42)
    top = max(BORDER + 8, floor - KITCHEN_HIGH)
    spawn = c.keep[0] if c.keep else (BORDER + 60, floor - 20, 14)
    if spawn[1] - spawn[2] - 12 < top:  # the start always lies inside the kitchen strip
        top = max(BORDER + 8, spawn[1] - spawn[2] - 12)
    c.rect(BORDER, BORDER, c.w - BORDER, top, tile)  # the kitchen wall
    c.rect(BORDER, top, c.w - BORDER, floor, mat.AIR)  # the kitchen strip
    holes = []
    x = BORDER
    while x < c.w - BORDER:  # tiles; now and then a hole where crumbs fell through
        span = rng.randint(*TILE_RUN)
        c.rect(x, floor, min(x + span, c.w - BORDER), floor + 6, tile)
        x += span
        if x < c.w - BORDER - 40 and abs(x - spawn[0]) > 60:
            hole = rng.randint(24, 30)
            holes.append((x, x + hole))
            x += hole
    for x0, x1 in holes:  # each hole opens into the caves below (a short shaft at most)
        for y in range(floor + 6, min(c.h - BORDER, floor + 6 + SHAFT_MAX)):
            if all(c.air(xx, y) for xx in range(x0, x1)):
                break
            c.rect(x0, y, x1, y + 1, mat.AIR)
    fridge_x = int(c.w * 0.62)
    crawl = floor - FRIDGE_CRAWL
    c.rect(fridge_x, top, c.w - BORDER, crawl, tile)  # the fridge: a low crawl space
    for _ in range(7):  # dust bunnies under the fridge
        fx = rng.randint(fridge_x + 30, c.w - 30)
        rx, ry = rng.randint(7, 12), rng.randint(4, 6)
        c.ellipse(fx, floor - ry, rx, ry, fluff, only=air)
    px = rng.randint(fridge_x + 60, fridge_x + 160)  # the pea rolled under the fridge
    c.ellipse(px, floor - 12, 12, 12, pea, only=air)
    cup = _teacup(c, fridge_x - 88, floor, tile, brosel)  # the mid-boss arena (bible 03)
    caches = _shelf_route(c, rng, top, spawn[0], fridge_x, crawl, crumb)
    x = spawn[0] + rng.randint(50, 70)
    hanging = False
    table_done = False
    while x < fridge_x - 190:  # things block the view: from above, then from the floor
        if hanging:
            x = _hanging(c, rng, x, top, tile, crumb, fluff)
        elif not table_done and x > c.w * 0.18:
            x = _table(c, rng, x, top, floor, crumb, tile)
            table_done = True
        else:
            x = _floor_piece(c, rng, x, top, floor, crumb, sugar)
        hanging = not hanging
        x += rng.randint(*OBSTACLE_STEP)
    _hanging(c, rng, fridge_x - 175, top, tile, crumb, fluff)  # hides the cup until close
    for _ in range(16):  # sugar grains
        sx, size = rng.randint(30, c.w - 30), rng.randint(4, 8)
        c.rect(sx, floor - size, sx + size, floor, sugar, only=air)
    for i in range(6):  # colony chambers, the last one is the queen's
        r = 46 if i == 5 else rng.randint(20, 32)
        cx = rng.randint(80, c.w - 80) if i < 5 else c.w // 2 + rng.randint(-200, 200)
        cy = rng.randint(floor + 60, c.h - 60)
        c.ellipse(cx, cy, r, int(r * 0.7), mat.AIR)
        c.rect(cx - r, cy + int(r * 0.7) - 4, cx + r, cy + int(r * 0.7) + 1, brosel, only=air)
        if i < 3:  # three of them are store rooms
            caches.append((cx, cy + int(r * 0.7) - 6))
    return {"floor": floor, "mid_arena": cup, "caches": caches, "kitchen": (top, floor)}


KITCHEN_HIGH = 128  # Kruemelreich: height of the kitchen strip above the tile floor
TILE_RUN = (240, 380)  # tile runs between two holes down into the colony
SHAFT_MAX = 90  # a hole digs at most this far down to reach the caves
FRIDGE_CRAWL = 46  # height of the crawl space under the fridge
OBSTACLE_STEP = (45, 75)  # gap between two things in the kitchen strip
OBSTACLE_REACH = 0.62  # share of the strip a hanging or standing piece covers
SHELF_ABOVE, SHELF_HIGH = 38, 30  # the shelf route: wall between it and the kitchen, height


def _hanging(
    c: _Cells, rng: random.Random, x: int, top: int, tile: int, crumb: int, fluff: int
) -> int:
    """Something hanging down from the wall: a drawer, a dish towel of fluff or a lamp.
    Returns where it ends."""
    air = {mat.AIR}
    reach = int(KITCHEN_HIGH * OBSTACLE_REACH)
    kind = rng.choice(("drawer", "drawer", "towel", "lamp"))
    if kind == "drawer":
        w = rng.randint(40, 70)
        c.rect(x, top, x + w, top + reach, tile, only=air)
        c.rect(x + w // 2 - 3, top + reach, x + w // 2 + 3, top + reach + 3, crumb, only=air)
        return x + w
    if kind == "towel":
        w = rng.randint(18, 28)
        c.rect(x, top, x + w, top + reach, fluff, only=air)
        return x + w
    shade = rng.randint(14, 20)
    c.rect(x + shade, top, x + shade + 2, top + reach - 10, tile, only=air)
    c.ellipse(x + shade + 1, top + reach - 4, shade, 7, tile, only=air)
    return x + 2 * shade


def _floor_piece(
    c: _Cells, rng: random.Random, x: int, top: int, floor: int, crumb: int, sugar: int
) -> int:
    """Something standing on the tiles: a crumb pile, a sugar cube or a bread crust.
    Returns where it ends."""
    air = {mat.AIR}
    high = int((floor - top) * OBSTACLE_REACH)
    kind = rng.choice(("pile", "cube", "crust"))
    if kind == "pile":
        rx = rng.randint(28, 40)
        c.ellipse(x + rx, floor, rx, high, crumb, only=air)
        return x + 2 * rx
    if kind == "cube":
        c.rect(x, floor - high + 8, x + high - 8, floor, sugar, only=air)
        return x + high - 8
    w = rng.randint(60, 80)  # a crust arch: under it a little cave
    c.ellipse(x + w // 2, floor, w // 2, high, crumb, only=air)
    c.ellipse(x + w // 2, floor, w // 2 - 12, high - 14, mat.AIR)
    return x + w


def _table(
    c: _Cells, rng: random.Random, x: int, top: int, floor: int, crumb: int, tile: int
) -> int:
    """The cookie table: walk under it or over it. Returns where it ends."""
    air = {mat.AIR}
    half = rng.randint(70, 95)
    board = floor - int((floor - top) * 0.55)
    tx = x + half
    c.rect(tx - half, board, tx + half, board + 8, crumb, only=air)
    for leg in (tx - half + 8, tx + half - 16):
        c.rect(leg, board + 8, leg + 8, floor, crumb, only=air)
    c.rect(tx - 24, board - 3, tx + 24, board, tile, only=air)  # the plate
    return tx + half


def _shelf_route(
    c: _Cells, rng: random.Random, top: int, spawn_x: int, fridge_x: int, crawl: int, crumb: int
) -> list[tuple[int, int]]:
    """A second way along the level inside the kitchen wall: the shelf behind the
    cupboard doors, reached through gaps from the kitchen and leading down into the space
    under the fridge; its nooks hold caches (Noita's side routes)."""
    floor = top - SHELF_ABOVE
    x0, x1 = BORDER + 30, int(c.w * 0.9)
    c.rect(x0, floor - SHELF_HIGH, x1, floor, mat.AIR)
    for x in range(x0 + rng.randint(60, 120), x1 - 40, rng.randint(90, 140)):
        c.rect(x, floor - 4, x + rng.randint(16, 30), floor, crumb)  # jars and crumbs
    entries: list[int] = []
    for _ in range(80):
        x = rng.randint(x0 + 40, max(x0 + 41, fridge_x - 120))
        if abs(x - spawn_x) > 50 and all(abs(x - e) > 160 for e in entries):
            entries.append(x)
        if len(entries) == 3:
            break
    for x in entries:  # gaps up from the kitchen
        c.rect(x, floor, x + 22, top + 1, mat.AIR)
    drop = rng.randint(int(c.w * 0.72), x1 - 30)  # down into the crawl space
    c.rect(drop, floor, drop + 22, crawl + 1, mat.AIR)
    caches = []
    for _ in range(3):  # nooks above the shelf with a cache
        x = rng.randint(x0 + 20, x1 - 60)
        c.rect(x, floor - SHELF_HIGH - 18, x + 40, floor - SHELF_HIGH, mat.AIR)
        caches.append((x + 20, floor - 4))
    return caches


CUP_HALF, CUP_HIGH = 62, 58  # Kruemelreich: the teacup's interior half width and height


def _teacup(c: _Cells, cx: int, floor: int, china: int, leaves: int) -> tuple[int, int, int, int]:
    """A teacup on the kitchen floor: china walls, tea leaves on the bottom, a handle to
    climb. Returns the interior as arena rect."""
    x0, x1 = cx - CUP_HALF, cx + CUP_HALF
    c.rect(x0 - 5, floor - CUP_HIGH, x1 + 5, floor, mat.AIR)
    c.rect(x0 - 14, floor, x1 + 14, floor + 6, china)  # the tiles under the cup are whole
    c.rect(x0 - 5, floor - 4, x1 + 5, floor, china)
    for wall in (x0 - 5, x1):
        c.rect(wall, floor - CUP_HIGH, wall + 5, floor, china)
    c.rect(x0, floor - 8, x1, floor - 4, leaves)
    for y0, y1 in ((floor - 44, floor - 40), (floor - 22, floor - 18)):  # the handle
        c.rect(x0 - 17, y0, x0 - 5, y1, china)
    c.rect(x0 - 17, floor - 44, x0 - 13, floor - 18, china)
    return (x0, floor - 64, x1, floor - 4)


def _shape_sporenklub(c: _Cells, rng: random.Random) -> dict[str, Any]:
    """Three storeys (the one big dance hall was open from end to end):

    - on top the mushroom wood in the organism's caves (start),
    - in the middle the club: a low strip of dance floors between speaker towers, bars and
      hanging caps, the main stage with the DJ booth (mid-boss arena) in its middle,
    - below the cellar caves with the guarded back rooms and the anchor point.

    One stairwell on the right leads into the club, two lead on into the cellar."""
    cap, stem = _id("pilzhut"), _id("pilzfleisch")
    cx = c.w // 2
    floor = c.h // 2 + int(c.h * 0.13) // 2
    top = floor - CLUB_HIGH
    spawn_floor = c.keep[0][1] + 9 if c.keep else c.h // 3
    state: dict[str, Any] = {}
    _fill_band(c, min(top - 24, spawn_floor + 40), floor + 46, stem, floor + 60, state)
    margin = BORDER + 24
    c.rect(margin, top, c.w - margin, floor, mat.AIR)
    c.rect(BORDER, floor, c.w - BORDER, floor + 8, cap)
    cups = _main_stage(c, cx, top, floor)
    stage = (cx - STAGE_HALF - 30, cx + STAGE_HALF + 30)
    down = _stairs_up(c, int(c.w * 0.72), int(c.w * 0.86), top)
    wells = [
        _stairwell_spot(c, int(c.w * 0.1), int(c.w * 0.28), floor + 46),
        _stairwell_spot(c, stage[1] + 24, int(c.w * 0.7), floor + 46),
    ]
    ways = [stage, (down - 28, down + 28), *((x - 26, x + 26) for x in wells)]
    _furnish(c, rng, _club_piece, margin + 24, c.w - margin - 30, top, floor, ways)
    for _ in range(60):  # cups of neon juice on the dance floors
        x = rng.randint(margin + 20, c.w - margin - 20)
        if len(cups) >= 9 or any(a - 8 < x < b + 8 for a, b in ways):
            continue
        if any(abs(x - px) < 60 for px, _y in cups):
            continue
        if not all(c.air(xx, floor - 1) for xx in range(x - 7, x + 8)):
            continue
        cups.append(_cup(c, x, floor, cap))
    if c.level is not None:  # the wood on top leads to the club's door, whatever grew there
        from src.worldgen import ensure_path

        ensure_path(c.world, c.level.spawn, (down, top - 14))
    hall = (BORDER, top - 6, c.w - BORDER, floor + 6)
    _giant_mushrooms(c, rng, cap, stem, hall)
    _open_cellar(c, wells[0], floor + 50)
    for x in wells:
        _stairs_down(c, x, floor, floor + 50)
    caches, guards = _back_rooms(c, rng, cap, stem, cups)
    return state | {
        "cups": cups,
        "caches": caches,
        "spawns": guards,
        "storeys": ((top, floor),),
        # the Hauptbuehne: the mid-boss dances at the DJ booth (bible 03, arena)
        "mid_arena": (cx - STAGE_HALF, floor - 74, cx + STAGE_HALF, floor - 14),
    }


CLUB_HIGH = 108  # Sporenklub: height of the club between ceiling and dance floor
STAGE_HALF = 90  # half width of the main stage


def _cup(c: _Cells, x: int, floor: int, cap: int) -> tuple[int, int]:
    """A cup on the floor; ``flood`` pours neon juice into it."""
    c.rect(x - 6, floor - 6, x - 4, floor, cap)
    c.rect(x + 4, floor - 6, x + 6, floor, cap)
    return (x, floor - 1)


def _speaker(c: _Cells, x0: int, x1: int, floor: int, high: int) -> None:
    """A speaker tower: a cap box with glowing cones set into its front."""
    cap, glow = _id("pilzhut"), _id("leuchtsporen")
    c.rect(x0, floor - high, x1, floor, cap)
    c.rect(x0 - 3, floor - high - 4, x1 + 3, floor - high, cap)
    mid, r = (x0 + x1) // 2, max(3, (x1 - x0) // 2 - 4)
    for cy in range(floor - r - 6, floor - high + r, -2 * r - 6):
        c.ellipse(mid, cy, r, r, _id("pilzfleisch"))
        c.ellipse(mid, cy, r // 2, r // 2, glow)


def _main_stage(c: _Cells, cx: int, top: int, floor: int) -> list[tuple[int, int]]:
    """The DJ booth between two speaker towers, light mushrooms above. Returns its cups."""
    cap, stem, glow = _id("pilzhut"), _id("pilzfleisch"), _id("leuchtsporen")
    c.rect(cx - 30, floor - 14, cx + 30, floor, cap)  # the DJ booth
    for gx in (cx - 22, cx + 16):
        c.rect(gx, floor - 18, gx + 6, floor - 14, glow, only={mat.AIR})
    for side in (-1, 1):
        tower = cx + side * (STAGE_HALF + 14)
        _speaker(c, tower - 10, tower + 10, floor, 62)
        c.rect(cx + side * 55 - 2, top, cx + side * 55 + 3, top + 18, stem)  # light organs
        c.ellipse(cx + side * 55, top + 20, 18, 4, cap)
        c.rect(cx + side * 55 - 5, top + 14, cx + side * 55 + 6, top + 16, glow, only={mat.AIR})
    return [_cup(c, cx + side * 58, floor, cap) for side in (-1, 1)]


def _club_piece(
    c: _Cells, rng: random.Random, x0: int, x1: int, top: int, floor: int, hanging: bool
) -> None:
    """Dance floors: speaker towers, stem walls with a hatch, bars; hanging giant caps."""
    cap, stem, glow = _id("pilzhut"), _id("pilzfleisch"), _id("leuchtsporen")
    air = {mat.AIR}
    reach = int((floor - top) * PIECE_REACH)
    mid = (x0 + x1) // 2
    if hanging:  # a cluster of stems from the ceiling ending in one broad cap
        for dx in (-9, 0, 9):
            c.rect(mid + dx - 3, top, mid + dx + 4, top + reach - 6, stem)
        c.ellipse(mid, top + reach - 6, (x1 - x0) // 2, 7, cap)
        c.rect(mid - 14, top + reach - 16, mid - 9, top + reach - 13, glow, only=air)
        return
    kind = rng.choice(("speakers", "speakers", "mushroom", "bar"))
    if kind == "speakers":
        _speaker(c, x0 + 4, mid - 3, floor, reach)
        _speaker(c, mid + 3, x1 - 4, floor, reach - rng.randint(10, 24))
    elif kind == "mushroom":  # a stout one: its cap is a second dance floor
        c.rect(mid - 7, floor - reach, mid + 8, floor, stem)
        c.ellipse(mid, floor - reach + 4, (x1 - x0) // 2, 7, cap)
    else:  # the bar: a counter with a shelf of glowing bottles
        c.rect(x0, floor - 14, x1, floor, cap)
        c.rect(mid - 3, floor - reach, mid + 3, floor - 14, stem)
        for y in range(floor - reach, floor - 24, 13):
            c.rect(x0 + 6, y, x1 - 6, y + 2, cap)
            for bx in range(x0 + 9, x1 - 10, 8):
                c.rect(bx, y - 4, bx + 3, y, glow, only=air)


MUSHROOMS = 14  # Sporenklub: giant mushrooms in the caves around the dance floor
BACK_ROOM = (58, 24)  # Hinterzimmer interior (cells)
BACK_ROOMS = 3


def _giant_mushrooms(
    c: _Cells, rng: random.Random, cap: int, stem: int, hall: tuple[int, int, int, int]
) -> None:
    """Riesenpilze on cave floors with headroom: caps to stand (and softly bounce) on."""
    floors = c.floors(BORDER, BORDER, c.w, c.h, step=13)
    rng.shuffle(floors)
    placed: list[tuple[int, int]] = []
    for x, y in floors:
        if len(placed) >= MUSHROOMS:
            break
        if _in_rect(hall, x, y, 6):
            continue
        if any(abs(x - px) < 60 and abs(y - py) < 60 for px, py in placed):
            continue
        room = next((r for r in range(1, 72) if not c.air(x, y - r)), 72)
        if room < 54:
            continue
        height, half = rng.randint(20, min(46, room - 32)), rng.randint(9, 14)
        # a body passes over the cap, also under a lumpy roof and beside the mushroom
        over = [(xx, y - height - k) for xx in range(x - 26, x + 27, 4) for k in range(4, 31, 4)]
        if not all(c.air(xx, yy) for xx, yy in over):
            continue
        c.rect(x - 1, y - height, x + 2, y + 1, stem, only={mat.AIR})
        c.ellipse(x, y - height, half, 3, cap, only={mat.AIR})
        placed.append((x, y))


def _back_rooms(
    c: _Cells, rng: random.Random, cap: int, stem: int, cups: list[tuple[int, int]]
) -> tuple[list[tuple[int, int]], list[tuple[str, int, int]]]:
    """Hinterzimmer in the lower third: small lounges inside the mushroom mass, reached
    through a short door from a cave. A bouncer stands in the door, the cache lies at the
    far wall, a cup of neon juice in between. Returns (cache spots, guards to spawn)."""
    wide, high = BACK_ROOM
    caches: list[tuple[int, int]] = []
    guards: list[tuple[str, int, int]] = []
    for _ in range(30000):
        if len(caches) >= BACK_ROOMS:
            break
        x = rng.randint(BORDER + 24, c.w - BORDER - wide - 24)
        y = rng.randint(c.h * 11 // 20, c.h - BORDER - high - 14)
        if any(abs(x - fx) < 160 for fx, _fy in caches):
            continue
        box = [
            (xx, yy)
            for yy in range(y - 4, y + high + 7, 3)
            for xx in range(x - 4, x + wide + 5, 3)
        ]
        if any(c.get(xx, yy) not in (stem, cap) or c.kept(xx, yy) for xx, yy in box):
            continue
        side = rng.choice((-1, 1))
        edge = x - 1 if side == -1 else x + wide
        floor = y + high  # first floor row
        gap = next((d for d in range(5, 40) if c.air(edge + side * d, floor - 4)), 0)
        if not gap or not all(c.air(edge + side * gap, floor - k) for k in (1, 10, 20)):
            continue
        c.rect(x, y, x + wide, floor, mat.AIR)
        c.rect(x - 2, floor, x + wide + 2, floor + 3, cap)
        door = range(edge, edge + side * (gap + 1), side)
        c.rect(min(door), floor - 26, max(door) + 1, floor, mat.AIR)  # the door
        c.rect(min(door), floor, max(door) + 1, floor + 3, cap, only={mat.AIR, stem})
        far = x + 7 if side == 1 else x + wide - 8
        bar = x + wide // 2
        c.rect(bar - 6, floor - 6, bar - 4, floor, cap)
        c.rect(bar + 4, floor - 6, bar + 6, floor, cap)
        cups.append((bar, floor - 1))
        caches.append((far, floor - 1))
        gx = (x + wide - 20) if side == 1 else x + 2  # top-left of the bouncer, by the door
        guards.append(("tuersteherpilz", gx, floor - 24))
    return caches, guards


def _shape_abtei(c: _Cells, rng: random.Random) -> dict[str, Any]:
    """On top the dry cloister with its arcades, tombs and the gallery above, crowned by the
    bell tower; two wells lead down into the flooded abbey: the nave, columns, air chapels
    that the flood leaves dry, algae in the crypt."""
    bronze, wax = _id("glockenbronze"), _id("kerzenwachs")
    glass, algae = _id("buntglas"), _id("algen")
    bx, by = c.w // 2, int(c.h * 0.13)
    state: dict[str, Any] = {"chapels": [], "dry": [], "caches": []}
    offerings = _cloister(c, rng, bx, state)
    c.ellipse(bx, by, 70, 46, mat.AIR)
    for k in range(28):  # the bell, hanging from the chamber's roof
        half = 6 + k * 2 // 3
        c.rect(bx - half, by - 34 + k, bx + half + 1, by - 33 + k, bronze)
    c.rect(bx - 2, by - 6, bx + 3, by + 2, bronze)  # clapper
    for x, y in c.floors(0, 0, c.w, c.h // 3, step=37):
        if rng.random() < 0.5:
            c.rect(x, y - 6, x + 3, y + 1, wax, only={mat.AIR})
    walls = 0
    for x, y in c.ceilings(0, c.h // 3, c.w, c.h * 2 // 3, step=41):
        if walls < 14 and rng.random() < 0.5:
            c.rect(x - 4, y - 14, x + 4, y - 1, glass, only={_id("mauerwerk")})
            walls += 1
    rock = _id("mauerwerk")
    line = int(c.h * WATER_LINE)

    def solid(x0: int, y0: int, x1: int, y1: int, step: int = 3) -> bool:
        return all(
            c.get(x, y) == rock and not c.kept(x, y)
            for y in range(y0, y1, step)
            for x in range(x0, x1, step)
        )

    wide, high = NAVE_SIZE
    for attempt in range(6000):  # the Kirchenschiff: flooded hall, air only under its dome
        left = rng.randint(50, c.w - 50 - wide)
        top = rng.randint(int(c.h * 0.45), int(c.h * 0.84) - high)
        mid = left + wide // 2
        rx, ry = (64, 38) if attempt < 2000 else (50, 30)  # a smaller dome fits more often
        if not solid(mid - rx - 6, top - ry - 6, mid + rx + 7, top):
            continue
        if any(abs(mid - kx) < wide // 2 + r + 20 and abs(top + high // 2 - ky) < high // 2 + r + 20
               for kx, ky, r in c.keep):  # fmt: skip
            continue
        c.rect(left, top, left + wide, top + high, mat.AIR)
        c.rect(left - 2, top + high, left + wide + 2, top + high + 4, rock)
        for side, edge in ((-1, left - 1), (1, left + wide)):  # doors to the nearest caves,
            reach = next(  # so that no passage has to be dug in through the dome later
                (d for d in range(1, 260) if c.air(edge + side * d, top + high - 10)), 0
            )
            if reach:
                door = (edge + side * reach, edge)
                c.rect(min(door), top + high - 26, max(door) + 1, top + high, mat.AIR)
        if c.level is not None:  # and a guaranteed way in from the start, beside the dome
            from src.worldgen import ensure_path

            c.rect(left - 34, top + high - 26, left, top + high, mat.AIR)
            ensure_path(c.world, c.level.spawn, (left - 28, top + high - 12))
        c.ellipse(mid, top, rx, ry, mat.AIR)
        for lx in (mid - rx, mid + rx - 26):  # ledges at the water line under the dome
            c.rect(lx, top, lx + 26, top + 3, rock)
        for px in (left + wide // 4, left + wide * 3 // 4):  # pillar stumps
            c.rect(px - 3, top + 30, px + 3, top + high, rock)
        c.rect(mid - 4, top - ry + 4, mid + 5, top - ry + 12, bronze)  # a small bell
        state["dry"].append((mid, top, rx, ry))
        state["mid_arena"] = (left, top, left + wide, top + high)
        state["caches"].append((left + 12, top + high - 2))
        break
    hall = state.get("mid_arena")
    state["caches"] += offerings

    def column(c: _Cells, rng: random.Random, x: int, root: int, reach: int, way: int) -> None:
        _pillar(c, x, root, reach, way, 5, rock)  # broken columns of the drowned aisles
        c.rect(x - 9, root - 3, x + 10, root + 4, rock, only={mat.AIR})

    around = [(hall[0] - 40, hall[1] - 60, hall[2] + 40, hall[3] + 10)] if hall else []
    _furnish_caves(c, rng, line + 10, c.h, (90, 130), column, around)
    ceilings = c.ceilings(0, line + 30, c.w, c.h - 20, step=5)
    rng.shuffle(ceilings)
    # the deep half first: that is where the breath runs out (playtest)
    ceilings.sort(key=lambda spot: spot[1] < (line + c.h) // 2)
    pockets: list[tuple[int, int]] = []
    tried: set[tuple[int, int]] = set()
    # air bells under domed ceilings: breath every few seconds. First the roomy ones (every
    # third a chapel with an offering), then small ones wherever the rock is thinner.
    for x, y in ceilings + ceilings:
        if len(pockets) >= AIR_POCKETS:
            break
        small = len(pockets) < AIR_POCKETS and (x, y) in tried
        tried.add((x, y))
        chapel = not small and len(pockets) % 3 == 0
        if small:
            rx, ry = rng.randint(10, 13), rng.randint(9, 11)
        elif chapel:
            rx, ry = rng.randint(24, 28), rng.randint(17, 20)
        else:
            rx, ry = rng.randint(14, 19), rng.randint(11, 14)
        if _in_rect(hall, x, y, 40) or any(math.dist((x, y), q) < 95 for q in pockets):
            continue
        if not solid(x - rx - 3, y - ry - 3, x + rx + 4, y - 1, 2):
            continue
        if not all(c.get(xx, y - 1) == rock for xx in range(x - rx - 2, x + rx + 3)):
            continue
        for yy in range(y - ry, y):
            half = int(rx * math.sqrt(max(0.0, 1 - ((yy - y) / ry) ** 2)))
            c.rect(x - half, yy, x + half + 1, yy + 1, mat.AIR)
        c.rect(x - rx + 3, y - 5, x - rx + 5, y - 1, wax)  # a candle marks the air
        state["dry"].append((x, y, rx, ry))
        pockets.append((x, y))
        if chapel:
            c.rect(x + rx - 5, y - 5, x + rx - 3, y - 1, wax)
            state["caches"].append((x, y - 3))  # an offering: it sinks to the floor below
    _close_air_gaps(c, rng, line, state, ceilings, rock, bronze, wax)
    for x, y in c.floors(0, c.h * 2 // 3, c.w, c.h, step=5):
        if rng.random() < 0.35:
            c.rect(x, y - rng.randint(2, 5), x + 2, y + 1, algae, only={mat.AIR})
    return state


CLOISTER_HIGH = 100  # Abtei: height of the cloister walk above the water


def _cloister(
    c: _Cells, rng: random.Random, tower_x: int, state: dict[str, Any]
) -> list[tuple[int, int]]:
    """The dry storey: a long walk under arches, past tombs and stained glass, and the
    gallery above it. Two wells go down to the water. Returns the offerings' places."""
    rock, glass, wax = _id("mauerwerk"), _id("buntglas"), _id("kerzenwachs")
    spawn = c.keep[0] if c.keep else (BORDER + 60, int(c.h * 0.3), 14)
    floor = spawn[1] + 9
    top = max(BORDER + 90, floor - CLOISTER_HIGH)
    pad = _save_lump(c, spawn[:2], 16, 16)
    _fill_band(c, BORDER, floor + 30, rock, floor + 48, state)
    margin = BORDER + 24
    c.rect(margin, top, c.w - margin, floor, mat.AIR)
    _restore_lump(c, pad)
    wells = [
        _stairwell_spot(c, int(c.w * 0.3), int(c.w * 0.46), floor + 30),
        _stairwell_spot(c, int(c.w * 0.72), int(c.w * 0.88), floor + 30),
    ]

    def piece(
        c: _Cells, rng: random.Random, x0: int, x1: int, top: int, floor: int, hanging: bool
    ) -> None:
        reach = int((floor - top) * PIECE_REACH)
        mid = (x0 + x1) // 2
        if hanging:  # an arch: heavy masonry with a stained glass rose, open below
            c.rect(x0, top, x1, top + reach, rock)
            c.ellipse(mid, top + reach, (x1 - x0) // 2 - 6, 12, mat.AIR)
            c.ellipse(mid, top + reach // 2 - 4, 11, 11, glass)
            return
        if rng.random() < 0.5:  # a tomb with a cross on top
            c.rect(x0, floor - reach // 2, x1, floor, rock)
            c.rect(x0 - 3, floor - reach // 2 - 4, x1 + 3, floor - reach // 2, rock)
            c.rect(mid - 3, floor - reach, mid + 3, floor - reach // 2, rock)
            c.rect(mid - 9, floor - reach + 7, mid + 9, floor - reach + 12, rock)
        else:  # a window wall between two pillars, set on a sill
            c.rect(x0, floor - reach, x1, floor, rock)
            c.rect(x0 + 7, floor - reach + 7, x1 - 7, floor - 14, glass)
        for cx in (x0 - 8, x1 + 6):
            c.rect(cx, floor - 6, cx + 3, floor, wax, only={mat.AIR})

    ways = [(x - 26, x + 26) for x in wells] + [(tower_x - 62, tower_x + 62)]
    _furnish(c, rng, piece, spawn[0] + rng.randint(45, 65), c.w - margin - 40,
             top, floor, ways)  # fmt: skip
    for x in wells:
        _stairs_down(c, x, floor, floor + 34)
    # the gallery: a side route on both sides of the bell tower, an offering at either end
    lift = top - CRAWL_ABOVE
    ends = (int(c.w * 0.16), int(c.w * 0.92))
    c.rect(ends[0], lift - CRAWL_HIGH, ends[1], lift, mat.AIR)
    for lo, hi in ((ends[0] + 60, tower_x - 110), (tower_x + 110, ends[1] - 60)):
        x = rng.randint(lo, hi)
        c.rect(x - 12, lift, x + 12, top + 1, mat.AIR)
    for x in range(ends[0] + 50, ends[1] - 50, 74):  # half columns: cover along the way
        if abs(x - tower_x) > 90:
            c.rect(x, lift - CRAWL_HIGH, x + 5, lift - 21, rock)
    state["storeys"] = ((top, floor),)
    return [(ends[0] + 12, lift - 2), (ends[1] - 12, lift - 2)]


SWIM_BAND = (-2, 0, 2)  # cells across the way a swimming body needs free


def _air_distance(c: _Cells, line: int, domes: list[tuple[int, int, int, int]]) -> list[int]:
    """Swimming distance (in cells of AIR_GRID) from every open cell to the nearest air:
    the dry part above ``line`` or the inside of an air bell. -1: solid or cut off."""
    grid = AIR_GRID
    gw, gh = c.w // grid, c.h // grid
    open_cells = [not c.solid(gx * grid, gy * grid) for gy in range(gh) for gx in range(gw)]
    dist = [-1] * (gw * gh)
    queue: deque[int] = deque()
    for i, is_open in enumerate(open_cells):
        if is_open and (i // gw) * grid < line:
            dist[i] = 0
            queue.append(i)
    for cx, base, _rx, _ry in domes:
        i = ((base - 4) // grid) * gw + cx // grid
        if 0 <= i < len(dist) and dist[i] != 0:
            dist[i] = 0
            queue.append(i)
    def passable(i: int, j: int) -> bool:
        """Can a swimming body get from sample i to sample j? Every cell between the two
        points must be free in a band as wide as a body, so a thin wall between two
        sample points counts (playtest 2026-11-13: a small wall cut the way to the air)."""
        ax, ay = (i % gw) * grid, (i // gw) * grid
        bx, by = (j % gw) * grid, (j // gw) * grid
        for step in range(1, grid + 1):
            x = ax + (bx - ax) * step // grid
            y = ay + (by - ay) * step // grid
            for off in SWIM_BAND:
                px, py = (x, y + off) if ax != bx else (x + off, y)
                if c.solid(px, py):
                    return False
        return True

    while queue:
        i = queue.popleft()
        x = i % gw
        for j in (i - gw, i + gw, i - 1 if x else -1, i + 1 if x < gw - 1 else -1):
            if 0 <= j < len(dist) and dist[j] < 0 and open_cells[j] and passable(i, j):
                dist[j] = dist[i] + 1
                queue.append(j)
    return dist


THIN_WALL = 10  # cells: walls up to this thick between two flooded caves are opened


def _open_thin_walls(c: _Cells, line: int, domes: list[tuple[int, int, int, int]]) -> None:
    """Flooded caves split only by a thin wall get a passage through it, so a swimmer is
    never cut off from the air by a few cells of stone (playtest 2026-11-13). Walls of
    the air domes and the world edge stay closed."""
    grid = AIR_GRID
    edge = BORDER + 2

    def near_dome(x: int, y: int) -> bool:
        return any(abs(x - dx) <= rx + 5 and dy - ry - 5 <= y <= dy + 3 for dx, dy, rx, ry in domes)

    for y in range(line + grid, c.h - edge, grid):
        for x in range(edge, c.w - edge, grid):
            if c.solid(x, y) or c.kept(x, y):
                continue
            for dx, dy in ((1, 0), (0, 1)):
                # the first solid cell along the axis, then its thickness
                run, start = 0, None
                for k in range(1, THIN_WALL + 3):
                    px, py = x + dx * k, y + dy * k
                    if not (edge <= px < c.w - edge and line < py < c.h - edge):
                        start = None
                        break
                    if c.solid(px, py):
                        start = k if start is None else start
                        run += 1
                    elif start is not None:
                        break
                else:
                    start = None
                if start is None or not 0 < run <= THIN_WALL:
                    continue
                if any(c.get(x + dx * k, y + dy * k) == mat.BEDROCK for k in range(start, start + run)):
                    continue
                mx, my = x + dx * (start + run // 2), y + dy * (start + run // 2)
                if near_dome(mx, my):
                    continue
                for k in range(start, start + run):
                    px, py = x + dx * k, y + dy * k
                    for off in SWIM_BAND + (-6, 6):
                        qx, qy = (px, py + off) if dx else (px + off, py)
                        if c.solid(qx, qy) and c.get(qx, qy) != mat.BEDROCK and not near_dome(qx, qy):
                            c.world.set_cell(qx, qy, mat.AIR, force=True)  # the flood fills it


def _close_air_gaps(
    c: _Cells, rng: random.Random, line: int, state: dict[str, Any],
    ceilings: list[tuple[int, int]], rock: int, bronze: int, wax: int,
) -> None:  # fmt: skip
    """No flooded spot may be further than AIR_REACH from air. Where it is, add a small
    air bell under a nearby ceiling, or hang a bronze diving bell into a wide cave."""
    grid, gw = AIR_GRID, c.w // AIR_GRID
    _open_thin_walls(c, line, state["dry"])
    given_up: list[tuple[int, int]] = []
    hall = state.get("mid_arena")

    def clashes(x: int, y: int, rx: int, ry: int) -> bool:
        """Too close to the nave or another air dome: it would break that dome's shell."""
        if hall and hall[0] - rx - 8 <= x <= hall[2] + rx + 8 and hall[1] - 90 <= y <= hall[3] + 8:
            return True
        return any(
            abs(x - dx) <= drx + rx + 8 and dy - dry_ - ry - 8 <= y <= dy + ry + 8
            for dx, dy, drx, dry_ in state["dry"]
        )

    for _ in range(96):  # the long flooded galleries of the sideways caves need more bells
        dist = _air_distance(c, line, state["dry"])
        far, spot = 0, None
        for i, d in enumerate(dist):
            x, y = (i % gw) * grid, (i // gw) * grid
            if d > far and not any(abs(x - gx) < 60 and abs(y - gy) < 60 for gx, gy in given_up):
                far, spot = d, (x, y)
        if spot is None or far * grid <= AIR_REACH:
            return
        near = sorted(
            (q for q in ceilings if math.dist(q, spot) < 110), key=lambda q: math.dist(q, spot)
        )
        placed = False

        for x, y in near[:60]:  # a small natural dome ...
            rx, ry = rng.randint(10, 12), rng.randint(9, 10)
            if clashes(x, y, rx, ry):
                continue
            box = [
                (xx, yy) for yy in range(y - ry - 3, y, 2) for xx in range(x - rx - 3, x + rx + 4, 2)
            ]
            row = [(xx, y - 1) for xx in range(x - rx - 2, x + rx + 3)]
            if any(c.get(xx, yy) != rock for xx, yy in box + row):
                continue
            for yy in range(y - ry, y):
                half = int(rx * math.sqrt(max(0.0, 1 - ((yy - y) / ry) ** 2)))
                c.rect(x - half, yy, x + half + 1, yy + 1, mat.AIR)
            c.rect(x - rx + 3, y - 4, x - rx + 5, y - 1, wax)
            state["dry"].append((x, y, rx, ry))
            placed = True
            break
        # ... or a diving bell in open water: the nearest place it fits (a systematic
        # search, random tries missed pockets next to walls - playtest 2026-11-13)
        tries = sorted(
            ((spot[0] + dx, spot[1] + dy) for dx in range(-88, 89, 4) for dy in range(-64, 65, 4)),
            key=lambda p: math.dist(p, spot),
        )
        for x, y in ([] if placed else tries):
            rx, ry = BELL_SIZE
            if y - ry - 8 <= line or clashes(x, y, rx, ry):
                continue
            shell = ((x, y), (x - rx - 2, y - 1), (x + rx + 2, y - 1), (x, y - ry - 2))
            if any(c.kept(sx, sy) for sx, sy in shell):  # a keep circle would leave it open
                continue
            room = [  # down to a body's height below the rim: it must not plug a passage
                (x + dx, y + dy)
                for dx in range(-rx - 6, rx + 7, 3)
                for dy in range(-ry - 4, 26, 3)
            ]
            if not all(c.air(xx, yy) for xx, yy in room):
                continue
            for yy in range(y - ry - 2, y):
                outer = int((rx + 2) * math.sqrt(max(0.0, 1 - ((yy - y) / (ry + 2)) ** 2)))
                inner = -1
                if yy >= y - ry:
                    inner = int(rx * math.sqrt(max(0.0, 1 - ((yy - y) / ry) ** 2)))
                for xx in range(x - outer, x + outer + 1):
                    if abs(xx - x) > inner:
                        c.put(xx, yy, bronze)
            state["dry"].append((x, y, rx, ry))
            placed = True
            break
        if not placed:
            given_up.append(spot)


AIR_GRID = 4  # Abtei: cell size of the swimming-distance map
AIR_REACH = 140  # Abtei: no flooded spot further than this from air (cells of swimming)
BELL_SIZE = (11, 14)  # Abtei: inside of a bronze diving bell (half width, height)
NAVE_SIZE = (200, 70)  # Abtei: the flooded Kirchenschiff (mid-boss arena)
AIR_POCKETS = 20  # Abtei: air bells under the ceilings of the flooded caves


_SHAPERS = {
    "fleischwelt": _shape_fleischwelt,
    "aktenhalde": _shape_aktenhalde,
    "glibbria": _shape_glibbria,
    "kruemelreich": _shape_kruemelreich,
    "sporenklub": _shape_sporenklub,
    "abtei": _shape_abtei,
}


# --------------------------------------------------------------------------- flood


SEA_LEVEL = 0.86  # Glibbria: syrup sea below this share of the height
WATER_LINE = 0.36  # Abtei: water below this share of the height


def reach_air(world: Any, key: str, rng: random.Random, keep: Keep, state: dict[str, Any]) -> None:
    """Abtei: run the air check once more after the paths were dug - in the sideways caves
    the repairs open new flooded corners far from any bell (playtest 2026-12-05)."""
    if key != "abtei" or "dry" not in state:
        return
    c = _Cells(world, keep)
    line = int(c.h * WATER_LINE)
    ceilings = c.ceilings(0, line + 30, c.w, c.h - 20, step=5)
    bronze, wax, rock = _id("glockenbronze"), _id("kerzenwachs"), _id("mauerwerk")
    state["dry"] = [dome for dome in state["dry"] if _dome_closed(c, *dome, rock)]
    _close_air_gaps(c, rng, line, state, ceilings, rock, bronze, wax)


def flood(world: Any, key: str, rng: random.Random, keep: Keep, state: dict[str, Any]) -> None:
    """Pour the signature liquids of ``key`` (after the paths were guaranteed)."""
    c = _Cells(world, keep)
    if key == "fleischwelt":
        for cx, cy, rx, ry in state.get("lakes", []):
            c.rect(cx - rx, cy + 10, cx + rx + 1, cy + ry + 1, _id("acid"), only={mat.AIR})
        _pools(c, rng, c.h // 3, c.h * 2 // 3, _id("acid"), 9, (5, 9), ground=10)
        _pools(c, rng, c.h // 3, c.h * 2 // 3, _id("tallow"), 3, (3, 5), ground=10)
    elif key == "aktenhalde":
        # Archivkeller: ink lakes; Grossraumbuero: stamp pads to drink from
        office = state["storeys"][1][1]
        third = c.w // 3  # every part of the cellar gets its lakes, never just splashes
        for x0 in (0, third, 2 * third):
            _pools(c, rng, office + 40, c.h, _id("tinte"), 3, (6, 10), x0, x0 + third,
                   ground=8, min_cells=INK_PER_THIRD)  # fmt: skip
        for x, y, half in state["pads"]:
            c.rect(x - half, y, x + half, y + 4, _id("stempelfarbe"), only={mat.AIR})
    elif key == "glibbria":
        # the syrup sea is built in shape(); here only gum puddles on the islands
        _pools(c, rng, c.h // 6, int(c.h * SEA_LEVEL) - 20, _id("kaugummi"), 4, (2, 3))
    elif key == "kruemelreich":
        _pools(c, rng, state.get("floor", c.h // 2), c.h, _id("honig"), 4, (4, 7))
    elif key == "sporenklub":
        juice = _id("neonsaft")
        # the organism's own pools are neon juice here (only matter carried in stays itself)
        table = bytearray(range(256))
        for own in ("blood", "mucus", "acid"):
            table[_id(own)] = juice
        c.g[:] = c.g.translate(table)
        for x, y in state.get("cups", []):
            c.rect(x - 3, y - 4, x + 4, y + 1, juice, only={mat.AIR})
        _pools(c, rng, c.h * 2 // 3, c.h, juice, 4, (3, 5))
    elif key == "abtei":
        # a passage dug afterwards may have opened a dome: then it is no air bell any more
        domes = [dome for dome in state.get("dry", []) if _dome_closed(c, *dome, _id("mauerwerk"))]
        line = int(c.h * WATER_LINE)
        # air survives only above a water surface under a closed dome; dry circles under
        # water (anchor point, arena) would just run full, so they are flooded honestly
        c.keep = [k for k in c.keep if k[1] < line]

        def dry(x: int, y: int) -> bool:
            return any(
                y < by and ((x - cx) / rx) ** 2 + ((y - by) / ry) ** 2 <= 1
                for cx, by, rx, ry in domes
            )

        _flood_below(c, int(c.h * WATER_LINE), mat.WATER, skip=dry)
        _cut_floating_algae(c, _id("algen"), mat.WATER)


ALGAE_STRAND = 6  # algae thinner than this with water above and below is a strand


def _cut_floating_algae(c: _Cells, algae: int, water: int) -> None:
    """Strands of algae (the organism's sinew bridges) float across flooded caves and
    block a swimmer like a wall (playtest 2026-11-13). Every algae run with water both
    above and below is washed away; tufts growing on a floor stay."""
    for x in range(BORDER, c.w - BORDER):
        y = BORDER
        while y < c.h - BORDER:
            if c.get(x, y) != algae:
                y += 1
                continue
            top = y
            while y < c.h - BORDER and c.get(x, y) == algae:
                y += 1
            if y - top <= ALGAE_STRAND and c.get(x, top - 1) == water and c.get(x, y) == water:
                for yy in range(top, y):
                    c.world.set_cell(x, yy, water, force=True)


def _dome_closed(c: _Cells, cx: int, base: int, rx: int, ry: int, rock: int) -> bool:
    """True if the shell right around the dome above ``base`` is solid. A few open cells
    (the tip of a cave) are walled up; a real passage through it means: no air bell."""
    holes = []
    for y in range(base - ry - 2, base):
        for x in range(cx - rx - 2, cx + rx + 3):
            inner = ((x - cx) / rx) ** 2 + ((y - base) / ry) ** 2
            outer = ((x - cx) / (rx + 2)) ** 2 + ((y - base) / (ry + 2)) ** 2
            if inner > 1 >= outer and not c.solid(x, y):
                holes.append((x, y))
    if len(holes) > 12:
        return False
    for x, y in holes:
        c.g[y * c.w + x] = rock
    return True


def _pools(
    c: _Cells,
    rng: random.Random,
    y0: int,
    y1: int,
    liquid: int,
    count: int,
    depth: tuple[int, int],
    x0: int = 0,
    x1: int | None = None,
    ground: int = 1,
    min_cells: int = 0,
) -> None:
    """Fill ``count`` hollows; ``ground`` is how thick the floor below must be (a pool on a
    shelf board would just run off). More hollows follow until ``min_cells`` are filled."""
    floors = c.floors(x0, y0, c.w if x1 is None else x1, y1, step=5)
    if ground > 1:
        floors = [(x, y) for x, y in floors if c.solid(x, y + ground)]
    rng.shuffle(floors)
    filled = 0
    for i, (x, y) in enumerate(floors):
        if i >= count and filled >= min_cells:
            break
        filled += c.pool(x, y, rng.randint(*depth), liquid)


def _flood_below(c: _Cells, line: int, liquid: int, skip: Any = None) -> None:
    for y in range(max(line, BORDER), c.h - BORDER):
        row = y * c.w
        for x in range(BORDER, c.w - BORDER):
            if c.g[row + x] == mat.AIR and not c.kept(x, y) and not (skip and skip(x, y)):
                c.g[row + x] = liquid


# ------------------------------------------------------------------ paper skin


def paper_skin(world: Any, paper: int, core: int, depth: int = SKIN) -> int:
    """Aktenhalde: paper deeper than ``depth`` cells behind any open cell becomes the
    non-burning ``core`` (ink-soaked stacks). A fire then eats the paper lining of the
    caves instead of the whole universe. Returns how many cells changed.

    Works row-wise on big integers with one byte per cell (fast without numpy)."""
    w, h, g = world.width, world.height, world.grid
    solid = (mat.SOLID, mat.POWDER)
    kinds = list(mat.KIND)
    open_table = bytes(1 if i < len(kinds) and kinds[i] not in solid else 0 for i in range(256))
    paper_table = bytes(1 if i == paper else 0 for i in range(256))
    full = int.from_bytes(b"\x01" * w, "little")
    near = []
    for y in range(h):
        m = int.from_bytes(g[y * w : (y + 1) * w].translate(open_table), "little")
        for _ in range(depth):
            m |= (m << 8) | (m >> 8)
        near.append(m & full)
    for _ in range(depth):
        near = [near[y] | (near[y - 1] if y else 0) | (near[y + 1] if y + 1 < h else 0)
                for y in range(h)]  # fmt: skip
    changed = 0
    for y in range(h):
        row = g[y * w : (y + 1) * w]
        deep = int.from_bytes(row.translate(paper_table), "little") & (full ^ near[y])
        if deep:
            value = int.from_bytes(row, "little") - deep * paper + deep * core
            g[y * w : (y + 1) * w] = value.to_bytes(w, "little")
            changed += deep.bit_count()
    return changed

