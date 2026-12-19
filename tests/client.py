"""Real bearer authentication with an isolated fixture database."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import secrets
from fastapi.testclient import TestClient
from api import app
import local_auth

class FixtureClient(TestClient):
    def __init__(self):
        super().__init__(app)
        self.temp=TemporaryDirectory()
        self.db=Path(self.temp.name)/"fixture.db"
        pw=secrets.token_urlsafe(24)
        with patch("local_auth.DB",self.db):
            local_auth.authenticate(dict(mode="register",username="student",password=pw,confirm=pw))
        token=self.post("/auth/login",json=dict(username="student",password=pw)).json()["token"]
        self.headers["Authorization"]="Bearer "+token
    def request(self,*args,**kwargs):
        with patch("local_auth.DB",self.db):
            return super().request(*args,**kwargs)

