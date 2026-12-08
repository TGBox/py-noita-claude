# Phase W — Classic-Rückbau (12 atomare S-Karten: `W01`–`W12`)

> Jede Karte hat die Größe **S** (`<= 60–80` geänderte Zeilen, `1` Zieldatei; schreibgeschützter Vorab-Test in `tests/spec/test_phase_w.py`).
> Ziel: Die organischen Zauber aus „Cloita Classic“ (Eiter, Talg, Sporen, Schleim, Säure, Staub, Dampf, Rauch, Wucher, Sehnen) verschwinden ganz aus dem Spiel – nicht nur aus der Beute. Bisher sind 211 von 456 Modulen nur `retired=True`.
> Bleiben: die Familien **Blut, Glut, Feuer, Knochen**; die Bibel-Module `sekret_saeure` (Säurefüllung, Bibel 06 „Organische Füllungen“) und `schleimkugel` (Klebekugel, Bibel 06 Geschosse); alle Weltmaterialien (Säure in Pfützen, Schleim usw. bleiben Materialien).
> Reihenfolge über die Abhängigkeiten: `W01`, `W02`, `W04`, `W05`, `W03`, `W06`, `W07`, `W09`, `W11`, `W10`, `W08`, `W12`.
> *(Plan-Korrektur 2026-12-01 beim Umsetzen: `W11` und `W12` nachgetragen. Nach dem Löschen ändert sich die Beute so, dass ein erzeugter Stab seine Module nicht mehr bezahlen konnte (`tests/test_run.py` rot); Kodex und Hover hatten eigene Tabellen mit „Drüse/Nerv/Sekret“.)*
> Große Ziel-Dateien (`src/spells.py` ≈ 45 KB, `src/run.py` ≈ 165 KB, `src/enemies.py` ≈ 60 KB): gezielt suchen und nur die genannten Stellen ändern, nie neu schreiben.

---

## W01 — Haftmine ohne Sporen, Klebekugel wieder im Spiel (`src/spells.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/spells.py`
- **Zu lesender Kontext:** `src/spells.py` nur die Blöcke `"sporenmine"` und `"schleimkugel"` sowie `RETIRED_KEYS` (gezielt suchen); `tests/spec/test_phase_w.py` (`-k w01`)
- **Aufgabe:**
  1. Im Block `"sporenmine"` (Name „Haftmine“) das Feld `default_material="spores"` ersatzlos streichen (alle anderen Felder bleiben, auch `splash=5` und `mine=True`).
  2. In `RETIRED_KEYS` den Eintrag `"schleimkugel"` entfernen. Die Klebekugel ist ein Basis-Modul der Bibel und behält `default_material="mucus"`.
- **Akzeptanzkriterien:**
  - `CATALOG["sporenmine"].default_material is None`; `CATALOG["schleimkugel"].retired is False` und taucht in `blocks_of_tier(...)` auf.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w01 -q && uv run pytest --ignore=tests/spec -q`

---

## W02 — Familien nur noch aus Blut, Glut, Feuer und Knochen (`src/spells.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/spells.py`
- **Zu lesender Kontext:** `src/spells.py` nur `ELEMENTS`, `_families` (gezielt suchen); `tests/spec/test_phase_w.py` (`-k w02`)
- **Aufgabe:**
  1. Ersetze das Tupel `ELEMENTS` vollständig durch genau diese vier Einträge (Reihenfolge wichtig):

     ```python
     ELEMENTS = (
         ("blood", "Blut", "blut"), ("magma", "Glut", "glut"), ("fire", "Feuer", "feuer"),
         ("bone", "Knochen", "knochen"),
     )  # fmt: skip
     ```

  2. Sonst nichts ändern: `_families()` erzeugt daraus automatisch nur noch die vier Familien samt `kern_*`/`spur_*`. `RETIRED_ELEMENTS` und `_retire` bleiben in dieser Karte stehen (Karte `W10`).
- **Akzeptanzkriterien:**
  - Kein Familien-Modul (`rarity == FAMILY_RARITY`) trägt mehr Säure, Talg, Sporen, Schleim, Eiter, Staub, Ätzdampf, Rauch, Wucherung oder Sehnen; `knochengeschoss`, `glutbombe`, `feuerwelle`, `blutnadel`, `kern_knochen` gibt es weiter.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w02 -q && uv run pytest --ignore=tests/spec -q`

