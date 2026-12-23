"""Contract V8: Character, companion, authority agent, evil self, and trader sprite builders (Cards B01..B05)."""

from __future__ import annotations

from pathlib import Path

from src.sprite_render import ASSET_ROOT
from tools.palette import make_ramp
from tools.sprites import (
    PixelCanvas,
    apply_dark_outline,
    draw_segment_line,
    draw_shaded_ellipse,
    draw_shaded_rect,
    save_sheet,
)
from tools.sprites_large import build_figures
from tools.sprites_office import AGENTS
from tools.sprites_people import COMPANION, EVIL, TRADERS

# ---------------------------------------------------------------------------
# Color ramps (Bible 04)
# ---------------------------------------------------------------------------

DARK_INK = (24, 20, 32, 255)
WHITE_PX = (248, 248, 255, 255)

# Cloita & Klonita
HAIR_ORANGE = make_ramp((230, 118, 42))
SKIN = make_ramp((238, 196, 166))
LAB_COAT = make_ramp((218, 222, 232))
PURPLE_SWEATER = make_ramp((132, 68, 162))
DARK_BOOT = make_ramp((54, 48, 62))
FLUX_CYAN = make_ramp((82, 236, 224))

# Authority agents

# Evil selves & Ober-Cloita

# Workshop traders


# ---------------------------------------------------------------------------
# Card B01: Cloita (spielerin)
# ---------------------------------------------------------------------------


def _draw_char_frame(
    offset_y: int = 0,
    *,
    cast_arm: bool = False,
    stride: int = 0,
    hurt: bool = False,
    dead: bool = False,
    hair_bob: int = 0,
) -> PixelCanvas:
    c = PixelCanvas(22, 26)
    if dead:
        # Fallen horizontally with goggles knocked aside
        draw_shaded_rect(c, 3, 18, 16, 22, LAB_COAT)
        draw_shaded_rect(c, 4, 19, 8, 21, PURPLE_SWEATER)
        draw_shaded_ellipse(c, 16, 19, 3, 3, HAIR_ORANGE)
        draw_shaded_rect(c, 15, 18, 17, 20, SKIN)
        draw_shaded_rect(c, 2, 19, 4, 22, DARK_BOOT)
        draw_shaded_rect(c, 16, 14, 19, 16, FLUX_CYAN)
        apply_dark_outline(c)
        return c

    y0 = 2 + offset_y
    # Legs & heavy boots
    if stride > 0:
        draw_shaded_rect(c, 4, y0 + 16, 8, y0 + 21, DARK_BOOT)
        draw_shaded_rect(c, 13, y0 + 16, 17, y0 + 20, DARK_BOOT)
    elif stride < 0:
        draw_shaded_rect(c, 5, y0 + 16, 8, y0 + 20, DARK_BOOT)
        draw_shaded_rect(c, 12, y0 + 15, 16, y0 + 21, DARK_BOOT)
    else:
        draw_shaded_rect(c, 7, y0 + 16, 10, y0 + 21, DARK_BOOT)
        draw_shaded_rect(c, 11, y0 + 16, 14, y0 + 21, DARK_BOOT)

    # Lab coat flaring behind when striding
    coat_left = 4 if stride > 0 else (6 if stride == 0 else 7)
    coat_right = 15 if stride >= 0 else 17
    draw_shaded_rect(c, coat_left, y0 + 9, coat_right, y0 + 17, LAB_COAT)
    # Burn hole at coat hem
    c.set_px(coat_left + 1, y0 + 16, DARK_INK)
    c.set_px(coat_left + 2, y0 + 16, (90, 50, 40, 255))
    # Purple sweater underneath & cyan flask in breast pocket
    draw_shaded_rect(c, 9, y0 + 9, 12, y0 + 15, PURPLE_SWEATER)
    c.set_px(13, y0 + 11, FLUX_CYAN.highlight)
    c.set_px(13, y0 + 12, FLUX_CYAN.mid)

    # Wild orange hair & antenna strand
    draw_shaded_ellipse(c, 10, y0 + 5, 5, 4, HAIR_ORANGE)
    draw_segment_line(c, 10, y0 + 2, 12 + hair_bob, max(1, y0 - 2), HAIR_ORANGE.highlight, 1)
    # Face
    draw_shaded_rect(c, 8, y0 + 4, 13, y0 + 8, SKIN)
    if hurt:
        c.set_px(9, y0 + 6, DARK_INK)
        c.set_px(12, y0 + 6, DARK_INK)
    else:
        c.set_px(9, y0 + 6, DARK_INK)
        c.set_px(12, y0 + 6, DARK_INK)
        c.set_px(10, y0 + 7, (175, 100, 90, 255))
        c.set_px(11, y0 + 7, (175, 100, 90, 255))

    # Goggles: lowered over eyes when casting, pushed up on forehead otherwise
    goggle_y = y0 + 5 if cast_arm else y0 + 3
    draw_shaded_rect(c, 8, goggle_y, 10, goggle_y + 1, FLUX_CYAN)
    draw_shaded_rect(c, 11, goggle_y, 13, goggle_y + 1, FLUX_CYAN)
    c.set_px(9, goggle_y, WHITE_PX)
    c.set_px(12, goggle_y, WHITE_PX)

    # Arms
    if cast_arm:
        draw_shaded_rect(c, 14, y0 + 10, 19, y0 + 12, LAB_COAT)
        c.set_px(19, y0 + 11, SKIN.light)
    elif stride != 0:
        arm_x = 14 if stride > 0 else 4
        draw_shaded_rect(c, arm_x, y0 + 10, arm_x + 4, y0 + 12, LAB_COAT)
    else:
        draw_shaded_rect(c, 14, y0 + 10, 15, y0 + 14, LAB_COAT)

    apply_dark_outline(c)
    return c


