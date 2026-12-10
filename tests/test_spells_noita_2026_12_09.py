"""New Noita-style spells for bone and ember builds (playtest 2026-12-09)."""

from src.body import Body
from src.loot import random_block
from src.materials import FIRE
from src.projectiles import ProjectileSystem, build
from src.spells import BLOCKS, CATALOG, Category
from src.wand import Shot, Wand, WandSpec
from src.world import World

NEW = ("knochenraspel", "glutpfeil", "glutlanze", "glutschrot", "glutladung", "brandopfer",
       "knochenmark")  # fmt: skip


def shot(form: str, *modifiers: str) -> Shot:
    return Shot(CATALOG[form], tuple(CATALOG[m] for m in modifiers), [])


def test_new_spells_are_in_the_catalog_and_the_loot_pool() -> None:
    import random

    for key in NEW:
        block = CATALOG[key]
        assert block.description_de and not block.retired
    rng = random.Random(1)
    seen = {random_block(rng) for _ in range(6000)}
    assert set(NEW) <= seen
    assert sum(CATALOG[k].category is Category.FORM for k in NEW) == 4
    assert len(set(BLOCKS.keys())) == len(BLOCKS)  # BLOCKS iterates its blocks


def test_ember_forms_ignite_and_the_lance_burns_its_way() -> None:
    assert build(shot("glutpfeil"), 0, 0, 0.0).ignites
    assert build(shot("glutschrot"), 0, 0, 0.0).ignites
    lance = build(shot("glutlanze"), 0, 0, 0.0)
    assert lance.pierce and lance.trail == FIRE
    charged = build(shot("knochenspeer", "glutladung"), 0, 0, 0.0)
    assert charged.ignites and charged.damage == CATALOG["knochenspeer"].damage + 4
    assert charged.blast == CATALOG["knochenspeer"].blast + 6


def test_brandopfer_doubles_damage_against_burning_creatures() -> None:
    world, system = World(80, 40, seed=1), ProjectileSystem()
    hits = []
    for burning in (0.0, 3.0):
        body = Body(30, 10, 8, 8, 500)
        body.team = "enemy"
        body.burning = burning
        p = build(shot("knochenspeer", "brandopfer"), 0, 0, 0.0)
        system._hit_body(p, body, world)
        hits.append(500 - body.hp)
    assert hits[1] == 2 * hits[0] > 0


def test_bone_rasp_speeds_the_wand_up() -> None:
    def recharge(*blocks: str) -> float:
        w = Wand(WandSpec("Test", blocks, mana_max=500, mana_regen=0, cast_delay=0.1,
                          recharge=0.5))  # fmt: skip
        w.cast()
        return w.recharge_left + w.cooldown

    assert recharge("knochenraspel") < recharge("nadel")
    marrow = build(shot("knochenspeer", "knochenmark"), 0, 0, 0.0)
    assert marrow.damage == CATALOG["knochenspeer"].damage + 12
