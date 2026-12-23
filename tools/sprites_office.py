"""The Behoerde's agents and the stations of the workshop (plan "Verbesserungen" 2026-12).

Same layered style as ``sprites_large``. All agents wear the same smooth mask with the seal
(a red ring with an eye in it); a strand of orange hair escapes under some of them.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from tools.sprites import PixelCanvas
from tools.sprites_large import (
    CYAN,
    DARK,
    FOLDER,
    GOLD,
    NEON,
    PAPER,
    PUPIL,
    RED,
    STEEL,
    WHITE,
    Anims,
    Figure,
    Layer,
    ramp,
)
from tools.sprites_natives import Color, rgb
from tools.sprites_people import COAT, FLUX, HAIR
from tools.sprites_rulers import DESK, STONE, VIOLET

SUIT = ramp((176, 186, 222), (124, 136, 182), (84, 94, 140), (50, 58, 94))
BLACK_SUIT = ramp((112, 120, 156), (72, 78, 112), (48, 52, 80), (30, 32, 54))
SEAL = {"r": RED[1], "R": RED[2], "W": WHITE, "k": PUPIL, "t": RED[1], "P": PAPER[1]}


def _mask(fig: Figure, cx: float, cy: float, r: float, alarm: bool = False) -> None:
    """The faceless mask with the seal of the Behoerde."""
    fig.add(fig.layer().ball(cx, cy, r, r + 0.6, COAT))
    eye = ("rrrr", "rWkr", "rkkr", "rrrr") if alarm else (".rr.", "rWkr", "rkkr", ".rr.")
    fig.grid(eye, cx - 1, cy - 2, SEAL)


def _case(fig: Figure, x: float, y: float) -> None:
    fig.add(fig.layer().poly([(x - 5, y), (x + 5, y), (x + 5, y + 7), (x - 5, y + 7)], DESK))
    fig.grid((".oo.",), x - 2, y - 2, {})
    fig.grid(("GG",), x - 1, y + 2, {"G": GOLD[1]})


def _legs(fig: Figure, cx: float, y: float, ground: int, step: float, colors, wide: float = 2.5) -> None:
    for side in (-1, 1):
        lift = 2 if step * side > 0 else 0
        x = cx + side * wide + step * side
        fig.add(fig.layer().limb([(cx + side * wide, y), (x, ground - 2 - lift)], 1.8, 1.6, colors))
        fig.add(fig.layer().ball(x + 1, ground - 1 - lift, 2.8, 1.6, DARK))


# ---------------------------------------------------------------- the agents


def streife(step: float = 0, arm: int = 0, dy: int = 0) -> PixelCanvas:
    """The patrolman: grey suit, bowler, briefcase; draws a form like a gun."""
    fig = Figure((36, 34))
    cx, ground = 16, 32
    dy += 2
    _legs(fig, cx, 23 + dy, ground, step, SUIT)
    fig.add(fig.layer().limb([(cx - 4, 16 + dy), (cx - 7, 20 + dy), (cx - 7 - step * 0.4, 23 + dy)], 1.8, 1.5, SUIT))
    _case(fig, cx - 7 - step * 0.4, 23 + dy)
    fig.add(fig.layer().poly([(cx - 5, 14 + dy), (cx + 6, 14 + dy), (cx + 5, 25 + dy), (cx - 4, 25 + dy)], SUIT))
    fig.grid(("PPtPP", ".PtP.", ".PtP.", "..t.."), cx - 2, 14 + dy, SEAL)
    _mask(fig, cx + 1, 9.5 + dy, 4.8, arm == 1)
    fig.add(fig.layer().ball(cx, 2.5 + dy, 4.4, 3.4, DARK))
    fig.add(fig.layer().poly([(cx - 7, 3 + dy), (cx + 8, 3 + dy), (cx + 8, 5 + dy), (cx - 7, 5 + dy)], DARK, flat=1))
    hand = {0: (cx + 7, 23 + dy), 1: (cx + 7, 10 + dy), 2: (cx + 12, 17 + dy)}[arm]
    fig.add(fig.layer().limb([(cx + 4, 16 + dy), (cx + 8, 18 + dy if arm != 1 else 14 + dy), hand], 1.8, 1.5, SUIT))
    fig.add(fig.layer().ball(hand[0], hand[1], 1.5, 1.5, COAT))
    if arm:  # form B-38, in triplicate
        fig.grid(("ooooo", "oPPPo", "ottPo", "oPPPo", "ottto", "ooooo"), hand[0] + (0 if arm == 2 else -1), hand[1] - (5 if arm == 1 else 3), SEAL)
    return fig.canvas


def drohne(spin: int = 0, tilt: float = 0, scan: int = 0, dy: float = 0) -> PixelCanvas:
    """A briefcase that learned to fly: rotor, camera eye, papers fluttering out."""
    fig = Figure((34, 24))
    cx, cy = 17, 13 + dy
    blade = (9, 6, 2, 6)[spin % 4]
    fig.add(fig.layer().poly([(cx - 0.5, cy - 9), (cx + 1.5, cy - 9), (cx + 1.5, cy - 5), (cx - 0.5, cy - 5)], STEEL))
    fig.add(fig.layer().poly([(cx - blade, cy - 10), (cx + blade + 1, cy - 10), (cx + blade + 1, cy - 8.5), (cx - blade, cy - 8.5)], STEEL, flat=1))
    paper = fig.layer().poly([(cx - 8, cy + 1), (cx - 13 - tilt, cy + 3 + spin % 2), (cx - 12 - tilt, cy + 7), (cx - 7, cy + 5)], PAPER)
    fig.add(paper)
    fig.add(fig.layer().poly([(cx - 8, cy - 5), (cx + 9, cy - 5), (cx + 9, cy + 6), (cx - 8, cy + 6)], DESK))
    lid = fig.layer().poly([(cx - 8, cy - 5), (cx + 9, cy - 5), (cx + 9, cy - 1), (cx - 8, cy - 1)], DESK, flat=1)
    fig.add(lid)
    for x in (cx - 6, cx - 2):
        fig.grid(("G", "g"), x, cy - 1, {"G": GOLD[1], "g": GOLD[3]})
    fig.add(fig.layer().ball(cx + 5, cy + 1, 4.2, 4.2, STEEL))
    fig.add(fig.layer().ball(cx + 5.4, cy + 1, 2.6, 2.6, RED if scan else DARK), None)
    fig.canvas.set_px(cx + 5, round(cy), WHITE)
    if scan:
        for k in range(1, 6 + scan):
            for w in range(-(k // 2), k // 2 + 1):
                if (k + w) % 2 == 0:
                    fig.canvas.set_px(cx + 9 + k, round(cy + 1 + w), RED[1])
    return fig.canvas


def vollstrecker(step: float = 0, raise_: int = 0, dy: int = 0) -> PixelCanvas:
    """The bailiff: a wardrobe in a coat, glass shield in front, a stamp for a hammer."""
    fig = Figure((52, 42))
    cx, ground = 23, 40
    _legs(fig, cx, 32 + dy, ground, step, BLACK_SUIT, 4)
    grip, head = {
        0: ((cx - 11, 26 + dy), (cx - 14, 13 + dy)),
        1: ((cx - 10, 17 + dy), (cx - 13, 7 + dy)),
        2: ((cx + 12, 21 + dy), (cx + 19, 30 + dy)),
    }[raise_]
    coat = fig.layer().poly([(cx - 9, 16 + dy), (cx + 10, 16 + dy), (cx + 11, 35 + dy), (cx - 11, 35 + dy)], BLACK_SUIT)
    coat.on([(cx, y) for y in range(18 + dy, 36 + dy)], BLACK_SUIT[3])
    fig.add(coat)
    for y in (20, 25, 30):
        fig.canvas.set_px(cx + 2, y + dy, GOLD[1])
    fig.grid(("PPtPP", ".PtP.", "..t.."), cx - 2, 16 + dy, SEAL)
    for side in (-1, 1):  # shoulder lamps
        fig.add(fig.layer().ball(cx + 0.5 + side * 9, 17 + dy, 4, 3, BLACK_SUIT))
    fig.add(fig.layer().ball(cx - 9, 13 + dy, 1.8, 1.8, RED if raise_ else CYAN))
    _mask(fig, cx + 1, 11 + dy, 5, raise_ > 0)
    fig.add(fig.layer().poly([(cx - 5, 3 + dy), (cx + 7, 3 + dy), (cx + 8, 7 + dy), (cx - 5, 7 + dy)], BLACK_SUIT))  # peaked cap
    fig.grid(("oooooooooooooo",), cx - 4, 7 + dy, {})
    fig.grid(("G",), cx + 2, 5 + dy, {"G": GOLD[1]})
    if raise_ != 2:
        _hammer(fig, grip, head)
    shield = fig.layer().poly([(cx + 11, 14 + dy), (cx + 17, 16 + dy), (cx + 17, 34 + dy), (cx + 11, 37 + dy)], CYAN)
    shield.on([(cx + 13 + k // 3, 18 + k + dy) for k in range(9)], WHITE)
    if raise_ != 2:
        fig.add(shield)
        fig.add(fig.layer().limb([(cx + 8, 18 + dy), (cx + 12, 24 + dy)], 2.4, 2, BLACK_SUIT))
    fig.add(fig.layer().limb([(cx - 8 if raise_ != 2 else cx + 6, 18 + dy), ((cx + grip[0]) / 2 - 3, 21 + dy), grip], 2.6, 2.2, BLACK_SUIT))
    if raise_ == 2:
        _hammer(fig, grip, head)
    fig.add(fig.layer().ball(grip[0], grip[1], 2, 2, COAT))
    return fig.canvas


def _hammer(fig: Figure, grip, head) -> None:
    """A stamp on a long handle; its red face looks away from the grip."""
    fig.add(fig.layer().limb([(grip[0] * 1.3 - head[0] * 0.3, grip[1] * 1.3 - head[1] * 0.3), head], 1.2, 1.2, DESK))
    down = 1 if head[1] > grip[1] else -1
    x, y = head
    fig.add(fig.layer().poly([(x - 6, y - 3), (x + 7, y - 3), (x + 7, y + 3), (x - 6, y + 3)], DESK))
    face = y + 3 if down > 0 else y - 5
    fig.add(fig.layer().poly([(x - 7, face), (x + 8, face), (x + 8, face + 3), (x - 7, face + 3)], RED))


def abteilungsleiter(sway: float = 0, arms: int = 0, dy: float = 0) -> PixelCanvas:
    """The head of department floats on his own importance: a crown of paragraph signs,
    coat-tails in the wind, a stamp in either hand."""
    fig = Figure((52, 46))
    cx = 26
    for side in (-1, 1):  # coat-tails instead of legs
        tail = [(cx + side * 3, 27 + dy), (cx + side * 5 + sway * 0.5, 35 + dy), (cx + side * 4 + sway, 42 + dy)]
        fig.add(fig.layer().limb(tail, 4, 1.2, BLACK_SUIT))
    fig.add(fig.layer().poly([(cx - 7, 18 + dy), (cx + 8, 18 + dy), (cx + 6, 30 + dy), (cx - 5, 30 + dy)], BLACK_SUIT))
    fig.grid(("PPPPP", "PPtPP", ".PtP.", ".PtP.", "..t.."), cx - 2, 18 + dy, SEAL)
    fig.grid(("GG", "Gr"), cx + 5, 21 + dy, {"G": GOLD[1], "r": RED[1]})
    for side in (-1, 1):
        hand = {0: (side * 12, 28), 1: (side * 14, 11), 2: (side * 17, 25)}[arms]
        elbow = {0: (side * 11, 23), 1: (side * 12, 19), 2: (side * 11, 21)}[arms]
        hx, hy = cx + hand[0], hand[1] + dy
        fig.add(fig.layer().limb([(cx + side * 6, 20 + dy), (cx + elbow[0], elbow[1] + dy), (hx, hy)], 2.2, 1.8, BLACK_SUIT))
        fig.add(fig.layer().ball(hx, hy, 1.8, 1.8, COAT))
        fig.add(fig.layer().poly([(hx - 3, hy + 2), (hx + 4, hy + 2), (hx + 4, hy + 5), (hx - 3, hy + 5)], DESK))
        fig.add(fig.layer().poly([(hx - 4, hy + 5), (hx + 5, hy + 5), (hx + 5, hy + 7), (hx - 4, hy + 7)], RED))
    _mask(fig, cx + 1, 13 + dy, 5.4, arms > 0)
    fig.grid(("h..", "hh.", ".hh"), cx - 6, 11 + dy, {"h": HAIR[1]})  # a strand he keeps tucking away
    fig.add(fig.layer().poly([(cx - 5, 5 + dy), (cx + 7, 5 + dy), (cx + 6, 9 + dy), (cx - 4, 9 + dy)], GOLD))
    lit = GOLD[0] if arms else GOLD[1]
    for k in (-5, 0, 5):  # paragraph signs for points
        fig.grid((".oo.", "oGGo", "oGoo", "oGGo", "ooGo", "oGGo"), cx + k - 1, max(0, -1 + abs(k) // 5 + dy), {"G": lit})
    return fig.canvas


def ratsmitglied(sway: float = 0, stamp: int = 0, dy: int = 0) -> PixelCanvas:
    """One of the council: judge's wig, black robe with the red sash - and orange hair."""
    fig = Figure((40, 40))
    cx, ground = 19, 38
    robe = fig.layer().poly([(cx - 5, 15 + dy), (cx + 6, 15 + dy), (cx + 10 + sway, ground), (cx - 9 + sway, ground)], BLACK_SUIT)
    for k in (-3, 2, 6):
        robe.on([(cx + k * (0.6 + j / 30) + sway * j / 24, 20 + j + dy) for j in range(18)], BLACK_SUIT[3])
    fig.add(robe)
    sash = fig.layer().limb([(cx - 4, 17 + dy), (cx + 2, 23 + dy), (cx + 7 + sway * 0.6, 31 + dy)], 1.7, 1.7, RED)
    fig.add(sash)
    fig.grid((".GG.", "GrrG", ".GG."), cx + 3, 26 + dy, {"G": GOLD[1], "r": RED[2]})
    fig.grid(("PPP", ".P."), cx, 17 + dy, SEAL)
    fig.add(fig.layer().limb([(cx - 5, 18 + dy), (cx - 9, 24 + dy), (cx - 5, 27 + dy)], 2.2, 2.4, BLACK_SUIT))
    for side in (-1, 1):  # the curls of the wig
        curls = fig.layer()
        for k in range(4):
            curls.ball(cx + 1 + side * (6 + (k == 3)), 6 + k * 3 + dy, 2.6, 2, PAPER)
        fig.add(curls)
    fig.grid(("h", "h", "hh"), cx + 6, 15 + dy, {"h": HAIR[1]})
    _mask(fig, cx + 1, 11 + dy, 5, stamp > 0)
    top = fig.layer().ball(cx + 1, 5 + dy, 6.6, 3.4, PAPER)
    top.on([(cx + 1, y) for y in range(1, 8)], PAPER[3])
    fig.add(top)
    hand = {0: (cx + 10, 25 + dy), 1: (cx + 12, 11 + dy), 2: (cx + 15, 27 + dy)}[stamp]
    fig.add(fig.layer().limb([(cx + 6, 18 + dy), (cx + 11, 21 + dy if stamp != 1 else 17 + dy), hand], 2.2, 2.2, BLACK_SUIT))
    fig.add(fig.layer().ball(hand[0], hand[1], 1.7, 1.7, COAT))
    fig.grid((".oDDo.", ".oGGo.", "oDDDDo", "oRRRRo", "oooooo"), hand[0] - 2, hand[1] - (6 if stamp == 1 else 0), {"D": DESK[1], "G": GOLD[1], "R": RED[1]})
    return fig.canvas


