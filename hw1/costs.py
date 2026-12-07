"""Homework 1 cost split, as in lesson 05: cost per asset = F/N + c.

F = (startup_s + load_s) x price per second   paid once per run
c = median_s x price per second               paid once per asset

Usage:
    python3 hw1/costs.py hw1/runs/<run-id>/metrics.json --price-per-hour 1.10
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("metrics")
    ap.add_argument("--price-per-hour", type=float, required=True,
                    help="USD per hour your run paid (GPU preset, preemptible price)")
    ap.add_argument("--n", type=int, nargs="*", default=[1, 10, 100, 1000])
    args = ap.parse_args()

    path = Path(args.metrics)
    m = json.loads(path.read_text())
    per_s = args.price_per_hour / 3600
    fixed_s = m["startup_s"] + m["load_s"]
    F = fixed_s * per_s
    c = m["median_s"] * per_s

    print(f"GPU {m['gpu']}  price ${args.price_per_hour:.4f}/h")
    print(f"startup {m['startup_s']:.1f} s + load {m['load_s']:.1f} s = fixed {fixed_s:.1f} s")
    print(f"median generation {m['median_s']:.3f} s  (all: {m['latency_s']})")
    print(f"F = ${F:.5f} per run   c = ${c:.6f} per asset\n")
    print(f"{'N':>6}  {'USD per asset':>14}  {'USD per run':>12}")
    table = {}
    for n in args.n:
        per_asset = F / n + c
        table[n] = per_asset
        print(f"{n:>6}  {per_asset:>14.6f}  {per_asset * n:>12.4f}")
    actual_10 = m["create_to_done_s"] * per_s
    print(f"\nThis run (create -> last asset, {m['create_to_done_s']:.0f} s): ${actual_10:.4f}"
          " (plus idle time until you stopped the Endpoint)")

    m["cost"] = {"price_per_hour_usd": args.price_per_hour, "fixed_s": round(fixed_s, 2),
                 "F_usd": round(F, 6), "c_usd": round(c, 8),
                 "per_asset_usd": {str(n): round(v, 8) for n, v in table.items()}}
    path.write_text(json.dumps(m, indent=2))


if __name__ == "__main__":
    main()
