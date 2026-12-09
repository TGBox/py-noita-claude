"""Regressions from the playtest of 2026-12-08."""

from __future__ import annotations

import random

import pytest


@pytest.fixture(autouse=True)
def _default_materials():
    yield
    from src import materials as mat
    from src.loot import set_excluded_blocks

    mat.activate(mat.DEFAULT_SET)
    set_excluded_blocks(())


def test_every_universe_sample_can_be_picked_up() -> None:
    from src.inventory import Inventory
    from src.universes.catalog_expansion import combined_universes

    keys = {k for u in combined_universes(True).values() for k in u.samples}
    assert keys
    for key in keys:
        assert Inventory().add_sample(key) == 1, key


def test_sample_on_the_ground_goes_into_the_bag() -> None:
    from src.loot import Pickup
    from src.run import Run

    run = Run(seed=4)
    item = Pickup(run.player.x, run.player.y, kind="sample", item_key="probe_zucker", amount=1)
    run.pickups.append(item)
    assert run._pick_up_new_kind(item)
    assert run.inventory.sample_count("probe_zucker") == 1


def test_klonita_does_not_bring_back_what_the_player_threw_away() -> None:
    from src.loot import Pickup
    from src.run import Run

    run = Run(seed=4)
    run.pickups.clear()
    px, py = run.player.x, run.player.y
    run.pickups.append(Pickup(px, py - 200, block="nadel", rejected=True))
    run.klonita.cooldowns["carry"] = 0.0
    assert run.klonita.helper_carry(run) is None


def test_dropped_spell_is_no_longer_offered() -> None:
    from src.inventory import SlotRef
    from src.loot import random_block
    from src.run import Run

    run = Run(seed=4)
    run.inventory.add_block("nadel")
    ref = SlotRef("bag", run.inventory.bag.index("nadel"))
    assert run.drop_block(ref)
    assert "nadel" in run.rejected_blocks
    assert run.pickups[-1].rejected
    rng = random.Random(1)
    assert all(random_block(rng) != "nadel" for _ in range(400))


def test_black_list_deletes_and_grey_list_bins() -> None:
    from src.run import Run

    run = Run(seed=4)
    run.inventory.add_block("nadel", 3)
    run.inventory.add_block("knochenbombe")
    run.spell_filter.set_state("knochenbombe", "schwarz")
    run.spell_filter.set_state("nadel", "grau")
    run.purge_blacklisted()
    assert "knochenbombe" not in run.inventory.bag
    assert "nadel" in run.inventory.bag
    run.trash_grey_listed()
    assert "nadel" not in run.inventory.bag


def test_empty_wands_moves_everything_into_the_bag() -> None:
    from src.run import Run

    run = Run(seed=4)
    run.in_sanctum = True  # wands may be rebuilt here
    before = sum(1 for w in run.inventory.wands for k in w.slots if k)
    assert before > 0
    run.empty_all_wands()
    assert all(k is None for w in run.inventory.wands for k in w.slots)
    in_bag = sum(max(1, c) for k, c in zip(run.inventory.bag, run.inventory.counts) if k)
    assert in_bag == before


def test_spell_filter_survives_a_save(tmp_path) -> None:
    from src import spell_filter as store

    spell_filter = store.SpellFilter()
    spell_filter.cycle("knochenbombe")
    spell_filter.cycle("nadel")
    spell_filter.cycle("nadel")
    path = tmp_path / "filter.json"
    assert store.save(spell_filter, path)
    loaded = store.load(path)
    assert loaded.state("knochenbombe") == "grau"
    assert loaded.state("nadel") == "schwarz"


def test_rock_pays_no_gold() -> None:
    from src.materials import MAT_ID
    from src.world import World

    world = World(64, 64)
    world.fill_rect(10, 10, 40, 40, MAT_ID["rock"])
    world.dig(25, 25, 8, force=True)
    assert world.take_destroyed_gold_vein_cells() == 0


def test_key_hints_become_pad_icons() -> None:
    from src import ui

    hint = ui.pad_hints("Pfeiltasten: wählen  |  [Enter]: Modul bauen  |  [Esc]: Zurück", "x")
    assert hint == "⟦dpad⟧: wählen  |  ⟦a⟧: Modul bauen  |  ⟦b⟧: Zurück"
    assert ui.pad_hints("[E] Fabrikator benutzen", "y") == "⟦y⟧ Fabrikator benutzen"