# -------------------------------------------------------------- the workshop


def archiv(open_: int = 0) -> PixelCanvas:
    """The archive cabinet: one drawer always jams, a plant that has given up on top."""
    fig = Figure((28, 42))
    for k, (x, y) in enumerate(((9, 5), (13, 3), (17, 5))):
        fig.add(fig.layer().limb([(13, 9), (x, y), (x + (k - 1) * 3, y + 4)], 0.9, 0.7, NEON if k == 1 else FOLDER))
    fig.add(fig.layer().poly([(10, 8), (17, 8), (16, 13), (11, 13)], RED))
    fig.add(fig.layer().poly([(3, 13), (25, 13), (25, 41), (3, 41)], DESK))
    for k, y in enumerate((15, 24, 33)):
        out = 2 if k == 1 else 0  # the drawer that jams
        pulled = open_ if k == 0 else 0
        if pulled:
            for i, tone in enumerate((PAPER[1], RED[1], PAPER[0], CYAN[1], FOLDER[1])):
                fig.grid(("oooo", "oTTo", "oTTo"), 6 + i * 3, y - 1 - pulled - (i * 2) % 3, {"T": tone})
        drawer = fig.layer().poly([(5 + out, y + pulled), (23 + out, y + pulled), (23 + out, y + 7), (5 + out, y + 7)], DESK, flat=1 if k != 1 else 2)
        fig.add(drawer)
        fig.grid(("PPPPPP", "PrrrrP"), 11 + out, y + 1 + pulled, {"P": PAPER[1], "r": PAPER[3]})
        fig.grid(("GGGG",), 12 + out, y + 5, {"G": GOLD[1]})
    fig.grid(("PP", "PP", ".P"), 24, 27, {"P": PAPER[1]})
    return fig.canvas


