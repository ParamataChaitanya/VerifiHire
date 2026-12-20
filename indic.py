"""Offline script and vocabulary hints. A script alone cannot establish a language."""
import re
import unicodedata as ud
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/"results"/"multilingual"/"logistic.joblib"
TOKEN=r"[^\W_][\w\u0900-\u0963\u0c00-\u0c63]*"
NAMES={"en":"English","hi":"Hindi","te":"Telugu","hi_latn":"Romanized Hindi",
       "te_latn":"Romanized Telugu","unknown":"Uncertain / unsupported"}
EN=set("job jobs role hiring salary registration fee payment pay interview confirm application internship join joining send bank details urgent payment deposit required offer selected work apply recruitment training candidate security company please email team support engineer vacancy account developer resume interview hr employer exam application office careers technology portfolio allowance assessment contract laptop trainee shortlisted shortlist stipend letter engineer engineers project opening hr".split())
HI=set("naukri naukari nokri nokari pane ke liye pehle pahle pahile rupaye rupay rupaiye jama kare karein karen karo kijiye bhejo bhejen bheje bharo dena hoga hogi hai hain milegi nahi nahin koi mat kal aaj turant abhi pakki pakka bina aap aapka aapko chahiye hum hamara karna dijiye batao sampark vetan mahine shulk bhugtan hamein sirf karenge sakte kijiye jama".split())
TE=set("udyogam udyogamu udhyogam kavali kaavali kavalante kosam ante mundu munduga rupayalu rupayalu cheyyandi cheyandi cheyyali cheyali cheyyaku cheyyoddu cheyoddu avvali vastundi istam ivvandi pampandi pampu kattandi kattali ledu vaddu kaadu eeroje ippude ventane mee meeku meeru undi untundi ravali memu nundi taruvata tarvata dwara kosame nelaku matrame avasaram ledu raavali cheyali avutundi cheyakandi adagamu".split())
HI_NATIVE=r"नौकरी|भर्ती|नौकरियाँ|आवेदन|साक्षात्कार|है(?:ं)?\b|होग[ाी]|करें|करना|कीजिए|भेज|चाहिए|के लिए|पहले|आपक|मिलेग|हिंदी|हम |हमें|नहीं|उम्मीदवार|वेतन|देना|भुगतान|शुल्क|तुरंत|आज ही|इंटरव्यू|रुपये|पैसे|प्रस्ताव|जमा कर|लिए|प्रशिक्षण|चर्चा|चुने|पाएं|कंपनी|अंशकालिक|गारंटी|खाते"
TE_NATIVE=r"ఉద్యోగ|నియామ|చేయ|చెల్లి|కావా|ముందు|కోసం|పంప|ఇవ్వ|కట్ట|లేదు|ఇంటర్|మీరు|రూపాయ|చెయ్య|పని|అభ్యర్థ|అభ్యర్ధ|అడగదు|చెప్పండి|పత్రాల|కలిగి|రేపు|చూడండి|సాంకేతిక|ఎంపిక|ఖర్చు|జీవిత|నెల|జీత|దరఖాస్త|కావాలం|చెలించ|సంస్థ|అవకాశ|తెలుగు|రేపు|మేము|ఆఫర్|శిక్షణ|ఇప్పుడే|భర్తీ|హామీ|ఉంది|ఫీజు|అవసరం"
def normalize(value):
    text=ud.normalize("NFKC",value).casefold()
    text=re.sub("[\u200b-\u200f\ufeff]","",text)
    text="".join(str(ud.decimal(c)) if c.isdecimal() else c for c in text)
    text=re.sub(r"(?<=[a-z])([a-z])\1{2,}",r"\1",text)
    text=re.sub(r"\b(?:naukari|nokri|nokari)\b","naukri",text)
    text=re.sub(r"\bchey+y?andi\b","cheyandi",text)
    text=re.sub(r"\b(?:karein|karen)\b","kare",text)
    return " ".join(text.split())

def detect(text):
    t=normalize(re.sub(r"https?://\S+|\S+@\S+"," ",text,flags=re.I))
    words=set(re.findall("[a-z]+",t))
    native_te=bool(re.search(TE_NATIVE,t))
    native_hi=bool(re.search(HI_NATIVE,t))
    en=bool(words & EN)
    hi=words & HI
    te=words & TE
    # Require corroborating words for ambiguous Roman spellings.
    hints=[]
    if native_te:hints.append("te")
    elif len(te)>=2 or te & {"cheyandi","pampandi","kattandi","ivvandi","cheyyali","kattali","cheyakandi","cheyali","cheyyoddu","cheyoddu","chellinchandi","udyogam","udhyogam","kavalante"}:hints.append("te_latn")
    if native_hi and not re.search("आहे|आहेत|आम्ही|तुम्ही|छैन|हुन्छ|तपाईं",t):hints.append("hi")
    elif len(hi)>=2 or hi & {"naukri","bhejo","kijiye","dijiye","rupaye","bhugtan","bhejen"}:hints.append("hi_latn")
    if hints:
        if en:hints.append("en")
        return "+".join(hints)
    if any(c.isalpha() and "LATIN" not in ud.name(c,"") for c in t):return "unknown"
    common=set("your you we our are for the this an and to looking will is of in no not vacancy technical candidate apply positions description with software engineer experience interested assistant".split())
    return "en" if en or len(words & common)>=2 else "unknown"

