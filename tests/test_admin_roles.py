import secrets
from unittest import TestCase
from unittest.mock import patch
from fastapi import HTTPException
from tests.client import FixtureClient
import local_auth,security


class AdminRoles(TestCase):
    def setUp(self):
        self.c=FixtureClient()
        self.addCleanup(self.c.temp.cleanup)
        self.addCleanup(self.c.close)
        db=patch("local_auth.DB",self.c.db)
        db.start()
        self.addCleanup(db.stop)
        password=secrets.token_urlsafe(20)
        self.login=dict(username="reviewer",password=password)
        local_auth.dashboard_login(dict(self.login,mode="register",confirm=password))
        with security.transaction() as conn:
            conn.execute("INSERT INTO admins VALUES('reviewer')")

    def test_roles(self):
        for chosen in ("admin","job_seeker"):
            expected=200 if chosen=="admin" else 403
            self.assertEqual(self.c.post("/auth/login",json=dict(self.login,role=chosen)).status_code,expected)
        with self.assertRaises(HTTPException) as error:
            local_auth.dashboard_login(dict(self.login,mode="login",role="job_seeker"))
        self.assertEqual(error.exception.status_code,403)
        self.assertEqual(local_auth.dashboard_login(dict(self.login,mode="login",role="admin"))[0],"reviewer")
        for path in ["/admin/audit","/admin/reports"]:
            self.assertEqual(self.c.get(path).status_code,403)
        self.assertEqual(self.c.post("/admin/reports/123/hide").status_code,403)

    def test_no_self_promotion(self):
        with self.assertRaises(HTTPException) as error:
            local_auth.dashboard_login(dict(self.login,username="newadmin",role="admin",mode="register",confirm=self.login["password"]))
        self.assertEqual(error.exception.status_code,403)
        self.assertEqual(self.c.post("/auth/login",json=dict(self.login,role="owner")).status_code,422)
        self.assertNotIn(self.login["password"],self.c.post("/auth/login",json=dict(self.login,role="owner")).text)

    def test_audit_privacy_and_revocation(self):
        code=self.c.post("/reports",json={"domain":"jobs.example","category":"fee"}).json()["id"]
        headers={"Authorization":"Bearer "+self.c.post("/auth/login",json=dict(self.login,role="admin")).json()["token"]}
        with security.transaction() as db:
            self.assertNotIn(code,str([tuple(x) for x in db.execute("SELECT action FROM audit")]))
            db.execute("INSERT INTO audit(actor,action) VALUES(?,?)",("student","create "+code))
        self.assertEqual(self.c.post("/admin/reports/"+code+"/hide",headers=headers).status_code,200)
        history=self.c.get("/admin/audit",headers=headers)
        self.assertNotIn(code,history.text)
        self.assertIn("hide "+security.report_ref(code),history.text)
        with security.transaction() as db:
            db.execute("DELETE FROM admins WHERE name='reviewer'")
        self.assertEqual(self.c.get("/admin/audit",headers=headers).status_code,403)
        with self.assertRaises(HTTPException):security.action("reviewer","moderate")

    def test_local_setup(self):
        from pathlib import Path
        with patch("local_auth.DB",Path(self.c.temp.name)/"new.db"):
            pw=secrets.token_urlsafe(18)
            with self.assertRaises(ValueError):security.create_first_admin("owner",pw,"wrong")
            security.create_first_admin("owner",pw,pw)
            self.assertEqual(local_auth.dashboard_login(dict(username="owner",password=pw,mode="login",role="admin"))[0],"owner")
            with self.assertRaises(ValueError):security.create_first_admin("another",pw,pw)
            with security.transaction() as db:
                stored=db.execute("SELECT digest FROM accounts WHERE username='owner'").fetchone()[0]
                self.assertTrue(stored.startswith("$argon2id$"))
                self.assertNotIn(pw,stored)