def build_player_sheet(out_dir: Path = ASSET_ROOT) -> list[Path]:
    """Build charaktere/spielerin.{png,json} (Card B01)."""
    idle_frames = [
        _draw_char_frame(0, hair_bob=0),
        _draw_char_frame(0, hair_bob=1),
        _draw_char_frame(-1, hair_bob=0),
        _draw_char_frame(0, hair_bob=-1),
    ]
    walk_frames = [
        _draw_char_frame(0, stride=0),
        _draw_char_frame(-1, stride=1, hair_bob=1),
        _draw_char_frame(0, stride=0),
        _draw_char_frame(-1, stride=-1, hair_bob=-1),
    ]
    jump_frames = [
        _draw_char_frame(-2, stride=1),
        _draw_char_frame(-1, stride=0),
    ]
    fall_frames = [
        _draw_char_frame(1, cast_arm=True, stride=-1),
        _draw_char_frame(2, cast_arm=True, stride=0),
    ]
    cast_frames = [
        _draw_char_frame(0, cast_arm=True),
        _draw_char_frame(-1, cast_arm=True, hair_bob=1),
        _draw_char_frame(0, cast_arm=True),
    ]
    hurt_frames = [_draw_char_frame(1, hurt=True), _draw_char_frame(0, hurt=True)]
    dead_frames = [_draw_char_frame(dead=True)]

    anims = {
        "idle": idle_frames,
        "walk": walk_frames,
        "jump": jump_frames,
        "fall": fall_frames,
        "cast": cast_frames,
        "hurt": hurt_frames,
        "dead": dead_frames,
    }
    glow = [{"offset": [14, 12], "color": [120, 235, 225], "radius": 12}]
    png_path, json_path = save_sheet(
        "charaktere",
        "spielerin",
        anims,
        anchor=(11, 24),
        fps={"idle": 6.0, "walk": 8.0, "cast": 10.0, "hurt": 8.0},
        glow=glow,
        out_dir=out_dir,
    )
    return [png_path, json_path]


# ---------------------------------------------------------------------------
# Card B02: Klonita (klonita)
# ---------------------------------------------------------------------------


def build_klonita_sheet(out_dir: Path = ASSET_ROOT) -> list[Path]:
    """Build charaktere/klonita.{png,json} (Card B02)."""
    return build_figures("charaktere", COMPANION, out_dir)


# ---------------------------------------------------------------------------
# Card B03: Authority agents (agent_*)
# ---------------------------------------------------------------------------


def build_agent_sheets(out_dir: Path = ASSET_ROOT) -> list[Path]:
    """Build charaktere/agent_*.{png,json} and the council member (Card B03)."""
    return build_figures("charaktere", AGENTS, out_dir)


# ---------------------------------------------------------------------------
# Card B04: Evil selves & Ober-Cloita
# ---------------------------------------------------------------------------


def build_evil_and_hq_sheets(out_dir: Path = ASSET_ROOT) -> list[Path]:
    """Build charaktere/boese_* and ober_cloita sheets (Card B04)."""
    return build_figures("charaktere", EVIL, out_dir)


# ---------------------------------------------------------------------------
# Card B05: Workshop traders (npc_*)
# ---------------------------------------------------------------------------


def build_trader_sheets(out_dir: Path = ASSET_ROOT) -> list[Path]:
    """Build charaktere/npc_*.{png,json} (Card B05)."""
    return build_figures("charaktere", TRADERS, out_dir)
