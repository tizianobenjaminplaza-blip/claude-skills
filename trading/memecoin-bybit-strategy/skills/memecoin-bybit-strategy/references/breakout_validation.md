# Breakout Validation — Real Breaks vs Fakeouts

Memecoins fake out more than almost any other class of perp. The breakout checklist
encodes a rule-set whose whole purpose is to refuse the fakeouts that *look* like
breaks. This doc explains each gate.

## What a real breakout requires

### 1. A CLOSE above the level (HARD)
A wick above resistance is not a break — it is a liquidity grab. The candle must
**close** beyond the level on the timeframe you're trading. Feed the checklist the
*close*, never the high. This single rule filters the majority of meme fakeouts.

### 2. Expansion in volume (HARD)
A genuine break is participation, not a drift. The breakout candle's volume should
be meaningfully above the recent average — the checklist requires **≥ 1.5×** the
20-period average. A break on declining volume is the classic bull trap.

### 3. A buffer above the level (SOFT)
Price closing a hair above resistance often gets reclaimed. A small buffer
(default ≥ 0.3% above the level) filters level-huggers. On higher-volatility memes
you may widen this.

### 4. A retest that holds (SOFT, high value)
The highest-probability entry is not the break itself — it's the **retest**: price
breaks, pulls back to the old resistance (now support), and holds. Entering the
retest gives a tighter, structurally-justified stop and avoids buying the spike.
The checklist credits `--retest-held`.

### 5. Risk/reward ≥ 2 (HARD)
The distance to a *realistic* target must be at least twice the distance to the
structural stop. If the only way to reach 2R is to tuck the stop inside the noise,
there is no trade — the setup doesn't pay enough for the risk.

### 6. Stop beyond structure (SOFT)
The stop belongs **below the broken level** (for a long), beyond the noise zone —
not at an arbitrary percentage. A stop above the broken level sits where normal
retests breathe and will be hit for no reason.

## Fakeout filters (why memes are special)

- **Low float + high leverage** ⇒ violent stop-hunts above obvious levels.
- **Round numbers and prior highs** are liquidity magnets; expect a wick through
  before the real move (or instead of it).
- **Time of day / thin books** amplify wicks; a "break" at an illiquid hour is
  suspect.
- **News-pump breaks** mean-revert fast; volume without a structural base is a
  fade candidate, not a breakout.

## Sources

1. John J. Murphy, *Technical Analysis of the Financial Markets* — breakouts,
   support/resistance, the role of volume confirmation.
2. Thomas Bulkowski, *Encyclopedia of Chart Patterns* — measured statistics on
   breakout success/failure and throwbacks (retests).
3. Adam Grimes, *The Art and Science of Technical Analysis* — failure tests and the
   anatomy of false breakouts.
4. Al Brooks, *Trading Price Action: Trends* — bull/bear traps and reading the
   close vs the wick.
5. Bybit Learn, "How to Identify Breakout vs Fakeout" — exchange-side primer on
   meme/perp breakout behaviour.
6. CMT Association curriculum — volume-confirmation principles for breakouts.
