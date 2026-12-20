"""Single-process dashboard. Reuse the API event generator without a second server."""
import asyncio
import html
import re
import streamlit as st
from fastapi import HTTPException
from pydantic import ValidationError
from adapters import TextAdapter, TextRequest, AudioAdapter, ReviewedAudio
from audio_validator import transcribe
from verification import LinkAdapter, LinkRequest
from image_adapter import recognize, ReviewedImage, ImageAdapter
from api import events, configured

st.set_page_config(page_title="VerifiHire · Offer review", page_icon=":material/shield:", layout="wide")
from analyze import warm
warm()
from local_auth import require_local
from languages import switch,t,guide,explain,login,localized,local_report,media_choice
from community import community
from admin_panel import route as admin_route
import security
st.html("<style>[data-testid=stHeader]{display:none!important}.st-key-lang{max-width:100%;padding:6px 12px;position:relative;z-index:10} [data-testid=stMainBlockContainer]{overflow-wrap:anywhere} @media(max-width:400px){[data-testid=stMainBlockContainer]{padding-inline:10px!important}}</style>")
from pathlib import Path
import base64

def asset(name):
    return (Path(__file__).parent / "frontend" / name).read_text(encoding="utf-8-sig")

def render_background():
    # The decorative layer never participates in form events.
    st.html("<style>"+asset("dashboard.css")+"</style>")
    backdrop=st.components.v2.component("vh_dashboard_background",
        html='<div class="scene" aria-hidden="true"><canvas id="sky"></canvas><canvas id="orb" width="1400" height="1400"></canvas></div>',
        css=asset("sky.css"),js=asset("dashboard.js"))
    with st.container(key="vhsky"):
        backdrop(key="dashboard_sky")

with st.container(key="lang"):switch()
if st.session_state.get("language",0):
    render_background()
    with st.container(key="vhmain"):
        if not st.session_state.get("_local_user"):login()
        admin_route(st.session_state["_local_user"],t)
        localized(st.session_state["_local_user"])
require_local()
s = st.session_state
s.setdefault("history", [])
s.setdefault("serial", 0)
s.setdefault("epoch", 0)
s.setdefault("votes", {})
prefix=str(s.epoch)+"_"


def invalidate():
    s.pop("report", None)
    s.pop("last_message",None)
    s.pop("answer",None)


def drop_audio():
    invalidate()
    for k in ("audio_result","audio_words","audio_confirm","audio_live"):
        s.pop(k,None)
    s.audio_version=s.get("audio_version",0)+1


def changed_words():
    invalidate()
    s.audio_confirm=False
    s.audio_live=False


def switch_tab():
    drop_audio()
    s.pop("audio_consent",None)


def view_changed():
    invalidate()
    s.classic_off=not s.classic


def clear():
    keep_tabs=s.get("classic",False) or ("source" in s and not s.get("classic_off"))
    user=s["_local_user"]
    admin=s.get("_admin_session",False)
    next_epoch=s.epoch+1
    s.clear()
    s["_local_user"]=user
    s["_admin_session"]=admin
    s.epoch=next_epoch
    s.classic=keep_tabs


def check_line(c):
    icon = {"PASS":"check_circle","UNKNOWN":"help","WARNING":"warning","FAIL":"error"}[c["status"]]
    st.text(c["status"]+" · "+c["explanation"])
    st.caption(f":material/{icon}: {c['source']} · {c['timestamp'][:19]} UTC"+(" · cached" if c.get("cached") else ""))


async def review(adapter, request):
    item = await adapter.extract(request)
    async for kind, data in events(item, request.live):
        if kind == "check":
            check_line(data)
        else:
            return local_report(data,item)


def highlight(text, flags):
    patterns = {"free_email":r"@(?:gmail|hotmail|outlook|yahoo)\.com","mismatch":r"@[\w.-]+","pay":r"(?:₹|INR|Rs\.?)\s*[\d,]+","http_url":r"http://","spelling":r"\b(?:recieve|congratultions|oppurtunity|immediatly|regestration|salery|interveiw|compny)\b","payment":r"\b(?:pay|deposit|registration fee|processing fee|payment)\b",
                "urgency":r"\b(?:immediately|urgent|act now|today only|within \d+ (?:minutes?|hours?))\b",
                "sensitive":r"\b(?:bank details|bank account|otp|passport|aadhaar|pan card|id proof)\b",
                "chat_only":r"\b(?:whatsapp|telegram)\b","path":r"\b(?:pay|register|fee|payment)\b"}
    pattern = "|".join(patterns[f["id"]] for f in flags if f["id"] in patterns)
    if pattern and re.search(pattern,text,re.I):
        # Escape all user text before adding only fixed mark tags.
        parts = re.split("("+pattern+")", text, flags=re.I)
        with st.expander("Highlighted wording", expanded=True):
            st.html("<p>"+"".join("<mark>"+html.escape(v)+"</mark>" if i%2 else html.escape(v)
                                 for i,v in enumerate(parts))+"</p>")


