"""Homework 1: generate 10 assets in one run on a Sana Endpoint and record the times.

One run = one startup, one model load, ten generations.

Start this script right after you click **Create** on the Endpoint (or pass the
console's creation time with --created-at). It polls GET /v1/models every 2 s and
splits the wait into two parts:

* startup: from Create until the container answers (first `502 failed to connect
  to local service`, which the gateway returns once the container runs but the
  model server isn't listening yet);
* load: from then until /v1/models returns 200 (weights downloaded and on the GPU).

Then it generates the prompts in prompts.txt one after another, saves each PNG
and writes runs/<run-id>/metrics.json. Standard library only.

Usage:
    python3 hw1/run_batch.py                       # started right after Create
    python3 hw1/run_batch.py --created-at 2026-12-06T10:15:30Z
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "Efficient-Large-Model/Sana_1600M_1024px_diffusers"


def load_env(path: Path) -> None:
    """Read KEY=VALUE lines from .env into os.environ (without overriding the shell)."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_time(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:  # treat a bare time as local time
        dt = dt.astimezone()
    return dt.astimezone(timezone.utc)


def call(base: str, token: str, path: str, body: dict | None = None, timeout: int = 30):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{base}{path}", data=data, headers=headers,
                                 method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()


def probe(base: str, token: str) -> tuple[str, str]:
    """Return (state, detail): state is 'ready', 'loading' or 'down'."""
    try:
        status, _ = call(base, token, "/v1/models", timeout=10)
        return ("ready", str(status)) if status == 200 else ("down", str(status))
    except urllib.error.HTTPError as exc:
        text = exc.read(300).decode(errors="replace") if exc.fp else ""
        if exc.code in (401, 403):
            sys.exit(f"HTTP {exc.code}: token rejected. Check TOKEN in hw1/.env")
        if exc.code == 502 and "local service" in text:
            return "loading", f"502 {text.strip()[:80]}"
        return "down", f"{exc.code} {text.strip()[:80]}"
    except Exception as exc:  # DNS, TLS, timeouts before the Endpoint exists
        return "down", type(exc).__name__


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--created-at", help="Endpoint creation time from the console (ISO 8601). "
                    "Default: when this script starts.")
    ap.add_argument("--prompts", default=str(HERE / "prompts.txt"))
    ap.add_argument("--size", default="832x1216", help="WxH, multiples of 32 (portrait default)")
    ap.add_argument("--negative", default=(
        "text, captions, logos, watermarks, brand names, readable signs, distorted hands, "
        "extra fingers, deformed face, cropped feet, screen content, UI"))
    ap.add_argument("--steps", type=int, default=20)
    ap.add_argument("--guidance", type=float, default=4.5)
    ap.add_argument("--seed", type=int, default=7, help="Seed of asset 1; asset i uses seed+i-1")
    ap.add_argument("--gpu", default="L40S")
    ap.add_argument("--region", default="")
    ap.add_argument("--max-wait", type=int, default=1800, help="seconds to wait for readiness")
    args = ap.parse_args()

    load_env(HERE / ".env")
    base = os.environ.get("BASE_URL", "").rstrip("/")
    token = os.environ.get("TOKEN", "")
    if not base:
        sys.exit("Set BASE_URL (and TOKEN) in hw1/.env")

    prompts = [p.strip() for p in Path(args.prompts).read_text().splitlines()
               if p.strip() and not p.startswith("#")]
    if len(prompts) != 10:
        sys.exit(f"{args.prompts} must have exactly 10 prompts, found {len(prompts)}")

    created = parse_time(args.created_at) if args.created_at else now_utc()
    run_id = created.strftime("%Y%m%d-%H%M%S")
    out = HERE / "runs" / run_id
    out.mkdir(parents=True, exist_ok=True)
    print(f"Run {run_id}: created at {created.isoformat()}, polling {base}/v1/models")

    poll_log: list[dict] = []
    running_at = ready_at = None
    last_state = None
    while True:
        state, detail = probe(base, token)
        t = now_utc()
        if state != last_state:
            poll_log.append({"t": t.isoformat(), "state": state, "detail": detail})
            print(f"  {t:%H:%M:%S} +{(t - created).total_seconds():6.1f}s  {state:8s} {detail}")
            last_state = state
        if state in ("loading", "ready") and running_at is None:
            running_at = t
        if state == "ready":
            ready_at = t
            break
        if (t - created).total_seconds() > args.max_wait:
            sys.exit("Endpoint not ready in time. STOP THE ENDPOINT in the console.")
        time.sleep(2)

    startup_s = (running_at - created).total_seconds()
    load_s = (ready_at - running_at).total_seconds()
    print(f"startup {startup_s:.1f} s, load {load_s:.1f} s")

    assets, latencies = [], []
    for i, prompt in enumerate(prompts, 1):
        seed = args.seed + i - 1
        body = {"model": MODEL, "prompt": prompt, "size": args.size, "n": 1,
                "response_format": "b64_json", "num_inference_steps": args.steps,
                "guidance_scale": args.guidance, "negative_prompt": args.negative, "seed": seed}
        start = time.perf_counter()
        _, raw = call(base, token, "/v1/images/generations", body, timeout=600)
        dt = time.perf_counter() - start
        png = base64.b64decode(json.loads(raw)["data"][0]["b64_json"])
        name = f"asset-{i:02d}.png"
        (out / name).write_bytes(png)
        latencies.append(round(dt, 4))
        assets.append({"file": name, "seed": seed, "prompt": prompt, "latency_s": round(dt, 4),
                       "bytes": len(png), "sha256": hashlib.sha256(png).hexdigest()})
        print(f"  {name}  {dt:6.2f} s  seed={seed}")
    done_at = now_utc()

    metrics = {
        "mode": "endpoint",
        "model": MODEL,
        "gpu": args.gpu,
        "region": args.region,
        "created_at_utc": created.isoformat(),
        "running_at_utc": running_at.isoformat(),
        "ready_at_utc": ready_at.isoformat(),
        "done_at_utc": done_at.isoformat(),
        "startup_s": round(startup_s, 2),
        "load_s": round(load_s, 2),
        "latency_s": latencies,
        "median_s": round(statistics.median(latencies), 4),
        "total_generation_s": round(sum(latencies), 4),
        "create_to_done_s": round((done_at - created).total_seconds(), 2),
        "params": {"size": args.size, "num_inference_steps": args.steps,
                   "guidance_scale": args.guidance, "negative_prompt": args.negative},
        "assets": assets,
        "poll_log": poll_log,
        "note": "Times are measured from this laptop: latency includes network and the "
                "response transfer. startup = Create -> first 502 from the container; "
                "load = first 502 -> /v1/models 200.",
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(f"\nmedian {metrics['median_s']:.2f} s per asset; wrote {out / 'metrics.json'}")
    print("NOW STOP OR DELETE THE ENDPOINT IN THE CONSOLE.")


if __name__ == "__main__":
    main()
