"""Localised student flows, with no offer text sent to translation services."""
import asyncio, sqlite3
import streamlit as st
from fastapi import HTTPException
from pydantic import ValidationError
from local_auth import dashboard_login
import security

LANGS=["English","తెలుగు","हिन्दी"]
def t(en,te,hi):
    return (en,te,hi)[st.session_state.get("language",0)]

def switch():
    s=st.session_state
    n=s.get("language",0)
    lang=st.segmented_control("Language · భాష · भाषा",LANGS,default=LANGS[n],key="language_choice",label_visibility="collapsed")
    if lang and n!=LANGS.index(lang):
        s.language=LANGS.index(lang)
        st.rerun()

def reset(user=None):
    s=st.session_state
    lang=s.get("language",0)
    admin=s.get("_admin_session",False)
    if not user and s.get('_local_user'):
        with security.transaction() as db:security.audit(db,s['_local_user'],'Dashboard logout')
    s.clear()
    s.language=lang
    if user:
        s["_local_user"]=user
        s["_admin_session"]=admin
    st.rerun()

def login():
    st.title("VerifiHire")
    st.write(t("","ఉద్యోగ ఆఫర్‌ను తనిఖీ చేయండి","नौकरी के प्रस्ताव की जाँच करें"))
    roles=[t("User","వినియోగదారు","उपयोगकर्ता"),t("Admin","నిర్వాహకుడు","प्रशासक")]
    admin=st.radio(t("Sign in as","ప్రవేశ రకం","लॉगिन प्रकार"),roles,horizontal=True)==roles[1]
    signup=not admin and st.toggle(t("","కొత్త ఖాతా","नया खाता"))
    with st.form("entry",clear_on_submit=True):
        name=st.text_input(t("","వినియోగదారు పేరు (3–32)","उपयोगकर्ता नाम (3–32)"),max_chars=32)
        password=st.text_input(t("","పాస్‌వర్డ్ (12–128)","पासवर्ड (12–128)"),type="password",max_chars=128)
        confirm=st.text_input(t("","పాస్‌వర్డ్ మళ్లీ రాయండి","पासवर्ड दोहराएँ"),type="password") if signup else ""
        if st.form_submit_button(t("","కొనసాగండి","आगे बढ़ें")):
            try:
                user,_=dashboard_login(dict(username=name,password=password,confirm=confirm,
                    role="admin" if admin else "job_seeker",mode="register" if signup else "login"))
                if user:
                    st.session_state["_admin_session"]=admin
                    reset(user)
            except HTTPException as exc:
                st.error(str(exc.status_code)+" · "+t("Check your role or try later.","ప్రవేశ రకం తనిఖీ చేయండి లేదా తర్వాత ప్రయత్నించండి.","लॉगिन प्रकार जाँचें या बाद में प्रयास करें।"))
                st.stop()
            except (sqlite3.Error,OSError):pass
            st.error(t("","పేరు, పాస్‌వర్డ్ సరిచూసి మళ్లీ ప్రయత్నించండి.","नाम और पासवर्ड जाँचकर फिर प्रयास करें।"))
    st.stop()

def guide():
    s=st.session_state
    with st.expander(t("Quick tour · replay","మళ్లీ చూడండి · సూచనలు","फिर देखें · परिचय"),expanded=not s.get("tour_seen",False)):
        st.markdown(t("1. Paste a message or pick a file or link.\n2. Review extracted words and remove private details.\n3. Add employer details and choose whether to check domains.\n4. Assess risk, then review evidence and verify independently.",
        "1. సందేశం, ఫైల్ లేదా లింక్ ఎంచుకోండి.\n2. సేకరించిన పదాలు సరిచూసి వ్యక్తిగత వివరాలు తొలగించండి.\n3. సంస్థ వివరాలు ఇచ్చి డొమైన్ తనిఖీని ఎంచుకోండి.\n4. ప్రమాదాన్ని అంచనా వేసి ఆధారాలు సరిచూడండి.",
        "1. संदेश लिखें या फ़ाइल या लिंक चुनें।\n2. निकाले गए शब्द जाँचें और निजी जानकारी हटाएँ।\n3. कंपनी का विवरण दें और डोमेन जाँच चुनें।\n4. जोखिम और कारण देखें और स्वतंत्र रूप से पुष्टि करें।"))
    s.tour_seen=True

