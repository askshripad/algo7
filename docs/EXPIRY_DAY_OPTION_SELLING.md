# Expiry-Day OTM Option Selling (Research Strategy)

**Status: research lead, not ready for live trading.** The edge is small, the sample is small (29 expiry days), and the risk is open-ended when run naked. Paper-trade first.

All numbers are in Nifty option **premium points**. Research only, not financial advice.

---

## 1. Idea

On weekly expiry day, OTM options lose value quickly through time decay. Selling an OTM leg and taking a small profit often works, because the premium usually falls faster than it rises. A hard stop limits the loss when it doesn't.

The same rule on non-expiry days loses money, so the effect is specific to expiry day.

---

## 2. Rules

| Item | Rule |
|---|---|
| Day | Weekly expiry day only (`trade_date == expiry_date`) |
| Instrument | Nifty weekly options, nearest expiry |
| Entry time | 10:00 (sweet spot; entries at 10:15 and later averaged about 0 or less) |
| Legs | CE and PE handled **independently** (up to 2 trades per day) |
| Leg selection | OTM leg (CE above spot, PE below spot) whose premium at 10:00 is between **15 and 60**, closest to about 30 |
| Action | **Sell** the leg |
| Target | Premium falls **12 points** (about 11 net of cost) |
| Stop | Premium rises **25 points** |
| Time exit | 15:10, if neither target nor stop is hit |
| Cost assumed | 1 point per trade |
| Skip | Any leg outside the 15-60 premium range |

Intraday fill model used in the backtests: if the target and stop both fall inside the same bar, the stop is assumed to hit first. Stops fill at the stop price (optimistic, see section 5).

---

## 3. Results

TP 12 and SL 25 were chosen after looking at dataset A. Dataset B is therefore an out-of-sample check.

| Dataset | Legs | Expiry days | Win rate | Avg per leg | 95% range for avg | Stop-outs |
|---|---|---|---|---|---|---|
| A: `db/strangle_data.db`, 1-min bars (Nov 2025 - Mar 2026, Oct 2026) | 14 | 13 | 93% | +8.4 | +2.5 to +11.0 | 1 |
| B: live snapshot DB, 30-sec snapshots, full chains (17 Mar - 7 Jul 2026) | 32 | 16 | 78% | +3.7 | -0.6 to +7.5 | 6 |
| **Pooled** | **46** | **29** | **83%** | **+5.1** | **+1.8 to +8.5** | **7** |

**Per day, selling both legs (29 days):** average +8.1, median +11, 7 losing days, worst -26, best +22, max drawdown 30 points.

**Parameter sensitivity (dataset B, 180 combinations):** 74% positive, median +1.5 per leg.

| Entry time | Avg per leg across parameter sets |
|---|---|
| 9:45 | +3.5 |
| 10:00 | +2.9 |
| 10:15 | +0.5 |
| 10:30 | -0.7 |

**Control: same rule on non-expiry days (dataset B)**

| Days to expiry | Legs | Win rate | Avg per leg |
|---|---|---|---|
| 0 (expiry) | 32 | 78% | +3.7 |
| 1 | 20 | 50% | -5.6 |
| 4+ | 33 | 58% | -2.3 |

---

## 4. Money view

Lot size 75 is assumed (the project's default order quantity; confirm the contract lot size with your broker).

| Item | Points | About (INR per lot) |
|---|---|---|
| Average per leg | +5.1 | 380 |
| Average per day, both legs | +8.1 | 610 |
| One stop-out | -26 | -1,950 |
| A failed stop on a 250-pt spike | -250 | -18,750 |

Naked option selling needs a large margin per lot. Margin was not modelled; check with your broker.

---

## 5. Risks and weaknesses

1. **The average premium does not decay.** The median sold leg fell 23 points by the close, but the mean was about 0 because a few legs spiked.
2. **Large tails.** After entry, the sold leg rose at least 25 points on 37% of legs, at least 60 on 22%, at least 100 on 9%. The maximum was 250.
3. **Some wins depended on ordering.** For example, the 2 Jun CE rose 181 points later in the day, but the 12-point target hit first and counted as a win.
4. **Stops can fail.** On expiry day an OTM premium can jump 100+ points in one candle. Backtests fill the stop at its price; live fills will be worse.
5. **Small sample.** 46 legs over 29 days. The 93% win rate in dataset A did not hold in dataset B (78%).
6. **Both legs can lose together.** In a sharp trend one leg can stop out while the other does not help enough (for example 17 Mar, 24 Mar, 9 Jun).

### Stress test (all 46 legs)

| Cost per trade | Stop fills worse by | Pooled avg | Dataset B only |
|---|---|---|---|
| 1 pt | 0 | +5.1 | +3.7 |
| 2 pts | 5 | +3.4 | +1.8 |
| 3 pts | 10 | +1.6 | -0.2 |

With realistic slippage the edge is about 1 to 3 points per leg.

### Defined-risk version (sell leg, buy a wing 50/100/150 points further out)

Tested on dataset B only with 2 points of cost. The edge mostly disappears: median expectancy -0.1 points and only 46% of configurations positive. The wing and the second leg's slippage cancel the time-decay gain.

---

## 6. Not tested

- Expiry days in Oct - Dec 2026: the live DB only saved the ATM +/- 100 pair there, so full chains cannot be rebuilt.
- Fills during fast moves (data is 30-sec snapshots or 1-min bars).
- Margin, brokerage and tax in detail.
- Holiday-shifted expiries are detected from the last day each contract appears in the data.

---

## 7. Suggested next steps

1. Restore full-chain saving in the collector.
2. Log the signals on every expiry for 20+ weeks (no real orders) and compare with real fills.
3. Do not size up on the strength of the first sample's win rate.
4. Re-check the entry time, target, and stop on the new data before any live use.

---

## 8. Reproduce

Run from `analysis/`:

| Script | Purpose |
|---|---|
| `expiry_theta_strategy.py` | Dataset A, base rule, trade list |
| `exp_live_test.py` | Dataset B, parameter grid |
| `exp_deep.py` | Pooled stats, tails, stress, non-expiry control |
| `exp_hedge.py` | Defined-risk (spread) variant |
| `common.py`, `vr_lib.py` | Loaders and simulators |

Outputs: `output/expiry_theta_trades.csv` (dataset A), `output/expiry_theta_pooled.csv` (all legs).
