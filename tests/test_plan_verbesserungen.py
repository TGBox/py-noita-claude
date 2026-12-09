"""Plan "Verbesserungen" (tasks/plan_verbesserungen.md), phases 1-3: forms with a
built-in trigger, "Immer wirkend" on wands and the new modifiers."""

from __future__ import annotations

import json
import math
import random
from dataclasses import asdict

from src.body import ENEMY_TEAM, Body
from src.hover import block_lines
from src.loot import ALWAYS_CAST_PRICE, generate_wand, random_block, wand_price
from src.projectiles import ProjectileSystem, build
from src.spells import CATALOG, Category, Trigger
from src.spells_plus import MODIFIER_KEYS, TRIGGER_KEYS
from src.wand import MAX_RECURSION_DEPTH, Shot, Wand, WandSpec
from src.world import World

DT = 1 / 60


def shot(form: str, *modifiers: str) -> Shot:
    return Shot(CATALOG[form], tuple(CATALOG[m] for m in modifiers))


def creature(x: int, y: int, hp: float = 500.0) -> Body:
    body = Body(x, y, 6, 10, hp)
    body.team = ENEMY_TEAM
    return body


def step(system: ProjectileSystem, world: World, seconds: float, bodies=()) -> None:
    for _ in range(round(seconds / DT)):
        system.update(world, DT, (0.0, 0.0), bodies)


# ----------------------------------------------------------------- phase 1


def test_new_blocks_have_short_names_and_texts() -> None:
    for key in TRIGGER_KEYS + MODIFIER_KEYS:
        block = CATALOG[key]
        assert len(block.name_de) <= 22, block.name_de
        assert 0 < len(block.description_de) <= 120, key
        assert block.rarity_tier == 2


def test_forms_with_trigger_keep_their_base_and_carry_a_trigger() -> None:
    assert len(TRIGGER_KEYS) == 10
    for key in TRIGGER_KEYS:
        block = CATALOG[key]
        assert block.category is Category.FORM
        assert block.trigger is not None
    assert CATALOG["glutlanze_zeit"].trigger is Trigger.TIMER
    assert CATALOG["glutlanze_zeit"].damage == CATALOG["glutlanze"].damage
    assert CATALOG["funke_ausloeser"].mana > CATALOG["funke"].mana


def test_form_with_trigger_takes_the_next_group_as_payload() -> None:
    wand = Wand(WandSpec("t", ("funke_ausloeser", "glutpfeil"), mana_max=500))
    shots = wand.cast()
    assert len(shots) == 1
    assert shots[0].form.key == "funke_ausloeser"
    assert [child.form.key for child in shots[0].children] == ["glutpfeil"]


def test_trigger_block_and_built_in_trigger_give_one_payload() -> None:
    wand = Wand(
        WandSpec("t", ("nerv_aufprall", "funke_zeit", "glutpfeil", "funke"), mana_max=500)
    )
    shots = wand.cast()
    assert len(shots) == 1
    assert [child.form.key for child in shots[0].children] == ["glutpfeil"]
    # the trigger block wins over the built-in one
    assert build(shots[0], 0, 0, 0.0).trigger is Trigger.IMPACT


def test_long_chain_of_triggered_forms_stays_in_the_recursion_limit() -> None:
    wand = Wand(WandSpec("t", ("funke_ausloeser",) * 20, mana_max=10_000))
    shots = wand.cast()
    depth, node = 0, shots[0]
    while node.children:
        depth += 1
        node = node.children[0]
    assert 0 < depth <= MAX_RECURSION_DEPTH + 1


def test_built_in_trigger_releases_its_payload() -> None:
    world = World(400, 96, seed=1)
    system = ProjectileSystem()
    payload = [shot("nadel")]
    system.spawn([Shot(CATALOG["funke_zeit"], (), payload)], 20, 48, 0.0)
    step(system, world, 0.6)
    forms = [p.form.key for p in system.items]
    assert "nadel" in forms


