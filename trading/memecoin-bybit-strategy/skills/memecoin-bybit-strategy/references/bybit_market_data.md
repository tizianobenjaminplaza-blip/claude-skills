# Bybit Public Market Data — What the Screener Touches (and What It Doesn't)

The volume screener reads exactly one endpoint, and it is public. No API key, no
signature, no account scope. This doc documents it so the read-only boundary is
auditable.

## Endpoint used

```
GET https://api.bybit.com/v5/market/tickers?category=linear
```

- **Category `linear`** = USDT perpetual contracts (where the meme perps live).
- **Public** — no authentication header, no `api_key`/`sign` params.
- Returns a `result.list` array of ticker objects.

### Fields the screener consumes

| Field | Meaning | Use in skill |
|-------|---------|--------------|
| `symbol` | Contract symbol, e.g. `PEPEUSDT` | Memecoin allowlist filter |
| `turnover24h` | 24h turnover in quote currency (USDT) | Primary volume rank |
| `lastPrice` | Last traded price | Display / sizing reference |
| `price24hPcnt` | 24h price change (fraction, e.g. `0.142` = +14.2%) | Momentum tie-breaker |

Everything else in the payload is ignored.

## Rising volume requires two snapshots

A single ticker call returns a **trailing 24h** turnover, not a time series. "Rising
volume" therefore can't be read from one call. The screener's `--prev` flag takes an
earlier snapshot's JSON and computes a turnover delta per symbol, so two runs a few
hours apart produce a true rising/falling read. Rank then prefers rising volume.

## Rate limits & etiquette

- Bybit's public market endpoints are IP-rate-limited (generous for a few manual
  calls; see Bybit API docs "Rate Limit"). This skill makes **one** request per run.
- Some hosting/datacenter IPs receive `HTTP 403` from Bybit's edge. The screener
  catches this and falls back to an embedded fixture so the tool still runs (clearly
  labelled `[source: embedded fixture — not live data]`). For live data, run it from
  a network Bybit serves (typically your own machine).

## What is deliberately NOT touched

- No `/v5/order/*` (placing/cancelling orders).
- No `/v5/position/*` (account positions).
- No `/v5/account/*` (balances).
- No private WebSocket, no API key, no signing.

The skill cannot move money even if instructed to — it has no code path to a private
endpoint. That is the intended design.

## Sources

1. Bybit API v5, "Get Tickers" — https://bybit-exchange.github.io/docs/v5/market/tickers
2. Bybit API v5, "Introduction / Authentication" — public vs private endpoint scope.
3. Bybit API v5, "Rate Limit" — https://bybit-exchange.github.io/docs/v5/rate-limit
4. Bybit API v5, "Enums (category=linear)" — contract category definitions.
5. Python docs, `urllib.request` — the stdlib HTTP client used (no third-party deps).
6. Bybit, "Perpetual Contracts" help-center overview — what USDT-perp turnover means.
