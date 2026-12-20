"""Optional, resumable offline assets. Run after the standard Windows setup."""
import hashlib
from pathlib import Path
import httpx
from faster_whisper.utils import download_model

ROOT=Path(__file__).resolve().parent/".local"
HASHES={"tel":"d10691fddd5b67802e1c12800ebb321d3b8bcd8d24a2ac3ff206f93188c04ab5",
        "hin":"4c73ffc59d497c186b19d1e90f5d721d678ea6b2e277b719bee4e2af12271825",
        "eng":"7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"}

if __name__=="__main__":
    import tesserocr
    folder=ROOT/"tessdata"
    folder.mkdir(exist_ok=True,parents=True)
    for code,checksum in HASHES.items():
        target=folder/(code+".traineddata")
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==checksum:continue
        r=httpx.get("https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/"+target.name,timeout=60)
        r.raise_for_status()
        if hashlib.sha256(r.content).hexdigest()!=checksum:
            raise RuntimeError("Unexpected language pack checksum. Verify the upstream version.")
        tmp=target.with_suffix(".tmp")
        tmp.write_bytes(r.content)
        tmp.replace(target)
    print("OCR packs",tesserocr.get_languages(str(folder)))
    model=ROOT/"whisper-small"
    if not all((model/name).is_file() for name in ("config.json","model.bin","tokenizer.json","vocabulary.txt")):
        download_model("small",output_dir=str(model))
    print("Multilingual audio files ready.")

    from huggingface_hub import snapshot_download
    te=ROOT/"whisper-te"
    if not all((te/name).is_file() for name in ("config.json","model.bin","tokenizer.json","vocabulary.json")):
        snapshot_download("ukta-app/whisper-telugu-ct2",revision="bbe04dab5f753b0fb572b2ce783ea07d8fd93cb0",
                          allow_patterns=["config.json","model.bin","tokenizer.json","vocabulary.json","preprocessor_config.json"],
                          local_dir=str(te))
    print("Telugu speech files ready.")
