"""Shared local policy for both Streamlit and FastAPI. No offer bodies in storage."""
import hashlib, re, secrets, sqlite3, time
from contextlib import contextmanager, closing
from fastapi import HTTPException
import local_auth

@contextmanager
def transaction():
    file=local_auth.DB
    file.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(file,timeout=4)) as db,db:
        db.row_factory=sqlite3.Row
        db.executescript("""
        CREATE TABLE IF NOT EXISTS admins(name TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor TEXT,utc TEXT DEFAULT CURRENT_TIMESTAMP,action TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,name TEXT,expires INTEGER);
        CREATE TABLE IF NOT EXISTS limits(subject TEXT,stamp INTEGER,hits INTEGER,PRIMARY KEY(subject,stamp));
        CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY,owner TEXT,domain TEXT,category TEXT,hidden INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS confirmations(report TEXT,voter TEXT,PRIMARY KEY(report,voter));
        """)
        db.execute("BEGIN IMMEDIATE")
        yield db

def audit(db,user,action):
    db.execute("INSERT INTO audit(actor,action) VALUES(?,?)",(user,action))

def role(db,user):
    if not db.execute("SELECT 1 FROM accounts WHERE username=?",(user,)).fetchone():
        raise HTTPException(401,"Sign in again.")
    return "admin" if db.execute("SELECT 1 FROM admins WHERE name=?",(user,)).fetchone() else "job_seeker"

def limit(subject,maximum=30):
    stamp=int(time.time()//60)
    with transaction() as db:
        db.execute("DELETE FROM limits WHERE stamp<?",(stamp,))
        key=hashlib.sha256(subject.encode()).hexdigest()
        db.execute("INSERT INTO limits VALUES(?,?,1) ON CONFLICT(subject,stamp) DO UPDATE SET hits=hits+1",(key,stamp))
        if db.execute("SELECT hits FROM limits WHERE subject=? AND stamp=?",(key,stamp)).fetchone()[0]>maximum:
            raise HTTPException(429,"Please wait one minute.")

def login(user):
    token=secrets.token_urlsafe(32)
    with transaction() as db:
        name=role(db,user)
        db.execute("DELETE FROM sessions WHERE expires<=?",(time.time(),))
        db.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(token),user,time.time()+3600))
        audit(db,user,"API login")
    return dict(token=token,role=name)

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def authorized(token,admin=False):
    with transaction() as db:
        found=db.execute("SELECT name FROM sessions WHERE token=? AND expires>?",(digest(token),time.time())).fetchone()
        if not found: raise HTTPException(401,"Sign in again.")
        user=found[0]
        if role(db,user)!='admin' and admin:raise HTTPException(403,"Admin only.")
        return user

def action(user,op,code="",domain="",category=""):
    with transaction() as db:
        level=role(db,user)
        if op in ("audit","hide","moderate") and level!="admin":
            raise HTTPException(403,"Admin only.")
        if op=="role":return level
        if op=="audit":
            return [dict(r) for r in db.execute("SELECT actor,utc,action FROM audit ORDER BY id DESC LIMIT 100")]
        if op in ("public","moderate","mine"):
            query="""SELECT r.id,r.domain,r.category,count(c.voter) votes FROM reports r
            LEFT JOIN confirmations c ON r.id=c.report WHERE r.hidden=0 AND (?!='mine' OR r.owner=?)
            GROUP BY r.id HAVING (?!='public' OR count(c.voter)>=2) ORDER BY r.rowid DESC LIMIT 100"""
            return [dict(r) for r in db.execute(query,(op,user,op))]
        if op=="create":
            domain=domain.strip().lower()
            if len(domain)>253 or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}",domain) or category not in ("fee","identity","impersonation"):
                raise HTTPException(422,"Use a domain only and a supported category.")
            code=secrets.token_hex(8)
            db.execute("INSERT INTO reports(id,owner,domain,category) VALUES(?,?,?,?)",(code,user,domain,category))
        elif op in ("confirm","hide","preview"):
            row=db.execute("SELECT * FROM reports WHERE id=? AND hidden=0",(code,)).fetchone()
            if not row:raise HTTPException(404,"Unknown report.")
            if op=="preview":return dict(domain=row["domain"],category=row["category"])
            if op=="confirm":
                if row["owner"]==user:raise HTTPException(403,"Cannot confirm your own report.")
                try:db.execute("INSERT INTO confirmations VALUES(?,?)",(code,user))
                except sqlite3.IntegrityError:raise HTTPException(409,"Already confirmed.")
            else:db.execute("UPDATE reports SET hidden=1 WHERE id=?",(code,))
        else:raise HTTPException(422,"Unknown action.")
        audit(db,user,op+" "+code)
        return {"id":code}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Local operator only. Promote an existing account.")
    parser.add_argument("--promote",required=True)
    user=parser.parse_args().promote.lower()
    with transaction() as db:
        role(db,user)
        db.execute("INSERT OR IGNORE INTO admins VALUES(?)",(user,))
        audit(db,"local-operator","promote "+user)
    print("Admin access granted.")

