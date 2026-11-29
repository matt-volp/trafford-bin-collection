from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

@dataclass(frozen=True)
class VariantSchedule:
    start_date: date
    end_date: date
    weekday: int  # Monday=0 ... Sunday=6
    bin_order: list[str]
    green_every_week: bool = True

    # Alternating bins (Black/Grey/Blue): scheduled date -> actual collection date
    # (e.g. Christmas Day Friday -> following Tuesday)
    overrides: dict[date, date] = field(default_factory=dict)

    # Green bin/caddy: scheduled date -> actual date, or None if not collected that week
    green_overrides: dict[date, date | None] = field(default_factory=dict)

    # Explanations of schedule changes, shown by the Collection Change sensor
    notices: tuple[CollectionNotice, ...] = ()

@dataclass(frozen=True)
class CollectionNotice:
    start: date  # first day affected
    end: date    # last day affected
    message: str

# Show a notice this many days before the first affected day
NOTICE_LEAD_DAYS = 7

def active_notices(schedule: VariantSchedule, today: date) -> list[str]:
    """Messages for changes starting within NOTICE_LEAD_DAYS, or still in effect."""
    return [
        n.message
        for n in schedule.notices
        if n.start - timedelta(days=NOTICE_LEAD_DAYS) <= today <= n.end
    ]

def next_weekday_on_or_after(d: date, weekday: int) -> date:
    return d + timedelta(days=(weekday - d.weekday()) % 7)

def apply_override(schedule: VariantSchedule, scheduled: date) -> date:
    return schedule.overrides.get(scheduled, scheduled)

def alternating_bin_for(schedule: VariantSchedule, scheduled: date) -> str:
    weeks_since_start = (scheduled - schedule.start_date).days // 7
    return schedule.bin_order[weeks_since_start % len(schedule.bin_order)]

def calculate_next_collection_date(
    schedule: VariantSchedule,
    bin_type: str,
    today: date,
) -> date | None:
    """
    Returns the *actual* next collection date for the bin type, considering overrides.
    """
    is_green = schedule.green_every_week and bin_type.lower() == "green"

    # Start a week back: an override can move last week's slot to a later day
    # (e.g. Friday 25 Dec -> Tuesday 29 Dec), which may still be in the future.
    scheduled = next_weekday_on_or_after(
        max(schedule.start_date, today - timedelta(days=7)), schedule.weekday
    )

    while scheduled <= schedule.end_date:
        if is_green:
            actual = schedule.green_overrides.get(scheduled, scheduled)
        elif alternating_bin_for(schedule, scheduled) == bin_type:
            actual = apply_override(schedule, scheduled)
        else:
            actual = None

        if actual is not None and actual >= today:
            return actual

        scheduled += timedelta(days=7)

    return None
