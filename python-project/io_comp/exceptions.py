class CalendarError(Exception):
    """Base exception for calendar application errors."""


class DataLoadError(CalendarError):
    """Raised when calendar data cannot be loaded."""


class InvalidDurationError(CalendarError):
    """Raised when the requested meeting duration is invalid."""
