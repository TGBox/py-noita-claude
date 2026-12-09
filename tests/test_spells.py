import unittest

from src.spells import BLOCKS, CATALOG, Category, Trigger
from src.wand import MULTICAST_SPREAD, PRESETS, Wand, WandSpec


def wand(*blocks: str, **stats: float) -> Wand:
    return Wand(WandSpec("Test", blocks, **stats))


def names(shots: list) -> list[str]:
    return [shot.form.key for shot in shots]


class TestCatalog(unittest.TestCase):
    def test_every_category_has_blocks(self) -> None:
        for category in Category:
            self.assertGreaterEqual(sum(b.category is category for b in BLOCKS), 4, category)

    def test_forms_fly(self) -> None:
        for block in BLOCKS:
            if block.category is Category.FORM and not block.convert:
                self.assertGreater(block.speed, 0, block.key)
                self.assertGreater(block.lifetime, 0, block.key)

    def test_category_fields_are_consistent(self) -> None:
        for block in BLOCKS:
            if block.category is Category.TRIGGER:
                self.assertIsNotNone(block.trigger, block.key)
            elif block.category is not Category.FORM:  # forms may carry a built-in trigger
                self.assertIsNone(block.trigger, block.key)
            if block.category is Category.PAYLOAD:
                # V0e: flask filling and "Lokalkolorit" pick their material per cast
                dynamic = getattr(block, "from_flask", False) or getattr(
                    block, "local_material", False
                )
                self.assertTrue(block.material is not None or dynamic, block.key)
            elif block.material is not None:  # element "Kerne" carry a material as a mutation
                self.assertIs(block.category, Category.MODIFIER, block.key)
            self.assertTrue(block.name_de)

    def test_every_trigger_kind_is_available(self) -> None:
        self.assertEqual({b.trigger for b in BLOCKS if b.trigger}, set(Trigger))

    def test_presets_only_use_known_blocks_and_cast(self) -> None:
        for spec in PRESETS:
            self.assertTrue(all(key in CATALOG for key in spec.blocks), spec.name_de)
            self.assertTrue(Wand(spec).cast(), spec.name_de)

    def test_unknown_block_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            wand("funke", "gibt_es_nicht")


