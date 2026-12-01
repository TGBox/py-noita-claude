"""Phase X spec tests (X01-X12): Noita-Zauber – Atombomben, griechische Protokolle, Fundraten.

Read-only for the card run: implement the cards, never edit this file.
"""

from __future__ import annotations

import inspect
import math
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

pygame.init()

DT = 1 / 60


def _wand(*blocks: str, **stats: float):
    from src.wand import Wand, WandSpec

    defaults: dict[str, float] = {
        "mana_max": 5000.0, "mana_regen": 0.0, "cast_delay": 0.0, "recharge": 0.0,
    }  # fmt: skip
    defaults.update(stats)
    return Wand(WandSpec("Test", blocks, **defaults))


def _again(wand) -> None:
    wand.cooldown = wand.recharge_left = 0.0


def _forms(shots) -> list[str]:
    return [shot.form.key for shot in shots]


# ---------------------------------------------------------------------------
# X01 — World.explode kann einen Ring sprengen
# ---------------------------------------------------------------------------
def test_x01_explode_ring() -> None:
    from src import materials as mat
    from src.world import World

    params = inspect.signature(World.explode).parameters
    assert params["inner"].default == 0
    assert params["final"].default is True

    dirt = mat.MAT_ID["dirt"]
    world = World(120, 120, seed=1)
    for y in range(2, 118):
        for x in range(2, 118):
            world.set_cell(x, y, dirt)
    destroyed = world.explode(60, 60, 30, inner=15, final=False)
    assert destroyed > 0
    grid, width = world.grid, world.width
    inside = [(x, y) for y in range(120) for x in range(120) if math.hypot(x - 60, y - 60) < 14]
    ring = [(x, y) for y in range(120) for x in range(120) if 18 <= math.hypot(x - 60, y - 60) <= 26]
    assert all(grid[y * width + x] == dirt for x, y in inside)
    assert sum(grid[y * width + x] == dirt for x, y in ring) / len(ring) < 0.3


# ---------------------------------------------------------------------------
# X02 — Große Explosionen breiten sich über mehrere Bilder aus
# ---------------------------------------------------------------------------
def test_x02_big_blasts_spread_over_frames() -> None:
    from src import materials as mat
    from src import projectiles
    from src.projectiles import ProjectileSystem
    from src.spells import CATALOG
    from src.wand import Shot
    from src.world import World

    assert projectiles.BIG_BLAST == 40
    assert projectiles.RING_STEP == 14
    world = World(300, 220, seed=1)
    rock = mat.MAT_ID["rock"]
    for y in range(150, 218):
        for x in range(2, 298):
            world.set_cell(x, y, rock)
    system = ProjectileSystem()
    system.spawn([Shot(CATALOG["atombombe"], (), [])], 150, 130, math.pi / 2)
    ended_at = blast_at = None
    blast = None
    for frame in range(240):
        blasts = system.update(world, DT, (0.0, 0.0))
        if ended_at is None and system.pending_blasts:
            ended_at = frame
            assert blasts == []  # nothing goes off in the frame the bomb lands
        if blasts:
            blast_at, blast = frame, blasts[0]
            break
    assert ended_at is not None and blast_at is not None
    assert blast_at - ended_at >= 2
    assert blast.radius == CATALOG["atombombe"].blast
    assert system.pending_blasts == []
    system.pending_blasts.append([10, 10, 60, 0])
    system.clear()
    assert system.pending_blasts == []


def test_x02_small_blasts_stay_instant() -> None:
    from src import materials as mat
    from src.projectiles import ProjectileSystem
    from src.spells import CATALOG
    from src.wand import Shot
    from src.world import World

    world = World(160, 96, seed=1)
    for y in range(2, 94):
        for x in range(120, 158):
            world.set_cell(x, y, mat.MAT_ID["rock"])
    system = ProjectileSystem()
    system.spawn([Shot(CATALOG["funke"], (), [])], 40, 48, 0.0)
    total = 0
    for _ in range(30):
        total += len(system.update(world, DT, (0.0, 0.0)))
        assert system.pending_blasts == []
    assert total == 1


# ---------------------------------------------------------------------------
# X03 — Atombombe wie in Noita
# ---------------------------------------------------------------------------
def test_x03_atombombe_like_noita() -> None:
    from src.spells import CATALOG

    bomb = CATALOG["atombombe"]
    assert bomb.blast == 110
    assert bomb.damage == 150
    assert bomb.default_material == "fire" and bomb.splash == 12
    assert bomb.uses == 1 and bomb.mana == 200
    assert bomb.rarity_tier == 3
    assert "Lauf" in bomb.description_de


