from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

from pc import main as board


class DepartureTests(unittest.TestCase):
    def test_prediction_then_schedule(self):
        self.assertEqual(board.get_departure_time({"predictedDepartureTime": 110, "departureTime": 100}), 110)
        self.assertEqual(board.get_departure_time({"predictedDepartureTime": None, "departureTime": 100}), 100)

    def test_merge_and_limit(self):
        def stop_data(times):
            return {
                "references": {"trips": {"trip": {"routeId": "route"}}, "routes": {"route": {"shortName": "1"}}},
                "stop_times": [{"tripId": "trip", "departureTime": t, "stopHeadsign": "Terminus"} for t in times],
            }

        with patch.object(board, "get_stop_times", side_effect=[stop_data([40, 20, 60]), stop_data([30, 50, 10])]):
            rows, _, _ = board.get_next_departures("fixture")
        self.assertEqual([row["departure_time"] for row in rows], [10, 20, 30, 40, 50])

    def test_demo_requires_no_requests_or_key(self):
        stdout = StringIO()
        with (
            patch("sys.argv", ["main.py", "--demo"]),
            patch.object(board, "get_next_departures", side_effect=AssertionError("unexpected network request")),
            redirect_stdout(stdout),
        ):
            board.main()
        self.assertIn("SAMPLE DATA", stdout.getvalue())
        self.assertIn("Kelenföld", stdout.getvalue())
