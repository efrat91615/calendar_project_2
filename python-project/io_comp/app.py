"""
This is the App entry point
"""
import csv
from datetime import time, timedelta
from typing import List


def load_data(file_path):
    all_events = []
    with open(file_path, mode='r', encoding='utf-8') as file:
        reader = csv.reader(file)
        for row in reader:
            clean_row = [item.strip() for item in row]
            all_events.append(clean_row)
    return all_events


def time_to_decimal(time_str):
    hours, minutes = map(int, time_str.split(':'))
    return hours + (minutes / 60)


def get_busy_intervals(all_events, participants):
    raw_busy = []
    for event in all_events:
        name, subject, start_time, end_time = event
        if name in participants:
            raw_busy.append([time_to_decimal(start_time), time_to_decimal(end_time)])

    if not raw_busy:
        return []

    raw_busy.sort()

    merged_busy = []
    current_start, current_end = raw_busy[0]

    for next_start, next_end in raw_busy[1:]:
        if next_start <= current_end:
            current_end = max(current_end, next_end)
        else:
            merged_busy.append([current_start, current_end])
            current_start, current_end = next_start, next_end

    merged_busy.append([current_start, current_end])
    return merged_busy


def find_free_slots(merged_busy, duration, day_start, day_end):
    free_slots = []
    current_time = day_start
    for b_start, b_end in merged_busy:
        if b_start - current_time >= duration:
            free_slots.append([current_time, b_start])
        current_time = max(current_time, b_end)

    if day_end - current_time >= duration:
        free_slots.append([current_time, day_end])
    return free_slots


def decimal_to_time(decimal_val):
    hours = int(decimal_val)
    minutes = int(round((decimal_val - hours) * 60))

    if minutes == 60:
        hours += 1
        minutes = 0

    return f"{hours:02d}:{minutes:02d}"


def decimal_to_time_obj(decimal_val):
    hours = int(decimal_val)
    minutes = int(round((decimal_val - hours) * 60))

    if minutes == 60:
        hours += 1
        minutes = 0

    return time(hour=hours, minute=minutes)


def get_all_people(all_events):
    return list(set(event[0] for event in all_events))


def find_available_slots(person_list: List[str], event_duration: timedelta) -> List[time]:
    """
    Find all available time slots for a meeting with the given people and duration.

    Args:
        person_list: List of person names who should attend the meeting
        event_duration: Duration of the desired meeting

    Returns:
        List of start times when all persons are available
    """
    all_events = load_data('resources/calendar.csv')
    duration_hours = event_duration.total_seconds() / 3600
    day_start = 7.0
    day_end = 19.0

    busy_list = get_busy_intervals(all_events, person_list)
    available_slots = find_free_slots(busy_list, duration_hours, day_start, day_end)

    start_times = []
    for slot in available_slots:
        start_times.append(decimal_to_time_obj(slot[0]))

    return start_times


def main():
    all_events = load_data('resources/calendar.csv')
    check_everyone = False

    if check_everyone:
        people_to_meet = get_all_people(all_events)
    else:
        # choose participants
        people_to_meet = ["Alice", "Jack"]

    duration = timedelta(hours=2)

    group_name = "EVERYONE" if check_everyone else ", ".join(people_to_meet)
    print(f"--- Checking availability for: {group_name} ---")

    available_start_times = find_available_slots(people_to_meet, duration)

    if available_start_times:
        print(f"Found {len(available_start_times)} available slots:")
        for start_time in available_start_times:
            print(f" * Starting at {start_time.strftime('%H:%M')}")
    else:
        print("No available slots found where everyone is free.")


if __name__ == "__main__":
    main()



