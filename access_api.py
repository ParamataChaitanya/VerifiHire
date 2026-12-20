"""Authenticated API routes shared with the local browser extension."""
from fastapi import HTTPException,Request
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel,Field,ConfigDict
from typing import Literal
import security as sec
import local_auth

class Login(BaseModel):
    model_config=ConfigDict(extra="forbid")
    username:str=Field(min_length=3,max_length=32)
    role:Literal["job_seeker","admin"] | None = None
    password:str=Field(min_length=12,max_length=128)

class NewReport(BaseModel):
    model_config=ConfigDict(extra="forbid")
    domain:str=Field(max_length=253)
    category:Literal["fee","identity","impersonation"]

def install(app):
    @app.middleware("http")
    async def protect(request:Request,call_next):
        path=request.url.path
        try:
            if request.method=="POST":
                maximum=5242880 if path.startswith("/extract/") else 250000
                length=request.headers.get("content-length","")
                if not length.isdecimal() or int(length)>maximum:
                    return JSONResponse({"detail":"Size limit exceeded."},413)
            if path=="/auth/login":
                await run_in_threadpool(sec.limit,"auth:"+request.client.host,12)
            elif not path.startswith("/alerts/") and path not in ("/helper.js","/health","/image","/link","/docs","/openapi.json","/redoc"):
                token=request.headers.get("Authorization","").removeprefix("Bearer ")
                user=await run_in_threadpool(sec.authorized,token,path.startswith("/admin/"))
                request.state.user=user
                request.state.token=token
                await run_in_threadpool(sec.limit,user+":"+path.split("/")[1],30)
            response=await call_next(request)
            response.headers["Cache-Control"]="no-store"
            return response
        except HTTPException as e:
            return JSONResponse({"detail":e.detail},e.status_code)
        except Exception:
            return JSONResponse({"detail":"Operation unavailable."},503)

    @app.post("/auth/login")
    def login(data:Login):
        user,_=local_auth.authenticate(data.model_dump())
        if not user:raise HTTPException(401,"Invalid credentials or temporarily locked.")
        return sec.login(user,data.role)

    @app.post("/auth/logout")
    def logout(request:Request):
        with sec.transaction() as db:
            db.execute("DELETE FROM sessions WHERE token=?",(sec.digest(request.state.token),))
            sec.audit(db,request.state.user,"API logout")
        return {"ok":True}

    @app.get("/admin/audit")
    def logs(request:Request):return sec.action(request.state.user,"audit")

    @app.get("/admin/reports")
    def moderate(request:Request):return sec.action(request.state.user,"moderate")

    @app.post("/admin/reports/{code}/hide")
    def hide(request:Request,code:str):return sec.action(request.state.user,"hide",code)

    @app.get("/reports")
    def reports(request:Request):return sec.action(request.state.user,"public")

    @app.post("/reports")
    def create(request:Request,data:NewReport):return sec.action(request.state.user,"create",**data.model_dump())

    @app.get("/reports/{code}")
    def preview(request:Request,code:str):return sec.action(request.state.user,"preview",code)

    @app.post("/reports/{code}/confirm")
    def confirm(request:Request,code:str):return sec.action(request.state.user,"confirm",code)

