"""
Lead finding continues from where the last run stopped, so two runs on the
same day search different cities (6 Dec: both searched the same slice).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

_spec = importlib.util.spec_from_file_location("bulk_find", ROOT / "scripts" / "bulk_find.py")
bulk_find = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bulk_find)

N = len(bulk_find.TARGET_POOL)


def test_second_run_same_day_gets_different_targets(tmp_path):
    cur = tmp_path / "find_cursor.json"
    start = bulk_find.load_cursor(20, cur)
    first = bulk_find.pick_targets(20, start)
    bulk_find.save_cursor(start + 20, cur)
    second = bulk_find.pick_targets(20, bulk_find.load_cursor(20, cur))
    assert not set(first) & set(second)


def test_interrupted_run_resumes_at_next_unsearched_target(tmp_path):
    cur = tmp_path / "find_cursor.json"
    bulk_find.save_cursor(7, cur)  # 7 targets done, then the run was stopped
    assert bulk_find.pick_targets(20, bulk_find.load_cursor(20, cur))[0] == bulk_find.TARGET_POOL[7]


def test_cursor_wraps_around_the_pool(tmp_path):
    cur = tmp_path / "find_cursor.json"
    bulk_find.save_cursor(N + 3, cur)
    assert bulk_find.load_cursor(20, cur) == 3
    assert bulk_find.pick_targets(20, N - 1)[:2] == [bulk_find.TARGET_POOL[-1], bulk_find.TARGET_POOL[0]]


def test_corrupt_cursor_falls_back_instead_of_crashing(tmp_path):
    cur = tmp_path / "find_cursor.json"
    cur.write_text("not json", encoding="utf-8")
    assert 0 <= bulk_find.load_cursor(20, cur) < N