# ---------------------------------------------------------------------------
# X04 — Giga-Atombombe
# ---------------------------------------------------------------------------
def test_x04_giga_atombombe() -> None:
    from src.spells import CATALOG, TIER3_BLOCKS, blocks_of_tier

    giga = CATALOG["giga_atombombe"]
    assert giga.name_de == "Giga-Atombombe (L1)"
    assert giga.blast == 170 and giga.uses == 1 and giga.mana == 400
    assert giga.damage == 300 and giga.default_material == "fire"
    assert giga.blast > CATALOG["atombombe"].blast
    assert "giga_atombombe" in TIER3_BLOCKS and "giga_atombombe" in blocks_of_tier(3)
    assert giga.retired is False


# ---------------------------------------------------------------------------
# X05 — Bildschirmblitz und starkes Wackeln
# ---------------------------------------------------------------------------
def test_x05_flash_and_shake(monkeypatch) -> None:
    from src import main as game_main
    from src.projectiles import Blast

    monkeypatch.setattr(game_main.records, "delete_run", lambda *a, **k: None)
    monkeypatch.setattr(game_main.records, "save_run", lambda *a, **k: None)
    assert game_main.BIG_FLASH_RADIUS == 60
    game = game_main.Game()
    game._start_run()
    game.options.shake = True
    assert game.flash == 0.0
    game.shake = 0.0
    game._on_blast(Blast(10, 10, 10))
    assert game.flash == 0.0 and game.shake <= 6.0
    game.shake = 0.0
    game._on_blast(Blast(10, 10, 110))
    assert game.flash >= 0.9
    assert game.shake > 6.0
    before = game.flash
    game.update(0.25)
    assert game.flash < before
    game.draw()  # the white flash is drawn without errors


# ---------------------------------------------------------------------------
# X06 — Alpha und Gamma kopieren auch Aufsätze; leere Protokolle ziehen weiter
# ---------------------------------------------------------------------------
def test_x06_alpha_gamma_copy_modifiers() -> None:
    # a protocol with nothing to copy does not swallow the cast: the wand draws on
    assert _forms(_wand("proto_zeta", "funke").cast()) == ["funke"]  # no second wand
    assert _forms(_wand("proto_tau", "beschleunigung", "beschleunigung", "funke").cast()) == [
        "funke"
    ]

    alpha = _wand("beschleunigung", "proto_alpha", "funke").cast()
    assert _forms(alpha) == ["funke"]
    assert [m.key for m in alpha[0].modifiers] == ["beschleunigung", "beschleunigung"]

    gamma = _wand("proto_gamma", "funke", "beschleunigung").cast()
    assert _forms(gamma) == ["funke"]
    assert [m.key for m in gamma[0].modifiers] == ["beschleunigung"]

    still = _wand("atombombe", "proto_alpha")  # copying a form works as before
    still.charges[0] = 0
    still.index = 1
    assert _forms(still.cast()) == ["atombombe"]


# ---------------------------------------------------------------------------
# X07 — Omega beendet die Runde nicht
# ---------------------------------------------------------------------------
def test_x07_omega_keeps_drawing() -> None:
    wand = _wand("proto_omega", "funke", "nadel")
    assert _forms(wand.cast()) == ["funke", "nadel"]
    _again(wand)
    assert _forms(wand.cast()) == ["funke"]
    _again(wand)
    assert _forms(wand.cast()) == ["nadel"]


# ---------------------------------------------------------------------------
# X08 — Seltene Module tiefer häufiger
# ---------------------------------------------------------------------------
def test_x08_rare_blocks_more_often_deeper(monkeypatch) -> None:
    from src import loot
    from src.spells import CATALOG

    assert loot.RARE_DEPTH_BONUS == 0.6
    assert inspect.signature(loot.random_block).parameters["level"].default == 1

    def share(level: int) -> float:
        rng = random.Random(10)
        keys = [loot.random_block(rng, level=level) for _ in range(4000)]
        return sum(CATALOG[k].rarity_tier == 3 for k in keys) / len(keys)

    assert share(6) >= 2.0 * share(1)

    rng = random.Random(8)
    for level in (1, 4, 8):
        for _ in range(40):
            spec = loot.generate_wand(rng, level)
            assert spec.mana_max >= sum(CATALOG[k].mana for k in spec.blocks)

    seen: list[int] = []
    real = loot.random_block

    def spy(rng, category=None, favoured=(), level=1):
        seen.append(level)
        return real(rng, category, favoured, level=level)

    monkeypatch.setattr(loot, "random_block", spy)
    loot.generate_wand(random.Random(3), 5)
    assert seen and all(level == 5 for level in seen)


