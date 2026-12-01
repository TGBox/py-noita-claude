# Phase X — Noita-Zauber: Atombomben, griechische Protokolle, Fundraten (12 atomare S-Karten: `X01`–`X12`)

> Jede Karte hat die Größe **S** (`<= 60–80` geänderte Zeilen, `1` Zieldatei; schreibgeschützter Vorab-Test in `tests/spec/test_phase_x.py`).
> Ausgangslage: `atombombe`, `zauber_zu_bomben`, die Teiler und die Protokolle Alpha, Gamma, Tau, Omega, Zeta, Mu gibt es schon (Phase H, `src/weapon_parts_expansion.py`, Auswertung in `src/wand.py` `_apply_protocol`). Sie sind aber selten, die Atombombe ist zu klein, und es fehlen Phi, Sigma und die Giga-Atombombe.
> Ziel: Atombomben wie in Noita (Krater größer als der Bildschirm, Feuer, Blitz), die fehlenden griechischen Buchstaben, Verhalten näher an Noita, und tiefer im Lauf deutlich häufiger seltene Module.
> Große Ziel-Dateien (`src/run.py`, `src/main.py`, `src/spells.py`): gezielt suchen, nur die genannten Stellen ändern.

---

## X01 — `World.explode` kann einen Ring sprengen (`src/world.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/world.py`
- **Zu lesender Kontext:** `src/world.py` nur `explode`; `tests/spec/test_phase_x.py` (`-k x01`)
- **Aufgabe:** Neue Signatur `def explode(self, cx: int, cy: int, radius: int, inner: int = 0, final: bool = True) -> int:` (alte Aufrufe bleiben gültig).
  1. Direkt vor der Schleife `skip = inner * inner`; als erste Zeile in der Schleife `for dx, dy in disc_offsets(radius):` → `if skip and dx * dx + dy * dy < skip: continue`. So bleibt alles innerhalb von `inner` unberührt.
  2. Den Feuerrand (`elif current == AIR and dist2 > outer and rnd() < 0.12:`) nur noch, wenn `final` gilt: `elif final and current == AIR and …`.
  3. Am Ende: `if not final: return destroyed`, sonst wie bisher `return destroyed + self.crumble_loose(cx, cy, radius + 2)`.
- **Akzeptanzkriterien:**
  - `explode(60, 60, 30, inner=15, final=False)` lässt den Kern (< 14) stehen und räumt den Ring 18–26 weitgehend leer.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x01 -q && uv run pytest --ignore=tests/spec -q`

---

## X02 — Große Explosionen breiten sich über mehrere Bilder aus (`src/projectiles.py`)

- **Größe:** S
- **Abhängigkeiten:** `X01`
- **Ziel-Dateien:** `src/projectiles.py`
- **Zu lesender Kontext:** `src/projectiles.py` nur Konstanten oben, `ProjectileSystem.__init__`, `clear`, `update`, `_end`; `tests/spec/test_phase_x.py` (`-k x02`)
- **Aufgabe:** Eine Atombombe soll nicht in einem Bild 40 000 Zellen sprengen (Ruckler), sondern als Druckwelle in Ringen wachsen.
  1. Konstanten: `BIG_BLAST = 40` und `RING_STEP = 14`.
  2. `__init__`: `self.pending_blasts: list[list[int]] = []` (Einträge `[cx, cy, radius, done]`); `clear()` leert die Liste ebenfalls.
  3. `_end`: Ist `p.blast >= BIG_BLAST` (und `hit or p.fused`), wird statt `world.explode(...)` und `Blast(...)` nur `self.pending_blasts.append([x, y, p.blast, 0])` gemacht. Kleinere Explosionen bleiben genau wie bisher (sofort).
  4. Neue Methode `_step_big_blasts(self, world)` und Aufruf in `update` direkt vor `return self._blasts`: Für jeden Eintrag `r1 = min(radius, done + RING_STEP)`, dann `world.explode(cx, cy, r1, inner=done, final=r1 == radius)`, `done = r1`. Ist `r1 == radius`, kommt `Blast(cx, cy, radius)` in `self._blasts` (erst dann gibt es Schaden, Rückstoß und Wackeln im Spiel) und der Eintrag fällt aus der Liste.
- **Akzeptanzkriterien:**
  - Im Bild des Aufschlags liefert `update` keine `Blast`; einige Bilder später genau eine mit dem vollen Radius. Ein Flux-Funke explodiert weiter sofort.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x02 -q && uv run pytest --ignore=tests/spec -q`

