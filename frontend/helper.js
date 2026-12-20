// Alternate standalone clients use the same authenticated analysis endpoints.
const lang=document.querySelector('#language')
const tr=(en,te,hi)=>[en,te,hi][lang.selectedIndex]
const texts=[
 ['Username','పేరు','नाम'],['Password','పాస్‌వర్డ్','पासवर्ड'],['Sign in','లాగిన్','साइन इन'],
 ['Local review','స్థానిక పరిశీలన','स्थानीय जाँच'],
 ['Check an offer screenshot','స్క్రీన్‌షాట్ తనిఖీ','स्क्रीनशॉट जाँचें'],
 ['Images and text stay on this computer. The server saves neither. Check the extracted words before analysis. No external domain checks run here.','చిత్రం స్థానికంగానే ఉంటుంది. పదాలు సరిచూడండి.','चित्र स्थानीय रहता है। निकाले गए शब्द जाँचें।'],
 ['1. Choose an image','1. చిత్రం ఎంచుకోండి','1. चित्र चुनें'],['Up to','గరిష్ఠంగా','अधिकतम'],
 ['2. Check the wording','2. పదాలు సరిచూడండి','2. शब्द जाँचें'],
 ['I reviewed the text and contact details.','వివరాలు సరిచూశాను.','मैंने विवरण जाँचा है।'],
 ['Assess risk','ప్రమాదం తెలుసుకోండి','जोखिम जाँचें'],
 ['Check an offer link','లింక్ తనిఖీ','लिंक की जाँच'],
 ['Offer address','లింక్','लिंक'],['Recruiter email (optional)','ఈమెయిల్ (ఐచ్ఛికం)','ईमेल (वैकल्पिक)'],
 ['Run live domain checks','డొమైన్ తనిఖీ','डोमेन जाँचें'],['Check link','లింక్ తనిఖీ','लिंक जाँचें'],
 ['Report cybercrime','సైబర్ నేరాన్ని నివేదించండి','साइबर अपराध की रिपोर्ट करें'],
 ['Report suspect identifiers','అనుమానాస్పద వివరాలు నివేదించండి','संदिग्ध विवरण भेजें'],
 ['Checks complete','తనిఖీలు పూర్తయ్యాయి','जाँच पूरी हुई'],
 ['Next steps','తదుపరి చర్యలు','अगले कदम']
]
lang.selectedIndex=Number(new URL(location.href).searchParams.get('lang'))||0
lang.onchange=()=>location.search='?lang='+lang.selectedIndex
if(lang.selectedIndex>0){
 document.documentElement.lang=tr('en','te','hi')
 const nodes=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT)
 while(nodes.nextNode()){
  const n=nodes.currentNode
  if(['SCRIPT','OPTION','STYLE'].includes(n.parentElement.tagName))continue
  for(const row of texts)n.nodeValue=n.nodeValue.replace(row[0],tr(...row))
 }
 const privacy=document.querySelector('#f small')
 if(privacy)privacy.textContent=tr('','డొమైన్ పేర్లు మాత్రమే Google DNS, NIXI, Verisign / Who-Dat కు పంపుతాం.','केवल डोमेन नाम Google DNS और Verisign / Who-Dat को भेजे जाते हैं।')
 document.title=tr('VerifiHire','వెరిఫైహైర్ తనిఖీ','वेरिफ़ाईहायर जाँच')
 const file=document.querySelector('#file')
 if(file)file.setAttribute('aria-label',tr('Choose screenshot','చిత్రం ఎంచుకోండి','चित्र चुनें'))
 const area=document.querySelector('textarea')
 if(area)area.setAttribute('aria-label',tr('Extracted words','సేకరించిన పదాలు','निकाले गए शब्द'))
 if(area)area.placeholder=tr('','పదాలు సరిచూడండి','शब्द जाँचें')
}
function translatedReport(report,target){
 const levels={High:tr('High','అధిక ప్రమాదం','उच्च जोखिम'),Medium:tr('Medium','మధ్యస్థ ప్రమాదం','मध्यम जोखिम'),Low:tr('Low','తక్కువ ప్రమాదం','कम जोखिम')}
 const level=levels[report.risk_level]||tr('More evidence needed','వివరాలు అవసరం','अधिक जानकारी चाहिए')
 if(lang.selectedIndex>0){
  target.replaceChildren()
  const p=document.createElement('p')
  p.textContent=level+' '+(report.risk_score??'')+' · SHAP '+tr('','మోడల్ / నియమాలు','मॉडल / नियम')+' '+[report.shap_points.model,report.shap_points.rules].join(' / ')+' · '+tr('','సంస్థను స్వతంత్రంగా సరిచూడండి.','कंपनी की स्वतंत्र जाँच करें।')
  target.append(p)
 }
 const audio=document.createElement('audio')
 audio.controls=true
 audio.src='/alerts/'+tr('en','te','hi')+'/'+report.risk_level.split(' ')[0]
 target.append(audio)
}

function failure(e){
 return tr(e.message,'తనిఖీ విఫలమైంది. లాగిన్, వివరాలు, ఫైల్ రకాన్ని సరిచూడండి.','जाँच असफल रही। लॉगिन, विवरण और फ़ाइल का प्रकार जाँचें।')
}
