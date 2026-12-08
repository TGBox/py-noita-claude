"""Regressions from the playtest of 2026-12-05."""

from __future__ import annotations

import math

import pytest


@pytest.fixture(autouse=True)
def _default_materials():
    """Entering a universe activates its material set: give later tests the default back."""
    yield
    from src import materials as mat

    mat.activate(mat.DEFAULT_SET)


def test_echo_waits_in_the_open_not_in_the_secret_room(monkeypatch) -> None:
    import src.run as run_module
    from src.run import Run

    run = Run(seed=5)
    run.multiverse = True
    run.in_workshop = False
    run.enemies.creatures.clear()
    monkeypatch.setattr(run_module, "echo_for_depth", lambda _run, _depth: "boese_kaiserin")
    run._spawn_echo()
    echoes = [c for c in run.enemies.creatures if getattr(c, "echo", False)]
    assert len(echoes) == 1
    echo = echoes[0]
    w, h = echo.spec.width, echo.spec.height
    assert not run.world.rect_blocked(int(echo.x), int(echo.y), w, h)
    # room to move: free cells beside her, not a sealed pocket her own size
    assert not run.world.rect_blocked(int(echo.x) - 4, int(echo.y) - 4, w + 8, h + 4)
    if run.level.secret is not None:
        assert math.dist(echo.center, run.level.secret) > 60


def test_evil_home_boss_stands_free_on_the_floor() -> None:
    from src.enemies import SPECIES
    from src.universes.gen import evil_homes
    from src.world import World

    for species in ("boese_kaiserin", "boese_gute", "boese_omega"):
        world = World(*evil_homes.HOME_SIZE, seed=1)
        evil_homes.generate_evil_home(world, species, 3)
        spec = SPECIES[species]
        x, y = evil_homes.boss_spot(world, (spec.width, spec.height))
        assert not world.rect_blocked(x - 4, y, spec.width + 8, spec.height)
        assert world.rect_blocked(x, y + spec.height, spec.width, 2)  # stands on something


def test_klonita_points_only_at_eyes_still_lying_there() -> None:
    import dataclasses

    from src.klonita import Klonita
    from src.loot import Pickup
    from src.run import Run

    run = Run(seed=16)
    run.enemies.creatures.clear()
    run.pickups.clear()
    secret = (int(run.player.x) + 80, int(run.player.y))
    run.level = dataclasses.replace(run.level, secret=secret)
    k = Klonita(x=run.player.x, y=run.player.y)
    assert k.helper_point(run) is None  # the eye was already taken
    run.pickups.append(Pickup(secret[0], secret[1] + 2, eye=True, floating=True))
    assert k.helper_point(run) == (secret[0], secret[1] + 2)


def test_klonita_talks_rarely_but_answers_k() -> None:
    from src.run import KLONITA_SAY_INTERVAL, Run

    run = Run(seed=3)
    run.bubbles.clear()
    run.stats["time"] = 100.0
    run.say("Klonita", "eins", 0, 0)
    run.stats["time"] = 100.0 + 10.0
    run.say("Klonita", "zwei", 0, 0)
    assert [b.text for b in run.bubbles] == ["eins"]
    run.say("Klonita", "gerufen", 0, 0, urgent=True)
    assert run.bubbles[-1].text == "gerufen"
    run.stats["time"] = 110.0 + KLONITA_SAY_INTERVAL
    run.say("Klonita", "drei", 0, 0)
    assert run.bubbles[-1].text == "drei"


def test_loot_level_follows_the_universes_in_a_multiverse_run() -> None:
    from src.run import Run

    run = Run(seed=4)
    assert run.loot_level == run.depth_index + 1
    run.multiverse = True
    run.plan.chosen.clear()
    assert run.loot_level == 1
    run.plan.chosen.extend([object()] * 4)  # in the fourth universe
    assert run.depth_index == 0 and run.loot_level == 4


