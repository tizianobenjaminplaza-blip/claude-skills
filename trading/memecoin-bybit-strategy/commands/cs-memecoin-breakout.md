---
name: "cs-memecoin-breakout"
description: "/cs:memecoin-breakout — Run the Bybit memecoin-breakout decision loop: screen rising volume, validate the breakout (GO/NO-GO), and size to a 1% risk cap. Hands over a manual-execution plan; never places orders."
---

# /cs:memecoin-breakout — Bybit Memecoin Breakout Loop

**Command:** `/cs:memecoin-breakout`

Runs the disciplined three-step loop with the `cs-memecoin-strategist` persona.
**Decision-support only — no orders are ever placed.**

## When to Run

- Researching memecoin perp setups on Bybit.
- Validating a resistance breakout before a manual entry.
- Sizing a trade to a fixed 1% risk budget.

## The Loop

1. **Screen** — `volume_screener.py --top 15`, then re-run with `--prev` for a true
   rising-volume read. Pick 1–3 candidates.
2. **Validate** — read structure in TradingView, then `breakout_checklist.py`.
   Hard gates: close-above-level, volume ≥ 1.5×, R:R ≥ 2.0. NO-GO ⇒ stand down.
3. **Size** — `position_sizer.py --equity <E> --risk-pct 1.0 --entry <P> --stop <S>`.
   Reports size, implied leverage, and the exact dollar loss at the stop.
4. **Execute** — you place the order yourself on Bybit. The command's job ends here.

## Forcing Questions (the persona will ask)

- Is volume *rising*, or just high?
- Did it *close* above resistance, or wick it?
- What's the loss at the *structural* stop — is it ≤ 1%?
- Is R:R ≥ 2 without moving the stop into the noise?
- What's your daily loss limit?

## Hard Rules

- Never places, modifies, or cancels orders.
- Never overrides a NO-GO.
- Never sizes above 1% risk; if 1% implies impossible leverage, the trade is too big.
- Always flags fixture vs live data.
