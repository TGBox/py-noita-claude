"""Hand-drawn creature sprites (plan "Verbesserungen" 2026-12, phase 6).

The first generation of creature art was drawn by code from rectangles and ellipses
and reads as placeholder. Here creatures are drawn pixel by pixel as character grids
with a palette, as bible chapter 01 asks ("Pixelraster im Code"). Pilot: the natives of
the Aktenhalde (Aktenfresser, Stempler). More universes follow once the pilot is
approved.
"""

from __future__ import annotations

from tools.sprites import PixelCanvas

INK = (28, 20, 32, 255)

AKTENFRESSER_PALETTE: dict[str, tuple[int, int, int, int]] = {
    "o": INK,
    "P": (246, 240, 222, 255),  # paper light
    "p": (226, 216, 190, 255),  # paper
    "q": (186, 172, 146, 255),  # paper shadow
    "M": (230, 196, 128, 255),  # manila light
    "m": (200, 160, 96, 255),  # manila
    "n": (146, 108, 60, 255),  # manila dark
    "S": (206, 214, 226, 255),  # steel (paperclip teeth, binder clips)
    "s": (120, 130, 148, 255),  # steel dark
    "w": (250, 250, 255, 255),  # eye white
    "k": (20, 16, 26, 255),  # pupil
    "R": (156, 34, 52, 255),  # mouth inside
    "r": (204, 64, 78, 255),  # gums
    "Y": (250, 224, 74, 255),  # post-it tongue
    "y": (210, 172, 40, 255),  # post-it shadow
    "x": (96, 104, 140, 255),  # ink lines on the paper
}

# rows above the mouth: a crooked stack of folders with sheets sticking out, one
# big angry eye under a furrowed brow
_AF_TOP = (
    "......o..o.o..........",
    ".....oPooPoPo.........",
    "....oPxPPxPPPo........",
    "...oMMMMMMMMMMMMo.....",
    "..oMmmmmmmmmmmmmMo....",
    "..oPPPPPPPPokkkkPPo...",
    "..oPxxPPxPPwwwkkPPo...",
    "..oPPPPPPPPwwkkkPxo...",
    "..oqqqqqqqqqwkkqqqo...",
    "..onnnnnnnnnnnnnnnno..",
)
_AF_CLOSED = (
    "..oSnnSnnSnnSnnSnnSo..",
    "..omSmmSmmSmmSmmSmmo..",
)
_AF_OPEN = (
    "..oSRRSRRSRRSRRSRRSo..",
    "..oRRRRRRRRRRRRRRRRo..",
    "..oRRRRRRYYYYYRRRRRo..",
    "..omSmmSmmSYyYmSmmmo..",
)
_AF_BOTTOM = (
    "..oMmmmmmmmmmYymmmMo..",
    "..oPxPPPxPPPPPPxPPPo..",
    "...oooooooooooooooo...",
)
_AF_LEGS = {
    0: ("....oSo..oSo..oSo.....", "...ooSoo.oSoo.oSoo...."),
    1: ("...oSo...oSo...oSo....", "..ooSo..ooSo...oSoo..."),
    -1: (".....oSo..oSo..oSo....", "....oSoo.oSoo..ooSoo.."),
}

STEMPLER_PALETTE: dict[str, tuple[int, int, int, int]] = {
    "o": INK,
    "U": (156, 96, 196, 255),  # ink pad tin light
    "u": (112, 62, 152, 255),  # ink pad tin
    "v": (72, 36, 104, 255),  # ink pad shadow
    "g": (214, 222, 234, 255),  # glasses rim
    "e": (250, 250, 255, 255),  # eye white
    "k": (20, 16, 26, 255),  # eyes
    "n": (232, 176, 140, 255),  # nose
    "W": (214, 150, 86, 255),  # wood light
    "w": (168, 106, 56, 255),  # wood
    "d": (112, 66, 36, 255),  # wood dark
    "B": (236, 196, 76, 255),  # brass
    "R": (232, 70, 78, 255),  # stamp ink light
    "r": (168, 32, 46, 255),  # stamp ink
    "L": (58, 52, 70, 255),  # thin legs
}

