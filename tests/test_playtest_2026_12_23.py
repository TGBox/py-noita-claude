"""Playtest 2026-12-23: way past the pedestals, quiet arrival (Aktenhalde)."""

from __future__ import annotations


def test_shop_pedestals_do_not_stop_the_way_right() -> None:
    """Playtest 2026-12-23: the pedestals were one cell higher than a step. Walking right
    from the start must reach the portal without a single jump."""
    from src.run import Controls, Run
    from src.workshop import STATIONS

    run = Run(seed=3)
    run.start_multiverse_run()
    if not run.in_workshop:
        run.enter_workshop()
    slowest = 1e9
    for frame in range(60 * 9):
        before = run.player.x
        run.update(1 / 60, Controls(move=1))
        if frame % 60 == 59:
            slowest = min(slowest, run.player.x - before)
        if run.player.x >= STATIONS["ws_portal"].rect[0]:
            break
    assert run.player.x >= STATIONS["ws_portal"].rect[0], run.player.x


def _hostile_near(run, radius: float) -> list[tuple[str, int]]:
    import math

    here = run.player.center
    keep = (run.universe.mid_boss, "kirchenkrake")
    near = []
    for c in run.enemies.creatures:
        if c.spec.prop or c.spec.boss or c.giver or c.spec.key in keep:
            continue
        if getattr(c, "echo", False):
            continue
        sealed = run.level.vault and math.dist(c.center, run.level.vault) < 30
        if not sealed and math.dist(c.center, here) < radius:
            near.append((c.spec.key, round(math.dist(c.center, here))))
    return near


def test_nobody_waits_beside_the_start_or_a_border_arrival() -> None:
    """Playtest 2026-12-23 (Aktenhalde): the treasure vault with its strengthened guardian
    was moved right under the start, and the border tunnels opened it."""
    import math

    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES
    from src.worldgen import VAULT_RY, VAULT_SHELL

    for key, seed in (("aktenhalde", 1), ("aktenhalde", 2), ("aktenhalde", 22), ("fleischwelt", 24)):
        run = Run(seed=seed)
        run.start_multiverse_run()
        run.enter_universe(ALL_UNIVERSES[key], boss_slot=True)
        vault = run.level.vault
        if vault:
            assert math.dist(vault, run.level.spawn) >= 200, (key, seed)
        assert not _hostile_near(run, 150), (key, seed)
        for direction in (1, -1):
            run.enter_parallel(direction)
            vault = run.level.vault
            for side, (_x, y) in run.border_gates.items():
                if vault and (side < 0) == (vault[0] < run.world.width // 2):
                    assert not -VAULT_RY - VAULT_SHELL <= y - vault[1] <= VAULT_RY + VAULT_SHELL
            assert not _hostile_near(run, 169), (key, seed, direction)


def test_quest_giver_keeps_the_quest_after_loading() -> None:
    """A saved game forgot who the giver was: a normal Stempler, the quest was lost."""
    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES

    run = Run(seed=3)
    run.start_multiverse_run()
    run.enter_universe(ALL_UNIVERSES["aktenhalde"])
    other = Run(seed=4)
    other.restore(run.save_state())
    givers = [c for c in other.enemies.creatures if c.giver]
    assert [c.species for c in givers] == ["stempler"] and givers[0].stance == "passive"
    other.player.place(int(givers[0].x), int(givers[0].y))
    assert other.try_interact_creature() and other.quest.accepted


def test_quest_giver_wears_a_sign() -> None:
    from src.main import QUEST_READY, QUEST_WAITING, Game
    from src.universes.catalog import ALL_UNIVERSES

    game = Game()
    run = game.run
    run.start_multiverse_run()
    run.enter_universe(ALL_UNIVERSES["aktenhalde"])
    giver = next(c for c in run.enemies.creatures if c.giver)

    def colors() -> set[tuple[int, int, int]]:
        game.canvas.fill((0, 0, 0))
        game._draw_quest_marker(int(giver.x) - 60, int(giver.y) - 60)
        w, h = game.canvas.get_size()
        return {tuple(game.canvas.get_at((x, y)))[:3] for x in range(min(w, 120)) for y in range(min(h, 80))}

    assert QUEST_READY in colors()
    run.quest.accept(run)
    assert QUEST_WAITING in colors() and QUEST_READY not in colors()
    run.quest.progress = run.quest.spec.goal
    assert QUEST_READY in colors()
    run.quest.reward_paid = True
    assert colors() == {(0, 0, 0)}


def test_aktenhalde_doors_burn_and_every_part_of_the_cellar_has_ink() -> None:
    from src import materials as mat
    from src.run import Run
    from src.universes.catalog import ALL_UNIVERSES

    for seed in (20, 26, 100, 133):
        run = Run(seed=seed)
        run.start_multiverse_run()
        run.enter_universe(ALL_UNIVERSES["aktenhalde"])
        w = run.world
        ink, paper = mat.MAT_ID["tinte"], mat.MAT_ID["papier"]
        third = w.width // 3
        for x0 in (0, third, 2 * third):
            cells = sum(
                w.get(x, y) == ink for x in range(x0, x0 + third) for y in range(w.height // 3, w.height)
            )
            assert cells >= 500, (seed, x0, cells)
        for item in (p for p in run.pickups if p.kind == "gold"):
            x, y = int(item.x) + 3, int(item.y)
            ring = [w.get(xx, yy) for xx in range(x - 12, x + 12) for yy in range(y - 12, y + 6)]
            assert paper in ring, (seed, x, y)
