---
name: memecoin-bybit-strategy
description: Decision-support workflow for trading memecoin perps on Bybit — screen for rising volume, validate a resistance breakout with a deterministic GO/NO-GO gate, and size the position to a hard 1% risk cap. Use when researching memecoin setups on Bybit, validating a breakout before entry, or sizing a trade to a fixed risk budget. Sizes and validates only — it never connects to a private account or places orders.
license: MIT
metadata:
  version: 1.0.0
  domain: trading
  execution_model: human-in-the-loop
  network: public-read-only
---

# Memecoin Bybit Strategy

> **This skill does not trade.** It screens public data, validates a breakout against a fixed rule-set, and sizes risk. Every order is placed by you, by hand, on your own account. There are no API keys, no authentication, and no order-routing anywhere in this skill — by design.

A disciplined, three-step decision-support loop for the memecoin-breakout play on Bybit perps:

1. **Screen** for memecoin symbols with rising 24h volume (`volume_screener.py`).
2. **Validate** a resistance breakout with a deterministic GO/NO-GO gate (`breakout_checklist.py`).
3. **Size** the position so the loss at your stop never exceeds 1% of equity (`position_sizer.py`).

The point of encoding this as deterministic tools is to take emotion out of three places where memecoin traders blow up: chasing volume that already peaked, entering on a wick instead of a confirmed break, and oversizing because "this one's different."

## Why human-in-the-loop (read this first)

Memecoins fake out constantly. A 1% stop on a meme perp will get hit by ordinary wick noise. Leverage liquidations are irreversible. For those reasons this skill deliberately stops at the point of execution: it hands you a sized, validated plan and you decide whether to click. Automating the click is out of scope and will stay out of scope.

## Workflow

### 1. Screen for rising volume
```bash
# Snapshot now (needs outbound network to api.bybit.com; falls back to a fixture if blocked)
python scripts/volume_screener.py --top 15 --output json > snap1.json

# A few hours later, compare to get a TRUE rising-volume read
python scripts/volume_screener.py --prev snap1.json --top 15
```
A single REST snapshot only gives 24h turnover, not a trend. Run it twice and pass the first as `--prev` to rank by *rising* volume rather than absolute volume. Pick 1–3 candidates.

### 2. Read structure in TradingView (manual)
Open each candidate on TradingView. Identify the **resistance level**, the **breakout candle volume** vs the recent average, your **profit target**, and where structure says the **stop** belongs (below the broken level, not inside the noise). See [references/breakout_validation.md](references/breakout_validation.md).

### 3. Validate the breakout
```bash
python scripts/breakout_checklist.py \
  --resistance 0.0125 --close 0.0129 \
  --breakout-vol 4200000 --avg-vol 2100000 \
  --target 0.0150 --stop 0.0119 --retest-held
```
Verdict is `GO` / `CAUTION` / `NO-GO`. Any failed HARD gate (close-above-level, volume ≥1.5x, R:R ≥2.0) ⇒ NO-GO. Stand down on a NO-GO; do not override it.

### 4. Size to 1% risk
```bash
python scripts/position_sizer.py \
  --equity 5000 --risk-pct 1.0 \
  --entry 0.0129 --stop 0.0119 --max-leverage 10
```
Returns position size, notional, implied leverage and the exact dollar loss at the stop. Wider stop ⇒ smaller position. The `--max-leverage` cap shrinks the position (risk comes in *under* budget) rather than ever exceeding your stated risk.

### 5. Execute manually
If — and only if — the breakout is a GO and the position is sized, you place the order yourself on Bybit. The skill's job ended at step 4.

## Forcing questions (answer before any entry)

1. **Is volume actually rising, or just high?** High turnover that's falling means you're late. Use the `--prev` delta, not the absolute number.
2. **Did it CLOSE above resistance, or just wick it?** A wick is not a break. The checklist enforces close-above; don't feed it the high.
3. **Where does structure put the stop — and what's the loss there?** Run the sizer with the *structural* stop, not a stop reverse-engineered from the size you want.
4. **Is the R:R ≥ 2?** If the only way to get 2R is to move the stop inside the noise, there is no trade.
5. **What's your max daily loss?** Per-trade risk is 1%; decide your daily stop (e.g. 3 reds = done) before you start, not after.

## Tools

| Script | Purpose | Network |
|--------|---------|---------|
| `scripts/volume_screener.py` | Rank memecoin perps by 24h / rising turnover | Public read-only (fixture fallback) |
| `scripts/breakout_checklist.py` | Deterministic GO/NO-GO breakout gate | None |
| `scripts/position_sizer.py` | Fixed-fractional sizing to a hard risk cap | None |

All stdlib-only. All emit `--output json` for piping. `--sample` runs a worked example on each.

## References

- [references/risk_discipline.md](references/risk_discipline.md) — fixed-fractional sizing, the 1% rule, leverage vs liquidation, daily loss limits.
- [references/breakout_validation.md](references/breakout_validation.md) — what a real breakout looks like, volume confirmation, retests, fakeout filters.
- [references/bybit_market_data.md](references/bybit_market_data.md) — the public `/v5/market/tickers` endpoint, fields used, rate limits, and why no private endpoints are touched.

## Out of scope (and staying there)

- Placing, modifying, or cancelling orders.
- Any authenticated/private Bybit endpoint or API key.
- Auto-execution on a signal.
- Financial advice. This is a tooling aid for your own decisions; you own the outcome.
