"""Contract V11: Sample registry and stack constants (Card A04)."""

from __future__ import annotations

import colorsys
import zlib
from dataclasses import dataclass

SAMPLE_SLOTS: int = 12
SAMPLE_STACK: int = 99


@dataclass(frozen=True)
class Sample:
    key: str  # "probe_gallenstein", "probe_wucherung", ... (exakt wie in V0a)
    name: str  # Deutscher Anzeigename, z. B. "Gallenstein"
    universe_key: str  # "fleischwelt", "aktenhalde", ... oder "allgemein"
    tier: int  # 1 = gewöhnlich, 2 = selten, 3 = rar
    color: tuple[int, int, int]
    description: str


SAMPLES: dict[str, Sample] = {
    # 12 Universums-Proben (je 2 pro MVP-Universum, exakt nach Bibel Kap. 07 & V0a):
    "probe_gallenstein": Sample(
        "probe_gallenstein",
        "Gallenstein",
        "fleischwelt",
        1,
        (224, 198, 72),
        "Ausgefällter Säuresplitter aus der Fleischwelt.",
    ),
    "probe_wucherung": Sample(
        "probe_wucherung",
        "Wucherungsableger",
        "fleischwelt",
        1,
        (214, 96, 128),
        "Pulsierender Gewebe-Ableger aus der Fleischwelt.",
    ),
    "probe_stempelkissen": Sample(
        "probe_stempelkissen",
        "Stempelkissen",
        "aktenhalde",
        1,
        (88, 124, 210),
        "Mit amtlicher Stempelfarbe getränktes Kissen aus der Aktenhalde.",
    ),
    "probe_formular": Sample(
        "probe_formular",
        "Formular B-38",
        "aktenhalde",
        1,
        (228, 220, 192),
        "Dreifach gestempeltes Antragsformular aus der Aktenhalde.",
    ),
    "probe_glibberkern": Sample(
        "probe_glibberkern",
        "Glibberkern",
        "glibbria",
        1,
        (236, 98, 224),
        "Elastischer Gelatinekern aus Glibbria.",
    ),
    "probe_brauseperle": Sample(
        "probe_brauseperle",
        "Brauseperle",
        "glibbria",
        1,
        (255, 216, 84),
        "Prickelnde Brausekapsel aus der Sirupküste von Glibbria.",
    ),
    "probe_zuckerkristall": Sample(
        "probe_zuckerkristall",
        "Riesenzuckerkristall",
        "kruemelreich",
        1,
        (244, 182, 216),
        "Glasharter Zuckerkristall aus dem Krümelreich.",
    ),
    "probe_ameisenduft": Sample(
        "probe_ameisenduft",
        "Ameisenduft-Ampulle",
        "kruemelreich",
        1,
        (218, 154, 62),
        "Duftstoff-Ampulle aus dem Ameisenbau des Krümelreichs.",
    ),
    "probe_leuchtspore": Sample(
        "probe_leuchtspore",
        "Leuchtspore im Glas",
        "sporenklub",
        1,
        (124, 232, 178),
        "Biolumineszente Sporenkapsel aus dem Sporen-Klub.",
    ),
    "probe_plattennadel": Sample(
        "probe_plattennadel",
        "Plattennadel",
        "sporenklub",
        1,
        (132, 198, 255),
        "Noch vom Bass vibrierende Plattennadel aus dem Sporen-Klub.",
    ),
    "probe_glockensplitter": Sample(
        "probe_glockensplitter",
        "Glockensplitter",
        "abtei",
        1,
        (196, 178, 114),
        "Klingender Bronzesplitter aus der Versunkenen Abtei.",
    ),
    "probe_kerzenstumpf": Sample(
        "probe_kerzenstumpf",
        "Kerzenstumpf mit Gesicht",
        "abtei",
        1,
        (238, 222, 176),
        "Wasserfester Wachsstumpf aus der Versunkenen Abtei.",
    ),
    # 5 seltene / allgemeine Proben (Tier 2 & Tier 3):
    "probe_knochen": Sample(
        "probe_knochen",
        "Mark-Splitter",
        "allgemein",
        2,
        (230, 222, 200),
        "Dichter Knochensplitter starker Kreaturen.",
    ),
    "probe_aether": Sample(
        "probe_aether",
        "Äther-Flocke",
        "allgemein",
        2,
        (164, 214, 255),
        "Schwereloser Rückstand aus instabilen Zaubern.",
    ),
    "probe_schatten": Sample(
        "probe_schatten",
        "Schatten-Faden",
        "allgemein",
        2,
        (96, 74, 138),
        "Dunkle Faser aus Geheimräumen und Verliesen.",
    ),
    "probe_gold": Sample(
        "probe_gold",
        "Reingold-Korn",
        "allgemein",
        3,
        (255, 214, 70),
        "Hochreines Goldkorn aus tiefen Goldadern.",
    ),
    "probe_kern": Sample(
        "probe_kern",
        "Wächter-Kern",
        "allgemein",
        3,
        (255, 96, 132),
        "Pulsierendes Herzstück eines besiegten Wächters.",
    ),
}