def fabrikator(on: bool = False, frame: int = 0) -> PixelCanvas:
    """The fabricator: funnel, boiler with a porthole, gauges, a tray where modules drop."""
    fig = Figure((46, 50))
    puff = ((31, 6, 2.2), (34, 4, 2.8), (36, 3, 2))[frame % 3]
    if on:
        fig.add(fig.layer().ball(*puff[:2], puff[2], puff[2], COAT), COAT[3])
    fig.add(fig.layer().poly([(30, 9), (34, 9), (34, 20), (30, 20)], STEEL))  # chimney
    fig.add(fig.layer().poly([(28, 7), (36, 7), (36, 10), (28, 10)], STEEL, flat=2))
    fig.add(fig.layer().poly([(5, 7), (25, 7), (19, 17), (11, 17)], GOLD))  # funnel
    for k, tone in enumerate((FLUX[1], RED[1], NEON[1])):
        fig.grid(("oo", "TT"), 9 + k * 5, 5 - (k + frame) % 2, {"T": tone})
    fig.add(fig.layer().poly([(3, 17), (42, 17), (42, 46), (3, 46)], STEEL))
    fig.add(fig.layer().poly([(1, 44), (44, 44), (44, 49), (1, 49)], DARK))
    for x in (6, 39):
        for y in (20, 41):
            fig.canvas.set_px(x, y, STEEL[0])
    fig.add(fig.layer().ball(15, 29, 9, 9, GOLD))
    glass = fig.layer().ball(15, 29, 7, 7, FLUX if on else ramp((130, 150, 170), (70, 84, 110), (48, 58, 84), (34, 40, 62)))
    if on:
        a = frame * 1.1
        glass.on([(15 + 4 * math.cos(a + k), 29 + 4 * math.sin(a + k)) for k in (0, 0.3, 2.1, 2.4, 4.2, 4.5)], WHITE)
    fig.add(glass, GOLD[3])
    fig.grid(("WW", "W."), 11, 24, {"W": WHITE})
    for k, y in enumerate((21, 28)):  # two gauges
        fig.add(fig.layer().ball(33, y + 1, 4, 3.4, PAPER))
        turn = (-0.7 + frame * 0.6 + k) if on else -1.0
        fig.canvas.set_px(33, y + 1, PUPIL)
        fig.canvas.set_px(round(33 + 2 * math.sin(turn)), round(y + 1 - 2 * math.cos(turn)), RED[1])
    fig.add(fig.layer().poly([(26, 35), (40, 35), (40, 42), (26, 42)], DARK))  # the tray
    if on:
        fig.grid(("oooooo", "oFFFFo", "oFWFFo", "oooooo"), 30, 37, {"F": FLUX[2], "W": WHITE})
    fig.grid(("oooooo", "ortrto", "oooooo"), 8, 39, {"r": RED[1] if on else RED[3], "t": NEON[1] if on else NEON[3]})
    return fig.canvas


