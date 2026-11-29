import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
os.environ["HABITSTREAK_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from streaks import completion_rate, history_window, streaks  # noqa: E402

T = date(2026, 11, 29)  # a Sunday


def d(n):  # n days before T
    return T - timedelta(days=n)


class StreakTests(unittest.TestCase):
    def test_current_and_longest(self):
        self.assertEqual(streaks(set(), T), (0, 0))
        self.assertEqual(streaks({T, d(1), d(2)}, T), (3, 3))
        self.assertEqual(streaks({d(1), d(2)}, T), (2, 2))        # not done yet today: streak still alive
        self.assertEqual(streaks({d(2), d(3)}, T), (0, 2))        # missed yesterday: streak broken
        self.assertEqual(streaks({T, d(1), d(5), d(6), d(7), d(8)}, T), (2, 4))

    def test_rate_and_window(self):
        self.assertEqual(completion_rate({T}, T, since=T), 100)
        self.assertEqual(completion_rate({T, d(1)}, T, since=d(3)), 50)       # 2 of 4 days since creation
        self.assertEqual(completion_rate({d(40)}, T, since=d(60)), 0)         # outside the 30-day window
        w = history_window(T)
        self.assertEqual((w[0].weekday(), w[-1]), (0, T))
        self.assertEqual(len(w), 84)                                           # 11 full weeks + Mon..Sun


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.c = TestClient(app)
        self.today = datetime.now(timezone.utc).date()
        self.h = self.c.post("/api/habits", json={"name": "Run", "emoji": "🏃"}).json()

    def mark(self, day, done=True, hid=None):
        return self.c.put(f"/api/habits/{hid or self.h['id']}/days/{day}", json={"done": done})

    def test_check_in_builds_streak(self):
        self.assertEqual(self.h["current_streak"], 0)
        self.mark(self.today)
        r = self.mark(self.today - timedelta(days=1)).json()
        self.assertEqual((r["current_streak"], r["done_today"], r["total"]), (2, True, 2))
        r = self.mark(self.today, done=False).json()
        self.assertEqual((r["current_streak"], r["done_today"]), (1, False))   # grace until end of today
        self.assertEqual(self.mark(self.today).json()["history"][-1], {"date": self.today.isoformat(), "done": True})

    def test_idempotent_and_listed(self):
        self.mark(self.today); self.mark(self.today)
        row = next(h for h in self.c.get("/api/habits").json() if h["id"] == self.h["id"])
        self.assertEqual(row["total"], 1)

    def test_validation(self):
        future = self.today + timedelta(days=3)
        self.assertEqual(self.mark(future).status_code, 400)
        self.assertEqual(self.mark(self.today, hid=99999).status_code, 404)
        self.assertEqual(self.c.post("/api/habits", json={"name": "  "}).status_code, 400)
        self.assertEqual(self.c.post("/api/habits", json={"name": ""}).status_code, 422)
        self.assertEqual(self.c.get("/api/habits?today=2001-01-01").status_code, 400)
        self.assertEqual(self.c.put(f"/api/habits/{self.h['id']}/days/not-a-date", json={"done": True}).status_code, 422)

    def test_client_timezone_today(self):
        tomorrow = self.today + timedelta(days=1)  # a browser ahead of UTC
        self.assertEqual(self.mark(tomorrow).status_code, 400)  # the server alone says that is the future
        self.assertEqual(self.c.put(f"/api/habits/{self.h['id']}/days/{tomorrow}?today={tomorrow}", json={"done": True}).json()["done_today"], True)

    def test_delete_cascades(self):
        self.mark(self.today)
        self.assertEqual(self.c.delete(f"/api/habits/{self.h['id']}").status_code, 200)
        self.assertEqual(self.c.delete(f"/api/habits/{self.h['id']}").status_code, 404)


if __name__ == "__main__":
    unittest.main()
