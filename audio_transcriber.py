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
    model=WhisperModel(os.getenv("VERIFIHIRE_WHISPER",str(local) if (local/"model.bin").is_file() else "base.en"), device="cpu",
                       compute_type="int8", cpu_threads=4, local_files_only=True)
    segments,_=model.transcribe(samples,language="en",beam_size=5,vad_filter=True,
                                condition_on_previous_text=False)
    text=" ".join(part.text.strip() for part in segments).strip()
    if not text or len(text)>30000:
        return {"error":422}
    return dict(text=text,engine="Faster-Whisper",model="base.en",language="en",
                duration_seconds=round(len(samples)/16000,2),review_required=True,
                warnings=["Check who said what, amounts, negations and contact details."])


if __name__=="__main__":
    print(json.dumps(main()))
