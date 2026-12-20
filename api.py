"""Run locally with python -m uvicorn api:app --host 127.0.0.1 --port 8000"""
from typing import Literal
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from adapters import NormalizedInput, TextAdapter, TextRequest
from analyze import analyze, configured, warm

from contextlib import asynccontextmanager
from access_api import install

@asynccontextmanager
async def lifespan(app):
    await run_in_threadpool(warm)
    yield

app = FastAPI(title="VerifiHire",version="2.0",lifespan=lifespan)
install(app)


class Rule(BaseModel):
    id: str
    weight: int
    description: str
    action: str


class Term(BaseModel):
    term: str
    contribution: float


class Report(BaseModel):
    detected_language: str = "unknown"
    model_family: str = "rules"
    input_type: Literal["text", "image", "link", "audio"]
    risk_score: int | None = Field(ge=0, le=100)
    risk_level: Literal["Low", "Medium", "High", "Insufficient evidence"]
    rule_score: int
    ml_probability: float | None
    top_terms: list[Term]
    triggered_rules: list[Rule]
    conflict_detected: bool
    explanation: str
    recommended_actions: list[str]
    live_verification: list[dict]
    warnings: list[str]
    disclaimer: str
    shap_points: dict[str,float]
    calibrated: dict | None
    reporting_links: list[str]


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    # Avoid echoing personal data from invalid fields.
    return JSONResponse(status_code=422, content={"detail":[
        {"field": str(e["loc"][-1]) if e["loc"][-1] in {"text","url","website","company_name","contact_email","monthly_inr","live","confirmed","domain","category"} else "input", "reason": e["type"]} for e in exc.errors()]})


@app.get("/health")
async def health():
    return {"status":"ok", "mode":"hybrid" if configured() else "rules_only", "live_verification":False, "opt_in_available":True}


import asyncio
import json
from fastapi.responses import StreamingResponse, HTMLResponse
from verification import LinkAdapter, LinkRequest, inspect_urls, verify, result, email_comparison


async def score(item, checks):
    # Keep inference off the event loop. Never use fixture models.
    data = await run_in_threadpool(analyze, item.cleaned_text, company=item.company_name,
        email=item.contact_email, website=item.website, monthly_inr=item.monthly_inr,
        input_type=item.input_type, use_model=configured(), checks=checks)
    data["warnings"].extend(item.warnings)
    import re
    # Exclude contact tokens and long numerical identifiers from public word lists.
    hidden=set(re.findall(r"\w+"," ".join(item.extracted_emails+item.extracted_phones).lower()))
    data["top_terms"]=[x for x in data["top_terms"] if not hidden.intersection(x["term"].split()) and not re.search(r"\d{6}",x["term"])]
    if data["model_family"]=="multilingual":
        private=" ".join(item.extracted_emails+item.extracted_phones).casefold()
        data["top_terms"]=[x for x in data["top_terms"] if x["term"].strip().casefold() not in private]
    return Report(**data)


async def events(item, live):
    local = inspect_urls(item.extracted_urls)
    comparison = email_comparison(item)
    if comparison:
        local.append(comparison)
    if item.company_name:
        from registry import check
        local.append(check(item.company_name))
    if len(item.extracted_urls)>10:
        item.warnings.append("Only the first ten links were inspected.")
    if not live:
        item.warnings.append("External verification disabled.")
    for evidence in local:
        yield "check", evidence
    baseline = asyncio.create_task(score(item, local))
    remote = []
    if live:
        try:
            async with asyncio.timeout(11):  # Two bounded five-second provider windows plus client setup.
                async for evidence in verify(item):
                    remote.append(evidence)
                    yield "check", evidence
        except Exception:
            fallback = result("verification","UNKNOWN","Provider unavailable.","Local verifier")
            remote.append(fallback)
            yield "check", fallback
    report = await baseline
    if remote:
        report = await score(item, local + remote)
    yield "report", report.model_dump()


async def assess(item, live):
    async for kind, payload in events(item, live):
        if kind == "report":
            return Report(**payload)


@app.post("/analyze/link")
async def analyze_link(source: LinkRequest) -> Report:
    return await assess(await LinkAdapter().extract(source), source.live)


@app.post("/analyze/link/events")
async def stream_link(source: LinkRequest):
    item = await LinkAdapter().extract(source)
    async def stream():
        async for kind, payload in events(item,source.live):
            yield f"event: {kind}\ndata: {json.dumps(payload)}\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control":"no-store"})


@app.get("/link", response_class=HTMLResponse)
async def link_page():
    return (Path(__file__).parent / "frontend" / "link.html").read_text(encoding="utf-8-sig")


@app.post("/analyze/text")
async def analyze_text(source: TextRequest) -> Report:
    return await assess(await TextAdapter().extract(source), source.live)

from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import HTMLResponse
from image_adapter import ImageAdapter, ReviewedImage, LIMIT, recognize


@app.get("/image", response_class=HTMLResponse)
async def preview_page():
    return HTMLResponse((Path(__file__).parent / "frontend" / "image.html").read_text(encoding="utf-8-sig"),
                        headers={"Cache-Control":"no-store"})


@app.post("/extract/image", openapi_extra={"requestBody":{"required":True,"content":{
    mime: {"schema":{"type":"string","format":"binary"}} for mime in ("image/png","image/jpeg")}}})
async def extract_image(request: Request,language: Literal["auto","en","te","hi"]="auto"):
    # Raw request body avoids multipart temporary files.
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > LIMIT:
            raise HTTPException(413, "Maximum image size is 5 MiB.")
        data.extend(chunk)
    result = await run_in_threadpool(recognize, data, language)
    return JSONResponse(result, headers={"Cache-Control":"no-store"})


@app.post("/analyze/image")
async def analyze_image(source: ReviewedImage) -> Report:
    return await assess(await ImageAdapter().extract(source), source.live)


from fastapi import Header
from adapters import AudioAdapter, ReviewedAudio
from audio_validator import transcribe, LIMIT as AUDIO_LIMIT, TYPES as AUDIO_TYPES


@app.post("/extract/audio", openapi_extra={"requestBody":{"required":True,"content":{
    mime: {"schema":{"type":"string","format":"binary"}} for mime in AUDIO_TYPES}}})
async def extract_audio(request: Request, x_audio_consent: str = Header(default=""), language: Literal["auto","en","te","hi"]="auto"):
    if x_audio_consent.lower() != "true":
        raise HTTPException(403,"Consent is required before transcription.")
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>AUDIO_LIMIT:
            raise HTTPException(413,"Maximum audio size is 5 MiB.")
        raw.extend(chunk)
    preview=await run_in_threadpool(transcribe,bytes(raw),request.headers.get("content-type",""),None,language)
    return JSONResponse(preview,headers={"Cache-Control":"no-store"})


@app.post("/analyze/audio")
async def analyze_audio(source: ReviewedAudio) -> Report:
    return await assess(await AudioAdapter().extract(source),source.live)


from fastapi.responses import FileResponse

@app.get("/helper.js",include_in_schema=False)
def helper():
    return FileResponse(Path(__file__).parent/"frontend/helper.js",media_type="text/javascript")

@app.get("/alerts/{lang}/{level}",include_in_schema=False)
def alert(lang:Literal["te","hi","en"],level:Literal["High","Medium","Low","Insufficient"]):
    return FileResponse(Path(__file__).parent/"frontend/voices"/f"{lang}-{level}.wav",media_type="audio/wav")
