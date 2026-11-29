"""Schedule tests that run without Home Assistant installed.

    python -m pytest tests
"""
from __future__ import annotations

import importlib.util
import sys
import types
from datetime import date
from pathlib import Path

import pytest

# Load schedule.py / variants.py without running the package __init__ (which imports HA)
_PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "trafford_bin_collection"
_pkg = types.ModuleType("tbc")
_pkg.__path__ = [str(_PKG_DIR)]
sys.modules["tbc"] = _pkg
for _name in ("schedule", "variants"):
    _spec = importlib.util.spec_from_file_location(f"tbc.{_name}", _PKG_DIR / f"{_name}.py")
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[f"tbc.{_name}"] = _mod
    _spec.loader.exec_module(_mod)

from tbc.schedule import calculate_next_collection_date  # noqa: E402
from tbc.variants import YEAR_BY_WEEKDAY, get_variant_schedule  # noqa: E402


def nxt(weekday: str, calendar: str, bin_type: str, today: date) -> date | None:
    return calculate_next_collection_date(get_variant_schedule(weekday, calendar), bin_type, today)


@pytest.mark.parametrize("weekday", list(YEAR_BY_WEEKDAY))
def test_start_and_end_fall_on_collection_day(weekday):
    cfg = YEAR_BY_WEEKDAY[weekday]
    assert cfg["start"].weekday() == cfg["weekday_int"]
    assert cfg["end"].weekday() == cfg["weekday_int"]


@pytest.mark.parametrize(
    "bin_type, expected",
    [
        ("Grey", date(2026, 12, 2)),
        ("Black", date(2026, 12, 9)),
        ("Blue", date(2026, 12, 23)),
        ("Green", date(2026, 12, 2)),
    ],
)
def test_wednesday_b_after_old_rota_ended(bin_type, expected):
    # The case from the bug report: Wednesday B on 29 Nov 2026
    assert nxt("Wednesday", "B", bin_type, date(2026, 11, 29)) == expected


def test_collection_day_itself_counts():
    assert nxt("Wednesday", "B", "Grey", date(2026, 12, 2)) == date(2026, 12, 2)


def test_green_suspended_over_christmas_mon_to_thu():
    assert nxt("Wednesday", "A", "Green", date(2026, 12, 24)) == date(2027, 1, 6)
    assert nxt("Monday", "B", "Green", date(2026, 12, 22)) == date(2027, 1, 4)
    assert nxt("Thursday", "A", "Green", date(2026, 12, 25)) == date(2027, 1, 7)
    # Alternating bins still collected that week
    assert nxt("Wednesday", "B", "Grey", date(2026, 12, 24)) == date(2026, 12, 30)


def test_friday_christmas_moves():
    # 25 Dec slot: green Mon 28 Dec; grey Tue 29 Dec (A) / blue Wed 30 Dec (B)
    assert nxt("Friday", "A", "Green", date(2026, 12, 26)) == date(2026, 12, 28)
    assert nxt("Friday", "A", "Grey", date(2026, 12, 26)) == date(2026, 12, 29)
    assert nxt("Friday", "B", "Blue", date(2026, 12, 26)) == date(2026, 12, 30)
    # 1 Jan slot: blue (A) / grey (B) on Sunday 3 Jan, no green that week
    assert nxt("Friday", "A", "Blue", date(2026, 12, 30)) == date(2027, 1, 3)
    assert nxt("Friday", "B", "Grey", date(2026, 12, 31)) == date(2027, 1, 3)
    assert nxt("Friday", "A", "Green", date(2026, 12, 29)) == date(2027, 1, 8)
    # Normal service resumes
    assert nxt("Friday", "A", "Grey", date(2027, 1, 4)) == date(2027, 1, 8)


def test_nothing_after_rota_ends():
    for weekday, cfg in YEAR_BY_WEEKDAY.items():
        day_after = date.fromordinal(cfg["end"].toordinal() + 1)
        for b in ("Green", "Grey", "Black", "Blue"):
            assert nxt(weekday, "A", b, day_after) is None


from tbc.schedule import active_notices  # noqa: E402


def notices(weekday: str, calendar: str, today: date) -> list[str]:
    return active_notices(get_variant_schedule(weekday, calendar), today)


def test_no_notices_in_a_normal_week():
    for weekday in YEAR_BY_WEEKDAY:
        for cal in ("A", "B"):
            assert notices(weekday, cal, date(2026, 12, 1)) == []
            assert notices(weekday, cal, date(2027, 3, 29)) == []


def test_green_suspension_notice_window_mon_to_thu():
    assert notices("Wednesday", "B", date(2026, 12, 20)) == []
    assert len(notices("Wednesday", "B", date(2026, 12, 21))) == 1
    assert "No green bin" in notices("Monday", "A", date(2027, 1, 3))[0]
    assert notices("Thursday", "A", date(2027, 1, 4)) == []


def test_friday_notices_are_calendar_specific():
    a = notices("Friday", "A", date(2026, 12, 26))
    b = notices("Friday", "B", date(2026, 12, 26))
    assert len(a) == 2 and len(b) == 2  # Christmas and New Year both in view
    assert "grey bin on Tuesday 29 December" in a[0]
    assert "blue bin on Wednesday 30 December" in b[0]
    assert notices("Friday", "A", date(2027, 1, 2)) == [a[1]]
    assert notices("Friday", "B", date(2027, 1, 4)) == []
