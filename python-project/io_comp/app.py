"""Entry point for the calendar application."""
import logging
from datetime import timedelta
from typing import List, Optional

from io_comp.models import TimeSlot, DayOfWeek
from io_comp.repository import CsvCalendarRepository, IniWorkingHoursRepository
from io_comp.service import CalendarService

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

CSV_PATH = "resources/calendar.csv"
CONFIG_PATH = "resources/config.ini"


def find_available_slots(
    person_list: List[str],
    event_duration: timedelta,
    day_of_week: Optional[DayOfWeek] = None,
) -> List[TimeSlot]:
    """Public API: find available meeting slots for the given people and duration."""
    repository = CsvCalendarRepository(CSV_PATH)
    working_hours = IniWorkingHoursRepository(CONFIG_PATH).get_working_hours()
    service = CalendarService(repository, working_hours)
    return service.find_available_slots(person_list, event_duration, day_of_week)


def main() -> None:
    repository = CsvCalendarRepository(CSV_PATH)
    working_hours = IniWorkingHoursRepository(CONFIG_PATH).get_working_hours()
    service = CalendarService(repository, working_hours)

    use_all_people = True  # set to False to use a manual list
    people = service.get_all_people() if use_all_people else ["Alice", "Jack"]
    people_label = "all people" if use_all_people else ", ".join(people)

    duration = timedelta(hours=1)
    day = None  # set to DayOfWeek.MONDAY for a specific day

    logger.info("Checking availability for: %s", people_label)

    if day is not None:
        _print_slots_for_day(service, people, duration, day)
    else:
        for d in DayOfWeek:
            _print_slots_for_day(service, people, duration, d)


def _print_slots_for_day(
    service: CalendarService,
    people: List[str],
    duration: timedelta,
    day: DayOfWeek,
) -> None:
    slots = service.find_available_slots(people, duration, day)
    if not slots:
        logger.info("  %s: No available slots found.", day.value)
    else:
        logger.info("  %s:", day.value)
        for s in slots:
            logger.info("    * %s", s)


if __name__ == "__main__":
    main()