def liege(on: bool = False, frame: int = 0) -> PixelCanvas:
    """The experiment couch: cracked red leather, straps, a tray of syringes. (The three
    bonuses float above it, so nothing may stick up there.)"""
    fig = Figure((58, 34))
    for x in (12, 40):
        fig.add(fig.layer().poly([(x, 24), (x + 3, 24), (x + 4, 32), (x - 1, 32)], STEEL))
    fig.add(fig.layer().poly([(8, 31), (48, 31), (48, 33), (8, 33)], STEEL, flat=2))
    fig.add(fig.layer().poly([(6, 22), (50, 22), (50, 25), (6, 25)], STEEL))
    fig.add(fig.layer().poly([(5, 16), (44, 16), (44, 23), (5, 23)], RED))
    fig.add(fig.layer().poly([(38, 16), (44, 16), (52, 7), (47, 5), (38, 14)], RED))  # head rest
    for x in (14, 26):
        fig.add(fig.layer().poly([(x, 15), (x + 3, 15), (x + 3, 24), (x, 24)], DARK))
        fig.grid(("GG",), x, 18, {"G": GOLD[1]})
    fig.grid(("k..", ".k.", "k.k"), 33, 17, {"k": RED[3]})  # stuffing shows
    fig.add(fig.layer().poly([(19, 28), (37, 28), (37, 30), (19, 30)], STEEL, flat=1))  # tray
    for k, tone in enumerate((NEON, FLUX, VIOLET)):  # three syringes, three futures
        lit = on and frame % 3 == k
        fig.grid(("oTTTTo",) if not lit else ("oWTTTo",), 20 + k * 6, 27, {"T": tone[1] if on else tone[2], "W": WHITE})
    return fig.canvas


