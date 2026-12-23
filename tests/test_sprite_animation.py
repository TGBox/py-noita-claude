"""Creatures and Cloita really play their animations (found 2026-12-22: the game built a
fresh animator for every drawn frame, so nothing ever showed more than one idle frame)."""

from __future__ import annotations

import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from src.enemies import SPECIES, Creature, begin_attack
from src.player import Player
from src.rendering import creature_animator, player_anim
from src.sprite_render import ASSET_ROOT
from src.sprites import load_sheet_meta


def _creature(key: str, category: str):
    meta = load_sheet_meta(ASSET_ROOT / category / f"{key}.json")
    return Creature(SPECIES[key], 100, 100, random.Random(1)), meta


def test_walk_and_idle_loop_with_the_creatures_age() -> None:
    wolf, meta = _creature("aktenwolf", "bosse")
    for speed, state in ((0.0, "idle"), (60.0, "walk")):
        wolf.vx = speed
        seen = set()
        for step in range(120):
            wolf.age = step / 60
            anim = creature_animator(wolf, meta)
            assert anim.state == state
            seen.add(anim.frame_index)
        assert seen == set(range(meta.anims[state].frames))


def test_windup_runs_once_and_ends_on_its_strongest_pose() -> None:
    general, meta = _creature("harzgeneral", "bosse")
    begin_attack(general, (200.0, 100.0))
    total = general.state_timer
    order = []
    for step in range(20):
        general.state_timer = total * (1 - step / 20)
        anim = creature_animator(general, meta)
        assert anim.state == "windup"
        order.append(anim.frame_index)
    assert order == sorted(order) and order[0] == 0
    assert order[-1] == meta.anims["windup"].frames - 1
    general.state, general.state_timer = "recover", general.spec.recover_time
    assert creature_animator(general, meta).state == "attack"


def test_a_bite_shows_the_attack_pose_for_a_moment() -> None:
    wolf, meta = _creature("aktenwolf", "bosse")
    wolf.attack_cooldown = wolf.spec.melee_cooldown
    assert creature_animator(wolf, meta).state == "attack"
    wolf.attack_cooldown = 0.1
    assert creature_animator(wolf, meta).state == "idle"


def test_player_animation_follows_her_movement() -> None:
    player = Player(10, 10)
    player.on_ground, player.vx, player.vy = True, 0.0, 0.0
    assert player_anim(player) == "idle"
    player.vx = 40.0
    assert player_anim(player) == "walk"
    player.on_ground, player.vy = False, -50.0
    assert player_anim(player) == "jump"
    player.vy = 80.0
    assert player_anim(player) == "fall"


def test_large_figures_are_centred_on_their_body() -> None:
    """The game mirrors whole frames: the anchor must be the middle of the frame."""
    from tools.sprites_large import BOSSES, GIANTS
    from tools.sprites_office import AGENTS
    from tools.sprites_people import COMPANION, EVIL, TRADERS
    from tools.sprites_rulers import RULERS

    people = {**EVIL, **AGENTS, **TRADERS, **COMPANION}
    fighters = {**BOSSES, **GIANTS, **RULERS, **EVIL, **AGENTS}
    for category, figures in (
        ("bosse", {**BOSSES, **RULERS}), ("kreaturen", GIANTS), ("charaktere", people),
    ):  # fmt: skip
        for key in figures:
            meta = load_sheet_meta(ASSET_ROOT / category / f"{key}.json")
            assert meta.anchor[0] * 2 == meta.frame_size[0], key
            if key in fighters:
                assert {"idle", "walk", "windup", "attack", "hurt"} <= set(meta.anims), key


def test_every_boss_is_drawn_exactly_once() -> None:
    """Each boss used to be drawn two or three times, shifted over itself."""
    from src.procbody import RIG_LAYOUTS

    for key, layout in RIG_LAYOUTS.items():
        names = [part.sheet_name for part in layout.parts]
        assert len(names) == len(set(names)), key


def test_klonita_is_as_tall_as_cloita() -> None:
    from src.sprite_render import SheetCache

    heights = []
    for key in ("klonita", "spielerin"):
        sheet, meta = SheetCache().get("charaktere", key)
        heights.append(sheet.subsurface((0, 0, *meta.frame_size)).get_bounding_rect().height)
    assert abs(heights[0] - heights[1]) <= 3, heights
