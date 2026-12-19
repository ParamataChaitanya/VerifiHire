"""Prepare a self-contained speech model without relying on workspace caches."""
from pathlib import Path
import os
from faster_whisper.utils import download_model
from faster_whisper import WhisperModel

if __name__=="__main__":
    folder=Path(os.environ["VERIFIHIRE_WHISPER"])
    folder.mkdir(parents=True,exist_ok=True)
    if not all((folder/f).is_file() for f in ["model.bin","config.json","tokenizer.json"]):
        download_model("base.en",output_dir=str(folder))
    WhisperModel(str(folder),device="cpu",compute_type="int8",local_files_only=True)
    print("Local speech model loaded successfully.")
