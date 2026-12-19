import asyncio
import unittest
from unittest.mock import patch, AsyncMock
import httpx
from tests.test_api import client
from verification import CACHE, BACKOFF, lookup


class LinkTests(unittest.TestCase):
    def setUp(self):
        CACHE.clear()
        BACKOFF.clear()

    def test_link(self):
        r = client.post("/analyze/link",json={"url":"https://micros0ft-careers.example/pay"}).json()
        self.assertEqual(r["risk_score"],30)
        self.assertEqual(r["input_type"],"link")
        self.assertEqual(client.get("/link").status_code,200)

    def test_stream(self):
        r=client.post("/analyze/link/events",json={"url":"http://bit.ly/register"})
        self.assertIn("event: check",r.text)
        self.assertIn("event: report",r.text)

    def test_private(self):
        with patch("verification.query",new_callable=AsyncMock) as q:
            for url in ("http://127.0.0.1","http://[::1]","https://localhost","http://intranet.local"):
                r=client.post("/analyze/link",json={"url":url,"live":True})
                self.assertEqual(r.status_code,200)
            q.assert_not_awaited()
        for url in ("file:///etc","https://user:pass@example.com"):
            self.assertEqual(client.post("/analyze/link",json={"url":url}).status_code,422)

    def test_fail_open(self):
        with patch("verification.query",side_effect=TimeoutError):
            for kind in ("text","image"):
                data={"text":"Pay a registration fee at https://example.com","live":True}
                if kind=="image":
                    data["confirmed"]=True
                r=client.post("/analyze/"+kind,json=data).json()
                self.assertEqual(r["risk_level"],"High")
                self.assertTrue(all(c["status"]=="UNKNOWN" for c in r["live_verification"]))

    def test_mail_cache(self):
        with patch("verification.query",return_value={"Status":0,"Answer":[{"type":15,"data":"10 mail.example.com."}]}) as q:
            self.assertEqual(asyncio.run(lookup(None,"mail","example.com"))["status"],"PASS")
            self.assertTrue(asyncio.run(lookup(None,"mail","example.com"))["cached"])
            self.assertEqual(q.await_count,1)

    def test_rate(self):
        c=AsyncMock()
        c.get.return_value=httpx.Response(429)
        for _ in range(2):
            self.assertEqual(asyncio.run(lookup(c,"address","example.com"))["status"],"UNKNOWN")
        self.assertEqual(c.get.await_count,1)
        BACKOFF.clear()
