"""The inventory screen: look into the bag anywhere, rebuild augmentations in a sanctum.

Everything is drag and drop: blocks between slots, a wand by its grip (to reorder or
throw it away), flasks between their places. Dropping something on the "Löschen"
field destroys it (a right click only while the delete switch is on), outside the panel throws it into the world. A click
on a grip or a flask takes it into your hand.
"""

from __future__ import annotations

import time

import pygame

from src import spell_filter as spell_filter_store
from src import ui
from src.editor_layout import Layout, hit_any, layout
from src.hover import HoverInfo, block_lines, compare, wand_values
from src.hud import draw_flask_icon
from src.inventory import BAG_SIZE, SORT_MODES, spec_of
from src.spells import CATALOG
from src.wand import evaluate_wand

NOTICE_TIME = 2.5
DOUBLE_CLICK = 0.35  # seconds between two clicks of a double click
SLOT_BACK = (34, 18, 22)
SLOT_EDGE = (82, 40, 46)
LOCKED = (0, 0, 0, 110)


class WandEditor:
    def __init__(self) -> None:
        self.open = False
        self.dragging: tuple[str, object] | None = None
        self.notice = ""
        self.notice_time = 0.0
        # Sandbox: a spell book with every known block that can be dragged into wands.
        self.palette: list[str] = []
        self.palette_mode = False
        self.page = 0
        self._last_click: tuple[str, object] | None = None
        self.sort_mode = 0  # index into SORT_MODES
        # playtest 2026-11-13: a right click deletes only while this switch is on; off, it
        # moves the block like a double click (spells were lost by accident)
        self.right_click_deletes = False
        self._last_click_time = 0.0

    def toggle(self) -> None:
        self.open = not self.open
        self.dragging = None

    def _quick_move(self, run, ref) -> None:
        """Right click or double click: wand slot -> bag, bag -> the wand in hand."""
        if self.palette_mode and ref.kind == "bag":
            return
        if not run.can_edit_wands:
            self.notice, self.notice_time = "Augmentationen umbauen geht nur im Sanktum.", NOTICE_TIME
        elif not run.inventory.quick_move(ref, edit_wands=True):
            full = "Der Beutel ist voll." if ref.kind == "wand" else "Die Augmentation in der Hand ist voll."
            self.notice, self.notice_time = full, NOTICE_TIME

    def _cycle_list(self, run, target) -> None:
        """Middle click on a spell: erlaubt -> Grauliste -> Schwarze Liste -> erlaubt
        (all runs). On the black list it is deleted at once (playtest 2026-12-08)."""
        if target is None or target[0] != "slot":
            return
        key = run.inventory.get(target[1])
        if key is None:
            return
        spell_filter = run.spell_filter
        state = spell_filter.cycle(key)
        name = CATALOG[key].name_de
        if state == "grau":
            note = f"{name}: auf der Grauliste. Mittelklick noch einmal: Schwarze Liste."
        elif state == "schwarz":
            note = f"{name}: Schwarze Liste – gelöscht und nie mehr angeboten."
            removed = run.inventory.remove_keys({key}, wands=True)
            if removed:
                note = f"{name}: Schwarze Liste – {removed[key]}× gelöscht, nie mehr angeboten."
        else:
            note = f"{name}: wieder erlaubt."
        spell_filter_store.save(spell_filter)
        run.sync_excluded_blocks()
        self.notice, self.notice_time = note, NOTICE_TIME

    @property
    def pages(self) -> int:
        return max(1, -(-len(self.palette) // BAG_SIZE))

    def _tabs(self, current: Layout) -> dict[str, pygame.Rect]:
        """Clickable tabs above the bag (sandbox only): bag, spell book, page arrows."""
        if not self.palette:
            return {}
        s = current.scale
        x, y = current.bag_title
        h = round(20 * s)
        tabs = {
            "bag": pygame.Rect(x, y - round(2 * s), round(120 * s), h),
            "book": pygame.Rect(x + round(128 * s), y - round(2 * s), round(150 * s), h),
        }
        if self.palette_mode:
            right = x + round(12 * (current.slot + 6 * s))
            tabs["prev"] = pygame.Rect(right - round(70 * s), y - round(2 * s), round(30 * s), h)
            tabs["next"] = pygame.Rect(right - round(34 * s), y - round(2 * s), round(30 * s), h)
        return tabs

    def _target(self, current: Layout, pos: tuple[int, int]) -> tuple[str, object] | None:
        target = hit_any(current, *pos)
        if self.palette_mode and target is not None and target[0] == "slot" and target[1].kind == "bag":
            return "palette", self.page * BAG_SIZE + target[1].index
        return target

    def update(self, dt: float) -> None:
        self.notice_time = max(0.0, self.notice_time - dt)

    def _layout(self, run) -> Layout:
        width, height = pygame.display.get_surface().get_size()
        return layout(width, height, run.inventory)

    def handle_event(self, event: pygame.event.Event, run) -> None:
        if event.type == pygame.MOUSEWHEEL and self.palette_mode:
            self.page = (self.page - event.y) % self.pages
            return
        if event.type not in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            return
        current = self._layout(run)
        if event.button == 2 and event.type == pygame.MOUSEBUTTONDOWN:
            self._cycle_list(run, self._target(current, event.pos))
            return
        if event.button == 3 and event.type == pygame.MOUSEBUTTONDOWN:
            target = self._target(current, event.pos)
            if target is not None and target[0] == "slot" and run.inventory.get(target[1]):
                if self.right_click_deletes:
                    note = run.delete_item(target)  # delete mode: straight into the bin
                    if note:
                        self.notice, self.notice_time = note, NOTICE_TIME
                else:
                    self._quick_move(run, target[1])  # move, like a double click
            return
        if event.button != 1:
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            button = hit_any(current, *event.pos)
            if button == ("delete_toggle", None):
                self.right_click_deletes = not self.right_click_deletes
                state = "an: Rechtsklick löscht" if self.right_click_deletes else "aus: Rechtsklick verschiebt"
                self.notice, self.notice_time = f"Löschmodus {state}", NOTICE_TIME
                self.dragging = None
                return
            if button in (("grey_trash", None), ("empty_wands", None)):
                note = run.trash_grey_listed() if button[0] == "grey_trash" else run.empty_all_wands()
                self.notice, self.notice_time = note, NOTICE_TIME
                self.dragging = None
                return
            if not self.palette_mode and button in (("sort", None), ("sort_mode", None)):
                if button[0] == "sort_mode":
                    self.sort_mode = (self.sort_mode + 1) % len(SORT_MODES)
                run.inventory.sort_bag(SORT_MODES[self.sort_mode][0])
                self.dragging = None
                return
            for name, rect in self._tabs(current).items():
                if rect.collidepoint(event.pos):
                    if name in ("bag", "book"):
                        self.palette_mode = name == "book"
                    else:
                        self.page = (self.page + (1 if name == "next" else -1)) % self.pages
                    self.dragging = None
                    return
        target = self._target(current, event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.dragging = None
            if target is None:
                return
            kind, value = target
            if (
                (kind == "slot" and run.inventory.get(value))
                or kind == "wand"
                or (kind == "flask" and value < len(run.flasks))
                or (kind == "palette" and value < len(self.palette))
            ):
                self.dragging = target
            return
        source, self.dragging = self.dragging, None
        if source is None:
            return
        if source[0] == "palette":  # a copy of the spell from the book
            if target is not None and target[0] == "slot":
                run.inventory.put(target[1], self.palette[source[1]])
            return
        if target is not None and target[0] == "palette":
            if source[0] == "slot":
                run.inventory.take(source[1])  # back into the book: just gone
            return
        if target == source:  # a click: take the wand or flask into your hand
            if source[0] == "slot":
                now = time.monotonic()
                if self._last_click == source and now - self._last_click_time <= DOUBLE_CLICK:
                    self._last_click = None
                    self._quick_move(run, source[1])
                else:
                    self._last_click, self._last_click_time = source, now
                return
            if source[0] == "wand":
                run.inventory.select(source[1])
            elif source[0] == "flask":
                run.select_flask(source[1])
            return
        note = run.inventory_drop(source, target)
        if note:
            self.notice, self.notice_time = note, NOTICE_TIME

    # ------------------------------------------------------------------- draw

    def draw(self, screen: pygame.Surface, run) -> None:
        inventory = run.inventory
        editable = run.can_edit_wands
        current = layout(*screen.get_size(), inventory)
        s = current.scale
        ui.shade(screen, 150)
        panel = ui.panel(screen, current.panel, alpha=244)
        if run.sandbox:
            title = "Rucksack – Sandbox: alles frei umbauen"
        else:
            title = "Rucksack" + (" – Sanktum: Augmentationen umbauen" if editable else "")
        ui.text(screen, title, (panel.x + round(18 * s), panel.y + round(12 * s)), round(26 * s), ui.GOLD,
                heading=True)  # fmt: skip
        sub = (
            "Bausteine zwischen Augmentationen und Beutel ziehen."
            if editable
            else "Ansehen und Beutel ordnen. Augmentationen umbauen geht nur im Sanktum."
        )
        ui.text(screen, sub, (panel.x + round(18 * s), panel.y + round(42 * s)), round(15 * s), ui.DIM)

        mouse = pygame.mouse.get_pos()
        hovered = hit_any(current, *mouse)
        target = self._target(current, mouse)
        active_spec = spec_of(inventory.wand)
        for index, (x, y) in current.wand_titles:
            wand = inventory.wands[index]
            active = index == inventory.active
            label = f"{index + 1}. {wand.spec.name_de}" + ("  (in der Hand)" if active else "")
            title = ui.text(screen, label, (x, y), round(16 * s), ui.GOLD if active else ui.TEXT,
                            heading=True)  # fmt: skip
            self._always_cast(screen, wand.spec.always_cast, (title.right + round(10 * s), y), s)
        for index, rect in current.handles:
            self._handle(screen, pygame.Rect(rect), index == inventory.active, hovered == ("wand", index))
        for index, rect in current.stats:
            other = None if index == inventory.active else active_spec
            self._stats(screen, pygame.Rect(rect), spec_of(inventory.wands[index]), other, s)
        tabs = self._tabs(current)
        bag_label = f"Beutel ({sum(1 for k in inventory.bag if k)}/{len(inventory.bag)})"
        if tabs:
            labels = {"bag": bag_label, "book": f"Zauberbuch ({len(self.palette)})", "prev": "<", "next": ">"}
            for name, rect in tabs.items():
                chosen = (name == "book") == self.palette_mode and name in ("bag", "book")
                pygame.draw.rect(screen, ui.SELECT if chosen else SLOT_BACK, rect)
                pygame.draw.rect(screen, ui.SELECT_EDGE if chosen else SLOT_EDGE, rect, 1)
                ui.text(screen, labels[name], rect.center, round(14 * s), ui.GOLD if chosen else ui.TEXT,
                        anchor="center")  # fmt: skip
            if self.palette_mode:
                page = f"Seite {self.page + 1}/{self.pages}"
                ui.text(screen, page, (tabs["prev"].x - round(8 * s), tabs["prev"].centery), round(13 * s),
                        ui.DIM, anchor="midright")  # fmt: skip
        else:
            ui.text(screen, bag_label, current.bag_title, round(16 * s), heading=True)
        if not self.palette_mode:
            sort = pygame.Rect(current.sort)
            over = hovered == ("sort", None)
            pygame.draw.rect(screen, ui.SELECT if over else SLOT_BACK, sort)
            pygame.draw.rect(screen, ui.SELECT_EDGE if over else SLOT_EDGE, sort, 1)
            ui.text(screen, "Sortieren", sort.center, round(14 * s), ui.GOLD if over else ui.TEXT, anchor="center")
            mode = pygame.Rect(current.sort_mode)
            over = hovered == ("sort_mode", None)
            pygame.draw.rect(screen, ui.SELECT if over else SLOT_BACK, mode)
            pygame.draw.rect(screen, ui.SELECT_EDGE if over else SLOT_EDGE, mode, 1)
            label = f"nach: {SORT_MODES[self.sort_mode][1]} ›"
            ui.text(screen, label, mode.center, round(14 * s), ui.GOLD if over else ui.TEXT, anchor="center")
        for ref, rect in current.slots:
            rect = pygame.Rect(rect)
            is_wand = ref.kind == "wand"
            pygame.draw.rect(screen, SLOT_BACK, rect)
            edge = ui.SELECT_EDGE if hovered == ("slot", ref) else SLOT_EDGE
            pygame.draw.rect(screen, edge, rect, 1)
            key = inventory.get(ref)
            if self.palette_mode and ref.kind == "bag":
                index = self.page * BAG_SIZE + ref.index
                key = self.palette[index] if index < len(self.palette) else None
            if key is not None and self.dragging != ("slot", ref):
                screen.blit(ui.block_icon(key, rect.width - 4), (rect.x + 2, rect.y + 2))
                if run.spell_filter.state(key) == "grau":  # grey-listed: a grey corner
                    corner = max(5, rect.width // 4)
                    pygame.draw.polygon(screen, (175, 175, 182), [rect.topleft, (rect.x + corner, rect.y),
                                        (rect.x, rect.y + corner)])  # fmt: skip
                amount = inventory.count(ref) if not (self.palette_mode and ref.kind == "bag") else 1
                if amount > 1:
                    ui.text(screen, str(amount), (rect.right - 2, rect.bottom), round(13 * s), ui.GOLD,
                            bold=True, anchor="bottomright")  # fmt: skip
            if is_wand and not editable:
                veil = pygame.Surface(rect.size, pygame.SRCALPHA)
                veil.fill(LOCKED)
                screen.blit(veil, rect.topleft)
        ui.text(screen, f"Phiolen ({len(run.flasks)}/{len(current.flasks)})", current.flask_title,
                round(16 * s), heading=True)  # fmt: skip
        for index, rect in current.flasks:
            rect = pygame.Rect(rect)
            pygame.draw.rect(screen, SLOT_BACK, rect.inflate(6, 6))
            pygame.draw.rect(screen, SLOT_EDGE, rect.inflate(6, 6), 1)
            if index < len(run.flasks) and self.dragging != ("flask", index):
                draw_flask_icon(screen, rect.inflate(-6, -6), run.flasks[index], index == run.flask_index)
        drop = pygame.Rect(current.drop)
        dragging = self.dragging is not None
        pygame.draw.rect(screen, (60, 14, 18) if dragging else SLOT_BACK, drop)
        pygame.draw.rect(screen, ui.ACCENT if dragging else SLOT_EDGE, drop, 2 if dragging else 1)
        ui.text(screen, "Hierhin ziehen zum Löschen", drop.center, round(15 * s), ui.TEXT if dragging else ui.DIM,
                anchor="center")  # fmt: skip
        for name, label in (("grey_trash", "Grauliste → Müll"), ("empty_wands", "Stäbe leeren")):
            button = pygame.Rect(getattr(current, name))
            over = hovered == (name, None)
            locked = name == "empty_wands" and not editable
            pygame.draw.rect(screen, ui.SELECT if over else SLOT_BACK, button)
            pygame.draw.rect(screen, ui.SELECT_EDGE if over else SLOT_EDGE, button, 1)
            color = ui.DIM if locked else (ui.GOLD if over else ui.TEXT)
            ui.text(screen, label, button.center, round(14 * s), color, anchor="center")
        switch = pygame.Rect(current.delete_toggle)
        on = self.right_click_deletes
        pygame.draw.rect(screen, (96, 18, 24) if on else SLOT_BACK, switch)
        pygame.draw.rect(screen, ui.ACCENT if on else SLOT_EDGE, switch, 2 if on else 1)
        ui.text(screen, "Rechtsklick", (switch.centerx, switch.centery - round(9 * s)), round(13 * s),
                ui.DIM, anchor="center")  # fmt: skip
        ui.text(screen, "löscht" if on else "verschiebt", (switch.centerx, switch.centery + round(9 * s)),
                round(15 * s), ui.TEXT if on else ui.GOOD, bold=True, anchor="center")  # fmt: skip
        right = "Rechtsklick: löschen (Schalter an)" if on else "Rechtsklick / Doppelklick"
        hint = (
            f"Ziehen: verschieben | {right}: zwischen Hand-Augmentation und Beutel | "
            "Mittelklick: Grau-/Schwarze Liste | Tab / ESC: schließen"
        ) if not on else (
            "Ziehen: verschieben | Rechtsklick: LÖSCHEN | Doppelklick: zwischen Hand-Augmentation "
            "und Beutel | Tab / ESC: schließen"
        )
        ui.text(screen, hint, (panel.centerx, panel.bottom - round(24 * s)), round(14 * s), ui.DIM,
                anchor="midtop")  # fmt: skip
        if self.notice_time > 0:
            ui.text(screen, self.notice, (panel.right - round(18 * s), panel.y + round(40 * s)), round(16 * s),
                    ui.ACCENT, bold=True, anchor="topright")  # fmt: skip

        if self.dragging is not None:
            self._dragged(screen, run, mouse, current.slot)
        elif target is not None:
            info = self._info(run, target)
            if info is not None:
                ui.tooltip(screen, info, mouse, width=round(300 * s))

    def _handle(self, screen: pygame.Surface, rect: pygame.Rect, active: bool, hovered: bool) -> None:
        """The grip of a wand: a little fleshy stump to drag the whole augmentation."""
        pygame.draw.rect(screen, ui.SELECT if active else SLOT_BACK, rect)
        pygame.draw.rect(screen, ui.SELECT_EDGE if active or hovered else SLOT_EDGE, rect, 1)
        cx, cy = rect.center
        r = rect.width // 2
        pygame.draw.line(screen, (150, 84, 86), (cx - r + 5, cy + r - 6), (cx + r - 6, cy - r + 6), max(3, r // 3))
        pygame.draw.circle(screen, (255, 196, 150) if active else (120, 70, 72), (cx + r - 7, cy - r + 7), max(2, r // 5))

    def _always_cast(
        self, screen: pygame.Surface, keys: tuple[str, ...], pos: tuple[int, int], s: float
    ) -> None:
        """"Immer wirkend": built-in blocks beside the wand's name, framed in gold."""
        if not keys:
            return
        x, y = pos
        label = ui.text(screen, "Immer:", (x, y + round(2 * s)), round(13 * s), ui.GOLD)
        x = label.right + round(4 * s)
        size = round(18 * s)
        for key in keys:
            frame = pygame.Rect(x, y, size, size)
            screen.blit(ui.block_icon(key, size - 4), (x + 2, y + 2))
            pygame.draw.rect(screen, ui.GOLD, frame, max(1, round(2 * s)))
            x += size + round(4 * s)

    def _stats(self, screen: pygame.Surface, rect: pygame.Rect, spec, other, s: float) -> None:
        """Wand stats as two columns of small bars, coloured against the wand in hand."""
        rows = wand_values(spec)
        others = wand_values(other) if other is not None else None
        half = (len(rows) + 1) // 2
        column_w = rect.width // 2
        row_h = max(12, rect.height // half)
        for index, (label, value, fill, higher, shown) in enumerate(rows):
            column, row = divmod(index, half)
            x = rect.x + column * column_w
            y = rect.y + row * row_h
            color = ui.TEXT
            marker = None
            if others is not None:
                _l, other_value, other_fill, _h, _s = others[index]
                verdict = compare(value, other_value, higher)
                color = ui.GOOD if verdict > 0 else ui.BAD if verdict < 0 else ui.TEXT
                marker = other_fill
            ui.text(screen, label, (x, y), round(12 * s), ui.DIM)
            bar_x = x + round(72 * s)
            bar_w = column_w - round(72 * s) - round(52 * s)
            ui.bar(screen, (bar_x, y + round(4 * s), bar_w, round(6 * s)), fill, (176, 70, 70), marker=marker)
            shown_rect = ui.text(screen, shown, (bar_x + bar_w + round(4 * s), y), round(12 * s), color)
            if others is not None:
                ui.compare_arrow(screen, (shown_rect.right + round(5 * s), y + round(7 * s)), verdict,
                                 max(2, round(3 * s)))  # fmt: skip
        shuffle = "mischt" if spec.shuffle else "feste Folge"
        shuffle += " · endlos" if evaluate_wand(spec).endless else " · Flux knapp"
        x = rect.x + column_w
        y = rect.y + (half - 1) * row_h if len(rows) % 2 else rect.y + half * row_h
        ui.text(screen, shuffle, (x, y), round(12 * s), ui.GOLD if spec.shuffle else ui.DIM)

    def _dragged(self, screen: pygame.Surface, run, mouse: tuple[int, int], size: int) -> None:
        kind, value = self.dragging
        rect = pygame.Rect(mouse[0] - size // 2, mouse[1] - size // 2, size, size)
        if kind == "palette":
            screen.blit(ui.block_icon(self.palette[value], size), rect.topleft)
        elif kind == "slot":
            key = run.inventory.get(value)
            if key is not None:
                screen.blit(ui.block_icon(key, size), rect.topleft)
        elif kind == "wand":
            self._handle(screen, rect, True, True)
        elif kind == "flask" and value < len(run.flasks):
            draw_flask_icon(screen, rect, run.flasks[value], False)

    def _info(self, run, hovered: tuple[str, object]) -> HoverInfo | None:
        kind, value = hovered
        if kind == "palette":
            if value >= len(self.palette):
                return None
            block = CATALOG[self.palette[value]]
            lines = [*block_lines(block), "In eine Augmentation ziehen: Kopie einsetzen"]
            return HoverInfo(block.name_de, lines, (232, 214, 180), "pickup", block=block.key)
        if kind == "slot":
            key = run.inventory.get(value)
            if key is None:
                return None
            block = CATALOG[key]
            amount = run.inventory.count(value)
            title = f"{block.name_de} ×{amount}" if amount > 1 else block.name_de
            grey = run.spell_filter.state(key) == "grau"
            mark = (
                "Auf der Grauliste (Mittelklick: Schwarze Liste = löschen)"
                if grey
                else "Mittelklick: Grauliste, zweimal: Schwarze Liste (löscht)"
            )
            lines = [*block_lines(block), mark]
            return HoverInfo(title, lines, (232, 214, 180), "pickup", block=key)
        if kind == "wand":
            wand = run.inventory.wands[value]
            names = [CATALOG[k].name_de for k in wand.slots if k]
            lines = ["Ziehen: Reihenfolge ändern oder löschen", "Klick: in die Hand nehmen"]
            if names:
                lines.insert(0, " > ".join(names))
            return HoverInfo(wand.spec.name_de, lines, (232, 214, 180), "pickup")
        if kind == "flask" and value < len(run.flasks):
            flask = run.flasks[value]
            return HoverInfo(flask.label_de, ["Klick: in die Hand nehmen", "Ziehen: löschen"], (200, 214, 220))
        if kind == "delete_toggle":
            state = "AN: Rechtsklick löscht Bausteine sofort." if self.right_click_deletes else (
                "AUS: Rechtsklick verschiebt zwischen Hand und Beutel."
            )
            return HoverInfo("Löschmodus", [state, "Klick: umschalten"], (230, 120, 100))
        if kind == "grey_trash":
            listed = len(run.spell_filter.grey)
            return HoverInfo(
                "Grauliste in den Mülleimer",
                [
                    "Löscht alle Zauber im Beutel, die auf deiner Grauliste stehen.",
                    "Zauber in den Augmentationen bleiben.",
                    f"Grauliste: {listed} Zauber (Mittelklick auf einen Zauber oder Pause → Zauberfilter).",
                ],
                (230, 120, 100),
            )
        if kind == "empty_wands":
            return HoverInfo(
                "Alle Augmentationen leeren",
                [
                    "Legt jeden Zauber aus allen Augmentationen in den Beutel.",
                    "Es wird nichts gelöscht. Nur wo Augmentationen umgebaut werden dürfen.",
                ],
                (200, 214, 220),
            )
        if kind == "drop":
            return HoverInfo(
                "Löschen",
                [
                    "Was du hierher ziehst, ist für immer weg.",
                    "Mit dem Schalter daneben löscht auch ein Rechtsklick.",
                    "Aus dem Fenster hinaus ziehen: vor dir ablegen.",
                ],
            )
        return None
