import subprocess,time,sys,secrets,os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from axe_playwright_python.sync_playwright import Axe
out=Path('.local/browser-proof').resolve()
out.mkdir(exist_ok=True,parents=True)
env={**os.environ,'VH_DATABASE':str(out/'demo.db')}
proc=subprocess.Popen([sys.executable,"-m","streamlit","run","streamlit_app.py","--server.port","8527","--server.address","127.0.0.1","--server.headless","true"],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 import urllib.request
 for _ in range(120):
    if proc.poll() is not None:raise RuntimeError('Dashboard failed to start')
    try:
        with urllib.request.urlopen("http://127.0.0.1:8527/_stcore/health",timeout=1) as response:
            if response.status==200:break
    except OSError:time.sleep(.5)
 else:raise RuntimeError('Dashboard startup timed out')
 with sync_playwright() as e:
    b=e.chromium.launch(channel="msedge",headless=True)
    p=b.new_page(viewport={"width":1280,"height":830})
    p.set_default_timeout(150000)
    p.on("pageerror",lambda x:print(str(x)[:120]))
    p.add_init_script("""document.addEventListener('click', e=>{
        if(e.composedPath().some(el=>el.id==='send'))window.submitted=performance.now();
    },true)""")
    p.goto("http://127.0.0.1:8527/")
    stats={}
    def shot(name,check=False):
        p.wait_for_timeout(700)
        p.screenshot(path=out/(name+'.png'))
        if check:
            v=Axe().run(p).response['violations']
            stats[name]=[p.evaluate('document.documentElement.scrollWidth'),p.evaluate('innerWidth'),[(r['id'],r['impact']) for r in v]]
            print(name,stats[name],flush=True)
            (out/'accessibility.json').write_text(json.dumps(stats,indent=2))
    p.locator('#submit').wait_for()
    shot('login',True)
    name=secrets.token_hex(5)
    pw=secrets.token_hex(12)
    p.set_viewport_size({"width":360,"height":800})
    shot("login_phone",True)
    p.set_viewport_size({"width":1280,"height":830})
    p.locator('#toggle').click()
    p.locator('#confirm').fill(pw)
    p.locator('#user').fill(name)
    p.locator('#password').fill(pw)
    p.locator('#submit').click()
    p.locator('#message').wait_for()
    shot('home',True)
    timings={}
    def submit(key,serial):
        p.locator('#send').click()
        target=p.locator(f'[data-vh-result="{serial}"]')
        target.wait_for(timeout=18000)
        timings[key]=round(target.evaluate("e=>(performance.now()-window.submitted)/1000"),4)
        print(key,target.inner_text(),timings[key],flush=True)
    for key,msg in [('good','Join our software engineering team for a supervised internship. You will write Python tests, review pull requests and document features with your mentor. Apply through our careers page. We never request fees.'),('medium','Please send your bank details before the interview.'),('pay','Pay a registration fee immediately to confirm your internship. WhatsApp only.')]:
        p.locator('#message').fill(msg)
        submit(key,len(timings)+1)
        p.get_by_text('Risk assessment',exact=True).first.scroll_into_view_if_needed()
        p.get_by_text('Risk assessment',exact=True).first.evaluate("e=>e.scrollIntoView({block:'start'})")
        shot(key,key=='pay')
    p.get_by_text('SHAP · text estimate (log odds)',exact=True).first.click()
    p.get_by_text('SHAP · text estimate (log odds)',exact=True).first.evaluate("e=>e.scrollIntoView({block:'center'})")
    shot('shap')
    p.locator('#message').fill('https://example.org/jobs')
    submit('link',4)
    images=[]
    for sample in range(3):
        if sample:
            p.locator('#remove').click()
            p.wait_for_timeout(900)
        p.locator('#message').fill('')
        p.locator('#plus').click()
        with p.expect_file_chooser() as choosing:
            p.locator('[data-kind=image]').click()
        chooser=choosing.value
        start=time.perf_counter()
        chooser.set_files('samples/sample.png')
        p.locator('#checked').wait_for(timeout=25000)
        timings['ocr']=round(time.perf_counter()-start,4)
        p.locator('#checked').check()
        submit('image_submit',5+sample)
        timings['image_total']=round(timings['ocr']+timings['image_submit'],4)
        images.append([timings[k] for k in ('ocr','image_submit','image_total')])
        p.wait_for_timeout(1200)
    timings['image_trials']=images
    timings['image_total']=max(t[2] for t in images)
    print(timings,flush=True)
    (out/'browser_latency.json').write_text(json.dumps(timings,indent=2))
    
    p.get_by_text('Community reports',exact=True).first.click()
    p.get_by_placeholder('jobs.example').fill('recruitment.example')
    p.get_by_text('Submit report',exact=True).click()
    p.wait_for_timeout(1100)
    p.get_by_placeholder('jobs.example').evaluate("e=>e.scrollIntoView({block:'center'})")
    shot('reports')
    # Promote only the throwaway test user in the isolated database.
    subprocess.run([sys.executable,'security.py','--promote',name],env=env,check=True)
    p.get_by_placeholder("jobs.example").fill("second.example")
    p.get_by_text("Submit report",exact=True).click()
    p.get_by_text("Audit log",exact=True).first.evaluate("e=>e.scrollIntoView({block:'center'})",timeout=10000)
    shot("admin",True)
    p.set_viewport_size({"width":360,"height":800})
    p.locator('#message').evaluate("e=>e.scrollIntoView({block:'center'})")
    shot('mobile',True)
    for l,title,go in [('తెలుగు','ఆఫర్ లేదా లింక్','ప్రమాదాన్ని తనిఖీ చేయండి'),('हिन्दी','प्रस्ताव या लिंक','जोखिम जाँचें')]:
        p.get_by_text(l,exact=True).first.click(timeout=5000)
        area=p.get_by_label(title,exact=True).first
        area.fill('Please pay a registration fee immediately for the internship.',timeout=8000)
        p.get_by_text(go,exact=True).first.click()
        p.wait_for_timeout(1500)
        p.get_by_text(go,exact=True).first.evaluate("e=>e.scrollIntoView({block:'start'})")
        shot('te' if l=='తెలుగు' else 'hi',True)
        p.get_by_text('ఫలితం వినండి' if l=='తెలుగు' else 'परिणाम सुनें',exact=True).first.click(timeout=5000)
        print('speech button',l.encode('utf8'),flush=True)
        p.locator('button[data-playing="true"]').first.wait_for(state="attached",timeout=6500)
        print("verified playing",flush=True)
        print('voice support',p.evaluate("speechSynthesis.getVoices().map(v=>v.lang).filter(l=>/^(hi|te)/.test(l))"))
    b.close()
except Exception:
 try:print(p.locator('body').inner_text()[:500])
 except Exception:pass
 raise
finally:
 proc.terminate()
 proc.wait()

