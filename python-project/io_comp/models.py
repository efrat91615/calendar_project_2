from __future__ import annotations
from dataclasses import dataclass
from datetime import time
from enum import Enum
from typing import Optional


class DayOfWeek(Enum):
    SUNDAY = "Sunday"
    MONDAY = "Monday"
    TUESDAY = "Tuesday"
    WEDNESDAY = "Wednesday"
    THURSDAY = "Thursday"
    FRIDAY = "Friday"
    SATURDAY = "Saturday"

    @staticmethod
    def from_str(value: Optional[str]) -> Optional["DayOfWeek"]:
        """Parse a day name case-insensitively. Returns None if empty or unrecognized."""
        if not value or not value.strip():
            return None
        for day in DayOfWeek:
            if day.value.lower() == value.strip().lower():
                return day
        raise ValueError(f"Unknown day: '{value.strip()}'")

@dataclass(frozen=True)
class CalendarEvent:
    person: str
    subject: str
    start: time
    end: time
    day_of_week: Optional[DayOfWeek] = None  # None means every day

    @classmethod
    def from_dict(cls, row: dict) -> "CalendarEvent":
        """Parse and validate a CSV row dict. Raises ValueError if the row is invalid."""
        try:
            person = row["person"].strip()
            subject = row["subject"].strip()
            start = time.fromisoformat(row["start"].strip())
            end = time.fromisoformat(row["end"].strip())
            day_of_week = DayOfWeek.from_str(row.get("day_of_week", ""))
            if not person:
                raise ValueError("person is empty")
            if end <= start:
                raise ValueError(f"end {end} is not after start {start}")
            return cls(person=person, subject=subject, start=start, end=end, day_of_week=day_of_week)
        except (KeyError, ValueError) as e:
            raise ValueError(str(e)) from e


@dataclass(frozen=True)
class TimeSlot:
    start: time
    end: time

    def __str__(self) -> str:
        return f"{self.start.strftime('%H:%M')} - {self.end.strftime('%H:%M')}"


@dataclass(frozen=True)
class WorkingHours:
    start: time
    end: time

    @staticmethod
    def default() -> "WorkingHours":
        return WorkingHours(start=time(7, 0), end=time(19, 0))
