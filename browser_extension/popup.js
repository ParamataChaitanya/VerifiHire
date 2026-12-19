const $=s=>document.querySelector(s), out=$('pre'), api='http://127.0.0.1:8000';
const t=(...args)=>args[$('#lang').selectedIndex];
function labels(){
 for(const [id,...words] of [['user','Local username','పేరు','नाम'],['pw','Password','పాస్‌వర్డ్','पासवर्ड'],['org','Company legal name','సంస్థ పేరు','कंपनी का नाम'],['text','Review selected or visible words','పదాలు సరిచూడండి','शब्द जाँचें']]){
 const e=$('#'+id);e.placeholder=t(...words);e.setAttribute('aria-label',e.placeholder)}
 $('button').textContent=t('Check locally','తనిఖీ చేయండి','जाँचें');
 $('span').textContent=t('Send domains to Google DNS and NIXI or Verisign / Who-Dat','Google DNS, NIXI లేదా Verisign / Who-Dat తో డొమైన్ పంచుకోండి','Google DNS और NIXI या Verisign / Who-Dat को डोमेन दें');
 $('a').textContent=t('Report cybercrime','ఫిర్యాదు','रिपोर्ट करें');
}
$('#lang').onchange=labels;labels();
let site='';
async function capture(){
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 if(!/^https?:/.test(tab.url))return;
 site=new URL(tab.url).origin;
 const [r]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:()=> (window.getSelection().toString()||document.body.innerText).slice(0,30000)});
 $('#text').value=r.result;
}
capture().catch(()=>{});
async function post(path,body,token){
 const r=await fetch(api+path,{method:'POST',headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},body:JSON.stringify(body)});
 if(!r.ok)throw Error(String(r.status));return r.json()
}
$('form').onsubmit=async e=>{
 e.preventDefault();let token;out.textContent='…';
 try{
 const pw=$('#pw').value;$('#pw').value='';
 token=(await post('/auth/login',{username:$('#user').value,password:pw})).token;
 const d=await post('/analyze/text',{text:$('#text').value,company_name:$('#org').value,website:site||null,live:$('#live').checked},token);
 const level={High:t('High','అధికం','अधिक'),Medium:t('Medium','మధ్యస్థం','मध्यम'),Low:t('Low','తక్కువ','कम')};
 const checks=d.live_verification.map(c=>{
   const state={PASS:t('Pass','గుర్తించాం','मिला'),UNKNOWN:t('Unknown','తెలియదు','अज्ञात'),WARNING:t('Warning','హెచ్చరిక','चेतावनी'),FAIL:t('Failed','విఫలం','विफल')};
   return t(c.check_name+' '+c.status+' '+c.explanation,(c.check_name==='MCA'?'MCA':'డొమైన్')+' · '+state[c.status],(c.check_name==='MCA'?'MCA':'डोमेन')+' · '+state[c.status]);
 });
 out.textContent=(level[d.risk_level]||'—')+' '+(d.risk_score??'—')+'/100\nSHAP '+t(JSON.stringify(d.shap_points),'మోడల్ / నియమాలు ','मॉडल / नियम ')+($('#lang').selectedIndex?Object.values(d.shap_points).join(' / '):'')+'\n'+checks.join('\n')+'\n'+t(d.disclaimer,'సంస్థను స్వతంత్రంగా తనిఖీ చేయండి.','कंपनी की स्वतंत्र पुष्टि करें।');
 }catch(err){out.textContent=t('Check login, input and local API','లాగిన్, API సరిచూడండి','लॉगिन और API जाँचें')+' '+err.message}
 finally{if(token)await post('/auth/logout',{},token).catch(()=>{})}
};