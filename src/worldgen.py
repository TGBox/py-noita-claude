"""Procedural level generation: tunnels through the flesh of a living organism."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

from src import materials as mat
from src.depths import DEPTHS, Depth
from src.materials import AIR, BEDROCK, BLOCKS_BODY, KIND, LIQUID, SOLID
from src.native import byte_view, reachable
from src.player import PLAYER_HEIGHT, PLAYER_WIDTH
from src.world import BORDER, World, disc_offsets

SPAWN_HALF_WIDTH = 52
SPAWN_FLOOR = 132  # first solid row below the spawn cavern
SPAWN_CLEARANCE = 40  # keep hazards this far away from the spawn cavern
SPAWN_RADIUS_Y = 34
SPAWN_OFFSET_X = -36  # the player starts left of the cavern's centre
SETTLE_STEPS = (240, 90, 90)  # simulation ticks before each path check
TUNNEL_MIN_RADIUS = 11  # 22 px: comfortably taller than the 18 px player
BRIDGE_GAP = 20
PATH_REPAIRS = 6
PATH_BREACH = 90  # a repair first digs only this far: most blocks are local (a wall, a board)
ARENA_RADIUS = 72


@dataclass(frozen=True)
class Level:
    """Where things are in a generated level."""

    spawn: tuple[int, int]  # player top-left
    exit: tuple[int, int] = (0, 0)  # centre of the way down
    arena: tuple[int, int] | None = None  # boss chamber centre (None if no boss)
    secret: tuple[int, int] | None = None  # sealed chamber with an Urauge
    vault: tuple[int, int] | None = None  # bone-sealed treasure vault
    exit_point: tuple[int, int] = (0, 0)  # canonical exit coordinate alias (Contract V9)
    universe_key: str = "fleischwelt"
    mid_boss_arena: tuple[int, int, int, int] = (0, 0, 0, 0)
    boss_arena: tuple[int, int, int, int] = (0, 0, 0, 0)
    trader_nook: tuple[int, int, int, int] | None = None
    challenge_shrine: tuple[int, int, int, int] | None = None
    regions: list[tuple[str, tuple[int, int, int, int]]] = field(default_factory=list)
    destructible_props: list[tuple[str, int, int]] = field(default_factory=list)
    quest_giver: tuple[int, int] | None = None  # where the challenge's quest giver stands (V13b)
    quest_target: tuple[int, int] | None = None  # cow escort goal (V13b, Glibbria only)


def generate_world(world: World) -> tuple[int, int]:
    """Fill ``world`` with a first-depth level and return the player's spawn."""
    return generate_level(world, DEPTHS[0]).spawn


