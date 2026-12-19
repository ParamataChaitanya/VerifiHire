"""Both services stay on loopback. Ctrl+C stops both."""
import subprocess, sys, time, urllib.request
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
verify="--verify" in sys.argv
port,uiport=("8278","8528") if verify else ("8000","8504")
api=subprocess.Popen([sys.executable,"-m","uvicorn","api:app","--host","127.0.0.1","--port",port,"--no-access-log"])
try:
    for _ in range(120):
        if api.poll() is not None:raise SystemExit("Cannot start the local API. Check port 8000.")
        try:
            with urllib.request.urlopen("http://127.0.0.1:"+port+"/health",timeout=1) as resp:
                if resp.status==200:break
        except OSError:time.sleep(.5)
    else:raise SystemExit("Local API startup timed out.")
    ui=[sys.executable,"-m","streamlit","run","streamlit_app.py","--server.address","127.0.0.1","--server.port",uiport]
    if verify:
        task=subprocess.Popen(ui+["--server.headless","true"])
        try:
            for _ in range(40):
                if task.poll() is not None:raise SystemExit("UI did not start.")
                try:
                    with urllib.request.urlopen("http://127.0.0.1:"+uiport+"/_stcore/health",timeout=1) as r:
                        if r.status==200:break
                except OSError:time.sleep(.5)
            else:raise SystemExit("UI health failed")
            print("API and Streamlit are ready.")
        finally:
            task.terminate()
            task.wait()
    else:subprocess.run(ui,check=True)
finally:
    api.terminate()
    api.wait()