---

## W04 — Startwaffen nach Bibel 06 (`src/wand.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/wand.py`
- **Zu lesender Kontext:** `src/wand.py` nur `PRESETS`; `docs/bibel/06-waffen-und-module.md` („Startwaffen“); `tests/spec/test_phase_w.py` (`-k w04`)
- **Aufgabe:** Im Tupel `PRESETS` nur Namen und zwei Modul-Schlüssel ändern, alle Werte (`mana_max` usw.) bleiben:
  1. `"Funkendrüse"` → `"Cloitas Funkenpistole"` (Module unverändert).
  2. `"Gallenwerfer"` → `"Der Matschwerfer"`, Module `("fuellung_wasser", "gallenblase", "sekret_feuer", "klumpen")` (statt `sekret_talg`).
  3. `"Nervennadel"` → `"Die Nadelapparatur"` (Module unverändert).
  4. `"Sporenschleuder"` → `"Die Dampfschleuder"`, darin `"sekret_sporen"` durch `"fuellung_dampf"` ersetzen.
- **Akzeptanzkriterien:**
  - Die vier Namen stimmen; kein Preset benutzt mehr `sekret_talg` oder `sekret_sporen`.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w04 -q && uv run pytest --ignore=tests/spec -q`

---

## W05 — Gegner schießen ohne Classic-Sekrete (`src/enemies.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/enemies.py`
- **Zu lesender Kontext:** `src/enemies.py` nur `BROOD_MOTHER` („Die Brutmutter“), `ACID_SPITTER`, `BREATH` („Der Atem“) und die Stelle `was_inhaling` (gezielt nach `sekret_` und `gallenregen` suchen); `tests/spec/test_phase_w.py` (`-k w05`)
- **Aufgabe:** Nur Modul-Schlüssel in Schussmustern ersetzen (Kreatur-Schlüssel wie `"sporenblase"` in `summon=` sind **keine** Module und bleiben):
  1. `BROOD_MOTHER.patterns`: `"sekret_wucherung"` → `"sekret_blut"`; beide `"sekret_sporen"` → `"fuellung_dampf"`.
  2. `ACID_SPITTER.patterns`: `("gallenregen",)` → `("sekret_saeure", "nadelregen")`.
  3. `BREATH.patterns`: `"sekret_sporen"` → `"fuellung_dampf"`, `"sekret_schleim"` → `"fuellung_oel"`.
  4. Beim Ausatmen des Atems (`elif was_inhaling:`): `CATALOG["sekret_sporen"]` → `CATALOG["fuellung_dampf"]`.
- **Akzeptanzkriterien:**
  - In `src/enemies.py` steht keiner der gelöschten Schlüssel aus `DELETED_HANDMADE` (Test) mehr in Anführungszeichen.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w05 -q && uv run pytest --ignore=tests/spec -q`

---

## W03 — Alte Classic-Geschosse und -Spuren löschen (`src/spells.py`)

