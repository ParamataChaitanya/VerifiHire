"""Bounded upload and transcription shared by FastAPI and Streamlit."""
import json
from pathlib import Path
import subprocess
import sys
from threading import Lock
from fastapi import HTTPException

LIMIT=5*1024*1024
LOCK=Lock()
TYPES={"audio/wav":"wav","audio/x-wav":"wav","audio/wave":"wav","audio/mpeg":"mp3",
       "audio/mp3":"mp3","audio/mp4":"m4a","audio/x-m4a":"m4a","audio/m4a":"m4a",
       "audio/ogg":"ogg","application/ogg":"ogg"}
ERRORS={413:"Use a recording under 5 MiB and at most three minutes.",
        422:"No usable speech. Check the recording or paste the transcript in Text.",
        503:"Local transcription unavailable. Check the audio setup or use Text."}


def transcribe(raw,mime,name=None,language="auto"):
    if language not in ("auto","en","te","hi"):raise HTTPException(422,"Invalid speech language.")
    if not raw:
        raise HTTPException(400,"Empty recording.")
    if len(raw)>LIMIT:
        raise HTTPException(413,ERRORS[413])
    kind=TYPES.get(mime.lower().split(";")[0].strip())
    signatures={"wav":raw[:4]==b"RIFF" and raw[8:12]==b"WAVE",
                "m4a":raw[4:8]==b"ftyp","ogg":raw[:4]==b"OggS",
                "mp3":raw[:3]==b"ID3" or (len(raw)>1 and raw[0]==255 and raw[1]&224==224)}
    if not signatures.get(kind) or (name and Path(name).suffix.lower()!="."+kind):
        raise HTTPException(415,"Use a matching WAV, MP3, M4A or OGG file and audio content type.")
    if not LOCK.acquire(blocking=False):
        raise HTTPException(429,"Another clip is being processed. Try again shortly.")
    try:
        worker=Path(__file__).with_name("audio_transcriber.py")
        proc=subprocess.run([sys.executable,str(worker),kind,language],input=raw,capture_output=True,
                            timeout=120,check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        data=json.loads(proc.stdout)
        if "error" in data:
            raise HTTPException(data["error"],ERRORS[data["error"]])
        return data
    except subprocess.TimeoutExpired:
        raise HTTPException(504,"Transcription timed out. Try a shorter clip.")
    except (OSError,subprocess.CalledProcessError,ValueError):
        raise HTTPException(503,ERRORS[503])
    finally:
        LOCK.release()