class TestDeck(unittest.TestCase):
    def test_draws_one_form_per_cast_in_order(self) -> None:
        w = wand("funke", "nadel", "klumpen")
        self.assertEqual(names(w.cast()), ["funke"])
        w.cooldown = 0
        self.assertEqual(names(w.cast()), ["nadel"])
        w.cooldown = 0
        self.assertEqual(names(w.cast()), ["klumpen"])

    def test_recharges_after_the_last_block(self) -> None:
        w = wand("funke", "nadel", recharge=0.5, cast_delay=0.1)
        w.cast()
        self.assertFalse(w.recharging)
        w.update(1.0)
        w.cast()
        self.assertTrue(w.recharging)
        self.assertEqual(w.index, 0)
        self.assertEqual(w.cast(), [])  # still recharging
        w.update(0.6)
        self.assertEqual(names(w.cast()), ["funke"])

    def test_cast_delay_includes_block_delays(self) -> None:
        w = wand("gallenblase", "funke", cast_delay=0.1)
        w.cast()
        self.assertAlmostEqual(w.cooldown, 0.1 + CATALOG["gallenblase"].cast_delay)
        self.assertEqual(w.cast(), [])
        w.update(0.5)
        self.assertTrue(w.cast())

    def test_modifiers_apply_to_the_next_form_only(self) -> None:
        w = wand("beschleunigung", "sekret_saeure", "funke", "funke")
        first = w.cast()[0]
        self.assertEqual([m.key for m in first.modifiers], ["beschleunigung", "sekret_saeure"])
        w.cooldown = 0
        self.assertEqual(w.cast()[0].modifiers, ())

    def test_multicast_draws_several_groups_with_spread(self) -> None:
        w = wand("sprengkraft", "doppel", "funke", "sekret_feuer", "klumpen")
        shots = w.cast()
        self.assertEqual(names(shots), ["funke", "klumpen"])
        offsets = [shot.angle_offset for shot in shots]
        self.assertAlmostEqual(offsets[1] - offsets[0], MULTICAST_SPREAD)
        # modifiers drawn before the multicast apply to every group
        for shot in shots:
            self.assertIn("sprengkraft", [m.key for m in shot.modifiers])
        self.assertIn("sekret_feuer", [m.key for m in shots[1].modifiers])
        self.assertNotIn("sekret_feuer", [m.key for m in shots[0].modifiers])

    def test_trigger_carries_the_next_group_as_payload(self) -> None:
        w = wand("nerv_aufprall", "nadel", "sekret_saeure", "klumpen", "funke")
        shots = w.cast()
        self.assertEqual(names(shots), ["nadel"])
        self.assertEqual(names(shots[0].children), ["klumpen"])
        self.assertEqual(shots[0].children[0].modifiers[0].key, "sekret_saeure")
        w.cooldown = 0
        self.assertEqual(names(w.cast()), ["funke"])  # deck continues after the payload

    def test_nested_triggers(self) -> None:
        w = wand("nerv_zeit", "funke", "nerv_aufprall", "nadel", "klumpen")
        outer = w.cast()[0]
        inner = outer.children[0]
        self.assertEqual(inner.form.key, "nadel")
        self.assertEqual(names(inner.children), ["klumpen"])

    def test_incomplete_group_wraps_to_the_start(self) -> None:
        w = wand("funke", "sekret_feuer")
        w.cast()
        w.cooldown = 0
        shots = w.cast()  # fire secretion + wraps around to the spark
        self.assertEqual(names(shots), ["funke"])
        self.assertEqual(shots[0].modifiers[0].key, "sekret_feuer")
        self.assertTrue(w.recharging)

    def test_deck_without_forms_casts_nothing_and_never_loops(self) -> None:
        w = wand("beschleunigung", "doppel", "nerv_ende")
        self.assertEqual(w.cast(), [])
        self.assertTrue(w.recharging)

    def test_a_multicast_repeats_a_lone_group(self) -> None:
        # playtest: one strong spell with many mutations got nothing out of a multicast
        w = wand("doppel", "doppel", "funke", mana_regen=0)
        before = w.mana
        self.assertEqual(len(w.cast()), 4)
        funke, doppel = CATALOG["funke"].mana, CATALOG["doppel"].mana
        self.assertEqual(before - w.mana, 4 * funke + 2 * doppel)  # every copy costs mana
        two = wand("doppel", "funke", "nadel")
        self.assertEqual(names(two.cast()), ["funke", "nadel"])  # other forms come first

    def test_divider_endless_core_and_retired_families(self) -> None:
        w = wand("teiler_3", "atombombe", mana_max=2000, mana_regen=0, cast_delay=0, recharge=0)
        self.assertEqual(len(w.cast()), 3)  # one charge, three bombs
        w.cooldown = w.recharge_left = 0.0
        self.assertEqual(w.cast(), [])
        w = wand("unerschoepflich", "schwarzes_loch", mana_max=2000, mana_regen=0, cast_delay=0, recharge=0)
        for _ in range(5):
            self.assertEqual(len(w.cast()), 1)
            w.cooldown = w.recharge_left = 0.0
        w = wand("schwarzes_loch", mana_max=2000, mana_regen=0, cast_delay=0, recharge=0)
        w.unlimited = True  # the perk
        for _ in range(5):
            self.assertEqual(len(w.cast()), 1)
            w.cooldown = w.recharge_left = 0.0
        # nukes stay limited like in Noita (playtest 2026-12-09)
        for core in ((), ("unerschoepflich",)):
            w = wand(*core, "atombombe", mana_max=2000, mana_regen=0, cast_delay=0, recharge=0)
            w.unlimited = True
            self.assertEqual(len(w.cast()), 1)
            w.cooldown = w.recharge_left = 0.0
            self.assertEqual(w.cast(), [])
        # the generated families are gone (playtest 2026-12-05)
        self.assertNotIn("knochengeschoss", CATALOG)
        self.assertNotIn("glutbombe", CATALOG)

    def test_unaffordable_blocks_are_skipped(self) -> None:
        cost = CATALOG["gallenblase"].mana
        w = wand("gallenblase", "funke", mana_max=cost * 1.5, mana_regen=0, cast_delay=0)
        self.assertEqual(names(w.cast()), ["gallenblase"])
        w.update(1.0)
        w.recharge_left = 0
        w.index = 0
        self.assertEqual(names(w.cast()), ["funke"])  # bomb too expensive: skipped

    def test_mana_limits_casting_and_regenerates(self) -> None:
        cost = CATALOG["gallenblase"].mana
        w = wand("gallenblase", mana_max=cost * 1.5, mana_regen=10, cast_delay=0, recharge=0)
        self.assertTrue(w.cast())
        w.update(0.4)  # cooldown over, but mana still too low
        self.assertEqual(w.cast(), [])
        w.update(3.0)
        self.assertTrue(w.cast())

    def test_casts_per_round_draw_several_groups(self) -> None:
        w = wand("funke", "nadel", "klumpen", casts=2)
        self.assertEqual(names(w.cast()), ["funke", "nadel"])

    def test_shuffling_wand_reorders_its_deck(self) -> None:
        import random

        orders = set()
        for seed in range(10):
            spec = WandSpec("Test", ("funke", "nadel", "klumpen", "gallenblase"), shuffle=True)
            w = Wand(spec, random.Random(seed))
            orders.add(tuple(w.order))
            self.assertEqual(sorted(w.order), [0, 1, 2, 3])
        self.assertGreater(len(orders), 1)

    def test_next_block_follows_the_deck(self) -> None:
        w = wand("beschleunigung", "funke", "nadel")
        self.assertEqual(w.next_block, 0)
        w.cast()
        self.assertEqual(w.next_block, 2)
        w.cooldown = 0
        w.cast()
        self.assertIsNone(w.next_block)  # recharging

    def test_mana_does_not_exceed_maximum(self) -> None:
        w = wand("funke", mana_max=50)
        w.update(100)
        self.assertEqual(w.mana, 50)


