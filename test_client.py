"""Quick local test client for the deployed endpoint.

Usage:
  export RUNPOD_API_KEY=...
  export ENDPOINT_ID=...
  python test_client.py --text "Bonjour le monde." --voice ff_siwis --out out.wav
"""
import argparse
import base64
import os
import time
import urllib.request


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="Bonjour, ceci est un test de Kokoro.")
    ap.add_argument("--voice", default="ff_siwis")
    ap.add_argument("--format", default="wav")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--out", default="out.wav")
    ap.add_argument("--endpoint", default=os.getenv("ENDPOINT_ID", ""))
    ap.add_argument("--key", default=os.getenv("RUNPOD_API_KEY", ""))
    args = ap.parse_args()

    if not args.endpoint or not args.key:
        raise SystemExit("Set ENDPOINT_ID and RUNPOD_API_KEY (env or --endpoint/--key)")

    payload = {
        "input": {
            "text": args.text,
            "voice": args.voice,
            "format": args.format,
            "speed": args.speed,
        }
    }
    # /runsync blocks; switch to /run + /status for very long inputs.
    url = f"https://api.runpod.ai/v2/{args.endpoint}/runsync"
    req = urllib.request.Request(
        url,
        data=__import__("json").dumps(payload).encode(),
        headers={"Authorization": f"Bearer {args.key}", "Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = __import__("json").loads(resp.read())

    out = body.get("output") or {}
    if "audio_base64" not in out:
        raise SystemExit(f"No audio in response: {body}")
    with open(args.out, "wb") as f:
        f.write(base64.b64decode(out["audio_base64"]))
    print(f"OK in {time.time() - t0:.1f}s → {args.out} "
          f"({out.get('duration_seconds')}s audio, {out.get('format')})")


if __name__ == "__main__":
    main()
