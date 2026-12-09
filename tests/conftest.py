"""Shared test setup."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _default_materials():
    """Entering a universe activates its material set and may exclude loot blocks: give
    every later test the defaults back (the module-level material ids in other tests
    depend on it, see the CI failure of 2026-12-09)."""
    yield
    from src import materials as mat
    from src.loot import set_excluded_blocks

    mat.activate(mat.DEFAULT_SET)
    set_excluded_blocks(())
