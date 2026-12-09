"""What lies under the cursor: names and short explanations, like Noita's hover text.

Pure logic (no pygame): the game asks ``describe`` for the world position under the
cursor and draws the returned ``HoverInfo`` as a tooltip. The same text builders are
used by the inventory screen for blocks and wands.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from src.enemies import Creature
from src.flask import CAPACITY as FLASK_CAPACITY
from src.flask import DRINK_EFFECTS
from src.loot import Pickup
from src.materials import (
    AIR,
    FLAME,
    FLAMMABILITY,
    GAS,
    HARDNESS,
    HARDNESS_DE,
    HAZARD_DPS,
    KIND,
    LIBRARY,
    LIQUID,
    MATERIALS,
    POWDER,
    SOLID,
)
from src.perks import PERK_BY_KEY
from src.spells import CATALOG, Block, Category
from src.wand import WandSpec, evaluate_wand

PICKUP_HOVER = 7.0  # px around an item that count as "on" it
CREATURE_HOVER = 2  # px of slack around a creature's box
Color = tuple[int, int, int]

KIND_DE = {SOLID: "Fest", POWDER: "Pulver", LIQUID: "Flüssigkeit", GAS: "Gas", FLAME: "Glut"}
CATEGORY_DE = {
    Category.FORM: "Geschoss (was fliegt)",
    Category.MODIFIER: "Aufsatz (verändert das nächste Geschoss)",
    Category.TRIGGER: "Zünder (setzt die nächste Gruppe frei)",
    Category.PAYLOAD: "Füllung (Material, das das Geschoss bringt)",
}
CREATURE_INFO_DE: dict[str, str] = {
    # the evil selves: Cloitas from other universes that went wrong (playtest 2026-12-08)
    "boese_kaiserin": "Dein böses Ich: eine Cloita, die ein Universum erobert hat.",
    "boese_gute": "Dein böses Ich: eine Cloita, die eine Sekte des Lichts anführt.",
    "boese_omega": "Dein böses Ich: eine Cloita, die sich zur Maschine umgebaut hat.",
    "ober_cloita": "Alle bösen Ichs und Räte, zu einer Cloita verschmolzen.",
    "ratsmitglied": "Maskierter Rat der Behörde. Unter der Maske: noch eine Cloita.",
    "made": "Kriecht heran, springt und beißt.",
    "schwaermer": "Fliegt umher und spuckt Säurebatzen.",
    "knochenspeier": "Hängt an der Decke und schießt Knochennadeln.",
    "sporenblase": "Schwebt heran und platzt bei Berührung zu Sporen.",
    "magenwurm": "Wächter des Magens. Spuckt Säure in Salven.",
    "brutmutter": "Wächterin des Gedärms. Gebiert Sporenblasen und Schwärmer.",
    "herz": "Das Herz des Organismus. Zerstöre es!",
    "brandmade": "Eine brennende Made. Feuerfest, setzt alles in Brand.",
    "saeurespucker": "Spuckt Säure im Bogen und lässt Galle regnen.",
    "egel": "Saugt sich an dir fest. Fliegt.",
    "augenblase": "Starrt dich an und schießt Knochenspeere.",
    "schleimkriecher": "Langsam und zäh. Beißt sehr fest.",
    "nervenknoten": "Hängt an der Decke und jagt Strom durch die Sehnen.",
    "talgsack": "Ein Sack voll Talg. Platzt in einer Feuerexplosion.",
    "saeuresack": "Ein Sack voll Säure. Platzt bei Treffern.",
    "sporensack": "Ein Sack voller Sporen. Platzt bei Treffern.",
    "knochenfresser": "Wächter des Knochenmarks. Frisst sich durch alles Gewebe.",
    "atem": "Wächter der Lunge. Saugt dich an und atmet Sporen aus.",
    "gestaltwandler": "Verwandelt, was er trifft, in etwas anderes.",
}


@dataclass
class HoverInfo:
    """Tooltip content for whatever is under the cursor."""

    title: str
    lines: list[str] = field(default_factory=list)
    color: Color = (214, 200, 182)
    kind: str = "material"  # "material", "creature", "pickup"
    block: str | None = None  # draw this block's icon
    wand: WandSpec | None = None  # draw stat bars for this wand ...
    compare: WandSpec | None = None  # ... compared with this one (the wand in hand)
    hp: tuple[float, float] | None = None  # (current, maximum) for creatures


# ----------------------------------------------------------------- materials


def material_lines(material: int) -> list[str]:
    spec = MATERIALS[material]
    tags = [KIND_DE.get(KIND[material], "")]
    hardness = HARDNESS[material]
    if hardness:
        tags.append(HARDNESS_DE[hardness])
    if FLAMMABILITY[material] >= 0.02:
        tags.append("brennbar")
    if HAZARD_DPS[material]:
        tags.append(f"{HAZARD_DPS[material]:g} Schaden/s")
    lines = [", ".join(t for t in tags if t)]
    if spec.description_de:
        lines.append(spec.description_de)
    return lines


def describe_material(material: int) -> HoverInfo | None:
    if material == AIR:
        return None
    spec = MATERIALS[material]
    danger = HAZARD_DPS[material] > 0
    color = (236, 120, 100) if danger else spec.color
    return HoverInfo(spec.name_de, material_lines(material), _readable(color))


# ----------------------------------------------------------------- creatures

STANCE_DE = {  # Contract V22 §4
    "peaceful": "Friedlich",
    "passive": "Friedlich",
    "shy": "Scheu",
    "fearful": "Scheu",
    "territorial": "Territorial",
    "neutral": "Territorial",
    "curious": "Territorial",
    "hostile": "Feindselig",
}


def stance_de(creature: Creature) -> str:
    """The creature's stance in German; bribed beats everything, calmed is noted."""
    if getattr(creature, "bribed", False):
        return "Bestochen"
    stance = getattr(creature, "stance", "") or creature.spec.stance
    label = STANCE_DE.get(stance, "Feindselig")
    if getattr(creature, "calmed", 0.0) > 0 and label != "Feindselig":
        label += " (beruhigt)"
    return label


