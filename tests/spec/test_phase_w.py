"""Phase W spec tests (W01-W12): Classic-Rückbau.

The organic "Cloita Classic" spell families and secretions leave the game for good.
Read-only for the card run: implement the cards, never edit this file.
"""

from __future__ import annotations

import os
import random
import re

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# Materials that only existed for the old organism (smoke, blood, fire, magma, bone stay).
CLASSIC_MATERIALS = frozenset(
    {"acid", "tallow", "spores", "mucus", "pus", "bone_dust", "fume", "growth", "sinew"}
)
# Bible base modules that keep a Classic material on purpose (Bibel 06).
CLASSIC_EXCEPTIONS = frozenset({"sekret_saeure", "schleimkugel"})
REMOVED_STEMS = ("saeure", "talg", "sporen", "schleim", "eiter", "staub", "dampf", "rauch",
                 "wucher", "sehnen")  # fmt: skip
KEPT_STEMS = ("blut", "glut", "feuer", "knochen")
DELETED_HANDMADE = (
    "gallenregen", "eiterblase", "sporenball", "saeurepfeil", "talgbombe", "giftblase",
    "schleimspur", "sporenspur", "eiterspur", "saeurespur", "talgspur", "sekret_talg",
    "sekret_sporen", "sekret_schleim", "sekret_eiter", "sekret_aetzdampf", "sekret_staub",
    "sekret_sehnen", "sekret_knochen", "sekret_wucherung",
)  # fmt: skip


def _materials(block) -> set[str]:
    return {m for m in (block.default_material, block.material, block.trail) if m}


# ---------------------------------------------------------------------------
# W01 — Haftmine ohne Sporen, Klebekugel wieder im Spiel
# ---------------------------------------------------------------------------
def test_w01_haftmine_and_klebekugel() -> None:
    from src.spells import CATALOG, blocks_of_tier

    mine = CATALOG["sporenmine"]
    assert mine.default_material is None
    assert mine.mine is True and mine.name_de == "Haftmine"
    glue = CATALOG["schleimkugel"]
    assert glue.retired is False
    assert glue.name_de == "Klebekugel" and glue.default_material == "mucus"
    assert "schleimkugel" in {k for t in (1, 2, 3) for k in blocks_of_tier(t)}


# ---------------------------------------------------------------------------
# W02 — Familien nur noch aus Blut, Glut, Feuer und Knochen
# ---------------------------------------------------------------------------
def test_w02_families_only_kept_elements() -> None:
    from src.spells import BLOCKS, CATALOG, ELEMENTS, FAMILY_RARITY

    assert [key for _material, _stem, key in ELEMENTS] == list(KEPT_STEMS)
    for block in BLOCKS:
        if block.rarity != FAMILY_RARITY:
            continue
        assert not _materials(block) & (CLASSIC_MATERIALS | {"smoke"}), block.key
        assert not block.key.startswith(tuple(f"kern_{s}" for s in REMOVED_STEMS)), block.key
        assert not block.key.startswith(tuple(f"spur_{s}" for s in REMOVED_STEMS)), block.key
    for stem in KEPT_STEMS:
        assert f"kern_{stem}" in CATALOG
    for key in ("knochengeschoss", "glutbombe", "feuerwelle", "blutnadel", "spur_knochen"):
        assert key in CATALOG and CATALOG[key].retired is False


# ---------------------------------------------------------------------------
# W03 — Alte Classic-Geschosse und -Spuren löschen
# ---------------------------------------------------------------------------
DELETED_FORMS = DELETED_HANDMADE[:11]
DELETED_PAYLOADS = DELETED_HANDMADE[11:]


def test_w03_classic_forms_and_trails_deleted() -> None:
    from src.spells import CATALOG

    assert DELETED_FORMS[-1] == "talgspur" and DELETED_PAYLOADS[0] == "sekret_talg"
    for key in DELETED_FORMS:
        assert key not in CATALOG, key
    for key in ("schleimkugel", "sporenmine", "gallenblase", "klumpen"):
        assert key in CATALOG, key