# ---------------------------------------------------------------------------
# X09 — Laden, Schatzkammer und Beute geben die Tiefe weiter
# ---------------------------------------------------------------------------
def test_x09_run_passes_depth_level(monkeypatch) -> None:
    import src.run as run_module

    calls: list[dict] = []

    def spy(rng, *args, **kwargs):
        calls.append(kwargs)
        return "funke"

    monkeypatch.setattr(run_module, "random_block", spy)
    run = run_module.Run(seed=1)
    calls.clear()  # the start depth already filled its vault
    run.depth_index = 3
    run.enter_sanctum()
    assert calls and all(c.get("level") == 5 for c in calls)

    calls.clear()
    vault_run = run_module.Run(seed=2)
    assert vault_run.level.vault is not None
    calls.clear()
    vault_run._fill_vault(2)
    assert calls and all(c.get("level") == 5 for c in calls)


# ---------------------------------------------------------------------------
# X10 — Händler bieten ab Stufe 2 ein seltenes Modul an
# ---------------------------------------------------------------------------
def test_x10_traders_offer_a_rare_block() -> None:
    from src.spells import CATALOG
    from src.traders import TRADERS, generate_offers

    for key in ("npc_ameisenhehler", "npc_dj"):
        for seed in range(20):
            offers = generate_offers(TRADERS[key], 2, random.Random(seed))
            tiers = [CATALOG[o.key].rarity_tier for o in offers if o.kind == "block"]
            assert 3 in tiers, (key, seed)
            if key == "npc_dj":
                assert all(CATALOG[o.key].category.name == "FORM" for o in offers)

# ---------------------------------------------------------------------------
# X11 — Protokolle Phi und Sigma, Protokolle häufiger
# ---------------------------------------------------------------------------
def test_x11_phi_sigma_blocks_and_rarity() -> None:
    from src.spells import CATALOG
    from src.weapon_parts_expansion import EXPANSION_BLOCK_KEYS

    assert "proto_phi" in EXPANSION_BLOCK_KEYS and "proto_sigma" in EXPANSION_BLOCK_KEYS
    assert len(EXPANSION_BLOCK_KEYS) == 21
    assert CATALOG["proto_phi"].copy_protocol == "phi"
    assert CATALOG["proto_sigma"].copy_protocol == "sigma"
    assert CATALOG["proto_phi"].name_de == "Protokoll Phi"
    assert CATALOG["proto_sigma"].name_de == "Protokoll Sigma"
    for key in EXPANSION_BLOCK_KEYS:
        if key.startswith("proto_"):
            assert CATALOG[key].rarity >= 0.25, key
            assert CATALOG[key].rarity_tier == 3


# ---------------------------------------------------------------------------
# X12 — Phi kopiert alle Geschosse, Sigma alle stehenden
# ---------------------------------------------------------------------------
def test_x12_phi_and_sigma_copy() -> None:
    from src.spells import CATALOG
    from src.wand import is_static_form

    assert is_static_form(CATALOG["todeskreuz"]) and is_static_form(CATALOG["sporenmine"])
    assert not is_static_form(CATALOG["funke"]) and not is_static_form(CATALOG["proto_phi"])

    phi = _wand("proto_phi", "funke", "nadel", "atombombe")
    assert _forms(phi.cast()) == ["funke", "nadel", "atombombe"]
    assert phi.charges[3] == 1  # copies use no charges

    assert _forms(_wand("proto_sigma", "funke").cast()) == ["funke"]  # nothing static
    sigma = _wand("proto_sigma", "funke", "todeskreuz", "sporenmine")
    assert _forms(sigma.cast()) == ["todeskreuz", "sporenmine"]

    boosted = _wand("beschleunigung", "proto_phi", "funke").cast()
    assert _forms(boosted) == ["funke"]
    assert [m.key for m in boosted[0].modifiers] == ["beschleunigung"]