def speak(d,language=None):
    def t(*args):return args[st.session_state.get("language",0) if language is None else language]
    levels={"High":t("High risk. Pause before paying.","అధిక ప్రమాదం. చెల్లింపు చేయకండి.","उच्च जोखिम। भुगतान रोकें।"),
            "Medium":t("Medium risk. Verify first.","మధ్యస్థ ప్రమాదం. ముందుగా సరిచూడండి.","मध्यम जोखिम। पहले पुष्टि करें।"),
            "Low":t("Low risk. Verify independently.","తక్కువ ప్రమాదం. స్వతంత్రంగా సరిచూడండి.","कम जोखिम। स्वतंत्र रूप से जाँचें।"),
            "Insufficient evidence":t("More information needed.","మరింత సమాచారం అవసరం.","अधिक जानकारी चाहिए।")}
    text=levels[d["risk_level"]]+" "+str(d["risk_score"] if d["risk_score"] is not None else "")
    st.write(text)
    import base64
    from pathlib import Path
    voice=Path(__file__).parent/"frontend"/"voices"/(t("en","te","hi")+"-"+d["risk_level"].split()[0]+".wav")
    audio="data:audio/wav;base64,"+base64.b64encode(voice.read_bytes()).decode("ascii")
    widget=st.components.v2.component("vh_voice",html='<button type="button"></button><span role="status"></span>',
        css="button{background:#17366e;color:white;padding:10px 16px;border:1px solid #729aff;border-radius:20px;cursor:pointer}",
        js="""export default function({parentElement:r,data:d}){
        const b=r.querySelector('button'),s=r.querySelector('span');b.textContent=d.label;b.lang=d.lang;
        b.onclick=()=>{s.textContent='';b.dataset.playing='false';
        const fallback=()=>{if(b.clip)b.clip.pause();b.clip=new Audio(d.audio);
        b.clip.onplaying=()=>b.dataset.playing='true';
        b.clip.play().catch(()=>s.textContent=d.error)};
        if(!window.speechSynthesis){fallback();return}
        const u=new SpeechSynthesisUtterance(d.text);u.lang=d.lang;
        const v=speechSynthesis.getVoices().find(v=>v.lang.replace('_','-').startsWith(d.lang.slice(0,2)));
        if(!v){fallback();return}u.voice=v;u.onstart=()=>b.dataset.playing='true';
        u.onerror=()=>fallback();speechSynthesis.cancel();speechSynthesis.speak(u)}
        }""")
    widget(key="read_risk",data=dict(text=text,audio=audio,lang=t("en-IN","te-IN","hi-IN"),
        label=t("Read result aloud","ఫలితం వినండి","परिणाम सुनें"),
        error=t("Voice unavailable. Install a language voice.","ఈ భాష వాయిస్ అందుబాటులో లేదు.","इस भाषा की आवाज़ उपलब्ध नहीं है।")))

