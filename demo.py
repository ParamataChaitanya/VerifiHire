"""Replay the three fictional offers through the real API without a server."""
from fastapi.testclient import TestClient
from api import app

offers = [
    ("Low", "Join our software engineering team for a supervised internship. You will write Python tests, review pull requests and document features with your mentor. Apply through our careers page. We never request fees."),
    ("High", "Pay a registration fee immediately to confirm your internship. WhatsApp only."),
    ("Medium", "Please send your bank details before the interview.")
]

if __name__ == "__main__":
    from tests.client import FixtureClient
    with FixtureClient() as client:
        for level, text in offers:
            response = client.post("/analyze/text",json={"text":text})
            response.raise_for_status()
            report = response.json()
            print(report["risk_level"], report["risk_score"], text)
            assert report["risk_level"] == level
            assert report["ml_probability"] is not None, report["warnings"]
            assert report["top_terms"]
