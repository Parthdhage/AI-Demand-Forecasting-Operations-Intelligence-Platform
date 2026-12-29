import unittest
from app import app

class WebTests(unittest.TestCase):
    def test_sample_forecast(self):
        response = app.test_client().get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Rolling-origin evaluation", response.data)
    def test_invalid_horizon(self):
        response = app.test_client().post("/", data={"horizon":"999"})
        self.assertEqual(response.status_code,400)

    def test_comparison_and_sample_download(self):
        from app import build_report, SAMPLE
        from src.main import read_sales
        report = build_report(read_sales(SAMPLE))
        self.assertEqual(len(report['alternative']), len(report['forecast']))
        self.assertAlmostEqual(report['total'], sum(row['quantity'] for row in report['forecast']), places=1)
        self.assertEqual(set(report['mae']), {'moving_average', 'seasonal_naive'})
        self.assertEqual(app.test_client().get('/sample.csv').status_code, 200)