def portal(on: bool = False, frame: int = 0) -> PixelCanvas:
    """The portal frame: an arch of stolen masonry and copper coils round a whirl of flux."""
    fig = Figure((50, 58))
    cx, cy, ground = 25, 28, 57
    whirl = Layer(50, 58)
    turn = frame * (0.8 if on else 0.4)
    tones = (FLUX if on else VIOLET)
    for y in range(8, ground):
        for x in range(9, 42):
            dx, dy = (x - cx) / 15.5, (y - cy) / 18
            if y > cy and abs(dx) <= 1:
                dist = max(abs(dx), dy * 0.75)
            else:
                dist = math.hypot(dx, dy)
            if dist > 1:
                continue
            wave = math.sin(math.atan2(dy, dx) * 3 + dist * 9 - turn * 3)
            level = wave + (1 - dist) * (1.6 if on else 0.6)
            whirl.set_px(x, y, tones[0] if level > 1.5 else tones[1] if level > 0.6 else tones[2] if level > -0.3 else tones[3] if on or level > -0.8 else rgb(40, 24, 66))
    fig.add(whirl, tones[3])
    for side in (-1, 1):  # posts
        x = cx + side * 18
        post = fig.layer().poly([(x - 4, 26), (x + 5, 26), (x + 5, ground), (x - 4, ground)], STONE)
        for k in range(4):
            post.on([(x + j, 33 + k * 7) for j in range(-4, 5)], STONE[3])
        fig.add(post)
        coil = fig.layer()
        for k in range(4):
            coil.poly([(x - 5, 36 + k * 3), (x + 6, 36 + k * 3), (x + 6, 38 + k * 3), (x - 5, 38 + k * 3)], GOLD, flat=1 + k % 2)
        fig.add(coil)
    for k in range(9):  # the arch, stone by stone
        a = math.pi * (k + 0.5) / 9
        b, c = math.pi * k / 9, math.pi * (k + 1) / 9
        inner, outer = (15, 17.5), (22.5, 25)
        pts = [(cx + 0.5 - r[0] * math.cos(t), cy - 1 - r[1] * math.sin(t)) for r, t in ((inner, b), (outer, b), (outer, a), (outer, c), (inner, c))]
        fig.add(fig.layer().poly(pts, STONE))
    fig.add(fig.layer().ball(cx + 0.5, 6, 5, 4.6, GOLD))
    fig.add(fig.layer().ball(cx + 0.5, 6, 3, 2.8, FLUX if on else DARK), GOLD[3])
    fig.grid(("W",), cx - 1, 5, {"W": WHITE})
    if on:
        for k in range(4):  # sparks
            a = frame * 1.7 + k * 1.6
            fig.canvas.set_px(round(cx + 12 * math.cos(a)), round(cy + 13 * math.sin(a)), WHITE)
    for side in (-1, 1):  # lamps on the posts
        fig.add(fig.layer().ball(cx + side * 18 + 0.5, 28, 2.4, 2.4, NEON if on else RED))
    return fig.canvas


