"""Local OCR. Pass a re-encoded PNG through stdin, never an uploaded filename."""
import csv
import io
import os
from pathlib import Path
import shutil
import subprocess

from fastapi import HTTPException
from PIL import Image, ImageOps, ImageFilter
from adapters import InputAdapter, TextAdapter, TextRequest
from pydantic import Field

LIMIT = 5 * 1024 * 1024


def preprocess(raw):
    if len(raw) > LIMIT:
        raise HTTPException(413, "Maximum image size is 5 MiB.")
    try:
        with Image.open(io.BytesIO(raw), formats=["PNG", "JPEG"]) as src:
            if src.width * src.height > 12000000 or max(src.size) > 8000 or src.n_frames != 1:
                raise HTTPException(413, "Use a single frame up to 12 megapixels and 8000 pixels per side.")
            im = ImageOps.exif_transpose(src).convert("RGBA")
            white = Image.new("RGB", im.size, "white")
            white.paste(im, mask=im.getchannel("A"))
            gray = ImageOps.grayscale(white)
            scale = min(2, 2400 / max(gray.size))
            gray = gray.resize(tuple(max(1, round(n*scale)) for n in gray.size), Image.Resampling.LANCZOS)
            if gray.resize((1,1)).getpixel((0,0)) < 100:
                gray = ImageOps.invert(gray)
            gray = ImageOps.autocontrast(gray.filter(ImageFilter.MedianFilter(3)))
            buf = io.BytesIO()
            gray.save(buf, "PNG")
            return buf.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, EOFError) as err:
        raise HTTPException(415, "Use a readable PNG or JPEG image.") from err


import threading
import atexit

_standby=None
_guard=threading.Lock()

def _windows_worker():
    return subprocess.Popen(["powershell.exe","-NoProfile","-NonInteractive","-Command",
        Path(__file__).with_name("windows_ocr.ps1").read_text(encoding="ascii")],
        creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)

def prepare_ocr():
    """Stand by on stdin without retaining images. One process handles one upload."""
    global _standby
    if os.name!="nt" or shutil.which("tesseract"):return
    with _guard:
        if _standby is None or _standby.poll() is not None:
            try:_standby=_windows_worker()
            except OSError:_standby=None

@atexit.register
def stop_ocr():
    global _standby
    with _guard:
        if _standby is not None:
            _standby.kill()
            _standby.communicate()
            _standby=None

def windows_text(png):
    global _standby
    with _guard:
        proc,_standby=_standby,None
    if proc is None or proc.poll() is not None:
        proc=_windows_worker()
    try:
        output,_=proc.communicate(png,timeout=15)
        if proc.returncode:raise OSError("OCR failed")
        return output.decode("utf-8-sig")
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise
    finally:
        prepare_ocr()

def multilingual_ocr(png,langs):
    import tesserocr
    folder=Path(__file__).resolve().parent/".local/tessdata"
    with tesserocr.PyTessBaseAPI(path=str(folder),lang=langs,psm=tesserocr.PSM.SINGLE_BLOCK) as ocr:
        with Image.open(io.BytesIO(png)) as image:
            ocr.SetImage(image)
            return ocr.GetUTF8Text().strip(),float(ocr.MeanTextConf())


def recognize(raw,language="auto"):
    langs={"en":"eng","auto":"eng+tel+hin","te":"tel+eng","hi":"hin+eng"}.get(language)
    if not langs:raise HTTPException(422,"Invalid OCR language.")
    png = preprocess(raw)
    folder=Path(__file__).resolve().parent/".local/tessdata"
    if all((folder/(lang+".traineddata")).is_file() for lang in ("tel","hin","eng")):
        try:
            text,confidence=multilingual_ocr(png,langs)
            if text:
                return dict(text=text,engine="Tesseract · "+langs,confidence=confidence,warnings=notes(text,confidence))
        except (ImportError,RuntimeError,OSError,UnicodeError):
            pass
    exe = shutil.which("tesseract")
    if exe:
        cmd = [exe, "stdin", "stdout", "-l", "eng", "--psm", "6", "tsv"]
    elif os.name != "nt":
        raise HTTPException(503, "Install Tesseract with English language data.")
    try:
        output = (subprocess.run(cmd, input=png, capture_output=True, check=True,
                                timeout=15).stdout.decode("utf-8-sig") if exe else windows_text(png))
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "OCR timed out. Try a smaller crop.")
    except (OSError, subprocess.CalledProcessError, UnicodeError):
        raise HTTPException(503, "Local OCR unavailable. Check English OCR language support.")
    confidence = None
    if exe:
        lines, scores = {}, []
        for row in csv.DictReader(io.StringIO(output), delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["level"] == "5" and row["text"]:
                key = (row["block_num"], row["par_num"], row["line_num"])
                lines.setdefault(key, []).append(row["text"])
                scores.append(float(row["conf"]))
        output = "\n".join(" ".join(line) for line in lines.values())
        if scores:
            confidence = round(sum(scores)/len(scores), 1)
    return dict(text=output.strip(), engine="Tesseract" if exe else "Windows OCR",
                confidence=confidence, warnings=notes(output, confidence)+["English OCR fallback. Check regional text or install multilingual support."])


def notes(text, confidence):
    warnings = ["Review OCR text, especially amounts and contact details."]
    if not text.strip():
        warnings.append("No text detected. Type the offer or upload a clearer image.")
    if confidence is None:
        warnings.append("OCR confidence unavailable.")
    elif confidence < 70:
        warnings.append("Low OCR confidence.")
    return warnings


class ReviewedImage(TextRequest):
    confirmed: bool = Field(strict=True)
    confidence: float | None = Field(None, ge=0, le=100)


class ImageAdapter(InputAdapter[ReviewedImage]):
    async def extract(self, source):
        if not source.confirmed:
            raise HTTPException(422, "Review and confirm the extracted text first.")
        item = await TextAdapter().extract(source)
        item.input_type = "image"
        item.warnings.extend(notes(source.text, source.confidence))
        return item
