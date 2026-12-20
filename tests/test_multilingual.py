"""Recruitment fixtures are authored scenarios, not real victim messages."""
import unittest,asyncio,importlib.util
from pathlib import Path
from unittest.mock import patch
from tests.client import FixtureClient
from adapters import TextAdapter,TextRequest
from analyze import analyze
from indic import detect,normalize,ROOT,MODEL,signals
from languages import local_report

TE="ఉద్యోగం కావాలంటే ముందుగా 5000 రూపాయలు చెల్లించండి."
HI="नौकरी पाने के लिए पहले 5000 रुपये जमा करें।"
CASES=[(TE,"te"),(HI,"hi"),("Job kavali ante mundu 5000 rupees pay cheyyandi.","te_latn+en"),
       ("Naukri pane ke liye pehle 5000 rupaye jama karein.","hi_latn"),
       ("Job confirm avvali ante registration fee pay cheyyandi.","te_latn+en"),
       ("Job కోసం registration fee వెంటనే చెల్లించండి.","te+en"),
       ("Job के लिए अभी registration fee जमा करें।","hi+en")]

class Multilingual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=FixtureClient()
    @classmethod
    def tearDownClass(cls):
        cls.c.close()
        cls.c.temp.cleanup()

    def test_payment_routes(self):
        for text,lang in CASES:
            with self.subTest(lang=lang):
                data=self.c.post("/analyze/text",json={"text":text}).json()
                self.assertEqual(data["detected_language"],lang)
                self.assertEqual(data["model_family"],"multilingual")
                self.assertIsNone(data["calibrated"])
                self.assertEqual(data["risk_level"],"High")
                self.assertIn("payment",[r["id"] for r in data["triggered_rules"]])
                self.assertAlmostEqual(sum(data["shap_points"].values()),data["risk_score"])

    def test_denials(self):
        for text in ["ఉద్యోగం కోసం ఎలాంటి ఫీజు చెల్లించకండి.","इस नौकरी के लिए कोई शुल्क नहीं देना है।",
                     "Naukri ke liye koi fee nahi dena hai","Job fee pay cheyakandi avasaram ledu",
                     "We never ask you to pay an application fee."]:
            data=self.c.post("/analyze/text",json={"text":text}).json()
            self.assertNotIn("payment",[r["id"] for r in data["triggered_rules"]])
            self.assertNotEqual(data["risk_level"],"High")

    def test_language_and_context(self):
        self.assertEqual(normalize("५००० ౧౨"),"5000 12")
        for text in ["வணக்கம் உலகம்","नमस्कार मी पुण्यात राहतो आहे","Bonjour le monde","こんにちは"]:
            self.assertEqual(detect(text),"unknown")
        self.assertNotIn("payment",signals("फीस",150000))
        self.assertIn("sensitive",signals("మీ బ్యాంకు వివరాలు వెంటనే పంపండి",150000))
        self.assertIn("guarantee",signals("नौकरी पक्की है",150000))
        self.assertIn("pay",signals("ఉద్యోగం నెలకు 4 లక్షల జీతం",150000))
        self.assertEqual(analyze("Pay a registration fee immediately.")["risk_level"],"High")

    def test_original_entities_stay_local(self):
        text="కంపెనీ: Demo Labs\n"+TE+" contact@demo.example +91 98765 43210 https://demo.example/x"
        item=asyncio.run(TextAdapter().extract(TextRequest(text=text)))
        result=self.c.post("/analyze/text",json={"text":text}).json()
        self.assertNotIn("_entities",result)
        ui=local_report(result,item)
        for token in ["Demo Labs","contact@demo.example","5000 రూపాయలు","https://demo.example/x","+91 98765 43210"]:
            self.assertIn(token,ui["_entities"])

    def test_model_fallback(self):
        with patch("indic.predict",side_effect=FileNotFoundError):
            data=analyze(TE,use_model=True)
            self.assertEqual(data["risk_level"],"High")
            self.assertEqual(data["model_family"],"rules")

    @unittest.skipUnless(importlib.util.find_spec("tesserocr") and (ROOT/".local/tessdata/tel.traineddata").exists(),"Optional OCR packs")
    def test_screenshots(self):
        for name,mark in [("en","registration"),("hi","नौकरी"),("te","ఉద్యోగం"),("mix","registration"),("mix_hi","registration")]:
            png=(ROOT/"samples/indic"/(name+".png")).read_bytes()
            preview=self.c.post("/extract/image",content=png,headers={"Content-Type":"image/png"}).json()
            self.assertIn(mark,preview["text"])
            r=self.c.post("/analyze/image",json={"text":preview["text"],"confirmed":True}).json()
            self.assertEqual(r["input_type"],"image")
            self.assertIn(r["risk_level"],("High","Medium"))

    @unittest.skipUnless((ROOT/".local/whisper-small/model.bin").exists(),"Optional multilingual speech weights")
    def test_speech_review(self):
        for lang,text in [("te",TE),("hi",HI)]:
            raw=(ROOT/"samples/indic"/(lang+".wav")).read_bytes()
            r=self.c.post("/extract/audio?language="+lang,content=raw,headers={"Content-Type":"audio/wav","X-Audio-Consent":"true"})
            self.assertEqual(r.status_code,200,r.text)
            self.assertTrue(r.json()["review_required"])
            self.assertTrue(r.json()["text"].strip())
            self.assertRegex(r.json()["text"],"[ఀ-౿]" if lang=="te" else "[ऀ-ॿ]")
            # Corrected transcript intentionally tested separately from ASR accuracy.
            result=self.c.post("/analyze/audio",json={"text":text,"confirmed":True}).json()
            self.assertEqual(result["risk_level"],"High")
            self.assertEqual(result["detected_language"],lang)

from tests.test_signin import with_local

@with_local
class ReportLanguages(unittest.TestCase):
    def test_report_switch(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_file("../streamlit_app.py",default_timeout=65).run()
        a.session_state["source"]="Text"
        a.run()
        a.text_area[0].set_value(TE).run()
        next(w for w in a.button if w.label=="Assess risk").click().run()
        self.assertFalse(a.exception)
        self.assertEqual(a.session_state["report"]["detected_language"],"te")
        for pref in ("हिन्दी","English","తెలుగు","Auto Detect"):
            a.selectbox(key="report_language").select(pref).run()
            self.assertFalse(a.exception)
            self.assertEqual(a.session_state["report"]["risk_level"],"High")
