"""UI for scoped moderation, invitations and two independent confirmations."""
import streamlit as st
import security
from fastapi import HTTPException
import sqlite3

def translated_action(action,t):
    code,_,suffix=action.partition(" ")
    actions={
        "Dashboard registration":t(action,"ఖాతా నమోదు","खाता पंजीकरण"),
        "Dashboard login":t(action,"ప్రవేశం","साइन इन"),
        "Dashboard logout":t(action,"నిష్క్రమణ","साइन आउट"),
        "API login":t(action,"API ప్రవేశం","API लॉगिन"),
        "API logout":t(action,"API నిష్క్రమణ","API लॉगआउट")}
    if action in actions:return actions[action]
    verb={"promote":t("promote","నిర్వాహక హోదా","प्रशासक बनाया"),
          "hide":t("hide","దాచారు","छिपाया"),
          "create":t("create","ఫిర్యాదు నమోదు","रिपोर्ट दर्ज"),
          "confirm":t("confirm","నిర్ధారణ","पुष्टि")}.get(code,t(code,"చర్య","कार्रवाई"))
    return (verb+" "+suffix).strip()

def community(user,t):
    with st.expander(t("Community reports","సమూహ నివేదికలు","सामुदायिक रिपोर्ट")):
        try:
            role=security.action(user,"role")
            admin=role=="admin"
            st.caption(t("Administrator","నిర్వాహకుడు","प्रशासक") if admin else t("Job seeker","ఉద్యోగార్థి","नौकरी खोजने वाला"))
            st.caption(t("Unverified allegations. Only domain and category are shared after two other accounts confirm. Use fictional domains for demos.",
                         "ఇవి ధృవీకరించని ఫిర్యాదులు. మరో ఇద్దరు నిర్ధారించాక డొమైన్, రకం మాత్రమే కనిపిస్తాయి. డెమోలో కల్పిత డొమైన్లు వాడండి.",
                         "ये अपुष्ट शिकायतें हैं। दो अन्य खातों की पुष्टि के बाद केवल डोमेन और श्रेणी साझा होंगे। डेमो में काल्पनिक डोमेन इस्तेमाल करें।"))
            names={"fee":t("Payment","చెల్లింపు","भुगतान"),"identity":t("Identity","గుర్తింపు","पहचान"),"impersonation":t("Impersonation","నకిలీ గుర్తింపు","फ़र्ज़ी पहचान")}
            def change(op,**kw):
                security.limit(user+":reports",30)
                return security.action(user,op,**kw)
            domain=st.text_input(t("Domain only","డొమైన్ మాత్రమే","सिर्फ़ डोमेन"),placeholder="jobs.example",max_chars=253)
            cat=st.selectbox(t("Category","రకం","श्रेणी"),list(names),format_func=names.get)
            if st.button(t("Submit report","ఫిర్యాదు పంపండి","रिपोर्ट भेजें")):
                change("create",domain=domain,category=cat)
            st.write(t("My reports · share the private code with witnesses","నా ఫిర్యాదులు · సాక్షులకు మాత్రమే కోడ్ ఇవ్వండి","मेरी रिपोर्ट · कोड केवल गवाहों को दें"))
            for r in security.action(user,"mine"):
                st.text(f"{r['domain']} · {names[r['category']]} · {r['votes']}/2")
                st.code(r['id'],language=None)
            code=st.text_input(t("Private review code","రహస్య కోడ్","निजी समीक्षा कोड"),max_chars=16)
            if len(code)==16:
                r=security.action(user,"preview",code)
                st.text(r["domain"]+" · "+names[r["category"]])
                if st.button(t("I independently confirm","నేను స్వతంత్రంగా నిర్ధారిస్తున్నాను","मैं स्वतंत्र रूप से पुष्टि करता हूँ")):
                    change("confirm",code=code)
                    st.success(t("Recorded","నమోదైంది","दर्ज हो गया"))
            st.write(t("Published reports","ప్రచురిత ఫిర్యాదులు","प्रकाशित रिपोर्ट"))
            for r in security.action(user,"public"):st.text(r["domain"]+" · "+names[r["category"]])
            if admin:
                st.write(t("Moderation","నిర్వహణ","समीक्षा"))
                for r in security.action(user,"moderate"):
                    st.text(f"{r['domain']} · {names[r['category']]} · {r['votes']}")
                    if st.button(t("Hide","దాచు","छिपाएँ"),key="hide"+security.report_ref(r["id"])):
                        change("hide",code=r["id"])
                        st.rerun()
                st.write(t("Audit log","ఆడిట్ చరిత్ర","ऑडिट लॉग"))
                for a in security.action(user,"audit"):
                    st.text(f"{a['utc']} UTC · {a['actor']} · {translated_action(a['action'],t)}")
        except (sqlite3.Error,HTTPException) as e:
            st.warning(str(getattr(e,"status_code",503))+" · "+t(getattr(e,"detail","Service unavailable."),"వివరాలు లేదా అనుమతి సరిచూడండి.","विवरण या अनुमति जाँचें।"))

