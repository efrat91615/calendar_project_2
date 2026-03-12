import pytest
from datetime import time, timedelta

from io_comp.app import (
    load_data,
    time_to_decimal,
    get_busy_intervals,
    find_free_slots,
    decimal_to_time,
    decimal_to_time_obj,
    get_all_people,
    find_available_slots,
)

def test_time_to_decimal_full_hour():
    assert time_to_decimal("08:00") == 8.0


def test_time_to_decimal_with_minutes():
    assert time_to_decimal("09:30") == 9.5


def test_time_to_decimal_irregular_minutes():
    assert time_to_decimal("09:40") == pytest.approx(9.6666666667)


def test_decimal_to_time_full_hour():
    assert decimal_to_time(8.0) == "08:00"


def test_decimal_to_time_half_hour():
    assert decimal_to_time(9.5) == "09:30"


def test_decimal_to_time_with_rounding():
    assert decimal_to_time(9.6666666667) == "09:40"


def test_decimal_to_time_obj_full_hour():
    assert decimal_to_time_obj(8.0) == time(8, 0)


def test_decimal_to_time_obj_with_minutes():
    assert decimal_to_time_obj(9.5) == time(9, 30)


def test_decimal_to_time_obj_with_rounding():
    assert decimal_to_time_obj(9.6666666667) == time(9, 40)


def test_get_busy_intervals_empty_when_no_matching_participants():
    events = [
        ["Alice", "Meeting", "08:00", "09:00"],
        ["Bob", "Call", "10:00", "11:00"],
    ]

    result = get_busy_intervals(events, ["Jack"])
    assert result == []


def test_get_busy_intervals_single_person_single_event():
    events = [
        ["Alice", "Meeting", "08:00", "09:30"],
    ]

    result = get_busy_intervals(events, ["Alice"])
    assert result == [[8.0, 9.5]]


def test_get_busy_intervals_filters_only_requested_participants():
    events = [
        ["Alice", "Meeting", "08:00", "09:00"],
        ["Bob", "Call", "09:00", "10:00"],
        ["Jack", "Review", "10:00", "11:00"],
    ]

    result = get_busy_intervals(events, ["Alice", "Jack"])
    assert result == [[8.0, 9.0], [10.0, 11.0]]


def test_get_busy_intervals_merges_overlapping_events():
    events = [
        ["Alice", "Meeting A", "08:00", "09:30"],
        ["Alice", "Meeting B", "09:00", "10:00"],
    ]

    result = get_busy_intervals(events, ["Alice"])
    assert result == [[8.0, 10.0]]


def test_get_busy_intervals_merges_touching_events():
    events = [
        ["Alice", "Meeting A", "08:00", "09:00"],
        ["Alice", "Meeting B", "09:00", "10:00"],
    ]

    result = get_busy_intervals(events, ["Alice"])
    assert result == [[8.0, 10.0]]


def test_get_busy_intervals_merges_multiple_people_together():
    events = [
        ["Alice", "Morning", "08:00", "09:30"],
        ["Jack", "Morning", "08:00", "08:50"],
        ["Jack", "Sales", "09:00", "09:40"],
    ]

    result = get_busy_intervals(events, ["Alice", "Jack"])
    assert len(result) == 1
    assert result[0][0] == pytest.approx(8.0)
    assert result[0][1] == pytest.approx(9.6666666667)


def test_find_free_slots_when_no_busy_intervals():
    result = find_free_slots([], duration=1.0, day_start=8.0, day_end=18.0)
    assert result == [[8.0, 18.0]]


def test_find_free_slots_when_day_fully_busy():
    result = find_free_slots([[8.0, 18.0]], duration=1.0, day_start=8.0, day_end=18.0)
    assert result == []


def test_find_free_slots_finds_gap_between_meetings():
    busy = [[8.0, 9.0], [10.0, 11.0]]
    result = find_free_slots(busy, duration=0.5, day_start=8.0, day_end=12.0)

    assert result == [[9.0, 10.0], [11.0, 12.0]]


def test_find_free_slots_ignores_gap_shorter_than_duration():
    busy = [[8.0, 9.5], [10.0, 12.0]]
    result = find_free_slots(busy, duration=1.0, day_start=8.0, day_end=12.0)

    assert result == []


def test_find_free_slots_detects_free_time_before_first_meeting():
    busy = [[10.0, 12.0]]
    result = find_free_slots(busy, duration=1.0, day_start=8.0, day_end=18.0)

    assert result == [[8.0, 10.0], [12.0, 18.0]]


def test_find_free_slots_detects_free_time_after_last_meeting():
    busy = [[8.0, 10.0]]
    result = find_free_slots(busy, duration=2.0, day_start=8.0, day_end=18.0)

    assert result == [[10.0, 18.0]]


def test_get_all_people_returns_all_unique_names():
    events = [
        ["Alice", "Meeting", "08:00", "09:00"],
        ["Jack", "Call", "09:00", "10:00"],
        ["Alice", "Review", "11:00", "12:00"],
    ]

    result = get_all_people(events)
    assert set(result) == {"Alice", "Jack"}


def test_load_data_reads_csv_and_strips_spaces(tmp_path):
    csv_content = """ Alice , Morning , 08:00 , 09:30
Jack, Sales ,09:00, 09:40
"""
    file_path = tmp_path / "calendar.csv"
    file_path.write_text(csv_content, encoding="utf-8")

    result = load_data(file_path)

    assert result == [
        ["Alice", "Morning", "08:00", "09:30"],
        ["Jack", "Sales", "09:00", "09:40"],
    ]
def test_find_available_slots_returns_start_times(monkeypatch):
    mock_events = [
        ["Alice", "Morning", "08:00", "09:30"],
        ["Jack", "Morning", "08:00", "08:50"],
        ["Jack", "Sales", "09:00", "09:40"],
    ]

    def fake_load_data(_):
        return mock_events

    monkeypatch.setattr("io_comp.app.load_data", fake_load_data)

    result = find_available_slots(["Alice", "Jack"], timedelta(hours=1))

    assert result == [time(7, 0), time(9, 40)]

def test_find_available_slots_returns_empty_list_when_no_slot(monkeypatch):
    mock_events = [
        ["Alice", "Work", "07:00", "19:00"],
        ["Jack", "Work", "07:00", "19:00"],
    ]

    def fake_load_data(_):
        return mock_events

    monkeypatch.setattr("io_comp.app.load_data", fake_load_data)

    result = find_available_slots(["Alice", "Jack"], timedelta(hours=1))

    assert result == []


def test_find_available_slots_uses_current_working_hours(monkeypatch):
    mock_events = [
        ["Alice", "Meeting", "09:00", "10:00"],
    ]

    def fake_load_data(_):
        return mock_events

    monkeypatch.setattr("io_comp.app.load_data", fake_load_data)

    result = find_available_slots(["Alice"], timedelta(hours=2))

    assert result == [time(7, 0), time(10, 0)]