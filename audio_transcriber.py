"""One short-lived worker per clip. Audio goes through stdin only."""
import io
import json
import os
import sys


def decode(raw, kind):
    import av
    import numpy as np
    formats = {"wav":"wav","mp3":"mp3","m4a":"mov","ogg":"ogg"}
    with av.open(io.BytesIO(raw), format=formats[kind], options={"protocol_whitelist":"pipe"}) as media:
        if len(media.streams) != 1 or len(media.streams.audio) != 1:
            raise ValueError()
        track = media.streams.audio[0]
        if not 1 <= track.codec_context.channels <= 2 or not 8000 <= track.codec_context.sample_rate <= 96000:
            raise ValueError()
        if media.duration and media.duration > 181 * av.time_base:
            raise OverflowError()
        resampler = av.AudioResampler(format="s16",layout="mono",rate=16000)
        chunks = []
        count = 0
        for frame in media.decode(audio=0):
            for part in resampler.resample(frame):
                count += part.samples
                if count > 180*16000:
                    raise OverflowError()
                chunks.append(part.to_ndarray().reshape(-1))
        for part in resampler.resample(None):
            chunks.append(part.to_ndarray().reshape(-1))
        samples = np.concatenate(chunks).astype("float32") / 32768
        if len(samples)>180*16000:
            raise OverflowError()
        if len(samples)<4000 or not np.any(samples):
            raise ValueError()
        return samples


def main():
    try:
        samples=decode(sys.stdin.buffer.read(), sys.argv[1])
    except ImportError:
        return {"error":503}
    except OverflowError:
        return {"error":413}
    except Exception:
        return {"error":422}
    from faster_whisper import WhisperModel
    from pathlib import Path
    local=Path(__file__).resolve().parent/".local"/"whisper-base-en"
    requested=sys.argv[2] if len(sys.argv)>2 else "auto"
    multi=Path(os.environ.get("VERIFIHIRE_MULTILINGUAL_WHISPER",str(local.parent/"whisper-small")))
    available=all((multi/f).is_file() for f in ("model.bin","tokenizer.json","config.json"))
    if requested in ("te","hi") and not available:
        return {"error":503}
    use_multi=available and requested!="en"
    selected=str(multi) if use_multi else os.getenv("VERIFIHIRE_WHISPER",str(local) if (local/"model.bin").is_file() else "base.en")
    telugu=local.parent/"whisper-te"
    has_te=all((telugu/f).is_file() for f in ("model.bin","config.json","tokenizer.json","vocabulary.json"))
    specialist=has_te and requested=="te"
    def load(path):
        return WhisperModel(str(path),device="cpu",compute_type="int8",cpu_threads=4,local_files_only=True)
    model=load(telugu if specialist else selected)
    hint=(None if requested=="auto" else requested) if use_multi else "en"
    # VAD can cut syllables from short regional clips. Long clips remain bounded.
    options=dict(beam_size=5,vad_filter=not use_multi or len(samples)>30*16000,
                 condition_on_previous_text=False,task="transcribe")
    if use_multi:
        options.update(no_repeat_ngram_size=4,temperature=0.0)
        # On long auto-mode calls re-detect the language per Whisper segment.
        if hint is None and len(samples)>30*16000:
            options["multilingual"]=True
    segments,info=model.transcribe(samples,language=hint,**options)
    if hint is None and info.language=="te" and has_te and len(samples)<=30*16000:
        del segments,model
        model=load(telugu)
        segments,info=model.transcribe(samples,language="te",**options)
        specialist=True
    warnings=["Check who said what, amounts, negations and contact details."]
    if not use_multi and requested=="auto":
        warnings.append("Only English audio is installed. Run setup_multilingual.py for Telugu and Hindi.")
    if use_multi:
        warnings.append("Detected or selected speech language: "+info.language+". Review code-switching carefully.")
    text=" ".join(part.text.strip() for part in segments).strip()
    if use_multi:
        import re
        expected={"hi":r"[ऀ-ॿ]","te":r"[ఀ-౿]"}
        if info.language not in ("en","te","hi") or (info.language in expected and not re.search(expected[info.language],text)):
            warnings.insert(0,"Uncertain transcript. Select the speech language and correct the text before analysis.")
    if not text or len(text)>30000:
        return {"error":422}
    return dict(text=text,engine="Faster-Whisper",model="telugu-small" if specialist else ("small" if use_multi else "base.en"),language=info.language,
                duration_seconds=round(len(samples)/16000,2),review_required=True,
                warnings=warnings)


if __name__=="__main__":
    print(json.dumps(main()))
