"""Expiry-day short strangle (combined CE+PE premium). Realistic grid with entry premium filter."""
import numpy as np, pandas as pd, itertools
import strat_idx as S
from strat_short_strangle import combo

pd.set_option('display.width', 250)

EXP = []
for d in S.dates:
    p = combo(S.days[d])
    if p and p[0]['dte'] == 0:
        EXP.append((d, *p))
print('expiry days', len(EXP))


def trade(ce, pe, e, tp, sl, slip, exit_bar=345, pmin=25, pmax=90):
    o = ce['o'] + pe['o']; h = ce['h'] + pe['h']; l = ce['l'] + pe['l']; c = ce['c'] + pe['c']
    ent = o[e]
    if not (pmin <= ent <= pmax):
        return None
    mae = 0.0
    for k in range(e, exit_bar):
        if h[k] >= ent + sl:
            return dict(pnl=-sl - slip, why='SL', k=k, entry=ent, mae=sl)
        if l[k] <= ent - tp:
            return dict(pnl=tp - slip, why='TP', k=k, entry=ent, mae=max(mae, h[k] - ent))
        mae = max(mae, h[k] - ent)
    return dict(pnl=ent - c[exit_bar - 1] - slip, why='EOD', k=exit_bar - 1, entry=ent, mae=mae)


def run(e, tp, sl, slip=2.0, **kw):
    rows = []
    for d, ce, pe in EXP:
        r = trade(ce, pe, e, tp, sl, slip, **kw)
        if r: rows.append(dict(date=d, **r))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    out = []
    for e, tp, sl in itertools.product((10, 15, 30, 45, 60), (12, 15, 20), (20, 25, 30, 40, 60)):
        r = run(e, tp, sl)
        out.append(dict(e=e, tp=tp, sl=sl, n=len(r), win=(r.pnl > 0).mean(), exp=r.pnl.mean(), tot=r.pnl.sum(),
                        ge10=(r.pnl >= 10).mean(), worst=r.pnl.min(), sl_hits=(r.why == 'SL').sum()))
    df = pd.DataFrame(out).round(2)
    print(df.to_string())
    print(df.exp.describe())
    # pick a central candidate and show trades
    r = run(30, 15, 30)
    print(r.round(1).to_string())
    print('sum', r.pnl.sum(), 'mean', r.pnl.mean(), 'maxDD',
          (r.pnl.cumsum().cummax() - r.pnl.cumsum()).max())