WEAKNESS_DE = {"fire": "Feuer", "acid": "Säure", "water": "Wasser", "shock": "Strom"}


def describe_creature(creature: Creature) -> HoverInfo:
    spec = creature.spec
    lines = []
    if not spec.prop:
        lines.append(stance_de(creature))
    info = CREATURE_INFO_DE.get(spec.key)
    if info:
        lines.append(info)
    traits = []
    if spec.boss:
        traits.append("Wächter")
    if spec.flying:
        traits.append("fliegt")
    if spec.fire_immune:
        traits.append("feuerfest")
    if spec.acid_immune:
        traits.append("säurefest")
    if spec.blast:
        traits.append("explodiert")
    if traits:
        lines.append(", ".join(traits).capitalize())
    weak = getattr(spec, "weak_material", "")
    if weak:
        lines.append(f"Schwäche: {WEAKNESS_DE.get(weak, weak)}")
    resist = getattr(spec, "resist_material", "")
    if resist:
        lines.append(f"Widersteht: {WEAKNESS_DE.get(resist, resist)}")
    if not spec.prop:
        lines.append(f"Beute: {spec.pearls} Gold")
    color = (236, 90, 90) if not spec.prop else (214, 190, 140)
    return HoverInfo(
        spec.name_de, lines, color, "creature", hp=(max(0.0, creature.hp), creature.max_hp)
    )


# -------------------------------------------------------------------- blocks


