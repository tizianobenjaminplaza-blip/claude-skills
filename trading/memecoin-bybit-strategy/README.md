# memecoin-bybit-strategy

Decision-support tooling for the memecoin-breakout play on **Bybit** perpetuals.
Screen → validate → size. **It does not trade.**

> No API keys. No private endpoints. No order placement. The skill hands you a
> validated, sized plan; you place the order yourself. This boundary is intentional
> and permanent — see [SKILL.md](skills/memecoin-bybit-strategy/SKILL.md).

## The loop

1. **Screen** — `volume_screener.py` ranks meme perps by rising 24h turnover
   (public read-only data; fixture fallback if the network blocks Bybit).
2. **Validate** — `breakout_checklist.py` returns GO / CAUTION / NO-GO against hard
   gates (close-above-level, volume ≥ 1.5×, R:R ≥ 2.0).
3. **Size** — `position_sizer.py` sizes the position to a hard 1% risk cap and
   reports implied leverage and the exact loss at your stop.

## Quick start

```bash
cd skills/memecoin-bybit-strategy/scripts

# 1. Screen (run twice, hours apart, for a true rising-volume read)
python volume_screener.py --top 15 --output json > snap1.json
python volume_screener.py --prev snap1.json --top 15

# 2. Read structure in TradingView (manual), then validate
python breakout_checklist.py --resistance 0.0125 --close 0.0129 \
  --breakout-vol 4200000 --avg-vol 2100000 --target 0.0150 --stop 0.0119 --retest-held

# 3. Size to 1% risk
python position_sizer.py --equity 5000 --risk-pct 1.0 --entry 0.0129 --stop 0.0119 --max-leverage 10
```

Every script supports `--sample` (worked example) and `--output json`.

## Risk note

Trading memecoin perps with leverage can lose your entire stake quickly. These tools
enforce discipline; they do not predict price and they are not financial advice. You
own every entry.