# the giant stamp (held as an arm): a turned wooden handle on a block wider than the
# Stempler itself, red ink on its face
_ST_STAMP = (
    ".....oooo.....",
    "....oWWWwo....",
    "....oWwwdo....",
    ".....owdo.....",
    ".....oWdo.....",
    "...ooBBBBoo...",
    ".ooWWWWWWWWdoo",
    "oWWwwwwwwwwwdo",
    "owwwwwwwwwwddo",
    "oRRRRRRRRRRrro",
    ".oooooooooooo.",
)
_ST_BODY = (
    "..ooooooo..",
    ".oUUUUUUUo.",
    "oUuuuuuuuuo",
    "oUoooouoooo",
    "oUgekgggekg",
    "oUoooonnooo",
    "oUuuuunnnuo",
    "ouuuuuuuuuo",
    "ouuvvvvvvuo",
    "ovvvvvvvvvo",
    ".ooooooooo.",
)
_ST_LEGS = {
    0: ("..oLo.oLo..", "..oLo.oLo..", ".ooLo.oLoo.", ".oo.....oo."),
    1: ("..oLo.oLo..", ".oLo...oLo.", ".oLo...oLo.", "oo.......oo"),
    -1: ("..oLo.oLo..", "...oLooLo..", "...oLoLo...", "..ooo.ooo.."),
}


def _grid(canvas: PixelCanvas, rows, palette, x0: int = 0, y0: int = 0) -> None:
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            color = palette.get(ch)
            if color is not None:
                canvas.set_px(x0 + dx, y0 + dy, color)


def _lean(rows: tuple[str, ...], lean: int, upto: int) -> tuple[str, ...]:
    """Shift the upper ``upto`` rows sideways: the stack sways as it walks."""
    out = []
    for i, row in enumerate(rows):
        if i < upto and lean > 0:
            row = "." * lean + row[:-lean]
        elif i < upto and lean < 0:
            row = row[-lean:] + "." * -lean
        out.append(row)
    return tuple(out)


def draw_aktenfresser(
    lift: int = 0, mouth_open: bool = False, stride: int = 0, lean: int = 0
) -> PixelCanvas:
    """22x18: a living stack of files with a zipper mouth and binder-clip feet."""
    c = PixelCanvas(22, 18)
    mouth = _AF_OPEN if mouth_open else _AF_CLOSED
    top = _lean(_AF_TOP, lean, 5)
    rows = (*top, *mouth, *_AF_BOTTOM, *_AF_LEGS[max(-1, min(1, stride))])
    top = 18 - len(rows) - lift
    _grid(c, rows, AKTENFRESSER_PALETTE, 0, max(0, top))
    return c


def draw_stempler(raise_: int = 1, stride: int = 0, lift: int = 0) -> PixelCanvas:
    """20x26: a hunched ink pad on thin legs, glasses on its nose, a giant stamp as arm.

    ``raise_``: 0 = stamp struck down, 1 = held, 2 = raised high (wind-up)."""
    c = PixelCanvas(20, 26)
    legs = _ST_LEGS[max(-1, min(1, stride))]
    body_y = 26 - len(legs) - len(_ST_BODY) - lift
    _grid(c, _ST_BODY, STEMPLER_PALETTE, 0, body_y)
    _grid(c, legs, STEMPLER_PALETTE, 0, 26 - len(legs) - min(lift, 1))
    stamp_y = {0: body_y + 4, 1: body_y - 8, 2: body_y - 11}[max(0, min(2, raise_))]
    _grid(c, _ST_STAMP, STEMPLER_PALETTE, 6, max(0, stamp_y))
    # the arm: a thin wooden rod from the body's side to the stamp's handle
    arm_from = (10, body_y + 6)
    arm_to = (12, max(0, stamp_y) + 5)
    steps = max(1, abs(arm_to[1] - arm_from[1]))
    for i in range(steps + 1):
        t = i / steps
        x = round(arm_from[0] + (arm_to[0] - arm_from[0]) * t)
        y = round(arm_from[1] + (arm_to[1] - arm_from[1]) * t)
        if c.get_px(x, y)[3] == 0:
            c.set_px(x, y, STEMPLER_PALETTE["d"])
            c.set_px(x + 1, y, INK)
    return c