def block_lines(block: Block) -> list[str]:
    """Category, cost and the numbers that matter for one building block."""
    lines = [CATEGORY_DE[block.category]]
    if block.category is Category.FORM and block.trigger is not None:
        lines[0] += f" mit Zünder: {block.trigger.value}"
    cost = f"Mana: {block.mana:g}"
    if block.cast_delay:
        cost += f"   Verzögerung: {block.cast_delay:+.2f} s"
    if block.recharge_bonus:
        cost += f"   Nachladen: {block.recharge_bonus:+.2f} s"
    lines.append(cost)
    if block.uses:
        lines.append(f"Ladungen: {block.uses} (im Sanktum aufgefüllt)")
    stats = []
    if block.damage:
        stats.append(f"Schaden {block.damage:g}")
    if block.blast:
        stats.append(f"Explosion {block.blast}")
    if block.pellets > 1:
        stats.append(f"{block.pellets} Geschosse")
    if block.speed:
        stats.append(f"Tempo {block.speed:g}")
    if block.digs:
        stats.append(f"gräbt {block.digs}")
    if block.multicast:
        stats.append(f"{block.multicast} Gruppen")
    if block.damage_bonus:
        stats.append(f"Schaden {block.damage_bonus:+g}")
    if block.blast_bonus:
        stats.append(f"Explosion {block.blast_bonus:+d}")
    if stats:
        lines.append(", ".join(stats))
    material = block.material if block.material is not None else block.default_material
    if block.trail is not None:
        lines.append(f"Spur: {LIBRARY[block.trail].name_de}")
    elif material is not None:
        lines.append(f"Material: {LIBRARY[material].name_de}")
    if block.description_de:
        lines.append(block.description_de)
    return lines


# --------------------------------------------------------------------- wands

# (label, getter, scale maximum, higher is better, format)
WAND_STATS: tuple[tuple[str, object, float, bool, str], ...] = (
    ("Mana", lambda s: s.mana_max, 600.0, True, "{:.0f}"),
    ("Mana/s", lambda s: s.mana_regen, 200.0, True, "{:.0f}"),
    ("Verzögerung", lambda s: s.cast_delay, 0.6, False, "{:.2f} s"),
    ("Nachladen", lambda s: s.recharge, 1.5, False, "{:.2f} s"),
    ("Plätze", lambda s: s.capacity or len(s.blocks), 12.0, True, "{:.0f}"),
    ("Zauber/Wurf", lambda s: s.casts, 3.0, True, "{:.0f}"),
    ("Streuung", lambda s: math.degrees(s.spread), 8.0, False, "{:.1f}°"),
    # preview from 10 s of simulated fire (plan "Verbesserungen" 2026-12)
    ("Schaden/s", lambda s: evaluate_wand(s).dps, 150.0, True, "{:.0f}"),
    ("Flux-Bilanz", lambda s: s.mana_regen - evaluate_wand(s).flux_per_second, 100.0, True,
     "{:+.0f}/s"),
)  # fmt: skip


def wand_summary_de(spec: WandSpec) -> list[str]:
    """Lines about a wand's built-in blocks and whether it can fire forever."""
    stats = evaluate_wand(spec)
    lines = []
    if spec.always_cast:
        names = ", ".join(CATALOG[key].name_de for key in spec.always_cast)
        lines.append(f"Immer wirkend: {names}")
    if spec.blocks:
        lines.append("Feuert endlos." if stats.endless else "Flux reicht nicht für Dauerfeuer.")
    if stats.empties:
        names = ", ".join(CATALOG[key].name_de for key in stats.empties)
        lines.append(f"Ladungen leer nach 10 s: {names}")
    return lines


def wand_values(spec: WandSpec) -> list[tuple[str, float, float, bool, str]]:
    """(label, value, bar fill 0..1, higher is better, text) for every wand stat."""
    rows = []
    for label, getter, top, higher, fmt in WAND_STATS:
        value = float(getter(spec))  # type: ignore[operator]
        fill = min(1.0, max(0.0, value / top))
        rows.append((label, value, fill, higher, fmt.format(value)))
    return rows


def compare(value: float, other: float, higher: bool) -> int:
    """+1 if ``value`` is better than ``other``, -1 if worse, 0 if equal."""
    if abs(value - other) < 1e-6:
        return 0
    return 1 if (value > other) == higher else -1


# -------------------------------------------------------------------- pickups


# ------------------------------------------------------------ pickup kinds