def attrappe(lean: float = 0, puff: int = 0) -> PixelCanvas:
    """The training dummy: a sack of straw with a hand-drawn portrait of an evil Cloita."""
    fig = Figure((34, 38))
    cx, ground = 17, 36
    fig.add(fig.layer().poly([(cx - 7, ground - 3), (cx + 8, ground - 3), (cx + 9, ground), (cx - 8, ground)], DESK))
    fig.add(fig.layer().limb([(cx, ground - 3), (cx + lean * 0.3, 27)], 1.4, 1.4, DESK))
    fig.add(fig.layer().limb([(cx - 12 + lean, 20 - lean * 0.4), (cx + 12 + lean, 20 + lean * 0.4)], 1.5, 1.5, DESK))
    straw = ramp((255, 240, 180), (238, 206, 124), (202, 160, 84), (142, 104, 58))
    for side in (-1, 1):
        for k in (-1, 0, 1):
            fig.canvas.set_px(round(cx + side * 14 + lean), round(20 + k * 2 + side * lean * 0.4), straw[1])
    fig.add(fig.layer().ball(cx + lean * 0.7, 21, 7, 8, straw))
    fig.grid((".rrrrr.", "r.WWW.r", "rWrrrWr", "rWrkrWr", "rWrrrWr", "r.WWW.r", ".rrrrr."), cx - 3 + lean * 0.7, 18, {"r": RED[1], "W": WHITE, "k": PUPIL})
    hx, hy = cx + lean * 1.3, 9
    fig.add(fig.layer().ball(hx, hy, 6, 5.6, straw))
    for dx, dy in ((-5, -5), (-2, -7), (2, -7), (5, -5)):  # a wig of wool
        fig.add(fig.layer().limb([(hx + dx * 0.6, hy - 4), (hx + dx, hy + dy)], 1.6, 0.9, HAIR))
    fig.grid(("k.k.k.k", ".k...k.", "k.k.k.k", ".......", ".kkkkk.") if puff else ("kk...kk", ".kk.kk.", ".k...k.", ".......", ".kkkkk."), hx - 3, hy - 2, {"k": PUPIL})
    if puff:
        for k, (x, y) in enumerate(((5, 13), (28, 11), (30, 26), (4, 27))):
            fig.grid(("s", "s") if k % 2 else ("ss",), x - puff, y, {"s": straw[1]})
    return fig.canvas


