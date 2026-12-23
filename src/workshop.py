"""Contract V18: the workshop hub and its 12 stations (Card E01)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .world import World

WORKSHOP_SIZE: tuple[int, int] = (640, 360)


@dataclass(frozen=True)
class Station:
    key: str
    name: str
    rect: tuple[int, int, int, int]
    prompt_de: str

    @property
    def sprite_key(self) -> str:
        return self.key


@dataclass(frozen=True)
class WorkshopLayout:
    width: int
    height: int
    spawn: tuple[int, int]
    klonita_pos: tuple[int, int]
    trader_slots: tuple[tuple[int, int], tuple[int, int]]
    target_dummy_pos: tuple[int, int]
    stations: dict[str, Station]


# Playtest 2026-12-05: the workshop is back to its core, like Noita's Holy Mountain - new
# wands and spells on pedestals, the round's bonus on the way to the portal, a refill on
# arrival. Couch, tap, well, workbench, trader stand, the two minigames, TV and statistics
# wall are gone; the archive waits in a small side room on the left. Playtest 2026-12-09:
# the shredder went too (the wanted level drops on every visit anyway), so only archive
# and fabricator remain beside shop, bonus and portal.
SIDE_ROOM_WALL = (124, 10, 132, 170)  # x0, y0, x1, y1: partition with a door below it
STATIONS: dict[str, Station] = {
    "ws_archiv": Station(
        "ws_archiv",
        "Archivschrank",
        (30, 178, 54, 210),
        "[E] Archiv öffnen",
    ),
    "ws_fabrikator": Station(
        "ws_fabrikator",
        "Fabrikator",
        (196, 170, 236, 210),
        "[E] Fabrikator benutzen",
    ),
    "ws_liege": Station(
        "ws_liege",
        "Experimentierliege",
        (468, 186, 516, 210),
        "Wähle ein Selbstexperiment",
    ),
    "ws_portal": Station(
        "ws_portal",
        "Portalrahmen",
        (558, 162, 598, 210),
        "[E] Portal aktivieren",
    ),
}
# pedestals of the shop: four spells, then two wands (x of the item; it floats above)
SPELL_PEDESTALS: tuple[int, ...] = (290, 316, 342, 368)
WAND_PEDESTALS: tuple[int, ...] = (402, 434)
PEDESTAL_TOP = 203  # the item hovers a little above this
PEDESTAL_HALF = 7  # half width of a pedestal; only drawn, never in the way
EXPERIMENT_SPOTS: tuple[int, ...] = (474, 492, 510)  # the three bonuses above the couch
REROLL_SPOT = 538
TRADER_SPOTS = ((263, 209), (452, 209))  # feet of the two traders beside their wares
TRADER_GREET_RANGE = 40  # px: they say hello when Cloita comes this close

STATION_ALIASES: dict[str, str] = {
    "ws_fabricator": "ws_fabrikator",
    "ws_archive": "ws_archiv",
}

EXPANSION_STATIONS: dict[str, Station] = {
    "ws_kessel": Station(
        "ws_kessel",
        "Destillierkessel",
        (20, 182, 36, 210),
        "[E] Destillierkessel benutzen",
    ),
}

PHASE3_STATIONS: dict[str, Station] = {
    "ws_tv": Station(
        "ws_tv",
        "Interdimensionaler Flimmerkasten",
        (46, 182, 62, 206),
        "[E] Interdimensionalen Fernseher einschalten",
    ),
    "ws_statistik_wand": Station(
        "ws_statistik_wand",
        "Zynische Statistik-Tafel",
        (170, 178, 192, 208),
        "[E] Statistik-Tafel ablesen",
    ),
}

ALL_STATIONS: dict[str, Station] = {**STATIONS, **EXPANSION_STATIONS, **PHASE3_STATIONS}
LIEGE_TABS: tuple[str, str] = ("Selbstexperimente", "Assistentinnen-Ausrüstung")


def generate_workshop(world: World) -> WorkshopLayout:
    """Build the 640x360 workshop in world and return its layout."""
    from src import materials as mat

    id_air = mat.AIR
    id_rock = mat.MAT_ID.get("rock", 2)

    # Clear everything with air
    world.reset(id_air)

    # Floor from y = 210 to world.height
    world.fill_rect(0, 210, world.width, world.height, id_rock)

    # Outer brick walls / ceiling
    world.fill_rect(0, 0, world.width, 10, id_rock)
    world.fill_rect(0, 0, 10, world.height, id_rock)
    world.fill_rect(world.width - 10, 0, world.width, world.height, id_rock)

    # the side room for the archive (and the training dummy): a partition with a door
    world.fill_rect(*SIDE_ROOM_WALL, id_rock)
    # the shop's pedestals are only drawn (main._draw_pedestals): as rock they were one
    # cell higher than a step and stopped Cloita on her way right (playtest 2026-12-23)

    # Ensure air at spawn
    world.fill_disc(170, 200, 10, id_air)

    stations_dict: dict[str, Station] = dict(STATIONS)
    for alias, canon in STATION_ALIASES.items():
        if canon in STATIONS:
            stations_dict[alias] = STATIONS[canon]

    return WorkshopLayout(
        width=world.width,
        height=world.height,
        spawn=(170, 190),
        klonita_pos=(146, 190),
        trader_slots=TRADER_SPOTS,
        target_dummy_pos=(92, 196),
        stations=stations_dict,
    )


def _rect_distance(rect: tuple[int, int, int, int], px: int, py: int) -> float:
    x0, y0, x1, y1 = rect
    dx = max(0, x0 - px, px - x1)
    dy = max(0, y0 - py, py - y1)
    return math.hypot(dx, dy)


def station_at(
    layout: WorkshopLayout,
    cell_x: int,
    cell_y: int,
    radius: int = 10,
) -> Station | None:
    """Return the nearest station whose rect is within radius cells of (cell_x, cell_y)."""
    best_station: Station | None = None
    best_dist = float("inf")

    # Check distinct canonical stations in STATIONS
    for st in STATIONS.values():
        dist = _rect_distance(st.rect, cell_x, cell_y)
        if dist <= radius and dist < best_dist:
            best_dist = dist
            best_station = st

    return best_station
