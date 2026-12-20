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

def report_ref(code):
    return "#"+hashlib.sha256(code.encode()).hexdigest()[:12]

def safe_action(action):
    # Also redact old entries when reading audit history.
    verb,_,code=action.partition(" ")
    if verb in {"create","confirm","hide"} and re.fullmatch("[0-9a-f]{16}",code):
        return verb+" "+report_ref(code)
    return action

def audit(db,user,action):
    db.execute("INSERT INTO audit(actor,action) VALUES(?,?)",(user,safe_action(action)))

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

def login(user,requested=None):
    token=secrets.token_urlsafe(32)
    with transaction() as db:
        name=role(db,user)
        if requested is not None and requested != name:
            raise HTTPException(403,"Choose the correct sign-in role.")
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
            return [dict(r,action=safe_action(r["action"])) for r in db.execute("SELECT actor,utc,action FROM audit ORDER BY id DESC LIMIT 100")]
        if op in ("public","moderate","mine"):
            query="""SELECT r.id,r.domain,r.category,count(c.voter) votes FROM reports r
            LEFT JOIN confirmations c ON r.id=c.report WHERE r.hidden=0 AND (?!='mine' OR r.owner=?)
            GROUP BY r.id HAVING (?!='public' OR count(c.voter)>=2) ORDER BY r.rowid DESC LIMIT 100"""
            rows=[dict(r) for r in db.execute(query,(op,user,op))]
            if op=="public":
                for row in rows:row["id"]=report_ref(row["id"])
            return rows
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

def create_first_admin(username,password,confirm):
    """Local console only. Never grant a pre-existing account by guessing its name."""
    name=username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,32}",name):
        raise ValueError("Use 3–32 letters, numbers, dots, underscores or hyphens.")
    if not 12 <= len(password) <= 128 or password!=confirm:
        raise ValueError("Use matching passwords of 12–128 characters.")
    digest_value=local_auth.HASH.hash(password)
    with transaction() as db:
        local_auth.ensure_accounts(db)
        if db.execute("SELECT 1 FROM admins LIMIT 1").fetchone():
            raise ValueError("An admin already exists. Sign in with that account.")
        if db.execute("SELECT 1 FROM accounts WHERE username=?",(name,)).fetchone():
            raise ValueError("Username already taken. Choose a new admin username.")
        db.execute("INSERT INTO accounts(username,digest) VALUES(?,?)",(name,digest_value))
        db.execute("INSERT INTO admins VALUES(?)",(name,))
        audit(db,"local-operator","promote "+name)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Local operator only. Promote an existing account.")
    options=parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--promote")
    options.add_argument("--first-admin",action="store_true")
    args=parser.parse_args()
    if args.first_admin:
        from getpass import getpass
        import sys
        if not sys.stdin.isatty():
            raise SystemExit("Run setup interactively on the local computer.")
        try:
            create_first_admin(input("New admin username: "),getpass("Password (12-128 characters): "),getpass("Repeat password: "))
        except ValueError as error:
            raise SystemExit(str(error))
        except (sqlite3.Error,OSError):
            raise SystemExit("Could not initialize the local database.")
        print("Admin created. Choose Admin on the VerifiHire sign-in screen.")
        raise SystemExit(0)
    user=args.promote.lower()
    with transaction() as db:
        role(db,user)
        db.execute("INSERT OR IGNORE INTO admins VALUES(?)",(user,))
        audit(db,"local-operator","promote "+user)
    print("Admin access granted.")

