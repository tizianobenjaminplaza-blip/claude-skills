#!/usr/bin/env python3
"""volume_screener.py — Surface memecoin perp symbols with rising volume on Bybit.

Stdlib-only (urllib). Reads Bybit's PUBLIC market-data endpoint — no API key, no
authentication, no order placement. Read-only research.

Two signals are combined per symbol:
  1. turnover24h        — 24h quoted-volume (USDT). Liquidity filter.
  2. price_change_pct    — 24h price change, as a momentum tie-breaker.

"Rising volume" on a single REST snapshot can only be approximated: Bybit's ticker
gives a 24h turnover, not a time series. So this tool ranks by absolute 24h turnover
and flags symbols whose turnover-to-prev-turnover ratio (when --prev is supplied
from an earlier snapshot file) is climbing. Run it twice, a few hours apart, passing
the first run's JSON as --prev, to get a true rising-volume read.

A curated memecoin symbol filter (substring match on a base-asset allowlist) keeps
the screen to meme tickers rather than majors.

If the network is unreachable (restricted environment), pass --fixture to score an
embedded snapshot, or --sample for a one-line demo.

Usage
-----
    python volume_screener.py --sample
    python volume_screener.py --fixture
    python volume_screener.py --top 15
    python volume_screener.py --top 15 --output json > snap1.json
    python volume_screener.py --prev snap1.json --top 15      # rising-volume delta
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

BYBIT_TICKERS_URL = "https://api.bybit.com/v5/market/tickers?category=linear"

# Base-asset substrings that mark a symbol as a memecoin. Extend as needed.
MEME_BASES = [
    "DOGE", "SHIB", "PEPE", "WIF", "BONK", "FLOKI", "MEME", "BRETT", "POPCAT",
    "MEW", "TURBO", "MOG", "PONKE", "PNUT", "GOAT", "NEIRO", "BOME", "DEGEN",
    "TRUMP", "MELANIA", "FARTCOIN", "AI16Z", "MOODENG", "CHILLGUY", "ACT",
]

# Embedded fixture so the tool runs in a no-network sandbox.
_FIXTURE = [
    {"symbol": "PEPEUSDT", "turnover24h": "182000000", "lastPrice": "0.00001234", "price24hPcnt": "0.142"},
    {"symbol": "WIFUSDT",  "turnover24h": "95000000",  "lastPrice": "1.842",       "price24hPcnt": "0.061"},
    {"symbol": "BONKUSDT", "turnover24h": "54000000",  "lastPrice": "0.00002710",  "price24hPcnt": "-0.033"},
    {"symbol": "DOGEUSDT", "turnover24h": "410000000", "lastPrice": "0.1623",      "price24hPcnt": "0.021"},
    {"symbol": "BTCUSDT",  "turnover24h": "9800000000","lastPrice": "64000",       "price24hPcnt": "0.004"},
    {"symbol": "POPCATUSDT","turnover24h":"31000000",  "lastPrice": "0.412",       "price24hPcnt": "0.205"},
]


def fetch_tickers(timeout: float = 10.0) -> List[Dict[str, Any]]:
    """Fetch the live ticker list from Bybit's public endpoint."""
    req = urllib.request.Request(BYBIT_TICKERS_URL, headers={"User-Agent": "memecoin-screener/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if payload.get("retCode") != 0:
        raise RuntimeError(f"Bybit API error: {payload.get('retMsg')}")
    return payload.get("result", {}).get("list", [])


def is_meme(symbol: str) -> bool:
    base = symbol.replace("USDT", "").replace("PERP", "")
    return any(m in base for m in MEME_BASES)


def screen(
    tickers: List[Dict[str, Any]],
    top: int,
    prev: Optional[Dict[str, float]] = None,
    meme_only: bool = True,
) -> List[Dict[str, Any]]:
    rows = []
    for t in tickers:
        sym = t.get("symbol", "")
        if meme_only and not is_meme(sym):
            continue
        try:
            turnover = float(t.get("turnover24h") or 0)
            last = float(t.get("lastPrice") or 0)
            chg = float(t.get("price24hPcnt") or 0) * 100
        except (TypeError, ValueError):
            continue
        if turnover <= 0:
            continue
        row = {
            "symbol": sym,
            "turnover24h_usd": turnover,
            "last_price": last,
            "price_change_24h_pct": round(chg, 2),
        }
        if prev and sym in prev and prev[sym] > 0:
            row["turnover_delta_pct"] = round((turnover - prev[sym]) / prev[sym] * 100, 1)
            row["volume_rising"] = turnover > prev[sym]
        rows.append(row)

    # Rank: if we have deltas, rising volume first; else absolute turnover.
    if prev:
        rows.sort(key=lambda r: (r.get("turnover_delta_pct", -1e9), r["turnover24h_usd"]), reverse=True)
    else:
        rows.sort(key=lambda r: r["turnover24h_usd"], reverse=True)
    return rows[:top]


def _print_human(rows: List[Dict[str, Any]], rising_mode: bool) -> None:
    if not rows:
        print("No matching symbols.")
        return
    print("=" * 78)
    print(f"BYBIT MEMECOIN VOLUME SCREEN  ({'rising-volume delta' if rising_mode else 'absolute 24h turnover'})")
    print("=" * 78)
    hdr = f"{'SYMBOL':<14}{'24h TURNOVER':>16}{'24h CHG%':>10}"
    if rising_mode:
        hdr += f"{'VOL Δ%':>10}{'RISING':>8}"
    print(hdr)
    print("-" * 78)
    for r in rows:
        line = (f"{r['symbol']:<14}{r['turnover24h_usd']:>16,.0f}"
                f"{r['price_change_24h_pct']:>9.2f}%")
        if rising_mode:
            d = r.get("turnover_delta_pct")
            line += f"{(f'{d:+.1f}' if d is not None else 'n/a'):>10}"
            line += f"{('YES' if r.get('volume_rising') else 'no'):>8}"
        print(line)
    print("-" * 78)
    print("Research only — read-only public data. No orders placed. Confirm structure")
    print("in TradingView and size with position_sizer.py before any manual entry.")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--top", type=int, default=10, help="How many symbols to show (default 10)")
    p.add_argument("--prev", help="Path to an earlier JSON snapshot to compute rising-volume delta")
    p.add_argument("--all-symbols", action="store_true", help="Do not restrict to the memecoin allowlist")
    p.add_argument("--fixture", action="store_true", help="Score the embedded fixture (no network)")
    p.add_argument("--sample", action="store_true", help="One-line demo over the fixture")
    p.add_argument("--output", choices=["human", "json"], default="human")
    args = p.parse_args()

    prev_map: Optional[Dict[str, float]] = None
    if args.prev:
        try:
            with open(args.prev, "r", encoding="utf-8") as f:
                prev_rows = json.load(f)
            prev_map = {r["symbol"]: float(r["turnover24h_usd"]) for r in prev_rows}
        except (OSError, ValueError, KeyError) as e:
            print(f"Could not read --prev snapshot: {e}", file=sys.stderr)
            return 1

    if args.sample or args.fixture:
        tickers = _FIXTURE
        source = "fixture"
    else:
        try:
            tickers = fetch_tickers()
            source = "live"
        except (urllib.error.URLError, RuntimeError, TimeoutError) as e:
            print(f"Live fetch failed ({e}). Falling back to embedded fixture.", file=sys.stderr)
            tickers = _FIXTURE
            source = "fixture"

    rows = screen(tickers, top=args.top, prev=prev_map, meme_only=not args.all_symbols)

    if args.output == "json":
        print(json.dumps(rows, indent=2))
    else:
        if source == "fixture":
            print("[source: embedded fixture — not live data]\n")
        _print_human(rows, rising_mode=prev_map is not None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