def supported(code):
    return code not in ("en","unknown")

def negated(text):
    deny=r"\b(?:no|never|not|without|avoid|beware|nahi|nahin|mat|bina|vaddu|ledu|cheyakandi|cheyyoddu|cheyoddu|adagamu)\b|नहीं|नही|कभी न|मत |बिना| न करें| न भेज|सावधान|వద్దు|లేదు|చేయకండి|కట్టకండి|చెల్లించక|చెలించక|పంపక|అడగదు|అడగము|అక్కర్లేదు|జాగ్రత్త"
    return re.search(deny,normalize(text)) is not None

def signals(text,monthly_limit):
    t=normalize(text)
    hits=set()
    job=r"job|intern|join|position|offer|naukri|udyog|udhyog|నియామ|ఉద్యోగ|ఇంటర్న్|ఇంటర్|ఆఫర్|नौकरी|भर्ती|ऑफर|इंटर्न|इंटरव्यू|साक्षात्कार|selection"
    fee=r"\b(?:fees?|rusumu|shulk|deposit|payment|advance|security amount)\b|फीस|फ़ीस|शुल्क|अग्रिम|भुगतान|फी |ఫీజ|ఫీస|రుసుము|డిపాజిట్|అడ్వాన్స్|చెల్లింపు"
    request=r"\b(?:pay|send|transfer|remit|submit|jama|kattandi|kattali|chellinchandi|chellinchali|bharo|bhejo|bhejen|bheje|dena|bharna|bhugtan|payable)\b|चुक|भेज|जमा|देना|दीजि|पेमेंट कर|भुगतान कर|भरें|चाहिए|अनिवार्य|చెల్లించ|చెలించ|కట్టండి|కట్టాలి|పంపండి|పంపాలి|జమ చేయ|చెల్లిస్తే|తప్పనిసరి|పే చేయ"

    urgent=r"తక్షణ|వెంటనే|ఇప్పుడే|ఈరోజే|तुरंत|अभी|आज ही|जल्दी|\b(?:turant|abhi|jaldi|ventane|ippude|eeroje|immediately|urgent)\b"
    amount=r"(?:₹|rs\.?|inr)\s*\d|\d[\d,]*\s*(?:रु|रूप|रुप|నగదు|రూ|rup|rupee)"
    for c in re.split(r"[!?;।\n]|\.(?=\s|$)|\b(?:but|however|lekin|kani)\b|लेकिन|కానీ",t):
        if negated(c):continue
        def near(a,b,n=65):
            return bool(re.search(f"(?:{a}).{{0,{n}}}(?:{b})|(?:{b}).{{0,{n}}}(?:{a})",c))
        if (near(fee,request) or (re.search(job,t) and near(amount,request))) and not re.search(r"we (?:will )?pay|हम देंगे|మేము చెల్లిస్తాం|salary credit|प्रतिपूर्ति|reimburs",c):
            hits.add("payment")
        if re.search(urgent,c):hits.add("urgency")
        if near(job,r"guarantee[d]?|100\s*%|pakki|pakka|पक्की|गारंटी|ఖాయం|గ్యారంటీ|హామీ|khaayam|khayam"):
            hits.add("guarantee")
        if near(r"otp|\bpin\b|bank (?:details|account)|aadhaar|बैंक|खाता|ओटीपी|आधार|బ్యాంక|ఓటీపీ|ఆధార్",
                r"share|send|provide|submit|bhej|batao|dijiye|pamp|ivv|भेज|साझा|बताएं|दें|పంప|ఇవ్వ|చెప్పండి|తెలప") and not re.search(r"after joining|के बाद|తర్వాత|तरह से नहीं|taruvata|tarvata",c):
            hits.add("sensitive")
        if re.search(r"whatsapp|telegram|వాట్సాప్|व्हाट्सएप",c) and re.search(r"only|sirf|matrame|మాత్రమే|केवल|सिर्फ",c):hits.add("chat_only")
        if re.search(r"month|salary|ज्यादा वेतन|महीन|माह|वेतन|నెల|జీత|nelaku|mahine",c) and re.search(job,t):
            for value,unit in re.findall(r"(?<!\d)(\d[\d,]{0,10}(?:\.\d{1,2})?)\s*(lakh|lac|लाख|లక్ష|k\b)?",c):
                if float(value.replace(",",""))*({"":1,"k":1000}.get(unit,100000))>monthly_limit and len(value.replace(",",""))<9:hits.add("pay")
    return hits

@lru_cache(maxsize=1)
def bundle():
    import joblib
    return joblib.load(MODEL)

def predict(text):
    b=bundle()
    x=b["features"].transform([normalize(text)[:1600]])
    if not x.nnz:raise ValueError("Outside vocabulary")
    weights=x.data*b["classifier"].coef_[0,x.indices]
    terms=[{"term":str(b["names"][i]).split("__",1)[-1],"contribution":round(float(v),6)}
           for v,i in sorted(zip(weights,x.indices),reverse=True) if v>0 and not any(c.isdigit() for c in b["names"][i])][:5]
    return float(b["classifier"].predict_proba(x)[0,1]),terms
