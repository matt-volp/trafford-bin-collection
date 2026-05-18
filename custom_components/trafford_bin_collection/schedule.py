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

    # Map scheduled date -> actual collection date (e.g. Friday -> Saturday)
    overrides: dict[date, date] = field(default_factory=dict)

def next_weekday_on_or_after(d: date, weekday: int) -> date:
    return d + timedelta(days=(weekday - d.weekday()) % 7)

def apply_override(schedule: VariantSchedule, scheduled: date) -> date:
    return schedule.overrides.get(scheduled, scheduled)

def calculate_next_collection_date(
    schedule: VariantSchedule,
    bin_type: str,
    today: date,
) -> date | None:
    """
    Returns the *actual* next collection date for the bin type, considering overrides.
    """
    if today > schedule.end_date:
        return None

    # Start from the next scheduled collection day (e.g. next Monday/Tuesday/etc)
    if today < schedule.start_date:
        scheduled = schedule.start_date
    else:
        scheduled = next_weekday_on_or_after(today, schedule.weekday)

    # Green is weekly
    if schedule.green_every_week and bin_type.lower() == "green":
        actual = apply_override(schedule, scheduled)
        return actual if actual <= schedule.end_date else None

    # Alternating bins: search forward week-by-week until we find the right bin
    while True:
        if scheduled > schedule.end_date:
            return None

        weeks_since_start = (scheduled - schedule.start_date).days // 7
        alternating_bin = schedule.bin_order[weeks_since_start % len(schedule.bin_order)]

        if bin_type == alternating_bin:
            actual = apply_override(schedule, scheduled)
            return actual if actual <= schedule.end_date else None

        scheduled += timedelta(days=7)