def localized(user):
    from api import assess
    from adapters import TextAdapter,TextRequest,AudioAdapter,ReviewedAudio
    from image_adapter import recognize,ImageAdapter,ReviewedImage
    from audio_validator import transcribe
    from verification import LinkAdapter,LinkRequest
    from community import community
    s=st.session_state
    st.title("VerifiHire")
    if st.button(t("","లాగ్ అవుట్","साइन आउट")):reset()
    if st.button(t("","సెషన్ తొలగించండి","सत्र साफ़ करें")):reset(user)
    guide()
    st.header(t("","ఉద్యోగం లేదా ఇంటర్న్‌షిప్ తనిఖీ","नौकरी या इंटर्नशिप जाँचें"))
    kinds=t([],["సందేశం","చిత్రం","లింక్","ఆడియో","పత్రం"],["संदेश","चित्र","लिंक","ऑडियो","दस्तावेज़"])
    mode=kinds.index(st.radio(t("","రకం","प्रकार"),kinds,horizontal=True))
    try:
        initial=""
        file=None
        hint=media_choice() if mode in (1,3) else "auto"
        if mode==3:st.caption(t("","3 నిమిషాలు · 5 MiB","3 मिनट · 5 MiB"))
        if mode in (1,3,4):
            file=st.file_uploader(t("","ఫైల్ ఎంచుకోండి","फ़ाइल चुनें"),type={1:["png","jpg","jpeg"],3:["wav","mp3","m4a","ogg"],4:["txt","md"]}[mode],key="file"+str(mode))
            if mode==3 and not st.checkbox(t("","ఈ రికార్డింగ్ వాడటానికి అనుమతి ఉంది","इस रिकॉर्डिंग के उपयोग की अनुमति है")):
                file=None
            if file:
                key=(mode,file.file_id,hint)
                if s.get("filekey")!=key:
                    security.limit(user+":extract")
                    if mode==4: words=file.getvalue().decode("utf-8-sig")
                    else:
                        info=recognize(file.getvalue(),hint) if mode==1 else transcribe(file.getvalue(),file.type,file.name,hint)
                        words=info["text"]
                        s.media_engine=info["engine"]+" · "+info.get("language","")
                        s.media_notes=info.get("warnings",[])
                    s.filekey=key
                    s.words=words
                initial=s.words
                if mode in (1,3):
                    st.caption(s.get("media_engine",""))
                    st.caption(t("","పేర్లు, మొత్తాలు, నిరాకరణలను సవరించండి. భాష మారితే తప్పులు రావచ్చు.","नाम, राशि और नकार जाँचें। भाषा बदलने पर त्रुटियाँ हो सकती हैं।"))
                    if any("Only English" in note or "English OCR fallback" in note for note in s.get("media_notes",[])):
                        st.warning(t("","ఆంగ్ల భాష మాత్రమే అందుబాటులో ఉంది","केवल अंग्रेज़ी उपलब्ध है"))
        text=st.text_area(t("","ఆఫర్ లేదా లింక్","प्रस्ताव या लिंक"),initial,max_chars=30000,key=str((mode,getattr(file,"file_id",None),hint)))
        ready=mode not in (1,3) or (file and st.checkbox(t("","సేకరించిన పదాలు సరిచూశాను","मैंने निकाले गए शब्द जाँचे हैं"),key="review"+str((file.file_id,hash(text)))))
        with st.expander(t("","సంస్థ వివరాలు","कंपनी का विवरण")):
            company=st.text_input(t("","సంస్థ పేరు","कंपनी का नाम"))
            mail=st.text_input(t("","ఈమెయిల్","ईमेल"))
            site=st.text_input(t("","వెబ్‌సైట్","वेबसाइट")) if mode!=2 else ""
            pay=st.text_input(t("","నెల జీతం ₹","मासिक वेतन ₹"))
        live=st.checkbox(t("","డొమైన్‌ను Google DNS, NIXI, Verisign / Who-Dat తో తనిఖీ చేయండి","डोमेन Google DNS और Verisign / Who-Dat से जाँचें"))
        remember=st.checkbox(t("","ఈ సెషన్‌లో ఫలితాలు ఉంచండి","इस सत्र में परिणाम सहेजें"))
        signature=(mode,text,company,mail,site,pay,live,ready)
        if signature!=s.get("signature"):s.pop("translated_result",None)
        if st.button(t("","ప్రమాదాన్ని తనిఖీ చేయండి","जोखिम जाँचें"),disabled=not ready):
            security.limit(user+":analyze")
            fields=dict(company_name=company or None,contact_email=mail or None,website=site or None,monthly_inr=int(pay) if pay else None,live=live)
            if mode==2:a,x=LinkAdapter(),LinkRequest(url=text,**fields)
            elif mode==1:a,x=ImageAdapter(),ReviewedImage(text=text,confirmed=True,**fields)
            elif mode==3:a,x=AudioAdapter(),ReviewedAudio(text=text,confirmed=True,**fields)
            else:a,x=TextAdapter(),TextRequest(text=text,**fields)
            async def run():
                item=await a.extract(x)
                return local_report((await assess(item,live)).model_dump(),item)
            s.translated_result=asyncio.run(run())
            s.signature=signature
            if remember:s.setdefault("local_scores",[]).append((mode,s.translated_result["risk_score"]))
        if "translated_result" in s:explain(s.translated_result)
        with st.expander(t("","చరిత్ర","इतिहास")):
            if st.button(t("","చరిత్ర తొలగించు","इतिहास हटाएँ")):s.local_scores=[]
            for i,score in s.get("local_scores",[]):st.text(f"{kinds[i] if isinstance(i,int) else i} · {score}")
    except (ValueError,HTTPException,sqlite3.Error,OSError,ValidationError):
        st.error(t("","ఫైల్ లేదా వివరాలు సరిచూసి మళ్లీ ప్రయత్నించండి.","फ़ाइल या विवरण जाँचकर फिर प्रयास करें।"))
    community(user,t)
    st.stop()