# Multiverse universes (Phase J): their samples were never registered, so they
# could not be picked up (playtest 2026-12).
_MULTIVERSE_SAMPLES: tuple[tuple[str, str, str, int, str], ...] = (
    ("probe_apfel", "Kandierter Apfel", "freizeitpark", 2, "Probe aus dem Universum „Freizeitpark Endzeit“."),
    ("probe_applaus", "Konservierter Applaus", "talent_kosmos", 1, "Probe aus dem Universum „Show-Me-What-You-Got Kosmos“."),
    ("probe_bartstoppel", "Bartstoppel", "klonenberg_welt", 1, "Probe aus dem Universum „Klonenberg (Alles ist der gleiche Typ)“."),
    ("probe_blei", "Bleikugel", "kater_bunker", 2, "Probe aus dem Universum „Der Kater-nach-Weltuntergang-Bunker“."),
    ("probe_blutklumpen", "Blutklumpen", "allgemein", 2, "Seltene Probe eines Wächters."),
    ("probe_chrono", "Chrono-Sand", "uhrwerkwueste", 2, "Probe aus dem Universum „Die Uhrwerkwüste“."),
    ("probe_cocktail", "Ewiger Cocktail", "unsterblichkeits_resort", 1, "Probe aus dem Universum „Das Unsterblichkeits-Resort (Keine Konsequenzen)“."),
    ("probe_erdbeernektar", "Erdbeernektar", "pastell_hoelle", 2, "Probe aus dem Universum „Pastell-Hölle (Niedlichkeitsoverdose)“."),
    ("probe_espresso", "Espressobohne", "krawatten_planet", 2, "Probe aus dem Universum „Planet der Gestressten Krawatten“."),
    ("probe_glitzer", "Glitzerstaub", "pastell_hoelle", 1, "Probe aus dem Universum „Pastell-Hölle (Niedlichkeitsoverdose)“."),
    ("probe_heilquelle", "Heilquellwasser", "klo_paradies", 2, "Probe aus dem Universum „Das Verbotene Klo-Paradies“."),
    ("probe_karton", "Kartonfetzen", "schroedinger_kammer", 1, "Probe aus dem Universum „Schrödingers Ungeöffnete Schachtel“."),
    ("probe_kirmes_chip", "Kirmes-Chip", "freizeitpark", 1, "Probe aus dem Universum „Freizeitpark Endzeit“."),
    ("probe_klon_dna", "Klon-DNA", "klonenberg_welt", 2, "Probe aus dem Universum „Klonenberg (Alles ist der gleiche Typ)“."),
    ("probe_kondensator", "Kondensator", "spule", 2, "Probe aus dem Universum „Die Summende Spule“."),
    ("probe_konterbrause", "Konterbrause", "kater_bunker", 1, "Probe aus dem Universum „Der Kater-nach-Weltuntergang-Bunker“."),
    ("probe_krawatte", "Krawattenknoten", "krawatten_planet", 1, "Probe aus dem Universum „Planet der Gestressten Krawatten“."),
    ("probe_lebergewebe", "Lebergewebe", "anatomie_park", 2, "Probe aus dem Universum „Anatomie-Park im Riesen“."),
    ("probe_lochkarte", "Lochkarte", "kollektiv_buerokratie", 1, "Probe aus dem Universum „Kollektiv-Schwarmbürokratie“."),
    ("probe_magensaeure", "Magensäure", "anatomie_park", 1, "Probe aus dem Universum „Anatomie-Park im Riesen“."),
    ("probe_magnetit", "Magnetit", "schrott", 2, "Probe aus dem Universum „Der Große Schrott“."),
    ("probe_marmor", "Marmorsplitter", "unsterblichkeits_resort", 2, "Probe aus dem Universum „Das Unsterblichkeits-Resort (Keine Konsequenzen)“."),
    ("probe_marzipan", "Marzipanbrocken", "kuchen", 2, "Probe aus dem Universum „Die Kuchenkruste“."),
    ("probe_nelke", "Gewürznelke", "suppenmeer", 2, "Probe aus dem Universum „Das Endlose Suppenmeer“."),
    ("probe_nudel_a", "Buchstabennudel A", "suppenmeer", 1, "Probe aus dem Universum „Das Endlose Suppenmeer“."),
    ("probe_pixel", "Lose Pixel", "matroschka_simulation", 2, "Probe aus dem Universum „Matroschka-Simulation (Ebene 4)“."),
    ("probe_porzellan", "Porzellanscherbe", "klo_paradies", 1, "Probe aus dem Universum „Das Verbotene Klo-Paradies“."),
    ("probe_quanten", "Quantenschaum", "schroedinger_kammer", 2, "Probe aus dem Universum „Schrödingers Ungeöffnete Schachtel“."),
    ("probe_rost", "Rostflocke", "schrott", 1, "Probe aus dem Universum „Der Große Schrott“."),
    ("probe_spotlight", "Spotlight-Splitter", "talent_kosmos", 2, "Probe aus dem Universum „Show-Me-What-You-Got Kosmos“."),
    ("probe_spule", "Kupferspule", "spule", 1, "Probe aus dem Universum „Die Summende Spule“."),
    ("probe_tacker", "Tackerklammer", "antrags_labyrinth", 2, "Probe aus dem Universum „Die Unbeantworteten Anträge“."),
    ("probe_unruh", "Unruh", "uhrwerkwueste", 1, "Probe aus dem Universum „Die Uhrwerkwüste“."),
    ("probe_voxel", "Voxelwürfel", "matroschka_simulation", 1, "Probe aus dem Universum „Matroschka-Simulation (Ebene 4)“."),
    ("probe_wabe", "Wabenzelle", "kollektiv_buerokratie", 2, "Probe aus dem Universum „Kollektiv-Schwarmbürokratie“."),
    ("probe_zucker", "Zuckerkruste", "kuchen", 1, "Probe aus dem Universum „Die Kuchenkruste“."),
)


