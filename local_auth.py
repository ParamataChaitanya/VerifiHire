"""Local accounts for the single-machine Streamlit app."""
from contextlib import closing
from pathlib import Path
import re
import sqlite3
import time
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
import streamlit as st
import os

DB = Path(os.environ.get("VH_DATABASE", Path(__file__).parent / ".local" / "accounts.sqlite3"))
HASH = PasswordHasher()
INVALID = "Incorrect username or password."


def authenticate(action):
    name = action.get("username","").strip().lower()
    password = action.get("password","")
    if not re.fullmatch(r"[a-z0-9_.-]{3,32}",name):
        return None,"Use 3–32 letters, numbers, dots, underscores or hyphens."
    signup = action.get("mode") == "register"
    if not 12 <= len(password) <= 128:
        return None,"Use 12–128 characters for your password." if signup else INVALID
    if signup and password != action.get("confirm"):
        return None,"Passwords do not match."
    DB.parent.mkdir(exist_ok=True,mode=0o700)
    with closing(sqlite3.connect(DB,timeout=4)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS accounts(
            username TEXT PRIMARY KEY, digest TEXT NOT NULL,
            failures INTEGER DEFAULT 0, retry REAL DEFAULT 0)""")
        if signup:
            try:
                db.execute("INSERT INTO accounts(username,digest) VALUES (?,?)",(name,HASH.hash(password)))
            except sqlite3.IntegrityError:
                return None,"That username is taken. Choose another or sign in."
            return name,None
        row=db.execute("SELECT digest,failures,retry FROM accounts WHERE username=?",(name,)).fetchone()
        if not row:
            HASH.hash(password)
            return None,INVALID
        digest,failed,retry=row
        if retry>time.time():
            return None,"Too many attempts. Try again in one minute."
        try:
            HASH.verify(digest,password)
        except (VerificationError,InvalidHashError):
            count=failed+1
            db.execute("UPDATE accounts SET failures=?,retry=? WHERE username=?",
                       (count%5,time.time()+60 if count>=5 else 0,name))
            return None,INVALID
        db.execute("UPDATE accounts SET failures=0,retry=0 WHERE username=?",(name,))
        return name,None


def require_local():
    if st.session_state.get("_local_user"):
        import security
        from fastapi import HTTPException
        try:
            security.action(st.session_state["_local_user"],"role")
            return
        except (HTTPException,sqlite3.Error,OSError):
            st.session_state.clear()
    def read(ext):
        return (Path(__file__).parent / "frontend" / ("signin."+ext)).read_text(encoding="utf-8-sig")
    st.html("""<style>
    [data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none}
    [data-testid="stMainBlockContainer"]{max-width:none!important;padding:0!important}
    [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:0}
    .stApp{background:#010208}
    </style>""")
    page=st.components.v2.component("vh_local_login",html=read("html"),css=read("css"),js=read("js"))
    event=page(key="local_login",data=st.session_state.get("_reply",{}),on_submit_change=lambda:None)
    if event.submit:
        try:
            import security
            from fastapi import HTTPException
            security.limit("dashboard-login",20)
            user,error=authenticate(event.submit)
            if user:
                with security.transaction() as db:
                    security.role(db,user)
                    security.audit(db,user,"Dashboard "+("registration" if event.submit.get("mode")=="register" else "login"))
        except HTTPException:
            user,error=None,"Too many attempts. Try again in one minute."
        except (sqlite3.Error,OSError,ValueError,TypeError,AttributeError):
            user,error=None,"Local accounts unavailable. Check folder permissions."
        if user:
            st.session_state.clear()
            st.session_state["_local_user"]=user
        else:
            st.session_state["_reply"]={"error":error,"id":event.submit.get("id")}
        st.rerun()
    st.stop()
