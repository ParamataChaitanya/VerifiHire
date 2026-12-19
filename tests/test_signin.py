from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from streamlit.testing.v1 import AppTest
from local_auth import authenticate

def with_local(test):
    def session():
        import streamlit as st
        st.session_state["_local_user"]="fixture"
    return patch("local_auth.require_local",new=session)(test)


class Authentication(unittest.TestCase):
    def test_locked(self):
        app=AppTest.from_file("../streamlit_app.py",default_timeout=25).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.button)

    def test_accounts(self):
        with TemporaryDirectory() as folder,patch("local_auth.DB",Path(folder)/"test.sqlite3"):
            data=dict(username="Student",password="fictional-test-only",mode="register")
            self.assertIsNone(authenticate(data)[0])
            data["confirm"]=data["password"]
            self.assertEqual(authenticate(data)[0],"student")
            self.assertIsNone(authenticate(data)[0])
            data["mode"]="login"
            self.assertEqual(authenticate(data)[0],"student")
            data["password"]="incorrect-password"
            for _ in range(5):
                self.assertIsNone(authenticate(data)[0])
            self.assertIn("one minute",authenticate(data)[1])

    @with_local
    def test_authenticated(self):
        app=AppTest.from_file("../streamlit_app.py",default_timeout=25).run()
        self.assertIn("Clear session",[b.label for b in app.button])