if __name__ == "__main__":
    unittest.main()


class TestCharges(unittest.TestCase):
    def test_limited_blocks_run_out_and_refill(self) -> None:
        from src.wand import Wand, WandSpec

        uses = CATALOG["knochenbombe"].uses
        self.assertGreater(uses, 0)
        wand = Wand(WandSpec("b", ("knochenbombe", "funke"), mana_max=1e6, mana_regen=1e6))
        forms = []
        for _ in range(uses * 3):
            wand.cooldown = wand.recharge_left = 0.0
            forms += [s.form.key for s in wand.cast()]
        self.assertEqual(forms.count("knochenbombe"), uses)
        self.assertGreater(forms.count("funke"), uses)
        wand.refill_charges()
        wand.cooldown = wand.recharge_left = 0.0
        self.assertIn("knochenbombe", [s.form.key for s in wand.cast()] + [s.form.key for s in wand.cast()])

    def test_rearranging_keeps_spent_charges(self) -> None:
        from src.wand import Wand, WandSpec

        wand = Wand(WandSpec("b", ("knochenbombe", "funke"), mana_max=1e6, mana_regen=1e6))
        wand.cast()
        spent = wand.charges[0]
        wand.set_slots(["funke", "knochenbombe"])
        self.assertEqual(wand.charges[1], spent)


class TestFamilies(unittest.TestCase):
    def test_noita_sized_pool(self) -> None:
        # generated families removed (playtest 2026-12-05): only hand-made spells remain
        self.assertGreaterEqual(len(BLOCKS), 120)
        names = [b.name_de for b in BLOCKS]
        self.assertEqual(len(names), len(set(names)))

    def test_family_blocks_are_rarer_in_loot(self) -> None:
        import random

        from src.loot import random_block

        rng = random.Random(4)
        picks = [CATALOG[random_block(rng)] for _ in range(4000)]
        hand_made = sum(1 for b in picks if b.rarity == 1.0)
        self.assertGreater(hand_made, 1500)

    def test_timed_nerves_release_at_their_delay(self) -> None:
        from src.projectiles import TIMER_DELAY, ProjectileSystem
        from src.world import World

        slow = Wand(WandSpec("t", ("nerv_zeit", "leuchtkugel", "nadel")))
        delay = CATALOG["nerv_zeit"].timer or TIMER_DELAY
        system = ProjectileSystem()
        world = World(1200, 200, seed=1)
        system.spawn(slow.cast(), 100, 100, 0.0)
        for _ in range(int((delay - 0.1) * 60)):
            system.update(world, 1 / 60, (0, 0))
        self.assertFalse(any(p.form.key == "nadel" for p in system.items))
        for _ in range(int(0.3 * 60)):
            system.update(world, 1 / 60, (0, 0))
        self.assertTrue(any(p.form.key == "nadel" for p in system.items))
