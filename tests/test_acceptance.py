import asyncio
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from community import translated_action
from phase_model import estimate
from verification import lookup,registration_domain,CACHE

class Requirements(TestCase):
    def test_indian_domains(self):
        self.assertEqual(registration_domain("jobs.dept.example.co.in"),"example.co.in")
        self.assertEqual(registration_domain("www.example.in"),"example.in")
        self.assertEqual(registration_domain("co.in"),"")
        self.assertEqual(registration_domain("careers.example.com"),"example.com")
        self.assertEqual(registration_domain("jobs.demo.ac.in"),"demo.ac.in")
        CACHE.clear()
        data={"ldhName":"EXAMPLE.CO.IN","events":[{"eventAction":"registration","eventDate":"2016-02-01T00:00:00Z"}]}
        with patch("verification.query",return_value=data) as q:
            got=asyncio.run(lookup(None,"recent_domain","example.co.in"))
            self.assertEqual(got['status'],'PASS')
            self.assertEqual(got['source'],'NIXI RDAP')
            q.assert_awaited_once_with(None,'https://rdap.nixiregistry.in/rdap/domain/example.co.in',{})
            self.assertEqual(asyncio.run(lookup(None,"recent_domain","other.in"))["status"],"UNKNOWN")
        CACHE.clear()

    def test_log_translations(self):
        for lang in [1,2]:
            for code in ["Dashboard registration","Dashboard login","Dashboard logout","API login","API logout","confirm ab","create ab","hide ab","promote student"]:
                label=translated_action(code,lambda *labels:labels[lang])
                self.assertNotEqual(label,code)
                if code.endswith(" ab"):self.assertTrue(label.endswith(" ab"))

    def test_probability_and_threshold(self):
        pred=estimate("Please pay a registration fee immediately for the internship.")
        self.assertEqual(round(100*pred['probability']),pred['probability_score'])
        audit=json.loads((Path(__file__).resolve().parents[1]/'evidence/validation_audit.json').read_text())
        self.assertAlmostEqual(audit['fit']['cutoff'],pred['threshold'])
        self.assertGreaterEqual(audit['pooled']['f1'],.85)
        self.assertGreaterEqual(audit['train']['india_historical']+audit['validation']['india_historical'],150)