compose=st.components.v2.component("offer_composer",html=asset("composer.html"),
                                    css=asset("composer.css"),js=asset("composer.js"))
render_background()
admin_route(s["_local_user"],t)
with st.container(horizontal=True, vertical_alignment="center",key="vhnav"):
    with st.container(key="brand",width="stretch"):
        st.html('<div class="vhword">VerifiHire</div>')
    st.button("Clear session",on_click=clear,icon=":material/delete:",type="tertiary")

    if st.button("Sign out",icon=":material/logout:",type="tertiary"):
        with security.transaction() as db:security.audit(db,s["_local_user"],"Dashboard logout")
        s.clear()
        st.rerun()

with st.container(key="vhmain"):
    guide()
    # Keep the original tabbed controls as an accessible fallback.
    classic=s.get("classic",False) or ("source" in s and not s.get("classic_off"))
    if classic:
        tabs = st.tabs(["Text","Image","Link","Audio"], on_change=switch_tab, key="source")
        mode = next(i for i,t in enumerate(tabs) if t.open)
        value, ready, confidence = "", True, None
        with tabs[mode]:
            if mode==0:
                value = st.text_area("Offer, email or chat",key=prefix+"f0",height=180,max_chars=30000,
                    placeholder="Paste the full message here…",on_change=invalidate)
            elif mode==1:
                hint=media_choice(invalidate)
                upload = st.file_uploader("Screenshot · PNG or JPEG up to 5 MiB",type=["png","jpg","jpeg"],on_change=invalidate)
                ready=False
                if upload:
                    if s.get("image_id") != (upload.file_id,hint):
                        try:
                            with st.spinner("Reading screenshot locally…"):
                                s.preview=recognize(upload.getvalue(),hint)
                            s.image_id=(upload.file_id,hint)
                        except HTTPException as err:
                            st.error(err.detail)
                    if s.get("image_id")== (upload.file_id,hint):
                        confidence=s.preview["confidence"]
                        st.caption(s.preview["engine"]+" · "+" ".join(s.preview["warnings"]))
                        value=st.text_area("Correct the extracted text",s.preview["text"],height=160,
                                           key="ocr"+hint+upload.file_id,on_change=invalidate)
                        ready=st.checkbox("I reviewed this text",key="confirm"+upload.file_id+str(hash(value)),on_change=invalidate)
            elif mode==3:
                ready=False
                hint=media_choice(drop_audio)
                st.caption("Audio · WAV, MP3, M4A or OGG · 5 MiB · 3 minutes maximum. Transcription runs locally.")
                consent=st.checkbox("I have permission to process this recording and consent to transcription.",
                                    key="audio_consent",on_change=drop_audio)
                if consent:
                    if "audio_result" not in s:
                        clip=st.file_uploader("Recruiter recording", type=["wav","mp3","m4a","ogg"],
                                              key=prefix+"clip"+str(s.get("audio_version",0)))
                        if st.button("Transcribe recording",disabled=clip is None):
                            try:
                                with st.spinner("Validating and transcribing locally?"):
                                    s.audio_result=transcribe(clip.getvalue(),clip.type,clip.name,hint)
                                st.rerun()
                            except HTTPException as err:
                                st.error(err.detail)
                    else:
                        preview=s.audio_result
                        st.success(f"Transcribed {preview['duration_seconds']} seconds with Faster-Whisper")
                        st.caption(" ".join(preview["warnings"])+" Remove private details and irrelevant speaker turns.")
                        value=st.text_area("Review and edit transcript",preview["text"],height=170,
                                           max_chars=30000,key="audio_words",on_change=changed_words)
                        ready=st.checkbox("I reviewed this transcript",key="audio_confirm",on_change=invalidate)
                    st.button("Clear recording and transcript",on_click=drop_audio)
            else:
                value=st.text_input("Offer URL",key=prefix+"f2",placeholder="https://example.com/jobs",on_change=invalidate)
                st.caption("Only the address is checked. The page is never opened.")
        with st.expander("Optional employer details"):
            company=st.text_input("Company name",key=prefix+"f3",on_change=invalidate)
            email=st.text_input("Recruiter email",key=prefix+"f4",on_change=invalidate)
            website=st.text_input("Website including https://",key=prefix+"f5",on_change=invalidate) if mode!=2 else ""
            salary=st.number_input("Monthly pay in INR",key=prefix+"f6",min_value=1,value=None,step=1,on_change=invalidate)
        live=st.toggle("Run live domain checks",key="audio_live" if mode==3 else prefix+"f7",on_change=invalidate,disabled=mode==3 and not ready)
        st.caption("When enabled, Google Public DNS receives the first host and email domain. NIXI receives .in registration domains. Verisign receives the registration domain for .com and .net. If registration lookup fails, Who-Dat (who-dat.as93.net) receives only the registration domain.")
        submit=st.button("Assess risk",icon=":material/search:",type="primary",width="stretch",
                         disabled=not ready or not value.strip())
    else:
        st.html("""<section class="hero"><span>Offer verification</span><h1>Check a job or internship offer</h1><p>Review warning signs before you pay or share personal details.</p></section>""")
        ui=compose(key=prefix+"composer",data=s.get("answer",{}),
                   on_action_change=lambda:None,on_clear_change=invalidate)
        action=ui.action or {}
        if not isinstance(action,dict) or (action and (not isinstance(action.get("id"),str) or
                action.get("op") not in ("submit","audio","image") or
                (action.get("op")=="submit" and (
                    action.get("mode") not in (0,1,2,3) or
                    any(not isinstance(action.get(k),str) for k in ("text","company","email","website","salary")) or
                    len(action.get("salary",""))>12 or
                    any(type(action.get(k))!=bool for k in ("reviewed","live")))) or
                (action.get("op") in ("image","audio") and (
                    any(not isinstance(action.get(k),str) for k in ("bytes","name","mime")) or len(action.get("bytes",""))>7000000)))):
            action={}
            st.error("Invalid request. Please reload the page.")
        op=action.get("op")
        value=s.get("last_message","")
        submit=op=="submit"
        with st.expander("Image and audio language"):
            hint=media_choice()
            st.caption("Choose before uploading. Review names, amounts and code-switching before submitting.")
        if op in ("image","audio"):
            invalidate()
            response={"id":action["id"]}
            try:
                security.limit(s["_local_user"]+":extract")
                raw=base64.b64decode(action["bytes"],validate=True)
                with st.spinner("Reading image…" if op=="image" else "Transcribing locally…"):
                    if op=="audio":
                        if action.get("consent") is not True:
                            raise HTTPException(403,"Permission required.")
                        preview=transcribe(raw,action["mime"],action["name"],hint)
                    else:
                        preview=recognize(raw,hint)
                response["preview"]=preview
                s.ocr_score=preview.get("confidence")
            except (HTTPException,ValueError) as err:
                response["error"]=getattr(err,"detail","Invalid attachment.")
            s.answer=response
            st.rerun()
        if submit:
            value,mode=action["text"],action["mode"]
            ready=action["reviewed"]
            confidence=s.get("ocr_score")
            company,email,website,salary,live=[action[k] for k in ("company","email","website","salary","live")]
        st.caption(":material/lock: Local analysis · "+("ML + rules" if configured() else "Rules only")+" · External checks are opt-in")
    with st.expander("Session & history" if not classic else "Session options",expanded=classic):
        remember=st.checkbox("Keep score summaries in this session",key=prefix+"f8")
        with st.expander(f"Session history ({len(s.history)})"):
            for row in reversed(s.history):
                st.text(row)
            if st.button("Delete history"):
                s.history=[]
                st.rerun()

        st.toggle("Use classic input tabs",key="classic",on_change=view_changed)
        st.caption("Offers stay in this session. Successful domain checks can be reused for five minutes.")
    if submit:
        invalidate()
        if not classic:
            s.answer={"id":action["id"]}
            s.last_message=value
        fields=dict(company_name=company or None,contact_email=email or None,
                    website=website or None,monthly_inr=int(salary) if str(salary).isdigit() else (salary or None),live=live)
        try:
            security.limit(s["_local_user"]+":analyze")
            if mode==3:
                adapter,request=AudioAdapter(),ReviewedAudio(text=value,confirmed=ready,**fields)
            elif mode==2:
                adapter,request=LinkAdapter(),LinkRequest(url=value,**fields)
            elif mode==1:
                adapter,request=ImageAdapter(),ReviewedImage(text=value,confidence=confidence,confirmed=ready,**fields)
            else:
                adapter,request=TextAdapter(),TextRequest(text=value,**fields)
            slot=st.empty()
            with slot.container():
                with st.spinner("Running checks…"):
                    s.report=asyncio.run(review(adapter,request))
            slot.empty()
            s.serial+=1
            if remember:
                s.history.append(f"{s.serial} · {s.report['input_type']} · {s.report['risk_level']} · {s.report['risk_score'] if s.report['risk_score'] is not None else '—'}")
                st.rerun()
        except ValidationError as e:
            msg="Check these fields — "+", ".join(str(i["loc"][-1]) for i in e.errors())
            if classic:
                st.error(msg)
            else:
                s.answer["error"]=msg
        except HTTPException as e:
            if classic:
                st.error(e.detail)
            else:
                s.answer["error"]=e.detail
        if not classic:
            st.rerun()
    if "report" not in s:
        with st.expander("How to read the score"):
            for color,label,detail in [("green","Low · 0–29","Few configured signals"),("orange","Medium · 30–64","Verify the details before acting"),("red","High · 65–100","Pause before paying or sharing data")]:
                st.badge(label,color=color)
                st.caption(detail)
            st.caption("A score combines available signals. It is not a probability of fraud.")
    else:
        st.header("Risk assessment")
        d=s.report
        score=d["risk_score"]
        if score is None:
            st.warning("Insufficient evidence. Add the full offer text.")
        else:
            st.html(f'<div role="status" data-vh-result="{s.serial}" style="font-weight:600">{d["risk_level"]} · {score}/100</div>')
            st.echarts_chart({"series":[{"type":"gauge","startAngle":180,"endAngle":0,
                "center":["50%","80%"],"radius":"135%","axisLine":{"lineStyle":{"width":16,
                "color":[[.3,"#15836b"],[.65,"#df961a"],[1,"#ca4343"]]}},
                "axisLabel":{"show":False},"splitLine":{"show":False},"axisTick":{"show":False},
                "pointer":{"length":"70%","width":4},"detail":{"offsetCenter":[0,"12%"],
                "fontSize":19,"formatter":"{value}/100 · "+d["risk_level"]},
                "data":[{"value":score}]}]},height=190,alt=f"{d['risk_level']} risk, {score} out of 100")
        explain(d)
        st.text(d["explanation"])
        if d["shap_points"]:
            st.text("SHAP · priority points from zero baseline")
            st.text("Model {model:+.1f}    Rules {rules:+.1f}".format(**d["shap_points"]))
        if d["calibrated"]:
            calibrated=d["calibrated"]
            st.metric("Calibrated fraud probability · text",f"{calibrated['probability']:.1%}")
            st.caption("The probability estimates how often similar messages are fraudulent. Evidence near 80% is limited. Use the priority score to decide what to review.")
            if .75 <= calibrated["probability"] < .85:
                st.warning("Uncertain estimate. In the latest evaluation, only 3 of 11 offers scored from 75% to below 85% were fraudulent. Verify independently before acting.")
            verdict="Flag for review" if calibrated["probability"]>=calibrated["threshold"] else "Below review threshold"
            st.caption(f"Phase 2 text classifier · {verdict} at {calibrated['threshold']:.1%}. Calibrated on development data. The priority gauge includes safety overrides and is not a probability.")
            if calibrated["probability"]>=calibrated["threshold"] and d["risk_level"]=="Low":
                st.warning("The second model flags this message. Verify independently before proceeding.")
            with st.expander("SHAP · text estimate (log odds)"):
                st.text(f"Baseline {calibrated['base']:+.2f}")
                for k,v in calibrated["shap"].items():
                    st.text(f"{k}  {v:+.2f}")
        st.markdown("[Report cybercrime](https://cybercrime.gov.in/Webform/Index.aspx) · [Report suspect identifiers](https://cybercrime.gov.in/Webform/cyber_suspect.aspx)")
        highlight(value,d["triggered_rules"])
        with st.expander("Risk breakdown"):
            for flag in d["triggered_rules"]:
                st.text(f"+{flag['weight']}  {flag['description']}")
            st.caption(f"Rule score {d['rule_score']}/100 · capped at 100")
            if d["ml_probability"] is not None:
                st.caption(f"Model output {d['ml_probability']:.1%} · uncalibrated. Blend uses 55% model and 45% rules before overrides.")
                if d["top_terms"]:
                    st.markdown("**Words increasing the model score**")
                    for term in d["top_terms"]:
                        st.text(f"{term['term']}  +{term['contribution']:.3f}")
            else:
                st.caption("Rules only for this input.")
        st.header("Recommended actions")
        for a in d["recommended_actions"]:
            st.markdown("• "+a)
        if d["live_verification"]:
            with st.expander("Verification results",expanded=True):
                for c in d["live_verification"]:
                    check_line(c)
        for w in d["warnings"]:
            st.caption(w)
        st.caption("Was this report helpful? Feedback stays in this session.")
        if st.feedback("thumbs",key=prefix+"vote"+str(s.serial)) is not None:
            s.votes[s.serial]=s[prefix+"vote"+str(s.serial)]
            st.caption("Feedback recorded for this session.")
    st.caption("This assessment cannot prove fraud or confirm legitimacy. Verify the offer independently.")

with st.container(key="community"):
    community(s["_local_user"],t)
