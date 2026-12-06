# Habit Tracker

A local command-line application for tracking daily and weekly habits, developed in Python for the **DLBDSOOFPP01 – Object-Oriented and Functional Programming with Python** portfolio at IU International University of Applied Sciences.

The application allows users to create, complete, delete, and analyse habits through a command-line interface (CLI). It combines object-oriented programming, functional programming, and SQLite persistence.

The project includes five predefined habits, four weeks of synthetic tracking data, and an automated unit test suite.

## 1. Requirements and Installation

**Requirements:**
- Python 3.11 or later
- No external dependencies
- SQLite (included in the Python standard library)

The application has been tested using Python 3.12.14 on Linux.

Download or clone the repository and open a terminal in the project directory.

Check your Python version:

```bash
python --version
```

Display the available commands:

```bash
python -m habit_tracker --help
```

Run the unit tests:

```bash
python -m unittest discover -s tests -v
```

On macOS or Linux, use `python3` if `python` is unavailable. On Windows, `py -3` can be used instead.

A virtual environment is optional because the application uses only Python's standard library.

The database is created automatically when the application is first used. Its parent directory must exist and be writable.

### Opening the Project in a Terminal

**Windows:**

1. Download the repository using **Code → Download ZIP** on GitHub.
2. Extract the downloaded ZIP file.
3. Open the extracted project folder containing `README.md` and the `habit_tracker` directory.
4. Click the address bar in Windows File Explorer.
5. Type `cmd` and press Enter to open Command Prompt in the project directory.
6. Verify that Python is installed:

   ```bash
   python --version
   ```

7. Run the application:

   ```bash
   python -m habit_tracker --help
   ```

**macOS/Linux:**

Extract the downloaded ZIP file, open a terminal, and navigate to the project directory using `cd`. Use `python3` instead of `python` if necessary.

No IDE, Git installation, or virtual environment is required to run the application.


## 2. Demo Data

The application provides a demonstration dataset containing five predefined habits and four weeks of tracking history.

To initialize the demo database:

```bash
python -m habit_tracker --db demo.db seed-demo
```

List the predefined habits:

```bash
python -m habit_tracker --db demo.db list
```

Display weekly habits:

```bash
python -m habit_tracker --db demo.db list --period weekly
```

Analyse all habits:

```bash
python -m habit_tracker --db demo.db analyse
```

Analyse a specific habit:

```bash
python -m habit_tracker --db demo.db analyse --id 2
```

Display the longest streak across all habits:

```bash
python -m habit_tracker --db demo.db analyse --longest
```

View a habit's completion history:

```bash
python -m habit_tracker --db demo.db history 4
```

### Predefined Habits

The demonstration dataset contains 82 completion events covering **2–29 March 2026**.

| Habit | Longest Streak |
|---|---|
| Read | 28 days |
| Walk | 20 days |
| Python | 5 days |
| Plan | 4 weeks |
| Spending | 2 weeks |

All predefined habits were created at 00:00 UTC on 2 March 2026. Completion events occur at 18:00 UTC.

Missing days and weeks intentionally represent interrupted habits, allowing the analytics functionality to be tested.

The demonstration data is deterministic. Repeating `seed-demo` does not duplicate records. The command refuses to populate a nonempty database that has not already been initialized with the demo dataset.

## 3. Managing Habits

Users can create and manage their own habits using a separate SQLite database.

### Create a Habit

```bash
python -m habit_tracker --db habits.db create Stretch --task "Stretch for 10 minutes" --period daily
```

### List Habits

```bash
python -m habit_tracker --db habits.db list
```

### Complete a Habit

```bash
python -m habit_tracker --db habits.db complete 1
```

### View Completion History

```bash
python -m habit_tracker --db habits.db history 1
```

### Analyse a Habit

```bash
python -m habit_tracker --db habits.db analyse --id 1
```

### Delete a Habit

```bash
python -m habit_tracker --db habits.db delete 1
```

