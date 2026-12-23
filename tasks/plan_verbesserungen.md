# Plan: Verbesserungen nach dem Spieltest Dezember 2026

Stand: 2026-12-09, Basis v2.0.4 (master `590ab31`).

Ziel: Mehr Kombinationsspaß wie in Noita bei Zaubern und Stäben, eine Werkstatt, in der man besser vergleichen kann, mehr Anreiz zum Erkunden der breiten Level und bessere Rückmeldung im Kampf.

Allgemeine Regeln (wie bisher, siehe `AGENTS.md`):

- Code und Kommentare englisch, Spieltexte deutsch (Namen max. 22 Zeichen, Beschreibungen max. 120 Zeichen).
- Neue Logik mit headless-Tests (ohne pygame). Nach jedem Schritt: `uv run ruff check .` sauber, `uv run pytest -q` grün.
- `CHANGELOG.md` und die Version in `pyproject.toml` nicht anfassen.
- Keine neuen generierten Familien-Zauber (die wurden bewusst entfernt). Alles hier ist handgemacht.

Reihenfolge: Phase 1 → 2 → 3 → 4 → 5 → 6. Phase 7 (Kartenlauf-Werkzeug) ist unabhängig und kann jederzeit dazwischen.

---

## Phase 1 – Geschosse mit eingebautem Zünder

**Warum:** Es gibt 50 Geschosse und 46 Aufsätze, aber nur 4 einzelne Zünder-Module. In Noita steckt der meiste Kombinationsspaß in Geschossen, die selbst schon einen Auslöser haben. Für Builds mit einem Zauber und vielen Aufsätzen (Knochen, Glut) bringt das am meisten.

**Heute im Code:** `Block.trigger` ist nur für `Category.TRIGGER` gedacht. In `WandDraw.group()` (`src/wand.py`) zieht eine Form nur dann Kinder, wenn unter den *vorherigen Modifikatoren* ein Zünder liegt.

### Schritte

1. **Mechanik:** In `WandDraw.group()` zählt eine Form mit eigenem `trigger` genauso wie eine Form mit vorangestelltem Zünder: Sie zieht die nächste Gruppe als `children`. Der Zündzeitpunkt kommt aus `form.trigger`, sonst wie bisher aus dem Zünder-Modul. Wenn beides da ist, gewinnt der Zünder-Modul (nur ein Kind-Satz, keine doppelte Gruppe).
2. **Projektile:** In `src/projectiles.py` prüfen, dass `Trigger.IMPACT`, `TIMER`, `END` und `WET` auch dann auslösen, wenn der Zünder an der Form hängt. Die Rekursionsgrenze `MAX_RECURSION_DEPTH` gilt unverändert.
3. **Neue Module in `src/spells.py`** (Kategorie Geschoss, Werte vom Basis-Geschoss, Flux +3 bis +5):

   | Schlüssel | Name | Basis | Zünder |
   | --- | --- | --- | --- |
   | `funke_ausloeser` | Funke mit Auslöser | Flux-Funke | Aufprall |
   | `funke_zeit` | Funke mit Zeitauslöser | Flux-Funke | Zeit |
   | `funke_ablauf` | Funke mit Ablaufauslöser | Flux-Funke | Ende |
   | `knochenraspel_ausloeser` | Knochenraspel+Auslöser | Knochenraspel | Aufprall |
   | `glutpfeil_ausloeser` | Glutpfeil mit Auslöser | Glutpfeil | Aufprall |
   | `glutlanze_zeit` | Glutlanze mit Zeitzünder | Glutlanze | Zeit |
   | `flux_rakete_ausloeser` | Rakete mit Auslöser | Flux-Rakete | Aufprall |
   | `energiekugel_ablauf` | Energiekugel+Ablauf | Energiekugel | Ende |
   | `kreissaege_ausloeser` | Kreissäge mit Auslöser | Kreissäge | Aufprall |
   | `mikrofunke_zeit` | Mikrofunke mit Zeitzünder | Mikrofunke | Zeit |

4. **Beute und Händler:** Die neuen Module in `random_block()` (`src/loot.py`) aufnehmen. Ab Stufe 2 häufiger, damit sie in den ersten Universen nicht zu früh kommen.
5. **Anzeige:** Tooltip und Archiv zeigen „Zünder: Aufprall / Zeit / Ende“. Icon: Geschoss-Icon mit kleinem goldenen Zünder-Punkt in der Ecke (`src/icons.py`).

### Abnahme