---

## X03 — Atombombe wie in Noita (`src/spells.py`)

- **Größe:** S
- **Abhängigkeiten:** `X02`
- **Ziel-Dateien:** `src/spells.py`
- **Zu lesender Kontext:** `src/spells.py` nur der Block `"atombombe"` in `NOITA_BLOCKS`; `tests/spec/test_phase_x.py` (`-k x03`)
- **Aufgabe:** Im Block `"atombombe"` ändern: `damage=150`, `blast=110`, `splash=12`, neu `default_material="fire"`; `description_de="Genau eine. Reißt einen Krater größer als der Bildschirm und setzt alles in Brand. Lauf."` Alles andere (`mana=200`, `uses=1`, `cast_delay`, `speed`, `gravity`, `lifetime`) bleibt.
- **Akzeptanzkriterien:**
  - Die Werte stimmen; `rarity_tier` bleibt 3.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x03 -q && uv run pytest --ignore=tests/spec -q`

---

## X04 — Giga-Atombombe (`src/spells.py`)

- **Größe:** S
- **Abhängigkeiten:** `X03`
- **Ziel-Dateien:** `src/spells.py`
- **Zu lesender Kontext:** `src/spells.py` nur `NOITA_BLOCKS` (Block `"atombombe"`) und `TIER3_BLOCKS`; `tests/spec/test_phase_x.py` (`-k x04`)
- **Aufgabe:**
  1. Direkt nach dem Block `"atombombe"` in `NOITA_BLOCKS` einfügen:

     ```python
     Block(
         "giga_atombombe", "Giga-Atombombe (L1)", Category.FORM, mana=400, cast_delay=2.0, uses=1,
         description_de="Wie die Atombombe, nur mit Absicht. Ein einziger Schuss.",
         damage=300, speed=160, gravity=120, lifetime=6.0, blast=170, splash=20,
         default_material="fire", rarity=0.08,
     ),
     ```

  2. `"giga_atombombe"` in `TIER3_BLOCKS` aufnehmen (neben `"atombombe"`).
- **Akzeptanzkriterien:**
  - `CATALOG["giga_atombombe"]` existiert, Stufe 3, größerer Radius als die Atombombe.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x04 -q && uv run pytest tests/spec/test_phase_a.py -k a02 -q && uv run pytest --ignore=tests/spec -q`

---

## X05 — Bildschirmblitz und starkes Wackeln (`src/main.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/main.py`
- **Zu lesender Kontext:** `src/main.py` nur `SHAKE_DECAY`, `Game.__init__` (`self.shake = 0.0`), die Stelle `self.shake = max(0.0, self.shake - SHAKE_DECAY * dt)`, `_on_blast`, `draw` bis `scaled = pygame.transform.scale(`; `tests/spec/test_phase_x.py` (`-k x05`)
- **Aufgabe:**
  1. Konstanten neben `SHAKE_DECAY`: `BIG_FLASH_RADIUS = 60` und `FLASH_DECAY = 2.5  # 1/s`.
  2. `__init__`: `self.flash = 0.0` neben `self.shake = 0.0`.
  3. Neben dem Abklingen des Wackelns: `self.flash = max(0.0, self.flash - FLASH_DECAY * dt)`.
  4. `_on_blast`: `big = blast.radius >= BIG_FLASH_RADIUS`; bei `big` → `self.flash = 1.0`. Wackeln: Obergrenze `14.0 if big else 6.0` statt fest `6.0` (nur wenn `self.options.shake`, wie bisher).
  5. `draw`: direkt vor `scaled = pygame.transform.scale(self.canvas, …)` bei `self.flash > 0` einen weißen Schleier über `self.canvas` legen: `veil = pygame.Surface(self.canvas.get_size())`, `veil.fill((255, 250, 235))`, `veil.set_alpha(int(220 * self.flash))`, `self.canvas.blit(veil, (0, 0))`.
