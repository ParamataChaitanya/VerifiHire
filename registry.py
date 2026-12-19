"""Small historical MCA sample. A match cannot establish recruiter affiliation."""
import re
from verification import result

SOURCE="https://www.mca.gov.in/Ministry/pdf/llpreg_1981.pdf#page=69"
SAMPLE={"infosys":"L85110KA1981PLC013115","time keepers":"U32109WB1981PTC033846",
        "ronak radiators":"U74999GJ1981PTC004466","lehri estates":"U45200MH1981PTC024727",
        "mars investments":"U65993TN1981PTC008843","vision 3k technologies india":"U74120MH1981PTC024736"}

def check(name):
    key=re.sub(r"[^a-z0-9]+"," ",name.lower()).strip()
    key=re.sub(r" (?:pvt |private )?(?:limited|ltd)$","",key)
    cin=SAMPLE.get(key)
    return result("MCA","PASS" if cin else "UNKNOWN",
        f"Historical registration {cin}. Recruiter affiliation and current status unverified." if cin else
        "No exact match in this small historical sample. No risk added.",SOURCE)

