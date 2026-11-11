# 📋 Experiment Log — Darkhorse Trading

Public, dated, honest. This file is the receipt trail: what we tested, what it
showed, and what we did next. Nothing here is a performance promise.

**The commitment:** paper first for weeks → testnet with mock money → mainnet
only if the pre-registered criteria below are met. Every claim in this file
links to the SQLite journal it came from (`darkhorse.db`).

---

## Pre-registered promotion criteria (written 2026-10-26, BEFORE results)

We move to the next rung of the ladder only when ALL of these hold, judged on
the paper journal as-is — no parameter re-tuning to force a pass:

| # | Criterion | Threshold |
|---|---|---|
| 1 | Minimum paper trades before judging | **≥ 100 closed trades** |
| 2 | Expectancy per trade (after 4.5 bps fee + 5 bps slippage) | **> 0** |
| 3 | Profit factor (gross win / gross loss) | **> 1.2** |
| 4 | Max drawdown | **< 50%** of start balance |
| 5 | Tested across market regimes | trending AND ranging weeks included |
| 6 | Every parameter set tried is counted | `learn.py` train AND validate stats logged |

If criteria fail → we stay on paper (or change strategy openly, logged here).
If they pass → testnet for real order mechanics, then the mainnet ACK gate.

---

## Log

### 2026-10-26 — Day 0: system built, paper run started

- **Built & verified** (all checks green, see commit history):
  - paper broker on live Hyperliquid prices (BTC/ETH/SOL, 15m candles)
  - fee (4.5 bps) + slippage (5 bps) modeled on every simulated fill
  - risk layer: 60%/trade sizing, 80% max exposure, 10 trades/day cap,
    15% daily loss limit, 30-min cooldown after stop-loss
  - $5 equity floor → flatten + halt latch (tested by forced breach)
  - dashboard at `127.0.0.1:8765` (screenshot in README)
  - walk-forward learner, Jev/Nebius analyst gate, live ACK gate
- **First full trade lifecycle** (paper, live prices):
  - entry: BTC @ $80,274.62 — fresh EMA cross up, RSI 56, volume ×3.1
  - exit: signal-exit @ $80,041.46 — EMA flipped down
  - **PnL: −$0.0020** on $0.60 notional (fees + slippage modeled)
- **First learning run:** best of 180 parameter combos for BTC = **−1.87%
  expectancy/trade on validation** (train −1.26%). ETH/SOL: not enough
  signal trades. Honest read: the default strategy has NO edge after costs
  right now. This is expected — it's why we paper trade.
- **Status:** 🟡 PAPER — collecting trades. No conclusions possible or drawn.

#### 2026-11-12 — Week 2 review (catch-up: the scheduled Mon Nov 9 run did not execute)

- **Paper status:** 1 closed trade total (unchanged since Day 0); 243 decisions
  logged across 4x-daily batches; equity flat at $0.9977 (-0.23% from fees on
  the single round trip).
- **The quiet-streak problem, stated honestly:** 17 days, 1 trade. The entry
  rules (fresh EMA cross + RSI + volume spike, all at once) have fired once in
  a choppy, drifting market. No conclusion is possible at n=1, and the sample
  is growing at ~0.05 trades/day -- far too slow to ever reach the
  pre-registered 100-trade bar. This is now the PRIMARY project risk.
- **3-engine head-to-head (walk-forward + 20-bar embargo):** breakout won on
  all three coins this week (BTC -1.871%/trade over 12, ETH -1.871% over 9,
  SOL -1.871% over 11 validation trades). Trend engine did not produce
  qualifying validation runs. Every engine remains NEGATIVE after costs.
- **Criteria verdict (pre-registered, unchanged):**
  1. trades >= 100: FAIL (1/100)
  2. expectancy > 0 after fees: FAIL (-0.0020/trade, n=1)
  3. profit factor > 1.2: FAIL (n/a, no wins)
  4. max drawdown < 50%: PASS (0.23% -- trivially, nothing happened)
  5. multi-regime coverage: FAIL (one flat regime, one trade)
  6. all tried parameter sets counted: PASS (learn_history.jsonl, 3 engines)
- **Also missing:** the scheduled Nov 2 READINESS_REPORT did not execute
  (run skipped/missed). Logged here rather than silently ignored.
- **Next action:** the entry rules are too strict for the current regime.
  Proposal for next week (human approval required): let the learner also
  search a wider entry band (e.g. vol_ratio_min 1.0-1.1, rsi_max 75-80 for
  trend) -- changes must still win on VALIDATION data before config changes.
  Ladder: no advancement.


## Entry template (for future updates)

```
### YYYY-MM-DD — Day N: <headline>
- trades since last entry: N (total N)
- expectancy: $X/trade | profit factor: X.XX | max drawdown: X%
- what changed (if anything): ...
- verdict vs pre-registered criteria: pass/fail per item
- next action: ...
```

---

## Why we publish failures

The "$14 → $7,643" genre survives on survivorship bias — nobody posts the
liquidation. This file exists to be the opposite: pre-registered criteria,
dated entries, failures kept visible. If the day comes when every criterion
passes for 100+ trades, the receipts will already be here.
