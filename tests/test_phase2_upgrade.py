"""Automated tests for Phase-2 upgrades: i18n, TTS, onboarding, mobile CSS, benchmark stats."""
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import benchmark
import i18n
from languages import build_speech_text, _localize_login_error, local_report
from tests.test_signin import with_local

ROOT = Path(__file__).resolve().parents[1]
TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

TE_SCAM = "ఉద్యోగం కావాలంటే ముందుగా 5000 రూపాయలు చెల్లించండి. వాట్సాప్ మాత్రమే."
HI_SCAM = "नौकरी पाने के लिए पहले 5000 रुपये जमा करें। केवल व्हाट्सएप।"


class TranslationTests(unittest.TestCase):
    def test_catalog_key_parity_and_scripts(self):
        en = i18n.load_catalog("en")
        te = i18n.load_catalog("te")
        hi = i18n.load_catalog("hi")
        self.assertGreater(len(en), 100)
        self.assertEqual(set(en.keys()), set(te.keys()), "Telugu catalog keys must match English")
        self.assertEqual(set(en.keys()), set(hi.keys()), "Hindi catalog keys must match English")
        # Non-technical keys should actually contain Telugu / Devanagari script.
        skip_prefixes = ("app.name", "app.lang_label", "check_name.address", "check_name.mail", "check_name.MCA", "result.score_out_of")
        for key in en:
            self.assertTrue(en[key].strip(), f"Empty en value for {key}")
            self.assertTrue(te[key].strip(), f"Empty te value for {key}")
            self.assertTrue(hi[key].strip(), f"Empty hi value for {key}")
            if key in skip_prefixes:
                continue
            self.assertRegex(te[key], TELUGU_RE, f"Missing Telugu script in {key}: {te[key]}")
            self.assertRegex(hi[key], DEVANAGARI_RE, f"Missing Devanagari script in {key}: {hi[key]}")

    def test_lookup_fallback_and_formatting(self):
        self.assertEqual(i18n.normalize_lang("te-IN"), 1)
        self.assertEqual(i18n.normalize_lang("hi"), 2)
        self.assertEqual(i18n.normalize_lang("unknown"), 0)
        self.assertEqual(i18n.locale_tag(0), "en-IN")
        self.assertEqual(i18n.locale_tag(1), "te-IN")
        self.assertEqual(i18n.locale_tag(2), "hi-IN")
        self.assertEqual(i18n.tr("nonexistent.key", 1, fallback="Fallback"), "Fallback")
        self.assertEqual(i18n.tr("nonexistent.key", 2), "nonexistent.key")
        self.assertIn("2", i18n.tr("tour.step_progress", 0, current=2, total=5))
        self.assertRegex(i18n.tr("tour.step_progress", 1, current=2, total=5), TELUGU_RE)
        self.assertRegex(i18n.tr("tour.step_progress", 2, current=2, total=5), DEVANAGARI_RE)
        self.assertEqual(i18n.rule_label("unknown_rule", 1), "unknown_rule")
        self.assertEqual(i18n.check_name_label("payment", 1), i18n.rule_label("payment", 1))
        self.assertEqual(i18n.check_name_label("custom_check", 0), "custom_check")

    def test_login_error_localization(self):
        msg = "Passwords do not match."
        self.assertRegex(_localize_login_error(msg, 1), TELUGU_RE)
        self.assertRegex(_localize_login_error(msg, 2), DEVANAGARI_RE)
        self.assertEqual(_localize_login_error(msg, 0), msg)

    def test_onboarding_step_count_and_translations(self):
        for idx, pattern in [(0, r"[A-Za-z]"), (1, TELUGU_RE), (2, DEVANAGARI_RE)]:
            steps = i18n.onboarding_steps(idx)
            self.assertLessEqual(len(steps), 5)
            self.assertEqual(len(steps), 5)
            for title, body in steps:
                self.assertRegex(title, pattern)
                self.assertRegex(body, pattern)


class SpeechTests(unittest.TestCase):
    def _sample_report(self, level="High", score=82, conflict=False):
        return {
            "risk_level": level,
            "risk_score": score,
            "conflict_detected": conflict,
            "triggered_rules": [
                {"id": "payment", "weight": 65, "description": "Upfront payment.", "action": "Do not pay."},
                {"id": "urgency", "weight": 12, "description": "Urgent pressure.", "action": "Take time."},
            ] if score is not None else [],
            "recommended_actions": ["Verify independently."],
        }

    def test_speech_text_languages_and_content(self):
        report = self._sample_report(level="High", score=82, conflict=True)
        en_text = build_speech_text(report, 0)
        te_text = build_speech_text(report, 1)
        hi_text = build_speech_text(report, 2)
        self.assertIn("82", en_text)
        self.assertIn("Upfront payment", en_text)
        self.assertIn("disagree", en_text.lower())
        self.assertIn("Do not pay", en_text)
        self.assertRegex(te_text, TELUGU_RE)
        self.assertIn("82", te_text)
        self.assertRegex(hi_text, DEVANAGARI_RE)
        self.assertIn("82", hi_text)

    def test_speech_text_all_levels_and_insufficient(self):
        for level, score in [("Low", 12), ("Medium", 45), ("High", 78), ("Insufficient evidence", None)]:
            for lang in (0, 1, 2):
                text = build_speech_text(self._sample_report(level=level, score=score), lang)
                self.assertTrue(text.strip())
                if score is not None:
                    self.assertIn(str(score), text)

    def test_voice_fallback_assets_exist(self):
        for lang in ("en", "te", "hi"):
            for level in ("High", "Medium", "Low", "Insufficient"):
                wav = ROOT / "frontend" / "voices" / f"{lang}-{level}.wav"
                self.assertTrue(wav.is_file(), f"Missing fallback audio: {wav}")
                self.assertGreater(wav.stat().st_size, 100)


