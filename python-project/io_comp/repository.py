import configparser
import csv
import logging
from datetime import time
from typing import Protocol, List

from io_comp.exceptions import DataLoadError
from io_comp.models import CalendarEvent, WorkingHours

logger = logging.getLogger(__name__)

CSV_FIELDNAMES = ["person", "subject", "start", "end", "day_of_week"]


class CalendarRepository(Protocol):
    def get_events(self) -> List[CalendarEvent]:
        ...


class WorkingHoursRepository(Protocol):
    def get_working_hours(self) -> WorkingHours:
        ...


class IniWorkingHoursRepository:
    def __init__(self, file_path: str) -> None:
        self._file_path = file_path

    def get_working_hours(self) -> WorkingHours:
        """Load working hours from an INI config file."""
        try:
            config = configparser.ConfigParser()
            config.read(self._file_path)
            start = time.fromisoformat(config["working_hours"]["start"])
            end = time.fromisoformat(config["working_hours"]["end"])
            return WorkingHours(start=start, end=end)
        except (KeyError, ValueError) as e:
            raise DataLoadError(f"Failed to load working hours: {e}") from e


class CsvCalendarRepository:
    def __init__(self, file_path: str) -> None:
        self._file_path = file_path

    def get_events(self) -> List[CalendarEvent]:
        """Load calendar events from CSV, skipping invalid rows with a warning."""
        try:
            events = []
            with open(self._file_path, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f, fieldnames=CSV_FIELDNAMES)
                for line_num, row in enumerate(reader, start=1):
                    try:
                        events.append(CalendarEvent.from_dict(row))
                    except ValueError as e:
                        logger.warning("Skipping row %d: %s", line_num, e)
            return events
        except OSError as e:
            raise DataLoadError(f"Failed to load calendar data: {e}") from e
