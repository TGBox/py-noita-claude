"""The six bosses of the universes (plan "Verbesserungen" 2026-12, phase 6).

Built from layers like the mid-bosses in ``sprites_large``; each boss is one whole figure
per frame. Everything faces right, the last two rows of a frame are the ground line.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from tools.sprites import PixelCanvas
from tools.sprites_large import (
    ACID,
    AMBER,
    ANT,
    BONE,
    CAPS,
    CYAN,
    DARK,
    GHOST,
    GOLD,
    JELLY,
    NEON,
    PAPER,
    PATINA,
    PUPIL,
    RED,
    STEEL,
    STEM,
    WHITE,
    Anims,
    Figure,
    _curve,
    ramp,
)
from tools.sprites_natives import Color, rgb

# ----------------------------------------------------------------- Weltenherz

MUSCLE = ramp((255, 176, 160), (232, 76, 80), (178, 32, 54), (104, 14, 42))
VENOUS = ramp((196, 190, 255), (124, 110, 206), (82, 64, 158), (46, 32, 102))
EMBER = ramp((255, 255, 210), (255, 220, 110), (255, 140, 50), (214, 60, 40))


def weltenherz(beat: float = 0, look: int = 0, lid: int = 0, ember: int = 0) -> PixelCanvas:
    """The heart of a world: an anatomical heart on torn vessels, rooted in the floor, with
    one eye whose iris is a small blue planet."""
    fig = Figure((84, 80))
    cx, cy, r = 42, 44, 1 + beat
    for sx, ex, k in ((-15, -32, 0), (-7, -16, 1), (6, 13, 0), (15, 31, 1)):  # roots
        fig.add(fig.layer().limb([(cx + sx, cy + 16), (cx + (sx + ex) / 2 + k * 2, cy + 25), (cx + ex, 77)], 4.2, 1.8, MUSCLE if k else VENOUS))
    fig.add(fig.layer().limb([(cx + 12, cy - 14), (cx + 19, cy - 26), (cx + 28 + beat * 20, cy - 33)], 5, 4, VENOUS))
    fig.add(fig.layer().ball(cx + 29 + beat * 20, cy - 34, 3, 3.6, DARK))
    arch = [(cx - 4, cy - 12), (cx - 6, cy - 29), (cx + 6, cy - 36), (cx + 13, cy - 24), (cx + 12, cy - 12)]
    fig.add(fig.layer().limb(arch, 6.5, 5, MUSCLE))  # the aorta
    for ax, tx in ((-3, -8), (3, 2), (8, 12)):
        fig.add(fig.layer().limb([(cx + ax, cy - 33), (cx + tx, cy - 42 + abs(tx - 2) * 0.2)], 2.6, 2.2, MUSCLE))
        fig.canvas.set_px(cx + tx, round(cy - 43 + abs(tx - 2) * 0.2), PUPIL)
    fig.add(fig.layer().limb([(cx - 15, cy - 8), (cx - 20, cy - 24), (cx - 29 - beat * 20, cy - 30)], 5, 4, VENOUS))
    fig.add(fig.layer().ball(cx - 30 - beat * 20, cy - 31, 3, 3.6, DARK))
    fig.add(fig.layer().ball(cx - 14, cy - 9, 11 * r, 9 * r, VENOUS))  # atrium
    body = fig.layer()

    def muscle(x: float, y: float) -> float | None:
        v = (y - (cy - 19 * r)) / (43 * r)
        if not 0 <= v <= 1:
            return None
        half = 22 * r * math.sin(math.pi * min(1.0, 0.07 + 0.93 * v**0.8)) ** 0.62
        mid = cx + 2 + 5 * v * v
        u = (x - mid) / max(half, 0.5)
        return None if abs(u) > 1 else 0.95 - 0.75 * (u + 0.35) ** 2 - 1.15 * v

    body.fill((0, 0, 83, 79), muscle, MUSCLE)
    veins = (((-16, -9), (-9, -3), (-13, 6)), ((-9, -3), (-14, 0), (-17, 0)), ((20, -10), (17, 2), (20, 8)), ((17, 2), (14, 10), (15, 17)), ((-8, 11), (-3, 17), (1, 21)), ((6, 15), (8, 19), (5, 22)))
    for vein in veins:
        line = _curve([(cx + x * r, cy + y * r) for x, y in vein])
        body.on(line, EMBER[1] if ember else VENOUS[1])
        body.on([(x + 1, y) for x, y in line], EMBER[2] if ember else VENOUS[2])
    if ember > 1:
        body.on([(x, y + 1) for vein in veins for x, y in _curve([(cx + a * r, cy + b * r) for a, b in vein])], EMBER[0])
    fig.add(body)
    ex, ey = cx + 3, cy + 1
    socket = fig.layer().ball(ex, ey, 11, 9 - lid * 2, ramp((190, 60, 70), (140, 30, 50), (120, 20, 44), (84, 10, 36)))
    fig.add(socket)
    white = fig.layer().ball(ex, ey, 9, 7 - lid * 2.6, BONE)
    fig.add(white)
    if lid < 2:
        iris = fig.layer().ball(ex + 2 + look, ey, 5, 5 - lid, CYAN)
        iris.on([(ex + look + a, ey + b) for a, b in ((-1, -3), (0, -3), (-2, -2), (-1, -2), (0, -2), (-1, -1), (4, -2), (5, -1), (4, -1), (3, 2), (4, 2), (3, 3), (0, 3))], rgb(92, 196, 90))  # continents
        fig.add(iris, None)
        fig.add(fig.layer().ball(ex + 2.4 + look, ey, 1.6, 2.6 - lid, ramp(*[(20, 16, 26)] * 4)), None)
        fig.canvas.set_px(ex + look, ey - 3, WHITE)
    return fig.canvas


# --------------------------------------------------------------- Oberstempler

DESK = ramp((236, 180, 124), (190, 122, 74), (138, 78, 50), (84, 44, 38))


def _stamp(fig: Figure, x: float, y: float) -> None:
    """A rubber stamp as big as a door; (x, y) is the middle of its rubber face."""
    fig.add(fig.layer().poly([(x - 9, y - 5), (x + 10, y - 5), (x + 10, y - 1), (x - 9, y - 1)], RED))
    block = fig.layer().poly([(x - 8, y - 12), (x + 9, y - 12), (x + 10, y - 5), (x - 9, y - 5)], DESK)
    fig.add(block)
    fig.add(fig.layer().poly([(x - 2, y - 18), (x + 3, y - 18), (x + 4, y - 12), (x - 3, y - 12)], GOLD))
    fig.add(fig.layer().ball(x + 0.5, y - 20, 5, 4, DESK))


def oberstempler(left: float = 0, right: float = 0, step: int = 0, angry: int = 0, tick: int = 0, dy: int = 0) -> PixelCanvas:
    """The chief clerk: two desks on top of each other, an office clock for a face and a
    stamp at the end of each arm. ``left``/``right`` lift the stamps."""
    fig = Figure((92, 76))
    cx, ground = 46, 73
    for side in (-1, 1):  # turned desk legs
        lift = 3 if step == side else 0
        x = cx + side * 11 + step * 2
        leg = fig.layer().poly([(x - 4, 56 + dy), (x + 5, 56 + dy), (x + 3, ground - 2 - lift), (x - 2, ground - 2 - lift)], DESK)
        leg.ball(x + 0.5, 62, 4.5, 2.5, DESK)
        fig.add(leg)
        fig.add(fig.layer().ball(x + 1.5, ground - 1 - lift, 6, 2.6, DARK))
    far = (cx - 33, ground - 1 - left)
    fig.add(fig.layer().limb([(cx - 16, 33 + dy), (cx - 31, 30 + dy - left * 0.3), (far[0], far[1] - 21)], 4.2, 3.4, DARK))
    _stamp(fig, *far)
    low = fig.layer().poly([(cx - 19, 43 + dy), (cx + 20, 43 + dy), (cx + 18, 58 + dy), (cx - 17, 58 + dy)], DESK)
    fig.add(low)
    fig.add(fig.layer().poly([(cx - 22, 40 + dy), (cx + 23, 40 + dy), (cx + 23, 44 + dy), (cx - 22, 44 + dy)], DESK, flat=1))
    for dx in (-15, 2):  # drawers; paper sticks out of one
        fig.grid(("ooooooooooooo", "oDDDDDDDDDDDo", "oDddddGGddddo", "oDdddddgddddo", "oDddddddddddo", "ooooooooooooo"),
                 cx + dx, 47 + dy, {"D": DESK[1], "d": DESK[2], "G": GOLD[1], "g": GOLD[3]})  # fmt: skip
    fig.grid(("PPPPPP", "pPPppP"), cx - 13, 46 + dy, {"P": PAPER[0], "p": PAPER[2]})
    top = fig.layer().poly([(cx - 15, 27 + dy), (cx + 16, 27 + dy), (cx + 16, 40 + dy), (cx - 15, 40 + dy)], DARK)  # the waistcoat
    fig.add(top)
    shirt = fig.layer().poly([(cx - 5, 27 + dy), (cx + 7, 27 + dy), (cx + 1, 40 + dy)], PAPER, flat=1)
    fig.add(shirt, DARK[3])
    fig.grid((".RR.", ".rR.", "RRRR", "RrRR", "RRRr", ".RR.", ".R.."), cx - 1, 28 + dy, {"R": RED[1], "r": RED[2]})
    fig.grid(("GGG", "GrG", "GGG", ".r."), cx + 10, 31 + dy, {"G": GOLD[1], "r": RED[1]})  # an order
    for i, (dx, high) in enumerate(((-23, 7), (17, 10))):  # stacks of files as epaulettes
        for k in range(high // 2):
            fig.add(fig.layer().poly([(cx + dx + (k * 3 + i) % 3, 27 - k * 3 + dy), (cx + dx + 10 + (k * 3 + i) % 3, 27 - k * 3 + dy), (cx + dx + 10 + k % 2, 30 - k * 3 + dy), (cx + dx + k % 2, 30 - k * 3 + dy)], PAPER if k % 2 else ramp((246, 214, 150), (220, 176, 104), (178, 130, 68), (118, 80, 44))))
    fy = 15 + dy
    fig.add(fig.layer().ball(cx + 1, fy, 13.5, 13, GOLD))
    dial = fig.layer().ball(cx + 1, fy, 11, 10.5, ramp((255, 255, 250), (250, 246, 232), (236, 228, 208), (206, 194, 174)))
    for a in range(12):
        rad = a * math.pi / 6
        dial.on([(cx + 1 + 9 * math.sin(rad), fy - 8.6 * math.cos(rad))], RED[2] if a % 3 == 0 else PUPIL)
    fig.add(dial, GOLD[3])
    eye = RED[1] if angry else PUPIL
    fig.grid(("oo....oo", ".oo..oo.") if angry else ("ooo..ooo", "........"), cx - 2, fy - 6, {})
    fig.grid(("WW..WW", "We..eW"), cx - 1, fy - 4, {"W": WHITE, "e": eye})
    fig.grid(("ee",), cx, fy - 3, {"e": eye}) if angry else None
    hand = 1.6 + tick * 0.5  # the hands of the clock are his moustache
    for turn, length in ((hand, 8.5), (-hand - 0.2, 7)):
        ex, ey = cx + 1 + length * math.sin(turn), fy + 1.5 - length * math.cos(turn)
        fig.add(fig.layer().limb([(cx + 1, fy + 1.5), (ex, ey)], 1.2, 0.6, DARK), None)
    fig.grid(("Rr",), cx + 1, fy + 1, {"R": RED[1], "r": RED[2]})
    fig.grid(("ooooo", "oRRRo", ".ooo.") if angry else (".oooo", "oo..."), cx - 1, fy + 5, {"R": RED[2]})
    near = (cx + 34, ground - 1 - right)
    fig.add(fig.layer().limb([(cx + 17, 33 + dy), (cx + 32, 30 + dy - right * 0.3), (near[0], near[1] - 21)], 4.4, 3.6, DARK))
    fig.grid(("WWWWWWW", "wWWGWWw"), near[0] - 3, near[1] - 25, {"W": WHITE, "w": PAPER[2], "G": GOLD[1]})  # cuff
    _stamp(fig, *near)
    return fig.canvas


# ------------------------------------------------------------ Mutter Glibber


def mutter_glibber(squash: float = 0, lean: float = 0, mouth: int = 0, eyes: int = 0) -> PixelCanvas:
    """A turned-out pudding with a tiara, lashes and her children still inside her."""
    fig = Figure((92, 66))
    cx, ground = 46, 63
    top = 17 + squash
    wide = 1 + squash * 0.018
    high = ground - top

    def dome(x: float, y: float) -> float | None:
        v = (y - top) / high
        if not 0 <= v <= 1:
            return None
        half = wide * (16 + 19 * v**0.75 + 3.5 * v**8)
        u = (x - cx - lean * (1 - v)) / half
        if abs(u) > 1 or (v < 0.1 and abs(u) > 0.7 + v * 3):
            return None
        flute = 0.16 * math.cos(u * 15) * min(1.0, v * 3)  # the mould's grooves
        return 0.8 - 0.55 * (u + 0.35) ** 2 - 1.05 * v + flute

    body = fig.layer()
    body.fill((0, 0, 91, ground), dome, JELLY)
    fig.add(body)
    for k in range(9):  # syrup running over the edge
        x = cx + lean + (k - 4) * 5.4
        drip = fig.layer().limb([(x, top + 3 + abs(k - 4) * 0.8), (x + (k - 4) * 0.7, top + 6 + (k * 5) % 7 + abs(k - 4) * 1.4)], 2.8, 2.2, RED)
        fig.add(drip, None)
    fig.add(fig.layer().ball(cx + lean, top + 2, 17 * wide, 3.6, RED), None)
    fig.canvas.set_px(round(cx + lean - 9), round(top + 1), WHITE)
    fig.canvas.set_px(round(cx + lean - 8), round(top + 1), WHITE)
    kids = ((-23, 13, ACID), (21, 11, CYAN), (-10, 6, CYAN), (28, 4, ACID))
    for i, (dx, up, colors) in enumerate(kids):  # little ones, looking out
        kx, ky = cx + dx + lean * 0.4, ground - up - (squash * 0.4 if i % 2 else 0)
        fig.add(fig.layer().ball(kx, ky, 4, 3.4, colors), JELLY[3])
        fig.canvas.set_px(round(kx), round(ky - 1), PUPIL)
        fig.canvas.set_px(round(kx) + 2, round(ky - 1), PUPIL)
    fx, fy = round(cx + 3 + lean * 0.7), round(top + 18)
    if eyes == 0:
        for ex in (fx - 12, fx + 4):
            fig.grid(("o.o.o...", ".ooooooo", "oWWWWWWo", "oWWCkkWo", "oWWCkkWo", ".oWWWWo.", "..oooo.."), ex, fy - 4, {"W": WHITE, "C": CYAN[2], "k": PUPIL})
    elif eyes == 1:  # furious
        fig.grid(("oo......", "oWoo....", "oWWWooo.", "oWWCkkWo", "oWWCkkWo", ".oooooo."), fx - 12, fy - 4, {"W": WHITE, "C": RED[1], "k": PUPIL})
        fig.grid(("......oo", "....ooWo", ".oooWWWo", "oWkkCWWo", "oWkkCWWo", ".oooooo."), fx + 4, fy - 4, {"W": WHITE, "C": RED[1], "k": PUPIL})
    else:
        for ex in (fx - 11, fx + 4):
            fig.grid(("o......o", ".oooooo.", "o.o..o.o"), ex, fy, {})
    for bx in (fx - 17, fx + 13):  # blush
        fig.grid(("rrrr", ".rr."), bx, fy + 4, {"r": RED[1]})
    lips = {
        0: ("..RR.RR..", ".RRRRRRR.", "RRoooooRR", ".rRRRRRr.", "..rrrrr.."),
        1: ("...RRR...", "..RoooR..", "..RoooR..", "...RRR..."),
        2: (".RRR.RRR.", "RRoooooRR", "RooooooooR", "RooTTTTooR", ".RoTTTToR.", "..RRRRRR.."),
    }[mouth]
    fig.grid(lips, fx - 4, fy + 6, {"R": RED[1], "r": RED[2], "T": rgb(255, 150, 170)})
    tx, ty = round(cx + lean * 1.2), round(top - 8)
    fig.grid((  # the tiara
        "......Wr......", ".....GRRG.....", "G...GGRRGG...G", "GG.GGGGGGGG.GG", "GGGGgCGGCgGGGG", ".GggggggggggG.",
    ), tx - 7, ty + 1, {"G": GOLD[1], "g": GOLD[2], "R": RED[1], "r": RED[0], "W": WHITE, "C": CYAN[1]})  # fmt: skip
    return fig.canvas


# ------------------------------------------------------------------ DJ Myzel

NIGHT = ramp((150, 130, 200), (92, 72, 144), (58, 42, 98), (34, 24, 62))
VIOLET = ramp((250, 214, 255), (206, 120, 246), (146, 62, 200), (84, 28, 134))


def dj_myzel(nod: float = 0, hand: int = 0, glow: int = 0, spin: int = 0) -> PixelCanvas:
    """A mushroom the size of a van behind its decks: headphones over the cap, shades, one
    hand on the record. ``hand``: 0 scratching, 1 up in the air, 2 slamming down."""
    fig = Figure((92, 84))
    cx = 46
    for side in (-1, 1):  # speaker towers hang at the booth
        x0 = cx + side * 33 - 9
        box = fig.layer().poly([(x0, 38), (x0 + 19, 38), (x0 + 19, 78), (x0, 78)], NIGHT)
        fig.add(box)
        for sy, r in ((47, 5.5), (65, 8)):
            push = 1 if glow else 0
            fig.add(fig.layer().ball(x0 + 9, sy, r, r, DARK))
            fig.add(fig.layer().ball(x0 + 9, sy, r - 2.5 + push, r - 2.5 + push, NEON if glow else VIOLET), None)
            fig.add(fig.layer().ball(x0 + 9, sy, r / 3.2, r / 3.2, DARK), None)
    hy = 29 + nod
    stalk = fig.layer().poly([(cx - 9, hy + 6), (cx + 11, hy + 6), (cx + 14, 64), (cx - 13, 64)], STEM)
    for k in range(-9, 13, 4):
        stalk.on([(cx + k + (y - hy) * k * 0.012, y) for y in range(int(hy) + 24, 64)], STEM[3])
    fig.add(stalk)
    cap = fig.layer()

    def hood(x: float, y: float) -> float | None:
        dx, dy = (x - cx - 1) / 28, (y - hy - 6) / (25 if y < hy + 6 else 5)
        return None if dx * dx + dy * dy > 1 else -0.5 * dx - 0.8 * dy

    cap.fill((0, 0, 91, 83), hood, VIOLET)
    for sx, sy, r in ((-14, -5, 4.5), (3, -13, 5), (17, -3, 4), (-4, -1, 2.5), (-22, 3, 2.5), (11, 4, 2)):
        spot = fig.layer().ball(cx + sx, hy + sy, r, r * 0.8, NEON if glow else CYAN)
        cap.on([(x, y) for y in range(84) for x in range(92) if spot.get_px(x, y)[3]], (NEON if glow else CYAN)[1])
        cap.on([(cx + sx - r * 0.4, hy + sy - r * 0.4)], WHITE)
    fig.add(cap)
    for x in range(cx - 20, cx + 23, 3):  # gills
        fig.canvas.set_px(x, round(hy + 9), VIOLET[3])
    band = [(cx - 25, hy + 5), (cx - 19, hy - 18), (cx + 1, hy - 25), (cx + 21, hy - 18), (cx + 27, hy + 5)]
    fig.add(fig.layer().limb(band, 1.8, 1.8, STEEL))
    for side in (-1, 1):  # the headphones
        fig.add(fig.layer().ball(cx + 1 + side * 26, hy + 8, 5, 8, DARK))
        fig.add(fig.layer().ball(cx + 1 + side * 27, hy + 8, 2.4, 4.5, NEON if glow else RED), None)
    fy = round(hy + 13)
    fig.grid((  # the shades and the grin
        "oooooooooooooooooo", "oWDDDDDDooDWDDDDDo", "oDWDDDDDooDDWDDDDo", ".oDDDDDo..oDDDDDo.", "..ooooo....ooooo..",
    ), cx - 8, fy, {"W": NEON[0] if glow else CYAN[0], "D": rgb(40, 30, 60)})  # fmt: skip
    smile = ("oooooooo", "oTTTTTTo", ".oooooo.") if hand else ("......oo", "oooooo..")
    fig.grid(smile, cx - 3, fy + 8, {"T": WHITE})
    far = {0: (cx - 15, 60), 1: (cx - 15, 60), 2: (cx - 17, 60)}[hand]
    fig.add(fig.layer().limb([(cx - 10, hy + 22), (cx - 21, 50 + nod), far], 3, 2.4, STEM))
    desk = fig.layer().poly([(cx - 27, 60), (cx + 29, 60), (cx + 25, 79), (cx - 23, 79)], NIGHT)
    fig.add(desk)
    fig.add(fig.layer().poly([(cx - 29, 57), (cx + 31, 57), (cx + 31, 61), (cx - 29, 61)], DARK, flat=1))
    for i, dx in enumerate((-16, 18)):  # records seen from the front edge
        disc = fig.layer().ball(cx + dx, 56, 11, 3, DARK)
        disc.ball(cx + dx, 56, 4, 1.2, RED if i else CYAN)
        a = spin * 1.3 + i
        disc.on([(cx + dx + 8 * math.cos(a), 56 + 1.8 * math.sin(a)), (cx + dx + 7 * math.cos(a), 56 + 1.5 * math.sin(a))], WHITE)
        fig.add(disc)
    levels = (3, 6, 4, 8, 5, 7, 3, 6) if spin % 2 else (6, 3, 7, 4, 8, 3, 6, 4)
    for i, level in enumerate(levels):  # the equaliser on the booth
        for k in range(level // 1):
            tone = RED[1] if k > 5 else GOLD[1] if k > 3 else NEON[1]
            if k % 2 == 0:
                for w in range(3):
                    fig.canvas.set_px(cx - 17 + i * 5 + w, 75 - k, tone)
    end = {0: (cx + 17, 55), 1: (cx + 27, hy - 16), 2: (cx + 24, 53)}[hand]
    elbow = (cx + 23, 47 + nod) if hand != 1 else (cx + 27, hy + 16)
    fig.add(fig.layer().limb([(cx + 11, hy + 22), elbow, end], 3.2, 2.6, STEM))
    if hand == 1:
        fig.grid(("oo..o..", "oSooSo.", ".oSoSoo", ".oSSSSo", "oSSSSSo", ".oSSSo."), end[0] - 3, end[1] - 5, {"S": STEM[1]})
    else:
        fig.add(fig.layer().ball(end[0], end[1], 3.6, 2.6, STEM))
    return fig.canvas


# ----------------------------------------------------------- Ameisenkoenigin

WING = ramp((240, 255, 255), (190, 236, 250), (132, 196, 226), (84, 130, 176))
EGG = ramp((255, 255, 246), (252, 240, 210), (232, 210, 170), (178, 144, 112))


def ameisenkoenigin(gait: int = 0, wings: float = 0, jaws: int = 0, swell: float = 0, rear: int = 0) -> PixelCanvas:
    """The queen: a banded abdomen full of eggs that takes up half the room, folded wings,
    a ring for a crown and a very disapproving look."""
    fig = Figure((116, 68))
    ground = 65
    swing = {0: (0, 0, 0), 1: (-5, 4, -3), 2: (4, -4, 5)}[gait]
    tx, ty = 68, 38 - rear
    legs = ((-5, -17), (1, -3), (7, 14))
    for far in (True, False):
        for i, (lx, reach) in enumerate(legs):
            s = swing[i] if far else -swing[i]
            up = 5 if rear and i == 2 else 0
            foot = (tx + lx + reach + s + (4 if far else 0), ground - (3 if s > 0 else 0) - up * 3)
            knee = (tx + lx + reach * 0.8 + s * 0.5, ty - 4 - up)
            fig.add(fig.layer().limb([(tx + lx, ty + 4), knee, foot], 2.4, 1.3, (ANT[2], ANT[2], ANT[3], ANT[3]) if far else ANT))
        if far:
            for k in (0, 1):  # wings, folded over the back
                tip = (18 + k * 8, 19 - k * 5 - wings * 5)
                wing = fig.layer().limb([(tx - 4, ty - 7), (44 + k * 4, 17 - k * 4 - wings * 3), tip], 3, 6.5, WING)
                wing.on(_curve([(tx - 4, ty - 7), (44 + k * 4, 17 - k * 4 - wings * 3), tip]), WING[3])
                fig.add(wing)
    ax, ay, rx, ry = 34, 42, 31 + swell, 21 + swell
    abdomen = fig.layer().ball(ax, ay, rx, ry, AMBER)
    for k, band in enumerate((-22, -10, 2, 14)):  # chitin plates between the stretched skin
        for y in range(68):
            v = (y - ay) / ry
            if abs(v) < 1:
                mid = ax + band + 5 * math.sqrt(1 - v * v)
                for w in range(5):
                    lit = 1 if v < -0.45 else 2 if v < 0.4 else 3
                    abdomen.on([(mid + w, y)], ANT[lit])
    fig.add(abdomen)
    for ex, ey in ((13, 48), (24, 52), (25, 38), (36, 47), (37, 34), (48, 50), (49, 38)):  # eggs shining through
        fig.add(fig.layer().ball(ex, ey, 2.6, 3.2, EGG), AMBER[3])
    fig.add(fig.layer().ball(61, 42 - rear * 0.4, 4.5, 4.5, ANT))
    fig.add(fig.layer().ball(tx + 2, ty, 10, 9, ANT))
    collar = fig.layer()
    for k in range(7):  # a lace collar
        collar.ball(tx + 9 + math.sin(k) * 1.5, ty - 11 + k * 3, 3, 2.4, PAPER)
    fig.add(collar)
    hx, hy = 88, 28 - rear * 1.6
    for side in (0, 1):  # feelers
        fig.add(fig.layer().limb([(hx + 1 + side * 4, hy - 8), (hx + 7 + side * 6, hy - 16 - side), (hx + 14 + side * 7, hy - 14 + side * 4)], 1.3, 0.9, ANT))
    head = fig.layer().ball(hx, hy, 13, 11, ANT)
    fig.add(head)
    spread = jaws * 2.5
    for sign in (-1, 1):  # mandibles
        jaw = [(hx + 9, hy + 5 + sign * 2), (hx + 18, hy + 6 + sign * (3 + spread)), (hx + 20 - jaws, hy + 7 + sign * (0.5 + spread * 0.7))]
        fig.add(fig.layer().limb(jaw, 2, 0.9, BONE))
    fig.grid((  # heavy lids, violet shadow, a beauty spot
        "o.o.......", "ooVVVVVoo.", ".oVVVVVVVo", ".ooooooooo", ".oWWkkkWWo", "..oWkkkWo.", "...ooooo..",
    ), hx - 1, hy - 6, {"V": VIOLET[1], "W": WHITE, "k": PUPIL})  # fmt: skip
    fig.grid(("k",), hx + 2, hy + 6, {"k": PUPIL})
    fig.grid(("RRR", ".RR"), hx + 8, hy + 5, {"R": RED[1]})
    crown = hx - 9
    fig.grid((  # somebody's lost engagement ring
        "......WCW......", ".....WCCCW.....", ".....oCCCo.....", "......oCo......", ".GGGGGGGGGGGGG.", "GgGGGGGGGGGGGgG", "GggggggggggggGG", ".GGGGGGGGGGGGG.",
    ), crown + 1, hy - 17, {"G": GOLD[1], "g": GOLD[2], "W": WHITE, "C": CYAN[1]})  # fmt: skip
    return fig.canvas


# ----------------------------------------------------------------- Abt Kieme

ROBE = ramp((214, 160, 116), (160, 104, 72), (112, 68, 52), (68, 40, 40))
SCALES = ramp((214, 255, 244), (116, 208, 196), (62, 148, 154), (32, 88, 110))
STONE = ramp((214, 226, 224), (156, 174, 176), (106, 122, 130), (64, 74, 88))


def abt_kieme(bob: float = 0, staff: int = 0, mouth: int = 0, blow: int = 0) -> PixelCanvas:
    """An ancient monkfish preaching from a floating pulpit, organ pipes on its back, the
    lamp of an anglerfish on its crozier."""
    fig = Figure((94, 92))
    cx = 42
    for i, (dx, high) in enumerate(((-24, 34), (-18, 44), (-12, 52), (14, 50), (20, 42), (26, 32))):  # organ pipes
        x, y1 = cx + dx, 60 + bob
        y0 = y1 - high
        fig.add(fig.layer().poly([(x - 3, y0), (x + 3, y0), (x + 3, y1), (x - 3, y1)], STEEL if i % 2 else GOLD))
        fig.grid(("ooo", ".o."), x - 2, y0 + high * 0.55, {})
        if blow:
            puff = fig.layer().ball(x, y0 - 4 - blow, 2.5 + (i % 2), 2, GHOST)
            fig.add(puff, GHOST[3])
    by = 40 + bob
    body = fig.layer().poly([(cx - 13, by - 6), (cx + 14, by - 6), (cx + 21, by + 28), (cx - 20, by + 28)], ROBE)
    body.on([(cx - 6 - k * 0.25, by + 4 + k) for k in range(24)] + [(cx + 8 + k * 0.25, by + 4 + k) for k in range(24)], ROBE[3])
    fig.add(body)
    stole = fig.layer().poly([(cx - 4, by + 2), (cx + 6, by + 2), (cx + 7, by + 26), (cx - 5, by + 26)], RED)
    fig.add(stole, RED[3])
    fig.grid(("..G..", "..G..", "GGGGG", "..G..", "..G..", "..G.."), cx - 1, by + 9, {"G": GOLD[1]})
    hy = 27 + bob
    for side in (-1, 1):  # gill fins like a ruff
        for k in range(3):
            fig.add(fig.layer().limb([(cx + side * 11, hy + 3 + k * 3), (cx + side * (20 - k), hy - 2 + k * 6)], 2.6, 1.4, CAPS))
    fig.add(fig.layer().ball(cx + 1, hy + 2, 15, 11, SCALES))
    for k in range(4):  # scales
        fig.canvas.set_px(cx - 9 + k * 2, round(hy + 6 - k % 2), SCALES[0])
        fig.canvas.set_px(cx - 10 + k * 3, round(hy + 9 - k % 2), SCALES[3])
    for ex in (cx - 9, cx + 4):  # milky old eyes under tired lids
        lid = RED[1] if staff else SCALES[2]
        fig.grid((".ooooo.", "oLLLLLo", "oYYYYYo", "oYYkkYo", "oYYkkYo", ".ooooo."), ex, hy - 6, {"L": lid, "Y": rgb(255, 240, 170), "k": PUPIL})
    if mouth:
        fig.grid((".oooooooooo.", "oTMMTMMTMMTo", "oMMMMMMMMMMo", "oMMrrrrrrMMo", "oTMMTMMTMMTo", ".oooooooooo."), cx - 4, hy + 4, {"T": WHITE, "M": rgb(70, 14, 40), "r": RED[1]})
    else:
        fig.grid((".oooooooooo.", "o.T..T..T..o"), cx - 4, hy + 6, {"T": WHITE})
    for dx, sway in ((-6, -2), (-1, 1), (5, -1), (10, 2)):  # barbels: the beard
        fig.add(fig.layer().limb([(cx + dx, hy + 12), (cx + dx + sway, hy + 18), (cx + dx - sway, hy + 24)], 1.5, 0.8, SCALES))
    mitre = fig.layer().poly([(cx - 9, hy - 8), (cx - 11, hy - 17), (cx + 1, hy - 26), (cx + 13, hy - 17), (cx + 11, hy - 8)], PAPER)
    mitre.on([(x, hy - 9) for x in range(cx - 9, cx + 12)] + [(x, hy - 10) for x in range(cx - 10, cx + 12)], GOLD[1])
    mitre.on([(cx + dx, y) for y in range(int(hy) - 25, int(hy) - 10) for dx in (0, 1, 2)], RED[1])
    fig.add(mitre)
    fig.grid((".GG.", "GCCG", "GCCG", ".GG."), cx - 1, hy - 18, {"G": GOLD[1], "C": CYAN[1]})
    py = 64 + bob
    pulpit = fig.layer().poly([(cx - 24, py), (cx + 25, py), (cx + 17, py + 17), (cx - 16, py + 17)], STONE)
    fig.add(pulpit)
    fig.add(fig.layer().ball(cx + 0.5, py + 19, 9, 5, PATINA))
    fig.add(fig.layer().poly([(cx - 27, py - 4), (cx + 28, py - 4), (cx + 28, py + 1), (cx - 27, py + 1)], STONE, flat=1))
    for x in (cx - 15, cx - 1, cx + 13):  # carved arches with moss
        fig.grid((".ooo.", "oDDDo", "oDDDo", "oDgDo", "ogggo"), x - 1, py + 5, {"D": STONE[3], "g": PATINA[1]})
    book = fig.layer().poly([(cx - 17, py - 10), (cx - 8, py - 7), (cx - 8, py - 3), (cx - 17, py - 5)], PAPER)
    book.poly([(cx - 8, py - 7), (cx + 1, py - 10), (cx + 1, py - 5), (cx - 8, py - 3)], PAPER, flat=2)
    fig.add(book, RED[3])
    grip, tip, lamp = {
        0: ((cx + 23, py - 8), (cx + 26, hy - 14), (cx + 34, hy - 8)),
        1: ((cx + 25, hy + 6), (cx + 28, hy - 21), (cx + 36, hy - 15)),
        2: ((cx + 27, hy + 14), (cx + 34, hy + 2), (cx + 39, hy + 11)),
    }[staff]  # fmt: skip
    fig.add(fig.layer().limb([(grip[0] - 1, min(py - 2, grip[1] + 16)), grip, tip], 1.5, 1.5, GOLD))
    fig.add(fig.layer().limb([tip, ((tip[0] + lamp[0]) / 2 + 1, tip[1] - 5), lamp], 1.4, 0.8, GOLD))
    fig.add(fig.layer().ball(lamp[0], lamp[1] + 1, 3.6 + (staff > 0), 3.6 + (staff > 0), EMBER if staff else GHOST), GHOST[3])
    fig.add(fig.layer().limb([(cx + 13, by + 2), (cx + 20, by + 12 if staff == 0 else by + 2), grip], 4, 3, ROBE))
    fig.add(fig.layer().ball(grip[0], grip[1], 3, 2.6, SCALES))
    return fig.canvas


# ---------------------------------------------------------------- the sheets


def _heart() -> Anims:
    w = weltenherz
    return {
        "idle": [w(0), w(0.06, 1), w(0.02, 1), w(0, 0, 1)],
        "walk": [w(0), w(0.07, -3), w(0, -3), w(-0.03, 2)],
        "windup": [w(0.05, 0, 0, 1), w(0.1, 0, 0, 2), w(0.13, 0, 0, 2)],
        "attack": [w(-0.07, 2, 0, 2), w(0, 0, 0, 1)],
        "hurt": [w(-0.06, 0, 2), w(0, 0, 1)],
    }


def _clerk() -> Anims:
    o = oberstempler
    return {
        "idle": [o(), o(0, 0, 0, 0, 1), o(1, 1, 0, 0, 0, 1), o(1, 1, 0, 0, 1, 1)],
        "walk": [o(0, 5, 1), o(3, 0, 0, 0, 1, -1), o(5, 0, -1), o(0, 3, 0, 0, 1, -1)],
        "windup": [o(8, 12, 0, 1), o(14, 21, 0, 1, 1, 1), o(16, 23, 0, 1, 0, 1)],
        "attack": [o(0, 0, 0, 1, 0, 2), o(0, 2, 0, 1)],
        "hurt": [o(3, 3, 0, 1, 1, 2), o()],
    }


def _mother() -> Anims:
    m = mutter_glibber
    return {
        "idle": [m(), m(1.2), m(2, 1), m(0.8, 0, 0, 2)],
        "walk": [m(4, -2), m(-3, 3), m(-5, 5), m(1, 2)],
        "windup": [m(5, -2, 1, 1), m(10, -3, 1, 1), m(13, -3, 1, 1)],
        "attack": [m(-6, 6, 2, 1), m(3, 2, 2, 1)],
        "hurt": [m(6, -4, 1, 2), m(1)],
    }


def _dj() -> Anims:
    d = dj_myzel
    return {
        "idle": [d(), d(2, 0, 0, 1), d(0, 0, 0, 2), d(2, 0, 0, 3)],
        "walk": [d(0, 0, 0, 0), d(3, 1, 0, 1), d(0, 0, 0, 2), d(3, 1, 0, 3)],
        "windup": [d(1, 1, 1, 0), d(0, 1, 1, 1), d(-1, 1, 1, 2)],
        "attack": [d(5, 2, 1, 1), d(3, 2, 1, 2)],
        "hurt": [d(4, 0, 0, 1), d()],
    }


def _queen() -> Anims:
    q = ameisenkoenigin
    return {
        "idle": [q(), q(0, 0.2, 0, 0.6), q(0, 0.3, 0, 1), q(0, 0.1, 0, 0.5)],
        "walk": [q(1, 0), q(0, 0.4, 0, 0.5), q(2, 0), q(0, 0.4, 0, 0.5)],
        "windup": [q(0, 0.8, 1, 1, 3), q(0, 1.2, 2, 1, 6), q(0, 1.2, 2, 1.4, 7)],
        "attack": [q(1, 0.6, 0, -1, 0), q(0, 0.2, 1)],
        "hurt": [q(0, 1, 1, -1, 3), q()],
    }


def _abbot() -> Anims:
    a = abt_kieme
    return {
        "idle": [a(), a(1), a(2, 0, 1), a(1)],
        "walk": [a(0), a(-1, 0, 1), a(-2), a(-1, 0, 1)],
        "windup": [a(0, 1, 0), a(-1, 1, 1, 1), a(-1, 1, 1, 2)],
        "attack": [a(2, 2, 1, 4), a(1, 2, 1, 2)],
        "hurt": [a(3, 0, 1), a()],
    }


# key -> (builder of the animations, light colour, light radius, column of the body centre)
RULERS: dict[str, tuple[Callable[[], Anims], Color, int, int]] = {
    "weltenherz": (_heart, MUSCLE[1], 28, 42),
    "oberstempler": (_clerk, RED[1], 24, 46),
    "mutter_glibber": (_mother, JELLY[1], 28, 46),
    "dj_myzel": (_dj, NEON[1], 30, 46),
    "ameisenkoenigin": (_queen, AMBER[1], 26, 58),
    "abt_kieme": (_abbot, GHOST[1], 28, 42),
}