- **Akzeptanzkriterien:**
  - Kleine Explosionen: kein Blitz, Wackeln höchstens 6; Atombombe: Blitz 1.0, Wackeln über 6; der Blitz klingt in `update` ab; `draw()` läuft.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x05 -q && uv run pytest --ignore=tests/spec -q`

---

## X06 — Alpha und Gamma kopieren auch Aufsätze; leere Protokolle ziehen weiter (`src/wand.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/wand.py`
- **Zu lesender Kontext:** `src/wand.py` nur `_Draw.group`, `_Draw._eval_block_free`, `_Draw._apply_protocol`; `tests/spec/test_phase_x.py` (`-k x06`); `tests/spec_erweiterung/test_phase_m_balance.py` (Rekursionsbremse muss grün bleiben)
- **Aufgabe:**
  1. In `group()` die Zeile `return self._apply_protocol(block, modifiers, depth)` ersetzen durch:

     ```python
     copied = self._apply_protocol(block, modifiers, depth)
     if copied or self.cutoff_triggered:
         return copied
     continue  # nothing to copy (Zeta without a second wand, ...): draw on
     ```

  2. In `_eval_block_free()` direkt vor `if block.split_count > 0:` einfügen: Ist der kopierte Block ein Aufsatz, eine Füllung oder ein Zünder (also weder Geschoss noch Protokoll noch Splitter noch Mehrfachwurf), wirkt er wie in Noita auf das nächste gezogene Geschoss:

     ```python
     if not block.split_count and not block.multicast:
         return self.group((*modifiers, block), depth)
     ```

- **Akzeptanzkriterien:**
  - `beschleunigung, proto_alpha, funke` → ein Funke mit zweimal Beschleunigung; `proto_gamma, funke, beschleunigung` → Funke mit Beschleunigung; `proto_zeta, funke` ohne zweite Waffe → Funke; Alpha, das sich selbst kopiert, bricht weiter mit leerem Wurf ab.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x06 -q && uv run pytest --ignore=tests/spec -q`

---

## X07 — Omega beendet die Runde nicht (`src/wand.py`)

- **Größe:** S
- **Abhängigkeiten:** `X06`
- **Ziel-Dateien:** `src/wand.py`
- **Zu lesender Kontext:** `src/wand.py` nur `_Draw._apply_protocol` (Zweig `if proto == "omega":`); `tests/spec/test_phase_x.py` (`-k x07`)
- **Aufgabe:** Im Omega-Zweig die zwei Zeilen `self.drawn = len(self.blocks)` und `self.index = len(self.blocks)` löschen. Wie in Noita feuert Omega Kopien aller Geschosse, danach geht der Stab normal weiter (die Originale kommen in den nächsten Würfen).
- **Akzeptanzkriterien:**
  - `proto_omega, funke, nadel`: 1. Wurf Funke + Nadel, 2. Wurf Funke, 3. Wurf Nadel.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x07 -q && uv run pytest --ignore=tests/spec -q`

---

## X08 — Seltene Module tiefer häufiger, Stäbe immer bezahlbar (`src/loot.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/loot.py`
- **Zu lesender Kontext:** `src/loot.py` nur `KNOWN_BONUS`, `random_block`, `generate_wand`; `tests/spec/test_phase_x.py` (`-k x08`)
- **Aufgabe:**
  1. Konstante `RARE_DEPTH_BONUS = 0.6` neben `KNOWN_BONUS`.
  2. `random_block(rng, category=None, favoured=(), level: int = 1)`: Das Gewicht eines Moduls mit `rarity_tier == 3` zusätzlich mal `1 + RARE_DEPTH_BONUS * (max(1, level) - 1)`. Ohne `level` bleibt alles wie bisher.
  3. `generate_wand`: beide `random_block`-Aufrufe bekommen `level=level`.
  4. `generate_wand`: nach der Zeile `mana_max = max(mana_max, round(1.3 * max(...)))` zusätzlich `mana_max = max(mana_max, round(sum(CATALOG[key].mana for key in keys)))` – ein gefundener Stab kann immer eine volle Runde wirken (sonst sind Stäbe mit teuren Protokollen nutzlos).
  5. In `cocoon_loot` und in `place_loot` die Aufrufe `random_block(rng)` (ohne Kategorie) zu `random_block(rng, level=level)` machen. Der erste Geschoss-Fund am Start (`random_block(rng, Category.FORM)` in `place_loot`) bleibt unverändert.
- **Akzeptanzkriterien:**
  - Auf Stufe 6 kommen Stufe-3-Module mindestens doppelt so oft wie auf Stufe 1; jeder erzeugte Stab hat `mana_max >= Summe der Modul-Mana`.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x08 -q && uv run pytest --ignore=tests/spec -q`

