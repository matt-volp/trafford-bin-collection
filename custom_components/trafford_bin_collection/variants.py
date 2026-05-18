from __future__ import annotations

from datetime import date
from .schedule import VariantSchedule

# ------------------------------------------------------------
# Update this file each year.
# Keep all dates / orders / exceptions here (single source of truth).
# ------------------------------------------------------------

# Bin orders depend only on Calendar A vs B
ORDER_BY_CALENDAR: dict[str, list[str]] = {
    "A": ["Blue", "Grey", "Black", "Grey"],
    "B": ["Grey", "Black", "Grey", "Blue"],
}

# Calendar year definitions per weekday
YEAR_BY_WEEKDAY: dict[str, dict] = {
    "Monday": {
        "weekday_int": 0,
        "start": date(2025, 11, 3),
        "end":   date(2026, 11, 30),
        "overrides": {},
    },
    "Tuesday": {
        "weekday_int": 1,
        "start": date(2025, 11, 4),
        "end":   date(2026, 11, 24),
        "overrides": {},
    },
    "Wednesday": {
        "weekday_int": 2,
        "start": date(2025, 11, 5),
        "end":   date(2026, 11, 25),
        "overrides": {},
    },
    "Friday": {
        "weekday_int": 4,
        "start": date(2025, 11, 7),
        "end":   date(2026, 11, 27),

        # Friday exceptions: collected the following day (Saturday)
        # Map scheduled Friday -> actual Saturday
        "overrides": {
            date(2025, 12, 26): date(2025, 12, 27),
            date(2026, 1, 2):   date(2026, 1, 3),
        },
    },
}

def get_variant_schedule(weekday: str, calendar: str) -> VariantSchedule:
    year_config = YEAR_BY_WEEKDAY[weekday]

    return VariantSchedule(
        start_date=year_config["start"],
        end_date=year_config["end"],
        weekday=year_config["weekday_int"],
        bin_order=ORDER_BY_CALENDAR[calendar],
        green_every_week=True,
        overrides=year_config["overrides"],
    )