- **Größe:** S
- **Abhängigkeiten:** `W01`, `W02`, `W05`
- **Ziel-Dateien:** `src/spells.py`
- **Zu lesender Kontext:** `src/spells.py` (die genannten `Block(...)`-Einträge gezielt suchen); `tests/spec/test_phase_w.py` (`-k w03`)
- **Aufgabe:**
  1. Lösche die kompletten `Block(...)`-Einträge (inklusive aller Zeilen bis zur schließenden Klammer und dem Komma) mit diesen Schlüsseln aus `BLOCKS`: `"gallenregen"`, `"eiterblase"`, `"sporenball"`, `"saeurepfeil"`, `"talgbombe"`, `"giftblase"`, `"schleimspur"`, `"sporenspur"`, `"eiterspur"`, `"saeurespur"`, `"talgspur"`.
  2. Nichts anderes löschen. Insbesondere bleiben `"schleimkugel"`, `"sporenmine"`, `"gallenblase"`, `"klumpen"` und alle `sekret_*`. `RETIRED_KEYS` darf die gelöschten Namen weiter enthalten (Karte `W10` räumt auf).
- **Akzeptanzkriterien:**
  - Die elf Schlüssel fehlen in `CATALOG`; das Spiel startet (`uv run pytest --ignore=tests/spec -q` grün).
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w03 -q && uv run pytest --ignore=tests/spec -q`

---

## W06 — Alte Spielstände mit gelöschten Modulen laden (`src/run.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/run.py`
- **Zu lesender Kontext:** `src/run.py` nur `restore` (gezielt nach `unknown block in a saved wand` suchen); `tests/spec/test_phase_w.py` (`-k w06`)
- **Aufgabe:** In `Run.restore` diese drei Zeilen

  ```python
  spec = WandSpec(**{**entry["spec"], "blocks": tuple(entry["spec"]["blocks"])})
  if any(key not in CATALOG for key in spec.blocks):
      raise ValueError("unknown block in a saved wand")
  ```

  ersetzen durch

  ```python
  blocks = tuple(key for key in entry["spec"]["blocks"] if key in CATALOG)
  spec = WandSpec(**{**entry["spec"], "blocks": blocks})
  ```

  Unbekannte Module (z. B. gelöschte Classic-Zauber) fallen damit still heraus, statt den Spielstand unbrauchbar zu machen. `slots` und `bag` filtern schon.
- **Akzeptanzkriterien:**
  - Ein gespeicherter Zauberstab mit einem unbekannten Schlüssel lädt ohne Fehler, der Schlüssel fehlt danach.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w06 -q && uv run pytest --ignore=tests/spec -q`

---

## W07 — Kategorien und Familien-Texte nach Bibel (`src/spells.py`)

- **Größe:** S
- **Abhängigkeiten:** `W02`
- **Ziel-Dateien:** `src/spells.py`
- **Zu lesender Kontext:** `src/spells.py` nur `class Category`, `_families` (gezielt suchen); `docs/bibel/06-waffen-und-module.md` („Kategorien“); `tests/spec/test_phase_w.py` (`-k w07`)
- **Aufgabe:**
  1. Werte von `Category` (Namen der Mitglieder bleiben!): `FORM = "Geschoss"`, `MODIFIER = "Aufsatz"`, `TRIGGER = "Zünder"`, `PAYLOAD = "Füllung"`. Der Beute-Text in `src/loot.py` (`f"{block.category.value}: …"`) zeigt dann „Geschoss: Flux-Funke“.
  2. In `_families()` alle Texte umstellen:
     - `"Die nächste Drüse trägt {stem} in sich."` → `"Das nächste Geschoss trägt {stem} in sich."`
     - `"Nächste Drüse zieht eine Spur aus {stem}."` → `"Nächstes Geschoss zieht eine Spur aus {stem}."`
     - die Stufen-Texte `f"Nächste Drüse: …"` → `f"Nächstes Geschoss: …"`
     - Zeitzünder-Namen `f"{name} Zeit-Nerv"` → `f"{name} Zeitzünder"` (also „Zuckender Zeitzünder“, „Träger Zeitzünder“, „Schlafender Zeitzünder“). Schlüssel (`nerv_zeit_15` …) bleiben.