---

## X09 — Laden, Schatzkammer und Beute geben die Tiefe weiter (`src/run.py`)

- **Größe:** S
- **Abhängigkeiten:** `X08`
- **Ziel-Dateien:** `src/run.py`
- **Zu lesender Kontext:** `src/run.py` nur die `random_block(`-Aufrufe (gezielt suchen; es sind fünf); `tests/spec/test_phase_x.py` (`-k x09`)
- **Aufgabe:**
  1. Laden im Heiligtum (`key = random_block(self.rng, favoured=self.favoured_blocks)`): zusätzlich `level=level` (die Variable `level = self.depth_index + 2` steht direkt darüber).
  2. `_fill_vault(index)`: beide `random_block(self.rng)` → `random_block(self.rng, level=index + 3)`.
  3. Verstecke (`_fill_caches`) und Kreatur-/Boss-Beute: `random_block(self.rng)` → `random_block(self.rng, level=self.depth_index + 1)`.
- **Akzeptanzkriterien:**
  - Im Heiligtum nach Tiefe 3 und in der Schatzkammer von Tiefe 2 wird mit `level=5` gezogen.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x09 -q && uv run pytest --ignore=tests/spec -q`

---

## X10 — Händler bieten ab Stufe 2 ein seltenes Modul an (`src/traders.py`)

- **Größe:** S
- **Abhängigkeiten:** keine
- **Ziel-Dateien:** `src/traders.py`
- **Zu lesender Kontext:** `src/traders.py` nur `generate_offers`; `tests/spec/test_phase_x.py` (`-k x10`)
- **Aufgabe:** In `generate_offers` direkt nach der Auswahl von `chosen_keys` (vor `sample_cost`):

  ```python
  rare = [k for k in candidates if BLOCKS[k].rarity_tier == 3]
  if stage >= 2 and rare and not any(BLOCKS[k].rarity_tier == 3 for k in chosen_keys):
      chosen_keys[0] = rng.choice(rare)
  ```

  Der Preis ergibt sich wie bisher aus `module_price(block.rarity_tier, …)`.
- **Akzeptanzkriterien:**
  - Krümel-Karl (alles) und der DJ (nur Geschosse) haben ab Stufe 2 immer mindestens ein Stufe-3-Modul im Angebot; der DJ weiter nur Geschosse.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x10 -q && uv run pytest --ignore=tests/spec -q`

---

## X11 — Protokolle Phi und Sigma, Protokolle häufiger (`src/weapon_parts_expansion.py`)