- Test: Stab `[funke_ausloeser, glutpfeil]` erzeugt einen Shot mit einem Kind `glutpfeil`.
- Test: `[aufschlagzuender, funke_zeit, glutpfeil]` erzeugt genau einen Kind-Satz.
- Test: Eine Kette aus 20 Auslöser-Geschossen bleibt in der Rekursionsgrenze und stürzt nicht ab.
- Spieltest: Glutlanze mit Zeitzünder plus drei Aufsätze fühlt sich wie eine Kettenreaktion an.

---

## Phase 2 – „Immer wirkend“ auf Stäben

**Warum:** Gefundene Stäbe unterscheiden sich heute nur durch Werte und Inhalt. Ein fest eingebautes Modul macht jeden Fund interessant und bringt neue Build-Ideen.

### Schritte

1. **Datenmodell:** `WandSpec` bekommt `always_cast: tuple[str, ...] = ()` (max. 2). Speichern und Laden in Run und Spielstand ergänzen; alte Spielstände laden ohne Feld.
2. **Mechanik:** In `WandDraw` werden die Immer-wirkend-Module bei jedem Wurf zusätzlich gewirkt, ohne Flux und ohne Ladungen. Aufsätze wirken auf die erste gezogene Gruppe. Geschosse feuern als eigene Gruppe mit.
3. **Erzeugung:** `generate_wand()` (`src/loot.py`): Chance je Stufe (Stufe 1: 0 %, 2: 10 %, 3–4: 20 %, 5–6: 30 %). Gezogen wird aus einer handverlesenen Liste: z. B. Zielsuchkopf, Brandsatz, Gummierung, Sprengladung, Turbo, Glutspur, Mikrofunke, Funke mit Auslöser. Keine Atombomben, keine „Zauber zu …“.
4. **Werkstatt:** Immer-wirkend lässt sich nicht herausnehmen oder ändern. Im Stab-Panel als eigene Zeile über den Plätzen, mit Rahmen in Gold.
5. **Preis:** `wand_price()` +40 Gold je Immer-wirkend-Modul.

### Abnahme

- Test: Stab mit `always_cast=("brandsatz",)` und `[funke]` erzeugt einen Shot mit Brandsatz, ohne zusätzlichen Flux.
- Test: Speichern und Laden behält `always_cast`.
- Test: Stufe 1 erzeugt nie Immer-wirkend (1000 Seeds).

---

## Phase 3 – Neue Aufsätze für Builds mit einem Zauber

**Warum:** Du spielst meist einen Zauber mit vielen Aufsätzen. Dafür fehlen Aufsätze, die die Flugbahn und das Treffverhalten verändern.

### Schritte

1. **Bahn-Aufsätze** (je ein Feld in `Block` und die Wirkung in `src/projectiles.py`):

   | Schlüssel | Name | Wirkung |
   | --- | --- | --- |
   | `kreisbahn` | Kreisbahn | Geschoss kreist um die Abschussstelle, Radius wächst langsam |
   | `spirale` | Spirale | Geschoss fliegt in einer Korkenzieher-Bahn |
   | `pingpong` | Ping-Pong | Fliegt nach halber Lebenszeit zurück |
   | `phasenfeld` | Phasenfeld | Fliegt in Abständen kurz durch Wände |
   | `kurzsucher` | Kurzsucher | Starke Zielsuche, aber nur auf kurze Distanz (80 px) |

2. **Treffer-Aufsätze:**

   | Schlüssel | Name | Wirkung |
   | --- | --- | --- |
   | `kettenzauber` | Kettenzauber | Beim Treffer springt das Geschoss auf den nächsten Gegner (1×) |
   | `nassschaden` | Nasskritisch | Doppelter Schaden gegen Nasse |
   | `schockkritisch` | Schockkritisch | Doppelter Schaden gegen elektrisch Geladene |

3. **Knochen- und Glut-Aufsätze:**

   | Schlüssel | Name | Wirkung |
   | --- | --- | --- |
   | `knochenschauer` | Knochenschauer | Beim Treffer 3 kleine Knochensplitter in Flugrichtung |
   | `nachbrennen` | Nachbrennen | Getroffene brennen doppelt so lange |
   | `glutpfuetze` | Glutpfütze | Am Ende bleibt eine kleine Glutpfütze liegen |

4. **Balance:** Flux und Verzögerung so setzen, dass ein Stab mit 1 Geschoss und 5 Aufsätzen noch dauerhaft feuern kann (siehe Phase 4, Vorschau).

