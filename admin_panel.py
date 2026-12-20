"""Streamlit moderation workspace. All privileged operations recheck the database role."""
import sqlite3
import streamlit as st
from fastapi import HTTPException
import security
from community import translated_action


def route(user, t):
    s = st.session_state
    if not s.get("_admin_session"):
        return
    try:
        if security.action(user, "role") != "admin":
            raise HTTPException(403, "Admin only.")
        if s.get("_offer_view"):
            if st.button(t("Back to admin dashboard","నిర్వాహక పేజీకి తిరిగి","प्रशासक पृष्ठ पर वापस जाएँ")):
                s["_offer_view"] = False
                st.rerun()
            return
        with st.container(key="moderator"):
            st.caption("VerifiHire  /  " + user)
            st.title(t("Admin dashboard","నిర్వాహక పేజీ","प्रशासक डैशबोर्ड"))
            with st.container(horizontal=True):
                if st.button(t("Check an offer","ఆఫర్ తనిఖీ","प्रस्ताव जाँचें")):
                    s["_offer_view"] = True
                    st.rerun()
                st.button(t("Refresh","తాజా సమాచారం","रीफ़्रेश करें"))
                if st.button(t("Sign out","లాగ్ అవుట్","साइन आउट")):
                    try:
                        with security.transaction() as db:
                            security.audit(db,user,"Dashboard logout")
                    finally:
                        s.clear()
                    st.rerun()
            reports = security.action(user, "moderate")
            events = security.action(user, "audit")
            live = sum(r["votes"] >= 2 for r in reports)
            pending = t("Pending","పరిశీలనలో","लंबित")
            published = t("Published","ప్రచురించినవి","प्रकाशित")
            st.caption(t("Latest 100 visible reports and 100 audit entries · UTC",
                         "తాజా 100 నివేదికలు మరియు 100 నమోదు వివరాలు · UTC",
                         "नवीनतम 100 रिपोर्ट और 100 गतिविधियाँ · UTC"))
            cols = st.columns(3)
            for col,label,n in zip(cols,[pending,published,t("Events","చర్యలు","गतिविधियाँ")],
                                   [len(reports)-live,live,len(events)]):
                col.metric(label,n,border=True)
            queue,log = st.tabs([t("Moderation","నివేదికల సమీక్ష","रिपोर्ट समीक्षा"),
                                 t("Audit log","ఆడిట్ చరిత్ర","ऑडिट लॉग")])
            with queue:
                labels = {"fee":t("Payment","చెల్లింపు","भुगतान"),
                          "identity":t("Identity","గుర్తింపు","पहचान"),
                          "impersonation":t("Impersonation","నకిలీ గుర్తింపు","प्रतिरूपण")}
                st.caption(t("Two independent account confirmations publish a report. Hiding removes it from public view.",
                             "ఇద్దరు నిర్ధారించిన తర్వాత నివేదిక కనిపిస్తుంది. దాచినవి ప్రజలకు కనిపించవు.",
                             "दो अलग खातों की पुष्टि पर रिपोर्ट प्रकाशित होती है। छिपाने पर वह सार्वजनिक सूची से हट जाती है।"))
                choice = st.selectbox(t("Report status","స్థితి","स्थिति"),[t("All","అన్నీ","सभी"),pending,published])
                visible = [r for r in reports if choice not in (pending,published)
                           or (choice==published)==(r["votes"]>=2)]
                if not visible:
                    st.info(t("No reports in this view.","నివేదికలు లేవు.","यहाँ कोई रिपोर्ट नहीं है।"))
                for r in visible:
                    ref = security.report_ref(r["id"])
                    with st.container(border=True):
                        st.text(r["domain"])
                        label = published if r["votes"]>=2 else pending
                        st.caption(f'{labels[r["category"]]} · {label} · {r["votes"]}/2 · {ref}')
                        if st.checkbox(t("Confirm removal from view","దాచడానికి నిర్ధారించండి","छिपाने की पुष्टि करें"),key="confirm"+ref):
                            if st.button(t("Hide report","నివేదిక దాచండి","रिपोर्ट छिपाएँ"),key="hide"+ref):
                                security.limit(user+":admin")
                                security.action(user,"hide",r["id"])
                                st.rerun()
            with log:
                term = st.text_input(t("Search by user, action or reference","పేరు, చర్య లేదా సూచనతో వెతకండి","नाम, कार्रवाई या संदर्भ खोजें"),max_chars=80).strip().casefold()
                lines = [f'{a["utc"]} UTC · {a["actor"]} · {translated_action(a["action"],t)}' for a in events]
                matches = [line for line in lines if term in line.casefold()]
                if matches:
                    st.text("\n".join(matches))
                else:
                    st.info(t("No matching events.","చర్యలు లేవు.","कोई गतिविधि नहीं मिली।"))
    except (HTTPException,sqlite3.Error,OSError) as exc:
        code = getattr(exc,"status_code",503)
        if code in (401,403):
            s.clear()
        st.warning(str(code)+" · "+t("Unable to complete this action. Refresh and try again.",
                                    "చర్య పూర్తికాలేదు. మళ్లీ ప్రయత్నించండి.","कार्रवाई पूरी नहीं हुई। फिर प्रयास करें।"))
        if st.button(t("Reload","మళ్లీ తెరవండి","फिर खोलें")):
            st.rerun()
    st.stop()