def test_projectile_built_from_triggered_form_has_its_trigger() -> None:
    assert build(shot("glutpfeil_ausloeser"), 0, 0, 0.0).trigger is Trigger.IMPACT
    assert build(shot("energiekugel_ablauf"), 0, 0, 0.0).trigger is Trigger.END


def test_triggered_forms_come_up_as_loot() -> None:
    rng = random.Random(7)
    seen = {random_block(rng, Category.FORM, level=3) for _ in range(4000)}
    assert seen & set(TRIGGER_KEYS)


def test_tooltip_names_the_built_in_trigger() -> None:
    assert "Zünder: Zeit" in block_lines(CATALOG["glutlanze_zeit"])[0]


# ----------------------------------------------------------------- phase 2


def test_always_cast_modifier_shapes_the_shot_without_flux() -> None:
    plain = Wand(WandSpec("t", ("funke",), mana_max=100))
    built_in = Wand(WandSpec("t", ("funke",), mana_max=100, always_cast=("brandbeschleuniger",)))
    plain.cast()
    shots = built_in.cast()
    assert [m.key for m in shots[0].modifiers] == ["brandbeschleuniger"]
    assert built_in.mana == plain.mana  # no extra flux


def test_always_cast_form_flies_as_an_extra_shot() -> None:
    wand = Wand(WandSpec("t", ("funke",), mana_max=100, always_cast=("mikrofunke",)))
    assert [s.form.key for s in wand.cast()] == ["funke", "mikrofunke"]


def test_always_cast_survives_save_and_load() -> None:
    spec = WandSpec("t", ("funke",), always_cast=("abprall", "zielsuche"))
    data = json.loads(json.dumps({**asdict(spec), "blocks": list(spec.blocks)}))
    loaded = WandSpec(**{**data, "blocks": tuple(data["blocks"])})
    assert loaded.always_cast == ("abprall", "zielsuche")


def test_always_cast_drops_unknown_blocks_and_caps_at_two() -> None:
    spec = WandSpec("t", ("funke",), always_cast=["geloescht", "abprall", "zielsuche", "turbo"])
    assert spec.always_cast == ("abprall", "zielsuche")


def test_level_one_wands_never_have_always_cast() -> None:
    rng = random.Random(1)
    assert all(not generate_wand(rng, 1).always_cast for _ in range(1000))


def test_deep_wands_sometimes_have_always_cast_and_cost_more() -> None:
    rng = random.Random(2)
    wands = [generate_wand(rng, 5) for _ in range(300)]
    with_cast = [w for w in wands if w.always_cast]
    assert 30 < len(with_cast) < 200
    wand = with_cast[0]
    assert wand_price(5, wand) == wand_price(5) + ALWAYS_CAST_PRICE * len(wand.always_cast)


def test_inventory_keeps_always_cast_when_a_wand_is_dropped() -> None:
    from src.inventory import spec_of

    wand = Wand(WandSpec("t", ("funke",), always_cast=("abprall",)))
    assert spec_of(wand).always_cast == ("abprall",)


# ----------------------------------------------------------------- phase 3


def test_orbit_circles_its_start() -> None:
    world = World(400, 400, seed=1)
    system = ProjectileSystem()
    system.spawn([shot("funke", "kreisbahn")], 200, 200, 0.0)
    distances = []
    for _ in range(40):
        system.update(world, DT, (0.0, 0.0))
        if system.items:
            p = system.items[0]
            distances.append(math.hypot(p.x - 200, p.y - 200))
    assert max(distances) < 70  # a plain spark would be ~350 px away
    assert distances[-1] > distances[2]  # the circle widens


def test_spiral_swings_to_both_sides() -> None:
    world = World(800, 200, seed=1)
    system = ProjectileSystem()
    system.spawn([shot("energiekugel", "spirale")], 20, 100, 0.0)
    ys = []
    for _ in range(30):
        system.update(world, DT, (0.0, 0.0))
        if system.items:
            ys.append(system.items[0].y)
    assert min(ys) < 96 and max(ys) > 104


