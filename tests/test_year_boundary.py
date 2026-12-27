import datetime as dt
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import compute


class WrappedYear(unittest.TestCase):
    def make_year(self, now, profile):
        # Dec 31 and Jan 1 are deliberately present in every dated dataset.
        days = ['2026-12-30', '2026-12-31', '2027-01-01']
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)
            data = {
                'profile': profile,
                'activities': [{'id': i, 'date': day, 'start_local': day + 'T09:00:00', 'sport': 'running',
                                'duration_s': 1800, 'distance_m': 5000} for i, day in enumerate(days, 1)],
                'daily': [{'date': day, 'steps': 10000} for day in days],
                'sleep': [{'date': day, 'sleep_seconds': 28800} for day in days],
                'vo2max': [{'date': day, 'value': 45} for day in days],
                'hrv': [{'date': day, 'value': 50} for day in days],
            }
            for name, value in data.items():
                (p / (name + '.json')).write_text(json.dumps(value))
            class FrozenDateTime(dt.datetime):
                @classmethod
                def now(cls, tz=None):
                    return now.astimezone(tz) if tz else now.replace(tzinfo=None)
            with patch.object(compute.dt, 'datetime', FrozenDateTime):
                return compute.Year(tmp)

    def check_days(self, y, expected):
        self.assertEqual([str(a['_day']) for a in y.acts], expected)
        for series in (y.daily, y.sleep, y.vo2, y.hrv):
            self.assertEqual([a['date'] for a in series], expected)

    def test_january_defaults_to_2026(self):
        y = self.make_year(dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc), {})
        self.assertEqual(y.year, 2026)
        self.assertEqual(str(y.end), '2026-12-31')
        self.check_days(y, ['2026-12-30', '2026-12-31'])

    def test_explicit_cutoff_cannot_cross_year(self):
        y = self.make_year(dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc),
                           {'year': 2026, 'end_date': '2027-01-02'})
        self.check_days(y, ['2026-12-30', '2026-12-31'])

    def test_pre_year_end_and_timezone(self):
        y = self.make_year(dt.datetime(2026, 12, 31, 1, tzinfo=dt.timezone.utc),
                           {'year': 2026, 'timezone': 'America/Los_Angeles', 'end_date': '2026-12-31'})
        self.assertEqual(str(y.end), '2026-12-30')
        self.check_days(y, ['2026-12-30'])

    def test_earlier_explicit_cutoff(self):
        y = self.make_year(dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc),
                           {'year': 2026, 'end_date': '2026-12-30'})
        self.check_days(y, ['2026-12-30'])

    def test_explicit_other_year(self):
        y = self.make_year(dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc), {'year': 2027})
        self.assertEqual(y.year, 2027)
        self.check_days(y, ['2027-01-01'])


if __name__ == '__main__':
    unittest.main()