### Abnahme

- Je Aufsatz ein Test, der die Wirkung misst (Position nach t Sekunden, Schaden, Anzahl Splitter).
- Kreisbahn und Spirale verlassen nicht den Simulationsbereich und enden nach ihrer Lebenszeit.

---

## Phase 4 – Werkstatt: Stab-Vorschau und Vergleich

**Warum:** Bei vielen Aufsätzen kostet das Ausprobieren viel Zeit. Am Händler fehlt der direkte Vergleich.

### Schritte

1. **Auswertung (ohne Grafik):** Neue Funktion `evaluate_wand(spec) -> WandStats` in `src/wand.py` (oder `src/workshop_stats.py`, falls dort passender). Sie simuliert 10 s Dauerfeuer mit `WandDraw` und liefert:
   - Schaden pro Sekunde (direkter Schaden plus Explosionsschaden grob geschätzt),
   - Flux pro Durchgang und Flux-Bilanz pro Sekunde,
   - „feuert endlos“ ja/nein (Flux sinkt in 10 s nicht auf 0),
   - Würfe pro Sekunde, Ladungen, die leer werden.
2. **Anzeige im Stab-Panel:** Werte unter dem Stab, Endlos-Hinweis grün oder rot. Aktualisiert sich bei jeder Umbau-Aktion.
3. **Vergleich am Händler:** Beim Darüberfahren über einen Stab auf dem Sockel stehen die Werte neben dem aktuell gehaltenen Stab, mit grünen und roten Pfeilen je Wert (Flux, Regeneration, Verzögerung, Nachladen, Plätze, Streuung, Schaden pro Sekunde).

### Abnahme

- Test: `evaluate_wand` für die Startwaffen liefert feste, plausible Werte (Schnappschuss).
- Test: Ein Stab mit zu teuren Aufsätzen meldet „feuert nicht endlos“.
- Die Auswertung braucht unter 5 ms pro Stab.

---

## Phase 5 – Erkundung und Kampf-Rückmeldung

### 5a – Parallelwelten zu Fuß

**Heute im Code:** `src/parallel_worlds.py` enthält `ParallelWorldManager` (Randgefahr, `enter_parallel` nach Westen oder Osten, +50 % Leben, mehr Beute), ist aber in `src/run.py` nicht angeschlossen.

1. In `Run` anschließen: Wer am linken oder rechten Weltrand durch die Randzone läuft, betritt die Parallelwelt in dieser Richtung (Ladebildschirm, gespiegelte Welt, stärkere Gegner, bessere Beute).
2. Randzone sichtbar machen (flackernder Rand, Mauszeiger-Text) und Schaden nur so hoch, dass der Durchgang gerade noch geht.
3. Entscheiden: Wackelportal entfernen oder als zweiten Weg behalten (offene Frage an den Nutzer).
4. Speichern und Laden mit `parallel_index`.

### 5b – Kleine Geheimnisse am Rand

1. Je Universum 2–3 verschlossene Kammern in den äußeren Bereichen (`src/universes/features.py`): Modulkiste, Goldhaufen oder ein Rätsel mit Flüssigkeit (Kammer öffnet sich, wenn das richtige Material eine Platte berührt).
2. Generator-Test: Die Kammern liegen immer erreichbar (Wegsuche) und nicht in der Startzone.

### 5c – Treffer-Rückmeldung

1. **Schadenszahlen** über getroffenen Gegnern (kurz, steigen auf, Farbe nach Schadensart; Takt-Treffer im Sporenklub in einer eigenen Farbe). In den Optionen abschaltbar.
2. **Lebensleiste beim Darüberfahren** mit der Maus (`src/hover.py`) und für 2 s nach einem Treffer.
3. **Schwächen-Symbole** im Mauszeiger-Text (Feuer, Strom, Wasser).

### Abnahme

- Test: Gang durch den rechten Rand erhöht `parallel_index` um 1 und erzeugt eine andere Welt mit demselben Basis-Seed.
- Test: Schadenszahlen werden erzeugt und nach ihrer Lebenszeit entfernt.
- Spieltest: Der Rand ist als Weg erkennbar, ohne dass Klonita es erklären muss.

---

## Phase 6 – Sprites überarbeiten

Die jetzigen Figuren, Kreaturen und Bosse sind nur MVP-Platzhalter.

