from datetime import time, timedelta
from typing import List, Optional

from io_comp.models import CalendarEvent, WorkingHours, TimeSlot, DayOfWeek
from io_comp.repository import CalendarRepository
from io_comp.exceptions import InvalidDurationError


def _to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _from_minutes(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


class CalendarService:
    def __init__(self, repository: CalendarRepository, working_hours: WorkingHours = None) -> None:
        self._repository = repository
        self._working_hours = working_hours or WorkingHours.default()

    def get_all_people(self) -> List[str]:
        """Return all unique person names from the repository."""
        return list({e.person for e in self._repository.get_events()})

    def find_available_slots(
        self,
        person_list: List[str],
        event_duration: timedelta,
        day_of_week: Optional[DayOfWeek] = None,
    ) -> List[TimeSlot]:
        """Find all time slots where all persons are free for the given duration.

        Args:
            person_list: Names of required attendees.
            event_duration: Desired meeting length.
            day_of_week: If provided, only consider events on that day (or events with no day).
                         If None, consider all events regardless of day.

        Returns:
            Sorted list of TimeSlot objects (start + end) where everyone is free.

        Raises:
            InvalidDurationError: If duration is non-positive or exceeds the working day.
        """
        duration_minutes = int(event_duration.total_seconds() // 60)
        day_start_m = _to_minutes(self._working_hours.start)
        day_end_m = _to_minutes(self._working_hours.end)

        if duration_minutes <= 0 or duration_minutes > (day_end_m - day_start_m):
            raise InvalidDurationError(f"Invalid duration: {event_duration}")

        if not person_list:
            return []

        participants = set(person_list)
        events: List[CalendarEvent] = self._repository.get_events()

        busy = sorted(
            (_to_minutes(e.start), _to_minutes(e.end))
            for e in events
            if e.person in participants and self._event_applies(e, day_of_week)
        )

        merged = self._merge_intervals(busy)
        return self._free_slots(merged, duration_minutes, day_start_m, day_end_m)

    @staticmethod
    def _event_applies(event: CalendarEvent, day_of_week: Optional[DayOfWeek]) -> bool:
        """Return True if the event should be counted for the given day.

        An event applies if:
        - It has no specific day (applies every day), OR
        - Its day matches the requested day.
        If no day is requested (None), all events apply.
        """
        if day_of_week is None:
            return True
        return event.day_of_week is None or event.day_of_week == day_of_week

    @staticmethod
    def _merge_intervals(intervals: List[tuple]) -> List[tuple]:
        """Merge overlapping or touching intervals. O(n log n)."""
        if not intervals:
            return []
        merged = [intervals[0]]
        for start, end in intervals[1:]:
            if start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        return merged

    @staticmethod
    def _free_slots(busy: List[tuple], duration: int, day_start: int, day_end: int) -> List[TimeSlot]:
        """Return TimeSlot objects for free windows that fit the required duration."""
        slots = []
        cursor = day_start
        for b_start, b_end in busy:
            if b_start - cursor >= duration:
                slots.append(TimeSlot(start=_from_minutes(cursor), end=_from_minutes(b_start)))
            cursor = max(cursor, b_end)
        if day_end - cursor >= duration:
            slots.append(TimeSlot(start=_from_minutes(cursor), end=_from_minutes(day_end)))
        return slots
