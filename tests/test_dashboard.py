from tests.test_signin import with_local
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest


@with_local
class Dashboard(unittest.TestCase):
    def open_tab(self, name):
        a=AppTest.from_file("../streamlit_app.py",default_timeout=25).run()
        a.session_state["source"]=name
        a.run()
        self.assertFalse(a.exception)
        return a

    def _btn(self, app, label):
        return next(b for b in app.button if b.label == label)

    def test_text(self):
        a=self.open_tab("Text")
        a.text_area[0].set_value("Pay a registration fee immediately.").run()
        a.checkbox[0].check().run()
        self._btn(a, "Assess risk").click().run()
        self.assertEqual(a.session_state["report"]["risk_level"],"High")
        self.assertEqual(len(a.session_state["history"]),1)
        self._btn(a, "Delete history").click().run()
        self.assertFalse(a.session_state["history"])
        a.text_area[0].set_value("A different offer").run()
        self.assertNotIn("report",a.session_state)
        self._btn(a, "Clear session").click().run()
        self.assertFalse(a.exception)
        self.assertFalse(a.text_area[0].value)

    def test_url(self):
        a=self.open_tab("Link")
        a.text_input[0].set_value("https://micros0ft-careers.example/pay").run()
        self._btn(a, "Assess risk").click().run()
        self.assertEqual(a.session_state["report"]["risk_score"],30)

    def test_picture(self):
        a=self.open_tab("Image")
        a.file_uploader[0].upload("sample.png",Path("samples/sample.png").read_bytes(),"image/png").run()
        if a.error and "OCR unavailable" in a.error[0].value:
            self.skipTest("OCR not installed")
        self.assertIn("registration fee",a.text_area[0].value)
        a.checkbox[0].check().run()
        self._btn(a, "Assess risk").click().run()
        self.assertEqual(a.session_state["report"]["input_type"],"image")