- **Akzeptanzkriterien:**
  - Kein Familien-Modul enthält in Name oder Beschreibung noch „Drüse“, „Nerv“, „Sekret“ oder „Mutation“.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w07 -q && uv run pytest --ignore=tests/spec -q`

---

## W09 — Waffennamen nach Bibel 06 (`src/loot.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/loot.py`
- **Zu lesender Kontext:** `src/loot.py` nur `ADJECTIVES`, `NOUNS`; `docs/bibel/06-waffen-und-module.md` („Namen“); `tests/spec/test_phase_w.py` (`-k w09`)
- **Aufgabe:** Ersetze die beiden Tupel (je 12 Einträge, genau diese Reihenfolge):

  ```python
  ADJECTIVES = (
      "Geliehene", "Verbotene", "Wackelige", "Notdürftige", "Selbstgebaute", "Überladene",
      "Verfluchte", "Rostige", "Klebrige", "Leise", "Beleidigte", "Experimentelle",
  )  # fmt: skip
  NOUNS = (
      "Kanone", "Strahlenpistole", "Spritze", "Pumpe", "Schleuder", "Röhre", "Puste",
      "Knarre", "Apparatur", "Zwille", "Heizdecke", "Gießkanne",
  )  # fmt: skip
  ```

- **Akzeptanzkriterien:**
  - `generate_wand` erzeugt Namen wie „Rostige Gießkanne“.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w09 -q && uv run pytest --ignore=tests/spec -q`

---

## W10 — Alte Sekrete löschen, kein „retired“ mehr (`src/spells.py`)

- **Größe:** S
- **Abhängigkeiten:** `W03`, `W04`, `W05`, `W11`
- **Ziel-Dateien:** `src/spells.py`
- **Zu lesender Kontext:** `src/spells.py` (die `sekret_*`-Blöcke, `RETIRED_ELEMENTS`, `RETIRED_KEYS`, `_retire` gezielt suchen); `tests/spec/test_phase_w.py` (`-k w10`)
- **Aufgabe:**
  1. Lösche die `Block(...)`-Einträge `"sekret_talg"`, `"sekret_sporen"`, `"sekret_schleim"`, `"sekret_eiter"`, `"sekret_aetzdampf"`, `"sekret_staub"`, `"sekret_sehnen"`, `"sekret_knochen"`, `"sekret_wucherung"` (manche stehen in einer Zeile, manche über mehrere Zeilen).
  2. Lösche den ganzen Abschnitt ab dem Kommentar `# Cloita Classic leftovers` bis einschließlich der Zeile `BLOCKS = tuple(_retire(b) for b in BLOCKS)`: also `RETIRED_ELEMENTS`, `RETIRED_KEYS`, `_retire` und diese Zuweisung.
  3. Das Feld `retired` in der Klasse `Block` bleibt (andere Dateien filtern darauf; es ist jetzt immer `False`).
  4. Bleiben: `sekret_blut`, `sekret_saeure`, `sekret_feuer`, `sekret_rauch`, `sekret_glut` und alle `fuellung_*`.