def test_pingpong_turns_back() -> None:
    world = World(1200, 96, seed=1)
    system = ProjectileSystem()
    system.spawn([shot("energiekugel", "pingpong")], 600, 48, 0.0)
    p = system.items[0] if system.items else system._pending[0]
    step(system, world, p.lifetime * 0.75)
    assert p.vx < 0


def test_phasing_flies_through_a_wall() -> None:
    from src.materials import id_of

    rock = id_of("rock")
    world = World(400, 96, seed=1)
    for y in range(96):
        for x in range(60, 64):
            world.set_cell(x, y, rock)
    system = ProjectileSystem()
    system.spawn([shot("energiekugel", "phasenfeld")], 20, 48, 0.0)
    passed = False
    for _ in range(60):
        system.update(world, DT, (0.0, 0.0))
        if any(p.x > 70 for p in system.items):
            passed = True
    assert passed


def test_short_homing_turns_towards_a_near_creature() -> None:
    world = World(400, 200, seed=1)
    prey = creature(60, 60)
    system = ProjectileSystem()
    system.spawn([shot("energiekugel", "kurzsucher")], 40, 100, 0.0)
    for _ in range(8):
        system.update(world, DT, (0.0, 0.0), [prey])
    assert prey.hp < prey.max_hp or any(p.vy < 0 for p in system.items)


def test_chain_spell_leaps_on() -> None:
    assert build(shot("funke", "kettenzauber"), 0, 0, 0.0).chain == 1


def test_wet_and_charged_double_the_damage() -> None:
    world = World(200, 96, seed=1)
    for bonus, attr in (("nasskritisch", "wet"), ("schockkritisch", "charged")):
        plain, marked = creature(100, 44), creature(100, 44)
        setattr(marked, attr, 3.0)
        for target, mods in ((plain, ()), (marked, (bonus,))):
            system = ProjectileSystem()
            system.spawn([shot("nadel", *mods)], 40, 48, 0.0)
            step(system, world, 0.3, [target])
        assert (marked.max_hp - marked.hp) > 1.8 * (plain.max_hp - plain.hp) > 0


def test_bone_shards_burst_from_a_hit() -> None:
    world = World(400, 96, seed=1)
    target = creature(100, 44)
    system = ProjectileSystem()
    system.spawn([shot("nadel", "knochenschauer")], 40, 48, 0.0)
    for _ in range(20):
        system.update(world, DT, (0.0, 0.0), [target])
        if target.hp < target.max_hp:
            break
    shards = [p for p in system.items + system._pending if p.is_mini]
    assert len(shards) == 3


def test_afterburn_makes_fire_last_longer() -> None:
    world = World(200, 96, seed=1)
    target = creature(100, 44)
    system = ProjectileSystem()
    system.spawn([shot("nadel", "nachbrennen")], 40, 48, 0.0)
    step(system, world, 0.3, [target])
    assert target.burning > 4.0


def test_ember_pool_leaves_oil_and_fire() -> None:
    from src.materials import id_of

    oil, fire = id_of("oil"), id_of("fire")

    world = World(200, 96, seed=1)
    system = ProjectileSystem()
    system.spawn([shot("funke", "glutpfuetze")], 100, 48, 0.0)
    step(system, world, 1.2)
    cells = {world.get(x, y) for x in range(200) for y in range(96)}
    assert oil in cells or fire in cells


# ----------------------------------------------------------------- phase 4


def test_evaluate_start_wands_snapshot() -> None:
    from src.wand import PRESETS, evaluate_wand

    funken = evaluate_wand(PRESETS[0])
    assert funken.endless
    assert 30 < funken.dps < 90
    assert funken.flux_per_round == sum(CATALOG[k].mana for k in PRESETS[0].blocks)
    assert funken.casts_per_second > 2


def test_expensive_wand_is_not_endless_and_reports_empty_charges() -> None:
    from src.wand import evaluate_wand

    spec = WandSpec("t", ("glutlanze", "atombombe"), mana_max=500, mana_regen=20)
    stats = evaluate_wand(spec)
    assert not stats.endless
    assert "atombombe" in stats.empties