AUTO_KINDS = frozenset({"gold", "sample", "blueprint_shard", "memory_shard", "badge"})
KIND_INFO_DE: dict[str, tuple[str, tuple[int, int, int], tuple[str, ...]]] = {  # V22 §4
    "gold": ("Gold", (236, 196, 72), ("Die Währung des Multiversums.",
             "Händler, Fabrikator und Schredder nehmen nichts anderes.")),
    "blueprint_shard": ("Bauplan-Splitter", (150, 200, 240), (
        "Ein Stück eines Bauplans.", "Drei Splitter ergeben einen Bauplan für den Fabrikator.")),
    "memory_shard": ("Erinnerungssplitter", (200, 160, 240), (
        "Ein Splitter von Cloitas Erinnerungen.", "Sechs davon öffnen den Weg ins Hauptquartier.")),
    "badge": ("Dienstausweis", (230, 120, 100), (
        "Ausweis eines Behörden-Agenten.", "Drei davon öffnen den Weg ins Hauptquartier.")),
    "crate": ("Kiste", (190, 150, 100), ("Eine verschlossene Kiste. E: Öffnen.",)),
    "formular_stempel": ("Formularstempel", (214, 80, 80), (
        "Ein Stempel der Behörde.", "Gute Stempel: mehr Schaden und Rabatt.")),
    "form_stamp": ("Formular", (230, 220, 190), ("Ein ungestempeltes Formular.", "E: Abstempeln.")),
    "life_capsule": ("Lebenskapsel", (220, 70, 90), ("Erhöht dein maximales Leben.",)),
}  # fmt: skip


def _kind_info(item: Pickup) -> tuple[str, tuple[int, int, int], list[str]]:
    """Title, colour and lines for the V11 pickup kinds (gold, samples & co.)."""
    amount = max(1, int(getattr(item, "amount", 1) or 1))
    if item.kind == "sample":
        from src.samples import SAMPLE_ALIASES, SAMPLES

        sample = SAMPLES.get(SAMPLE_ALIASES.get(item.item_key, item.item_key))
        if sample is None:
            return ("Probe", (200, 200, 160), ["Eine unbekannte Probe."])
        title = sample.name + (f" ×{amount}" if amount > 1 else "")
        return (title, _readable(sample.color), [f"Probe (Stufe {sample.tier})", sample.description])
    name, color, lines = KIND_INFO_DE[item.kind]
    if item.kind == "gold":
        name = f"{amount} Gold"
    elif item.kind == "life_capsule":
        return (name, color, [f"+{item.amount or 25} maximales Leben."])
    elif amount > 1:
        name = f"{name} ×{amount}"
    return (name, color, list(lines))