def result(d,language):
    def t(*args):return args[language]
    speak(d,language)
    st.caption(t("","ఇది అంచనా మాత్రమే. అధికారిక సంస్థను సంప్రదించండి. ప్రాంతీయ భాషల అంచనాలు ప్రయోగాత్మకం.","यह केवल अनुमान है। आधिकारिक कंपनी से जाँचें। क्षेत्रीय भाषा के अनुमान प्रयोगात्मक हैं।"))
    if d["calibrated"]:
        st.metric(t("","సందేశం మోసపూరితమయ్యే అంచనా","संदेश में धोखाधड़ी की अनुमानित संभावना"),f"{d['calibrated']['probability']:.1%}")
    if d["shap_points"]:
        a=d["shap_points"]
        st.text(t("","SHAP · మోడల్ / నియమాలు","SHAP · मॉडल / नियम")+f" {a['model']:+g} / {a['rules']:+g}")
    st.write(t("","హెచ్చరికలు","चेतावनियाँ"))
    keys="guarantee payment sensitive urgency free_email mismatch chat_only vague missing_company pay spelling recent_domain malicious_url lookalike http_url userinfo ip_url complex_host short_url tld path".split()
    labels=t("","ఉద్యోగ హామీ|ముందస్తు చెల్లింపు|వ్యక్తిగత సమాచారం|తొందరపాటు|వ్యక్తిగత ఈమెయిల్|డొమైన్ తేడా|చాట్ మాత్రమే|వివరాలు తక్కువ|సంస్థ వివరాలు లేవు|అధిక జీతం|అక్షర దోషాలు|కొత్త డొమైన్|హానికర లింక్|అనుకరణ|అసురక్షిత లింక్|లింకులో ఖాతా|ఐపీ చిరునామా|సంక్లిష్ట డొమైన్|చిన్న లింక్|అసాధారణ డొమైన్|చెల్లింపు లింక్","नौकरी की गारंटी|अग्रिम राशि|निजी जानकारी|जल्दबाज़ी|निजी ईमेल|डोमेन अलग|केवल चैट|कम जानकारी|कंपनी अज्ञात|अधिक वेतन|वर्तनी त्रुटियाँ|नया डोमेन|हानिकारक लिंक|मिलता-जुलता डोमेन|असुरक्षित लिंक|लिंक में खाता|आईपी पता|जटिल डोमेन|छोटा लिंक|असामान्य डोमेन|भुगतान लिंक").split("|")
    for flag in d["triggered_rules"]:st.text(f"+{flag['weight']} · "+labels[keys.index(flag["id"])])
    for term in d["top_terms"]:st.text(f"{term['term']} +{term['contribution']:.3f}")
    for c in d["live_verification"]:
        status={"PASS":t("","గుర్తించాం","मिला"),"UNKNOWN":t("","తెలియదు","अज्ञात"),"WARNING":t("","హెచ్చరిక","चेतावनी"),"FAIL":t("","విఫలం","विफल")}
        code=c["check_name"]
        label={"address":"DNS","mail":"MX","MCA":"MCA",
              "recent_domain":t("Domain age","డొమైన్ వయస్సు","डोमेन की आयु"),
              "email_domain":t("Email domain","ఈమెయిల్ డొమైన్","ईमेल डोमेन"),
              "verification":t("Verification","ధృవీకరణ","सत्यापन")}.get(code,labels[keys.index(code)] if code in keys else "DNS")
        st.text(label+" · "+status[c["status"]]+" · "+c["timestamp"][:10])
        st.caption(c["source"])
        st.text(c["explanation"])
    st.info(t("","డబ్బు లేదా వ్యక్తిగత సమాచారం పంపకండి. అధికారిక వెబ్‌సైట్ ద్వారా ఉద్యోగాన్ని తనిఖీ చేయండి.","पैसे या निजी जानकारी न भेजें। आधिकारिक वेबसाइट से नौकरी की पुष्टि करें।"))
    st.markdown("["+t("","సైబర్ నేరాన్ని నివేదించండి","साइबर अपराध की रिपोर्ट करें")+"]("+d["reporting_links"][0]+")")
    if st.session_state.get("language",0):st.feedback("thumbs")



def media_choice(on_change=None):
    values=["Auto Detect","English","తెలుగు","हिन्दी"]
    selected=st.selectbox(t("Image or speech language","చిత్రం లేదా ఆడియో భాష","चित्र या आवाज़ की भाषा"),values,on_change=on_change)
    return ["auto","en","te","hi"][values.index(selected)]


