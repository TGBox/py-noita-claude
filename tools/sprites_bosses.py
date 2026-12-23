"""Contract V8: Mid-boss and end-boss sprite builders (Cards B15..B19)."""

from __future__ import annotations

from pathlib import Path

from src.sprite_render import ASSET_ROOT
from tools.palette import make_ramp
from tools.sprites import (
    PixelCanvas,
    apply_dark_outline,
    draw_shaded_rect,
    save_sheet,
)
from tools.sprites_large import BOSSES, GIANTS, build_figures
from tools.sprites_rulers import RULERS

# ---------------------------------------------------------------------------
# Color ramps (Bible 05)
# ---------------------------------------------------------------------------


# Fleischwelt

# Aktenhalde & Authority
STEEL_CLIP = make_ramp((174, 184, 198))
SUIT_DARK = make_ramp((58, 64, 78))
BRASS_GOLD = make_ramp((222, 176, 56))
STAMP_RED = make_ramp((208, 42, 54))
SIREN_BLUE = make_ramp((72, 152, 236))

# Glibbria (bright candy & jelly tones)

# Kruemelreich

# Sporenklub
VEST_DARK = make_ramp((44, 42, 58))

# Versunkene Abtei


# ---------------------------------------------------------------------------
# Mid-Bosses (Cards B15, B16)
# ---------------------------------------------------------------------------


def _draw_warden(offset_y: int = 0, arm_swing: int = 0, siren_on: bool = False) -> PixelCanvas:
    c = PixelCanvas(32, 32)
    y0 = 2 + offset_y
    # Flashing red/blue siren beacon + armored visor head
    c.set_px(16, y0, STAMP_RED.highlight if siren_on else SIREN_BLUE.highlight)
    draw_shaded_rect(c, 13, y0 + 1, 18, y0 + 3, STAMP_RED if siren_on else SIREN_BLUE)
    draw_shaded_rect(c, 11, y0 + 3, 20, y0 + 9, SUIT_DARK)
    draw_shaded_rect(c, 12, y0 + 5, 19, y0 + 6, STAMP_RED)
    # Two-drawer dark-steel filing cabinet torso with brass handles
    draw_shaded_rect(c, 9, y0 + 9, 22, y0 + 22, SUIT_DARK)
    draw_shaded_rect(c, 11, y0 + 11, 20, y0 + 15, STEEL_CLIP)
    draw_shaded_rect(c, 11, y0 + 17, 20, y0 + 21, STEEL_CLIP)
    c.set_px(15, y0 + 13, BRASS_GOLD.highlight)
    c.set_px(16, y0 + 13, BRASS_GOLD.highlight)
    c.set_px(15, y0 + 19, BRASS_GOLD.highlight)
    c.set_px(16, y0 + 19, BRASS_GOLD.highlight)
    # Pneumatic stamping arms swinging dramatically high vs low in walk
    l_shift = max(-4, min(4, arm_swing))
    r_shift = -l_shift
    draw_shaded_rect(c, 3, max(4, y0 + 10 - l_shift), 7, min(25, y0 + 19 - l_shift), STEEL_CLIP)
    draw_shaded_rect(c, 24, max(4, y0 + 10 - r_shift), 28, min(25, y0 + 19 - r_shift), STEEL_CLIP)
    c.set_px(5, min(25, y0 + 19 - l_shift), STAMP_RED.light)
    c.set_px(26, min(25, y0 + 19 - r_shift), STAMP_RED.light)
    # Heavy steel tank treads stepping out
    draw_shaded_rect(c, 7, y0 + 23, 13, y0 + 27, VEST_DARK)
    draw_shaded_rect(c, 18, y0 + 23, 24, y0 + 27, VEST_DARK)
    apply_dark_outline(c)
    return c


def build_mid_boss_sheets(out_dir: Path = ASSET_ROOT) -> list[Path]:
    """Build bosse/<mid_boss>.{png,json} for all 9 mid-bosses + warden (Cards B15, B16)."""
    paths = build_figures("bosse", BOSSES, out_dir)
    boss_specs = [
        ("warden", list(STAMP_RED.highlight[:3]), _draw_warden),
    ]

    for boss_key, glow_rgb, draw_fn in boss_specs:
        idle = [draw_fn(y, 0, False) for y in (0, 1, 0, -1)]
        walk = [
            draw_fn(0, 0, False),
            draw_fn(-1, 3, False),
            draw_fn(0, 0, False),
            draw_fn(1, -3, False),
        ]
        windup = [draw_fn(-1, 1, True), draw_fn(0, 2, True)]
        attack = [draw_fn(1, 3, True), draw_fn(0, 0, False)]
        hurt = [draw_fn(1, 0, False), draw_fn(0, 0, False)]

        anims = {
            "idle": idle,
            "walk": walk,
            "windup": windup,
            "attack": attack,
            "hurt": hurt,
        }
        first = idle[0]
        glow = [{"offset": [first.width // 2, first.height // 2], "color": glow_rgb, "radius": 16}]
        p, j = save_sheet(
            "bosse",
            boss_key,
            anims,
            anchor=(first.width // 2, first.height - 4),
            fps={"idle": 4.0, "walk": 6.0, "windup": 6.0, "attack": 8.0, "hurt": 8.0},
            glow=glow,
            out_dir=out_dir,
        )
        paths.extend([p, j])

    return paths


# ---------------------------------------------------------------------------
# End-Bosses & Large Creatures (Cards B17, B18, B19)
# ---------------------------------------------------------------------------


def build_end_boss_sheets(out_dir: Path = ASSET_ROOT) -> list[Path]:
    """Build bosse/<boss>.{png,json} for the six universe bosses and kreaturen/ for the
    two giants (trampolinwal, kirchenkrake)."""
    paths = build_figures("bosse", RULERS, out_dir)
    paths.extend(build_figures("kreaturen", GIANTS, out_dir))
    return paths