- **Akzeptanzkriterien:**
  - Kein Modul ist mehr `retired`; außer `sekret_saeure` und `schleimkugel` trägt keins mehr ein Classic-Material; alle Ziele in `MODULE_ALIASES` existieren.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w10 -q && uv run pytest tests/spec/test_phase_a.py -k "a02 or a29" -q && uv run pytest --ignore=tests/spec -q`

---

## W08 — Handgemachte Texte ohne Drüse, Nerv, Sekret (`src/spells.py`)

- **Größe:** S
- **Abhängigkeiten:** `W03`, `W07`, `W10`
- **Ziel-Dateien:** `src/spells.py`
- **Zu lesender Kontext:** `src/spells.py` (nach `Drüse` suchen); `tests/spec/test_phase_w.py` (`-k w08`)
- **Aufgabe:** Nur `name_de`/`description_de` ändern, nie Schlüssel:
  1. `"Nächste Drüse"` → `"Nächstes Geschoss"` (überall in Beschreibungen, z. B. `zielsuche_stark`, `glutspur`, `lange_flugbahn`, `schwerkraft_stark`, `durchbohren_brand`, `doppelt_abprall`, `schadenszuwachs`, `blutspur`, `feuerspur`, `streuung`, `schwerer_schuss`).
  2. `"Die nächste Drüse mit Ladungen …"` (`unerschoepflich`) → `"Das nächste Geschoss mit Ladungen …"`.
  3. `zauber_zu_kraft`: `"… auf die nächste Drüse."` → `"… auf das nächste Geschoss."`
  4. `glutspur`: `"tropft Glutblut"` → `"tropft Glut"`.
  5. `doppelt_abprall`: Name `"Gummisehne"` → `"Gummiband"`.
- **Akzeptanzkriterien:**
  - Kein Modul enthält in Name oder Beschreibung noch „Drüse“, „Nerv“ (als Wort), „Sekret“ oder „Mutation“.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w08 -q && uv run pytest tests/spec/test_phase_g.py -k "g11 or g12 or g13" -q && uv run pytest --ignore=tests/spec -q`

---

## W11 — Gefundene Stäbe können immer eine volle Runde wirken (`src/loot.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/loot.py`
- **Zu lesender Kontext:** `src/loot.py` nur `generate_wand`; `tests/spec/test_phase_w.py` (`-k w11`)
- **Aufgabe:** In `generate_wand` direkt nach der Zeile `mana_max = max(mana_max, round(1.3 * max(CATALOG[key].mana for key in keys)))` einfügen:

  ```python
  # ... and one full round of all of them (expensive protocols are useless otherwise)
  mana_max = max(mana_max, round(sum(CATALOG[key].mana for key in keys)))
  ```

- **Akzeptanzkriterien:**
  - Jeder erzeugte Stab hat `mana_max >= Summe der Modul-Mana`; `tests/test_run.py::TestLoot` bleibt grün.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w11 -q && uv run pytest --ignore=tests/spec -q`

---

## W12 — Kodex und Hover zeigen die Kategorien nach Bibel (`src/menus.py`, `src/hover.py`)

- **Größe:** S
- **Abhängigkeiten:** `W07`
- **Ziel-Dateien:** `src/menus.py`, `src/hover.py`
- **Zu lesender Kontext:** `src/menus.py` nur `CATEGORY_DE`; `src/hover.py` nur `CATEGORY_DE`; `docs/bibel/06-waffen-und-module.md` („Kategorien“); `tests/spec/test_phase_w.py` (`-k w12`)
- **Aufgabe:**
  1. `src/menus.py` `CATEGORY_DE`: `"Geschoss"`, `"Aufsatz"`, `"Zünder"`, `"Füllung"`.
  2. `src/hover.py` `CATEGORY_DE`: `"Geschoss (was fliegt)"`, `"Aufsatz (verändert das nächste Geschoss)"`, `"Zünder (setzt die nächste Gruppe frei)"`, `"Füllung (Material, das das Geschoss bringt)"`.
- **Akzeptanzkriterien:**
  - Kodex-Zähler und Hover-Text nennen keine Drüsen, Nerven, Sekrete oder Mutationen mehr.
- **Verifikation:** `uv run pytest tests/spec/test_phase_w.py -k w12 -q && uv run pytest --ignore=tests/spec -q`

---

## Abschluss Phase W

1. `uv run pytest tests/spec -q` – alles grün (auch `test_a02`, `test_a29`).
2. Rauchtest: `uv run python -m src.main`, neues Spiel, Startwaffe heißt „Cloitas Funkenpistole“; im Rucksack-Editor tauchen keine Talg-, Eiter-, Sporen-, Schleim-, Staub-, Dampf-, Wucher- oder Sehnen-Zauber mehr auf.
3. Die alten Icons unter `assets/sprites/zauber/` (z. B. `talgkugel.png`) werden nicht mehr benutzt; sie können später gelöscht werden.
