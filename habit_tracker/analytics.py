"""Pure analytics functions: no clock reads, database access or mutation."""
from datetime import timedelta
from functools import reduce
from .model import utc


def all_habits(snapshot):
    """Return all tracked habits as a fresh list."""
    return list(snapshot)


def habits_by_period(snapshot, periodicity):
    """Return habits matching one supported periodicity."""
    if periodicity not in ("daily", "weekly"):
        raise ValueError("Period must be daily or weekly.")
    return list(filter(lambda h: h.periodicity == periodicity, snapshot))


def period_key(timestamp, periodicity):
    """Map a UTC timestamp to a calendar day or Monday week-start date."""
    if periodicity not in ("daily", "weekly"):
        raise ValueError("Period must be daily or weekly.")
    day = utc(timestamp).date()
    return day if periodicity == "daily" else day - timedelta(days=day.weekday())


def longest_streak(habit):
    """Count the longest run of distinct adjacent completed periods."""
    periods = sorted(set(map(lambda t: period_key(t, habit.periodicity), habit.completions)))
    step = timedelta(days=1 if habit.periodicity == "daily" else 7)

    def accumulate(state, current):
        previous, run, best = state
        run = run + 1 if previous is not None and current - previous == step else 1
        return current, run, max(best, run)

    return reduce(accumulate, periods, (None, 0, 0))[2]


def longest_streak_all(snapshot):
    """Return the largest period count and all tied habits, keeping their units."""
    rows = tuple((h, longest_streak(h)) for h in snapshot)
    best = max((count for _, count in rows), default=0)
    return best, tuple(h for h, count in rows if count == best)


def current_status(habit, now):
    """Report the current eligible period without treating it as already missed."""
    now = utc(now)
    if now < habit.created_at:
        return "not started"
    completed = {period_key(t, habit.periodicity) for t in habit.completions if t <= now}
    return "complete" if period_key(now, habit.periodicity) in completed else "pending"

