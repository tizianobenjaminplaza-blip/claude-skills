#!/usr/bin/env python3
"""breakout_checklist.py — Deterministic GO / NO-GO gate for a resistance breakout.

Stdlib-only. Encodes a disciplined breakout rule-set so the decision is the same
every time, regardless of mood. It does NOT read charts or place orders — you feed
it the numbers you read off TradingView and it returns a verdict + the reasons.

Checks (each is a hard or soft gate):
  1. close_above_resistance   — price must CLOSE above the level, not just wick it.   [HARD]
  2. breakout_volume_ratio    — breakout candle volume vs recent average (>= 1.5).    [HARD]
  3. buffer_pct               — close is at least N% above the level (default 0.3%),
                                to filter level-hugging fakeouts.                       [SOFT]
  4. retest_held              — price retested the broken level and held (optional).   [SOFT]
  5. risk_reward              — distance to target vs distance to stop (>= 2.0).        [HARD]
  6. stop_beyond_structure    — stop sits below the broken level / structure, not
                                inside the noise zone.                                  [SOFT]

Verdict:
  GO        — all HARD gates pass and >= 1 SOFT gate passes.
  CAUTION   — all HARD gates pass but SOFT gates are weak.
  NO-GO     — any HARD gate fails.

Usage
-----
    python breakout_checklist.py --sample
    python breakout_checklist.py --resistance 0.0125 --close 0.0129 \
        --breakout-vol 4200000 --avg-vol 2100000 --target 0.0150 --stop 0.0119
    python breakout_checklist.py ... --retest-held --output json
"""

import argparse
import json
import sys
from typing import Any, Dict

MIN_VOL_RATIO = 1.5
MIN_RR = 2.0
DEFAULT_BUFFER_PCT = 0.3


def evaluate(
    resistance: float,
    close: float,
    breakout_vol: float,
    avg_vol: float,
    target: float,
    stop: float,
    retest_held: bool = False,
    min_buffer_pct: float = DEFAULT_BUFFER_PCT,
) -> Dict[str, Any]:
    if min(resistance, close, breakout_vol, avg_vol, target, stop) <= 0:
        return {"ok": False, "errors": ["all numeric inputs must be > 0"]}
    if target <= close:
        return {"ok": False, "errors": ["target must be above the breakout close (long setup assumed)"]}
    if stop >= close:
        return {"ok": False, "errors": ["stop must be below the breakout close (long setup assumed)"]}

    checks = []

    # 1. Close above resistance [HARD]
    close_above = close > resistance
    checks.append({
        "name": "close_above_resistance", "severity": "hard", "pass": close_above,
        "detail": f"close {close} {'>' if close_above else '<='} resistance {resistance}",
    })

    # 2. Breakout volume ratio [HARD]
    vol_ratio = breakout_vol / avg_vol
    vol_ok = vol_ratio >= MIN_VOL_RATIO
    checks.append({
        "name": "breakout_volume_ratio", "severity": "hard", "pass": vol_ok,
        "detail": f"vol ratio {vol_ratio:.2f}x (need >= {MIN_VOL_RATIO}x)",
    })

    # 3. Buffer above level [SOFT]
    buffer_pct = (close - resistance) / resistance * 100 if resistance else 0
    buffer_ok = buffer_pct >= min_buffer_pct
    checks.append({
        "name": "buffer_above_level", "severity": "soft", "pass": buffer_ok,
        "detail": f"close is {buffer_pct:.2f}% above level (need >= {min_buffer_pct}%)",
    })

    # 4. Retest held [SOFT]
    checks.append({
        "name": "retest_held", "severity": "soft", "pass": retest_held,
        "detail": "retest confirmed" if retest_held else "no retest confirmation supplied",
    })

    # 5. Risk/reward [HARD]
    reward = target - close
    risk = close - stop
    rr = reward / risk if risk else 0
    rr_ok = rr >= MIN_RR
    checks.append({
        "name": "risk_reward", "severity": "hard", "pass": rr_ok,
        "detail": f"R:R {rr:.2f} (need >= {MIN_RR})",
    })

    # 6. Stop beyond structure [SOFT]
    stop_beyond = stop < resistance
    checks.append({
        "name": "stop_beyond_structure", "severity": "soft", "pass": stop_beyond,
        "detail": ("stop sits below broken level (good)" if stop_beyond
                   else "stop is above the broken level — inside the noise zone"),
    })

    hard_pass = all(c["pass"] for c in checks if c["severity"] == "hard")
    soft_pass_count = sum(1 for c in checks if c["severity"] == "soft" and c["pass"])

    if not hard_pass:
        verdict = "NO-GO"
    elif soft_pass_count >= 1 and (buffer_ok or retest_held):
        verdict = "GO"
    else:
        verdict = "CAUTION"

    return {
        "ok": True,
        "verdict": verdict,
        "vol_ratio": round(vol_ratio, 2),
        "risk_reward": round(rr, 2),
        "buffer_pct": round(buffer_pct, 3),
        "hard_gates_pass": hard_pass,
        "soft_gates_passed": soft_pass_count,
        "checks": checks,
        "reasons": [f"[{'PASS' if c['pass'] else 'FAIL'}] {c['name']} ({c['severity']}): {c['detail']}" for c in checks],
    }


