"""Evil selves, Ober-Cloita, traders and Klonita (plan "Verbesserungen" 2026-12, phase 6).

Layered like the bosses in ``sprites_large``, at the size of people. All evil selves carry
Cloita's orange hair and somewhere the seal of the Behoerde (the hint at the true ending).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable

from tools.sprites import PixelCanvas
from tools.sprites_large import (
    ACID,
    ANT,
    BRONZE,
    CYAN,
    DARK,
    FOLDER,
    GHOST,
    GOLD,
    INDIGO,
    JELLY,
    NEON,
    PAPER,
    PUPIL,
    RED,
    STEEL,
    STEM,
    WHITE,
    Anims,
    Figure,
    Layer,
    Point,
    ramp,
)
from tools.sprites_natives import Color, rgb

SKIN = ramp((255, 226, 200), (242, 204, 168), (224, 169, 130), (182, 122, 92))
HAIR = ramp((255, 206, 130), (255, 154, 74), (236, 110, 52), (179, 68, 36))
COAT = ramp((255, 255, 252), (246, 247, 242), (214, 220, 216), (154, 166, 168))
FLUX = ramp((240, 255, 252), (180, 255, 240), (60, 230, 200), (28, 148, 136))
CLOTH = ramp((220, 160, 236), (168, 96, 200), (124, 60, 156), (80, 36, 104))
PINK = ramp((255, 240, 246), (255, 206, 224), (246, 160, 192), (200, 104, 148))
DENIM = ramp((170, 200, 240), (110, 146, 206), (74, 104, 166), (46, 64, 112))
FACE = {
    "W": WHITE, "k": PUPIL, "s": SKIN[2], "S": SKIN[3], "r": RED[1], "R": RED[2],
    "c": FLUX[1], "C": FLUX[2], "p": rgb(255, 160, 160), "m": rgb(110, 24, 44), "T": WHITE,
}  # fmt: skip
SEAL = (".rrr.", "rWWWr", "rWkWr", "rWWWr", ".rrr.")  # an eye in a stamped ring


def _tufts(layer: Layer, points: Iterable[tuple[Point, Point, float]]) -> Layer:
    for start, end, r in points:
        mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 - 1)
        layer.limb([start, mid, end], r, 0.7, HAIR)
    return layer


def _leg(fig: Figure, x: float, y: float, dx: float, ground: float, trousers, boot) -> None:
    fig.add(fig.layer().limb([(x, y), (x + dx * 0.6, (y + ground) / 2), (x + dx, ground - 3)], 2.2, 2, trousers))
    fig.add(fig.layer().ball(x + dx + 1, ground - 1.5, 3.4, 2.2, boot))


# ------------------------------------------------------------ Kaiserin Cloita


def kaiserin(step: int = 0, cape: float = 0, arm: int = 0, dy: int = 0, hurt: bool = False) -> PixelCanvas:
    """An empress in golden plate: hair piled up into a tower, a crown with an antenna."""
    fig = Figure((58, 71))
    cx, ground = 27, 68
    dy += 9  # headroom for the hair
    drape = [(cx - 5, 28 + dy), (cx + 6, 28 + dy), (cx + 8, 63), (cx - 12 - cape, 66 - cape * 0.4), (cx - 16 - cape, 61 - cape)]
    cloak = fig.layer().poly(drape, RED)
    fig.add(cloak)
    hem = fig.layer()  # ermine
    for k in range(7):
        t = k / 6
        hem.ball(cx - 15 - cape + t * (21 + cape), 62 - cape + t * (2 + cape), 2.3, 2, COAT)
    hem.on([(cx - 13 - cape + k * 5, 63 - cape + k * 0.5) for k in range(5)], PUPIL)
    fig.add(hem)
    for side in (-1, 1):
        _leg(fig, cx + side * 3.5, 44 + dy, step * side, ground, GOLD, GOLD)
    skirt = fig.layer().poly([(cx - 5, 38 + dy), (cx + 6, 38 + dy), (cx + 9, 47 + dy), (cx - 8, 47 + dy)], GOLD)
    skirt.on([(cx + k, y + dy) for k in (-4, 0, 4) for y in range(41, 48)], GOLD[3])
    fig.add(skirt)
    fig.add(fig.layer().limb([(cx - 6, 30 + dy), (cx - 11, 36 + dy), (cx - 7, 41 + dy)], 2.3, 2, GOLD))
    chest = fig.layer().poly([(cx - 7, 27 + dy), (cx + 8, 27 + dy), (cx + 6, 39 + dy), (cx - 5, 39 + dy)], GOLD)
    fig.add(chest)
    fig.grid(SEAL, cx - 1, 30 + dy, {"r": RED[1], "W": WHITE, "k": PUPIL})
    for side in (-1, 1):  # pauldrons
        fig.add(fig.layer().ball(cx + 0.5 + side * 8, 28 + dy, 4, 3, GOLD))
    hy = 20 + dy
    tower = fig.layer()
    for k, (w, h) in enumerate(((8.5, 5), (8, 4.5), (6.8, 4.2), (5.2, 3.6))):
        tower.ball(cx - 1 + k * 0.4, hy - 3 - k * 4.4, w, h, HAIR)
    for k in range(3):
        tower.on([(cx - 8 + j, hy - 4 - k * 4.4 + abs(j - 7) * 0.2) for j in range(16)], HAIR[3])
    fig.add(tower)
    fig.add(fig.layer().ball(cx + 1.5, hy + 1, 6.5, 6, SKIN))
    fig.grid((  # one eyebrow up
        "......oo", ".oo..o..", "vvv..vvv", "Wk....kW", "...s....", "..oo....", "....RRo.",
    ) if not hurt else ("........", "o.o..o.o", ".o....o.", "o.o..o.o", "...s....", "..RRRR..", "..RmmR.."),
        cx - 1, hy - 3, FACE | {"v": CLOTH[1]})  # fmt: skip
    fig.grid(("G...G...G", "GG.GGG.GG", "GGGGrGGGG", "gggggggggg"[:9]), cx - 3, hy - 21, {"G": GOLD[1], "g": GOLD[3], "r": RED[1]})
    fig.canvas.set_px(cx + 1, hy - 23, FLUX[2])
    fig.canvas.set_px(cx + 1, hy - 24, FLUX[1])
    grip, tip = {0: ((cx + 13, 39 + dy), (cx + 16, 24 + dy)), 1: ((cx + 11, 22 + dy), (cx + 13, 7 + dy)), 2: ((cx + 17, 32 + dy), (cx + 26, 30 + dy))}[arm]
    fig.add(fig.layer().limb([(grip[0] * 2 - tip[0], grip[1] * 2 - tip[1]) if arm != 2 else (grip[0] - 5, grip[1] + 1), tip], 1.1, 1.1, GOLD))
    fig.add(fig.layer().ball(tip[0], tip[1], 3.2, 3.2, FLUX if arm else RED))
    fig.add(fig.layer().limb([(cx + 7, 30 + dy), (cx + 12, 33 + dy if arm != 1 else 28 + dy), grip], 2.4, 2, GOLD))
    fig.add(fig.layer().ball(grip[0], grip[1], 2.2, 2.2, COAT))
    return fig.canvas


# ---------------------------------------------------------- Die Guetige Cloita


def guetige(drift: float = 0, arms: int = 0, glow: int = 0, dy: float = 0, hurt: bool = False) -> PixelCanvas:
    """A saint with nobody at home: white cowl, a halo of flux, empty shining eyes."""
    fig = Figure((58, 66))
    cx, hy = 29, 24 + dy
    halo = fig.layer()
    for a in range(0, 360, 4):
        rad = math.radians(a)
        big = 13 + glow
        halo.ball(cx + 1 + big * math.cos(rad), hy - 3 + big * math.sin(rad), 1.2, 1.2, FLUX)
    if glow:  # the halo grows teeth: a saw
        for a in range(0, 360, 30):
            rad = math.radians(a + glow * 9)
            halo.ball(cx + 1 + (15.5 + glow) * math.cos(rad), hy - 3 + (15.5 + glow) * math.sin(rad), 1.5, 1.5, FLUX)
    fig.add(halo, FLUX[3])

    def robe(x: float, y: float) -> float | None:
        v = (y - (hy + 5)) / 33
        if not 0 <= v <= 1:
            return None
        half = 5 + 7 * v**0.7 if v < 0.75 else (5 + 7 * 0.75**0.7) * (1 - (v - 0.75) * 2.4)
        u = (x - cx - 1 - drift * v * v * 1.6) / half
        return None if abs(u) > 1 else 0.85 - 0.8 * abs(u + 0.3) - 0.55 * v

    gown = fig.layer()
    gown.fill((0, 0, 57, 65), robe, COAT)
    for k in (-5, 0, 5):  # folds
        gown.on([(cx + 1 + k * (0.4 + j / 26) + drift * (j / 26) ** 2, hy + 14 + j) for j in range(22)], COAT[3])
    gown.on([(cx + 1 + drift * 0.8 + k, hy + 29) for k in range(-12, 13)], GOLD[1])
    fig.add(gown)
    for side in (-1, 1):
        hand = {0: (side * 8, 20), 1: (side * 20, 2), 2: (side * 20, 14)}[arms]
        elbow = {0: (side * 11, 15), 1: (side * 13, 12), 2: (side * 11, 13)}[arms]
        fig.add(fig.layer().limb([(cx + 1 + side * 5, hy + 9), (cx + 1 + elbow[0], hy + elbow[1]), (cx + 1 + hand[0], hy + hand[1])], 2.4, 4, COAT))
        fig.add(fig.layer().ball(cx + 1 + hand[0] * 1.08, hy + hand[1] - (2 if arms == 1 else -1), 2, 2.2, SKIN))
        if arms:
            fig.grid((".c.", "cWc", ".c."), cx + hand[0] * 1.3, hy + hand[1] - 6, {"c": FLUX[1], "W": WHITE})
    fig.grid(SEAL, cx - 1, hy + 12, {"r": GOLD[2], "W": WHITE, "k": PUPIL})
    cowl = fig.layer().ball(cx + 1, hy, 9, 9.5, COAT)
    cowl.poly([(cx - 7, hy + 4), (cx + 9, hy + 4), (cx + 7, hy + 9), (cx - 5, hy + 9)], COAT)
    fig.add(cowl)
    fig.add(fig.layer().ball(cx + 1.5, hy + 0.5, 6.4, 7, HAIR), COAT[3])  # combed, parted
    fig.add(fig.layer().ball(cx + 1.5, hy + 2, 5.6, 5.4, SKIN), HAIR[3])
    fig.grid((
        "........", "oo....oo", "cc....cc", "cc....cc", "...s....", "o......o", ".oooooo.",
    ) if not hurt else ("oo....oo", "cc....cc", "cc....cc", "...s....", "..oooo..", ".oooooo."),
        cx - 2, hy - 2, FACE)  # fmt: skip
    return fig.canvas


# ------------------------------------------------------------------ Cloita-Omega


def omega(orbit: float = 0, arm: int = 0, jet: int = 0, dy: float = 0, hurt: bool = False) -> PixelCanvas:
    """Half of her is machine: a cannon for an arm, cables for hair, a red eye, thrusters
    for legs and two drones on their rounds."""
    fig = Figure((72, 64))
    cx = 34
    for k in (0, 1):  # drones behind her
        a = orbit + k * math.pi
        if math.sin(a) < 0:
            _drone(fig, cx + 24 * math.cos(a), 24 + 6 * math.sin(a) + dy)
    for side in (-1, 1):  # thrusters
        flame = fig.layer().limb([(cx + side * 5, 53 + dy), (cx + side * 5.5, 57 + dy + jet)], 2, 0.8, FLUX)
        fig.add(flame, FLUX[3])
        fig.add(fig.layer().poly([(cx + side * 5 - 3, 44 + dy), (cx + side * 5 + 4, 44 + dy), (cx + side * 5 + 3, 53 + dy), (cx + side * 5 - 2, 53 + dy)], STEEL))
    fig.add(fig.layer().ball(cx, 43 + dy, 8, 4, DARK))
    torn = fig.layer().poly([(cx - 9, 27 + dy), (cx + 1, 27 + dy), (cx + 1, 45 + dy), (cx - 11, 48 + dy), (cx - 9, 42 + dy)], COAT)  # what is left of the lab coat
    plate = fig.layer().poly([(cx, 27 + dy), (cx + 9, 27 + dy), (cx + 7, 42 + dy), (cx, 43 + dy)], STEEL)
    fig.add(plate)
    fig.add(torn)
    fig.add(fig.layer().ball(cx + 2, 34 + dy, 3.4, 3.4, RED if arm else FLUX))  # reactor
    fig.grid(("rWk", "rrr"), cx - 7, 32 + dy, {"r": RED[1], "W": WHITE, "k": PUPIL})
    fig.add(fig.layer().limb([(cx - 8, 30 + dy), (cx - 13, 36 + dy), (cx - 11, 43 + dy)], 2.4, 2, COAT))
    fig.add(fig.layer().ball(cx - 11, 44 + dy, 2, 2.2, SKIN))
    hy = 18 + dy
    hair = _tufts(fig.layer().ball(cx - 2, hy - 2, 8, 7.5, HAIR), (((cx - 6, hy - 6), (cx - 13, hy - 10), 3), ((cx - 8, hy - 1), (cx - 14, hy + 1), 3), ((cx - 3, hy - 8), (cx - 6, hy - 15), 2.6)))
    fig.add(hair)
    for k in range(4):  # cables on the other side
        fig.add(fig.layer().limb([(cx + 3 + k, hy - 7 + k), (cx + 10 + k * 1.5, hy - 12 + k * 5), (cx + 9 + k, hy - 2 + k * 5)], 1.1, 0.9, (RED, DARK, FLUX, DARK)[k]))
    fig.add(fig.layer().ball(cx + 1, hy + 1, 7, 6.6, SKIN))
    mask = fig.layer()
    base = fig.layer().ball(cx + 1, hy + 1, 7, 6.6, STEEL)
    for y in range(64):
        for x in range(cx + 2 , 72):
            if base.get_px(x, y)[3]:
                mask.set_px(x, y, base.get_px(x, y))
    fig.add(mask, None)
    for y in range(int(hy) - 4, int(hy) + 7):
        fig.canvas.set_px(cx + 2, y, DARK[2])
    fig.grid(("oo..", ".oo.", "Wk..", "....", "...."), cx - 3, hy - 3, FACE)
    fig.grid(("oooo", "orro", "orWo", "oooo"), cx + 4, hy - 3, {"r": RED[1], "W": WHITE})
    fig.grid(("oooo.o.o", "...ooooo") if not hurt else ("ommmoooo", "ooooo.o."), cx - 2, hy + 4, FACE)
    muzzle = {0: (cx + 25, 37 + dy), 1: (cx + 23, 29 + dy), 2: (cx + 22, 33 + dy)}[arm]
    fig.add(fig.layer().ball(cx + 9, 30 + dy, 4.4, 4.4, STEEL))
    barrel = fig.layer().limb([(cx + 11, 32 + dy), muzzle], 4.4, 4.4, STEEL)
    fig.add(barrel)
    fig.add(fig.layer().ball(muzzle[0], muzzle[1], 3, 5, DARK))
    fig.add(fig.layer().ball(muzzle[0] + 0.5, muzzle[1], 1.6, 3, RED if arm else FLUX), None)
    if arm == 1:
        for a in range(0, 360, 60):
            rad = math.radians(a + 20)
            fig.canvas.set_px(round(muzzle[0] + 3 + 7 * math.cos(rad)), round(muzzle[1] + 7 * math.sin(rad)), RED[0])
    if arm == 2:
        fig.add(fig.layer().limb([(muzzle[0] + 3, muzzle[1]), (muzzle[0] + 13, muzzle[1])], 4, 1.5, GOLD), RED[1])
    for k in (0, 1):
        a = orbit + k * math.pi
        if math.sin(a) >= 0:
            _drone(fig, cx + 24 * math.cos(a), 24 + 6 * math.sin(a) + dy)
    return fig.canvas


def _drone(fig: Figure, x: float, y: float) -> None:
    fig.add(fig.layer().ball(x, y, 4, 3.2, STEEL))
    fig.grid(("rW",), x, y, {"r": RED[1], "W": RED[0]})
    fig.grid(("ddd.ddd", "...o..."), x - 3, y - 5, {"d": STEEL[1]})


# ------------------------------------------------------------------ Ober-Cloita


def ober(wave: float = 0, arms: int = 0, glow: int = 0, dy: float = 0) -> PixelCanvas:
    """The council in one body: three heads on one robe of office, four arms, each from
    another self, and the seal of the Behoerde as big as a shield."""
    fig = Figure((100, 96))
    cx = 50
    hy = 28 + dy
    halo = fig.layer()
    for a in range(0, 360, 3):
        rad = math.radians(a)
        halo.ball(cx + 21 * math.cos(rad), hy + 2 + 21 * math.sin(rad), 1.4, 1.4, FLUX if (a // 15) % 2 else GOLD)
    fig.add(halo, DARK[3])
    lift = {0: 0, 1: 1, 2: -1}[arms]
    arm_specs = (  # shoulder side, elbow, hand, sleeve, what it holds
        (-1, (-24, 14 - lift * 8), (-34, 6 - lift * 16), GOLD, "sceptre"),
        (1, (24, 14 - lift * 8), (34, 6 - lift * 16), STEEL, "cannon"),
        (-1, (-24, 26 - lift * 3), (-32, 34 - lift * 12), COAT, "light"),
        (1, (24, 26 - lift * 3), (32, 34 - lift * 12), DARK, "stamp"),
    )
    for side, elbow, hand, sleeve, prop in arm_specs:
        end = (cx + hand[0], hy + 14 + hand[1] + wave * side)
        fig.add(fig.layer().limb([(cx + side * 11, hy + 20), (cx + elbow[0], hy + 14 + elbow[1]), end], 4, 3, sleeve))
        if prop == "sceptre":
            fig.add(fig.layer().limb([(end[0], end[1] + 6), (end[0] - 1, end[1] - 9)], 1.2, 1.2, GOLD))
            fig.add(fig.layer().ball(end[0] - 1, end[1] - 10, 3.4, 3.4, RED))
        elif prop == "cannon":
            fig.add(fig.layer().ball(end[0] + 2, end[1], 5, 5, STEEL))
            fig.add(fig.layer().ball(end[0] + 4, end[1], 2.4, 3, RED if arms else DARK), None)
        elif prop == "light":
            fig.add(fig.layer().ball(end[0], end[1], 2.6, 2.6, SKIN))
            fig.add(fig.layer().ball(end[0] - 1, end[1] - 6, 3 + glow, 3 + glow, FLUX), FLUX[3])
        else:
            fig.add(fig.layer().ball(end[0], end[1] - 1, 3.4, 3, SKIN))
            fig.add(fig.layer().poly([(end[0] - 5, end[1] + 3), (end[0] + 6, end[1] + 3), (end[0] + 6, end[1] + 9), (end[0] - 5, end[1] + 9)], FOLDER))
            fig.add(fig.layer().poly([(end[0] - 6, end[1] + 9), (end[0] + 7, end[1] + 9), (end[0] + 7, end[1] + 12), (end[0] - 6, end[1] + 12)], RED))

    def robe(x: float, y: float) -> float | None:
        v = (y - (hy + 12)) / 44
        if not 0 <= v <= 1:
            return None
        half = 12 + 9 * v if v < 0.8 else 19.2 - (v - 0.8) * 30 * (1 + 0.4 * math.sin(x * 0.9 + wave))
        u = (x - cx - wave * v * v) / half
        return None if abs(u) > 1 else 0.7 - 0.75 * abs(u + 0.3) - 0.7 * v

    gown = fig.layer()
    gown.fill((0, 0, 99, 95), robe, INDIGO)
    gown.on([(cx + k, y) for y in range(int(hy) + 12, 96) for k in (-1, 0, 1)], GOLD[2])
    fig.add(gown)
    for side in (-1, 1):
        fig.add(fig.layer().poly([(cx + side * 2, hy + 11), (cx + side * 13, hy + 13), (cx + side * 11, hy + 21), (cx + side * 1, hy + 17)], GOLD))
    fig.add(fig.layer().ball(cx, hy + 33, 10, 10, RED))  # the great seal: an eye
    fig.add(fig.layer().ball(cx, hy + 33, 7.6, 7.6, PAPER), None)
    fig.add(fig.layer().ball(cx, hy + 33, 7, 4, COAT), RED[2])
    fig.add(fig.layer().ball(cx, hy + 33, 2.8, 3.4, FLUX if glow else DARK), None)
    fig.canvas.set_px(cx - 1, round(hy + 31), WHITE)
    for side in (-1, 1):  # the other two
        sx, sy = cx + side * 14, hy + 7
        fig.add(_tufts(fig.layer().ball(sx, sy - 2, 7.4, 7, HAIR), (((sx + side * 4, sy - 6), (sx + side * 10, sy - 10), 2.6), ((sx + side * 6, sy), (sx + side * 11, sy + 2), 2.4))))
        fig.add(fig.layer().ball(sx, sy + 1, 5.4, 5.4, SKIN if side < 0 else STEEL))
        fig.grid(("cc..cc", "cc..cc", "......", "o....o", ".oooo.") if side < 0 else ("ooo.oo", "orroWk", "orro..", "......", "oooooo"), sx - 3, sy - 1, FACE)
    main = _tufts(fig.layer().ball(cx, hy - 3, 11, 10, HAIR), (((cx - 7, hy - 8), (cx - 14, hy - 15), 3.4), ((cx + 7, hy - 8), (cx + 14, hy - 15), 3.4), ((cx - 9, hy - 2), (cx - 16, hy - 5), 3), ((cx + 9, hy - 2), (cx + 16, hy - 5), 3), ((cx, hy - 10), (cx + 2, hy - 20), 3.2)))
    fig.add(main)
    fig.add(fig.layer().ball(cx + 0.5, hy + 1, 8.4, 8, SKIN))
    fig.grid((  # tired, clever, sure of herself
        "ooo......ooo", "...oo..oo...", ".WWk....kWW.", ".WWk....kWW.", ".vv......vv.", ".....ss.....", "............", "..oooooooRo.", "...RRRRRR...",
    ), cx - 5, hy - 4, FACE | {"v": CLOTH[1]})  # fmt: skip
    fig.grid(("G..G..G..G", "GG.GGGG.GG", "GGGGccGGGG", "gggggggggg"), cx - 5, hy - 12, {"G": GOLD[1], "g": GOLD[3], "c": FLUX[1]})
    return fig.canvas


# ---------------------------------------------------------------------- traders


def pansen(dy: float = 0, talk: int = 0) -> PixelCanvas:
    """Herr Pansen: a stomach of the world, with bowler, monocle and a waxed moustache."""
    fig = Figure((38, 38))
    cx, g = 19, 35
    for x in (cx - 4, cx + 4):
        fig.add(fig.layer().limb([(x, g - 7), (x, g - 2)], 1.6, 1.6, JELLY))
        fig.add(fig.layer().ball(x + 1, g - 1, 2.8, 1.8, DARK))
    body = fig.layer().ball(cx, 21 + dy, 10, 10, ramp((255, 216, 210), (242, 158, 156), (212, 104, 116), (150, 60, 84)))
    body.limb([(cx - 7, 25 + dy), (cx - 12, 28 + dy), (cx - 11, 32 + dy)], 3, 2, ramp((255, 216, 210), (242, 158, 156), (212, 104, 116), (150, 60, 84)))
    fig.add(body)
    fig.grid(("RRR..RRR", ".RRRRRR.", "RRR..RRR"), cx - 3, 28 + dy, {"R": RED[2]})  # bow tie
    fig.add(fig.layer().limb([(cx + 8, 23 + dy), (cx + 13, 22 + dy - talk * 2), (cx + 14, 17 + dy - talk * 3)], 2, 1.4, JELLY))
    fig.grid(("WW", "Wk", "WW"), cx - 3, 17 + dy, FACE)
    fig.grid((".GGG.", "GCCCG", "GCkCG", "GCCCG", ".GGG.", "....G", "....G"), cx + 2, 16 + dy, {"G": GOLD[1], "C": CYAN[0], "k": PUPIL})
    fig.grid(("k.......k", ".kkk.kkk.", "..kkkkk.."), cx - 3, 23 + dy, {"k": DARK[2]})
    if talk % 2:
        fig.grid((".mmm.", ".mrm."), cx - 1, 26 + dy, FACE)
    hat = fig.layer().ball(cx, 11 + dy, 7, 5.5, DARK)
    fig.add(hat)
    fig.add(fig.layer().poly([(cx - 10, 12 + dy), (cx + 11, 12 + dy), (cx + 11, 14 + dy), (cx - 10, 14 + dy)], DARK, flat=1))
    fig.grid(("rrrrrrrrrrrr",), cx - 6, 11 + dy, {"r": RED[1]})
    return fig.canvas


def abheft(dy: float = 0, talk: int = 0) -> PixelCanvas:
    """Frau Abheft: a ring binder in sensible shoes, pencil in her bun, stamp at the ready."""
    fig = Figure((38, 40))
    cx, g = 18, 37
    for x in (cx - 4, cx + 4):
        fig.add(fig.layer().limb([(x, g - 7), (x, g - 2)], 1.3, 1.3, SKIN))
        fig.add(fig.layer().ball(x + 1, g - 1, 2.8, 1.7, RED))
    fig.add(fig.layer().ball(cx, 7 + dy, 4.4, 3.8, STEEL))  # the bun
    fig.add(fig.layer().limb([(cx - 7, 9 + dy), (cx + 7, 4 + dy)], 0.8, 0.8, GOLD))
    folder = fig.layer().poly([(cx - 9, 10 + dy), (cx + 10, 10 + dy), (cx + 10, 31 + dy), (cx - 9, 31 + dy)], DENIM)
    folder.on([(cx - 6, y + dy) for y in range(10, 32)], DENIM[3])
    fig.add(folder)
    fig.grid(("PPPPPPPPP", "PrrrrrrPP", "PpppppPPP"), cx - 3, 26 + dy, {"P": PAPER[1], "p": PAPER[3], "r": RED[1]})
    fig.grid(("ooooooooooo", "oWWkoooWWko", "oWWWo.oWWWo", ".ooo...ooo.") if talk != 2 else ("ooooooooooo", "oWkWoooWkWo", "oWWWo.oWWWo", ".ooo...ooo."), cx - 4, 14 + dy, {"W": rgb(214, 240, 255), "k": PUPIL})
    fig.grid((".rrrr.", ".rmmr.") if talk % 2 else ("......", ".rrrr."), cx - 1, 20 + dy, FACE)
    fig.add(fig.layer().limb([(cx - 9, 22 + dy), (cx - 13, 26 + dy), (cx - 9, 29 + dy)], 1.8, 1.5, DARK))
    hand = (cx + 14, 27 + dy - talk * 4)
    fig.add(fig.layer().limb([(cx + 10, 22 + dy), (cx + 14, 24 + dy - talk * 2), hand], 1.8, 1.5, DARK))
    fig.grid((".oDDo.", ".oGGo.", "oDDDDo", "oRRRRo", ".oooo."), hand[0] - 3, hand[1], {"D": FOLDER[2], "G": GOLD[1], "R": RED[1]})
    return fig.canvas


def wobbel(dy: float = 0, talk: int = 0) -> PixelCanvas:
    """Wobbel: a cube of lime jelly under a straw hat, goods floating in him."""
    fig = Figure((40, 36))
    cx, g = 20, 33
    squash = talk * 1.5 - dy
    top, half = 13 + squash, 11 + squash * 0.6
    lime = ramp((238, 255, 206), (168, 244, 128), (100, 206, 92), (48, 138, 84))

    def cube(x: float, y: float) -> float | None:
        v = (y - top) / (g - top)
        if not 0 <= v <= 1:
            return None
        wide = half + 1.5 * v - (1.6 if v < 0.08 or v > 0.94 else 0)
        u = (x - cx) / wide
        return None if abs(u) > 1 else 0.75 - 0.35 * u - 1.05 * v

    body = fig.layer()
    body.fill((0, 0, 39, g), cube, lime)
    body.dots([(cx - 8, top + 3), (cx - 8, top + 4), (cx - 7, top + 3)], WHITE)
    fig.add(body)
    fig.grid(("GGG", "GgG", ".G.", ".GG", ".G."), cx - 8, g - 8, {"G": GOLD[1], "g": lime[2]})  # a key
    fig.grid((".r.", "rrr", "rRr"), cx + 6, g - 7, {"r": RED[1], "R": RED[2]})
    fig.grid(("bb", "bbb"), cx - 1, g - 5, {"b": FOLDER[3]})
    fy = round(top + 6)
    fig.grid(("WWk...WWk", "WWk...WWk"), cx - 3, fy, FACE)
    fig.grid(("k.....k", ".kmmmk.", "..kkk..") if talk % 2 else ("k.....k", ".kkkkk."), cx - 2, fy + 4, FACE)
    straw = ramp((255, 246, 190), (244, 214, 120), (212, 168, 76), (150, 110, 50))
    hy = top - 2
    fig.add(fig.layer().ball(cx, hy - 2, 7.5, 5, straw))
    brim = fig.layer().ball(cx, hy + 1.5, 15, 2.6, straw)
    brim.on([(cx + k, hy + 1 + k % 2) for k in range(-14, 15, 3)], straw[3])
    fig.add(brim)
    fig.grid(("rrrrrrrrrrrrr", "RRRRRRRRRRRRR"), cx - 6, hy - 2, {"r": RED[1], "R": RED[2]})
    return fig.canvas


def karl(dy: float = 0, talk: int = 0) -> PixelCanvas:
    """Kruemel-Karl: trench coat, hat pulled low, sunglasses; opens his coat to sell."""
    fig = Figure((40, 40))
    cx, g = 19, 37
    trench = ramp((240, 218, 170), (206, 174, 122), (160, 126, 86), (104, 78, 60))
    for x in (cx - 3, cx + 4):
        fig.add(fig.layer().limb([(x, g - 7), (x, g - 1)], 1.3, 1.1, ANT))
    spread = talk * 3.5
    if talk:  # the lining, full of things that fell off a cart
        lining = fig.layer().poly([(cx - 5 - spread, 21 + dy), (cx + 6 + spread, 21 + dy), (cx + 6 + spread, 34 + dy), (cx - 5 - spread, 34 + dy)], DARK)
        fig.add(lining)
        for k, (dx, row, tone) in enumerate(((-8, 24, FLUX[1]), (-4, 29, GOLD[1]), (4, 24, RED[1]), (8, 29, FLUX[2]), (-9, 30, JELLY[1]), (9, 24, GOLD[1]))):
            if abs(dx) < 4 + spread:
                fig.grid(("t", "tt"[: 1 + k % 2], "t"), cx + dx, row + dy, {"t": tone})
        fig.add(fig.layer().poly([(cx - 3, 20 + dy), (cx + 4, 20 + dy), (cx + 3, 32 + dy), (cx - 2, 32 + dy)], ANT))
        for side in (-1, 1):
            x = cx + side * (6 + spread)
            fig.add(fig.layer().poly([(x - 2, 19 + dy), (x + 3, 19 + dy), (x + 3 + side, 35 + dy), (x - 2 + side, 35 + dy)], trench))
            fig.add(fig.layer().ball(x, 25 + dy, 1.8, 1.8, ANT))
    else:
        coat = fig.layer().poly([(cx - 7, 19 + dy), (cx + 8, 19 + dy), (cx + 9, 35 + dy), (cx - 8, 35 + dy)], trench)
        coat.on([(cx + 1, y + dy) for y in range(21, 36)] + [(x, 28 + dy) for x in range(cx - 8, cx + 10)], trench[3])
        coat.on([(cx + 3, 23 + dy), (cx + 3, 26 + dy), (cx + 3, 31 + dy)], trench[0])
        fig.add(coat)
        for side in (-1, 1):
            fig.add(fig.layer().limb([(cx + side * 7, 21 + dy), (cx + side * 10, 27 + dy), (cx + side * 6, 30 + dy)], 2, 1.8, trench))
    hy = 14 + dy
    for side in (0, 1):
        fig.add(fig.layer().limb([(cx + side * 4, hy - 4), (cx + 4 + side * 6, hy - 9), (cx + 9 + side * 5, hy - 8 + side * 3)], 0.9, 0.7, ANT))
    fig.add(fig.layer().ball(cx + 1, hy, 7, 5.6, ANT))
    for side in (-1, 1):
        fig.add(fig.layer().poly([(cx + 0.5 + side * 1, hy + 5), (cx + 0.5 + side * 8, hy + 3), (cx + 0.5 + side * 7, hy + 9), (cx + 0.5 + side * 2, hy + 9)], trench, flat=1))
    fig.grid(("oooooooooo", "oWDDooWDDo", ".ooo..ooo."), cx - 2, hy - 2, {"W": WHITE, "D": DARK[2]})
    fig.grid(("b..b", ".bb."), cx + 2, hy + 3, {"b": rgb(250, 236, 206)})
    fig.add(fig.layer().poly([(cx - 5, hy - 9), (cx + 6, hy - 9), (cx + 7, hy - 3), (cx - 6, hy - 3)], trench))
    fig.add(fig.layer().poly([(cx - 9, hy - 5), (cx + 11, hy - 5), (cx + 11, hy - 3), (cx - 9, hy - 3)], trench, flat=2))
    fig.grid(("kkkkkkkkkkk",), cx - 5, hy - 6, {"k": DARK[1]})
    return fig.canvas


def lamelle(dy: float = 0, talk: int = 0) -> PixelCanvas:
    """DJ Lamelle: a slim mushroom in headphones and a gold chain, gills lit to the beat."""
    fig = Figure((40, 40))
    cx, g = 20, 37
    for x in (cx - 4, cx + 4):
        fig.add(fig.layer().ball(x + 1, g - 1.5, 3.6, 2.2, COAT))
        fig.canvas.set_px(x + 1, g - 2, RED[1])
    body = fig.layer().poly([(cx - 5, 17 + dy), (cx + 6, 17 + dy), (cx + 7, 34 + dy), (cx - 6, 34 + dy)], STEM)
    fig.add(body)
    fig.add(fig.layer().poly([(cx - 7, 25 + dy), (cx + 8, 25 + dy), (cx + 8, 34 + dy), (cx - 7, 34 + dy)], CLOTH))  # track top
    fig.grid(("G.....G", ".G...G.", "..GGG..", "...G..."), cx - 3, 25 + dy, {"G": GOLD[1]})
    fig.add(fig.layer().limb([(cx - 7, 27 + dy), (cx - 11, 30 + dy), (cx - 9, 34 + dy)], 1.8, 1.5, CLOTH))
    hand = (cx + 13, 30 + dy - talk * 6)
    fig.add(fig.layer().limb([(cx + 7, 27 + dy), (cx + 12, 29 + dy - talk * 2), hand], 1.8, 1.5, CLOTH))
    fig.add(fig.layer().ball(hand[0], hand[1] - 1, 1.8, 1.8, STEM))
    if talk == 2:
        fig.grid((".DDD.", "DDrDD", ".DDD."), hand[0] - 2, hand[1] - 6, {"D": DARK[1], "r": RED[1]})  # a single
    fig.grid(("ooooooooo", "oNDooNDDo", ".oo...oo."), cx - 3, 18 + dy, {"N": NEON[0], "D": DARK[2]})
    fig.grid((".kkk.", ".krk.") if talk % 2 else ("....k", ".kkk."), cx - 1, 22 + dy, {"k": PUPIL, "r": RED[1]})
    cap = fig.layer().ball(cx + 0.5, 14 + dy, 13, 11, CAP_VIOLET)
    for y in range(40):
        for x in range(40):
            if y > 15 + dy and cap.get_px(x, y)[3]:
                cap.set_px(x, y, (0, 0, 0, 0))
    lit = NEON if talk % 2 else FLUX
    for sx, sy, r in ((-6, 9, 2.2), (2, 6, 2.4), (8, 11, 2)):
        cap.ball(cx + sx, sy + dy, r, r, lit)
    fig.add(cap)
    fig.grid(("".join("n." for _ in range(11)),), cx - 10, 16 + dy, {"n": lit[1]})
    for side in (-1, 1):
        fig.add(fig.layer().ball(cx + 0.5 + side * 12, 16 + dy, 2.8, 4.4, DARK))
        fig.add(fig.layer().ball(cx + 0.5 + side * 12.6, 16 + dy, 1.2, 2.2, lit), None)
    return fig.canvas


CAP_VIOLET = ramp((250, 214, 255), (206, 120, 246), (146, 62, 200), (84, 28, 134))


def flosse(dy: float = 0, talk: int = 0) -> PixelCanvas:
    """Bruder Flosse: a monkfish in a habit, breathing through a goldfish-bowl helmet."""
    fig = Figure((40, 42))
    cx, g = 18, 39
    habit = ramp((206, 160, 112), (158, 108, 72), (114, 72, 52), (70, 44, 40))
    fish = ramp((214, 250, 255), (120, 206, 230), (64, 146, 190), (36, 84, 136))
    for x in (cx - 4, cx + 4):
        fig.add(fig.layer().ball(x + 1, g - 1, 3.6, 1.8, fish))
    robe = fig.layer().poly([(cx - 7, 22 + dy), (cx + 8, 22 + dy), (cx + 10, 37 + dy), (cx - 9, 37 + dy)], habit)
    fig.add(robe)
    fig.grid(("wwwwwwwwwwwwwwww", ".....ww.........", ".....w..........", "....ww.........."), cx - 7, 29 + dy, {"w": COAT[1]})  # the cord
    staff = cx + 14
    fig.add(fig.layer().limb([(staff, 37), (staff, 13 - talk)], 1, 1, FOLDER))
    fig.grid((".GGG.", "G...G", "G.F.G", "GFFFG", ".GGG."), staff - 2, 7 - talk, {"G": GOLD[1], "F": FLUX[1] if talk else GHOST[1]})
    fig.add(fig.layer().limb([(cx + 7, 24 + dy), (cx + 12, 27 + dy), (staff, 24 + dy - talk)], 2.4, 1.8, habit))
    fig.add(fig.layer().ball(staff, 23 + dy - talk, 1.8, 1.8, fish))
    fig.add(fig.layer().limb([(cx - 7, 24 + dy), (cx - 10, 28 + dy), (cx - 5, 29 + dy - talk * 1.5)], 2.4, 1.8, habit))
    glass = fig.layer().ball(cx, 13 + dy, 10.5, 9.5, ramp((224, 248, 255), (92, 150, 180), (62, 112, 148), (48, 86, 122)))
    fig.add(glass, CYAN[1])
    fig.add(fig.layer().ball(cx, 14 + dy, 7, 6, fish), fish[3])
    fig.add(fig.layer().limb([(cx - 5, 14 + dy), (cx - 9, 11 + dy)], 1.6, 0.8, fish), fish[3])
    fig.grid(("oWWo..oWWo", "oWko..oWko", ".oo....oo."), cx - 3, 10 + dy, FACE)
    fig.grid((".oooo.", "oTmmTo", ".oooo.") if talk % 2 else ("oT..To", ".oooo."), cx - 1, 15 + dy, FACE)
    for k, (bx, by) in enumerate(((cx + 7, 9), (cx + 6, 6), (cx - 7, 16))):
        fig.canvas.set_px(bx, round(by + dy - (talk + k) % 2), WHITE)
    fig.grid(("WW...", "W...."), cx - 7, 7 + dy, {"W": WHITE})
    fig.add(fig.layer().poly([(cx - 8, 21 + dy), (cx + 9, 21 + dy), (cx + 9, 24 + dy), (cx - 8, 24 + dy)], BRONZE))
    return fig.canvas


# --------------------------------------------------------------------- Klonita


KLONITA_COLORS = {
    "H": HAIR[1], "h": HAIR[2], "j": HAIR[3], "S": SKIN[1], "s": SKIN[2], "P": PINK[2],
    "Q": PINK[3], "K": PINK[1], "k": PUPIL, "W": WHITE, "r": RED[1], "p": rgb(255, 168, 160),
    "D": DENIM[1], "d": DENIM[2], "w": COAT[2], "v": CLOTH[0], "Y": GOLD[1], "g": ACID[2],
}  # fmt: skip
KLONITA_HEAD = (  # combed hair with a bow, huge shining eyes, always smiling
    "...oPo.oPo........",
    "...oPPQPPoooo.....",
    "....oPoPoHHHho....",
    "...ooHHHHHHHHho...",
    "...oHHHHHHHHHhjo..",
    "...oHHhSSSSShhjo..",
    "...oHhSSSSSSShjo..",
    "...oHhSWkSWkShjo..",
    "...oHhSkkSkkShjo..",
    "...oHhprSSSrpjjo..",
    "...oHHsSrrrSsjjo..",
    "...ohHosssssojjo..",
    "....ohoKKKKKojo...",
)
KLONITA_DAZED = (
    *KLONITA_HEAD[:6],
    "...oHhkSkSkSkhjo..",
    "...oHhSkSSSkShjo..",
    "...oHhkSkSkSkhjo..",
    "...oHhpSSSSSpjjo..",
    "...oHHsSSkSSsjjo..",
    *KLONITA_HEAD[11:],
)
KLONITA_ARMS = {
    "down": (
        "...ooKKKKKKKKoo...", "..oKKoKKrKrKPoKPo.", "..oKKoKKrrrKPoKPo.", "..oKPo.KKrKPo.PPo.",
        "..oSsoDDDDDDdoSso.", "...oo.oDDDDdo.oo..",
    ),
    "up": (
        "oSo.ooKKKKKKPoo.oSo", "oKKooKKKKKKKPooKKo.", ".oKKKoKKrKrKPoKPo..", "..ooooKKrrrKPooo...",
        ".....oDDDrDDdo.....", "......oDDDDdo......",
    ),
    "give": (
        "...ooKKKKKKKKoo.v.", "..oKKoKKrKrKPoovYv", "..oKKoKKrrrKPKKKv.", "..oKPo.KKrKPoPPSS.",
        "..oSsoDDDDDDdoooo.", "...oo.oDDDDdo.....",
    ),
}  # fmt: skip
KLONITA_LEGS = {  # bunny slippers
    "stand": (".....oDDoDDdo.....", "....ooDdooDdoo....", "...oWpoo.oWpoo....", "...oWWWwooWWWwo...", "...ooooo.ooooo...."),
    "left": ("....oDDooDDdo.....", "...oDDo...oDdo....", "..oWpo....oWpoo...", ".oWWWwo...oWWWwo..", ".ooooo....ooooo..."),
    "right": (".....oDDDDdo......", "......oDDdoo......", ".....ooWpoWpo.....", "....oWWWwoWWwo....", "....ooooooooo....."),
    "sit": ("....oDDDDDDDoo....", "...oDDDDDDDDDDooo.", "...oddddddddoWpoWo", "....oooooooooWWwWo", ".............oooo."),
}  # fmt: skip


def klonita(arms: str = "down", legs: str = "stand", dy: int = 0, dazed: int = 0) -> PixelCanvas:
    """The failed clone, as tall as Cloita: a heart on her jumper, a flower to give away."""
    fig = Figure((24, 29))
    rows = (*(KLONITA_DAZED if dazed else KLONITA_HEAD), *KLONITA_ARMS[arms], *KLONITA_LEGS[legs])
    fig.grid(rows, 3, 3 + dy, KLONITA_COLORS)
    if dazed:
        for k, x in enumerate((3, 10 + dazed, 18)):  # stars round her head
            y = 1 + (k + dazed) % 2
            fig.grid((".Y.", "YWY", ".Y."), x, y, KLONITA_COLORS)
    return fig.canvas


# ---------------------------------------------------------------- the sheets


def _empress() -> Anims:
    k = kaiserin
    return {
        "idle": [k(), k(0, 0.5), k(0, 1, 0, 1), k(0, 0.5, 0, 1)],
        "walk": [k(4, 3), k(0, 4, 0, -1), k(-4, 5), k(0, 4, 0, -1)],
        "windup": [k(0, 1, 1), k(0, 2, 1, -1), k(0, 3, 1, -1)],
        "attack": [k(4, 6, 2), k(2, 4, 2)],
        "hurt": [k(0, 0, 0, 2, True), k()],
        "dead": [k(3, 0, 0, 6, True)],
    }


def _saint() -> Anims:
    s = guetige
    return {
        "idle": [s(), s(1, 0, 0, 1), s(2, 0, 0, 2), s(1, 0, 0, 1)],
        "walk": [s(-3), s(-6, 2, 0, -1), s(-8, 2, 0, -1), s(-5)],
        "windup": [s(0, 1, 0), s(0, 1, 1, -1), s(0, 1, 2, -2)],
        "attack": [s(-3, 2, 2, 2), s(-1, 2, 1, 1)],
        "hurt": [s(4, 2, 0, 3, True), s()],
        "dead": [s(5, 0, 0, 6, True)],
    }


def _machine() -> Anims:
    o = omega
    q = math.pi / 4
    return {
        "idle": [o(0), o(q, 0, 1, 1), o(2 * q, 0, 2, 1), o(3 * q, 0, 1)],
        "walk": [o(0.4, 0, 3), o(0.4 + q, 0, 5, -1), o(0.4 + 2 * q, 0, 3, -2), o(0.4 + 3 * q, 0, 5, -1)],
        "windup": [o(1, 1), o(1.4, 1, 1, 1), o(1.8, 1, 2, 1)],
        "attack": [o(2, 2, 4, 1), o(2.4, 1, 2)],
        "hurt": [o(2.6, 0, 0, 3, True), o()],
        "dead": [o(0, 0, -2, 5, True)],
    }


def _council() -> Anims:
    o = ober
    return {
        "idle": [o(), o(1, 0, 0, 1), o(2, 0, 0, 1), o(1)],
        "walk": [o(-3), o(3, 0, 0, -2), o(5, 0, 0, -3), o(0, 0, 0, -1)],
        "windup": [o(0, 1, 1), o(1, 1, 2, -1), o(2, 1, 2, -2)],
        "attack": [o(-3, 2, 2, 1), o(0, 0, 1, 1)],
        "hurt": [o(4, 2, 0, 3), o()],
        "dead": [o(5, 2, 0, 6)],
    }


def _trader(draw: Callable[..., PixelCanvas]) -> Callable[[], Anims]:
    def build() -> Anims:
        return {
            "idle": [draw(0), draw(0.6), draw(1), draw(0.6)],
            "talk": [draw(0, 1), draw(-1, 2), draw(0, 0)],
            "offer": [draw(0, 2), draw(-1, 2)],
            "hurt": [draw(2, 0), draw(0, 0)],
        }

    return build


def _companion() -> Anims:
    k = klonita
    return {
        "idle": [k(), k(), k(dy=1), k(dy=1)],
        "fly": [k("down", "left"), k("give", "stand", -1), k("down", "right"), k("give", "stand", -1)],
        "assist": [k("up"), k("up", "left", -1), k("give")],
        "quirk": [k("up"), k("up", "right", -1), k()],
        "knocked": [k("down", "sit", 0, 1), k("down", "sit", 0, 2)],
    }


# key -> (builder of the animations, light colour, light radius, column of the body centre)
EVIL: dict[str, tuple[Callable[[], Anims], Color, int, int]] = {
    "boese_kaiserin": (_empress, GOLD[1], 14, 27),
    "boese_gute": (_saint, FLUX[1], 18, 30),
    "boese_omega": (_machine, RED[1], 14, 34),
    "ober_cloita": (_council, FLUX[1], 24, 50),
}
TRADERS: dict[str, tuple[Callable[[], Anims], Color, int, int]] = {
    "npc_magenhaendler": (_trader(pansen), GOLD[1], 10, 19),
    "npc_sachbearbeiterin": (_trader(abheft), CYAN[1], 10, 18),
    "npc_glibberhaendler": (_trader(wobbel), NEON[1], 12, 20),
    "npc_ameisenhehler": (_trader(karl), FLUX[1], 10, 19),
    "npc_dj": (_trader(lamelle), NEON[1], 14, 20),
    "npc_kuester": (_trader(flosse), GHOST[1], 12, 18),
}
COMPANION: dict[str, tuple[Callable[[], Anims], Color, int, int]] = {
    "klonita": (_companion, CLOTH[0], 14, 12),
}
