"""Title screen, pause menu, options, controls and Kodex.

Every menu is a list of entries that can be chosen with the arrow keys, the mouse or
a gamepad. Drawing returns the screen rectangle of each entry so the game can tell
which one the mouse is over.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import pygame

from src import ui
from src.enemies import SPECIES
from src.keybinds import ACTIONS, Bindings
from src.options import Options
from src.records import BOSS_PEARLS, Records
from src.spells import BLOCKS, Category

CATEGORY_DE = {
    Category.FORM: "Geschoss",
    Category.MODIFIER: "Aufsatz",
    Category.TRIGGER: "Zünder",
    Category.PAYLOAD: "Füllung",
}
UNKNOWN = "???"
CODEX_COLUMNS = 5

MenuItem = tuple[str, str]  # (key, German label)


def title_items(saved_depth: int | None, live: bool = False) -> list[MenuItem]:
    """Entries of the title menu.

    ``saved_depth``: depth a saved run continues at; ``live``: the save was made in
    the middle of a depth (continues right there) rather than at a sanctum.
    """
    items = [("new", "Neuer Lauf")]
    if saved_depth is not None:
        where = f"Tiefe {saved_depth}" if live else f"vor Tiefe {saved_depth}"
        items.append(("continue", f"Lauf fortsetzen ({where})"))
    items += [
        ("sandbox", "Sandbox"),
        ("codex", "Kodex"),
        ("spell_filter", "Zauberfilter"),
        ("controls", "Steuerung"),
        ("options", "Optionen"),
        ("quit", "Beenden"),
    ]
    return items


PAUSE_ITEMS: tuple[MenuItem, ...] = (
    ("resume", "Weiter"),
    ("inventory", "Rucksack"),
    ("controls", "Steuerung"),
    ("options", "Optionen"),
    ("spell_filter", "Zauberfilter"),
    ("restart", "Neuer Lauf"),
    ("title", "Speichern und zum Titel"),
    ("quit", "Speichern und beenden"),
)


def controls_rows() -> list[tuple[str, str]]:
    """(key, label) of every row of the controls screen: actions, then two buttons."""
    return [(a.key, a.label_de) for a in ACTIONS] + [
        ("reset", "Alle zurücksetzen"),
        ("back", "Zurück"),
    ]


def help_lines(bindings: Bindings, pad: bool = False) -> list[tuple[str, str]]:
    """(binding, action) pairs for the controls overview in the pause menu.

    Only one device is shown: keyboard and mouse, or the gamepad once one is connected.
    """
    if pad:  # drawn as controller icons (playtest 2026-12)
        lines = [("⟦lstick⟧", "Laufen"), ("⟦rstick⟧", "Zielen")]
        lines += [
            (bindings.pad_token(a.key), a.label_de)
            for a in ACTIONS
            if bindings.pad.get(a.key) and a.key not in ("left", "right")
        ]
        lines.append(("⟦start⟧", "Pause"))
        return lines
    lines = [(bindings.describe(a.key), a.label_de) for a in ACTIONS if bindings.keys.get(a.key)]
    lines.insert(4, ("1-4 / Mausrad", "Augmentation wählen"))
    lines.insert(12, ("5-8", "Phiole wählen"))
    lines.append(("ESC", "Pause"))
    return lines


def unlock_line(records: Records) -> str:
    """What the Kodex currently grants, in German."""
    _favoured, pearls = records.unlocks()
    return (
        f"Bekannte Bausteine erscheinen häufiger im Laden | Startkapital: {pearls} Gold "
        f"(je bezwungenem Wächter {BOSS_PEARLS})"
    )


def codex_entries(records: Records) -> tuple[list[tuple[str, bool]], list[tuple[str, bool]]]:
    """(text, known) for every block and every creature, in catalogue order."""
    blocks = [
        (f"{block.name_de} ({CATEGORY_DE[block.category]})", True)
        if block.key in records.blocks
        else (UNKNOWN, False)
        for block in BLOCKS
    ]
    creatures = [
        (f"{spec.name_de}: {records.creatures[spec.key]} getötet", True)
        if spec.key in records.creatures
        else (UNKNOWN, False)
        for spec in SPECIES.values()
        if not spec.prop
    ]
    return blocks, creatures


BLOCK_BY_KEY = {block.key: block for block in BLOCKS}


def spell_filter_rows(records: Records, spell_filter: Any) -> list[MenuItem]:
    """Every spell the player has found (and every listed one), by kind, then name."""
    keys = set(records.blocks) | set(spell_filter.grey) | set(spell_filter.black)
    order = list(Category)
    blocks = [b for b in BLOCKS if b.key in keys and not b.retired]
    blocks.sort(key=lambda b: (order.index(b.category), b.name_de.lower()))
    return [(b.key, b.name_de) for b in blocks]


class Menus:
    def _list(
        self,
        screen: pygame.Surface,
        items: Sequence[MenuItem],
        selected: int,
        top: float,
        *,
        width: int,
        height: int,
        x: int | None = None,
    ) -> list[pygame.Rect]:
        s = ui.scale_of(screen)
        rects = []
        left = x if x is not None else (screen.get_width() - width) // 2
        for index, (_key, label) in enumerate(items):
            rect = pygame.Rect(left, int(top + index * (height + 8 * s)), width, height)
            ui.button(screen, rect, label, selected=index == selected, size=round(22 * s))
            rects.append(rect)
        return rects

    # ------------------------------------------------------------------ title

    def draw_title(
        self,
        screen: pygame.Surface,
        pulse: float,
        records: Sequence[str],
        items: Sequence[MenuItem],
        selected: int,
        clock: float = 0.0,
    ) -> list[pygame.Rect]:
        ui.shade(screen, 170)
        s = ui.scale_of(screen)
        width, height = screen.get_size()
        cx = width // 2
        # the logo: a pulsing, dripping word
        red = (int(150 + 70 * pulse), 18, 34)
        size = round(128 * s)
        logo = ui.text(
            screen,
            "CLOITA",
            (cx, height * 0.2),
            size,
            red,
            heading=True,
            bold=True,
            anchor="center",
        )
        for k in range(7):  # blood running down from the letters
            x = logo.x + (k * 0.153 + 0.05) * logo.width
            length = (math.sin(clock * 0.7 + k * 1.7) * 0.5 + 0.5) * 34 * s + 6 * s
            pygame.draw.line(
                screen,
                (120, 10, 24),
                (x, logo.bottom - 18 * s),
                (x, logo.bottom - 18 * s + length),
                max(2, round(3 * s)),
            )
            pygame.draw.circle(
                screen,
                (150, 14, 30),
                (int(x), int(logo.bottom - 18 * s + length)),
                max(2, round(3 * s)),
            )
        ui.text(screen, "Ein Abstieg in das lebende Fleisch", (cx, logo.bottom + 4 * s), round(20 * s), ui.DIM,
                heading=True, anchor="midtop")  # fmt: skip
        rects = self._list(
            screen, items, selected, height * 0.36, width=round(360 * s), height=round(36 * s)
        )
        if records:
            box_h = round((18 + 22 * len(records)) * s)
            box = ui.panel(screen, (cx - round(330 * s), height - box_h - round(54 * s), round(660 * s), box_h),
                           alpha=200, studs=False)  # fmt: skip
            for index, line in enumerate(records):
                ui.text(screen, line, (cx, box.y + round((10 + index * 22) * s)), round(15 * s), ui.TEXT,
                        anchor="midtop")  # fmt: skip
        hint = "Pfeiltasten / Maus / Controller: wählen | Enter: bestätigen"
        ui.text(screen, hint, (cx, height - round(30 * s)), round(14 * s), ui.DIM, anchor="midtop")
        return rects

    # ------------------------------------------------------------------ pause

    def draw_pause(
        self,
        screen: pygame.Surface,
        summary: Sequence[str],
        selected: int,
        controls: Sequence[tuple[str, str]],
    ) -> list[pygame.Rect]:
        ui.shade(screen, 190)
        s = ui.scale_of(screen)
        width = screen.get_width()
        column = round(300 * s)
        gap = round(30 * s)
        info_w = round(640 * s)
        total = column + gap + info_w
        left = (width - total) // 2
        top = round(70 * s)
        ui.text(
            screen, "Pause", (left, top - round(50 * s)), round(44 * s), ui.ACCENT, heading=True
        )
        rects = self._list(screen, PAUSE_ITEMS, selected, top + round(10 * s), width=column,
                           height=round(38 * s), x=left)  # fmt: skip
        # the run so far
        info_x = left + column + gap
        info_h = round((34 + 22 * len(summary)) * s)
        box = ui.panel(screen, (info_x, top, info_w, info_h), title="Dieser Lauf")
        for index, line in enumerate(summary):
            ui.text(
                screen,
                line,
                (box.x + round(14 * s), box.y + round((34 + index * 22) * s)),
                round(15 * s),
            )
        # the controls, always at hand
        rows = (len(controls) + 1) // 2
        controls_top = box.bottom + round(16 * s)
        row_h = round(18 * s)
        box = ui.panel(
            screen, (info_x, controls_top, info_w, round(40 * s) + rows * row_h), title="Steuerung"
        )
        for index, (binding, action) in enumerate(controls):
            column_x = box.x + round(14 * s) + (index // rows) * (info_w // 2)
            y = box.y + round(32 * s) + (index % rows) * row_h
            ui.text(screen, binding, (column_x, y), round(12 * s), bold=True)
            ui.text(screen, action, (column_x + round(140 * s), y), round(12 * s), ui.DIM)
        return rects

    # ---------------------------------------------------------------- options

    def draw_options(
        self, screen: pygame.Surface, options: Options, selected: int
    ) -> list[pygame.Rect]:
        ui.shade(screen, 200)
        s = ui.scale_of(screen)
        width, height = screen.get_size()
        panel_w, row_h = round(520 * s), round(40 * s)
        entries = Options.ENTRIES
        panel_h = round(100 * s) + (len(entries) + 1) * (row_h + round(8 * s))
        box = ui.panel(screen, ((width - panel_w) // 2, round(height * 0.16), panel_w, panel_h))
        ui.text(screen, "Optionen", (box.centerx, box.y + round(14 * s)), round(32 * s), ui.ACCENT, heading=True,
                anchor="midtop")  # fmt: skip
        rects = []
        for index, (name, title) in enumerate(entries):
            rect = pygame.Rect(box.x + round(30 * s), box.y + round(66 * s) + index * (row_h + round(8 * s)),
                               panel_w - round(60 * s), row_h)  # fmt: skip
            ui.button(screen, rect, "", selected=index == selected)
            ui.text(
                screen,
                title,
                (rect.x + round(14 * s), rect.centery),
                round(19 * s),
                anchor="midleft",
            )
            value = getattr(options, name)
            if isinstance(value, bool):
                ui.text(screen, "an" if value else "aus", (rect.right - round(16 * s), rect.centery), round(19 * s),
                        ui.GOLD if value else ui.DIM, bold=True, anchor="midright")  # fmt: skip
            else:
                bar = (
                    rect.right - round(196 * s),
                    rect.centery - round(5 * s),
                    round(180 * s),
                    round(10 * s),
                )
                ui.bar(screen, bar, value / 10, (176, 70, 70))
            rects.append(rect)
        index = len(entries)  # playtest 2026-12: a way back without ESC
        rect = pygame.Rect(box.x + round(30 * s), box.y + round(66 * s) + index * (row_h + round(8 * s)),
                           panel_w - round(60 * s), row_h)  # fmt: skip
        ui.button(screen, rect, "Zurück", selected=index == selected, size=round(19 * s))
        rects.append(rect)
        hint = "Hoch/Runter: wählen | Links/Rechts oder Klick: ändern | ESC: zurück"
        ui.text(
            screen,
            hint,
            (box.centerx, box.bottom + round(12 * s)),
            round(14 * s),
            ui.DIM,
            anchor="midtop",
        )
        return rects

    # ----------------------------------------------------------- spell filter

    def draw_spell_filter(
        self,
        screen: pygame.Surface,
        rows: Sequence[MenuItem],
        selected: int,
        spell_filter: Any,
        note: str = "",
    ) -> list[pygame.Rect]:
        """The player's grey and black spell lists (all runs): one row per known spell."""
        from src.spell_filter import STATE_COLOR, STATE_DE

        ui.shade(screen, 215)
        s = ui.scale_of(screen)
        width, height = screen.get_size()
        panel_w = round(700 * s)
        top = round(20 * s)
        box = ui.panel(screen, ((width - panel_w) // 2, top, panel_w, height - 2 * top))
        ui.text(screen, "Zauberfilter", (box.x + round(20 * s), box.y + round(10 * s)), round(30 * s),
                ui.ACCENT, heading=True)  # fmt: skip
        grey, black = len(spell_filter.grey), len(spell_filter.black)
        ui.text(screen, f"Grauliste: {grey}   Schwarze Liste: {black}",
                (box.right - round(20 * s), box.y + round(22 * s)), round(15 * s), ui.GOLD,
                anchor="topright")  # fmt: skip
        explain = (
            "Grauliste: ein Knopf im Rucksack wirft diese Zauber aus dem Beutel.  "
            "Schwarze Liste: wird nicht mehr angeboten und sofort gelöscht."
        )
        y = box.y + round(52 * s)
        for line in ui.wrap(explain, round(14 * s), panel_w - round(40 * s)):
            ui.text(screen, line, (box.x + round(20 * s), y), round(14 * s), ui.DIM)
            y += round(18 * s)
        list_top = y + round(8 * s)
        row_h = round(26 * s)
        bottom = box.bottom - round(70 * s)
        visible = max(4, (bottom - list_top) // row_h)
        first = min(max(0, selected - visible // 2), max(0, len(rows) - visible))
        rects = [pygame.Rect(0, 0, 0, 0)] * len(rows)
        icon = row_h - round(6 * s)
        for index in range(first, min(len(rows), first + visible)):
            key, label = rows[index]
            rect = pygame.Rect(box.x + round(20 * s), list_top + (index - first) * row_h,
                               panel_w - round(40 * s), row_h - round(2 * s))  # fmt: skip
            rects[index] = rect
            chosen = index == selected
            if chosen:
                pygame.draw.rect(screen, ui.SELECT, rect)
                pygame.draw.rect(screen, ui.SELECT_EDGE, rect, 1)
            if key == "back":
                ui.text(screen, label, rect.center, round(16 * s), ui.GOLD if chosen else ui.TEXT,
                        heading=True, anchor="center")  # fmt: skip
                continue
            screen.blit(ui.block_icon(key, icon), (rect.x + round(4 * s), rect.y + round(2 * s)))
            category = CATEGORY_DE.get(BLOCK_BY_KEY[key].category, "") if key in BLOCK_BY_KEY else ""
            ui.text(screen, label, (rect.x + icon + round(12 * s), rect.centery), round(15 * s),
                    ui.GOLD if chosen else ui.TEXT, anchor="midleft")  # fmt: skip
            ui.text(screen, category, (rect.x + round(330 * s), rect.centery), round(13 * s), ui.DIM,
                    anchor="midleft")  # fmt: skip
            state = spell_filter.state(key)
            ui.text(screen, ("‹ " if chosen else "") + STATE_DE[state] + (" ›" if chosen else ""),
                    (rect.right - round(10 * s), rect.centery), round(15 * s), STATE_COLOR[state],
                    bold=bool(state), anchor="midright")  # fmt: skip
        if len(rows) > visible:
            ui.text(screen, f"{first + 1}–{min(len(rows), first + visible)} von {len(rows)}",
                    (box.centerx, bottom + round(4 * s)), round(13 * s), ui.DIM, anchor="midtop")  # fmt: skip
        if note:
            ui.text(screen, note, (box.centerx, box.bottom - round(52 * s)), round(15 * s), ui.GOLD,
                    bold=True, anchor="midtop")  # fmt: skip
        hint = "Hoch/Runter: wählen | Links/Rechts, Enter oder Klick: Liste ändern | ESC: zurück"
        ui.text(screen, hint, (box.centerx, box.bottom - round(28 * s)), round(14 * s), ui.DIM,
                anchor="midtop")  # fmt: skip
        return rects

    # --------------------------------------------------------------- controls

    def draw_controls(
        self,
        screen: pygame.Surface,
        bindings: Bindings,
        selected: int,
        capturing: bool,
        note: str = "",
    ) -> list[pygame.Rect]:
        ui.shade(screen, 210)
        s = ui.scale_of(screen)
        width, height = screen.get_size()
        rows = controls_rows()
        panel_w = round(820 * s)
        top = round(20 * s)
        box = ui.panel(screen, ((width - panel_w) // 2, top, panel_w, height - 2 * top))
        ui.text(screen, "Steuerung", (box.x + round(20 * s), box.y + round(10 * s)), round(30 * s), ui.ACCENT,
                heading=True)  # fmt: skip
        header_y = box.y + round(52 * s)
        key_x = box.x + round(360 * s)
        pad_x = box.x + round(600 * s)
        ui.text(screen, "Tastatur / Maus", (key_x, header_y), round(14 * s), ui.GOLD, bold=True)
        ui.text(screen, "Controller", (pad_x, header_y), round(14 * s), ui.GOLD, bold=True)
        list_top = header_y + round(24 * s)
        room = box.bottom - round(64 * s) - list_top
        row_h = max(round(18 * s), min(round(25 * s), room // len(rows)))
        visible = max(5, (box.bottom - round(64 * s) - list_top) // row_h)
        first = min(max(0, selected - visible // 2), max(0, len(rows) - visible))
        rects: list[pygame.Rect] = [pygame.Rect(0, 0, 0, 0)] * len(rows)
        group = ""
        action_groups = {a.key: a.group for a in ACTIONS}
        for index in range(first, min(len(rows), first + visible)):
            key, label = rows[index]
            y = list_top + (index - first) * row_h
            rect = pygame.Rect(
                box.x + round(20 * s), y, panel_w - round(40 * s), row_h - round(3 * s)
            )
            rects[index] = rect
            chosen = index == selected
            if chosen:
                pygame.draw.rect(screen, ui.SELECT, rect)
                pygame.draw.rect(screen, ui.SELECT_EDGE, rect, 1)
            if key in action_groups and action_groups[key] != group:
                group = action_groups[key]
            if key in action_groups:
                ui.text(
                    screen,
                    label,
                    (rect.x + round(10 * s), rect.centery),
                    round(15 * s),
                    anchor="midleft",
                )
                binding = "Taste drücken ..." if chosen and capturing else bindings.describe(key)
                ui.text(screen, binding, (key_x, rect.centery), round(15 * s), ui.GOLD if chosen else ui.TEXT,
                        bold=True, anchor="midleft")  # fmt: skip
                pad = "Knopf drücken ..." if chosen and capturing else bindings.pad_token(key)
                ui.text(screen, pad, (pad_x, rect.centery), round(15 * s), ui.GOLD if chosen else ui.DIM,
                        anchor="midleft")  # fmt: skip
            else:
                ui.text(screen, label, rect.center, round(16 * s), ui.GOLD if chosen else ui.TEXT, heading=True,
                        anchor="center")  # fmt: skip
        hint = (
            "Enter / Klick: neu belegen (Taste, Maustaste oder Controller-Knopf) | Entf: Standard | ESC: zurück"
            if not capturing
            else "Drücke die neue Taste oder den Controller-Knopf | ESC: abbrechen"
        )
        ui.text(screen, note or hint, (box.centerx, box.bottom - round(50 * s)), round(14 * s),
                ui.ACCENT if note else ui.DIM, anchor="midtop")  # fmt: skip
        fixed = "Fest: ESC Pause | 1-4 / Mausrad Augmentation | 5-8 Phiole | Controller: linker Stick laufen, rechter Stick zielen"
        ui.text(
            screen,
            fixed,
            (box.centerx, box.bottom - round(28 * s)),
            round(13 * s),
            ui.DIM,
            anchor="midtop",
        )
        return rects

    # ------------------------------------------------------------------ codex

    def draw_codex(self, screen: pygame.Surface, records: Records) -> None:
        ui.shade(screen, 220)
        s = ui.scale_of(screen)
        width, height = screen.get_size()
        box = ui.panel(
            screen, (round(20 * s), round(16 * s), width - round(40 * s), height - round(32 * s))
        )
        blocks, creatures = codex_entries(records)
        known = sum(1 for _, seen in blocks if seen)
        ui.text(screen, "Kodex", (box.centerx, box.y + round(10 * s)), round(34 * s), ui.ACCENT, heading=True,
                anchor="midtop")  # fmt: skip
        counts = []
        for category in Category:
            pool = [b for b in BLOCKS if b.category is category]
            found = sum(1 for b in pool if b.key in records.blocks)
            counts.append(f"{CATEGORY_DE[category]}: {found}/{len(pool)}")
        heading = f"Bausteine: {known}/{len(blocks)}   –   " + "   ".join(counts)
        ui.text(
            screen,
            heading,
            (box.centerx, box.y + round(54 * s)),
            round(16 * s),
            ui.GOLD,
            anchor="midtop",
        )
        left, right = box.x + round(20 * s), box.right - round(20 * s)
        column_width = (right - left) / CODEX_COLUMNS
        found = [b for b in BLOCKS if b.key in records.blocks]
        top, line = box.y + round(84 * s), round(20 * s)
        rows = max(1, int((height * 0.62 - top) // line))
        shown = found[: rows * CODEX_COLUMNS]
        for index, block in enumerate(shown):
            column, row = divmod(index, rows)
            x, y = left + column * column_width, top + row * line
            screen.blit(ui.block_icon(block.key, line - 4), (x, y))
            ui.text(screen, block.name_de, (x + line + 2, y), round(14 * s))
        if len(found) > len(shown):
            more = f"... und {len(found) - len(shown)} weitere"
            ui.text(
                screen, more, (box.centerx, height * 0.63), round(14 * s), ui.DIM, anchor="midtop"
            )
        if not found:
            ui.text(
                screen,
                "Noch nichts gefunden.",
                (box.centerx, top + 20),
                round(16 * s),
                ui.DIM,
                anchor="midtop",
            )
        top = height * 0.68
        met = sum(1 for _, seen in creatures if seen)
        ui.text(screen, f"Kreaturen: {met}/{len(creatures)}", (box.centerx, top), round(16 * s), ui.GOLD,
                anchor="midtop")  # fmt: skip
        creature_rows = -(-len(creatures) // CODEX_COLUMNS)
        for index, (label, seen) in enumerate(creatures):
            column, row = divmod(index, creature_rows)
            ui.text(screen, label, (left + column * column_width, top + round(24 * s) + row * line), round(14 * s),
                    ui.TEXT if seen else ui.DIM)  # fmt: skip
        ui.text(screen, unlock_line(records), (box.centerx, box.bottom - round(56 * s)), round(15 * s), ui.ACCENT,
                anchor="midtop")  # fmt: skip
        ui.text(
            screen,
            "ESC: Zurück",
            (box.centerx, box.bottom - round(30 * s)),
            round(15 * s),
            anchor="midtop",
        )


def draw_archive_menu(
    screen: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    records: Records,
    tab_index: int,
) -> None:
    """The discovery archive: five tabs, found entries by name, the rest as "???"
    (Contracts V22, V23; Card G05). [Tab]/[Links]/[Rechts] switch tabs."""
    tab_index %= len(ARCHIVE_TABS)
    ui.shade(screen, 205)
    sw, sh = screen.get_size()
    s = ui.scale_of(screen)
    box = pygame.Rect(0, 0, min(sw - round(32 * s), round(900 * s)), min(sh - round(32 * s), round(560 * s)))
    box.center = (sw // 2, sh // 2)
    ui.panel(screen, box)
    ui.text(screen, "Entdeckungs-Archiv", (box.centerx, box.y + round(12 * s)), round(26 * s),
            ui.GOLD, heading=True, anchor="midtop")  # fmt: skip
    info = f"Bester Rang: {records.best_rank}   |   Dienstausweise: {records.badges}"
    ui.text(screen, info, (box.centerx, box.y + round(46 * s)), round(14 * s), ui.DIM,
            anchor="midtop")  # fmt: skip

    # the tab row
    tab_top = box.y + round(72 * s)
    tab_w = (box.width - round(24 * s)) // len(ARCHIVE_TABS)
    entries = _archive_entries(records)
    for i, name in enumerate(ARCHIVE_TABS):
        found = sum(1 for _, seen in entries[i] if seen)
        rect = pygame.Rect(box.x + round(12 * s) + i * tab_w, tab_top, tab_w - round(6 * s), round(42 * s))
        chosen = i == tab_index
        pygame.draw.rect(screen, ui.SELECT if chosen else ui.PANEL_DARK, rect)
        pygame.draw.rect(screen, ui.SELECT_EDGE if chosen else ui.PANEL_EDGE, rect, 2 if chosen else 1)
        ui.text(screen, name, (rect.centerx, rect.y + round(4 * s)), round(15 * s),
                ui.GOLD if chosen else ui.TEXT, bold=chosen, anchor="midtop")  # fmt: skip
        ui.text(screen, f"{found} / {len(entries[i])}", (rect.centerx, rect.y + round(22 * s)),
                round(13 * s), ui.DIM, anchor="midtop")  # fmt: skip

    # the entries of the chosen tab
    rows = entries[tab_index]
    top = tab_top + round(56 * s)
    footer = round(34 * s)
    line = round(19 * s)
    columns = ARCHIVE_COLUMNS
    col_w = (box.width - round(36 * s)) / columns
    per_col = max(1, (box.bottom - footer - top) // line)
    shown = rows[: per_col * columns]
    for index, (label, seen) in enumerate(shown):
        col, row = divmod(index, per_col)
        x = box.x + round(18 * s) + col * col_w
        y = top + row * line
        text = label if seen else "???"
        ui.text(screen, _fit(text, round(14 * s), int(col_w) - 6), (x, y), round(14 * s),
                ui.TEXT if seen else ui.DIM)  # fmt: skip
    if len(rows) > len(shown):
        ui.text(screen, f"... und {len(rows) - len(shown)} weitere", (box.right - round(18 * s), box.bottom - footer - line),
                round(13 * s), ui.DIM, anchor="topright")  # fmt: skip
    if tab_index == 4 and records.endings:
        names = {"normal": "Sieg", "wahr": "Wahres Ende", "boese": "Böses Ende", "sieg": "Sieg"}
        ends = ", ".join(names.get(e, e) for e in records.endings)
        ui.text(screen, f"Erreichte Enden: {ends}", (box.x + round(18 * s), box.bottom - footer - line),
                round(14 * s), ui.GOLD)  # fmt: skip
    hint = "[Tab] / [Links] / [Rechts]: Reiter wechseln   |   [Esc]: Zurück"
    ui.text(screen, hint, (box.centerx, box.bottom - round(26 * s)), round(13 * s), ui.DIM,
            anchor="midtop")  # fmt: skip


ARCHIVE_TABS: tuple[str, ...] = ("Zaubermodule", "Baupläne", "Kreaturen", "Universen", "Böse Ichs")
ARCHIVE_COLUMNS = 3


def _fit(content: str, size: int, width: int) -> str:
    """Shorten ``content`` with an ellipsis until it fits ``width`` pixels."""
    font = ui.font(size)
    if font.size(content)[0] <= width:
        return content
    while content and font.size(content + "…")[0] > width:
        content = content[:-1]
    return content + "…"


def _archive_entries(records: Records) -> list[list[tuple[str, bool]]]:
    """Per tab: (German name, discovered) for every entry of the full catalogue."""
    from src.bosses.evil_selves import EVIL_SELVES
    from src.universes.catalog import UNIVERSES

    blocks = [b for b in BLOCKS if not getattr(b, "retired", False)]
    found_blocks, found_plans = set(records.blocks), set(records.blueprints)
    spells = [(b.name_de, b.key in found_blocks) for b in blocks]
    plans = [(b.name_de, b.key in found_plans) for b in blocks]
    creatures = [
        (spec.name_de, key in records.creatures)
        for key, spec in SPECIES.items()
        if not spec.prop and key not in EVIL_SELVES and key != "ober_cloita"
    ]
    universes = [(u.name_de, u.key in records.universes) for u in UNIVERSES]
    evil = [(SPECIES[k].name_de, k in records.evil_selves) for k in EVIL_SELVES]
    return [spells, plans, creatures, universes, evil]


def draw_empress_bargain_menu(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    selected_index: int,
) -> None:
    """The Empress's offer (Contract V17/V22, Card F08): two answers, no way round them."""
    sw, sh = surface.get_size()
    s = ui.scale_of(surface)
    ui.shade(surface, 225)
    ui.text(surface, "Kaiserin Cloita, dein böses Ich, bietet dir an:", (sw / 2, sh * 0.32), round(20 * s),
            ui.DIM, anchor="center")  # fmt: skip
    ui.text(surface, "„Herrsche mit mir.“", (sw / 2, sh * 0.39), round(30 * s), ui.GOLD,
            heading=True, anchor="center")  # fmt: skip
    # playtest 2026-12: nobody could tell that "yes" ends the whole run
    answers = (
        ("Die Hälfte des Multiversums annehmen", "Der Lauf endet hier – mit dem bösen Ende.",
         (240, 110, 100)),
        ("Nein danke", "Der Kampf gegen die Kaiserin geht weiter.", ui.DIM),
    )  # fmt: skip
    for index, (label, consequence, color) in enumerate(answers):
        chosen = index == selected_index
        y = sh * (0.50 + 0.11 * index)
        ui.text(surface, ("> " if chosen else "") + label, (sw / 2, y),
                round(22 * s), ui.GOLD if chosen else ui.TEXT, bold=chosen, anchor="center")  # fmt: skip
        ui.text(surface, consequence, (sw / 2, y + round(24 * s)), round(15 * s),
                color if chosen else ui.DIM, bold=chosen and index == 0, anchor="center")  # fmt: skip
    ui.text(surface, "ACHTUNG: Annehmen beendet das Spiel. Es gibt kein Zurück.",
            (sw / 2, sh * 0.76), round(16 * s), (240, 110, 100), bold=True, anchor="center")  # fmt: skip
    ui.text(surface, "[W]/[S]: wählen   [Enter]: antworten", (sw / 2, sh * 0.82), round(14 * s), ui.DIM,
            anchor="center")  # fmt: skip


def draw_portal_select_menu(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    offers: list[Any],
    selected_index: int,
) -> None:
    """Draw the portal universe selection overlay (Contract V22, Card E11).

    Each offer is a panel in the game's menu style: name, pitch, rule with its effect,
    rank, natives and the Zwischengegner waiting at the anchor point (bible 02).
    """
    from src.enemies import SPECIES
    from src.rules import DESCRIPTIONS_DE, NAMES_DE
    from src.universes.catalog import ALL_UNIVERSES

    ui.shade(surface, 205)
    sw, sh = surface.get_size()
    s = ui.scale_of(surface)
    ui.text(surface, "Der Portalrahmen", (sw / 2, 38 * s), round(30 * s), ui.GOLD,
            heading=True, anchor="center")  # fmt: skip
    ui.text(surface, "Wohin soll die Reise gehen?", (sw / 2, 74 * s), round(15 * s), ui.DIM,
            anchor="center")  # fmt: skip

    card_w, card_h, gap = round(400 * s), round(330 * s), round(36 * s)
    total = len(offers) * card_w + max(0, len(offers) - 1) * gap
    x = (sw - total) // 2
    top = round(110 * s)
    body = round(14 * s)
    line_h = round(18 * s)
    for i, offer in enumerate(offers):
        u = ALL_UNIVERSES.get(getattr(offer, "universe", ""))
        if u is None:
            continue
        selected = i == selected_index
        rect = pygame.Rect(x + i * (card_w + gap), top, card_w, card_h)
        ui.panel(surface, rect, alpha=245 if selected else 215)
        if selected:
            pygame.draw.rect(surface, ui.GOLD, rect.inflate(6, 6), 2)
        pad = round(16 * s)
        width = card_w - 2 * pad
        cx, cy = rect.x + pad, rect.y + pad
        ui.text(surface, u.name_de, (cx, cy), round(24 * s), ui.GOLD if selected else ui.TEXT,
                heading=True)  # fmt: skip
        cy += round(34 * s)
        ui.text(surface, f"Rang {getattr(offer, 'rank', 1)} von 3", (cx, cy), body, ui.DIM)
        cy += round(24 * s)
        for line in ui.wrap(u.pitch_de, body, width)[:3]:
            ui.text(surface, line, (cx, cy), body)
            cy += line_h
        cy += round(8 * s)
        rule = NAMES_DE.get(u.rule, u.rule)
        ui.text(surface, f"Regel: {rule}", (cx, cy), body, (160, 200, 240), bold=True)
        cy += line_h
        for line in ui.wrap(DESCRIPTIONS_DE.get(u.rule, ""), body, width)[:2]:
            ui.text(surface, line, (cx, cy), body, ui.DIM)
            cy += line_h
        cy += round(8 * s)
        natives = ", ".join(SPECIES[k].name_de for k in u.natives if k in SPECIES)
        for line in ui.wrap(f"Bewohner: {natives}", body, width)[:2]:
            ui.text(surface, line, (cx, cy), body, ui.DIM)
            cy += line_h
        boss = getattr(offer, "boss", None)
        if boss:
            name = SPECIES[boss].name_de if boss in SPECIES else boss
            warn, color = f"Am Ankerpunkt wartet: {name}", (235, 110, 100)
        else:
            warn, color = "Kein Zwischengegner am Ankerpunkt", (150, 175, 150)
        ui.text(surface, warn, (cx, rect.bottom - round(52 * s)), body, color, bold=True)
        hint = "[Enter] Durchschreiten" if selected else f"[{i + 1}] Auswählen"
        ui.text(surface, hint, (cx, rect.bottom - round(28 * s)), body,
                ui.GOLD if selected else ui.DIM)  # fmt: skip

    ui.text(surface, "[1]/[2] oder Pfeiltasten: wählen  |  [Enter]: durchschreiten  |  [Esc]: zurück",
            (sw / 2, sh - 40 * s), round(14 * s), ui.DIM, anchor="center")  # fmt: skip


def draw_trader_menu(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    run: Any,
    trader_key: str,
    selected_index: int,
) -> None:
    """Draw the trader buy menu (Contracts V19 §2, V22; Card E13)."""
    from src.samples import SAMPLE_NAMES
    from src.spells import BLOCKS
    from src.traders import TRADERS

    trader = TRADERS.get(trader_key)
    if trader is None:
        return

    ui.shade(surface, 205)
    sw, sh = surface.get_size()
    s = ui.scale_of(surface)
    body = round(14 * s)
    line_h = round(18 * s)

    ui.text(
        surface,
        trader.name,
        (sw / 2, 35 * s),
        round(28 * s),
        ui.GOLD,
        heading=True,
        anchor="center",
    )
    ui.text(
        surface,
        f'"{trader.greeting_de}"',
        (sw / 2, 68 * s),
        round(15 * s),
        ui.TEXT,
        anchor="center",
    )
    ui.text(
        surface,
        f"Eigenheit: {trader.quirk_de}",
        (sw / 2, 92 * s),
        round(13 * s),
        ui.DIM,
        anchor="center",
    )

    offers = run.trader_offers.get(trader_key, [])
    if not offers:
        ui.text(
            surface, "Alles ausverkauft!", (sw / 2, sh / 2), round(20 * s), ui.DIM, anchor="center"
        )
    else:
        card_w, card_h, gap = round(260 * s), round(220 * s), round(20 * s)
        total = len(offers) * card_w + max(0, len(offers) - 1) * gap
        x = (sw - total) // 2
        top = round(120 * s)
        pad = round(14 * s)
        width = card_w - 2 * pad

        for i, offer in enumerate(offers):
            selected = i == selected_index
            rect = pygame.Rect(x + i * (card_w + gap), top, card_w, card_h)
            ui.panel(surface, rect, alpha=245 if selected else 215)
            if selected:
                pygame.draw.rect(surface, ui.GOLD, rect.inflate(6, 6), 2)

            cx, cy = rect.x + pad, rect.y + pad
            if offer.kind == "block":
                block = BLOCKS.get(offer.key)
                name = block.name_de if block else offer.key
                desc = block.description_de if block else ""
            else:
                blessing_labels = {
                    "mana_max": "Geweihter Stab (+10 % Mana)",
                    "recharge": "Geweihter Stab (-10 % Ladezeit)",
                    "capacity": "Geweihter Stab (+1 Kapazität)",
                }
                name = blessing_labels.get(offer.blessing, "Geweihter Stab")
                desc = "Ein von Bruder Flosse gesegneter Zauberstab."

            ui.text(
                surface,
                name,
                (cx, cy),
                round(16 * s),
                ui.GOLD if selected else ui.TEXT,
                heading=True,
            )
            cy += round(28 * s)
            for line in ui.wrap(desc, body, width)[:3]:
                ui.text(surface, line, (cx, cy), body, ui.DIM)
                cy += line_h

            # Cost
            gold_price = round(offer.gold_cost * getattr(run, "price_factor", 1.0))
            cost_str = f"Preis: {gold_price} Gold"
            if offer.sample_cost:
                samples_str = ", ".join(
                    f"{count}x {SAMPLE_NAMES.get(k, k)}" for k, count in offer.sample_cost
                )
                cost_str += f" oder {samples_str} [T]"

            can_afford = run.gold >= gold_price
            price_color = ui.GOLD if can_afford else (235, 100, 100)
            ui.text(
                surface, cost_str, (cx, rect.bottom - round(48 * s)), body, price_color, bold=True
            )

            hint = "[Enter] Kaufen" if selected else f"[{i + 1}] Wählen"
            ui.text(
                surface,
                hint,
                (cx, rect.bottom - round(24 * s)),
                body,
                ui.GOLD if selected else ui.DIM,
            )

    draw_menu_note(surface, run)
    ui.text(
        surface,
        "Pfeiltasten: Angebot wählen  |  [Enter]: Kaufen  |  [T]: Proben-Tausch  |  [Esc]: Zurück",
        (sw / 2, sh - 35 * s),
        round(14 * s),
        ui.DIM,
        anchor="center",
    )


def draw_menu_note(surface: pygame.Surface, run: Any) -> None:
    """What the last purchase or build did, in big letters above the key hints."""
    if getattr(run, "menu_note_time", 0.0) <= 0 or not getattr(run, "menu_note", ""):
        return
    sw, sh = surface.get_size()
    s = ui.scale_of(surface)
    ok = run.menu_note_ok
    fade = min(1.0, run.menu_note_time / 0.5)
    color = (120, 225, 130) if ok else (240, 110, 100)
    color = tuple(round(c * (0.4 + 0.6 * fade)) for c in color)
    size = round(20 * s)
    width = ui.font(size, bold=True).size(run.menu_note)[0] + round(40 * s)
    rect = pygame.Rect(0, 0, width, round(36 * s))
    rect.center = (round(sw / 2), round(sh - 78 * s))
    ui.panel(surface, rect, alpha=240, studs=False)
    pygame.draw.rect(surface, color, rect, 2)
    ui.text(surface, run.menu_note, rect.center, size, color, bold=True, anchor="center")


def draw_fabricator_menu(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    run: Any,
    selected_index: int,
) -> None:
    """Draw the fabricator craft menu (Contracts V20 §1, V22; Card E12)."""
    from src.fabricator import MAX_BUILDS_PER_VISIT, build_cost
    from src.samples import SAMPLE_NAMES
    from src.spells import BLOCKS

    ui.shade(surface, 205)
    sw, sh = surface.get_size()
    s = ui.scale_of(surface)
    body = round(14 * s)

    built = getattr(getattr(run, "fabricator", None), "builds_this_visit", 0)
    left = max(0, MAX_BUILDS_PER_VISIT - built)

    ui.text(
        surface,
        "Der Fabrikator",
        (sw / 2, 35 * s),
        round(28 * s),
        ui.GOLD,
        heading=True,
        anchor="center",
    )
    sub = f"Bauten diesen Besuch verbleibend: {left} von {MAX_BUILDS_PER_VISIT}"
    ui.text(
        surface,
        sub,
        (sw / 2, 68 * s),
        round(15 * s),
        ui.TEXT if left > 0 else (235, 100, 100),
        anchor="center",
    )

    blueprints = list(getattr(getattr(run, "records", None), "blueprints", []))
    if not blueprints:
        ui.text(
            surface,
            "Keine Baupläne gefunden! Finde Bauplan-Splitter in den Welten.",
            (sw / 2, sh / 2),
            round(18 * s),
            ui.DIM,
            anchor="center",
        )
    else:
        # Display recipes in a scrollable list or cards
        card_w, card_h = round(620 * s), round(52 * s)
        gap = round(8 * s)
        visible_count = min(len(blueprints), 6)
        start_idx = max(0, min(selected_index - 2, len(blueprints) - visible_count))
        top = round(105 * s)
        x = (sw - card_w) // 2

        for i in range(start_idx, min(len(blueprints), start_idx + visible_count)):
            bp_key = blueprints[i]
            block = BLOCKS.get(bp_key)
            name = block.name_de if block else bp_key
            selected = i == selected_index
            rec = build_cost(bp_key, getattr(getattr(run, "plan", None), "slot", 0) + 1)
            can_craft, reason = (
                run.fabricator.can_build(run, bp_key) if run.fabricator else (False, "")
            )

            rect = pygame.Rect(x, top + (i - start_idx) * (card_h + gap), card_w, card_h)
            ui.panel(surface, rect, alpha=245 if selected else 215)
            if selected:
                pygame.draw.rect(surface, ui.GOLD, rect.inflate(4, 4), 2)

            cx, cy = rect.x + round(12 * s), rect.y + round(8 * s)
            title_col = ui.GOLD if selected else (ui.TEXT if can_craft else ui.DIM)
            ui.text(surface, name, (cx, cy), round(16 * s), title_col, bold=selected)

            # Details: Gold, samples, shards
            cost_parts = [f"{rec.gold} Gold", f"{rec.universe_samples}x Universums-Probe"]
            if rec.blueprint_shards:
                cost_parts.append(f"{rec.blueprint_shards}x Splitter")
            if rec.special_samples:
                spec_names = "/".join(SAMPLE_NAMES.get(k, k) for k in rec.special_samples[:2])
                cost_parts.append(f"1x {spec_names}")
            cost_line = " · ".join(cost_parts)
            ui.text(surface, cost_line, (cx, cy + round(20 * s)), body, (180, 200, 220))

            status_col = (100, 220, 120) if can_craft else (235, 120, 100)
            status_txt = "[Enter] Bauen" if can_craft else reason
            ui.text(
                surface,
                status_txt,
                (rect.right - round(12 * s), cy),  # beside the name: the cost line is long
                body,
                status_col,
                anchor="topright",
            )

        # what the selected module does (playtest 2026-12: you bought blind before)
        selected_key = blueprints[max(0, min(selected_index, len(blueprints) - 1))]
        _draw_block_details(
            surface,
            selected_key,
            pygame.Rect(
                x,
                top + visible_count * (card_h + gap) + round(4 * s),
                card_w,
                min(
                    round(150 * s),
                    round(sh - 100 * s) - (top + visible_count * (card_h + gap) + round(4 * s)),
                ),
            ),
        )

    draw_menu_note(surface, run)
    ui.text(
        surface,
        "Pfeiltasten: Bauplan wählen  |  [Enter]: Modul bauen  |  [Esc]: Zurück",
        (sw / 2, sh - 35 * s),
        round(14 * s),
        ui.DIM,
        anchor="center",
    )


def _draw_block_details(surface: pygame.Surface, key: str, rect: pygame.Rect) -> None:
    """Icon, name and effect of one building block (the hover lines of the inventory)."""
    from src.hover import block_lines
    from src.spells import CATALOG

    block = CATALOG.get(key)
    if block is None or rect.height < 40:
        return
    s = ui.scale_of(surface)
    ui.panel(surface, rect, alpha=235, studs=False)
    pad = round(10 * s)
    icon = round(32 * s)
    surface.blit(ui.block_icon(key, icon), (rect.x + pad, rect.y + pad))
    ui.text(surface, f"Wirkung: {block.name_de}", (rect.x + 2 * pad + icon, rect.y + pad),
            round(16 * s), ui.GOLD, heading=True)  # fmt: skip
    body = round(13 * s)
    line_h = round(17 * s)
    y = rect.y + pad + round(22 * s)
    width = rect.width - 3 * pad - icon
    for line in block_lines(block):
        for part in ui.wrap(line, body, width):
            if y + line_h > rect.bottom - pad // 2:
                return
            ui.text(surface, part, (rect.x + 2 * pad + icon, y), body, ui.TEXT)
            y += line_h


def draw_experiment_menu(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    run: Any,
    selected_index: int,
) -> None:
    """Draw the experiment couch selection overlay (Contracts V18, V19 §1; Card E16)."""
    from src.economy import experiment_reroll_price
    from src.perks import PERK_BY_KEY

    ui.shade(surface, 205)
    sw, sh = surface.get_size()
    s = ui.scale_of(surface)
    body = round(14 * s)
    line_h = round(18 * s)

    ui.text(
        surface,
        "Die Experimentierliege",
        (sw / 2, 35 * s),
        round(28 * s),
        ui.GOLD,
        heading=True,
        anchor="center",
    )
    ui.text(
        surface,
        "Wähle ein Selbstexperiment für diesen Besuch. Die Wirkung bleibt dauerhaft.",
        (sw / 2, 68 * s),
        round(15 * s),
        ui.TEXT,
        anchor="center",
    )

    offers = getattr(run, "experiment_offers", [])
    if getattr(run, "experiment_picked", False):
        ui.text(
            surface,
            "Du hast für diesen Besuch bereits ein Experiment gewählt!",
            (sw / 2, sh / 2),
            round(20 * s),
            ui.GOOD,
            anchor="center",
        )
    elif not offers:
        ui.text(
            surface,
            "Keine Experimente verfügbar.",
            (sw / 2, sh / 2),
            round(20 * s),
            ui.DIM,
            anchor="center",
        )
    else:
        card_w, card_h, gap = round(320 * s), round(240 * s), round(24 * s)
        total = len(offers) * card_w + max(0, len(offers) - 1) * gap
        x = (sw - total) // 2
        top = round(110 * s)
        pad = round(16 * s)
        width = card_w - 2 * pad

        for i, perk_key in enumerate(offers):
            selected = i == selected_index
            rect = pygame.Rect(x + i * (card_w + gap), top, card_w, card_h)
            ui.panel(surface, rect, alpha=245 if selected else 215)
            if selected:
                pygame.draw.rect(surface, ui.GOLD, rect.inflate(6, 6), 2)

            perk = PERK_BY_KEY.get(perk_key)
            name = perk.name_de if perk else perk_key
            desc = perk.description_de if perk else ""

            cx, cy = rect.x + pad, rect.y + pad
            ui.text(
                surface,
                name,
                (cx, cy),
                round(18 * s),
                ui.GOLD if selected else ui.TEXT,
                heading=True,
            )
            cy += round(32 * s)
            for line in ui.wrap(desc, body, width)[:5]:
                ui.text(surface, line, (cx, cy), body)
                cy += line_h

            hint = "[Enter] Experiment wählen" if selected else f"[{i + 1}] Auswählen"
            ui.text(
                surface,
                hint,
                (cx, rect.bottom - round(26 * s)),
                body,
                ui.GOLD if selected else ui.DIM,
            )

    # Reroll cost info
    free_rerolls = getattr(getattr(run, "inventory", None), "rerolls", 0)
    if free_rerolls > 0:
        reroll_info = f"[R] Neu würfeln (Gratis: noch {free_rerolls})"
    else:
        reroll_cost = experiment_reroll_price(getattr(run, "experiment_rerolls", 0))
        reroll_info = f"[R] Neu würfeln ({reroll_cost} Gold)"

    ui.text(
        surface,
        f"Pfeiltasten/[1-3]: wählen  |  [Enter]: anwenden  |  {reroll_info}  |  [Esc]: Zurück",
        (sw / 2, sh - 35 * s),
        round(14 * s),
        ui.DIM,
        anchor="center",
    )


MINIGAME_TOOL_NAMES: dict[str, str] = {
    "blast": "Sprengen",
    "dig": "Graben",
    "ignite": "Zünden",
    "pour": "Gießen",
}
_minigame_sheets: dict[str, Any] = {}


def minigame_view(surface: pygame.Surface) -> tuple[pygame.Rect, int]:
    """Screen rectangle of the 160x120 minigame field and its integer zoom."""
    from src.minigames import MINIGAME_WORLD_SIZE

    mw, mh = MINIGAME_WORLD_SIZE
    sw, sh = surface.get_size()
    zoom = max(1, min((sw - 160) // mw, (sh - 260) // mh))
    rect = pygame.Rect((sw - mw * zoom) // 2, (sh - mh * zoom) // 2 + 10, mw * zoom, mh * zoom)
    return rect, zoom


def _minigame_world_surface(mg: Any) -> pygame.Surface:
    """The minigame world, one pixel per cell, using the puzzle's own material palette."""
    from src import materials as mat

    world = mg.world
    image = pygame.image.frombuffer(bytes(world.grid), (world.width, world.height), "P")
    colors = getattr(mg, "palette", None) or [m.color for m in mat.MATERIALS]
    image.set_palette(colors + [(255, 0, 255)] * (256 - len(colors)))
    return image


def _target_sprite(kind: str, size: int) -> pygame.Surface | None:
    """First idle frame of the agent / Klonita sheet, scaled to ``size`` pixels high."""
    from src.sprite_render import ASSET_ROOT

    name = "klonita" if kind == "klonita" else "agent_streife"
    key = f"{name}:{size}"
    if key not in _minigame_sheets:
        surf = None
        png = ASSET_ROOT / "charaktere" / f"{name}.png"
        if png.is_file():
            from src.sprites import load_sheet_meta

            meta = load_sheet_meta(png.with_suffix(".json"))
            sheet = pygame.image.load(str(png)).convert_alpha()
            fw, fh = meta.frame_size
            row = meta.anims["idle"].row if "idle" in meta.anims else 0
            frame = sheet.subsurface((0, row * fh, fw, fh))
            surf = pygame.transform.scale(frame, (max(1, fw * size // fh), size))
        _minigame_sheets[key] = surf
    return _minigame_sheets[key]


def draw_minigame_overlay(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    run: Any,
) -> None:
    """Draw the active minigame: its field, timed targets or physics puzzle, tools and result."""
    mg = getattr(run, "active_minigame", None)
    if mg is None:
        return
    ui.shade(surface, 215)
    sw, _sh = surface.get_size()
    s = ui.scale_of(surface)
    view, zoom = minigame_view(surface)
    ui.panel(surface, view.inflate(round(40 * s), round(150 * s)), alpha=240)
    title = getattr(mg, "title_de", "") or "Minispiel"
    ui.text(surface, title, (sw / 2, view.top - 66 * s), round(22 * s), ui.GOLD, heading=True,
            anchor="center")  # fmt: skip
    goal = getattr(mg, "goal_de", "")
    if goal:
        ui.text(surface, goal, (sw / 2, view.top - 42 * s), round(13 * s), ui.TEXT, anchor="center")
    elapsed = getattr(mg, "_elapsed", None)
    elapsed = getattr(mg, "elapsed", 0.0) if elapsed is None else elapsed
    left = max(0.0, getattr(mg, "time_limit", 15.0) - elapsed)
    ui.text(surface, f"Zeit: {left:4.1f} s", (view.left, view.top - 24 * s), round(14 * s))
    if hasattr(mg, "score"):
        ui.text(
            surface,
            f"Punkte: {mg.score}  (Ziel: 8 | Bonus: 14)",
            (view.right, view.top - 24 * s),
            round(14 * s),
            ui.GOLD,
            anchor="topright",
        )

    if hasattr(mg, "targets"):  # Schießstand: 3 wooden lanes with timed pop-up targets
        from src.minigames.schiessstand import LANE_YS

        pygame.draw.rect(surface, (42, 32, 36), view)
        for ly in LANE_YS:
            sy = view.y + int((ly + 7) * zoom)
            pygame.draw.rect(surface, (92, 62, 42), (view.x, sy, view.width, max(3, zoom * 2)))
            pygame.draw.line(surface, (130, 92, 62), (view.x, sy), (view.right, sy), 1)
        size = max(12, 16 * zoom)
        for target in mg.targets:
            if not target.is_visible(elapsed):
                continue
            prog = target.pop_progress(elapsed)
            cx = view.x + int(target.x * zoom)
            cy = view.y + int(target.y * zoom + (1.0 - prog) * size * 0.45)
            sprite = _target_sprite(target.kind, size)
            if sprite is not None:
                surface.blit(sprite, sprite.get_rect(center=(cx, cy)))
            else:
                color = (235, 110, 100) if target.kind == "agent" else (180, 140, 240)
                pygame.draw.circle(surface, color, (cx, cy), size // 2)
            rem = max(0.0, 1.0 - (elapsed - target.spawn_time) / max(0.1, target.visible_time))
            bar_w = max(8, size)
            bar_x = cx - bar_w // 2
            bar_y = cy + size // 2 + 2
            pygame.draw.rect(surface, (28, 22, 26), (bar_x, bar_y, bar_w, 3))
            bar_col = (110, 220, 130) if target.kind == "agent" else (195, 140, 240)
            pygame.draw.rect(surface, bar_col, (bar_x, bar_y, int(bar_w * rem), 3))
        for p in getattr(mg, "popups", ()):
            px = view.x + int(p["x"] * zoom)
            py = view.y + int(p["y"] * zoom)
            ui.text(surface, p["text"], (px, py), round(14 * s), p["color"], bold=True, anchor="center")
        mx, my = pygame.mouse.get_pos()
        if view.collidepoint((mx, my)):
            pygame.draw.circle(surface, ui.GOLD, (mx, my), max(6, round(8 * s)), 1)
            pygame.draw.line(surface, ui.GOLD, (mx - 4, my), (mx + 4, my), 1)
            pygame.draw.line(surface, ui.GOLD, (mx, my - 4), (mx, my + 4), 1)
        hint = "Klick auf aktive Ziele: Agent +1, Klonita −3"
    else:  # Physik-o-Mat: the puzzle world itself
        field = _minigame_world_surface(mg)
        surface.blit(pygame.transform.scale(field, view.size), view.topleft)
        for bx0, by0, bx1, by1 in getattr(mg, "blocked_zones", ()):
            brect = pygame.Rect(
                view.x + bx0 * zoom, view.y + by0 * zoom, (bx1 - bx0) * zoom, (by1 - by0) * zoom
            )
            pygame.draw.rect(surface, (210, 80, 80), brect, 1)
        for label, lx, ly in getattr(mg, "zone_labels", ()):
            ui.text(
                surface,
                label,
                (view.x + lx * zoom, view.y + ly * zoom),
                round(11 * s),
                ui.TEXT,
                anchor="center",
            )
        for ant in getattr(mg, "custom_state", {}).get("ants", []):
            if isinstance(ant, (list, tuple)):
                ax, ay = ant[0], ant[1]
            else:
                ax, ay = ant, mg.custom_state.get("ants_y", 90.0)
            pos = (view.x + int(ax * zoom), view.y + int(ay * zoom))
            pygame.draw.circle(surface, (215, 70, 50), pos, max(2, zoom))
        tool = getattr(run, "minigame_tool", "blast")
        allowed = getattr(mg, "allowed_tools", ("blast", "dig", "ignite", "pour"))
        charges = getattr(mg, "tool_charges", {})
        x = view.left
        for i, key in enumerate(allowed):
            label = MINIGAME_TOOL_NAMES.get(key, key)
            cnt = f" ({charges[key]})" if key in charges else ""
            text = f"[{i + 1}] {label}{cnt}"
            rect = ui.text(surface, text, (x, view.bottom + 12 * s), round(14 * s),
                           ui.GOLD if key == tool else ui.DIM, bold=key == tool)  # fmt: skip
            x = rect.right + round(20 * s)
        fb = getattr(mg, "feedback_de", "")
        if fb:
            ui.text(surface, fb, (sw / 2, view.bottom - 14 * s), round(13 * s), ui.BAD, anchor="center")
        hint = "Werkzeug wählen [1-4], dann ins Bild klicken (gedrückt halten zum Gießen)"
    pygame.draw.rect(surface, ui.GOLD, view, 1)

    if mg.result is not None:
        res = mg.result
        ui.text(surface, res.message_de, (sw / 2, view.centery), round(26 * s),
                ui.GOOD if res.won else ui.BAD, heading=True, anchor="center")  # fmt: skip
        hint = "[Esc] Zurück in die Werkstatt"
    else:
        hint += "  |  [Esc] Aufgeben"
    ui.text(surface, hint, (sw / 2, view.bottom + 44 * s), round(14 * s), ui.DIM, anchor="center")