def test_evaluation_is_fast() -> None:
    import time

    from src.wand import _evaluate

    rng = random.Random(9)
    specs = [generate_wand(rng, level) for level in range(1, 7) for _ in range(5)]
    _evaluate(specs[0])  # warm up imports
    start = time.perf_counter()
    for spec in specs:
        _evaluate.__wrapped__(spec)
    assert (time.perf_counter() - start) / len(specs) < 0.005


def test_wand_rows_include_preview_and_compare() -> None:
    from src.hover import compare, wand_summary_de, wand_values

    weak = WandSpec("a", ("funke",), mana_max=100, mana_regen=40)
    strong = WandSpec("b", ("glutlanze",), mana_max=300, mana_regen=80)
    labels = [row[0] for row in wand_values(weak)]
    assert "Schaden/s" in labels and "Flux-Bilanz" in labels
    dps_weak = {r[0]: r[1] for r in wand_values(weak)}["Schaden/s"]
    dps_strong = {r[0]: r[1] for r in wand_values(strong)}["Schaden/s"]
    assert compare(dps_strong, dps_weak, True) == 1
    lines = wand_summary_de(WandSpec("c", ("funke",), always_cast=("abprall",)))
    assert lines[0].startswith("Immer wirkend: ")
    assert "Feuert endlos." in lines


# ----------------------------------------------------------------- phase 5


def _walk_out(run, side: int) -> None:
    from src.run import Controls

    _x, y = run.border_gates[side]
    x = 3 if side < 0 else run.world.width - 3 - run.player.width
    run.player.place(x, y - run.player.height)
    run.update(DT, Controls())


def test_multiverse_border_leads_into_the_same_universe_one_world_further() -> None:
    import pygame

    from src.run import Run

    run = Run(seed=14)
    run.start_multiverse_run()
    assert run.border_gates == {} or not run.can_cross_border  # the workshop has no edge
    run.menu_mode = "portal_select"
    run.handle_menu_input(pygame.K_RETURN)
    universe, slot, seed = run.universe_key, run.plan.slot, run.seed
    first_row = bytes(run.world.grid[: run.world.width * 40])
    _walk_out(run, 1)
    assert run.parallel == 1 and run.mirror
    assert run.universe_key == universe and run.plan.slot == slot and run.seed == seed
    assert not run.in_workshop
    assert bytes(run.world.grid[: run.world.width * 40]) != first_row  # another world
    assert not any(item.portal and item.item_key != "headquarters" for item in run.pickups)


def test_parallel_world_survives_save_and_load() -> None:
    from src.run import Run

    run = Run(28)
    _walk_out(run, -1)
    run.enter_sanctum()
    other = Run(29)
    other.restore(run.checkpoint)
    assert other.parallel == -1


def test_no_loot_farming_across_the_border() -> None:
    from src.run import Run, _is_loot, _is_shard

    run = Run(28)
    assert any(_is_loot(item) for item in run.pickups)
    _walk_out(run, 1)
    assert any(_is_loot(item) for item in run.pickups)  # a new world, new treasure ...
    assert not any(_is_shard(item) for item in run.pickups)  # ... but no memory shard
    _walk_out(run, -1)
    assert run.parallel == 0
    assert not any(_is_loot(item) for item in run.pickups)  # home was looted already
    _walk_out(run, 1)
    assert not any(_is_loot(item) for item in run.pickups)  # and so was the first world