1. Ein Universum nach dem anderen: Einheimische, große Kreatur, Zwischengegner, Händler.
2. Je Universum mit `tools/` einen Kontaktbogen (1×, 4×, dunkel, hell, gedimmt) und einen Silhouettenbogen erzeugen; der Nutzer gibt frei.
3. Danach Cloita, Klonita und die bösen Ichs.
4. Regeln aus der Bibel, Kapitel 01: Kontur, Licht von links oben, Ausholen mit Farbakzent, Silhouetten-Test.

---

## Phase 7 – Kartenlauf-Werkzeug absichern (unabhängig)

Für den unbeaufsichtigten Ollama-Lauf:

1. Zeitlimit je Karte, danach Abbruch und Zweig verwerfen.
2. Rote Tests oder Ruff-Fehler: Karte als fehlgeschlagen markieren, nicht in `ollama-card-run` mergen, mit der nächsten Karte weitermachen.
3. Höchstens N Wiederholungen je Karte.
4. Zusammenfassung am Ende (`tasks/kartenlauf/logs/`): welche Karten durch, welche fehlgeschlagen, mit Grund.

---

## Entscheidungen (2026-12-09)

- Das Wackelportal ist entfernt; Parallelwelten erreicht man nur noch zu Fuß über den Weltrand.
- Schadenszahlen sind standardmäßig an (Option „Schadenszahlen“).
- Stäbe mit „Immer wirkend“ gibt es als Fund und beim Händler.

## Umsetzungsstand (2026-12-09)

- **Phase 1–5, 7: umgesetzt**, Tests in `tests/test_plan_verbesserungen.py` und `tests/test_kartenlauf_safety.py`.
- Abweichungen von den Plan-Tabellen:
  - `knochensplitter` war als Schlüssel schon vergeben (Schrotladung): der neue Aufsatz heißt **Knochenschauer** (`knochenschauer`).
  - `brandkritisch` gab es schon als **Brandopfer**: statt dessen **Schockkritisch** (`schockkritisch`, doppelter Schaden gegen elektrisch Geladene).
  - Schadenszahlen, die Option dafür und die Lebensleiste im Tooltip gab es schon. Neu: Farbe nach Schadensart (Feuer, Strom, Säure, Explosion, Takt), Lebensleiste 2 s nach einem Treffer, Schwäche/Widerstand im Tooltip.
  - Parallelwelten: Der Weg über den Rand führt in **dasselbe** Universum (bzw. dieselbe Tiefe) eine Welt weiter, nicht in einen neuen Lauf. Zurücklaufen führt heim. Gegen Farmen: Eine schon besuchte Welt hat beim Wiederkommen keine Beute mehr, Erinnerungssplitter gibt es nur in der Hauptwelt.
  - Randkammern entstehen nur in festem Gestein (sie dürfen keine Gänge zuschneiden); wo am Rand kaum Fels ist (Inseln), rücken sie bis 30 % der Breite nach innen.
- **Phase 6: Einheimische aller sechs Universen neu gezeichnet** (Pilot Aktenhalde am 2026-12-09 freigegeben): 22 Kreaturen als Pixelraster in `tools/sprites_natives.py` (Aktenfresser und Stempler in `tools/sprites_rework.py`), Kontaktbögen alt/neu in `tasks/kartenlauf/tmp/kontakt_<universum>.png`. Am 2026-12-22 folgten Trampolinwal, Kirchenkrake, Glibberkuh und die sechs Unter-Zwischenbosse (`tools/sprites_large.py`, aus Schichten mit eigener Kontur). Am selben Tag folgten die sechs Bosse (`tools/sprites_rulers.py`) sowie böse Ichs, Ober-Cloita, Händler und Klonita (`tools/sprites_people.py`). Am 2026-12-23 folgten Behörden-Agenten, Ratsmitglied, die vier Werkstatt-Stationen und die Trainingspuppe (`tools/sprites_office.py`). In alter Machart sind nur noch Bögen, die im Spiel nicht vorkommen (Warden, alte Stationen, Props der Einzel-Generatoren).
- **Animationen (2026-12-22):** Das Spiel zeigte von jeder Kreatur nur das erste Ruhebild. Laufen, Ausholen und Angriff werden jetzt abgespielt (`creature_animator` in `src/rendering.py`). Cloita wird aus ihrem Sprite-Bogen gezeichnet statt als alte graue Figur.
- **Gelände (2026-12-22):** Alle sechs Universen haben einen eigenen, waagerechten Aufbau (Bibel, Kapitel 03, „Grundriss“).
