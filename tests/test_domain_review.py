import asyncio
from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch, AsyncMock
import httpx
import verification as v
from tests.test_api import client

RDAP = {"ldhName":"EXAMPLE.COM","events":[{"eventAction":"registration","eventDate":"2001-01-02T00:00:00Z"}]}
BACKUP = {"domain":"example.com","isRegistered":True,"dates":{"created":"2001-01-02T00:00:00Z"}}

class DomainReview(TestCase):
    def setUp(self):
        v.CACHE.clear()
        v.BACKOFF.clear()
        self.addCleanup(v.CACHE.clear)
        self.addCleanup(v.BACKOFF.clear)

    def test_calendar(self):
        got=v.age_result("example.com","2020-02-29T00:00:00Z","Example","test",datetime(2024,4,1,tzinfo=timezone.utc))
        self.assertIn("4 years, 1 month, 3 days",got["explanation"])

    def test_fallback(self):
        with patch("verification.query",side_effect=[TimeoutError(),BACKUP]) as q:
            got=asyncio.run(v.lookup(None,"recent_domain","example.com"))
            self.assertEqual(got["status"],"PASS")
            self.assertIn("Who-Dat",got["source"])
            q.assert_called_with(None,"https://who-dat.as93.net/example.com",{})

    def test_wrong_domain_not_cached(self):
        with patch("verification.query",side_effect=[TimeoutError(),dict(BACKUP,domain="other.com")]):
            got=asyncio.run(v.lookup(None,"recent_domain","example.com"))
            self.assertEqual(got["status"],"UNKNOWN")
            self.assertFalse(v.CACHE)

    def test_retry(self):
        c=AsyncMock()
        c.get.side_effect=[httpx.ConnectTimeout("timeout"),httpx.Response(200,json=RDAP,request=httpx.Request("GET","https://example.com"))]
        got=asyncio.run(v.lookup(c,"recent_domain","example.com"))
        self.assertEqual(got["status"],"PASS")
        self.assertEqual(c.get.await_count,2)

    def test_slow_registration(self):
        async def slow(client,url,params):
            if "rdap.verisign" in url:
                await asyncio.sleep(2.1)
                return RDAP
            return {"Status":0,"Answer":[{"type":1,"data":"192.0.2.2"}]}
        with patch("verification.query",side_effect=slow):
            data=client.post("/analyze/link",json={"url":"https://example.com","live":True}).json()
        self.assertTrue(any(c["check_name"]=="recent_domain" and c["status"]=="PASS" for c in data["live_verification"]))

    def test_email_and_no_network(self):
        with patch("verification.query") as query:
            for domain,label,count in [("example.com","MATCH",0),("other.com","MISMATCH",1),("gmail.com","MISMATCH",0)]:
                data=client.post("/analyze/text",json={"text":"Application for an internship.","website":"https://www.example.com","contact_email":"demo@"+domain}).json()
                check=next(x for x in data["live_verification"] if x["check_name"]=="email_domain")
                self.assertIn("domain "+label,check["explanation"])
                self.assertEqual(sum(x["id"]=="mismatch" for x in data["triggered_rules"]),count)
            query.assert_not_called()
