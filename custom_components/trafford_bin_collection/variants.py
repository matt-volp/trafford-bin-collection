from __future__ import annotations

from datetime import date
from .schedule import VariantSchedule

# ------------------------------------------------------------
# Update this file each year.
# Keep all dates / orders / exceptions here (single source of truth).
#
# Source: Trafford "OTP Bin Calendar 2026-27" PDFs (MON/TUE/WED/THUR/FRI, A/B)
# https://www.trafford.gov.uk/sites/default/files/2026-10/
# ------------------------------------------------------------

# Bin orders depend only on Calendar A vs B
ORDER_BY_CALENDAR: dict[str, list[str]] = {
    "A": ["Blue", "Grey", "Black", "Grey"],
    "B": ["Grey", "Black", "Grey", "Blue"],
}

# Green bin and caddy collections are suspended 28 Dec 2026 - 3 Jan 2027,
# resuming the week of 4 Jan (Monday-Thursday calendars).
_GREEN_SUSPENDED_XMAS_2026 = {
    date(2026, 12, 28): None,  # Monday
    date(2026, 12, 29): None,  # Tuesday
    date(2026, 12, 30): None,  # Wednesday
    date(2026, 12, 31): None,  # Thursday
}

# Calendar year definitions per weekday
#   "overrides":          moved collections for the alternating bins, applying to both calendars
#   "calendar_overrides": moved collections for the alternating bins, per calendar (A/B)
#   "green_overrides":    moved (date) or cancelled (None) green bin/caddy collections
YEAR_BY_WEEKDAY: dict[str, dict] = {
    "Monday": {
        "weekday_int": 0,
        "start": date(2026, 11, 2),
        "end":   date(2027, 11, 29),
        "overrides": {},
        "green_overrides": _GREEN_SUSPENDED_XMAS_2026,
    },
    "Tuesday": {
        "weekday_int": 1,
        "start": date(2026, 11, 3),
        "end":   date(2027, 11, 30),
        "overrides": {},
        "green_overrides": _GREEN_SUSPENDED_XMAS_2026,
    },
    "Wednesday": {
        "weekday_int": 2,
        "start": date(2026, 11, 4),
        "end":   date(2027, 11, 24),
        "overrides": {},
        "green_overrides": _GREEN_SUSPENDED_XMAS_2026,
    },
    "Thursday": {
        "weekday_int": 3,
        "start": date(2026, 11, 5),
        "end":   date(2027, 11, 25),
        "overrides": {},
        "green_overrides": _GREEN_SUSPENDED_XMAS_2026,
    },
    "Friday": {
        "weekday_int": 4,
        "start": date(2026, 11, 6),
        "end":   date(2027, 11, 26),
        "overrides": {},
        # Christmas Day and New Year's Day fall on Fridays.
        "calendar_overrides": {
            # A: grey on Tuesday 29 Dec, blue on Sunday 3 Jan
            "A": {
                date(2026, 12, 25): date(2026, 12, 29),
                date(2027, 1, 1):   date(2027, 1, 3),
            },
            # B: blue on Wednesday 30 Dec, grey on Sunday 3 Jan
            "B": {
                date(2026, 12, 25): date(2026, 12, 30),
                date(2027, 1, 1):   date(2027, 1, 3),
            },
        },
        # Green bin/caddy: Monday 28 Dec instead of Christmas Day; none for New Year's Day
        "green_overrides": {
            date(2026, 12, 25): date(2026, 12, 28),
            date(2027, 1, 1):   None,
        },
    },
}

def get_variant_schedule(weekday: str, calendar: str) -> VariantSchedule:
    year_config = YEAR_BY_WEEKDAY[weekday]

    overrides = {
        **year_config.get("overrides", {}),
        **year_config.get("calendar_overrides", {}).get(calendar, {}),
    }

    return VariantSchedule(
        start_date=year_config["start"],
        end_date=year_config["end"],
        weekday=year_config["weekday_int"],
        bin_order=ORDER_BY_CALENDAR[calendar],
        green_every_week=True,
        overrides=overrides,
        green_overrides=year_config.get("green_overrides", {}),
    )
