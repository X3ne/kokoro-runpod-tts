"""RunPod serverless handler for Kokoro-82M TTS.

Input  (job["input"]):
  text       (str, required)  text to synthesize
  voice      (str)            voice id; comma-separated = averaged mix
                              (e.g. "ff_siwis,af_heart"). Default "ff_siwis".
  lang_code  (str)            override; defaults to the 1st letter of the voice
                              ('f'=French, 'a'=US English, 'e'=Spanish, ...)
  speed      (float)          default 1.0
  format     (str)            "wav" (default) | "ogg" | "flac"

Output:
  { audio_base64, sample_rate, format, duration_seconds }  or  { error }
"""
import base64
import io

import numpy as np
import runpod
import soundfile as sf
import torch
from kokoro import KPipeline

# One pipeline per language code, cached across warm invocations.
_pipelines: dict[str, KPipeline] = {}

# Split on sentence enders (Latin + CJK) and newlines so no single chunk exceeds
# Kokoro's ~512-token limit and gets silently truncated.
SPLIT_PATTERN = r"(?<=[.!?。！？])\s+|\n+"
SAMPLE_RATE = 24000

# soundfile-native containers — no ffmpeg needed.
FORMATS = {"wav": ("WAV", "PCM_16"), "ogg": ("OGG", "VORBIS"), "flac": ("FLAC", "PCM_16")}


def _pipeline(lang_code: str) -> KPipeline:
    if lang_code not in _pipelines:
        _pipelines[lang_code] = KPipeline(lang_code=lang_code)
    return _pipelines[lang_code]


def _to_numpy(audio) -> np.ndarray:
    if isinstance(audio, torch.Tensor):
        return audio.detach().cpu().numpy()
    return np.asarray(audio, dtype=np.float32)


def handler(job):
    data = job.get("input") or {}
    text = (data.get("text") or "").strip()
    if not text:
        return {"error": "missing 'text'"}

    voice = data.get("voice", "ff_siwis")
    lang_code = data.get("lang_code") or voice.split(",")[0][0]
    speed = float(data.get("speed", 1.0))
    fmt = (data.get("format") or "wav").lower()
    if fmt not in FORMATS:
        return {"error": f"unsupported format '{fmt}' (use wav, ogg, flac)"}

    try:
        pipeline = _pipeline(lang_code)
        parts = [
            _to_numpy(audio)
            for _, _, audio in pipeline(text, voice=voice, speed=speed, split_pattern=SPLIT_PATTERN)
        ]
    except Exception as e:  # noqa: BLE001 — surface any synth error to the caller
        return {"error": f"synthesis failed: {e}"}

    if not parts:
        return {"error": "no audio generated"}

    full = np.concatenate(parts)
    container, subtype = FORMATS[fmt]
    buf = io.BytesIO()
    sf.write(buf, full, SAMPLE_RATE, format=container, subtype=subtype)

    return {
        "audio_base64": base64.b64encode(buf.getvalue()).decode("ascii"),
        "sample_rate": SAMPLE_RATE,
        "format": fmt,
        "duration_seconds": round(len(full) / SAMPLE_RATE, 2),
    }


runpod.serverless.start({"handler": handler})