- **Größe:** S
- **Abhängigkeiten:** `X06`, `X08`
- **Ziel-Dateien:** `src/weapon_parts_expansion.py`
- **Zu lesender Kontext:** `src/weapon_parts_expansion.py`; `tests/spec/test_phase_x.py` (`-k x11`)
- **Aufgabe:**
  1. `EXPANSION_BLOCK_KEYS`: nach `"proto_mu"` die Schlüssel `"proto_phi"` und `"proto_sigma"` (dann 21 Einträge).
  2. In `build_expansion_blocks` nach dem Block `"proto_mu"` zwei Blöcke im gleichen Stil:
     - `"proto_phi"`, `"Protokoll Phi"`, `MODIFIER`, `mana=70`, `rarity=0.3`, `rarity_tier=3`, `copy_protocol="phi"`, `description_de="Kopiert alle Geschosse der Waffe auf einmal, ohne Ladungen zu verbrauchen."`
     - `"proto_sigma"`, `"Protokoll Sigma"`, `MODIFIER`, `mana=55`, `rarity=0.3`, `rarity_tier=3`, `copy_protocol="sigma"`, `description_de="Kopiert alle stehenden Geschosse der Waffe: Minen, Todeskreuze und andere Langsame."`
  3. `rarity` der Protokolle Alpha, Gamma, Tau, Omega, Zeta, Mu von 0.12–0.15 auf `0.3`.
- **Akzeptanzkriterien:**
  - Beide neuen Protokolle stehen im Katalog (Stufe 3); alle `proto_*` haben `rarity >= 0.25`. Bis `X12` kopieren Phi/Sigma noch nichts (dank `X06` zieht der Stab einfach weiter).
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x11 -q && uv run pytest tests/spec_erweiterung -q && uv run pytest --ignore=tests/spec -q`

---

## X12 — Phi kopiert alle Geschosse, Sigma alle stehenden (`src/wand.py`)

- **Größe:** S
- **Abhängigkeiten:** `X11`
- **Ziel-Dateien:** `src/wand.py`
- **Zu lesender Kontext:** `src/wand.py` nur Konstanten oben und `_Draw._apply_protocol`; `tests/spec/test_phase_x.py` (`-k x12`)
- **Aufgabe:**
  1. Unter `MAX_SHOTS_PER_CAST`: `STATIC_SPEED = 60.0` und

     ```python
     def is_static_form(block: Block) -> bool:
         """Mines and slow forms count as "static" for Protocol Sigma."""
         return block.category is Category.FORM and (block.mine or block.speed <= STATIC_SPEED)
     ```

  2. In `_apply_protocol` vor dem Zweig `if proto == "zeta":` einen Zweig für `"phi"` und `"sigma"`: über `self.order` laufen und für jedes Geschoss (`Category.FORM`; bei Sigma nur `is_static_form`) `Shot(cand, tuple(modifiers), [])` sammeln; zurück `shots[:MAX_SHOTS_PER_CAST]`. Keine Ladungen verbrauchen, den Stapel nicht weiterschieben.
- **Akzeptanzkriterien:**
  - `proto_phi, funke, nadel, atombombe` → drei Schüsse, die Atombombe behält ihre Ladung; `proto_sigma, funke, todeskreuz, sporenmine` → Todeskreuz und Haftmine.
- **Verifikation:** `uv run pytest tests/spec/test_phase_x.py -k x12 -q && uv run pytest --ignore=tests/spec -q`

---

## Abschluss Phase X

1. `uv run pytest tests/spec -q` – alles grün.
2. Rauchtest im echten Spiel (Sandbox oder Werkstatt): Atombombe auf den Boden – der Krater wächst sichtbar über einige Bilder, der Bildschirm blitzt weiß und wackelt, ringsum brennt es. Giga-Atombombe einmal testen (vorher weit weglaufen). Phi mit drei Geschossen, Sigma mit Haftmine + Todeskreuz, Omega mehrmals hintereinander.
3. Zauber-Icons der neuen Module: `uv run python -c "from tools.sprites_items import build_spell_icon_sheets; build_spell_icon_sheets()"` (im Spiel werden Icons ohnehin aus `src/icons.py` gezeichnet).