The application requests confirmation before permanently deleting a habit and its completion history.

The habit ID is assigned automatically when the habit is created. The examples above assume an empty database.

The `--db` option must appear before the subcommand. If it is omitted, the application uses `habits.db` in the current directory.

Data persists between sessions.

## 4. Habit Tracking Rules

The application applies the following rules:

- Habits can have daily or weekly periodicity.
- All timestamps are stored and interpreted in UTC.
- Daily periods begin at 00:00 UTC.
- Weekly periods begin on Monday at 00:00 UTC.
- The period in which a habit is created is eligible for completion.
- At least one completion event is required per period.
- Multiple completions within the same period count as one successful period for streak calculations.
- Missing an elapsed period interrupts the streak.
- An ongoing period is considered pending rather than missed.
- Historical longest streaks remain available even after inactivity.
- Habit names are unique after whitespace trimming and Unicode case-folding.
- Invalid names, tasks, periodicities, IDs, and completion timestamps are rejected.

The persistence layer rejects timezone-naive timestamps, future completion dates, and completion dates preceding habit creation.

The CLI records completions using the current time and does not provide a backdating command.

## 5. Software Architecture

The project separates responsibilities into independent Python modules.

| Module | Responsibility |
|---|---|
| `model.py` | Habit class and timestamp validation |
| `repository.py` | SQLite storage, database operations and transactions |
| `service.py` | Application logic and coordination |
| `analytics.py` | Functional habit analysis and streak calculations |
| `fixtures.py` | Predefined habits and synthetic completion data |
| `__main__.py` | Command-line interface using argparse |
| `test_tracker.py` | Automated unit tests |

### Object-Oriented Programming

The Habit class represents individual habits and their properties.

The application uses object-oriented principles to organize the domain model, persistence layer, and application operations.

### Functional Programming

The analytics module implements functions for filtering, analysing, and calculating habit streaks.

The main functions include:

- `all_habits`
- `habits_by_period`
- `longest_streak`
- `longest_streak_all`

Functional transformations use Python operations such as `map`, `filter`, and `reduce`.

The analytics functions operate on immutable snapshots without modifying stored data, reading the system clock, or performing database operations.

### Data Persistence

SQLite provides persistent storage of habits and completion events.

The database schema separates habit definitions from completion records and uses foreign-key constraints with cascading deletion.

## 6. Testing

The project includes **34 automated unit tests** implemented with Python's built-in `unittest` framework.

Run the tests using:

```bash
python -m unittest discover -s tests -v
```

The test suite covers:

- Habit creation and deletion
- Daily and weekly periods
- Completion history
- Streak calculations
- Missing periods
- Duplicate completion events
- Invalid inputs
- Database persistence
- Transaction rollback
- Analytics functions
- Command-line operations
- Demonstration dataset validation

Tests use temporary databases and an injectable UTC clock to ensure predictable and isolated execution.

The project uses `unittest` instead of the initially considered `pytest` framework to avoid external dependencies.

The test suite has been verified on Linux using Python 3.12.14. Windows and macOS instructions have not been independently tested.

## 7. Limitations and Future Improvements

Habit Tracker is designed as a local, single-user command-line application.

The current implementation does not include:

- Graphical user interface
- Automatic reminders or notifications
- Cloud synchronization
- User authentication
- Database encryption
- Undo functionality
- Local timezone configuration

Potential future improvements include a graphical interface, configurable notifications, and additional analytics.

Users should back up their databases while the application is closed. Databases containing personal tracking information should not be committed to public repositories.

## 8. Academic Project

This application was developed for the IU International University of Applied Sciences portfolio assignment:

**Course:** Object-Oriented and Functional Programming with Python  
**Course Code:** DLBDSOOFPP01  
**Project:** Habit Tracking Application

The project demonstrates the practical application of object-oriented programming, functional programming, persistent data storage, command-line interaction, automated testing, and software documentation.

The repository contains the Python source code, testing suite, and instructions necessary to install, execute, and evaluate the application.
