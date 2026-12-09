"""Safety mechanisms of the unattended card run (plan "Verbesserungen" 2026-12, phase 7)."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("kartenlauf", ROOT / "tools" / "kartenlauf.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["kartenlauf"] = module
    spec.loader.exec_module(module)
    return module


def test_full_check_blocks_a_merge_on_red(monkeypatch) -> None:
    k = _load()
    calls = []

    def fake_run(cmd, *, timeout=None, check=False):
        calls.append(cmd)
        return (1, "boom") if cmd == "pytest kaputt" else (0, "")

    monkeypatch.setattr(k, "run", fake_run)
    ok, out = k.full_check(argparse.Namespace(gesamt="pytest kaputt", gesamt_zeit=1))
    assert not ok and "Gesamtprüfung" in out
    ok, _ = k.full_check(argparse.Namespace(gesamt="", gesamt_zeit=1))
    assert ok
    assert any("ruff" in c for c in calls if isinstance(c, list))


def test_run_summary_lists_done_and_failed_cards(monkeypatch, tmp_path) -> None:
    k = _load()
    monkeypatch.setattr(k, "LOG_DIR", tmp_path)
    path = k.run_summary(
        [("A01", "fertig", 1, "", 120), ("A02", "gescheitert", 3, "Kartenzeit (90 min)", 5400)],
        "2 Karten in Folge gescheitert",
    )
    text = path.read_text(encoding="utf-8")
    assert "fertig: 1" in text and "nicht fertig: 1" in text
    assert "`A02` | gescheitert | 3 | 90.0 | Kartenzeit" in text
    assert "Lauf gestoppt: 2 Karten in Folge gescheitert" in text


def test_new_safety_options_have_defaults() -> None:
    k = _load()
    source = (ROOT / "tools" / "kartenlauf.py").read_text(encoding="utf-8")
    for option in ("--karten-zeit", "--gesamt", "--gesamt-zeit", "--max-fehler"):
        assert option in source
    assert callable(k.main)
