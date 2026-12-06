"""Regression tests for domain rules, persistence, analytics and CLI."""
import contextlib
import io
import tempfile
import unittest
from dataclasses import replace, FrozenInstanceError
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
from habit_tracker.model import Habit, utc
from habit_tracker.fixtures import demo_habits
from habit_tracker import analytics as a
from habit_tracker.repository import Repository
from habit_tracker.service import HabitService
from habit_tracker.__main__ import main

T = datetime(2026, 3, 2, tzinfo=timezone.utc)


class AnalyticsTests(unittest.TestCase):
    def test_fixture_results(self):
        self.assertEqual([a.longest_streak(h) for h in demo_habits()], [28, 20, 5, 4, 2])

    def test_fixture_size(self):
        self.assertEqual(sum(len(h.completions) for h in demo_habits()), 82)

    def test_list(self):
        self.assertEqual(a.all_habits(demo_habits()), list(demo_habits()))

    def test_filters(self):
        self.assertEqual(len(a.habits_by_period(demo_habits(), 'daily')), 3)
        self.assertEqual(len(a.habits_by_period(demo_habits(), 'weekly')), 2)

    def test_invalid_filter(self):
        with self.assertRaises(ValueError): a.habits_by_period((), 'monthly')

    def test_overall(self):
        best, winners = a.longest_streak_all(demo_habits())
        self.assertEqual(best, 28); self.assertEqual([h.name for h in winners], ['Read'])

    def test_ties(self):
        habit = demo_habits()[0]
        self.assertEqual(len(a.longest_streak_all((habit, replace(habit, id=9, name='Other')))[1]), 2)

    def test_empty(self):
        self.assertEqual(a.longest_streak_all(()), (0, ()))
        self.assertEqual(a.longest_streak(replace(demo_habits()[0], completions=())), 0)

    def test_duplicates_unordered(self):
        habit = replace(demo_habits()[0], completions=(T+timedelta(days=1), T, T+timedelta(hours=1)))
        self.assertEqual(a.longest_streak(habit), 2)

    def test_missed_day(self):
        habit = replace(demo_habits()[0], completions=(T,T+timedelta(days=2)))
        self.assertEqual(a.longest_streak(habit), 1)

    def test_week_boundary(self):
        habit = replace(demo_habits()[3], completions=(T+timedelta(days=6, hours=23),T+timedelta(days=7)))
        self.assertEqual(a.longest_streak(habit), 2)

    def test_year_boundary(self):
        start = datetime(2025, 12, 31, tzinfo=timezone.utc)
        habit = Habit(1,'Test','Test','daily',start,(start,start+timedelta(days=1)))
        self.assertEqual(a.longest_streak(habit), 2)

    def test_week_year_boundary(self):
        start = datetime(2025,12,28,tzinfo=timezone.utc)
        habit = Habit(1,'Test','Test','weekly',start,(start,start+timedelta(days=1)))
        self.assertEqual(a.longest_streak(habit), 2)

    def test_pending_current_period(self):
        habit = replace(demo_habits()[0], completions=(T,))
        self.assertEqual(a.current_status(habit,T+timedelta(days=1)), 'pending')
        self.assertEqual(a.longest_streak(habit),1)

    def test_current_complete(self):
        self.assertEqual(a.current_status(demo_habits()[0],T+timedelta(hours=20)), 'complete')

    def test_timezone_normalisation(self):
        local = datetime(2026,3,3,1,tzinfo=timezone(timedelta(hours=5)))
        self.assertEqual(a.period_key(local,'daily'),T.date())

    def test_purity(self):
        original = demo_habits()
        a.longest_streak_all(original); a.habits_by_period(original,'daily')
        self.assertEqual(original,demo_habits())
        with self.assertRaises(FrozenInstanceError): original[0].name = 'Changed'


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)/'test.db'
        self.repo = Repository(self.path)
        self.service = HabitService(self.repo,lambda:T)

    def tearDown(self):
        self.repo.close(); self.temp.cleanup()

    def test_reopen(self):
        habit = self.service.create('Read','Read','daily'); self.service.complete(habit.id)
        self.repo.close(); self.repo = Repository(self.path)
        self.assertEqual(self.repo.get(habit.id).completions,(T,))

    def test_casefold_duplicate(self):
        self.service.create(' Read ','Read','daily')
        with self.assertRaises(ValueError): self.service.create('READ','Read','daily')
        self.assertEqual(len(self.repo.list()),1)

    def test_bad_period(self):
        with self.assertRaises(ValueError): self.service.create('Read','Read','yearly')

    def test_blank_fields(self):
        for name,task in [(' ', 'Read'),('Read',' ')]:
            with self.assertRaises(ValueError): self.service.create(name,task,'daily')

    def test_naive_time(self):
        with self.assertRaises(ValueError): utc(datetime(2026,3,2))

    def test_future_completion(self):
        habit = self.service.create('Read','Read','daily')
        with self.assertRaises(ValueError): self.repo.complete(habit.id,T+timedelta(seconds=1),T)
        self.assertEqual(self.repo.get(habit.id).completions,())

    def test_precreation_completion(self):
        habit = self.service.create('Read','Read','daily')
        with self.assertRaises(ValueError): self.repo.complete(habit.id,T-timedelta(seconds=1),T)

    def test_unknown_id(self):
        with self.assertRaises(ValueError): self.repo.get(99)

    def test_delete_cascades(self):
        habit = self.service.create('Read','Read','daily'); self.service.complete(habit.id)
        self.service.delete(habit.id)
        self.assertEqual(self.repo.list(),())
        self.assertEqual(self.repo.db.execute('SELECT COUNT(*) FROM completions').fetchone()[0],0)

    def test_seed_idempotent(self):
        self.assertTrue(self.service.seed_demo()); self.assertFalse(self.service.seed_demo())
        self.assertEqual(sum(len(h.completions) for h in self.repo.list()),82)

    def test_seed_protects_existing_data(self):
        self.service.create('Mine','My task','daily')
        with self.assertRaises(ValueError): self.service.seed_demo()
        self.assertEqual(self.repo.list()[0].name,'Mine')

    def test_seed_atomic_rollback(self):
        fixtures = demo_habits()
        with self.assertRaises(Exception): self.repo.seed((fixtures[0],fixtures[0]))
        self.assertEqual(self.repo.list(),())


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.path = str(Path(self.temp.name)/'cli.db')

    def tearDown(self): self.temp.cleanup()

    def run_cli(self,*args):
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream): code=main(['--db',self.path,*args])
        return code,stream.getvalue()

    def test_create_complete_analyse_history(self):
        self.assertEqual(self.run_cli('create','Read','--task','Read','--period','daily')[0],0)
        self.assertEqual(self.run_cli('complete','1')[0],0)
        self.assertIn('1 days',self.run_cli('analyse','--id','1')[1])
        self.assertIn('Completed:',self.run_cli('history','1')[1])

    def test_delete_confirm(self):
        self.run_cli('create','Read','--task','Read','--period','daily')
        with patch('builtins.input',return_value='yes'):
            self.assertIn('deleted',self.run_cli('delete','1')[1])
        self.assertIn('No habits',self.run_cli('list')[1])

    def test_delete_cancel(self):
        self.run_cli('create','Read','--task','Read','--period','daily')
        with patch('builtins.input',return_value='no'):
            self.assertIn('cancelled',self.run_cli('delete','1')[1])
        self.assertIn('Read',self.run_cli('list')[1])

    def test_unknown_error(self):
        code,output=self.run_cli('complete','99')
        self.assertEqual(code,1); self.assertIn('does not exist',output)

    def test_demo_commands(self):
        self.assertIn('82 completions',self.run_cli('seed-demo')[1])
        self.assertIn('28 days',self.run_cli('analyse','--longest')[1])
        listing=self.run_cli('list','--period','weekly')[1]
        self.assertIn('Plan',listing); self.assertNotIn('Read',listing)


if __name__ == '__main__': unittest.main()
