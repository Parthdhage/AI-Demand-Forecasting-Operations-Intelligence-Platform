from datetime import date, timedelta
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('forecast_demo', Path(__file__).resolve().parents[1] / 'src/main.py')
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

class ForecastTests(unittest.TestCase):
    def test_constant_history_has_zero_backtest_error(self):
        self.assertEqual(module.backtest([10] * 30, 7, 10)['moving_average_mae'], 0)

    def test_backtest_does_not_include_the_day_being_predicted(self):
        report = module.backtest([1, 1, 1, 100], 3, 1)
        self.assertEqual(report['moving_average_mae'], 99)

    def test_forecast_starts_after_the_last_observation(self):
        rows = [(date(2026, 1, 1) + timedelta(days=i), 10) for i in range(7)]
        self.assertEqual(module.forecast(rows, 7, 2), [(date(2026, 1, 8), 10), (date(2026, 1, 9), 10)])

    def test_missing_day_is_not_silently_filled(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'bad.csv'; path.write_text('date,quantity\n2026-01-01,2\n2026-01-03,3\n')
            with self.assertRaisesRegex(ValueError, 'consecutive'): module.read_sales(path)

    def test_nonfinite_and_negative_values_are_rejected(self):
        for value in ['nan', 'inf', '-1']:
            with tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / 'bad.csv'; path.write_text('date,quantity\n2026-01-01,' + value + '\n')
                with self.assertRaises(ValueError): module.read_sales(path)

    def test_too_little_history_is_explained(self):
        with self.assertRaisesRegex(ValueError, 'observations'): module.backtest([1], 7, 14)

if __name__ == '__main__': unittest.main()