def generate_level(
    world: World,
    depth: Depth,
    seed: int | None = None,
    *,
    universe: Any | None = None,
) -> Level:
    """Fill ``world`` with a level of the given depth."""
    if universe is not None:
        from src.universes.catalog import ALL_UNIVERSES
        from src.universes.gen import generate_universe
        from src.universes.model import Universe

        u = ALL_UNIVERSES.get(universe) if isinstance(universe, str) else universe
        if not isinstance(u, Universe):
            u = ALL_UNIVERSES.get(getattr(universe, "key", "fleischwelt"), ALL_UNIVERSES["fleischwelt"])
        s = seed if seed is not None else (world.seed if hasattr(world, "seed") and world.seed else 42)
        d = getattr(depth, "index", 1) if not isinstance(depth, int) else depth
        return generate_universe(world, u, d, s)

    rng = world.rng
    w, h = world.width, world.height
    scale = (w * h) / (1280 * 720)  # feature counts follow the world area
    bone_walls = depth.wall == "knochen"
    world.reset(mat.BONE if bone_walls else mat.FLESH)
    centre_x = w // 2

    if bone_walls:  # inverted: veins of flesh running through solid bone
        _ribs(world, count=int(46 * scale), base=mat.BONE, vein=mat.FLESH)
    else:
        _ribs(world, count=int(34 * scale))

    sideways_exit: tuple[int, int] | None = None
    if depth.layout == "seitwaerts":
        base = mat.BONE if bone_walls else mat.FLESH
        (spawn_x, spawn_floor), _floor, arena, sideways_exit = _sideways_caves(world, depth, base)
        spawn_floor -= 3  # a pad a little above the gallery floor, out of the puddles
        spawn = (spawn_x, spawn_floor - SPAWN_RADIUS_Y)
        nodes = [spawn]
    else:
        world.spawn_zone = None
        # Organic cavities (organs) connected by winding tunnels into one network.
        spawn = (centre_x, SPAWN_FLOOR - SPAWN_RADIUS_Y)
        _carve_oval(world, spawn[0], spawn[1], SPAWN_HALF_WIDTH, SPAWN_RADIUS_Y)
        nodes = [spawn]
        for _attempt in range(int(400 * scale)):
            if len(nodes) > int(56 * scale):
                break
            x = rng.randint(60, w - 60)
            y = rng.randint(SPAWN_FLOOR + 40, h - 50)
            if all((x - nx) ** 2 + (y - ny) ** 2 > 75**2 for nx, ny in nodes):
                nodes.append((x, y))
        arena = None
        if depth.boss:
            arena = (centre_x + rng.randint(-200, 200), h - ARENA_RADIUS - 40)
            nodes = [n for n in nodes if math.dist(n, arena) > ARENA_RADIUS + 50]
            nodes.append(arena)
        for x, y in nodes[1:]:
            if (x, y) != arena:
                _carve_cavity(world, x, y, int(rng.randint(16, 40) * depth.cavity_scale))
        for a, b in _connections(world, nodes):
            _carve_tunnel(world, a, b)
        # left of centre, where tunnels rarely leave the cavern
        spawn_x, spawn_floor = centre_x + SPAWN_OFFSET_X, SPAWN_FLOOR

    # Bone platform under the spawn so the player never starts above a hole.
    for y in range(spawn_floor - PLAYER_HEIGHT - 8, spawn_floor):  # flat alcove
        row = y * w
        world.grid[row + spawn_x - 12 : row + spawn_x + 12] = bytes(24)
    for y in range(spawn_floor, spawn_floor + 5):
        row = y * w
        world.grid[row + spawn_x - 12 : row + spawn_x + 12] = bytes([mat.BONE]) * 24

    def amount(base: float, factor: float) -> int:
        return int(base * scale * factor)

    # on the long flat floors of the sideways caves every puddle spreads far: fewer of them
    wet = 0.4 if depth.layout == "seitwaerts" else 1.0

    for _ in range(amount(26, depth.alveoli)):
        _alveolus_cluster(world)

    _scatter(
        world, mat.BONE_DUST, amount(18, depth.bone_dust), (6, 10), SPAWN_FLOOR + 10, min_width=70
    )
    _scatter(world, mat.BLOOD, amount(16, depth.blood * wet), (9, 15), SPAWN_FLOOR + 10)
    _scatter(world, mat.TALLOW, amount(7, depth.tallow), (7, 11), h // 2)
    _scatter(world, mat.ACID, amount(8, depth.acid * wet), (7, 12), int(h * 0.6))
    if depth.pus:
        _scatter(world, mat.PUS, amount(9, depth.pus * wet), (7, 11), SPAWN_FLOOR + 10)
    if depth.magma:
        _scatter(world, mat.MAGMA, amount(10, depth.magma * wet), (7, 10), int(h * 0.55))
    if depth.mucus:
        _scatter(world, mat.MUCUS, amount(10, depth.mucus * wet), (8, 13), SPAWN_FLOOR + 10)
        for _ in range(amount(40, depth.mucus)):
            _mucus_drip(world)
    for _ in range(amount(6, depth.growth)):
        _growth_nest(world)
    for _ in range(amount(14, depth.enamel)):
        _enamel_vein(world)
    for _ in range(amount(10, depth.bridges)):
        _sinew_bridge(world)

    if arena is not None:
        # The boss chamber: a big round hall with a bone floor, kept free of hazards.
        _carve_oval(world, arena[0], arena[1], ARENA_RADIUS + 30, ARENA_RADIUS)
        for y in range(arena[1] + ARENA_RADIUS - 6, arena[1] + ARENA_RADIUS):
            row = y * w
            x0, x1 = arena[0] - ARENA_RADIUS, arena[0] + ARENA_RADIUS
            world.grid[row + x0 : row + x1] = bytes([mat.BONE]) * (x1 - x0)
        exit_point = arena
    elif sideways_exit is not None:
        exit_point = sideways_exit
    else:
        deepest = max(nodes[1:], key=lambda n: n[1] + 0.3 * math.dist(n, spawn))
        exit_point = (deepest[0], _floor_y(world, deepest[0], deepest[1]) - 12)

    vault = None if depth.final else _vault(world, arena, exit_point, (spawn_x, spawn_floor))
    player_spawn = (spawn_x - PLAYER_WIDTH // 2, spawn_floor - PLAYER_HEIGHT)
    # Let powders and liquids settle first: falling bone dust can plug a tunnel that was
    # open right after carving. Digging may release more dust, so repeat until stable.
    for steps in SETTLE_STEPS:
        for _ in range(steps):
            world.step()
        if not ensure_path(world, player_spawn, exit_point):
            break
    secret = _secret_chamber(world, player_spawn, exit_point)
    world.wake_all()  # every chunk settles once the camera comes near
    return Level(player_spawn, exit_point, arena, secret, vault)


def ensure_path(world: World, spawn: tuple[int, int], target: tuple[int, int]) -> int:
    """Make sure the player can get from ``spawn`` to ``target`` (flying allowed).

    Searches all positions where the player's body fits; if the target cannot be
    reached, a passage is dug from the closest reachable point. Returns the number
    of passages dug.
    """
    goal = (target[0] - PLAYER_WIDTH // 2, target[1] - PLAYER_HEIGHT // 2)
    box = (PLAYER_WIDTH + 2, PLAYER_HEIGHT + 2)  # a little headroom
    # Liquids count as walls here: blood clots into scab over time and could otherwise
    # turn a pool that fills a tunnel into a plug later on.
    blocking = [int(b or k == LIQUID) for b, k in zip(BLOCKS_BODY, KIND)]
    dug = 0
    for attempt in range(PATH_REPAIRS):
        found, closest = reachable(
            byte_view(world.grid), world.width, world.height, blocking, box,
            (spawn[0] - 1, spawn[1] - 6), goal,  # a little above the feet: puddles are walls here
        )  # fmt: skip
        if found:
            return dug
        start = (closest[0] + box[0] // 2, closest[1] + box[1] // 2)
        end = target
        gap = math.dist(start, target)
        if gap > PATH_BREACH and attempt < PATH_REPAIRS - 1:
            # break through the nearest wall instead of boring one long tunnel across the
            # level (playtest 2026-12-05): the caves behind it usually lead on
            share = PATH_BREACH / gap
            end = (round(start[0] + (target[0] - start[0]) * share),
                   round(start[1] + (target[1] - start[1]) * share))  # fmt: skip
        _carve_tunnel(world, start, end, radius_range=(12, 14), wobble_limit=0.5)
        dug += 1
    return dug


SIDEWAYS_MARGIN = 44  # solid rock kept along the world's edges
STOREY_MIN_HEIGHT = 190  # a storey of galleries is at least this tall (cells)
PASSAGE_HEIGHT = (40, 52)  # walkable passages between two galleries (teeth and puddles fit)
SHAFT_WIDTH = (36, 54)  # the drops from one storey to the next (falling dust must not plug)


def _gallery_columns(
    world: World, cx: int, rx: int, floor: int, height: int
) -> dict[int, tuple[int, int]]:
    """Carve one wide, flat-floored gallery; returns (floor row, open height) per column.

    The roof is a low, lumpy vault that leans to one side, the floor a gentle bumpy line
    that rises only near the walls - a cave you can walk through and land in, like Noita's."""
    rng = world.rng
    w = world.width
    columns: dict[int, tuple[int, int]] = {}
    bump = lump = 0.0
    power = rng.uniform(0.3, 0.6)
    lean = rng.uniform(-0.35, 0.35)  # where the vault is highest
    for x in range(max(SIDEWAYS_MARGIN, cx - rx), min(w - SIDEWAYS_MARGIN, cx + rx)):
        t = (x - cx) / rx
        u = (t - lean) / (1 + abs(lean)) if abs(t - lean) < 1 + abs(lean) else 1.0
        shape = max(0.0, 1 - min(1.0, abs(t)) ** 4) * max(0.0, 1 - u * u) ** power
        lump = max(-14.0, min(14.0, lump + rng.uniform(-1.6, 1.6)))
        roof = floor - int(height * shape + lump * shape) - rng.randint(0, 2)
        bump = max(-5.0, min(5.0, bump + rng.uniform(-0.8, 0.8)))
        ground = floor + int(bump) - int(10 * abs(t) ** 6)
        if ground - roof < 6:
            continue
        top = max(SIDEWAYS_MARGIN, roof)
        for y in range(top, ground):
            world.grid[y * w + x] = AIR
        columns[x] = (ground, ground - top)
    return columns


def _passage(world: World, a: tuple[int, int], b: tuple[int, int], height: int) -> dict[int, int]:
    """A walkable corridor from floor point ``a`` to floor point ``b`` (left to right)."""
    rng = world.rng
    w = world.width
    floors: dict[int, int] = {}
    (x0, y0), (x1, y1) = a, b
    span = max(1, x1 - x0)
    roof_noise = 0.0
    for x in range(x0, x1 + 1):
        ground = round(y0 + (y1 - y0) * (x - x0) / span)
        roof_noise = max(-4.0, min(4.0, roof_noise + rng.uniform(-1, 1)))
        for y in range(max(SIDEWAYS_MARGIN, ground - height + int(roof_noise)), ground):
            world.grid[y * w + x] = AIR
        floors[x] = ground
    return floors


def _shaft(world: World, x: int, top: int, bottom: int) -> None:
    """A drop from one storey's floor down into the next storey."""
    rng = world.rng
    half = rng.randint(*SHAFT_WIDTH) // 2
    cx = float(x)
    for y in range(top - 4, bottom + 4):
        cx += rng.uniform(-0.7, 0.7)
        cx = max(x - 14, min(x + 14, cx))
        for xx in range(int(cx) - half, int(cx) + half):
            if SIDEWAYS_MARGIN <= xx < world.width - SIDEWAYS_MARGIN:
                world.grid[y * world.width + xx] = AIR


def _sideways_caves(
    world: World, depth: Depth, wall: int
) -> tuple[tuple[int, int], int, tuple[int, int] | None, tuple[int, int]]:
    """Noita-like terrain for the multiverse (playtest 2026-12-05: the old caves felt far
    too vertical): storeys of wide galleries run from left to right, joined by walkable
    passages; now and then a shaft drops to the storey below. The start is on the left
    of the top storey, the way on at the right of the bottom one.

    Returns (spawn feet point, spawn floor row, boss arena centre or None, exit point)."""
    rng = world.rng
    w, h = world.width, world.height
    top, bottom = SIDEWAYS_MARGIN, h - SIDEWAYS_MARGIN
    count = max(2, min(4, (bottom - top) // STOREY_MIN_HEIGHT))
    tall = (bottom - top) // count
    storeys: list[dict[int, int]] = []
    ends: list[tuple[int, int]] = []  # first and last roomy column of every storey
    halls: list[set[int]] = []  # columns inside a gallery (not a passage) per storey
    for s in range(count):
        y0, y1 = top + s * tall, top + (s + 1) * tall
        base = y1 - 26
        floors: dict[int, int] = {}
        hall: set[int] = set()
        x = SIDEWAYS_MARGIN + rng.randint(4, 30)
        last: tuple[int, int] | None = None
        first_roomy = SIDEWAYS_MARGIN
        while x < w - SIDEWAYS_MARGIN - 70:
            rx = rng.randint(60, 140)
            cx = min(x + rx, w - SIDEWAYS_MARGIN - rx // 2)
            height = rng.randint(PASSAGE_HEIGHT[1] + 16, max(PASSAGE_HEIGHT[1] + 20, min(118, tall - 50)))
            floor = max(y0 + height + 12, min(y1 - 14, base + rng.randint(-22, 14)))
            columns = _gallery_columns(world, cx, rx, floor, height)
            roomy = [x for x, (_g, open_) in columns.items() if open_ >= PASSAGE_HEIGHT[1] + 4]
            if not roomy:  # too low to walk through: leave it as a side niche
                x = cx + rx + 10
                continue
            gallery = {x: g for x, (g, _o) in columns.items()}
            if last is None:
                first_roomy = min(roomy)
            if last is not None:  # walk on from inside the last gallery into this one
                left = min(roomy)
                floors.update(
                    _passage(world, last, (left, gallery[left]), rng.randint(*PASSAGE_HEIGHT))
                )
            floors.update(gallery)
            hall.update(roomy)
            right = max(roomy)
            last = (right, gallery[right])
            if rng.random() < 0.45 and rx > 80:  # a shelf to land on and refill the flight
                sy = floor - height // 2 - rng.randint(0, 10)
                sx = cx + rng.randint(-rx // 2, rx // 3)
                for yy in range(sy, sy + 5):
                    for xx in range(sx, sx + rng.randint(26, 52)):
                        if 0 <= xx < w and world.grid[yy * w + xx] == AIR:
                            world.grid[yy * w + xx] = wall
            x = max(gallery) + rng.randint(14, 70)
        storeys.append(floors)
        halls.append(hall)
        ends.append((first_roomy, last[0] if last else first_roomy))

    # drops: two or three shafts between neighbouring storeys, spread across the width
    for s in range(count - 1):
        upper, lower = storeys[s], storeys[s + 1]
        drops = 2 + (w > 1600)
        for k in range(drops):
            lo = SIDEWAYS_MARGIN + 60 + k * (w - 2 * SIDEWAYS_MARGIN - 120) // drops
            hi = lo + (w - 2 * SIDEWAYS_MARGIN - 120) // drops
            if s == 0:
                lo = max(lo, SIDEWAYS_MARGIN + 220)  # never right under the start
            # land in a hall, not in a low passage where the drained puddles would collect
            options = [x for x in halls[s + 1] if lo <= x < hi and x in upper]
            if not options:
                continue
            sx = rng.choice(options)
            roof = lower[sx]
            while roof > upper[sx] and world.grid[(roof - 1) * w + sx] == AIR:
                roof -= 1
            _shaft(world, sx, upper[sx], roof)

    # a few organic side pockets for loot, nests and secrets
    pockets = int(8 * (w * h) / (1280 * 720))
    for _ in range(pockets):
        s = rng.randrange(count)
        floors = storeys[s]
        if not floors:
            continue
        fx = rng.choice(list(floors))
        py = floors[fx] + rng.choice((-1, 1)) * rng.randint(40, 70)
        px = max(SIDEWAYS_MARGIN + 30, min(w - SIDEWAYS_MARGIN - 30, fx + rng.randint(-60, 60)))
        if not top + 20 < py < bottom - 20:
            continue
        _carve_cavity(world, px, py, int(rng.randint(14, 26) * depth.cavity_scale))
        _carve_tunnel(world, (px, py), (fx, floors[fx] - 14), (9, 11), wobble_limit=0.6)

    first = storeys[0]
    spawn_x = ends[0][0] + 14
    spawn_floor = first[spawn_x]
    last_storey = storeys[-1]
    arena = None
    if depth.boss:
        ax = w - SIDEWAYS_MARGIN - ARENA_RADIUS - 40
        ay = bottom - ARENA_RADIUS - 6
        arena = (ax, ay)
        exit_point = arena
    else:
        ex = ends[-1][1] - 10
        exit_point = (ex, last_storey[ex] - 12)
    world.spawn_zone = (spawn_x - 90, spawn_floor - 120, spawn_x + 120, spawn_floor + 30)
    return (spawn_x, spawn_floor), spawn_floor, arena, exit_point


def _carve_oval(world: World, cx: int, cy: int, rx: int, ry: int) -> None:
    w = world.width
    for dy in range(-ry, ry):
        half = int(rx * math.sqrt(max(0.0, 1 - (dy / ry) ** 2)))
        row = (cy + dy) * w
        world.grid[row + cx - half : row + cx + half] = bytes(2 * half)


def _carve_cavity(world: World, x: int, y: int, radius: int) -> None:
    """A lumpy, organ-like hollow made of overlapping discs."""
    rng = world.rng
    world.fill_disc(x, y, radius, AIR)
    for _ in range(rng.randint(3, 7)):
        angle = rng.uniform(0, 2 * math.pi)
        distance = radius * rng.uniform(0.4, 0.9)
        world.fill_disc(
            int(x + math.cos(angle) * distance),
            int(y + math.sin(angle) * distance * 0.8),
            int(radius * rng.uniform(0.35, 0.7)),
            AIR,
        )


def _alveolus_cluster(world: World) -> None:
    """Spongy tissue: a clump of air sacs with thin, torn sinew membranes.

    Membranes are only drawn where there was tissue before, so they never wall off
    the tunnels and cavities that are already there.
    """
    rng = world.rng
    w, h = world.width, world.height
    for _attempt in range(12):
        cx, cy = rng.randint(80, w - 80), rng.randint(SPAWN_FLOOR + 30, h - 60)
        if world.get(cx, cy) == mat.FLESH and not _in_spawn_zone(world, cx, cy):
            break
    else:
        return
    before = bytes(world.grid)
    sacs = []
    for _ in range(rng.randint(7, 14)):
        x = cx + rng.randint(-45, 45)
        y = cy + rng.randint(-32, 32)
        r = rng.randint(8, 18)
        world.fill_disc(x, y, r, AIR)
        sacs.append((x, y, r))
    for x, y, r in sacs:
        steps = int(2 * math.pi * r * 1.5)
        gap_start = rng.uniform(0, 2 * math.pi)
        for k in range(steps):
            angle = 2 * math.pi * k / steps
            if (angle - gap_start) % (2 * math.pi) < 1.1:  # a tear in every membrane
                continue
            px, py = int(x + math.cos(angle) * r), int(y + math.sin(angle) * r)
            if 0 <= px < w and 0 <= py < h and before[py * w + px] == mat.FLESH:
                world.set_cell(px, py, mat.SINEW)


VAULT_RX, VAULT_RY = 46, 26  # the treasure vault's hall
VAULT_SHELL = 7  # thick bone all around: it has to be blasted open


def _vault(
    world: World,
    arena: tuple[int, int] | None,
    exit_point: tuple[int, int],
    spawn: tuple[int, int] | None = None,
) -> tuple[int, int] | None:
    """A bone-walled hall at the left or right edge, guarded and full of loot.

    In the sideways caves the start lies at an edge too: the vault keeps away from it and
    sits in solid rock, so its shell never cuts a gallery in two (playtest 2026-12-05)."""
    rng = world.rng
    w, h = world.width, world.height
    sideways = getattr(world, "spawn_zone", None) is not None
    rx, ry = VAULT_RX + VAULT_SHELL, VAULT_RY + VAULT_SHELL
    for _attempt in range(120 if sideways else 40):
        side = rng.choice((-1, 1))
        x = w // 2 + side * (w // 2 - BORDER - VAULT_RX - VAULT_SHELL - 6)
        y = rng.randint(SPAWN_FLOOR + 80, h - VAULT_RY - VAULT_SHELL - 30)
        far_from_arena = arena is None or math.dist((x, y), arena) > ARENA_RADIUS + VAULT_RX + 60
        if not far_from_arena or math.dist((x, y), exit_point) <= VAULT_RX + VAULT_SHELL + 40:
            continue
        if spawn is not None and math.dist((x, y), spawn) < 260:
            continue
        if sideways:
            open_cells = sum(
                world.get(x + dx, y + dy) == AIR
                for dy in range(-ry, ry + 1, 4)
                for dx in range(-rx, rx + 1, 4)
            )
            if open_cells > 6:
                continue
        break
    else:
        return None
    _carve_oval_material(world, x, y, VAULT_RX + VAULT_SHELL, VAULT_RY + VAULT_SHELL, mat.BONE)
    _carve_oval(world, x, y, VAULT_RX, VAULT_RY)
    for row in range(y + VAULT_RY - 4, y + VAULT_RY):  # a floor to stand on
        world.grid[row * w + x - VAULT_RX + 4 : row * w + x + VAULT_RX - 4] = bytes([mat.BONE]) * (
            2 * VAULT_RX - 8
        )
    return x, y


SECRET_RADIUS = 7  # air inside the chamber
SECRET_SHELL = 4  # bone wall around it
SECRET_CLEARANCE = 30  # solid tissue needed around the spot (so it stays hidden)


def secret_intact(world: World, point: tuple[int, int]) -> bool:
    """Is the sealed chamber at ``point`` still there (hollow inside, walled all round)?"""
    x, y = point
    outer = SECRET_RADIUS + SECRET_SHELL
    w, h = world.width, world.height
    if not (outer <= x < w - outer and outer <= y < h - outer):
        return False
    grid = world.grid
    if BLOCKS_BODY[grid[y * w + x]]:
        return False
    ring = [(dx, dy) for dx, dy in disc_offsets(outer) if dx * dx + dy * dy > (SECRET_RADIUS + 1) ** 2]
    solid = sum(1 for dx, dy in ring if BLOCKS_BODY[grid[(y + dy) * w + x + dx]])
    return solid >= 0.9 * len(ring)


def ensure_secret_chamber(
    world: World, level: Level
) -> Level:
    """A universe's terrain is shaped after the organism was carved: islands, seas and
    side caves can cut the secret chamber away and leave the Urauge floating in the open
    (playtest 2026-12-08, Glibbria). Then a new chamber is sealed into solid ground; if
    none fits anywhere, this depth has no Urauge."""
    from dataclasses import replace

    if level.secret is None or secret_intact(world, level.secret):
        return level
    return replace(level, secret=_secret_chamber(world, level.spawn, level.exit))


def _secret_chamber(
    world: World, spawn: tuple[int, int], exit_point: tuple[int, int]
) -> tuple[int, int] | None:
    """Seal a small bone-walled chamber deep inside solid tissue. Returns its centre."""
    rng = world.rng
    w = world.width
    grid = world.grid
    for attempt in range(1200):
        x = rng.randint(80, w - 80)
        y = rng.randint(SPAWN_FLOOR + 40, world.height - 50)
        if math.dist((x, y), spawn) < 200 or math.dist((x, y), exit_point) < 120:
            continue
        # be less picky the longer it takes: every depth must hide its Urauge
        r = SECRET_CLEARANCE - 6 * (attempt // 400)
        if any(
            not BLOCKS_BODY[grid[(y + dy) * w + x + dx]]
            for dy in range(-r, r + 1, 3)
            for dx in range(-r, r + 1, 3)
            if dx * dx + dy * dy <= r * r
        ):
            continue
        world.fill_disc(x, y, SECRET_RADIUS + SECRET_SHELL, mat.BONE)
        world.fill_disc(x, y, SECRET_RADIUS, AIR)
        return x, y
    return None


def _connections(world: World, nodes: list[tuple[int, int]]) -> list[tuple]:
    """Minimum spanning tree over the cavities plus a few extra loops."""
    connected = [0]
    edges: list[tuple] = []
    remaining = set(range(1, len(nodes)))
    while remaining:
        a, b = min(
            ((a, b) for a in connected for b in remaining),
            key=lambda e: (
                (nodes[e[0]][0] - nodes[e[1]][0]) ** 2 + (nodes[e[0]][1] - nodes[e[1]][1]) ** 2
            ),
        )
        edges.append((nodes[a], nodes[b]))
        connected.append(b)
        remaining.remove(b)
    for _ in range(len(nodes) // 4):
        a, b = world.rng.sample(nodes, 2)
        if (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 < 320**2:
            edges.append((a, b))
    return edges


def _carve_tunnel(
    world: World,
    start: tuple[int, int],
    end: tuple[int, int],
    radius_range: tuple[int, int] = (TUNNEL_MIN_RADIUS, TUNNEL_MIN_RADIUS + 3),
    wobble_limit: float = 1.1,
) -> None:
    """Winding passage with lumpy walls from ``start`` to ``end``.

    The radius never drops below ``radius_range[0]`` so the player always fits.
    """
    rng = world.rng
    x, y = float(start[0]), float(start[1])
    low, high = radius_range
    radius = rng.randint(low, high)
    wobble = 0.0
    for _ in range(2000):
        dx, dy = end[0] - x, end[1] - y
        if dx * dx + dy * dy < 9:
            world.fill_disc(int(end[0]), int(end[1]), radius, AIR)
            break
        wobble = max(-wobble_limit, min(wobble_limit, wobble + rng.uniform(-0.25, 0.25)))
        angle = math.atan2(dy, dx) + wobble
        x += math.cos(angle) * 3
        y += math.sin(angle) * 3
        world.fill_disc(int(x), int(y), radius, AIR)
        if rng.random() < 0.15:
            side = angle + math.pi / 2 * rng.choice((-1, 1))
            world.fill_disc(
                int(x + math.cos(side) * radius),
                int(y + math.sin(side) * radius),
                rng.randint(3, 6),
                AIR,
            )
        radius = min(max(radius + rng.choice((-1, 0, 0, 0, 1)), low), high + 2)


def _in_spawn_zone(world: World, x: int, y: int) -> bool:
    zone = getattr(world, "spawn_zone", None)
    if zone is not None:  # the sideways caves start elsewhere (x0, y0, x1, y1)
        return zone[0] <= x <= zone[2] and zone[1] <= y <= zone[3]
    centre_x = world.width // 2
    return (
        abs(x - centre_x) < SPAWN_HALF_WIDTH + SPAWN_CLEARANCE and y < SPAWN_FLOOR + SPAWN_CLEARANCE
    )


def _ribs(world: World, count: int, base: int | None = None, vein: int | None = None) -> None:
    """Curved ribs of ``vein`` running through the ``base`` tissue (only overwrite base)."""
    base = mat.FLESH if base is None else base
    vein = mat.BONE if vein is None else vein
    rng = world.rng
    for _ in range(count):
        x, y = float(rng.randint(30, world.width - 30)), float(rng.randint(30, world.height - 30))
        angle = rng.uniform(0, 2 * math.pi)
        bend = rng.uniform(-0.04, 0.04)
        thickness = rng.randint(2, 4)
        for _ in range(rng.randint(40, 110)):
            for dx, dy in disc_offsets(thickness):
                if world.get(int(x) + dx, int(y) + dy) == base:
                    world.grid[(int(y) + dy) * world.width + int(x) + dx] = vein
            angle += bend
            x += math.cos(angle) * 2
            y += math.sin(angle) * 2
            if not (BORDER + 6 < x < world.width - BORDER - 6) or not (
                BORDER + 6 < y < world.height - BORDER - 6
            ):
                break


def _floor_y(world: World, x: int, y: int) -> int:
    while world.get(x, y + 1) == AIR:
        y += 1
    return y


def _random_air(world: World, min_y: int) -> tuple[int, int] | None:
    rng = world.rng
    for _attempt in range(60):
        x = rng.randint(BORDER + 16, world.width - BORDER - 16)
        y = rng.randint(min_y, world.height - 30)
        if world.get(x, y) == AIR and not _in_spawn_zone(world, x, y):
            return x, y
    return None


def _scatter(
    world: World,
    material: int,
    count: int,
    radius: tuple[int, int],
    min_y: int,
    min_width: int = 0,
) -> None:
    """Drop ``count`` blobs of ``material`` onto cave floors (they settle in play).

    With ``min_width`` the blob only lands where the floor is at least that wide,
    so powders do not plug narrow tunnels.
    """
    for _ in range(count):
        spot = _random_air(world, min_y)
        if spot is None:
            continue
        x, y = spot
        r = world.rng.randint(*radius)
        floor = _floor_y(world, x, y)
        if min_width and _air_span(world, x, floor - 3) < min_width:
            continue
        for dx, dy in disc_offsets(r):
            if world.get(x + dx, floor - r // 2 + dy) == AIR:
                world.set_cell(x + dx, floor - r // 2 + dy, material)


def _air_span(world: World, x: int, y: int) -> int:
    """Width of the open run of air through (x, y) on row y (capped at 200)."""
    left = right = x
    while world.get(left - 1, y) == AIR and x - left < 100:
        left -= 1
    while world.get(right + 1, y) == AIR and right - x < 100:
        right += 1
    return right - left + 1


def _mucus_drip(world: World) -> None:
    """A clump of mucus clinging to a ceiling; it oozes down slowly."""
    spot = _random_air(world, SPAWN_FLOOR + 20)
    if spot is None:
        return
    x, y = spot
    while y > 0 and world.get(x, y - 1) == AIR:
        y -= 1
    if _in_spawn_zone(world, x, y) or KIND[world.get(x, y - 1)] != SOLID:
        return
    radius = world.rng.randint(2, 4)
    for dy in range(radius + 1):
        for dx in range(-radius + dy, radius - dy + 1):
            if world.get(x + dx, y + dy) == AIR:
                world.set_cell(x + dx, y + dy, mat.MUCUS)


def _growth_nest(world: World) -> None:
    """Embed a growth colony into a flesh wall next to open space."""
    spot = _random_air(world, SPAWN_FLOOR + 20)
    if spot is None:
        return
    x, y = spot
    floor = _floor_y(world, x, y)
    r = world.rng.randint(6, 11)
    for dx, dy in disc_offsets(r):
        if world.get(x + dx, floor + dy) in (mat.FLESH, mat.BLOOD):
            world.set_cell(x + dx, floor + dy, mat.GROWTH)


def _enamel_vein(world: World) -> None:
    """A winding vein of tooth enamel through solid wall (never into open space)."""
    rng = world.rng
    for _attempt in range(30):
        x = rng.randint(30, world.width - 30)
        y = rng.randint(SPAWN_FLOOR + 30, world.height - 30)
        if world.get(x, y) in (mat.FLESH, mat.BONE) and not _in_spawn_zone(world, x, y):
            break
    else:
        return
    angle = rng.uniform(0, 2 * math.pi)
    for _step in range(rng.randint(8, 26)):
        r = rng.randint(2, 4)
        for dx, dy in disc_offsets(r):
            if world.get(x + dx, y + dy) in (mat.FLESH, mat.BONE, mat.SINEW):
                world.set_cell(x + dx, y + dy, mat.ENAMEL)
        angle += rng.uniform(-0.6, 0.6)
        x += round(math.cos(angle) * 3)
        y += round(math.sin(angle) * 3)


def _sinew_bridge(world: World) -> None:
    """Stretch a band of sinew across open space, anchored on both ends."""
    rng = world.rng
    for _attempt in range(60):
        spot = _random_air(world, SPAWN_FLOOR + 20)
        if spot is None:
            return
        x, y = spot
        left = x
        while world.get(left - 1, y) == AIR and x - left < 120:
            left -= 1
        right = x
        while world.get(right + 1, y) == AIR and right - x < 120:
            right += 1
        span = right - left + 1
        if not 24 <= span <= 110 or world.get(left - 1, y) == AIR or world.get(right + 1, y) == AIR:
            continue
        thickness = rng.randint(2, 3)
        sag = rng.uniform(2, 8)
        # A torn gap so the bridge never seals a shaft the player must pass.
        gap_start = left + rng.randint(span // 5, max(span // 5, span - BRIDGE_GAP - span // 5))
        for xx in range(left, right + 1):
            if gap_start <= xx < gap_start + BRIDGE_GAP:
                continue
            t = (xx - left) / max(1, span - 1)
            yy = y + int(sag * math.sin(math.pi * t))
            for k in range(thickness):
                if world.get(xx, yy + k) == AIR:
                    world.set_cell(xx, yy + k, mat.SINEW)
        return


SANCTUM_CENTRE = (640, 300)
SANCTUM_RX, SANCTUM_RY = 280, 92


@dataclass(frozen=True)
class SanctumLayout:
    """Where things are in the sanctum between two depths."""

    spawn: tuple[int, int]  # player top-left
    exit: tuple[int, int]
    shop: tuple[tuple[int, int], ...]  # item positions on pedestals
    altar: tuple[tuple[int, int], ...]  # perk orb positions


def generate_sanctum(world: World) -> SanctumLayout:
    """A safe, sealed chamber: bedrock shell, flesh lining, bone floor."""
    world.reset(BEDROCK)
    cx, cy = SANCTUM_CENTRE
    _carve_oval_material(world, cx, cy, SANCTUM_RX + 6, SANCTUM_RY + 6, mat.FLESH)
    _carve_oval(world, cx, cy, SANCTUM_RX, SANCTUM_RY)
    floor = cy + 40
    w = world.width
    for y in range(floor, cy + SANCTUM_RY):
        row = y * w
        for x in range(cx - SANCTUM_RX, cx + SANCTUM_RX):
            if world.grid[row + x] == AIR:
                world.grid[row + x] = mat.BONE
    shop = []
    for k in range(5):
        x = cx - 150 + k * 60
        for py in range(floor - 4, floor):  # pedestal
            row = py * w
            world.grid[row + x - 4 : row + x + 4] = bytes([mat.BONE]) * 8
        shop.append((x, floor - 12))
    altar_floor = floor - 46
    for py in range(altar_floor, altar_floor + 4):
        row = py * w
        world.grid[row + cx - 50 : row + cx + 50] = bytes([mat.BONE]) * 100
    altar = tuple((cx + dx, altar_floor - 10) for dx in (-34, 0, 34))
    world.wake_all()
    return SanctumLayout(
        spawn=(cx - SANCTUM_RX + 40, floor - PLAYER_HEIGHT),
        exit=(cx + SANCTUM_RX - 40, floor - 14),
        shop=tuple(shop),
        altar=altar,
    )


def _carve_oval_material(world: World, cx: int, cy: int, rx: int, ry: int, material: int) -> None:
    w = world.width
    for dy in range(-ry, ry):
        half = int(rx * math.sqrt(max(0.0, 1 - (dy / ry) ** 2)))
        row = (cy + dy) * w
        world.grid[row + cx - half : row + cx + half] = bytes([material]) * (2 * half)
