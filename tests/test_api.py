import asyncio
import unittest
from fastapi.testclient import TestClient
from adapters import TextAdapter, TextRequest, AudioAdapter
from api import app, configured

from tests.client import FixtureClient
client=FixtureClient()


class ApiTests(unittest.TestCase):
    def test_health(self):
        self.assertEqual(client.get("/health").json()["mode"], "hybrid" if configured() else "rules_only")

    def test_payment(self):
        r = client.post("/analyze/text", json={"text":"Pay a registration fee. Contact a@example.org."})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["risk_level"], "High")
        if configured():
            self.assertIsInstance(r.json()["ml_probability"], float)
        else:
            self.assertIsNone(r.json()["ml_probability"])
        self.assertTrue(r.json()["disclaimer"])
        self.assertNotIn("a@example.org", r.text)

    def test_invalid(self):
        for payload in [{"text":"  "},{"text":"!"},{"text":"x"*30001},
                        {"text":"offer","checks":[]},{"text":"offer","website":"file:///test"},
                        {"text":"offer","contact_email":"private_value"}]:
            r = client.post("/analyze/text", json=payload)
            self.assertEqual(r.status_code, 422)
            self.assertNotIn("private_value", r.text)

    def test_extract(self):
        x = asyncio.run(TextAdapter().extract(TextRequest(
            text="Employer: Sample Labs\nCall +91 98765 43210 or hr@sample.example. Visit www.sample.example.")))
        self.assertEqual(x.company_name, "Sample Labs")
        self.assertEqual(x.extracted_phones, ["+91 98765 43210"])
        self.assertEqual(x.domains, ["sample.example"])
        self.assertEqual(x.extracted_urls, ["https://www.sample.example"])

    def test_fields(self):
        r = client.post("/analyze/text", json={"text":"Internship role with a mentor",
            "company_name":"Example", "contact_email":"hr@other.example",
            "website":"https://sample.example", "monthly_inr":200000})
        self.assertEqual({h["id"] for h in r.json()["triggered_rules"]},{"pay","vague","mismatch"})

    def test_audio(self):
        from fastapi import HTTPException
        with self.assertRaises(HTTPException):
            asyncio.run(AudioAdapter().extract(b""))