# ---------------------------------------------------------------------------
# W04 — Startwaffen nach Bibel 06
# ---------------------------------------------------------------------------
def test_w04_presets_after_bible() -> None:
    from src.spells import CATALOG
    from src.wand import PRESETS

    names = [p.name_de for p in PRESETS]
    assert names == [
        "Cloitas Funkenpistole", "Der Matschwerfer", "Die Nadelapparatur", "Die Dampfschleuder",
    ]  # fmt: skip
    assert PRESETS[0].blocks == ("beschleunigung", "funke", "funke", "funke")
    assert PRESETS[1].blocks == ("fuellung_wasser", "gallenblase", "sekret_feuer", "klumpen")
    assert "fuellung_dampf" in PRESETS[3].blocks
    for preset in PRESETS:
        for key in preset.blocks:
            assert key in CATALOG and key not in DELETED_HANDMADE, key


# ---------------------------------------------------------------------------
# W05 — Gegner schießen ohne Classic-Sekrete
# ---------------------------------------------------------------------------
def test_w05_enemy_patterns_without_classic_blocks() -> None:
    import inspect

    from src import enemies
    from src.spells import CATALOG

    for spec in enemies.SPECIES.values():
        for pattern in spec.patterns:
            for key in pattern:
                assert key in CATALOG and key not in DELETED_HANDMADE, (spec.key, key)
    for patterns, *_rest in enemies.RANGED_ARMS.values():
        for pattern in patterns:
            for key in pattern:
                assert key not in DELETED_HANDMADE, key
    source = inspect.getsource(enemies)
    for key in DELETED_HANDMADE:
        assert f'"{key}"' not in source, key


# ---------------------------------------------------------------------------
# W06 — Alte Spielstände mit gelöschten Modulen laden
# ---------------------------------------------------------------------------
def test_w06_restore_skips_unknown_blocks() -> None:
    from src.run import Run

    data = Run(seed=1).save_state()
    spec = data["wands"][0]["spec"]
    spec["blocks"] = [*spec["blocks"], "gibt_es_nicht_mehr"]
    data["wands"][0]["slots"] = [*data["wands"][0]["slots"], "gibt_es_nicht_mehr"]
    run = Run(seed=1)
    run.restore(data)  # must not raise
    wand = run.inventory.wands[0]
    assert "gibt_es_nicht_mehr" not in wand.spec.blocks
    assert "gibt_es_nicht_mehr" not in wand.slots
    assert "funke" in wand.spec.blocks


# ---------------------------------------------------------------------------
# W07 — Kategorien und Familien-Texte nach Bibel
# ---------------------------------------------------------------------------
OLD_WORDS = re.compile(r"Drüse|Sekret|Mutation|\bNerv\b|-Nerv\b")


def test_w07_category_names_and_family_texts() -> None:
    from src.loot import Pickup
    from src.spells import BLOCKS, FAMILY_RARITY, Category

    assert [c.value for c in Category] == ["Geschoss", "Aufsatz", "Zünder", "Füllung"]
    for block in BLOCKS:
        if block.rarity == FAMILY_RARITY:
            text = f"{block.name_de} {block.description_de}"
            assert not OLD_WORDS.search(text), (block.key, text)
    assert "Zuckender Zeitzünder" in {b.name_de for b in BLOCKS}
    assert Pickup(0, 0, block="funke").label_de.startswith("Geschoss: ")


# ---------------------------------------------------------------------------
# W08 — Handgemachte Texte ohne Drüse, Nerv, Sekret
# ---------------------------------------------------------------------------
def test_w08_handmade_texts() -> None:
    from src.spells import BLOCKS, CATALOG

    for block in BLOCKS:
        text = f"{block.name_de} {block.description_de}"
        assert not OLD_WORDS.search(text), (block.key, text)
    assert CATALOG["schwerer_schuss"].description_de.startswith("Nächstes Geschoss")
    assert CATALOG["unerschoepflich"].description_de.startswith("Das nächste Geschoss")
    assert CATALOG["doppelt_abprall"].name_de == "Gummiband"
    assert "Glutblut" not in CATALOG["glutspur"].description_de


