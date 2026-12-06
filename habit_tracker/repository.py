"""SQLite persistence with constraints, transactions and explicit closing."""
import sqlite3
from datetime import datetime
from .model import Habit, utc


class Repository:
    """Store habits and their timestamped completion events locally."""

    def __init__(self, path):
        """Connect to SQLite and initialize the database schema.
        Enable foreign key constraints and create the required tables
        and index if they do not already exist.
        """

        self.db = sqlite3.connect(str(path))

        # Enable cascading deletion of completion records when a habit is deleted.
        self.db.execute("PRAGMA foreign_keys = ON") 
        
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL CHECK(length(trim(name)) > 0),
                name_key TEXT NOT NULL UNIQUE,
                task TEXT NOT NULL CHECK(length(trim(task)) > 0),
                periodicity TEXT NOT NULL CHECK(periodicity IN ('daily', 'weekly')),
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS completions (
                id INTEGER PRIMARY KEY,
                habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
                completed_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS completion_habit ON completions(habit_id);
            CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)

    def close(self):
        """Release the database connection."""
        self.db.close()

    def _insert(self, name, task, periodicity, created_at):
        """Validate and insert a habit, returning its generated ID.
        The caller is responsible for managing the transaction."""

        name, task = name.strip(), task.strip()
        Habit(0, name, task, periodicity, created_at)
        cursor = self.db.execute(
            "INSERT INTO habits(name,name_key,task,periodicity,created_at) VALUES(?,?,?,?,?)",
            (name, name.casefold(), task, periodicity, utc(created_at).isoformat()))
        return cursor.lastrowid

    def create(self, name, task, periodicity, created_at):
        """Create one validated habit and commit atomically."""
        try:
            with self.db:
                identifier = self._insert(name, task, periodicity, created_at)
        except sqlite3.IntegrityError as error:
            raise ValueError("A habit with that name already exists.") from error
        return self.get(identifier)

    def get(self, identifier):
        """Load a snapshot or raise a readable unknown-ID error."""
        row = self.db.execute(
            "SELECT id,name,task,periodicity,created_at FROM habits WHERE id=?", (identifier,)).fetchone()
        if row is None:
            raise ValueError(f"Habit {identifier} does not exist.")
        history = tuple(datetime.fromisoformat(r[0]) for r in self.db.execute(
            "SELECT completed_at FROM completions WHERE habit_id=? ORDER BY completed_at,id", (identifier,)))
        return Habit(*row[:4], datetime.fromisoformat(row[4]), history)

    def list(self):
        """Load all habits in identifier order."""
        return tuple(self.get(r[0]) for r in self.db.execute("SELECT id FROM habits ORDER BY id").fetchall())

    def complete(self, identifier, completed_at, now):
        """Validate and append a completion within one transaction."""
        with self.db:
            timestamp = self.get(identifier).validate_completion(completed_at, now)
            self.db.execute("INSERT INTO completions(habit_id,completed_at) VALUES(?,?)",
                            (identifier, timestamp.isoformat()))
        return timestamp

    def delete(self, identifier):
        """Delete an existing habit and all associated completions."""
        with self.db:
            self.get(identifier)
            self.db.execute("DELETE FROM habits WHERE id=?", (identifier,))

    def seed(self, fixtures):
        """Seed once into an empty database, never overwrite user data."""
        with self.db:
            if self.db.execute("SELECT 1 FROM metadata WHERE key='demo_v1'").fetchone():
                return False
            if self.db.execute("SELECT 1 FROM habits LIMIT 1").fetchone():
                raise ValueError("Demo seeding requires an empty database. Choose --db demo.db.")
            for habit in fixtures:
                identifier = self._insert(habit.name, habit.task, habit.periodicity, habit.created_at)
                self.db.executemany("INSERT INTO completions(habit_id,completed_at) VALUES(?,?)",
                                    [(identifier, t.isoformat()) for t in habit.completions])
            self.db.execute("INSERT INTO metadata VALUES('demo_v1','1')")
        return True