# ---------------------------------------------------------------- the sheets


def _patrol() -> Anims:
    s = streife
    return {
        "idle": [s(), s(), s(0, 0, 1), s(0, 0, 1)],
        "walk": [s(3), s(0, 0, -1), s(-3), s(0, 0, -1)],
        "windup": [s(0, 1), s(0, 1, -1), s(0, 1, -1)],
        "attack": [s(2, 2), s(0, 2)],
        "hurt": [s(0, 0, 2), s()],
        "dead": [s(3, 0, 3)],
    }


def _drone() -> Anims:
    d = drohne
    return {
        "idle": [d(0), d(1, 0, 0, 0.5), d(2, 0, 0, 1), d(3, 0, 0, 0.5)],
        "walk": [d(0, 1), d(1, 2), d(2, 3, 0, 1), d(3, 2)],
        "windup": [d(0, 0, 1), d(1, 0, 2), d(2, 0, 3)],
        "attack": [d(3, 1, 3), d(0, 0, 2)],
        "hurt": [d(2, -1, 0, 2), d()],
        "dead": [d(2, 0, 0, 3)],
    }


def _bailiff() -> Anims:
    v = vollstrecker
    return {
        "idle": [v(), v(), v(0, 0, 1), v(0, 0, 1)],
        "walk": [v(4), v(0, 0, -1), v(-4), v(0, 0, -1)],
        "windup": [v(0, 1, 1), v(0, 1), v(0, 1, -1)],
        "attack": [v(4, 2, 1), v(2, 2)],
        "hurt": [v(0, 0, 2), v()],
        "dead": [v(3, 0, 3)],
    }