def test_empress_bargain_starts_on_no() -> None:
    import pygame

    from src.run import Run

    run = Run(seed=4)
    run.menu_mode, run.menu_index = "empress_bargain", 1
    run.handle_menu_input(pygame.K_RETURN)
    assert run.outcome != "bad_ending"


def test_holding_down_in_a_menu_scrolls_fast_after_a_pause(monkeypatch, tmp_path) -> None:
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    import pygame

    from src.gamepad import PadState
    from src.main import MENU_REPEAT_DELAY, Game

    game = Game()
    game.state, game.menu_index = "options", 0
    held = {pygame.K_DOWN}

    class Keys:
        def __getitem__(self, key: int) -> bool:
            return key in held

    monkeypatch.setattr(pygame.key, "get_pressed", lambda: Keys())
    pad = PadState()
    game._menu_repeat(pad, 0.016)  # the press itself steps via its KEYDOWN event
    game._menu_repeat(pad, MENU_REPEAT_DELAY * 0.8)
    assert game.menu_index == 0  # the short pause ("bounce")
    game._menu_repeat(pad, MENU_REPEAT_DELAY * 0.5)
    assert game.menu_index >= 2  # then it runs on quickly
    held.clear()
    index = game.menu_index
    game._menu_repeat(pad, 1.0)
    assert game.menu_index == index


# ------------------------------------------------------------- second playtest


def test_urauge_sits_in_a_sealed_chamber_on_the_islands() -> None:
    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES
    from src.worldgen import secret_intact

    run = Run(seed=10)
    run.start_multiverse_run()
    run.enter_universe(ALL_UNIVERSES["glibbria"])
    if run.level.secret is not None:
        assert secret_intact(run.world, run.level.secret)


def test_every_creature_has_a_sprite() -> None:
    from src.enemies import SPECIES
    from src.rendering import CREATURE_SPRITES, _has_sheets
    from src.sprite_render import SheetCache

    cache = SheetCache()

    class Probe:
        def __init__(self, spec) -> None:
            self.spec = spec

    legacy = {"magenwurm", "herz", "brutmutter", "knochenfresser", "atem"}
    used = {"ratsmitglied", "glibberkuh"}  # spawned in the headquarters and by a quest
    for key in used:
        assert _has_sheets(cache, Probe(SPECIES[key])) or key in CREATURE_SPRITES or key in legacy


def test_final_boss_grows_with_a_strong_player() -> None:
    from src.bosses import scaling
    from src.run import Run

    run = Run(seed=4)
    run.enemies.creatures.clear()
    boss = run.enemies.spawn("ober_cloita", 100, 100)
    boss.max_hp = boss.hp = 6000.0
    scaling.mark(boss)
    boss.hp -= 1500.0  # a strong player: a quarter of her health in the first moments
    for _ in range(int(scaling.MEASURE_TIME / 0.5) + 2):
        scaling.update(run, 0.5)
    assert boss.max_hp > 6000.0
    assert abs(boss.hp / boss.max_hp - 0.75) < 0.01  # her phases stay where they were


def test_middle_click_puts_a_spell_on_the_black_list() -> None:
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    from src.editor import WandEditor
    from src.inventory import SlotRef
    from src.run import Run

    run = Run(seed=4)
    run.inventory.add_block("nadel")
    ref = SlotRef("bag", run.inventory.bag.index("nadel"))
    editor = WandEditor()
    saved = []
    import src.editor as editor_module

    original = editor_module.spell_filter_store.save
    editor_module.spell_filter_store.save = lambda f, path=None: saved.append(f) or True
    try:
        editor._cycle_list(run, ("slot", ref))
        assert run.spell_filter.state("nadel") == "grau"
        editor._cycle_list(run, ("slot", ref))
    finally:
        editor_module.spell_filter_store.save = original
    assert run.spell_filter.state("nadel") == "schwarz"
    assert "nadel" not in run.inventory.bag
    assert saved
