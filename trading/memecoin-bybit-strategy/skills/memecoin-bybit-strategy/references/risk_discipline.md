# Risk Discipline — Fixed-Fractional Sizing & the 1% Rule

The single most important number in this skill is the one the position sizer
protects: **the most you can lose on one trade.** Everything else (volume,
structure, leverage) is secondary to not blowing up.

## The 1% rule

Risk no more than 1% of account equity on any single trade. With $5,000 that is
a $50 maximum loss — regardless of the coin, the conviction, or the leverage. This
is the fixed-fractional model: position size flexes so that the *loss at the stop*
stays constant.

    risk_budget   = equity × risk_pct
    position_qty  = risk_budget ÷ |entry − stop|

The corollary that traders hate: **a tighter stop does not mean a bigger bet is
safe — it means the market can take you out faster.** On memecoins, a stop closer
than ~0.5% of price is inside ordinary wick noise.

## Leverage is not risk — the stop is

A common error is treating leverage as the risk dial. It isn't. Your risk is
`|entry − stop| × qty`. Leverage only determines how much margin is tied up and
where liquidation sits. The discipline:

1. Size from the **stop**, using the 1% rule.
2. Read the **implied** leverage the sizer reports.
3. Confirm liquidation price sits **well beyond** your stop, so you exit on *your*
   stop, not the exchange's liquidation.

If honouring 1% risk implies leverage your account or the symbol won't allow, the
trade is too big — take less size, never more risk.

## Daily loss limit

Per-trade risk is necessary but not sufficient. Decide a **daily stop** before the
session — e.g. three consecutive losers (≈3% drawdown) ends the day. Memecoin
sessions are where revenge-trading destroys accounts; the daily limit is the
circuit breaker.

## Fees and slippage are not in the budget

The 1% budget covers the price move to your stop. Taker fees (~0.055% per side on
Bybit perps) and slippage on thin memecoin books are *extra*. On illiquid meme
perps slippage can dwarf the fee. Size with margin to spare and treat the 1% as a
ceiling, not a target.

## Sources

1. Van Tharp, *Trade Your Way to Your Financial Freedom* — position sizing & the
   "R-multiple" / fixed-fractional model.
2. Alexander Elder, *Trading for a Living* — the 2% and 6% rules (per-trade and
   monthly risk caps).
3. Ralph Vince, *The Mathematics of Money Management* — optimal-f and the danger of
   over-leveraging fixed-fractional bets.
4. Bybit, "Trading Fee Structure" — perpetual taker/maker fees
   (https://www.bybit.com/en/help-center/article/Trading-Fee-Structure).
5. Bybit, "Liquidation Process / Maintenance Margin" docs — why liquidation can
   precede your stop under high leverage.
6. CME Group / Investopedia, "Risk of Ruin" — probability-of-ruin math motivating
   small per-trade fractions.