def test_edge_chambers_lie_near_the_edges_and_away_from_the_start() -> None:
    from src.edge_chambers import FALLBACK_SHARE
    from src.parallel_worlds import BORDER_ZONE_WIDTH
    from src.run import EDGE_START_DISTANCE, Run

    for seed in (3, 28, 41):
        run = Run(seed)
        w = run.world.width
        assert 2 <= len(run.edge_chambers) <= 3
        assert any(c.kind == "raetsel" for c in run.edge_chambers)
        for c in run.edge_chambers:
            assert c.x0 > BORDER_ZONE_WIDTH and c.x1 < w - BORDER_ZONE_WIDTH
            assert c.x1 <= w * FALLBACK_SHARE + 40 or c.x0 >= w * (1 - FALLBACK_SHARE) - 40
            assert math.dist(c.centre, run.level.spawn) >= EDGE_START_DISTANCE
            inside = [
                p for p in run.pickups if c.x0 <= p.x < c.x1 and c.y0 - 4 <= p.y < c.y1
            ]
            assert inside  # every chamber holds something
        # the border tunnels stay open
        for side, (x, y) in run.border_gates.items():
            assert not run.world.rect_blocked(x - 4, y - 18, 8, 18), (seed, side)


def test_puzzle_opens_with_the_right_liquid_only() -> None:
    from src import materials as mat
    from src.edge_chambers import plate_touched
    from src.run import Controls, Run

    run = Run(28)
    puzzle = next(c for c in run.edge_chambers if c.kind == "raetsel")
    wrong = "oil" if puzzle.need == "water" else "water"
    x0, y, _width = puzzle.plate
    run.world.set_cell(x0 + 3, y, mat.id_of(wrong))
    assert not plate_touched(run.world, puzzle)
    run.world.set_cell(x0 + 4, y, mat.id_of(puzzle.need))
    run.update(DT, Controls())
    assert puzzle.opened
    assert run.world.get(*puzzle.centre) == mat.AIR
    shell = [
        run.world.get(x, puzzle.y0 - 1) for x in range(puzzle.x0, puzzle.x1)
    ]
    assert mat.BEDROCK not in shell


def test_edge_chambers_and_gates_survive_save_and_load() -> None:
    from src.run import Run

    run = Run(28)
    data = json.loads(json.dumps(run.save_state()))
    other = Run(29)
    other.restore(data)
    assert other.border_gates == run.border_gates
    assert [c.kind for c in other.edge_chambers] == [c.kind for c in run.edge_chambers]
    assert other.edge_chambers[0].plate == run.edge_chambers[0].plate


def test_damage_numbers_are_on_by_default_and_coloured_by_kind() -> None:
    from src.body import damage_kind
    from src.floaters import KIND_COLORS, FloatingNumbers
    from src.options import Options

    assert Options().damage_numbers is True
    assert damage_kind("Eigener Zauber im Takt: Funke") == "beat"
    assert damage_kind("Feuer (brennend)") == "fire"
    assert damage_kind("Explosion") == "explosion"
    assert set(KIND_COLORS) >= {"fire", "beat"}
    body = creature(10, 10)
    body.hurt(12, "Feuer (brennend)")
    numbers = FloatingNumbers()
    numbers.update([body], DT)
    assert numbers.items[0].kind == "fire"
    assert id(body) in numbers.bars  # its life bar shows ...
    for _ in range(round(2.1 / DT)):
        numbers.update([body], DT)
    assert not numbers.items and id(body) not in numbers.bars  # ... and fades again


def test_beat_casts_mark_their_projectiles() -> None:
    world = World(200, 96, seed=1)
    target = creature(100, 44)
    system = ProjectileSystem()
    system.spawn([shot("nadel")], 40, 48, 0.0, damage_factor=1.25)
    step(system, world, 0.3, [target])
    assert target.damage_kind == "beat"


def test_hover_tells_border_plate_and_weakness() -> None:
    from src.enemies import SPECIES, Creature
    from src.hover import describe_border, describe_creature

    assert "Parallelwelt Ost 1" in " ".join(describe_border(0, 1).lines)
    assert "Hauptwelt" in " ".join(describe_border(1, -1).lines)
    weak = next(s for s in SPECIES.values() if s.weak_material == "fire")
    info = describe_creature(Creature(weak, 10, 10, random.Random(1)))
    assert "Schwäche: Feuer" in info.lines
