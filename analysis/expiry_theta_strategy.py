"""Candidate strategy: EXPIRY-DAY OTM OPTION SELLING (theta capture), per leg.

Rules (all knowable in real time):
  * Trade only on weekly-expiry day (trade_date == expiry_date).
  * At ENTRY_BAR (10:00 + 1 bar) look at each OTM option (CE and PE separately).
    Sell it only if premium is between PMIN and PMAX (not too cheap to fall 10, not a deep-ITM/ATM monster).
  * Target  : premium falls TP pts      (net ~10 after 1 pt slippage/costs)
  * Stop    : premium rises SL pts
  * Time    : exit at 15:10 close if neither hit
Conservative fills: if both SL and TP are inside the same 1-min bar, SL is assumed to hit first.
"""
import numpy as np, pandas as pd
from common import load, legs, sim

ENTRY_BAR, TP, SL, PMIN, PMAX, SLIP, LAST = 45, 12, 25, 15, 60, 1.0, 355

o, i = load()
rows = []
for L in legs(o, i):
    if L['dte'] != 0: continue
    e = ENTRY_BAR
    prem = L['o'][e]
    if not (PMIN <= prem <= PMAX): continue
    r = sim(L, e, -1, TP, SL, slip=SLIP, last=LAST)
    mae = (L['h'][e:r[1] + 1].max() - prem)
    rows.append(dict(date=L['date'], side=L['side'], strike=L['strike'], entry_time=str(L['ts'][e])[-8:],
                     entry=prem, pnl=round(r[0], 2), exit=r[2], bars_held=r[1] - e, max_adverse=round(mae, 1)))
t = pd.DataFrame(rows).sort_values(['date', 'side']).reset_index(drop=True)
print(t.to_string())
print()
print('trades', len(t), '| days', t.date.nunique(), '| win', round((t.pnl > 0).mean(), 2),
      '| TP', (t.exit == 'TP').sum(), 'SL', (t.exit == 'SL').sum(), 'EOD', (t.exit == 'EOD').sum())
print('avg pnl/trade', round(t.pnl.mean(), 2), '| total pts', round(t.pnl.sum(), 1),
      '| avg win', round(t[t.pnl > 0].pnl.mean(), 1), '| avg loss', round(t[t.pnl <= 0].pnl.mean(), 1))
eq = t.pnl.cumsum()
print('max drawdown pts', round((eq.cummax() - eq).max(), 1), '| worst trade', t.pnl.min())
print('median bars to exit', t.bars_held.median())
t.to_csv(r'd:\practice\python\algo7\output\expiry_theta_trades.csv', index=False)
