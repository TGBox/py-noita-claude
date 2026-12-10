"""Hand-made spells of the plan "Verbesserungen" (2026-12).

* Forms with a built-in trigger, as in Noita ("Funke mit Auslöser"): the form itself
  makes the next drawn group its payload, no separate trigger block needed.
* Modifiers for single-spell builds: flight paths, hit effects, bone and ember extras.

Built like ``weapon_parts_expansion``: the core ``Block`` class is passed in, so this
module does not import ``src.spells`` (which imports it).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

# key, base form, display name, trigger name, extra flux, description
TRIGGERED_FORMS: tuple[tuple[str, str, str, str, float, str], ...] = (
    ("funke_ausloeser", "funke", "Funke mit Auslöser", "IMPACT", 3,
     "Flux-Funke, der beim Aufprall die nächste Gruppe freisetzt."),
    ("funke_zeit", "funke", "Funke mit Zeitauslöser", "TIMER", 3,
     "Flux-Funke, der nach kurzer Zeit die nächste Gruppe freisetzt."),
    ("funke_ablauf", "funke", "Funke+Ablaufauslöser", "END", 3,
     "Flux-Funke, der am Ende seines Flugs die nächste Gruppe freisetzt."),
    ("knochenraspel_ausloeser", "knochenraspel", "Knochenraspel+Auslöser", "IMPACT", 5,
     "Knochenraspel, die beim Aufprall die nächste Gruppe freisetzt."),
    ("glutpfeil_ausloeser", "glutpfeil", "Glutpfeil mit Auslöser", "IMPACT", 5,
     "Glutpfeil, der beim Aufprall die nächste Gruppe freisetzt."),
    ("glutlanze_zeit", "glutlanze", "Glutlanze+Zeitzünder", "TIMER", 5,
     "Glutlanze, die nach kurzer Zeit die nächste Gruppe freisetzt. Mitten im Gegner."),
    ("flux_rakete_ausloeser", "flux_rakete", "Rakete mit Auslöser", "IMPACT", 5,
     "Flux-Rakete, die beim Aufprall die nächste Gruppe freisetzt."),
    ("energiekugel_ablauf", "energiekugel", "Energiekugel+Ablauf", "END", 4,
     "Energiekugel, die am Ende ihres Flugs die nächste Gruppe freisetzt."),
    ("kreissaege_ausloeser", "knochensaege", "Kreissäge mit Auslöser", "IMPACT", 5,
     "Kreissäge, die bei jedem Aufprall die nächste Gruppe freisetzt."),
    ("mikrofunke_zeit", "mikrofunke", "Mikrofunke+Zeitzünder", "TIMER", 3,
     "Winziger Funke, der nach kurzer Zeit die nächste Gruppe freisetzt."),
)  # fmt: skip

TRIGGER_KEYS: tuple[str, ...] = tuple(entry[0] for entry in TRIGGERED_FORMS)

MODIFIER_KEYS: tuple[str, ...] = (
    "kreisbahn", "spirale", "pingpong", "phasenfeld", "kurzsucher",
    "kettenzauber", "nasskritisch", "schockkritisch",
    "knochenschauer", "nachbrennen", "glutpfuetze",
)  # fmt: skip

PLUS_TIER2_KEYS: frozenset[str] = frozenset(TRIGGER_KEYS + MODIFIER_KEYS)


def build_plus_blocks(
    existing: tuple[Any, ...], block_cls: Any, category: Any, trigger: Any
) -> tuple[Any, ...]:
    """All new blocks: forms with a built-in trigger and the new modifiers."""
    by_key = {block.key: block for block in existing}
    forms = tuple(
        replace(
            by_key[base],
            key=key,
            name_de=name,
            trigger=trigger[trigger_name],
            mana=by_key[base].mana + extra,
            description_de=text,
            rarity=0.7,
        )
        for key, base, name, trigger_name, extra, text in TRIGGERED_FORMS
    )
    mod = category.MODIFIER
    modifiers = (
        block_cls(
            "kreisbahn", "Kreisbahn", mod, mana=8,
            description_de="Nächstes Geschoss kreist um die Abschussstelle, der Kreis wird "
            "immer weiter.",
            path="orbit", lifetime_factor=1.5,
        ),
        block_cls(
            "spirale", "Spirale", mod, mana=4,
            description_de="Nächstes Geschoss fliegt in einer Korkenzieher-Bahn.",
            path="spiral",
        ),
        block_cls(
            "pingpong", "Ping-Pong", mod, mana=5,
            description_de="Nächstes Geschoss kehrt nach der Hälfte seiner Flugzeit um.",
            path="pingpong", lifetime_factor=1.4,
        ),
        block_cls(
            "phasenfeld", "Phasenfeld", mod, mana=14, cast_delay=0.05,
            description_de="Nächstes Geschoss flackert und fliegt dabei immer wieder kurz "
            "durch Wände.",
            phasing=True, rarity=0.6,
        ),
        block_cls(
            "kurzsucher", "Kurzsucher", mod, mana=6,
            description_de="Nächstes Geschoss stürzt sich auf Kreaturen in der Nähe.",
            short_homing=True,
        ),
        block_cls(
            "kettenzauber", "Kettenzauber", mod, mana=12,
            description_de="Nächstes Geschoss springt nach einem Treffer auf die nächste "
            "Kreatur weiter.",
            chain_bonus=1, rarity=0.7,
        ),
        block_cls(
            "nasskritisch", "Nasskritisch", mod, mana=6,
            description_de="Nächstes Geschoss: doppelter Schaden gegen Nasse.",
            wet_bonus=1.0,
        ),
        block_cls(
            "schockkritisch", "Schockkritisch", mod, mana=6,
            description_de="Nächstes Geschoss: doppelter Schaden gegen elektrisch Geladene.",
            charged_bonus=1.0,
        ),
        block_cls(
            "knochenschauer", "Knochenschauer", mod, mana=10,
            description_de="Nächstes Geschoss: beim Treffer fliegen drei Knochensplitter "
            "weiter.",
            bone_shards=3,
        ),
        block_cls(
            "nachbrennen", "Nachbrennen", mod, mana=9,
            description_de="Nächstes Geschoss: Getroffene fangen Feuer und brennen doppelt "
            "so lange.",
            ignites=True, burn_factor=2.0,
        ),
        block_cls(
            "glutpfuetze", "Glutpfütze", mod, mana=10,
            description_de="Nächstes Geschoss: am Ende bleibt eine brennende Öllache liegen.",
            end_pool=True,
        ),
    )  # fmt: skip
    return forms + modifiers