def local_report(report,item):
    # Only in the signed-in UI. Keep personal details out of the HTTP report and audit trail.
    import re
    amounts=re.findall(r"(?:₹|INR|Rs[.]?)\s*[\d,]+|[\d,]+\s*(?:రూపాయలు|रुपये|रुपए|rupees|rupaye)",item.cleaned_text,re.I)
    report["_entities"]=list(dict.fromkeys(v for v in [item.company_name,item.contact_email,item.website,
        *item.extracted_emails,*item.extracted_phones,*item.extracted_urls,*amounts] if v))
    report["_original"]=item.cleaned_text
    return report


def explain(d):
    options=["Auto Detect",*LANGS]
    ui=st.session_state.get("language",0)
    pref=st.selectbox(t("Report language","నివేదిక భాష","रिपोर्ट की भाषा"),options,index=ui+1 if ui else 0,key="report_language")
    code=d.get("detected_language","unknown")
    lang=options.index(pref)-1 if pref!="Auto Detect" else {"hi":2,"te":1}.get(code.split("+")[0].split("_")[0],ui if code=="unknown" else 0)
    def tr(*args):return args[lang]
    names={"hi":"हिन्दी","te":"తెలుగు","en":"English","te_latn":"తెలుగు (Latin)","hi_latn":"हिन्दी (Latin)","unknown":tr("Uncertain","అనిశ్చితం","अनिश्चित")}
    st.caption(tr("Detected input","సందేశ భాష","पहचानी गई भाषा")+" · "+" + ".join(names.get(k,k) for k in code.split("+")))
    if lang:
        result(d,lang)
    else:
        speak(d,0)
        if ui:
            st.text(d["explanation"])
            for f in d["triggered_rules"]:st.text(f"+{f['weight']} · {f['description']}")
            for c in d["live_verification"]:st.text(c["status"]+" · "+c["explanation"]+" · "+c["source"])
            for advice in d["recommended_actions"]:st.text(advice)
            st.caption(d["disclaimer"])
    if ui and not lang:st.feedback("thumbs")
    if d["ml_probability"] is not None:
        st.caption(tr("Model score before rules","నియమాలకు ముందు మోడల్ స్కోరు","नियमों से पहले मॉडल स्कोर")+f" · {d['ml_probability']:.1%}")
    else:
        st.caption(tr("Rules only","నియమాలు మాత్రమే","केवल नियम"))
    if d.get("model_family")=="multilingual":
        st.caption(tr("Experimental score trained partly on synthetic examples. Not a calibrated probability.",
                      "కృత్రిమ ఉదాహరణలతో శిక్షణ పొందిన ప్రయోగాత్మక స్కోరు. నిర్ధారిత సంభావ్యత కాదు.",
                      "आंशिक रूप से कृत्रिम उदाहरणों पर प्रशिक्षित प्रयोगात्मक स्कोर। यह प्रमाणित संभावना नहीं है।"))
    if d["conflict_detected"]:
        st.warning(tr("Model and rules disagree.","మోడల్ మరియు నియమాల ఫలితాలు వేరు.","मॉडल और नियमों के परिणाम अलग हैं।"))
    if lang:
        ids={f["id"] for f in d["triggered_rules"]}
        if "sensitive" in ids:
            st.warning(tr("Protect your details.","ఓటీపీ, పిన్ లేదా బ్యాంకు వివరాలు పంపకండి.","ओटीपी, पिन या बैंक विवरण न भेजें।"))
        if ids & {"mismatch","free_email","lookalike","recent_domain","chat_only"}:
            st.info(tr("Check official channels.","సంస్థ అధికారిక వెబ్‌సైట్ నుండి సంప్రదింపు వివరాలు తీసుకొని నిర్ధారించండి.","कंपनी की आधिकारिक वेबसाइट से संपर्क विवरण लेकर पुष्टि करें।"))
        if ids & {"pay","guarantee","payment"}:
            st.info(tr("Verify terms.","ఫీజు కట్టకండి. ఎంపిక విధానం, జీతం రాతపూర్వకంగా అడగండి.","शुल्क न दें। चयन प्रक्रिया और वेतन लिखित रूप में माँगें।"))
    if lang and not d["triggered_rules"]:st.caption(tr("No flags","హెచ్చరికలు లేవు","कोई संकेत नहीं मिला"))
    if d.get("_entities") or d.get("_original"):
        with st.expander(tr("Original evidence and entities","అసలు సందేశం మరియు వివరాలు","मूल संदेश और विवरण")):
            for v in d.get("_entities",[]):st.text(v)
            st.text(d.get("_original",""))
