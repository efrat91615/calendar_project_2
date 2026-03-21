import logging
import pytest
from datetime import time, timedelta
from typing import List

from io_comp.models import CalendarEvent, TimeSlot, DayOfWeek
from io_comp.service import CalendarService, _to_minutes, _from_minutes
from io_comp.exceptions import InvalidDurationError
from io_comp.repository import CsvCalendarRepository


# --- Helpers / Fixtures ---

def make_event(person: str, start: str, end: str, day: DayOfWeek = None) -> CalendarEvent:
    return CalendarEvent(person=person, subject="", start=time.fromisoformat(start), end=time.fromisoformat(end), day_of_week=day)


def slot(start: str, end: str) -> TimeSlot:
    return TimeSlot(start=time.fromisoformat(start), end=time.fromisoformat(end))


class StubRepository:
    def __init__(self, events: List[CalendarEvent]) -> None:
        self._events = events

    def get_events(self) -> List[CalendarEvent]:
        return self._events


def service_with(*events: CalendarEvent) -> CalendarService:
    return CalendarService(StubRepository(list(events)))


# --- Unit: DayOfWeek ---

def test_day_of_week_from_str_valid():
    assert DayOfWeek.from_str("Monday") == DayOfWeek.MONDAY

def test_day_of_week_from_str_case_insensitive():
    assert DayOfWeek.from_str("monday") == DayOfWeek.MONDAY

def test_day_of_week_from_str_empty_returns_none():
    assert DayOfWeek.from_str("") is None

def test_day_of_week_from_str_invalid_raises():
    with pytest.raises(ValueError):
        DayOfWeek.from_str("Funday")


# --- Unit: _to_minutes / _from_minutes ---

def test_to_minutes_full_hour():
    assert _to_minutes(time(8, 0)) == 480


def test_to_minutes_with_minutes():
    assert _to_minutes(time(9, 30)) == 570


def test_from_minutes_round_trip():
    assert _from_minutes(570) == time(9, 30)


# --- Unit: _merge_intervals ---

def test_merge_intervals_empty():
    assert CalendarService._merge_intervals([]) == []


def test_merge_intervals_overlapping():
    assert CalendarService._merge_intervals([(480, 570), (540, 600)]) == [(480, 600)]


def test_merge_intervals_touching():
    assert CalendarService._merge_intervals([(480, 540), (540, 600)]) == [(480, 600)]


def test_merge_intervals_non_overlapping():
    assert CalendarService._merge_intervals([(480, 540), (600, 660)]) == [(480, 540), (600, 660)]


# --- Unit: TimeSlot ---

def test_timeslot_str():
    assert str(TimeSlot(time(9, 0), time(10, 30))) == "09:00 - 10:30"


# --- Unit: find_available_slots with day_of_week ---

def test_filter_by_day_excludes_other_day_events():
    # Monday event should be excluded when searching Tuesday
    svc = service_with(
        make_event("Alice", "08:00", "10:00", DayOfWeek.MONDAY),
    )
    result = svc.find_available_slots(["Alice"], timedelta(hours=1), DayOfWeek.TUESDAY)
    assert result == [slot("07:00", "19:00")]

def test_filter_by_day_includes_matching_day_events():
    svc = service_with(
        make_event("Alice", "08:00", "10:00", DayOfWeek.MONDAY),
    )
    result = svc.find_available_slots(["Alice"], timedelta(hours=1), DayOfWeek.MONDAY)
    assert slot("07:00", "08:00") in result

def test_no_day_filter_includes_all_events():
    # day=None means all days — both events apply
    svc = service_with(
        make_event("Alice", "08:00", "10:00", DayOfWeek.MONDAY),
        make_event("Alice", "12:00", "14:00", DayOfWeek.TUESDAY),
    )
    result = svc.find_available_slots(["Alice"], timedelta(hours=1), None)
    assert slot("07:00", "08:00") in result
    assert slot("10:00", "12:00") in result

