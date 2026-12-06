"""Immutable domain records and UTC timestamp validation."""
from dataclasses import dataclass
from datetime import datetime, timezone


def utc(value: datetime) -> datetime:
    """Require a timezone-aware datetime and normalize it to UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamps must include a timezone.")
    return value.astimezone(timezone.utc)


@dataclass(frozen=True)
class Habit:
    """A habit snapshot with an immutable completion history."""

    id: int
    name: str
    task: str
    periodicity: str
    created_at: datetime
    completions: tuple[datetime, ...] = ()

    def __post_init__(self):
        """Validate habit fields and normalize timestamps to UTC.
        Ensure the name and task are not empty, the periodicity is
        supported, and no completion predates habit creation."""

        if not self.name.strip() or not self.task.strip():
            raise ValueError("Name and task must not be empty.")
        if self.periodicity not in ("daily", "weekly"):
            raise ValueError("Period must be daily or weekly.")
        object.__setattr__(self, "created_at", utc(self.created_at))
        object.__setattr__(self, "completions", tuple(utc(t) for t in self.completions))
        if any(t < self.created_at for t in self.completions):
            raise ValueError("Completion cannot precede creation.")

    def validate_completion(self, completed_at: datetime, now: datetime) -> datetime:
        """Reject pre-creation and future events before persistence."""
        value = utc(completed_at)
        if value < self.created_at:
            raise ValueError("Completion cannot precede creation.")
        if value > utc(now):
            raise ValueError("Completion cannot be in the future.")
        return value

