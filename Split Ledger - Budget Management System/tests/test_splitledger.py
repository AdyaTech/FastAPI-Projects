import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
os.environ["SPLITLEDGER_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from settle import settle_up, split_equal  # noqa: E402


class SettleTests(unittest.TestCase):
    def test_split_equal_keeps_every_paisa(self):
        shares = split_equal(10000, [1, 2, 3])
        self.assertEqual(sum(shares.values()), 10000)
        self.assertEqual(sorted(shares.values()), [3333, 3333, 3334])

    def test_settle_up_clears_everyone_in_few_payments(self):
        balances = {1: 7000, 2: -3000, 3: -4000, 4: 0}
        pays = settle_up(balances)
        self.assertLessEqual(len(pays), 3)
        net = dict(balances)
        for p in pays:
            net[p["from"]] += p["amount"]
            net[p["to"]] -= p["amount"]
        self.assertTrue(all(v == 0 for v in net.values()))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.c = TestClient(app)
        self.g = self.c.post("/api/groups", json={"name": "Trip", "members": ["A", "B", "C"]}).json()
        self.ids = [m["id"] for m in self.g["members"]]

    def test_equal_split_and_balances(self):
        a, b, c = self.ids
        g = self.c.post(f"/api/groups/{self.g['id']}/expenses", json={"description": "Hotel", "amount": 900, "paid_by": a}).json()
        self.assertEqual(g["balances"][str(a)], 60000)
        self.assertEqual(g["balances"][str(b)], -30000)
        self.assertEqual(len(g["settlements"]), 2)

    def test_subset_and_exact_splits(self):
        a, b, c = self.ids
        g = self.c.post(f"/api/groups/{self.g['id']}/expenses", json={"description": "Cab", "amount": 100, "paid_by": b, "split_among": [a, b]}).json()
        self.assertEqual(g["balances"][str(c)], 0)
        g = self.c.post(f"/api/groups/{self.g['id']}/expenses", json={"description": "Dinner", "amount": 100, "paid_by": a, "exact": {a: 70, c: 30}}).json()
        self.assertEqual(g["balances"][str(c)], -3000)

    def test_validation(self):
        gid, a = self.g["id"], self.ids[0]
        self.assertEqual(self.c.post("/api/groups", json={"name": "x", "members": ["A", "a"]}).status_code, 400)
        self.assertEqual(self.c.post(f"/api/groups/{gid}/expenses", json={"description": "x", "amount": 10, "paid_by": 999}).status_code, 400)
        self.assertEqual(self.c.post(f"/api/groups/{gid}/expenses", json={"description": "x", "amount": 10, "paid_by": a, "exact": {a: 5}}).status_code, 400)
        self.assertEqual(self.c.post(f"/api/groups/{gid}/expenses", json={"description": "x", "amount": -5, "paid_by": a}).status_code, 422)
        self.assertEqual(self.c.get("/api/groups/99999").status_code, 404)

    def test_delete_expense_and_group(self):
        gid, a = self.g["id"], self.ids[0]
        g = self.c.post(f"/api/groups/{gid}/expenses", json={"description": "x", "amount": 10, "paid_by": a}).json()
        g = self.c.delete(f"/api/groups/{gid}/expenses/{g['expenses'][0]['id']}").json()
        self.assertEqual(g["expenses"], [])
        self.assertEqual(self.c.delete(f"/api/groups/{gid}").status_code, 200)
        self.assertEqual(self.c.get(f"/api/groups/{gid}").status_code, 404)


if __name__ == "__main__":
    unittest.main()