class BenchmarkAndCssTests(unittest.TestCase):
    def test_summarize_times(self):
        stats = benchmark.summarize_times([0.1, 0.2, 0.3, 0.4, 0.5], failures=1)
        self.assertEqual(stats["success_count"], 5)
        self.assertEqual(stats["failure_count"], 1)
        self.assertAlmostEqual(stats["total"], 1.5, places=4)
        self.assertAlmostEqual(stats["mean"], 0.3, places=4)
        self.assertAlmostEqual(stats["median"], 0.3, places=4)
        self.assertAlmostEqual(stats["p95"], 0.5, places=4)
        self.assertAlmostEqual(stats["max"], 0.5, places=4)
        empty = benchmark.summarize_times([], failures=2)
        self.assertEqual(empty["success_count"], 0)
        self.assertEqual(empty["failure_count"], 2)

    def test_responsive_and_focus_css_rules(self):
        css = (ROOT / "frontend" / "dashboard.css").read_text(encoding="utf-8")
        self.assertIn("overflow-x:clip", css)
        self.assertIn("focus-visible", css)
        self.assertIn("min-height:44px", css)
        self.assertIn("flex-wrap:wrap", css)
        self.assertIn("@media(max-width:480px)", css)


class UserJourneyTests(unittest.TestCase):
    @with_local
    def test_onboarding_progression_skip_finish_and_replay(self):
        a = AppTest.from_file("../streamlit_app.py", default_timeout=35).run()
        self.assertFalse(a.exception)
        self.assertFalse(a.session_state["tour_seen"])
        self.assertEqual(a.session_state["tour_step"], 0)

        # Advance through all 5 steps and finish.
        for expected in range(1, 5):
            a.button(key="tour_next_btn").click().run()
            self.assertEqual(a.session_state["tour_step"], expected)
        a.button(key="tour_prev_btn").click().run()
        self.assertEqual(a.session_state["tour_step"], 3)
        a.button(key="tour_next_btn").click().run()
        a.button(key="tour_finish_btn").click().run()
        self.assertTrue(a.session_state["tour_seen"])

        # Replay onboarding and skip.
        a.button(key="tour_replay_btn").click().run()
        self.assertFalse(a.session_state["tour_seen"])
        self.assertEqual(a.session_state["tour_step"], 0)
        a.button(key="tour_skip_btn").click().run()
        self.assertTrue(a.session_state["tour_seen"])

    def test_telugu_main_flow_and_replay_onboarding(self):
        a = AppTest.from_file("../streamlit_app.py", default_timeout=65)
        a.session_state["_local_user"] = "fixture"
        a.session_state["language"] = 1
        a.run()
        self.assertFalse(a.exception)

        # Onboarding starts open in Telugu.
        self.assertFalse(a.session_state["tour_seen"])
        self.assertIn("VerifiHire", a.title[0].value)
        a.button(key="tour_skip_btn").click().run()
        self.assertTrue(a.session_state["tour_seen"])

        # Submit Telugu payment demand offer and save to history.
        a.checkbox(key="loc_remember").check().run()
        a.text_area[0].set_value(TE_SCAM).run()
        submit_label = i18n.tr("check.submit", 1)
        next(b for b in a.button if b.label == submit_label).click().run()
        self.assertFalse(a.exception)
        report = a.session_state["translated_result"]
        self.assertEqual(report["risk_level"], "High")
        self.assertEqual(report["detected_language"], "te")
        self.assertEqual(len(a.session_state["local_scores"]), 1)

        # Verify Telugu result text and speech readout exist.
        spoken = build_speech_text(report, 1)
        self.assertRegex(spoken, TELUGU_RE)
        self.assertIn(str(report["risk_score"]), spoken)

        # Verify invalid salary shows error instead of crashing.
        a.text_input(key="loc_pay").set_value("abc").run()
        next(b for b in a.button if b.label == submit_label).click().run()
        self.assertTrue(any(i18n.tr("check.error_salary", 1) in e.value for e in a.error))

        # Verify history clear and replay onboarding.
        a.button(key="loc_clear_hist").click().run()
        self.assertEqual(a.session_state["local_scores"], [])
        a.button(key="tour_replay_btn").click().run()
        self.assertFalse(a.session_state["tour_seen"])
        self.assertEqual(a.session_state["tour_step"], 0)

    def test_hindi_main_flow(self):
        a = AppTest.from_file("../streamlit_app.py", default_timeout=65)
        a.session_state["_local_user"] = "fixture"
        a.session_state["language"] = 2
        a.session_state["tour_seen"] = True
        a.run()
        self.assertFalse(a.exception)

        a.text_area[0].set_value(HI_SCAM).run()
        submit_label = i18n.tr("check.submit", 2)
        next(b for b in a.button if b.label == submit_label).click().run()
        self.assertFalse(a.exception)
        report = a.session_state["translated_result"]
        self.assertEqual(report["risk_level"], "High")
        self.assertEqual(report["detected_language"], "hi")
        self.assertRegex(build_speech_text(report, 2), DEVANAGARI_RE)

    def test_localized_login_screen_renders_in_telugu_and_hindi(self):
        for idx, pattern in [(1, TELUGU_RE), (2, DEVANAGARI_RE)]:
            a = AppTest.from_file("../streamlit_app.py", default_timeout=25)
            a.session_state["language"] = idx
            a.run()
            self.assertFalse(a.exception)
            self.assertRegex(a.markdown[0].value, pattern)


if __name__ == "__main__":
    unittest.main()