def test_event_with_no_day_applies_to_every_day():
    # event without a day should block time on any requested day
    svc = service_with(
        make_event("Alice", "08:00", "10:00"),  # no day = every day
    )
    result = svc.find_available_slots(["Alice"], timedelta(hours=1), DayOfWeek.WEDNESDAY)
    assert slot("07:00", "08:00") in result
    assert all(s.start != time(8, 0) for s in result)


# --- Unit: find_available_slots ---

def test_no_events_returns_full_day():
    result = service_with().find_available_slots(["Alice"], timedelta(hours=1))
    assert result == [slot("07:00", "19:00")]


def test_fully_busy_returns_empty():
    svc = service_with(make_event("Alice", "07:00", "19:00"))
    assert svc.find_available_slots(["Alice"], timedelta(hours=1)) == []


def test_alice_and_jack_one_hour():
    svc = service_with(
        make_event("Alice", "08:00", "09:30"),
        make_event("Alice", "13:00", "14:00"),
        make_event("Alice", "16:00", "17:00"),
        make_event("Jack", "08:00", "08:50"),
        make_event("Jack", "09:00", "09:40"),
        make_event("Jack", "13:00", "14:00"),
        make_event("Jack", "16:00", "17:00"),
    )
    result = svc.find_available_slots(["Alice", "Jack"], timedelta(hours=1))
    assert result == [
        slot("07:00", "08:00"),
        slot("09:40", "13:00"),
        slot("14:00", "16:00"),
        slot("17:00", "19:00"),
    ]


def test_empty_person_list_returns_empty():
    svc = service_with(make_event("Alice", "08:00", "09:00"))
    assert svc.find_available_slots([], timedelta(hours=1)) == []


def test_invalid_duration_raises():
    with pytest.raises(InvalidDurationError):
        service_with().find_available_slots(["Alice"], timedelta(hours=0))


def test_unknown_person_treated_as_free_all_day():
    svc = service_with(make_event("Alice", "08:00", "09:00"))
    result = svc.find_available_slots(["Unknown"], timedelta(hours=1))
    assert result == [slot("07:00", "19:00")]


def test_large_person_list_uses_set_filtering():
    # 1000 unknown people — set lookup keeps this fast, result is full day
    people = [f"Person{i}" for i in range(1000)]
    result = service_with().find_available_slots(people, timedelta(hours=1))
    assert result == [slot("07:00", "19:00")]


# --- Integration: CsvCalendarRepository ---

def test_csv_repository_loads_events(tmp_path):
    csv_file = tmp_path / "calendar.csv"
    csv_file.write_text('Alice,"Morning",08:00,09:30\nJack,"Sales",09:00,09:40\n', encoding="utf-8")

    events = CsvCalendarRepository(str(csv_file)).get_events()

    assert len(events) == 2
    assert events[0] == CalendarEvent("Alice", "Morning", time(8, 0), time(9, 30))
    assert events[1] == CalendarEvent("Jack", "Sales", time(9, 0), time(9, 40))


def test_csv_repository_skips_invalid_row_and_logs_warning(tmp_path, caplog):
    csv_file = tmp_path / "calendar.csv"
    csv_file.write_text(
        'Alice,"Morning",08:00,09:30\n,"Bad",BADTIME,09:00\nJack,"Sales",09:00,09:40\n',
        encoding="utf-8",
    )

    with caplog.at_level(logging.WARNING):
        events = CsvCalendarRepository(str(csv_file)).get_events()

    assert len(events) == 2
    assert any("Skipping row" in m for m in caplog.messages)


def test_csv_repository_skips_row_with_end_before_start(tmp_path, caplog):
    csv_file = tmp_path / "calendar.csv"
    csv_file.write_text('Alice,"Bad",10:00,09:00\n', encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        events = CsvCalendarRepository(str(csv_file)).get_events()

    assert events == []
    assert any("Skipping row" in m for m in caplog.messages)


def test_csv_repository_raises_on_missing_file():
    from io_comp.exceptions import DataLoadError
    with pytest.raises(DataLoadError):
        CsvCalendarRepository("nonexistent.csv").get_events()
