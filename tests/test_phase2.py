from tests.client import FixtureClient
from unittest import TestCase
from unittest.mock import patch
from math import exp
import secrets
import security,local_auth
from registry import check

class PhaseTwo(TestCase):
    def setUp(self):
        self.c=FixtureClient()
        self.addCleanup(self.c.temp.cleanup)
        self.addCleanup(self.c.close)
    def account(self,name,admin=False):
        with patch("local_auth.DB",self.c.db):
            pw=secrets.token_urlsafe(18)
            local_auth.authenticate(dict(username=name,password=pw,confirm=pw,mode="register"))
            if admin:
                with security.transaction() as db:db.execute("INSERT INTO admins VALUES(?)",(name,))
            token=self.c.post("/auth/login",json={"username":name,"password":pw}).json()["token"]
            return {"Authorization":"Bearer "+token}
    def test_community(self):
        c=self.c
        self.assertEqual(c.get("/admin/audit").status_code,403)
        self.assertEqual(c.post("/reports",json=dict(domain="name@example.org",category="fee")).status_code,422)
        code=c.post("/reports",json=dict(domain="test.example",category="fee")).json()["id"]
        path="/reports/"+code
        self.assertEqual(c.get(path).json()["domain"],"test.example")
        self.assertEqual(c.post(path+"/confirm").status_code,403)
        a=self.account("reviewer1")
        b=self.account("reviewer2")
        self.assertEqual(c.post(path+"/confirm",headers=a).status_code,200)
        self.assertEqual(c.post(path+"/confirm",headers=a).status_code,409)
        self.assertEqual(c.get("/reports").json(),[])
        self.assertEqual(c.post(path+"/confirm",headers=b).status_code,200)
        self.assertEqual(c.get("/reports").json()[0]["votes"],2)
        self.assertNotIn("student",c.get("/reports").text)
        admin=self.account("moderator",True)
        self.assertEqual(len(c.get("/admin/reports",headers=admin).json()),1)
        self.assertEqual(c.post("/admin"+path+"/hide",headers=admin).status_code,200)
        self.assertEqual(c.get("/reports").json(),[])
        self.assertIn("hide",c.get("/admin/audit",headers=admin).text)
        c.post("/auth/logout",headers=admin)
        self.assertEqual(c.get("/admin/audit",headers=admin).status_code,401)
    def test_limit(self):
        c=self.c
        self.assertEqual(c.get("/reports",headers={"Authorization":"Bearer bad"}).status_code,401)
        with patch("security.time.time",return_value=__import__('time').time()):
            for _ in range(30):
                self.assertEqual(c.post("/analyze/text",json={"text":"Hi"}).status_code,200)
            self.assertEqual(c.post("/analyze/text",json={"text":"Hi"}).status_code,429)
    def test_explain(self):
        self.assertEqual(check("Infosys Limited")["status"],"PASS")
        self.assertEqual(check("Unknown Works")["status"],"UNKNOWN")
        for data in [{"text":"Pay the registration fee for this internship now","company_name":"Infosys Limited"},{"text":"We received your application and look forward to meeting you."}]:
            r=self.c.post("/analyze/text",json=data).json()
            self.assertEqual(sum(r["shap_points"].values()),r["risk_score"])
            p=r["calibrated"]
            self.assertEqual(len(p["shap"]),10)
            self.assertAlmostEqual(1/(1+exp(-p["base"]-sum(p["shap"].values()))),p["probability"])
            self.assertEqual(len(r["reporting_links"]),2)
        r=self.c.post("/analyze/link",json={"url":"https://example.org/jobs"}).json()
        self.assertEqual(r["risk_score"],0)
        self.assertEqual(sum(r["shap_points"].values()),0)
        self.assertIsNone(r["calibrated"])


    def test_alerts(self):
        for lang in ["te","hi","en"]:
            for level in ["High","Medium","Low","Insufficient"]:
                r=self.c.get("/alerts/"+lang+"/"+level)
                self.assertEqual(r.content[:4],b"RIFF")
        self.assertEqual(self.c.get("/alerts/invalid/High").status_code,422)
        self.assertIn("translatedReport",self.c.get("/helper.js").text)