def _print_human(r: Dict[str, Any]) -> None:
    if not r["ok"]:
        print("INVALID INPUT:")
        for e in r["errors"]:
            print(f"  - {e}")
        return
    banner = {"GO": "✅ GO", "CAUTION": "⚠️  CAUTION", "NO-GO": "⛔ NO-GO"}[r["verdict"]]
    print("=" * 64)
    print(f"BREAKOUT VERDICT:  {banner}")
    print("=" * 64)
    print(f"Volume ratio:  {r['vol_ratio']}x     R:R: {r['risk_reward']}     Buffer: {r['buffer_pct']}%")
    print("-" * 64)
    for line in r["reasons"]:
        print(f"  {line}")
    print("-" * 64)
    if r["verdict"] == "NO-GO":
        print("A hard gate failed. Stand down — do not force the entry.")
    elif r["verdict"] == "CAUTION":
        print("Hard gates pass but confirmation is thin. Consider waiting for a retest.")
    else:
        print("Setup qualifies. Size it with position_sizer.py. Execution is yours — manual.")
    print("This tool validates a rule-set. It does NOT place orders.")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--resistance", type=float, help="Resistance level being tested")
    p.add_argument("--close", type=float, help="Closing price of the breakout candle")
    p.add_argument("--breakout-vol", type=float, help="Volume of the breakout candle")
    p.add_argument("--avg-vol", type=float, help="Recent average candle volume (e.g. 20-period)")
    p.add_argument("--target", type=float, help="Profit target price")
    p.add_argument("--stop", type=float, help="Stop-loss price")
    p.add_argument("--retest-held", action="store_true", help="Price retested the broken level and held")
    p.add_argument("--min-buffer-pct", type=float, default=DEFAULT_BUFFER_PCT, help=f"Min %% close above level (default {DEFAULT_BUFFER_PCT})")
    p.add_argument("--output", choices=["human", "json"], default="human")
    p.add_argument("--sample", action="store_true", help="Run an embedded worked example")
    args = p.parse_args()

    if args.sample:
        r = evaluate(resistance=0.0125, close=0.0129, breakout_vol=4_200_000, avg_vol=2_100_000,
                     target=0.0150, stop=0.0119, retest_held=True)
    else:
        required = [args.resistance, args.close, args.breakout_vol, args.avg_vol, args.target, args.stop]
        if any(v is None for v in required):
            p.error("--resistance, --close, --breakout-vol, --avg-vol, --target, --stop are required (or use --sample)")
        r = evaluate(args.resistance, args.close, args.breakout_vol, args.avg_vol,
                     args.target, args.stop, args.retest_held, args.min_buffer_pct)

    if args.output == "json":
        print(json.dumps(r, indent=2))
    else:
        _print_human(r)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