def describe_pickup(
    item: Pickup,
    current: WandSpec | None = None,
    price: int = 0,
    known: set[str] | None = None,
) -> HoverInfo:
    """Tooltip for an item; ``price`` is what it costs the player right now."""
    lines: list[str] = []
    title, color, block, wand = item.label_de, (232, 214, 180), None, None
    if item.perk is not None:
        perk = PERK_BY_KEY[item.perk]
        title, color = f"Perk: {perk.name_de}", perk.color
        lines = [perk.description_de, "E: Wählen (die anderen verschwinden)"]
    elif item.block in CATALOG:  # gold, samples & co. carry no block
        spec = CATALOG[item.block]
        title, block = spec.name_de, spec.key
        lines = block_lines(spec)
        if known is not None and spec.key not in known:
            title, color = f"Neu: {spec.name_de}", (255, 226, 130)
            lines.insert(0, "Noch nicht im Kodex.")
    elif item.wand is not None:
        title, wand = f"Augmentation: {item.wand.name_de}", item.wand
        lines = ["Mischt die Bausteine" if item.wand.shuffle else "Feste Reihenfolge"]
        names = [CATALOG[key].name_de for key in item.wand.blocks]
        if names:
            lines.append("Enthält: " + ", ".join(names))
        new = [CATALOG[k].name_de for k in item.wand.blocks if known is not None and k not in known]
        if new:
            lines.append("Neu darin: " + ", ".join(dict.fromkeys(new)))
        lines += wand_summary_de(item.wand)
    elif item.flask is not None:
        flask = item.flask
        if flask.empty:
            lines = ["Leer. Halte sie an eine Flüssigkeit, um sie zu füllen."]
        else:
            share = round(100 * flask.amount / FLASK_CAPACITY)
            lines = [f"{flask.name_de}: {share} %"]
            effect = DRINK_EFFECTS.get(flask.key)
            if effect:
                lines.append(f"Trinken: {effect[2]}")
    elif item.heart:
        lines = [
            "Ein pochender Klumpen Herzmuskel.",
            f"Erhöht dein maximales Leben um {item.heart}.",
        ]
    elif item.cocoon:
        lines = ["Ein zuckender Kokon. Öffne ihn mit E – drinnen liegt Beute."]
    elif item.eye:
        lines = ["Ein Auge des Ursprungs. +10 maximales Leben.", "Sammle alle für das wahre Ende."]
    elif item.reroll:
        lines = ["Würfelt die Perks auf dem Altar neu.", "Der Preis verdoppelt sich jedes Mal."]
    elif item.portal:
        if item.item_key == "headquarters":
            title, color = "Portal zum Hauptquartier", (240, 110, 100)
            lines = ["Die Behörde für Realitätsordnung wartet.", "Dahinter liegt das wahre Ende."]
        else:
            lines = ["Führt in die nächste Parallelwelt.", "Härtere Gegner, reichere Beute."]
    elif item.kind in KIND_INFO_DE or item.kind == "sample":
        title, color, lines = _kind_info(item)
    if price:
        lines.append(f"Preis: {price} Gold (E: Kaufen)")
    elif item.kind in AUTO_KINDS:
        lines.append("Wird beim Darüberlaufen eingesammelt.")
    elif item.perk is None and not item.pearls:
        lines.append("E: Aufheben")
    return HoverInfo(
        title, lines, color, "pickup", block=block, wand=wand, compare=current if wand else None
    )


# --------------------------------------------------------------------- query


def describe(
    run,
    x: float,
    y: float,
    visible: set[int] | None,
) -> HoverInfo | None:
    """Tooltip for the world position (x, y): creature, then item, then material.

    ``visible`` holds the ids of creatures in sight (None = all); hidden items
    (``seen`` False) are not described, so the cursor cannot give secrets away.
    """
    creatures = [c for c in run.enemies.creatures if visible is None or id(c) in visible]
    in_workshop = getattr(run, "in_workshop", False)
    info = _inspect(
        run.world, x, y, creatures, run.pickups,
        workshop_layout=getattr(run, "workshop_layout", None) if in_workshop else None,
        klonita=getattr(run, "klonita", None) if getattr(run, "multiverse", False) else None,
        traders=(getattr(run, "active_traders", None) or ()) if in_workshop else (),
        run=run,
    )  # fmt: skip
    return None if info.kind == "none" else info


def _readable(color: Color) -> Color:
    """Lift dark colours so the title stays legible on the dark tooltip."""
    if sum(color) >= 330:
        return color
    return (min(255, color[0] + 90), min(255, color[1] + 80), min(255, color[2] + 80))


def inspect_world(
    world: object,
    wx: int,
    wy: int,
    player: object,
    creatures: Sequence[Creature] = (),
    pickups: Sequence[Pickup] = (),
    *,
    workshop_layout: object | None = None,
) -> HoverInfo:
    """What is at world position (wx, wy): Klonita, trader, station, creature, item,
    material - in that order (Contract V22 §4, Card G03)."""
    return _inspect(world, wx, wy, creatures, pickups, workshop_layout=workshop_layout)


STATION_HOVER = 4  # cells around a station that still count as on it
KLONITA_HOVER = 9
TRADER_HOVER = 12
KLONITA_STATE_DE = {
    "follow": "Folgt dir", "assist": "Hilft", "quirk": "Macht Unsinn",
    "knocked": "Benommen", "dismissed": "In der Tasche",
}  # fmt: skip


