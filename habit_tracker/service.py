"""Application coordination with an injectable clock for tests."""
from datetime import datetime, timezone
from .fixtures import demo_habits


class HabitService:
    """Coordinate user operations without mixing analytics and persistence."""

    def __init__(self, repository, clock=None):
        self.repository = repository
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def create(self, name, task, periodicity):
        """Use the clock to timestamp a new habit."""
        return self.repository.create(name, task, periodicity, self.clock())

    def complete(self, identifier):
        """Check off a habit at the current UTC time."""
        now = self.clock()
        return self.repository.complete(identifier, now, now)

    def delete(self, identifier):
        """Remove the habit after the interface has obtained confirmation."""
        self.repository.delete(identifier)

    def seed_demo(self):
        """Load the deterministic synthetic data once."""
        return self.repository.seed(demo_habits())

