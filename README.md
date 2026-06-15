# Kokoro TTS — RunPod Serverless

Full serverless endpoint for **Kokoro-82M** TTS. Self-contained handler (no
FastAPI subprocess), model **baked into the image** → fast cold starts, no
network volume needed. Scale-to-zero.

- **Sentence-chunked** so long text isn't truncated at Kokoro's ~512-token limit.
- **Voice mixing** via comma: `"ff_siwis,af_heart"` (Kokoro averages the voices).
- **French** `ff_siwis` baked in (the only FR voice); also `af_heart` (EN).
- Output: base64 **WAV** (default), OGG, or FLAC.

## Files
| File | Role |
|------|------|
| `handler.py` | RunPod serverless handler |
| `download_model.py` | bakes model + voices at build time |
| `Dockerfile` | PyTorch runtime + espeak-ng + libsndfile |
| `.runpod/` | RunPod Hub config + tests |
| `test_client.py` | local test client |

## Deploy

### Deploy from GitHub (recommended)
RunPod → Serverless → **Deploy from GitHub** → pick this repo. It builds the
Dockerfile for you (amd64). Then:
- **GPU**: L4 or RTX 4090 (16/24 GB tier — Kokoro is tiny, don't use A100/H100).
- **Active workers**: 0 (scale-to-zero) · **Max**: 3–5 · **Idle timeout**: 10–30 s · **FlashBoot**: ON.
- **Container disk**: ~20 GB (model is baked in).

### Or Docker registry
```bash
docker build --platform linux/amd64 -t <user>/kokoro-runpod-tts:1 .
docker push <user>/kokoro-runpod-tts:1
```
Then deploy that image (leave Start command blank — the Dockerfile CMD runs the handler).

## Call it
```bash
export RUNPOD_API_KEY=...  ENDPOINT_ID=...
# short text — sync
curl -X POST https://api.runpod.ai/v2/$ENDPOINT_ID/runsync \
  -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" \
  -d '{"input":{"text":"Bonjour le monde.","voice":"ff_siwis"}}'

# or the helper
python test_client.py --text "Bonjour le monde." --voice ff_siwis --out out.wav
```
Response: `{"output":{"audio_base64":"...","sample_rate":24000,"format":"wav","duration_seconds":2.1}}`.
For long notes use `/run` (async) + poll `/status/<id>` — `/runsync` has a timeout.

## Input
`{ text (required), voice="ff_siwis", lang_code=<voice[0]>, speed=1.0, format="wav"|"ogg"|"flac" }`
Comma in `voice` → averaged mix. Put the primary-language voice first (its first letter sets the pipeline language).

Built on [hexgrad/Kokoro-82M](https://hf.co/hexgrad/Kokoro-82M) (Apache-2.0).