# ---------------------------------------------------------------------------
# W09 — Waffennamen nach Bibel 06
# ---------------------------------------------------------------------------
def test_w09_wand_names_after_bible() -> None:
    from src import loot

    assert loot.ADJECTIVES == (
        "Geliehene", "Verbotene", "Wackelige", "Notdürftige", "Selbstgebaute", "Überladene",
        "Verfluchte", "Rostige", "Klebrige", "Leise", "Beleidigte", "Experimentelle",
    )  # fmt: skip
    assert loot.NOUNS == (
        "Kanone", "Strahlenpistole", "Spritze", "Pumpe", "Schleuder", "Röhre", "Puste",
        "Knarre", "Apparatur", "Zwille", "Heizdecke", "Gießkanne",
    )  # fmt: skip
    spec = loot.generate_wand(random.Random(9), 3)
    adjective, noun = spec.name_de.split(" ", 1)
    assert adjective in loot.ADJECTIVES and noun in loot.NOUNS


# ---------------------------------------------------------------------------
# W10 — Alte Sekrete löschen, kein "retired" mehr
# ---------------------------------------------------------------------------
def test_w10_classic_payloads_deleted_and_retire_gone() -> None:
    from src import spells
    from src.spells import BLOCKS, CATALOG, MODULE_ALIASES, blocks_of_tier

    for key in DELETED_HANDMADE:
        assert key not in CATALOG, key
    assert not any(block.retired for block in BLOCKS)
    for block in BLOCKS:
        if block.key not in CLASSIC_EXCEPTIONS:
            assert not _materials(block) & CLASSIC_MATERIALS, block.key
    assert not hasattr(spells, "RETIRED_KEYS")
    assert not hasattr(spells, "RETIRED_ELEMENTS")
    assert all(target in CATALOG for target in MODULE_ALIASES.values())
    tiered = {k for t in (1, 2, 3) for k in blocks_of_tier(t)}
    assert tiered == set(CATALOG)
    assert len(CATALOG) == len(BLOCKS)


# ---------------------------------------------------------------------------
# W11 — Gefundene Stäbe können immer eine volle Runde wirken
# ---------------------------------------------------------------------------
def test_w11_generated_wands_afford_a_full_round() -> None:
    from src import loot
    from src.spells import CATALOG

    rng = random.Random(11)
    for level in (1, 3, 6, 9):
        for _ in range(60):
            spec = loot.generate_wand(rng, level)
            assert spec.mana_max >= sum(CATALOG[k].mana for k in spec.blocks), spec


# ---------------------------------------------------------------------------
# W12 — Kodex und Hover zeigen die Kategorien nach Bibel
# ---------------------------------------------------------------------------
def test_w12_codex_and_hover_category_labels() -> None:
    from src import hover, menus
    from src.spells import Category

    assert menus.CATEGORY_DE == {
        Category.FORM: "Geschoss", Category.MODIFIER: "Aufsatz",
        Category.TRIGGER: "Zünder", Category.PAYLOAD: "Füllung",
    }  # fmt: skip
    assert hover.CATEGORY_DE[Category.FORM] == "Geschoss (was fliegt)"
    assert hover.CATEGORY_DE[Category.MODIFIER] == "Aufsatz (verändert das nächste Geschoss)"
    assert hover.CATEGORY_DE[Category.TRIGGER] == "Zünder (setzt die nächste Gruppe frei)"
    assert hover.CATEGORY_DE[Category.PAYLOAD] == "Füllung (Material, das das Geschoss bringt)"
    for text in hover.CATEGORY_DE.values():
        assert not OLD_WORDS.search(text), text