def test_wands_grow_noticeably_with_the_level() -> None:
    import random

    from src.loot import generate_wand

    def wands(level: int) -> list:
        rng = random.Random(level)
        return [generate_wand(rng, level) for _ in range(300)]

    low, mid, high = wands(1), wands(3), wands(6)
    mean = lambda ws, field: sum(getattr(w, field) for w in ws) / len(ws)
    assert mean(high, "mana_max") >= 3 * mean(low, "mana_max")
    assert mean(high, "mana_regen") >= 3 * mean(low, "mana_regen")
    assert mean(high, "capacity") >= mean(low, "capacity") + 3
    assert min(w.mana_max for w in mid) >= 200  # an atom bomb fits from universe 3 on


def test_sideways_caves_run_from_left_to_right() -> None:
    from dataclasses import replace

    from src import materials as mat
    from src.depths import DEPTHS
    from src.world import World
    from src.worldgen import ensure_path, generate_level

    for seed in (1, 2, 3):
        world = World(1280, 720, seed=seed)
        world.reseed(seed * 977)
        level = generate_level(world, replace(DEPTHS[1], layout="seitwaerts"), seed)
        assert level.spawn[0] < world.width * 0.15, "the start is on the left"
        assert level.exit[0] > world.width * 0.85, "the way on is on the right"
        assert level.exit[1] > world.height * 0.6, "... and further down"
        assert ensure_path(world, level.spawn, level.exit) == 0, "walkable without digging"
        # a long walk: on the start storey open air stretches over most of the width
        row = level.spawn[1] + 8
        open_cols = sum(
            any(world.get(x, y) == mat.AIR for y in range(row - 30, row + 10, 3))
            for x in range(0, world.width, 4)
        )
        assert open_cols > world.width / 4 * 0.6


def test_training_dummy_shows_damage_and_stays_put() -> None:
    from src.run import Run

    run = Run(seed=6)
    run.enter_workshop()
    dummy = next(c for c in run.enemies.creatures if c.species == "trainings_attrappe")
    y = dummy.y
    dummy.hurt(12.0, "Test")
    assert dummy.damage_taken >= 12.0, "the floaters show the number"
    assert dummy.blood is None
    run.world.fill_rect(int(dummy.x), int(dummy.y), int(dummy.x) + 4, int(dummy.y) + 4, 3)
    dummy.unstick(run.world)
    assert dummy.y == y, "nothing lifts it off the floor"


def test_big_blast_leaves_no_rings() -> None:
    from src import materials as mat
    from src.projectiles import ProjectileSystem
    from src.world import World

    world = World(400, 300, seed=1)
    world.reset(mat.FLESH)
    system = ProjectileSystem()
    system.pending_blasts.append([200, 150, 110, 0])
    for _ in range(60):
        if not system.pending_blasts:
            break
        system._step_big_blasts(world)
    solid = [mat.FLESH]
    left = sum(
        world.get(200 + dx, 150 + dy) in solid
        for dy in range(-70, 71, 2)
        for dx in range(-70, 71, 2)
        if dx * dx + dy * dy < 70 * 70
    )
    assert left == 0, "the inside of the crater is clean"


def test_workshop_traders_stand_by_their_wares() -> None:
    from src.run import Run
    from src.workshop import SPELL_PEDESTALS

    run = Run(seed=7)
    run.start_multiverse_run()
    run.choose_next_universe(0)
    run.enter_workshop()
    trader = run.active_traders[0]
    offered = {o.key for o in run.trader_offers[trader.key]}
    shop = [p.block for p in run.pickups if p.block and p.x in SPELL_PEDESTALS]
    assert offered & set(shop), "the spells on the pedestals are the trader's"


def test_the_dead_stay_dead() -> None:
    """Playtest 2026-12-07: after death Cloita could play on behind the death screen -
    Klonita's snack healed her from 0 hp."""
    from src.run import Controls, Run
    from src.universes.catalog import ALL_UNIVERSES

    run = Run(seed=3)
    run.start_multiverse_run()
    run.enter_universe(ALL_UNIVERSES["fleischwelt"])
    run.enemies.creatures.clear()
    x = run.player.x
    run.player.hp = 0.0
    for _ in range(120):
        run.update(1 / 60, Controls(move=1, cast=True))
    assert run.outcome == "dead" and run.player.hp == 0.0
    assert abs(run.player.x - x) < 2 and not run.projectiles.items
