import io
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw, ImageFont
from tests.test_api import client


def fixture():
    im = Image.new("RGB", (820, 160), "white")
    try:
        font = ImageFont.truetype("arial.ttf", 40)
    except OSError:
        font = ImageFont.load_default(size=40)
    ImageDraw.Draw(im).text((24,40), "Pay a registration fee immediately.", fill="black", font=font)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


class Images(unittest.TestCase):
    def test_local(self):
        r = client.post("/extract/image", content=fixture(), headers={"content-type":"image/png"})
        if r.status_code == 503:
            self.skipTest("No local OCR")
        self.assertEqual(r.status_code, 200)
        text = r.json()["text"]
        self.assertIn("registration fee", text.lower())
        def level(value):
            return client.post("/analyze/image", json={"text":value,"confirmed":True}).json()
        self.assertEqual(level(text)["risk_level"], "High")
        corrected = level("We never ask you to pay a registration fee.")
        self.assertEqual(corrected["input_type"], "image")
        self.assertEqual(corrected["risk_level"], "Low")

    def test_reject(self):
        self.assertEqual(client.post("/extract/image", content=b"bad").status_code, 415)
        self.assertEqual(client.post("/extract/image", content=b"x"*5242881).status_code, 413)
        self.assertEqual(client.post("/analyze/image", json={"text":"Hello","confirmed":False}).status_code, 422)

    def test_confidence(self):
        r = client.post("/analyze/image", json={"text":"Hello","confirmed":True,"confidence":41})
        self.assertIn("Low OCR confidence.", r.json()["warnings"])
        self.assertEqual(client.get("/image").status_code, 200)
