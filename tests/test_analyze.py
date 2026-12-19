import unittest
from unittest.mock import patch
from analyze import analyze


class RuleTests(unittest.TestCase):
    def test_demand(self):
        self.assertEqual(analyze("No experience required, pay a registration fee.")["risk_level"], "High")

    def test_context(self):
        for line in ["We never ask you to pay a fee.", "We pay by direct deposit.", "Do not send a deposit."]:
            self.assertFalse(any(h["id"] == "payment" for h in analyze(line)["triggered_rules"]))

    def test_mixed(self):
        self.assertEqual(analyze("No fee required, but pay a security deposit.")["risk_level"], "High")

    def test_contact(self):
        args = dict(email="a@other.example", website="jobs.employer.example")
        line = "Apply for our internship and meet our team"
        one = analyze(line, **args)
        two = analyze(line, **args, checks=[dict(check_name="mismatch",status="FAIL"),
                                         dict(check_name="malicious_url",status="UNKNOWN")])
        self.assertEqual(one["rule_score"],two["rule_score"])
        self.assertEqual(two["risk_level"], "Low")
        self.assertTrue(any("unavailable" in w for w in two["warnings"]))

    def test_medium(self):
        self.assertEqual(analyze("Send your bank details before the interview.")["risk_level"], "Medium")

    @patch("analyze.predict", return_value=(.01, []))
    def test_override(self, mock):
        r = analyze("Pay the registration fee today.", use_model=True)
        self.assertTrue(r["conflict_detected"])
        self.assertEqual(r["risk_level"], "High")

    @patch("analyze.predict", return_value=(.88, []))
    def test_conflict(self, mock):
        r = analyze("Please email your portfolio for review.", use_model=True)
        self.assertTrue(r["conflict_detected"])
        self.assertEqual(r["risk_level"], "Medium")

    def test_sparse(self):
        self.assertIsNone(analyze("Hi")["risk_score"])

    def test_salary(self):
        r = analyze("Internship opportunity with INR 200,000 per month")
        self.assertIn("pay", [h["id"] for h in r["triggered_rules"]])

