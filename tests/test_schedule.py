"""Tests for working out the next bin day."""

from __future__ import annotations

from datetime import date

from custom_components.maribyrnong_bins.api import Collection, Schedule
from custom_components.maribyrnong_bins.schedule import next_bin_day

TUESDAY = 1
SUNDAY = 6


def schedule(collection_day: int, *collections: tuple[str, str]) -> Schedule:
    return Schedule(
        address=None,
        collection_day=collection_day,
        collections=tuple(
            Collection(date.fromisoformat(d), bin_type) for d, bin_type in collections
        ),
    )


TUESDAY_ORGANIC = schedule(
    TUESDAY,
    ("2026-12-01", "waste"),
    ("2026-12-01", "organic"),
    ("2026-12-08", "waste"),
    ("2026-12-08", "recycle"),
)

SUNDAY_RECYCLE = schedule(
    SUNDAY, ("2026-08-16", "waste"), ("2026-08-16", "recycle")
)


def test_nothing_scheduled():
    assert next_bin_day(schedule(TUESDAY), date(2026, 12, 1)) is None


def test_collected_today():
    result = next_bin_day(TUESDAY_ORGANIC, date(2026, 12, 1))
    assert result.description == "Today: Organic"
    assert result.today is True
    assert result.bins_out is False


def test_bins_out_tonight():
    result = next_bin_day(TUESDAY_ORGANIC, date(2026, 11, 30))
    assert result.description == "Tonight: Organic"
    assert result.today is False
    assert result.bins_out is True


def test_later_in_the_week_names_the_day():
    result = next_bin_day(TUESDAY_ORGANIC, date(2026, 11, 28))
    assert result.description == "Tuesday: Organic"
    assert result.day == "Tuesday"


def test_after_collection_looks_to_next_week():
    result = next_bin_day(TUESDAY_ORGANIC, date(2026, 12, 2))
    assert result.description == "Tuesday: Recycle"


def test_bins_include_general_waste():
    result = next_bin_day(TUESDAY_ORGANIC, date(2026, 12, 1))
    assert result.bins == ("waste", "organic")


def test_collections_beyond_a_week_are_ignored():
    result = next_bin_day(TUESDAY_ORGANIC, date(2026, 11, 30))
    assert "recycle" not in result.bins


def test_waste_only_week_shows_just_the_day():
    result = next_bin_day(
        schedule(TUESDAY, ("2026-12-01", "waste")), date(2026, 11, 28)
    )
    assert result.description == "Tuesday"


def test_sunday_collection_on_sunday():
    result = next_bin_day(SUNDAY_RECYCLE, date(2026, 8, 16))
    assert result.description == "Today: Recycle"


def test_sunday_collection_bins_out_on_saturday():
    result = next_bin_day(SUNDAY_RECYCLE, date(2026, 8, 15))
    assert result.description == "Tonight: Recycle"


def test_sunday_collection_from_midweek():
    result = next_bin_day(SUNDAY_RECYCLE, date(2026, 8, 11))
    assert result.description == "Sunday: Recycle"
