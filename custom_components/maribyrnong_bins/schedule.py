"""Work out what the next bin day is from a Schedule."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

from .api import Schedule


@dataclass(frozen=True)
class BinDay:
    """The upcoming bin day."""

    description: str
    day: str
    # Collection happens today.
    today: bool
    # Bins need to go out tonight, ready for tomorrow's collection.
    bins_out: bool
    # Every bin collected in the next 7 days, including general waste.
    bins: tuple[str, ...]


def next_bin_day(schedule: Schedule, today: date) -> BinDay | None:
    """Describe the next bin day, or None if nothing is scheduled."""
    window_end = today + timedelta(days=7)
    bins = tuple(
        collection.bin_type
        for collection in schedule.collections
        if today <= collection.date < window_end
    )
    if not bins:
        return None

    day = calendar.day_name[schedule.collection_day]
    collected_today = schedule.collection_day == today.weekday()
    bins_out = (schedule.collection_day - 1) % 7 == today.weekday()

    # General waste goes out every week, so only mention the alternating bins.
    extras = ", ".join(b.capitalize() for b in bins if b != "waste")
    when = "Tonight" if bins_out else "Today" if collected_today else day

    return BinDay(
        description=f"{when}: {extras}" if extras else when,
        day=day,
        today=collected_today,
        bins_out=bins_out,
        bins=bins,
    )
