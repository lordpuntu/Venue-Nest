from datetime import date, time
import re


class ValidationError(ValueError):
    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.message = message
        self.field = field


def parse_date(value: str, field: str = "event_date") -> date:
    if not value or not isinstance(value, str):
        raise ValidationError(f"{field} is required in YYYY-MM-DD format.", field)
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValidationError(f"{field} must be a valid YYYY-MM-DD date.", field) from exc


def parse_time(value: str, field: str = "time") -> time:
    if not value or not isinstance(value, str):
        raise ValidationError(f"{field} is required in HH:MM format.", field)
    raw = value.strip()
    if len(raw) == 5:
        raw = f"{raw}:00"
    try:
        return time.fromisoformat(raw)
    except ValueError as exc:
        raise ValidationError(f"{field} must be a valid HH:MM (24-hour) time.", field) from exc


def require_positive_int(value, field: str, minimum: int = 1, maximum: int = 100000) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field} must be an integer.", field) from exc
    if parsed < minimum or parsed > maximum:
        raise ValidationError(f"{field} must be between {minimum} and {maximum}.", field)
    return parsed


def require_email(value: str) -> str:
    if not value or not isinstance(value, str):
        raise ValidationError("A valid email is required.", "email")
    email = value.strip().lower()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise ValidationError("Invalid email format.", "email")
    return email


def require_phone(value: str) -> str:
    if not value or not isinstance(value, str):
        raise ValidationError("A valid phone number is required.", "phone")
    cleaned = re.sub(r"[\s\-()]", "", value.strip())
    if not re.match(r"^\+?[1-9]\d{9,14}$", cleaned):
        raise ValidationError("Phone must contain 10-15 digits (optional leading +).", "phone")
    return cleaned


def validate_time_range(start_time: time, end_time: time) -> None:
    if start_time >= end_time:
        raise ValidationError("end_time must be after start_time.", "end_time")
