"""Command-line interface. Run python -m habit_tracker --help."""
import argparse
import sqlite3
from datetime import datetime, timezone
from .repository import Repository
from .service import HabitService
from .analytics import all_habits, habits_by_period, longest_streak, longest_streak_all, current_status


def main(argv=None):
    """Parse commands, run the service and report friendly results."""
    parser = argparse.ArgumentParser(description="Track daily and weekly habits. All times use UTC.")
    parser.add_argument("--db", default="habits.db", help="SQLite path (default: habits.db)")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("create", help="Create a habit")
    add.add_argument("name"); add.add_argument("--task", required=True)
    add.add_argument("--period", choices=("daily", "weekly"), required=True)
    listing = sub.add_parser("list", help="List habits and current-period status")
    listing.add_argument("--period", choices=("daily", "weekly"))
    complete = sub.add_parser("complete", help="Check off a habit now")
    complete.add_argument("id", type=int)
    history = sub.add_parser("history", help="Show creation and completion timestamps")
    history.add_argument("id", type=int)
    delete = sub.add_parser("delete", help="Delete with interactive confirmation")
    delete.add_argument("id", type=int)
    analyse = sub.add_parser("analyse", help="Show longest streaks")
    group = analyse.add_mutually_exclusive_group()
    group.add_argument("--id", type=int); group.add_argument("--longest", action="store_true")
    sub.add_parser("seed-demo", help="Seed five sample habits into an empty database")
    args = parser.parse_args(argv)
    repository = None
    try:
        repository = Repository(args.db); service = HabitService(repository)
        if args.command == "create":
            habit = service.create(args.name, args.task, args.period)
            print(f"Created habit {habit.id}: {habit.name} ({habit.periodicity})")
        elif args.command == "complete":
            print(f"Completed habit {args.id} at {service.complete(args.id).isoformat()}")
        elif args.command == "history":
            habit = repository.get(args.id)
            print(f"{habit.name}: {habit.task}\nCreated: {habit.created_at.isoformat()}")
            for timestamp in habit.completions:
                print(f"Completed: {timestamp.isoformat()}")
            if not habit.completions:
                print("No completions yet.")
        elif args.command == "list":
            snapshot = repository.list()
            rows = habits_by_period(snapshot, args.period) if args.period else all_habits(snapshot)
            now = datetime.now(timezone.utc)
            for habit in rows:
                print(f"{habit.id}: {habit.name} [{habit.periodicity}] {current_status(habit, now)}")
            if not rows: print("No habits found.")
        elif args.command == "analyse":
            if args.longest:
                count, rows = longest_streak_all(repository.list())
                if not rows: print("Longest streak: 0 periods (no habits)")
            else:
                rows = (repository.get(args.id),) if args.id is not None else repository.list()
                if not rows: print("No habits found.")
            for habit in rows:
                unit = "days" if habit.periodicity == "daily" else "weeks"
                print(f"{habit.id}: {habit.name} - longest streak: {longest_streak(habit)} {unit}")
        elif args.command == "delete":
            habit = repository.get(args.id)
            answer = input(f"Delete {habit.name} and all completions? Type yes: ")
            if answer.strip().casefold() == "yes":
                service.delete(args.id); print("Habit deleted.")
            else: print("Deletion cancelled.")
        elif args.command == "seed-demo":
            print("Demo created: 5 habits, 82 completions." if service.seed_demo() else "Demo already seeded. No changes.")
        return 0
    except (ValueError, sqlite3.Error, EOFError) as error:
        print(f"Error: {error}")
        return 1
    finally:
        if repository is not None: repository.close()


if __name__ == "__main__":
    raise SystemExit(main())

