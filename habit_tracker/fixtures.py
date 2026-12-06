"""Synthetic four-week fixtures matching the conception document."""
from datetime import datetime, timezone
from .model import Habit


def demo_habits():
    """Return five immutable habits covering 2-29 March 2026."""
    created = datetime(2026, 3, 2, tzinfo=timezone.utc)
    specs = (
        ("Read", "Read for 20 minutes", "daily", range(2, 30)),
        ("Walk", "Walk for 30 minutes", "daily", [d for d in range(2, 30) if d != 9]),
        ("Python", "Practise Python for 30 minutes", "daily", [d for d in range(2, 30) if (d-2) % 7 < 5]),
        ("Plan", "Plan the coming week", "weekly", [8, 15, 22, 29]),
        ("Spending", "Review personal spending", "weekly", [8, 22, 29]),
    )
    return tuple(Habit(i, name, task, period, created,
                       tuple(datetime(2026, 3, d, 18, tzinfo=timezone.utc) for d in days))
                 for i, (name, task, period, days) in enumerate(specs, 1))