def _head() -> Anims:
    a = abteilungsleiter
    glide = [a(-2), a(-4, 0, -1), a(-5, 2, -1), a(-3)]
    return {
        "idle": [a(), a(1, 0, 0.6), a(2, 0, 1), a(1, 0, 0.6)],
        "walk": glide,
        "fly": glide,
        "windup": [a(0, 1), a(1, 1, -1), a(2, 1, -1)],
        "attack": [a(-3, 2, 1), a(-1, 2)],
        "hurt": [a(3, 2, 2), a()],
        "dead": [a(4, 0, 2)],
    }


def _judge() -> Anims:
    r = ratsmitglied
    return {
        "idle": [r(), r(0.5), r(1, 0, 1), r(0.5, 0, 1)],
        "walk": [r(-2), r(-3, 0, -1), r(2), r(3, 0, -1)],
        "windup": [r(0, 1), r(-1, 1, -1), r(-1, 1, -1)],
        "attack": [r(2, 2, 1), r(1, 2)],
        "hurt": [r(-2, 0, 2), r()],
        "dead": [r(3, 0, 3)],
    }


def _station(draw: Callable[..., PixelCanvas]) -> Callable[[], Anims]:
    return lambda: {
        "idle": [draw(False, k) for k in range(4)], "use": [draw(True, k) for k in range(4)],
    }  # fmt: skip


def _dummy() -> Anims:
    return {
        "idle": [attrappe(), attrappe(0.5)],
        "use": [attrappe(3, 1), attrappe(-2, 2), attrappe(1)],
        "hurt": [attrappe(4, 1), attrappe(-3, 2), attrappe(1)],
    }


Entry = tuple[Callable[[], Anims], Color, int, int]
# key -> (builder of the animations, light colour, light radius, column of the body centre)
AGENTS: dict[str, Entry] = {
    "agent_streife": (_patrol, RED[1], 8, 16),
    "agent_sachbearbeiter": (_patrol, RED[1], 8, 16),
    "agent_drohne": (_drone, RED[1], 12, 17),
    "agent_vollstrecker": (_bailiff, CYAN[1], 12, 23),
    "agent_abteilungsleiter": (_head, GOLD[1], 14, 26),
    "ratsmitglied": (_judge, RED[1], 10, 19),
}
STATIONS: dict[str, Entry] = {
    "ws_archiv": (lambda: {"idle": [archiv()], "use": [archiv(2), archiv(4), archiv(5), archiv(4)]}, GOLD[1], 10, 14),
    "ws_fabrikator": (_station(fabrikator), FLUX[1], 16, 23),
    "ws_liege": (_station(liege), NEON[1], 12, 29),
    "ws_portal": (_station(portal), VIOLET[1], 26, 25),
    "trainings_attrappe": (_dummy, GOLD[1], 8, 17),
}