def _color_for(key: str) -> tuple[int, int, int]:
    hue = (zlib.crc32(key.encode()) % 360) / 360.0
    r, g, b = colorsys.hsv_to_rgb(hue, 0.55, 0.95)
    return (int(r * 255), int(g * 255), int(b * 255))


for _key, _name, _universe, _tier, _desc in _MULTIVERSE_SAMPLES:
    if _key == "probe_blutklumpen":
        SAMPLES[_key] = Sample(_key, _name, _universe, 2, (168, 32, 40), _desc)
    else:
        SAMPLES.setdefault(_key, Sample(_key, _name, _universe, _tier, _color_for(_key), _desc))


SAMPLE_ALIASES: dict[str, str] = {
    "gallenstein": "probe_gallenstein",
    "wucherung": "probe_wucherung",
    "wucherungsableger": "probe_wucherung",
    "stempelkissen": "probe_stempelkissen",
    "formular": "probe_formular",
    "formular_b38": "probe_formular",
    "glibberkern": "probe_glibberkern",
    "brauseperle": "probe_brauseperle",
    "zuckerkristall": "probe_zuckerkristall",
    "riesenzuckerkristall": "probe_zuckerkristall",
    "ameisenduft": "probe_ameisenduft",
    "leuchtspore": "probe_leuchtspore",
    "leuchtspore_im_glas": "probe_leuchtspore",
    "plattennadel": "probe_plattennadel",
    "glockensplitter": "probe_glockensplitter",
    "kerzenstumpf": "probe_kerzenstumpf",
}

SAMPLE_NAMES: dict[str, str] = {k: s.name for k, s in SAMPLES.items()}
