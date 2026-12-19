"""Run the full suite in a disposable local database."""
import os,sys,tempfile,subprocess
from pathlib import Path
os.chdir(Path(__file__).parent)
out=Path("evidence")
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    env={**os.environ,"VH_DATABASE":str(Path(tmp)/"isolated.db"),"COVERAGE_FILE":str(Path(tmp)/"coverage")}
    local=Path("../../work/whisper-base-en").resolve()
    if local.is_dir():env.setdefault("VERIFIHIRE_WHISPER",str(local))
    def run(args,target):
        result=subprocess.run([sys.executable,"-m","coverage",*args],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        text=result.stdout.decode(errors="replace").replace("\r\n","\n")
        if target=="tests":
            text="\n".join(line for line in text.splitlines() if "ScriptRunContext" not in line)
            if result.returncode==0:text=text.split("VerifiHire |")[0]
        (out/(target+".txt")).write_text(text,encoding="utf8")
        print(text)
        return result.returncode
    code=run(["run","-m","unittest","discover","-v"],"tests")
    cov=run(["report","--fail-under=60"],"coverage")
    sys.exit(code or cov)
