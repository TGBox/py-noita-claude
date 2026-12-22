"""Regressions from the playtest of 2026-12-09."""

import random

import src.materials as mat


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


def test_charge_label_shows_endless_spells_and_real_nuke_charges() -> None:
    from src.hud import charge_label
    from src.spells import CATALOG

    assert charge_label(CATALOG["funke"], 0, True) is None
    assert charge_label(CATALOG["schwarzes_loch"], 2, False) == "2"
    assert charge_label(CATALOG["schwarzes_loch"], 2, True) == "∞"
    assert charge_label(CATALOG["atombombe"], 0, True) == "0"


def test_kruemelreich_is_horizontal_with_a_low_kitchen_and_reachable_anchor() -> None:
    """The kitchen is a low strip broken up by furniture, the colony lies below it, and the
    anchor point stays reachable (playtest 2026-12-09: one open hall, one bomb, done)."""
    from src.materials import BLOCKS_BODY
    from src.native import byte_view, reachable
    from src.player import PLAYER_HEIGHT, PLAYER_WIDTH
    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES
    from src.universes.features import KITCHEN_HIGH

    blocking = [int(b) for b in BLOCKS_BODY]
    box = (PLAYER_WIDTH + 2, PLAYER_HEIGHT + 2)
    for seed in (1, 2, 3, 4, 5):
        run = Run(seed=seed)
        run.start_multiverse_run()
        run.enter_universe(ALL_UNIVERSES["kruemelreich"])
        w, level = run.world, run.level
        assert w.width > w.height
        floor = int(w.height * 0.42)
        longest = 0
        for y in range(floor - KITCHEN_HIGH + 2, floor - 2):
            span = 0
            for x in range(w.width):
                span = span + 1 if w.get(x, y) == mat.AIR else 0
                longest = max(longest, span)
        assert longest <= w.width * 0.45, (seed, longest)
        assert level.spawn[1] < floor < level.exit[1]  # start in the kitchen, anchor below
        goal = (level.exit[0] - PLAYER_WIDTH // 2, level.exit[1] - PLAYER_HEIGHT // 2)
        start = (level.spawn[0] - 1, level.spawn[1] - 2)
        found, _ = reachable(byte_view(w.grid), w.width, w.height, blocking, box, start, goal)
        assert found, seed


def test_aktenhalde_has_three_storeys_with_blocked_views_and_an_open_way() -> None:
    """Registratur, office and cellar lie on top of each other, no storey can be bombed
    from end to end, and start, arena and anchor point are connected."""
    from src.materials import BLOCKS_BODY
    from src.native import byte_view, reachable
    from src.player import PLAYER_HEIGHT, PLAYER_WIDTH
    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES
    from src.universes.features import OFFICE_HIGH, REGISTRY_HIGH

    blocking = [int(b) for b in BLOCKS_BODY]
    box = (PLAYER_WIDTH + 2, PLAYER_HEIGHT + 2)
    for seed, boss_slot in ((1, False), (2, False), (3, True), (4, False), (5, True)):
        run = Run(seed=seed)
        run.start_multiverse_run()
        run.enter_universe(ALL_UNIVERSES["aktenhalde"], boss_slot=boss_slot)
        w, level = run.world, run.level
        registry = level.spawn[1] + PLAYER_HEIGHT
        x0, y0, x1, office = level.mid_boss_arena
        assert registry < y0 and office < level.exit[1], "start, arena, anchor: top to bottom"
        for top, floor in ((registry - REGISTRY_HIGH, registry), (office - OFFICE_HIGH, office)):
            # a glance along the storey at eye level and below the ceiling ends at a shelf
            for y in (floor - 14, floor - 30, top + 30):
                span = longest = 0
                for x in range(w.width):
                    span = span + 1 if w.get(x, y) == mat.AIR else 0
                    longest = max(longest, span)
                assert longest <= w.width * 0.45, (seed, y, longest)
        start = (level.spawn[0] - 1, level.spawn[1] - 2)
        for x, y in (level.exit, ((x0 + x1) // 2, (y0 + office) // 2)):
            goal = (x - PLAYER_WIDTH // 2, y - PLAYER_HEIGHT // 2)
            found, _ = reachable(
                byte_view(w.grid), w.width, w.height, blocking, box, start, goal
            )
            assert found, (seed, x, y)
        keys = {p.kind for p in run.pickups}
        assert "sample" in keys and "gold" in keys
        run.enter_workshop()


def test_other_universes_have_broken_views_and_an_open_way() -> None:
    """Sporenklub, Fleischwelt, Abtei and Glibbria after the rework: start left, anchor point
    right, everything connected, and no look (or bomb) from one end of a built storey to the
    other."""
    from src.materials import BLOCKS_BODY
    from src.native import byte_view, reachable
    from src.player import PLAYER_HEIGHT, PLAYER_WIDTH
    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES
    from src.universes.features import CLOISTER_HIGH, CLUB_HIGH

    box = (PLAYER_WIDTH + 2, PLAYER_HEIGHT + 2)
    for key in ("sporenklub", "fleischwelt", "abtei", "glibbria"):
        for seed, boss_slot in ((1, False), (2, True), (3, False)):
            run = Run(seed=seed)
            run.start_multiverse_run()
            run.enter_universe(ALL_UNIVERSES[key], boss_slot=boss_slot)
            w, level = run.world, run.level
            blocking = [int(b) for b in BLOCKS_BODY]
            assert level.spawn[0] < w.width * 0.2 and level.exit[0] > w.width * 0.7, key
            x0, y0, x1, y1 = level.mid_boss_arena
            start = (level.spawn[0] - 1, level.spawn[1] - 2)
            for x, y in (level.exit, ((x0 + x1) // 2, (y0 + y1) // 2)):
                goal = (x - PLAYER_WIDTH // 2, y - PLAYER_HEIGHT // 2)
                found, _ = reachable(
                    byte_view(w.grid), w.width, w.height, blocking, box, start, goal
                )
                assert found, (key, seed, x, y)
            strip = None
            if key == "abtei":
                floor = level.spawn[1] + PLAYER_HEIGHT
                strip = (floor - CLOISTER_HIGH, floor)
            elif key == "sporenklub":
                strip = (y1 + 14 - CLUB_HIGH, y1 + 14)
            if strip:
                for y in (strip[1] - 14, strip[1] - 30, strip[0] + 30):
                    span = longest = 0
                    for x in range(w.width):
                        span = span + 1 if w.get(x, y) == mat.AIR else 0
                        longest = max(longest, span)
                    assert longest <= w.width * 0.5, (key, seed, y, longest)
            run.enter_workshop()


def test_quest_giver_stands_on_ground_not_in_a_pit() -> None:
    """The path check aimed at the floor point itself and dug a pit under every giver."""
    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES

    for seed in (1, 2, 3):
        run = Run(seed=seed)
        run.start_multiverse_run()
        run.enter_universe(ALL_UNIVERSES["kruemelreich"])
        x, y = run.level.quest_giver
        assert run.world.rect_blocked(x, y + 1, 1, 1), seed
        run.enter_workshop()


def test_workshop_is_a_shop_with_a_visible_bonus_and_few_side_stations() -> None:
    """Like Noita's Holy Mountain: wares on pedestals, three bonuses to choose from, the
    portal; besides that only archive and fabricator (playtest 2026-12-09)."""
    from src.run import Run
    from src.workshop import SPELL_PEDESTALS, STATIONS, WAND_PEDESTALS

    side = set(STATIONS) - {"ws_portal", "ws_liege"}
    assert side == {"ws_archiv", "ws_fabrikator"}
    run = Run(seed=3)
    run.start_multiverse_run()
    if not run.in_workshop:
        run.enter_workshop()
    spells = [p for p in run.pickups if p.block is not None and p.price]
    wands = [p for p in run.pickups if p.wand is not None and p.price]
    bonuses = [p for p in run.pickups if p.perk is not None]
    assert len(spells) == len(SPELL_PEDESTALS) and len(wands) == len(WAND_PEDESTALS)
    assert len(bonuses) == 3 and all(p.seen for p in bonuses)
