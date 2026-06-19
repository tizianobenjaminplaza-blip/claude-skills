#!/usr/bin/env python3
"""position_sizer.py — Fixed-fractional position sizing with a hard risk cap.

Stdlib-only, deterministic. Given account equity, a risk percentage (default 1%),
an entry price and a stop-loss price, it computes the largest position that keeps
the loss at the stop within the risk budget — plus the implied leverage so you can
sanity-check it against the exchange's limits.

This tool sizes risk. It does NOT place orders, connect to any exchange, or hold
API keys. Execution stays with the human.

Key formulas
------------
    risk_budget   = equity * risk_pct
    stop_distance = abs(entry - stop) / entry          (fraction of entry)
    qty           = risk_budget / abs(entry - stop)     (units of the coin)
    notional      = qty * entry
    leverage      = notional / equity                   (implied, if full equity is margin)

A wider stop => smaller position. A 1% stop-distance with a 1% risk budget implies
1x notional of equity; tighter stops imply higher leverage to honour the same risk.

Usage
-----
    python position_sizer.py --sample
    python position_sizer.py --equity 5000 --entry 0.012345 --stop 0.011900
    python position_sizer.py --equity 5000 --risk-pct 0.5 --entry 0.012345 \
        --stop 0.011900 --max-leverage 10 --output json
"""

import argparse
import json
import sys
from typing import Any, Dict


def size_position(
    equity: float,
    risk_pct: float,
    entry: float,
    stop: float,
    max_leverage: float | None = None,
) -> Dict[str, Any]:
    """Return a sizing plan. Pure function — no I/O, no network."""
    errors = []
    if equity <= 0:
        errors.append("equity must be > 0")
    if not (0 < risk_pct <= 100):
        errors.append("risk-pct must be in (0, 100]")
    if entry <= 0:
        errors.append("entry must be > 0")
    if stop <= 0:
        errors.append("stop must be > 0")
    if entry == stop:
        errors.append("entry and stop cannot be equal (stop distance = 0)")
    if errors:
        return {"ok": False, "errors": errors}

    direction = "long" if stop < entry else "short"
    risk_budget = equity * (risk_pct / 100.0)
    per_unit_loss = abs(entry - stop)
    stop_distance_frac = per_unit_loss / entry

    qty = risk_budget / per_unit_loss
    notional = qty * entry
    implied_leverage = notional / equity

    capped = False
    if max_leverage is not None and implied_leverage > max_leverage:
        # Honour the leverage cap: shrink the position. Risk then comes in UNDER budget.
        capped = True
        notional = max_leverage * equity
        qty = notional / entry
        actual_loss = qty * per_unit_loss
        implied_leverage = max_leverage
    else:
        actual_loss = risk_budget

    # Round-trip taker fee context (Bybit perp taker ~0.055%); informational only.
    est_round_trip_fee = notional * 0.00055 * 2

    return {
        "ok": True,
        "direction": direction,
        "inputs": {
            "equity": equity,
            "risk_pct": risk_pct,
            "entry": entry,
            "stop": stop,
            "max_leverage": max_leverage,
        },
        "risk_budget": round(risk_budget, 2),
        "stop_distance_pct": round(stop_distance_frac * 100, 4),
        "position_qty": qty,
        "notional_usd": round(notional, 2),
        "implied_leverage": round(implied_leverage, 2),
        "leverage_capped": capped,
        "max_loss_at_stop_usd": round(actual_loss, 2),
        "max_loss_pct_of_equity": round(actual_loss / equity * 100, 4),
        "est_round_trip_taker_fee_usd": round(est_round_trip_fee, 2),
        "notes": _notes(stop_distance_frac, implied_leverage, capped),
    }


def _notes(stop_distance_frac: float, leverage: float, capped: bool) -> list[str]:
    notes = []
    if stop_distance_frac < 0.005:
        notes.append(
            "Stop is tighter than 0.5% of entry. On a memecoin this is well inside "
            "normal wick noise — expect to be stopped out by randomness."
        )
    if leverage > 10 and not capped:
        notes.append(
            f"Implied leverage is {leverage:.1f}x. Confirm the symbol allows it and "
            "that liquidation sits well beyond your stop."
        )
    if capped:
        notes.append(
            "Position was shrunk to respect --max-leverage, so realised risk is UNDER "
            "your stated budget. That is the safe direction."
        )
    notes.append(
        "Fees + slippage are not part of the risk budget. On thin memecoin books, "
        "slippage can exceed the fee — size with margin to spare."
    )
    return notes


def _print_human(plan: Dict[str, Any]) -> None:
    if not plan["ok"]:
        print("INVALID INPUT:")
        for e in plan["errors"]:
            print(f"  - {e}")
        return
    i = plan["inputs"]
    print("=" * 60)
    print(f"POSITION SIZING — {plan['direction'].upper()}")
    print("=" * 60)
    print(f"Equity:            ${i['equity']:,.2f}")
    print(f"Risk budget:       ${plan['risk_budget']:,.2f}  ({i['risk_pct']}% of equity)")
    print(f"Entry / Stop:      {i['entry']} / {i['stop']}")
    print(f"Stop distance:     {plan['stop_distance_pct']}%")
    print("-" * 60)
    print(f"Position size:     {plan['position_qty']:.6f} units")
    print(f"Notional:          ${plan['notional_usd']:,.2f}")
    print(f"Implied leverage:  {plan['implied_leverage']}x"
          + ("  (CAPPED)" if plan["leverage_capped"] else ""))
    print(f"Max loss at stop:  ${plan['max_loss_at_stop_usd']:,.2f}  "
          f"({plan['max_loss_pct_of_equity']}% of equity)")
    print(f"Est. round-trip fee: ${plan['est_round_trip_taker_fee_usd']:,.2f} (taker)")
    print("-" * 60)
    for n in plan["notes"]:
        print(f"  • {n}")
    print("=" * 60)
    print("This tool sizes risk only. It does NOT place orders. Execution is yours.")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--equity", type=float, help="Account equity in USD")
    p.add_argument("--risk-pct", type=float, default=1.0, help="Max risk per trade as %% of equity (default 1.0)")
    p.add_argument("--entry", type=float, help="Planned entry price")
    p.add_argument("--stop", type=float, help="Stop-loss price")
    p.add_argument("--max-leverage", type=float, default=None, help="Optional leverage cap; shrinks position if exceeded")
    p.add_argument("--output", choices=["human", "json"], default="human")
    p.add_argument("--sample", action="store_true", help="Run an embedded worked example")
    args = p.parse_args()

    if args.sample:
        plan = size_position(equity=5000, risk_pct=1.0, entry=0.012345, stop=0.011900, max_leverage=10)
    else:
        if args.equity is None or args.entry is None or args.stop is None:
            p.error("--equity, --entry and --stop are required (or use --sample)")
        plan = size_position(args.equity, args.risk_pct, args.entry, args.stop, args.max_leverage)

    if args.output == "json":
        print(json.dumps(plan, indent=2))
    else:
        _print_human(plan)
    return 0 if plan["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
