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
