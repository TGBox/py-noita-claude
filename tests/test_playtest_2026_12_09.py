"""Regressions from the playtest of 2026-12-09."""

import random

import pytest

import src.materials as mat


@pytest.fixture(autouse=True)
def _default_materials():
    """Entering a universe activates its material set: give later tests the default back."""
    yield
    from src.loot import set_excluded_blocks

    mat.activate(mat.DEFAULT_SET)
    set_excluded_blocks(())


def test_carried_blood_stays_blood_in_the_spore_club() -> None:
    from src.flask import Flask

    mat.activate_key("sporenklub")
    flask = Flask("blood", 100)
    assert mat.MATERIALS[flask.material].key == "blood"
    assert mat.MATERIALS[flask.material].glow == 0
    assert mat.MATERIALS[mat.resolve("mucus")].key == "mucus"


def test_spore_club_pools_are_still_neon_juice() -> None:
    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES

    run = Run(seed=5)
    run.start_multiverse_run()
    run.enter_universe(ALL_UNIVERSES["sporenklub"])
    grid = run.world.grid
    assert grid.count(mat.MAT_ID["neonsaft"]) > 0
    for own in ("blood", "mucus", "acid"):
        assert grid.count(mat.MAT_ID[own]) == 0, own


def test_shots_hit_what_is_drawn() -> None:
    """Sheets stand on the body's feet; a shot through the drawn head hits."""
    from src.enemies import SPECIES, Creature
    from src.sprite_render import visual_box

    creature = Creature(SPECIES["stempler"], 100, 100, random.Random(1))
    _left, top, right, _bottom = visual_box("stempler")
    cx, feet = creature.x + creature.width / 2, creature.y + creature.height
    head = (cx, feet + top + 1)
    assert not creature.contains(*head)  # the sprite is taller than the body
    assert creature.shot_contains(*head)
    assert not creature.shot_contains(cx + right + 3, feet - 2)
    assert not creature.shot_contains(cx, feet + top - 3)
