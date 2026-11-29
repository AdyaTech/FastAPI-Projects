"""API tests. They use an in-memory MongoDB (mongomock) and a fake AI, so no services are needed.

Run:  pip install -r requirements-dev.txt && python -m unittest discover tests
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

import mongomock
import pymongo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
pymongo.MongoClient = mongomock.MongoClient  # must happen before `database` is imported

from fastapi.testclient import TestClient  # noqa: E402

import config  # noqa: E402
from models import AnalysisResult, RiskFlag, RiskLevel  # noqa: E402
from routes import analysis as analysis_routes  # noqa: E402
from routes import contracts as contract_routes  # noqa: E402
from service import gemini_analyse  # noqa: E402
import main  # noqa: E402

SAMPLE = (ROOT / "samples" / "sample_nda.txt").read_bytes()


async def fake_analyze(contract_id, text):
    return AnalysisResult(
        contract_id=contract_id, summary="An NDA.", contract_type="NDA",
        risk_flags=[RiskFlag(risk_title="One-sided", description="d", risk_level=RiskLevel.HIGH, recommendation="r")],
        overall_risk_level=RiskLevel.HIGH, recommendations=["Negotiate"],
    )


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        contract_routes.UPLOAD_DIR = self.tmp.name
        analysis_routes.GEMINI_API_KEY = "test-key"
        analysis_routes.analyze_contract = fake_analyze
        from database import analysis_collection, contracts_collection
        contracts_collection.delete_many({}); analysis_collection.delete_many({})
        self.client = TestClient(main.app)

    def tearDown(self):
        self.tmp.cleanup()

    def upload(self, name="nda.txt", data=SAMPLE):
        return self.client.post("/contracts/upload", files={"file": (name, data)})

    def test_upload_list_get_delete(self):
        r = self.upload(); self.assertEqual(r.status_code, 200)
        cid = r.json()["id"]
        self.assertGreater(r.json()["contract"]["word_count"], 100)
        self.assertEqual(len(self.client.get("/contracts/").json()["contracts"]), 1)
        self.assertNotIn("text_content", self.client.get("/contracts/").json()["contracts"][0])
        self.assertEqual(self.client.get(f"/contracts/{cid}").status_code, 200)
        self.assertEqual(self.client.delete(f"/contracts/{cid}").status_code, 200)
        self.assertEqual(self.client.get(f"/contracts/{cid}").status_code, 404)

    def test_rejects_bad_type_and_bad_id(self):
        self.assertEqual(self.upload("evil.exe", b"x").status_code, 400)
        self.assertEqual(self.client.get("/contracts/not-an-id").status_code, 400)
        self.assertEqual(self.client.post("/analysis/analyse/not-an-id").status_code, 400)

    def test_empty_file_rejected(self):
        self.assertEqual(self.upload("empty.txt", b"   ").status_code, 422)

    def test_analyse_then_fetch(self):
        cid = self.upload().json()["id"]
        r = self.client.post(f"/analysis/analyse/{cid}"); self.assertEqual(r.status_code, 200)
        aid = r.json()["id"]
        # these used to crash with "ObjectId is not JSON serializable"
        self.assertEqual(self.client.get(f"/analysis/{aid}").json()["analysis"]["id"], aid)
        self.assertEqual(self.client.get(f"/analysis/contract/{cid}").json()["total"], 1)
        self.assertEqual(len(self.client.get("/analysis/").json()["analyses"]), 1)
        self.assertEqual(self.client.get("/contracts/").json()["contracts"][0]["status"], "analyzed")

    def test_missing_api_key(self):
        cid = self.upload().json()["id"]
        analysis_routes.GEMINI_API_KEY = ""
        self.assertEqual(self.client.post(f"/analysis/analyse/{cid}").status_code, 500)


class ParserTests(unittest.TestCase):
    def test_json_fences_and_levels(self):
        self.assertEqual(gemini_analyse._parse_json('```json\n{"a": 1}\n```'), {"a": 1})
        with self.assertRaises(gemini_analyse.AnalysisError):
            gemini_analyse._parse_json("not json")
        self.assertEqual(gemini_analyse._level("HIGH "), RiskLevel.HIGH)
        self.assertEqual(gemini_analyse._level("severe"), RiskLevel.MEDIUM)


if __name__ == "__main__":
    unittest.main()
