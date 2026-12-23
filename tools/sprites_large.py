"""Large creatures and mid-bosses (plan "Verbesserungen" 2026-12, phase 6).

Too big for one character grid per pose, so every figure is put together from layers.
A layer is one solid thing (a leg, a head, a bell): it is shaded in flat colour bands with
the light from the upper left, gets its own dark contour and is laid over the ones
before, so limbs stay readable in front of a body. Faces and props are small grids.
Everything faces right; the last two rows of a frame are the ground line.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from pathlib import Path

import pygame

from src.sprite_render import ASSET_ROOT
from tools.sprites import PixelCanvas, save_sheet
from tools.sprites_natives import INK, Color, rgb

Ramp = tuple[Color, Color, Color, Color]  # shine, light, base, shade
Point = tuple[float, float]


def ramp(*tones: tuple[int, int, int]) -> Ramp:
    shine, light, base, shade = (rgb(*tone) for tone in tones)
    return (shine, light, base, shade)


class Layer(PixelCanvas):
    """One solid part of a figure."""

    def fill(
        self, box: tuple[int, int, int, int], inside: Callable[[float, float], float | None],
        colors: Ramp,
    ) -> None:  # fmt: skip
        """Paint every pixel of ``box`` where ``inside`` returns a height: how far the
        surface turns to the light, 1 (towards it) to -1 (away from it)."""
        for y in range(max(0, box[1]), min(self.height, box[3] + 1)):
            for x in range(max(0, box[0]), min(self.width, box[2] + 1)):
                lit = inside(x, y)
                if lit is not None:
                    tone = 0 if lit > 0.72 else 1 if lit > 0.22 else 2 if lit > -0.42 else 3
                    self.set_px(x, y, colors[tone])

    def ball(self, cx: float, cy: float, rx: float, ry: float, colors: Ramp) -> Layer:
        def inside(x: float, y: float) -> float | None:
            dx, dy = (x - cx) / rx, (y - cy) / ry
            return None if dx * dx + dy * dy > 1.0 else -0.55 * dx - 0.85 * dy

        self.fill((int(cx - rx), int(cy - ry), int(cx + rx) + 1, int(cy + ry) + 1), inside, colors)
        return self

    def poly(self, points: Iterable[Point], colors: Ramp, flat: int | None = None) -> Layer:
        """A folded sheet or plate: ``flat`` one tone, else light at the top left."""
        pts = list(points)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)

        def inside(x: float, y: float) -> float | None:
            hit = False
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1], strict=True):
                if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                    hit = not hit
            if not hit:
                return None
            if flat is not None:
                return (1.0, 0.5, 0.0, -1.0)[flat]
            u, v = (x - x0) / max(1, x1 - x0), (y - y0) / max(1, y1 - y0)
            return 0.9 - 0.7 * u - 1.0 * v

        self.fill((int(x0), int(y0), int(x1) + 1, int(y1) + 1), inside, colors)
        return self

    def limb(self, points: Iterable[Point], r0: float, r1: float, colors: Ramp) -> Layer:
        """A bent limb: thickness from ``r0`` to ``r1`` along a smooth curve."""
        path = _curve(list(points))
        best: dict[tuple[int, int], tuple[float, float]] = {}
        for i, (px, py) in enumerate(path):
            r = r0 + (r1 - r0) * i / max(1, len(path) - 1)
            for y in range(int(py - r), int(py + r) + 2):
                for x in range(int(px - r), int(px + r) + 2):
                    d = math.hypot(x - px, y - py)
                    if d <= r:
                        lit = (-0.5 * (x - px) - 0.85 * (y - py)) / max(r, 1.0)
                        if d < best.get((x, y), (9.0, 0.0))[0]:
                            best[(x, y)] = (d, lit)
        for (x, y), (_d, lit) in best.items():
            tone = 1 if lit > 0.25 else 2 if lit > -0.45 else 3
            self.set_px(x, y, colors[tone])
        return self

    def dots(self, points: Iterable[Point], color: Color) -> Layer:
        for x, y in points:
            self.set_px(round(x), round(y), color)
        return self

    def on(self, points: Iterable[Point], color: Color) -> Layer:
        """Like ``dots`` but only where the layer is already solid (patterns, seams)."""
        for x, y in points:
            if self.get_px(round(x), round(y))[3]:
                self.set_px(round(x), round(y), color)
        return self


def _curve(pts: list[Point]) -> list[Point]:
    """Points about half a pixel apart on a Catmull-Rom curve through ``pts``."""
    if len(pts) == 2:
        pts = [pts[0], ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2), pts[1]]
    ext = [pts[0], *pts, pts[-1]]
    out: list[Point] = []
    for a, b, c, d in zip(ext, ext[1:], ext[2:], ext[3:], strict=False):
        steps = max(2, int(math.dist(b, c) * 2))
        for i in range(steps):
            t = i / steps
            out.append(tuple(
                0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                       + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t**3)
                for k in (0, 1)
            ))  # fmt: skip
    out.append(pts[-1])
    return out


class Figure:
    """Layers on top of each other, each with its own contour."""

    def __init__(self, size: tuple[int, int]) -> None:
        self.canvas = PixelCanvas(*size)
        self.size = size

    def layer(self) -> Layer:
        return Layer(*self.size)

    def add(self, part: Layer, contour: Color | None = INK) -> None:
        if contour is not None:  # the shape in one colour, shifted to all four sides
            shape = pygame.mask.from_surface(part.surface, 0)
            edge = shape.to_surface(setcolor=contour, unsetcolor=(0, 0, 0, 0))
            for shift in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.canvas.surface.blit(edge, shift)
        self.canvas.surface.blit(part.surface, (0, 0))

    def grid(self, rows: Iterable[str], x0: float, y0: float, palette: dict[str, Color]) -> None:
        """A small hand-drawn detail; ``o`` is ink."""
        for ry, row in enumerate(rows):
            for rx, ch in enumerate(row):
                color = INK if ch == "o" else palette.get(ch)
                if color is not None:
                    self.canvas.set_px(round(x0) + rx, round(y0) + ry, color)


WHITE = rgb(255, 252, 244)
PUPIL = rgb(20, 16, 26)
BONE = ramp((255, 252, 240), (244, 234, 210), (214, 198, 168), (160, 140, 118))
GOLD = ramp((255, 246, 180), (252, 212, 84), (214, 154, 40), (146, 92, 28))
RED = ramp((255, 170, 150), (240, 78, 72), (196, 36, 48), (120, 18, 40))
STEEL = ramp((250, 252, 255), (206, 214, 226), (146, 156, 176), (88, 96, 118))
DARK = ramp((120, 116, 136), (82, 78, 98), (56, 52, 70), (36, 32, 48))

# --------------------------------------------------------------- Pfuetzenwurm

WORM = ramp((255, 206, 196), (240, 138, 138), (204, 82, 96), (138, 42, 66))
BLOOD = ramp((255, 120, 110), (214, 44, 56), (160, 22, 42), (98, 12, 32))
ACID = ramp((250, 255, 190), (196, 250, 90), (128, 210, 48), (66, 134, 40))
DUCK = ramp((255, 250, 190), (255, 224, 72), (240, 176, 36), (180, 112, 24))


def path_normal(path: list[Point], i: int) -> Point:
    """Unit vector across a curved limb at step ``i`` (for rings and suckers)."""
    line = _curve(path)
    (ax, ay), (bx, by) = line[max(0, i - 2)], line[min(len(line) - 1, i + 2)]
    length = math.hypot(bx - ax, by - ay) or 1.0
    return (-(by - ay) / length, (bx - ax) / length)


def pfuetzenwurm(sway: float = 0, rear: float = 0, maw: int = 0, ripple: int = 0) -> PixelCanvas:
    """A fat lamprey rising from its own puddle, with a rubber duck ring round the waist."""
    fig = Figure((56, 38))
    base = 34
    puddle = fig.layer().ball(20, base, 17 + ripple, 3, BLOOD)
    puddle.on([(x, base - 2) for x in range(8 + ripple * 2, 15 + ripple * 2)], BLOOD[0])
    puddle.on([(x, base) for x in range(26 - ripple, 32 - ripple)], BLOOD[0])
    fig.add(puddle)
    tail = fig.layer().limb([(7, base - 1), (4, base - 6 - rear / 2), (7 + sway / 2, base - 10)], 3, 1, WORM)
    fig.add(tail)
    hx, hy = 30 + sway - rear, 12 - rear * 0.6 + abs(sway) * 0.4
    path = [(18, base - 1), (14 - rear * 0.4, base - 9), (18 - rear * 0.3, 17), (hx - 4, hy)]
    body = fig.layer().limb(path, 7.5, 6.5, WORM)
    for i, (px, py) in enumerate(_curve(path)):  # the rings of a worm
        if i % 9 == 4:
            nx, ny = path_normal(path, i)
            body.on([(px + nx * k / 2, py + ny * k / 2) for k in range(-16, 17)], WORM[3])
    fig.add(body)
    head = fig.layer().ball(hx, hy, 8, 7.5, WORM)
    if rear:  # cheeks full of acid: the tell
        head.ball(hx - 1, hy + 3, 6, 5, ACID)
    fig.add(head)
    mouth = fig.layer().ball(hx + 5, hy + 1, 3 + maw, 5 + maw, RED)
    mouth.ball(hx + 5.5, hy + 1, 1.5 + maw, 3 + maw, ramp((90, 10, 30), (70, 8, 26), (48, 6, 22), (30, 4, 16)))
    fig.add(mouth)
    for a in range(0, 360, 45):  # a ring of teeth
        rad = math.radians(a)
        fig.canvas.set_px(round(hx + 5 + (2.4 + maw) * math.cos(rad)), round(hy + 1 + (4.2 + maw) * math.sin(rad)), WHITE)
    if maw > 1:
        spray = fig.layer().limb([(hx + 6, hy + 1), (hx + 12, hy + 2)], 1.5, 2.5, ACID)
        fig.add(spray, ACID[3])
    fig.grid(("oooo", "oWWo", "oWko", "oooo"), hx - 3, hy - 6, {"W": WHITE, "k": PUPIL})
    ring = fig.layer().ball(17, base - 5, 12.5, 3.6, DUCK)  # the swim ring
    ring.limb([(28, base - 5), (30, base - 8), (30, base - 11)], 2.6, 2.2, DUCK)  # its neck
    ring.on([(x, base - 5 + dy) for x in (8, 9, 16, 17, 24, 25) for dy in (-3, -2, -1, 0, 1, 2, 3)], RED[1])
    fig.add(ring)
    fig.grid((
        ".oooo...", "oDDDDo..", "oDDkDoo.", "oDDDRRRo", "oDDDoooo", ".DDDo...",
    ), 27, base - 16, {"D": DUCK[1], "k": PUPIL, "R": rgb(240, 110, 40)})  # fmt: skip
    return fig.canvas


# ------------------------------------------------------------------ Aktenwolf

PAPER = ramp((255, 255, 250), (246, 240, 224), (214, 204, 180), (156, 144, 124))
FOLDER = ramp((246, 214, 150), (220, 176, 104), (178, 130, 68), (118, 80, 44))
BINDER = ramp((130, 150, 190), (86, 104, 150), (58, 72, 114), (38, 46, 78))


def aktenwolf(gait: int = 0, crouch: int = 0, jaw: int = 0, tail: int = 0, lunge: int = 0) -> PixelCanvas:
    """A wolf of office supplies: ring-binder body, mane of loose sheets, stapler jaws."""
    fig = Figure((66, 41))
    y0, ground = 16 + crouch, 38
    x0 = lunge
    strides = {0: (0, 0, 0, 0), 1: (-5, 4, -4, 5), 2: (4, -4, 5, -5), 3: (-8, -6, 8, 6)}[gait]
    lifts = {0: (0, 0, 0, 0), 1: (0, 2, 2, 0), 2: (2, 0, 0, 2), 3: (2, 3, 2, 3)}[gait]
    hips = ((17, FOLDER), (13, PAPER), (34, FOLDER), (30, PAPER))
    for i in (0, 2):  # far legs, in shadow
        _wolf_leg(fig, x0 + hips[i][0], y0 + 12, strides[i], ground - lifts[i], (FOLDER[1], FOLDER[2], FOLDER[3], FOLDER[3]))
    band = fig.layer().limb([(x0 + 11, y0 + 5), (x0 + 5, y0 + 1 - tail), (x0 + 2, y0 - 5 - tail * 2)], 2, 2.5, RED)
    band.dots([(x0 + 1, y0 - 8 - tail * 2)], RED[1])
    fig.add(band)  # the tail: red file tape
    body = fig.layer().poly([(x0 + 9, y0 + 3), (x0 + 36, y0 + 1), (x0 + 37, y0 + 14), (x0 + 11, y0 + 14)], BINDER)
    body.on([(x, y0 + 14) for x in range(8, 40)] + [(x0 + 35, y) for y in range(y0, y0 + 16)], BINDER[3])
    fig.add(body)
    fig.grid((  # spine label and grip hole of the binder
        "ooooooooo", "oPPPPPPPo", "oPrrrrrPo", "oPppppPPo", "oPPPPPPPo", "ooooooooo",
    ), x0 + 18, y0 + 4, {"P": PAPER[1], "p": PAPER[3], "r": RED[1], "K": PUPIL})  # fmt: skip
    for i in (1, 3):
        _wolf_leg(fig, x0 + hips[i][0], y0 + 12, strides[i], ground - lifts[i], PAPER)
    hx, hy = x0 + 38, y0 - 1 - (3 if jaw == 1 else 0) + crouch
    for k, (dx, dy, lean) in enumerate(((-11, 9, -5), (-12, 3, -6), (-10, -3, -5), (-6, -7, -3), (-8, 8, -3))):
        px, py = hx + dx + 4, hy + dy + 2  # loose sheets standing on end: the mane
        sheet = fig.layer().poly([(px, py - 4), (px + 7, py - 3), (px + 6, py + 5), (px + lean, py + 4 - k % 2)], PAPER, flat=1 if k % 2 else 0)
        sheet.on([(px + j, py + 1) for j in range(5)] + [(px + j, py - 1) for j in range(1, 5)], PAPER[2])
        fig.add(sheet)
    if jaw:
        low = fig.layer().poly([(hx - 1, hy + 6), (hx + 15, hy + 8 + jaw), (hx + 14, hy + 11 + jaw), (hx - 1, hy + 10)], STEEL)
        fig.add(low)
        maw = fig.layer().poly([(hx + 1, hy + 5), (hx + 15, hy + 5), (hx + 13, hy + 9 + jaw), (hx + 1, hy + 7)], RED, flat=3)
        fig.add(maw, None)
        fig.canvas.set_px(hx + 10, hy + 7 + jaw, WHITE)
        fig.canvas.set_px(hx + 7, hy + 7 + jaw, WHITE)
    for ex, far in ((hx + 4, True), (hx - 3, False)):  # dog-eared ears
        ear = fig.layer().poly([(ex - 2, hy + 1), (ex - 2, hy - 11), (ex + 5, hy + 1)], FOLDER, flat=2 if far else 1)
        if not far:
            ear.poly([(ex, hy), (ex - 0.5, hy - 6), (ex + 2.5, hy)], RED, flat=3)
        fig.add(ear)
    head = fig.layer().poly([(hx - 5, hy - 1), (hx - 1, hy - 4), (hx + 5, hy - 3), (hx + 8, hy + 1), (hx + 17, hy + 3), (hx + 17, hy + 6), (hx + 5, hy + 8), (hx - 5, hy + 7)], FOLDER)
    head.on([(hx + 8 + k, hy + 2 + k // 5) for k in range(8)], FOLDER[0])
    head.on([(hx - 4 + k, hy + 7 - k // 4) for k in range(9)], FOLDER[3])
    fig.add(head)
    fig.grid(("oo...", "oRRo.", ".oRWo", "..oo."), hx + 2, hy - 2, {"R": RED[1], "W": rgb(255, 230, 120)})
    fig.grid(("ooo", "ooo"), hx + 15, hy + 2, {})
    for t in (6, 9, 12, 15):  # staples for teeth
        fig.canvas.set_px(hx + t, hy + 7, WHITE)
        fig.canvas.set_px(hx + t + 1, hy + 7, STEEL[1])
    return fig.canvas


def _wolf_leg(fig: Figure, x: int, y: int, stride: int, ground: int, colors: Ramp) -> None:
    """A leg folded from cardboard: thigh, shin and a paw."""
    knee = (x + stride * 0.4 + 2, (y + ground) / 2 - 1)
    foot = (x + stride, ground)
    leg = fig.layer().poly([(x - 3, y - 3), (x + 4, y - 3), (knee[0] + 2, knee[1] + 1), (knee[0] - 2, knee[1] + 1)], colors)
    leg.poly([(knee[0] - 2, knee[1]), (knee[0] + 2, knee[1]), (foot[0] + 2, foot[1]), (foot[0] - 1, foot[1])], colors)
    leg.poly([(foot[0] - 1, foot[1] - 2), (foot[0] + 4, foot[1] - 2), (foot[0] + 5, foot[1] + 1), (foot[0] - 1, foot[1] + 1)], colors)
    fig.add(leg)


# --------------------------------------------- Manege-Clown (Glibber-Kommandant)

JELLY = ramp((255, 226, 242), (252, 140, 196), (228, 78, 152), (150, 38, 110))
CYAN = ramp((236, 255, 255), (140, 240, 246), (64, 196, 216), (30, 118, 154))


def manege_clown(squash: float = 0, juggle: int = 0, bomb: int = 0, step: int = 0, honk: bool = False) -> PixelCanvas:
    """A jelly ringmaster: wobbling belly with sunk-in stars, epaulettes, a tall hat."""
    fig = Figure((46, 52))
    cx, ground = 20, 49
    for side, dx in ((-1, -step), (1, step)):  # shoes far too long
        lift = 2 if (step > 0) == (side > 0) and step else 0
        shoe = fig.layer().ball(cx + side * 5 + dx + 2, ground - 2 - lift, 6, 2.5, RED)
        shoe.dots([(cx + side * 5 + dx + 5, ground - 3 - lift)], RED[0])
        fig.add(shoe)
    belly_y = 36 + squash
    far = fig.layer().limb([(cx - 9, belly_y - 5), (cx - 15, belly_y - 2 - juggle), (cx - 16, belly_y - 8 - juggle * 3)], 2.5, 2, JELLY)
    fig.add(far)
    belly = fig.layer().ball(cx, belly_y, 12 + squash, 10.5 - squash, JELLY)
    belly.dots([(cx - 7, belly_y - 5), (cx - 6, belly_y - 6), (cx - 5, belly_y - 6), (cx - 7, belly_y - 4)], WHITE)
    fig.add(belly, JELLY[3] if squash < 0 else INK)
    for sx, sy, col in ((-5, 2, CYAN[1]), (4, 4, DUCK[1]), (0, -3, CYAN[1])):  # things sunk into the jelly
        fig.grid((".s.", "sss", ".s."), cx + sx - 1, belly_y + sy - 1, {"s": col})
    for bx in (cx - 9, cx + 7):  # epaulettes
        fig.grid(("oooooo", "oGGGGo", "ogogoo"), bx - 1, belly_y - 11, {"G": GOLD[1], "g": GOLD[2]})
    collar = fig.layer()
    for k in range(-4, 5):  # the ruff, fold by fold
        collar.ball(cx + k * 2.6, belly_y - 11 + (abs(k) % 2), 2, 2.4, CYAN if k % 2 else ramp(*[c[:3] for c in PAPER]))
    fig.add(collar)
    hy = belly_y - 18
    fig.add(fig.layer().ball(cx + 1, hy, 7, 6.5, BONE))
    for tuft in (cx - 7, cx + 8):  # hair at the sides
        fig.add(fig.layer().ball(tuft, hy - 1, 3, 3.5, ACID))
    fig.grid((  # the face: painted brows, a grin from ear to ear
        ".oo...oo.", ".cW...cW.", ".ck...ck.", "...RRR...", "r..RRR..r", ".rTTTTTr.", "..rrrrr..",
    ), cx - 3, hy - 3, {"c": CYAN[2], "W": WHITE, "k": PUPIL, "R": DUCK[0] if honk else RED[1], "r": RED[2], "T": WHITE})  # fmt: skip
    hat = fig.layer().poly([(cx - 4, hy - 7), (cx - 5, hy - 16), (cx + 8, hy - 16), (cx + 6, hy - 7)], DARK)
    hat.on([(x, hy - 9) for x in range(cx - 5, cx + 8)] + [(x, hy - 10) for x in range(cx - 5, cx + 8)], RED[1])
    fig.add(hat)
    fig.add(fig.layer().poly([(cx - 7, hy - 8), (cx + 10, hy - 8), (cx + 10, hy - 6), (cx - 7, hy - 6)], DARK, flat=1))
    hand = {0: (cx + 15, belly_y - 5 + juggle * 3), 1: (cx + 13, belly_y - 17), 2: (cx + 19, belly_y - 8)}[bomb]
    near = fig.layer().limb([(cx + 9, belly_y - 5), (cx + 14, belly_y - 3 if bomb != 1 else belly_y - 9), hand], 2.8, 2.2, JELLY)
    fig.add(near)
    if bomb < 2:
        fig.add(fig.layer().ball(hand[0] + 1, hand[1] - 4, 3.6, 3.6, DARK))
        fuse = rgb(255, 236, 140) if bomb else GOLD[2]
        fig.canvas.set_px(hand[0] + 3, hand[1] - 9, fuse)
        fig.canvas.set_px(hand[0] + 4, hand[1] - 10, RED[1])
    return fig.canvas


# ---------------------------------------------------------------- Harzgeneral

ANT = ramp((255, 170, 130), (220, 84, 58), (168, 44, 42), (98, 22, 36))
AMBER = ramp((255, 250, 200), (255, 206, 96), (236, 146, 34), (158, 78, 24))


def harzgeneral(gait: int = 0, sabre: int = 0, glow: int = 0, dy: int = 0) -> PixelCanvas:
    """An old ant officer: spiked helmet, moustache, sabre, an amber belly with a midge in it."""
    fig = Figure((62, 45))
    ground = 42
    dy += 3
    hip = 26 + dy
    legs = ((16, -9), (21, -3), (26, 7))
    swing = {0: (0, 0, 0), 1: (-4, 3, -3), 2: (3, -3, 4)}[gait]
    for far in (True, False):
        for i, (lx, reach) in enumerate(legs):
            s = swing[i] if far else -swing[i]
            foot = (lx + reach + s + (2 if far else 0), ground - (2 if s > 0 else 0))
            tone = (ANT[2], ANT[2], ANT[3], ANT[3]) if far else ANT
            leg = fig.layer().limb([(lx + 2, hip - 2), (lx + reach * 1.3 + s * 0.4, hip - 1), foot], 1.6, 1.1, tone)
            fig.add(leg)
    abdomen = fig.layer().ball(10, 22 + dy, 9.5, 8, AMBER)  # the resin tank
    abdomen.dots([(5, 17 + dy), (6, 16 + dy), (7, 16 + dy), (4, 18 + dy)], WHITE)
    if glow:
        abdomen.ball(11, 23 + dy, 5 + glow, 4 + glow, ramp((255, 255, 230), (255, 250, 200), (255, 226, 130), (250, 180, 60)))
    fig.add(abdomen)
    fig.grid(("w.w", "wkw", ".kk", "k.k"), 10, 22 + dy, {"w": rgb(250, 236, 200), "k": rgb(110, 50, 24)})
    for sx in (5, 15):
        fig.grid(("a", "a", "a", "a", "a"), sx, 25 + dy, {"a": AMBER[3]})
    coat = fig.layer().poly([(17, 17 + dy), (28, 15 + dy), (30, 27 + dy), (19, 29 + dy)], BINDER)  # uniform
    fig.add(coat)
    fig.grid(("G.G", "...", "G.G", "...", "G.G"), 23, 18 + dy, {"G": GOLD[1]})
    fig.grid(("RwB", "GGG", ".G."), 19, 20 + dy, {"R": RED[1], "w": WHITE, "B": CYAN[2], "G": GOLD[1]})
    hx, hy = 31, 12 + dy
    fig.add(fig.layer().ball(hx, hy, 7, 6, ANT))
    fig.add(fig.layer().ball(24, 15 + dy, 4, 2, GOLD))  # epaulette
    for side in (0, 4):  # mandibles
        fig.add(fig.layer().limb([(hx + 4, hy + 4), (hx + 8 - side / 2, hy + 7), (hx + 6 - side, hy + 9)], 1.2, 0.8, BONE))
    fig.grid(("oooo.", "oWWko", "oWWko", ".ooo."), hx + 1, hy - 3, {"W": WHITE, "k": PUPIL})
    fig.grid(("W......W", "WWw.wWWW", ".WWWWWW."), hx - 1, hy + 2, {"W": WHITE, "w": PAPER[2]})  # moustache
    helmet = fig.layer().ball(hx - 0.5, hy - 6, 7.5, 5.5, DARK)
    for x in range(62):  # flat rim
        for y in range(hy - 5, hy + 3):
            if helmet.get_px(x, y)[3]:
                helmet.set_px(x, y, (0, 0, 0, 0))
    fig.add(helmet)
    fig.add(fig.layer().poly([(hx - 9, hy - 6), (hx + 10, hy - 6), (hx + 10, hy - 4), (hx - 9, hy - 4)], GOLD, flat=1))
    fig.grid((".s.", ".G.", ".G.", "GGG"), hx - 2, hy - 15, {"s": GOLD[0], "G": GOLD[1]})
    fig.grid(("g.g", "GGG", ".G."), hx + 1, hy - 10, {"g": GOLD[0], "G": GOLD[1]})
    hand, tip = {
        0: ((37, 25 + dy), (45, 33 + dy)), 1: ((33, 15 + dy), (39, 2 + dy)), 2: ((41, 21 + dy), (50, 19 + dy)),
    }[sabre]  # fmt: skip
    bow = ((hand[0] + tip[0]) / 2 + 1.5, (hand[1] + tip[1]) / 2 + 1.5)
    fig.add(fig.layer().limb([hand, bow, tip], 1.1, 0.6, STEEL))
    fig.add(fig.layer().limb([(27, 19 + dy), (32, 24 + dy if sabre != 1 else 19 + dy), hand], 1.8, 1.5, ANT))
    fig.add(fig.layer().ball(hand[0], hand[1], 1.8, 1.8, GOLD))
    return fig.canvas


# ----------------------------------------------------------------- Sporenherz

HEART = ramp((255, 200, 236), (232, 104, 184), (170, 52, 146), (96, 26, 98))
CAPS = ramp((255, 170, 150), (236, 84, 70), (186, 40, 58), (112, 20, 50))
STEM = ramp((255, 246, 226), (236, 214, 184), (196, 164, 136), (136, 102, 96))
NEON = ramp((240, 255, 220), (170, 255, 120), (96, 220, 90), (40, 140, 80))


def sporenherz(beat: float = 0, sway: float = 0, eye: int = 1, burst: int = 0) -> PixelCanvas:
    """A beating heart of mushroom flesh: its arteries end in caps, roots dangle below."""
    fig = Figure((46, 50))
    cx, cy = 23, 26
    for i, (rx, length) in enumerate(((-9, 12), (-4, 17), (1, 19), (6, 15))):
        s = sway * (1 if i % 2 else -1)
        root = [(cx + rx, cy + 9), (cx + rx + s, cy + 12 + length * 0.35), (cx + rx - s * 1.4, min(47, cy + 6 + length))]
        fig.add(fig.layer().limb(root, 1.7, 0.7, STEM))
        if i % 2:
            fig.canvas.set_px(round(root[-1][0]), round(root[-1][1]), NEON[1])
    pipes = (((-5, -8), (-9, -16), (-13 - sway, -20), 5), ((1, -10), (1, -18), (2 + sway * 0.6, -21), 6), ((7, -8), (11, -13), (15 + sway * 0.5, -15), 4.5))
    for a, b, c, cap in pipes:
        fig.add(fig.layer().limb([(cx + a[0], cy + a[1]), (cx + b[0], cy + b[1]), (cx + c[0], cy + c[1])], 3, 2, STEM))
        top = fig.layer().ball(cx + c[0], cy + c[1], cap, 3.2, CAPS)
        top.on([(cx + c[0] - 2, cy + c[1] - 1), (cx + c[0] + 1, cy + c[1] - 2), (cx + c[0] + 3, cy + c[1])], WHITE)
        fig.add(top)
        if burst:
            fig.grid(("n.n", ".N.", "n.n"), cx + c[0] - 1, max(0, cy + c[1] - 6), {"n": NEON[1], "N": NEON[0]})
    r = 1 + beat

    def heart(x: float, y: float) -> float | None:
        u, v = (x - cx) / (13.5 * r), -(y - cy - 1) / (13 * r)
        f = (u * u + v * v - 0.62) ** 3 - 0.9 * u * u * v**3
        return None if f > 0 else -0.6 * u + 0.75 * v + 0.05

    body = fig.layer()
    body.fill((0, 0, 45, 49), heart, HEART)
    for vein in (((-9, -3), (-5, 1), (-6, 6)), ((9, -5), (6, 3), (3, 9)), ((-2, 5), (-1, 9), (1, 11))):
        body.on([(cx + x, cy + y) for x, y in _curve([(float(a), float(b)) for a, b in vein])], NEON[2] if burst else HEART[3])
    fig.add(body)
    lids = {
        0: ("ooooooooo", ".oHHHHHo.", "..ooooo.."),
        1: ("..ooooo..", ".oYYYYYo.", "oYYkkYYYo", "oYYkkYYYo", ".oYYYYYo.", "..ooooo.."),
        2: ("oo.....oo", "oYoooooYo", "oYYrrYYYo", "oYYrrYYYo", ".oYYYYYo.", "..ooooo.."),
    }[eye]
    fig.grid(lids, cx - 3, cy - 3, {"Y": rgb(255, 240, 150), "k": PUPIL, "r": RED[1], "H": HEART[2]})
    return fig.canvas


# ------------------------------------------------------------- Glockenwaechter

BRONZE = ramp((255, 236, 176), (222, 176, 96), (166, 116, 60), (98, 64, 48))
PATINA = ramp((206, 250, 232), (120, 206, 186), (70, 150, 142), (38, 90, 98))
GHOST = ramp((240, 255, 255), (170, 232, 240), (98, 168, 196), (52, 96, 140))


def glockenwaechter(swing: float = 0, clapper: float = 0, arms: int = 0, blaze: bool = False) -> PixelCanvas:
    """A drowned sexton who wears his bell: eyes in the dark under the rim's visor,
    ghostly hands on the ropes, the clapper for a leg."""
    fig = Figure((46, 50))
    cx = 23
    lip = 35
    tip = (cx + clapper * 1.6, 45)
    fig.add(fig.layer().limb([(cx + swing * 0.5, lip - 4), (cx + clapper, 40), tip], 1.6, 1.6, GOLD))
    fig.add(fig.layer().ball(tip[0], tip[1], 3.6, 3, GOLD))
    for side in (-1, 1):  # sleeves of cold light reach out from below the rim
        reach = {0: (12, 41), 1: (16, 24), 2: (19, 35)}[arms if side > 0 or arms == 1 else 0]
        elbow = (cx + side * (10 + arms), lip + (6 if arms != 1 else 0))
        fig.add(fig.layer().limb([(cx + side * 7, lip), elbow, (cx + side * reach[0], reach[1])], 2.6, 1.6, GHOST), GHOST[3])
        hand = fig.layer().ball(cx + side * reach[0], reach[1], 2.4, 2.4, GHOST)
        fig.add(hand, GHOST[3])
    lean = swing

    def bell(x: float, y: float) -> float | None:
        v = (y - 9) / (lip - 9)
        if not 0 <= v <= 1:
            return None
        half = 6.5 + 4.5 * v**0.6 + 5.0 * v**5
        mid = cx + lean * v
        u = (x - mid) / half
        return None if abs(u) > 1 else 0.75 - 1.5 * abs(u + 0.4) ** 1.4 - 0.15 * v

    body = fig.layer()
    body.fill((0, 0, 45, 49), bell, BRONZE)
    for y in (14, 31):  # cast bands
        body.on([(x, y) for x in range(46)], BRONZE[3])
        body.on([(x, y + 1) for x in range(46)], BRONZE[1])
    drips = [(cx + lean * 0.7 + dx, 32 - k) for dx, n in ((-13, 3), (-9, 7), (-8, 5), (10, 6), (11, 9), (4, 2)) for k in range(n)]
    body.on(drips, PATINA[1])
    body.on([(x, lip) for x in range(46)], PATINA[2])
    body.on([(cx + 6, 13), (cx + 7, 14), (cx + 6, 15), (cx + 7, 16), (cx + 8, 17), (cx + 7, 18)], BRONZE[3])  # the crack
    fig.add(body)
    ex = round(cx + lean * 0.5)
    glow, core = (RED[0], rgb(255, 250, 200)) if blaze else (GHOST[1], WHITE)
    fig.grid((  # a visor sawn into the bronze
        "ooooooooooooo", "okkkkkkkkkkko", "okgWgkkkgWgko", "okkgkkkkkgkko", "oookkkkkkkooo", "..ooookoooo..", ".....oko.....", ".....ooo.....",
    ), ex - 5, 18, {"k": rgb(26, 20, 40), "g": glow, "W": core})  # fmt: skip
    crown = fig.layer().poly([(cx - 7, 5), (cx + 8, 5), (cx + 8, 10), (cx - 7, 10)], PATINA)
    fig.add(crown)
    for k in (-6, 0, 6):  # the crown loops it hung from
        fig.grid((".ooo.", "oPPPo", "oPoPo", "oPoPo"), cx + k - 2, 2, {"P": PATINA[1]})
    return fig.canvas


# --------------------------------------------------------------- Trampolinwal

SYRUP = ramp((255, 250, 255), (255, 206, 240), (246, 150, 220), (170, 70, 150))


def trampolinwal(tail: float = 0, fin: float = 0, spout: int = 0, dent: float = 0) -> PixelCanvas:
    """A see-through jelly whale with a trampoline strapped to its back; you can tell what
    it had for lunch: a bicycle and a boot."""
    fig = Figure((84, 62))
    cy, ground = 38, 59
    root = (10.0, 27 - tail)
    for end, bend in (((1, 25 - tail), (4, 29 - tail)), ((17, 17 - tail), (11, 21 - tail))):
        fig.add(fig.layer().limb([root, bend, end], 3.4, 1.2, JELLY))  # the two flukes

    def hull(x: float, y: float) -> float | None:
        t = (x - 14) / 60
        if not 0 <= t <= 1:
            return None
        top = cy - 17.5 * math.sin(math.pi * min(1, t * 0.86 + 0.12)) ** 0.62
        low = cy + 19 * math.sin(math.pi * min(1, t * 0.9 + 0.07)) ** 0.7
        if not top <= y <= low:
            return None
        v = (y - (top + low) / 2) / max(1.0, (low - top) / 2)
        return -0.95 * v - 0.35 * (t - 0.5)

    body = fig.layer().limb([(26, cy + 2), (16, cy - 3 - tail * 0.4), root], 11, 3, JELLY)
    body.fill((0, 0, 83, ground), hull, JELLY)
    for k in range(5):  # throat grooves
        body.on([(50 + j, cy + 11 + k * 1.8 - (j / 22) ** 2 * (5 - k * 0.6)) for j in range(22 - k)], JELLY[3])
    body.dots([(24, 28), (25, 27), (26, 27), (27, 26), (28, 26)], WHITE)
    fig.add(body)
    belly = fig.layer().ball(38, cy + 4, 16, 9.5, CYAN)  # the window into its stomach
    fig.add(belly, JELLY[3])
    fig.grid((  # lunch: a bicycle ...
        "......ooo.......", "...oo..o........", "....rrrrro......", "...r.r..r.r.....", ".oro.rr.r.oro...", "o.r.orrr.o.r.o..", "o.o.o....o.o.o..", ".ooo......ooo...",
    ), 26, cy, {"r": RED[1]})  # fmt: skip
    fig.grid((  # ... and a boot
        "ooooo..", "oBBBo..", "oBbBo..", "oBbBoo.", "oBBBBBo", "oooooooo",
    ), 43, cy + 2, {"B": rgb(176, 104, 62), "b": rgb(120, 66, 44)})  # fmt: skip
    for bx, by in ((29, cy - 2), (49, cy - 1), (41, cy + 10), (33, cy + 10)):
        fig.canvas.set_px(bx, by, WHITE)
    flap = fig.layer().limb([(54, cy + 10), (48, cy + 16 + fin * 0.4), (40, cy + 18 + fin)], 4, 2, JELLY)
    fig.add(flap)
    for x in range(26, 60, 6):  # springs between the frame and the back
        for y in range(18, 25):
            fig.canvas.set_px(x + (y % 2), y, STEEL[1] if y % 2 else STEEL[3])
    frame = fig.layer()
    for x in range(22, 63):
        sag = dent * math.sin((x - 22) / 41 * math.pi) * 2
        frame.dots([(x, 15 + sag), (x, 16 + sag)], DARK[2] if 25 < x < 59 else CYAN[2])
        frame.dots([(x, 14 + sag)], DARK[1] if 25 < x < 59 else CYAN[1])
    fig.add(frame)
    fig.grid((".ooooo.", "oWWWWWo", "oWWkkWo", "oWWkkWo", ".ooooo."), 62, cy - 7, {"W": WHITE, "k": PUPIL})
    fig.grid(("rr..", "rrrr"), 60, cy, {"r": JELLY[0]})  # a rosy cheek
    for j in range(12):  # a contented smile
        fig.canvas.set_px(61 + j, round(cy + 5 - (j / 12) ** 2 * 5), JELLY[3])
    if spout:  # syrup fountain
        peak = 15 - spout * 2
        jet = fig.layer().limb([(67, cy - 13), (67, peak)], 0.8, 1.6, SYRUP)
        for dx, dy in ((-3, 1), (3, 0), (-6, 5), (6, 4), (-8, 10), (8, 9), (0, -4)):  # drops
            jet.ball(67 + dx, peak + dy + spout % 2, 1.2, 1.2, SYRUP)
        fig.add(jet, SYRUP[3])
    return fig.canvas


# --------------------------------------------------------------- Kirchenkrake

INDIGO = ramp((196, 206, 255), (126, 134, 220), (80, 80, 172), (46, 40, 112))
WAX = ramp((255, 255, 240), (250, 240, 206), (220, 200, 160), (168, 140, 112))


def kirchenkrake(wave: float = 0, reach: int = 0, bob: int = 0) -> PixelCanvas:
    """The choir in one person: a kraken under a church bell, six arms with candles and
    hymnals, one of them always out of time."""
    fig = Figure((76, 68))
    cx, cy = 38, 30 + bob
    arms = (
        (-9, (-20, 6), (-31, -2), "candle"), (9, (20, 5), (31, -4), "candle"),
        (-7, (-20, 17), (-28, 24), "book"), (7, (20, 16), (28, 23), "book"),
        (-3, (-11, 23), (-14, 32), "candle"), (3, (11, 23), (13, 32), "tip"),
    )  # fmt: skip
    for i, (root, mid, end, prop) in enumerate(arms):
        s = wave * (1 if i % 2 else -1) * (1 if i < 4 else 0.7)
        if reach and i == 1:
            mid, end = ((17, 14), (22, 20)) if reach == 1 else ((22, 2), (36, 8))
        tipx, tipy = cx + end[0] + s * 0.5, cy + end[1] + s
        path = [(cx + root, cy + 9), (cx + mid[0], cy + mid[1] - s * 0.6), (tipx, tipy)]
        colors = INDIGO if not (reach and i == 1) else ramp((255, 230, 230), (240, 150, 190), (190, 80, 150), (110, 40, 110))
        fig.add(fig.layer().limb(path, 4.2, 1.8, colors))
        for k, (px, py) in enumerate(_curve(path)):
            if k % 7 == 5:  # suckers
                fig.canvas.set_px(round(px), round(py + 1), INDIGO[0])
        if prop == "candle":
            fig.add(fig.layer().poly([(tipx - 1, tipy - 9), (tipx + 2, tipy - 9), (tipx + 2, tipy), (tipx - 1, tipy)], WAX))
            fig.grid((".r.", ".Y.", "YWY", ".Y."), tipx - 1, tipy - 14, {"r": RED[1], "Y": GOLD[1], "W": WHITE})
        elif prop == "book":
            left = fig.layer().poly([(tipx - 6, tipy - 6), (tipx, tipy - 4), (tipx, tipy + 3), (tipx - 6, tipy + 1)], PAPER)
            left.poly([(tipx, tipy - 4), (tipx + 7, tipy - 6), (tipx + 7, tipy + 1), (tipx, tipy + 3)], PAPER, flat=2)
            left.on([(tipx + j, tipy - 2) for j in (-5, -4, -3, 2, 3, 4)] + [(tipx + j, tipy) for j in (-4, -3, 2, 3)], RED[2])
            fig.add(left, RED[3])
    mantle = fig.layer().ball(cx, cy + 3, 16, 12, INDIGO)
    mantle.on([(cx - 11, cy + 9), (cx - 9, cy + 11), (cx + 10, cy + 10), (cx + 12, cy + 7), (cx, cy + 13)], INDIGO[0])
    fig.add(mantle)
    look = {"Y": rgb(255, 226, 110), "y": rgb(240, 160, 50), "W": WHITE}
    for ex in (cx - 10, cx + 3):  # goat pupils: a true octopus
        fig.grid((".ooooo.", "oYYYWYo", "oYoooYo", "oyYYYyo", ".ooooo."), ex, cy + 2, look)
    fig.grid(("o.....o", ".ooooo."), cx - 3, cy + 10, {})

    def helm(x: float, y: float) -> float | None:
        v = (y - (cy - 22)) / 22
        if not 0 <= v <= 1:
            return None
        half = 7 + 5 * v**0.6 + 7 * v**5
        u = (x - cx) / half
        return None if abs(u) > 1 else 0.75 - 1.5 * abs(u + 0.4) ** 1.4 - 0.15 * v

    bell = fig.layer()
    bell.fill((0, 0, 75, 67), helm, BRONZE)
    for y in (cy - 17, cy - 5):
        bell.on([(x, y) for x in range(76)], BRONZE[3])
        bell.on([(x, y + 1) for x in range(76)], BRONZE[1])
    bell.on([(cx + dx, cy - 4 - k) for dx, n in ((-11, 6), (-10, 3), (9, 8), (10, 5), (3, 3)) for k in range(n)], PATINA[1])
    bell.on([(x, cy) for x in range(76)], PATINA[2])
    fig.add(bell)
    fig.grid(("..G..", "..G..", "GGGGG", "..G..", "..G..", ".GGG."), cx - 2, cy - 28, {"G": GOLD[1]})
    return fig.canvas


# ---------------------------------------------------------------- the sheets

Anims = dict[str, list[PixelCanvas]]


def _worm() -> Anims:
    w = pfuetzenwurm
    return {
        "idle": [w(0), w(1, 0, 0, 1), w(1, 0, 0, 1), w(0)],
        "walk": [w(-2, 0, 0, 0), w(1, 0, 1, 1), w(3, 0, 0, 0), w(0, 2, 0, 1)],
        "windup": [w(0, 3), w(0, 6, 0, 1), w(0, 7, 0, 0)],
        "attack": [w(4, 0, 2, 1), w(3, 0, 1)],
        "hurt": [w(-2, 3), w(0)],
    }


def _wolf() -> Anims:
    w = aktenwolf
    return {
        "idle": [w(), w(0, 0, 0, 1), w(0, 0, 0, 1), w()],
        "walk": [w(1), w(3, -1, 0, 2), w(2), w(0, 1, 0, 1)],
        "windup": [w(0, 2, 0, 2), w(0, 3, 1, 3), w(0, 3, 1, 2)],
        "attack": [w(3, -2, 3, 1, 1), w(1, 0, 1)],
        "hurt": [w(0, 2, 1, -1), w()],
    }


def _clown() -> Anims:
    c = manege_clown
    return {
        "idle": [c(), c(0.8), c(0), c(-0.6)],
        "walk": [c(0, 1, 0, 3), c(1, 0), c(0, -1, 0, -3), c(-1, 0)],
        "windup": [c(0.6, 0, 1), c(1.4, 0, 1, 0, True), c(1.8, 0, 1, 0, True)],
        "attack": [c(-1, 1, 2, 2), c(0, 0, 2)],
        "hurt": [c(1.8, -1), c()],
    }


def _general() -> Anims:
    g = harzgeneral
    return {
        "idle": [g(), g(0, 0, 0, 1), g(0, 0, 0, 1), g()],
        "walk": [g(1), g(0, 0, 0, -1), g(2), g(0, 0, 0, -1)],
        "windup": [g(0, 1), g(0, 1, 1), g(0, 1, 2)],
        "attack": [g(1, 2, 1), g(0, 2)],
        "hurt": [g(0, 0, 0, 2), g()],
    }


def _heart() -> Anims:
    s = sporenherz
    return {
        "idle": [s(0), s(0.07, 0.5), s(0.02, 1), s(0, 0.5, 0)],
        "walk": [s(0, 0), s(0.07, 2), s(0, 0), s(0.03, -2.5)],
        "windup": [s(0.05, 0, 2), s(0.1, 1, 2, 1), s(0.14, 1, 2, 1)],
        "attack": [s(-0.08, -2, 2, 1), s(0, 0, 1, 1)],
        "hurt": [s(-0.08, 2, 0), s(0)],
    }


def _sexton() -> Anims:
    g = glockenwaechter
    return {
        "idle": [g(), g(0.5, 1), g(), g(-0.5, -1)],
        "walk": [g(0, 0), g(2, -4), g(0, 0, 2), g(-2, 4)],
        "windup": [g(-2, -3, 1, True), g(-3, -6, 1, True), g(-3, -7, 1, True)],
        "attack": [g(3, 7, 2, True), g(1, -2, 2)],
        "hurt": [g(-3, 5), g()],
    }


def _whale() -> Anims:
    w = trampolinwal
    return {
        "idle": [w(), w(1, 1), w(2, 1, 1), w(1, 0, 3)],
        "walk": [w(0, 0), w(5, 2), w(8, 4, 2), w(3, 1)],
        "windup": [w(6, -2, 0, 1), w(9, -4, 0, 2)],
        "attack": [w(-3, 4, 5, 1), w(0, 2, 4)],
        "hurt": [w(-2, 0, 0, 1.5), w()],
    }


def _kraken() -> Anims:
    k = kirchenkrake
    return {
        "idle": [k(), k(1.5), k(2.5), k(1.5)],
        "walk": [k(0), k(4, 0, -1), k(0), k(-4, 0, 1)],
        "windup": [k(1, 1), k(2, 1), k(3, 1)],
        "attack": [k(-3, 2), k(0, 2)],
        "hurt": [k(-3, 1, 1), k()],
    }


# key -> (builder of the animations, light colour, light radius, column of the body centre)
BOSSES: dict[str, tuple[Callable[[], Anims], Color, int, int]] = {
    "pfuetzenwurm": (_worm, ACID[1], 16, 20),
    "aktenwolf": (_wolf, RED[1], 14, 26),
    "manege_clown": (_clown, CYAN[1], 16, 20),
    "harzgeneral": (_general, AMBER[1], 18, 23),
    "sporenherz": (_heart, NEON[1], 18, 23),
    "glockenwaechter": (_sexton, GHOST[1], 18, 23),
}
GIANTS: dict[str, tuple[Callable[[], Anims], Color, int, int]] = {
    "trampolinwal": (_whale, JELLY[1], 26, 42),
    "kirchenkrake": (_kraken, GOLD[1], 28, 38),
}


def centred(anims: Anims, cx: int) -> Anims:
    """Pad the frames so that column ``cx`` (the middle of the body) is their centre: the
    game mirrors whole frames, a figure off the centre would jump when it turns round."""
    first = anims["idle"][0]
    half = max(cx, first.width - cx)
    out: Anims = {}
    for name, steps in anims.items():
        out[name] = []
        for step in steps:
            wide = PixelCanvas(2 * half, step.height)
            wide.surface.blit(step.surface, (half - cx, 0))
            out[name].append(wide)
    return out


FPS = {
    "idle": 4.0, "walk": 7.0, "windup": 6.0, "attack": 8.0, "hurt": 8.0, "dead": 1.0,
    "use": 7.0, "talk": 6.0, "offer": 5.0, "fly": 7.0, "assist": 6.0, "quirk": 5.0, "knocked": 4.0,
}  # fmt: skip


def build_figures(category: str, figures: dict, out_dir: Path = ASSET_ROOT) -> list[Path]:
    """Write the sheets of a table like ``BOSSES``."""
    paths: list[Path] = []
    for key, (build, light, radius, cx) in figures.items():
        anims = centred(build(), cx)
        first = anims["idle"][0]
        middle = [first.width // 2, first.height // 2]
        paths.extend(save_sheet(
            category, key, anims,
            anchor=(first.width // 2, first.height - 2),
            fps={name: FPS[name] for name in anims},
            glow=[{"offset": middle, "color": list(light[:3]), "radius": radius}],
            out_dir=out_dir,
        ))  # fmt: skip
    return paths
