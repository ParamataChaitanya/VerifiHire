from tests.test_signin import with_local
import io
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from tests.test_api import client

headers={"content-type":"audio/wav","X-Audio-Consent":"true"}
clip=(Path(__file__).resolve().parents[1] / "samples/demo-call.wav").read_bytes()


class AudioTests(unittest.TestCase):
    def test_reject(self):
        for data,h,status in [(clip,{},403),(b"",headers,400),(b"junk",headers,415),
                (clip,{**headers,"content-type":"audio/mpeg"},415),(bytes(5242881),headers,413)]:
            self.assertEqual(client.post("/extract/audio",headers=h,content=data).status_code,status)
        self.assertEqual(client.post("/analyze/audio",json={"text":"Hi","confirmed":False}).status_code,422)

    def test_text_equivalence(self):
        text="We never ask you to pay a registration fee."
        a=client.post("/analyze/audio",json={"text":text,"confirmed":True}).json()
        b=client.post("/analyze/text",json={"text":text}).json()
        for k in ("risk_score","risk_level","ml_probability","triggered_rules","top_terms"):
            self.assertEqual(a[k],b[k])
        self.assertEqual(a["input_type"],"audio")

    @unittest.skipUnless(importlib.util.find_spec("faster_whisper"),"Optional audio environment")
    def test_real(self):
        r=client.post("/extract/audio",headers=headers,content=clip)
        self.assertEqual(r.status_code,200,r.text)
        self.assertIn("registration fee",r.json()["text"].lower())
        self.assertEqual(client.post("/analyze/audio",json={"text":r.json()["text"],"confirmed":True}).json()["risk_level"],"High")
        self.assertEqual(client.post("/extract/audio",headers=headers,content=clip[:30]).status_code,422)

    @with_local
    def test_ui(self):
        a=AppTest.from_file("../streamlit_app.py",default_timeout=40).run()
        a.session_state["source"]="Audio"
        a.run()
        self.assertFalse(a.file_uploader)
        a.checkbox[0].check().run()
        a.file_uploader[0].upload("demo-call.wav",clip,"audio/wav").run()
        def btn(label):
            return next(b for b in a.button if b.label == label)
        with patch("audio_validator.transcribe",return_value=dict(text="Please pay a registration fee today.",duration_seconds=8,warnings=["Review."])):
            btn("Transcribe recording").click().run()
        self.assertFalse(a.exception)
        a.checkbox[1].check().run()
        btn("Assess risk").click().run()
        self.assertEqual(a.session_state["report"]["risk_level"],"High")
        a.text_area[0].set_value("We never ask you to pay a registration fee.").run()
        self.assertFalse(a.checkbox[1].value)
        self.assertNotIn("report",a.session_state)
        a.checkbox[1].check().run()
        btn("Assess risk").click().run()
        self.assertEqual(a.session_state["report"]["risk_level"],"Low")
        btn("Clear recording and transcript").click().run()
        self.assertNotIn("audio_result",a.session_state)
        self.assertFalse(a.exception)

    @unittest.skipUnless(importlib.util.find_spec("av"),"Optional decoder")
    def test_silence_and_duration(self):
        import wave
        for seconds,code in [(2,422),(181,413)]:
            buf=io.BytesIO()
            with wave.open(buf,"wb") as w:
                w.setparams((1,2,8000,0,"NONE","NONE"))
                w.writeframes(bytes(16000*seconds))
            self.assertEqual(client.post("/extract/audio",headers=headers,content=buf.getvalue()).status_code,code)