def _inspect(
    world: object,
    wx: float,
    wy: float,
    creatures: Sequence[Creature] = (),
    pickups: Sequence[Pickup] = (),
    *,
    workshop_layout: object | None = None,
    klonita: object | None = None,
    traders: Sequence[object] = (),
    run: object | None = None,
) -> HoverInfo:
    x, y = int(wx), int(wy)
    if (
        klonita is not None
        and getattr(klonita, "state", "dismissed") != "dismissed"
        and math.hypot(klonita.x - wx, klonita.y - wy) <= KLONITA_HOVER
    ):
        state = KLONITA_STATE_DE.get(klonita.state, "")
        return HoverInfo("Klonita", [state, "Deine Begleiterin. [K]: rufen / wegschicken"],
                         (200, 160, 240), "creature")  # fmt: skip
    if workshop_layout is not None:
        slots = getattr(workshop_layout, "trader_slots", ())
        for trader, slot in zip(traders, slots):
            if math.hypot(slot[0] - wx, slot[1] - wy) <= TRADER_HOVER:
                lines = ["Händler", trader.quirk_de] if trader.quirk_de else ["Händler"]
                return HoverInfo(trader.name, lines, (236, 196, 72), "creature")
        from src.workshop import station_at

        station = station_at(workshop_layout, x, y, radius=STATION_HOVER)
        if station is not None:
            return HoverInfo(
                station.name, ["Werkstatt-Station", station.prompt_de], (214, 190, 140), "station"
            )
    for creature in creatures:
        if creature.dead:
            continue
        if (
            creature.x - CREATURE_HOVER <= wx < creature.x + creature.width + CREATURE_HOVER
            and creature.y - CREATURE_HOVER <= wy < creature.y + creature.height + CREATURE_HOVER
        ):
            return describe_creature(creature)
    best, best_distance = None, PICKUP_HOVER
    for item in pickups:
        if not getattr(item, "seen", True) or item.pearls:
            continue
        distance = math.hypot(item.x - wx, item.y - 3 - wy)
        if distance <= best_distance:
            best, best_distance = item, distance
    if best is not None:
        if run is None:
            return describe_pickup(best)
        current = None
        if run.inventory.wands:
            from src.inventory import spec_of

            current = spec_of(run.inventory.wand)
        return describe_pickup(best, current, run.price_of(best), getattr(run, "known_blocks", None))
    width, height = getattr(world, "width", 0), getattr(world, "height", 0)
    if not (0 <= x < width and 0 <= y < height):
        return HoverInfo("", [], kind="none")
    for chamber in getattr(run, "edge_chambers", ()):
        px, py, plate_w = chamber.plate
        on_plate = px - 2 <= x < px + plate_w + 2 and py - 9 <= y <= py
        if chamber.kind == "raetsel" and not chamber.opened and on_plate:
            return HoverInfo(
                "Druckplatte",
                [f"Verlangt {chamber.need_de}.", "Darunter liegt eine versiegelte Kammer."],
                (236, 196, 72), "material",
            )  # fmt: skip
    if getattr(run, "can_cross_border", False):
        from src.parallel_worlds import BORDER_ZONE_WIDTH

        if x < BORDER_ZONE_WIDTH or x >= width - BORDER_ZONE_WIDTH:
            return describe_border(run.parallel, -1 if x < BORDER_ZONE_WIDTH else 1)
    return describe_material(world.get(x, y)) or HoverInfo("", [], kind="none")


def describe_border(parallel: int, side: int) -> HoverInfo:
    """Tooltip of the toxic world edge: what lies beyond it."""
    beyond = parallel + side
    if beyond == 0:
        target = "die Hauptwelt"
    else:
        direction = "Ost" if beyond > 0 else "West"
        target = f"Parallelwelt {direction} {abs(beyond)}"
    lines = ["Toxische Bürokratie-Barriere: tut weh, solange du drinstehst."]
    lines.append(f"Dahinter: {target}.")
    if abs(beyond) > abs(parallel):
        lines.append("Härtere Gegner, bessere Beute. Wer schon dort war, findet nichts mehr.")
    return HoverInfo("Weltrand", lines, (150, 120, 235), "material")
