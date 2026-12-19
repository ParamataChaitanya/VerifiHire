import os,sys,time,secrets,subprocess,tempfile,shutil,json,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path.cwd()))
out=Path('.local/browser-proof').resolve()
out.mkdir(exist_ok=True,parents=True)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    base=Path(tmp)
    os.environ['VH_DATABASE']=str(base/'demo.db')
    import local_auth
    pw=secrets.token_urlsafe(16)
    local_auth.authenticate(dict(username='student',mode='register',password=pw,confirm=pw))
    ext=base/'ext'
    shutil.copytree('browser_extension',ext)
    for p in [ext/'manifest.json',ext/'popup.js']:
        p.write_text(p.read_text(encoding='utf-8-sig').replace('127.0.0.1:8000','127.0.0.1:8276'),encoding='utf8')
    proc=subprocess.Popen([sys.executable,'-m','uvicorn','api:app','--host','127.0.0.1','--port','8276','--no-access-log'])
    try:
        for i in range(180):
            if proc.poll() is not None:raise RuntimeError('API stopped')
            try:
                with urllib.request.urlopen('http://127.0.0.1:8276/health',timeout=.5):break
            except OSError:time.sleep(1)
        with sync_playwright() as engine:
            ctx=engine.chromium.launch_persistent_context(str(base/'profile'),channel='chromium',headless=True,
                args=['--disable-extensions-except='+str(ext),'--load-extension='+str(ext)])
            worker=ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event('serviceworker')
            p=ctx.pages[0]
            p.set_viewport_size({"width":360,"height":740})
            p.goto(worker.url.rsplit('/',1)[0]+'/popup.html')
            p.locator('#user').fill('student')
            p.locator('#pw').fill(pw)
            p.locator('#org').fill('Infosys Limited')
            p.locator('#text').fill('Illustrative testing only. Our office invites you for a supervised internship working with the software team.')
            p.locator('button').click()
            p.locator('pre').filter(has_text='L85110').wait_for(timeout=15000)
            p.screenshot(path=out/'extension.png')
            print('Extension: authenticated check, MCA match, SHAP',p.locator('pre').inner_text()[:100])
            for n in (1,2):
                p.locator('#lang').select_option(index=n)
                p.locator('#pw').fill(pw)
                p.locator('button').click()
                p.locator('pre').filter(has_text='SHAP').wait_for(timeout=15000)
                assert "Historical registration" not in p.locator('pre').inner_text()
                assert "MCA" in p.locator('pre').inner_text()
            print("Translated extension results verified")
            for lang,kind in enumerate(['link','image'],1):
                p.goto('http://127.0.0.1:8276/'+kind+'?lang='+str(lang))
                p.locator('#account').fill('student')
                p.locator('#secret').fill(pw)
                p.locator('#session button').click()
                p.locator('#state').filter(has_text='లాగిన్ అయింది' if lang==1 else 'साइन इन सफल').wait_for(timeout=10000)
                if kind=='link':
                    p.locator('#url').fill('https://example.org/')
                    p.locator('#run').click()
                else:
                    p.locator('#file').set_input_files('samples/sample.png')
                    p.locator('#ok').check(timeout=12000)
                    p.locator('#go').click()
                p.locator('audio').wait_for(timeout=9000)
                print(kind,'translated and rendered',flush=True)
            # Restrict the capture smoke test to our own synthetic HTTP page.
            p.route('http://127.0.0.1:8276/example',lambda route:route.fulfill(content_type="text/html",body="<p>Graduate engineering internship demo</p>"))
            p.goto('http://127.0.0.1:8276/example')
            script=(ext/'popup.js').read_text(encoding='utf8')
            capture=script[script.index('async function capture()'):script.index('capture().catch')]
            actual=worker.evaluate('async ()=>{let site;const field={};const $=()=>field;'+capture+';await capture();return field.value}')
            assert actual=='Graduate engineering internship demo',actual
            print("Verified automatic capture on a controlled local page.")
            ctx.close()
    finally:
        proc.terminate()
        proc.wait()

