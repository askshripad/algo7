"""Defined-risk version: sell the OTM leg and buy a wing further OTM (credit spread), live-snapshot expiry days."""
import numpy as np, pandas as pd, itertools
import exp_live_test as L
from vr_lib import DAYS
pd.set_option('display.width', 250)
LAST = (15 * 3600 + 10 * 60) - (9 * 3600 + 15 * 60)


def spread(day, i, k, side, wing, tp, sl, slip):
    kw = k + wing if side == 'CE' else k - wing
    js, jw = day['cols'].get((k, side)), day['cols'].get((kw, side))
    if js is None or jw is None: return None
    sec = day['sec']
    ps, pw = day['pxa'][:, js], day['pxa'][:, jw]
    net = ps - pw
    e = i + 1
    ent = net[e]
    if not np.isfinite(ent) or ent <= tp + 2: return None
    for t in range(e + 1, len(sec)):
        if sec[t] >= LAST: return ent - net[t] - slip, 'EOD', ent
        if net[t] >= ent + sl: return -sl - slip, 'SL', ent
        if net[t] <= ent - tp: return tp - slip, 'TP', ent
    return ent - net[-1] - slip, 'EOD', ent


out = []
for wing, tp, sl, tgt in itertools.product((50, 100, 150), (8, 10, 12), (15, 20, 30, 1000), (30, 40)):
    rows = []
    for d in L.EXP:
        day = L.D[d]; sec = day['sec']
        i = int(np.searchsorted(sec, 45 * 60))
        for side in ('CE', 'PE'):
            c = L.pick(day, i, side, tgt)
            if not c: continue
            r = spread(day, i, c[0], side, wing, tp, sl, 2.0)
            if r: rows.append(dict(date=d, side=side, pnl=r[0], why=r[1], credit=r[2]))
    if not rows: continue
    r = pd.DataFrame(rows)
    out.append(dict(wing=wing, tp=tp, sl=sl, tgt_prem=tgt, n=len(r), win=r.pnl.gt(0).mean(), exp=r.pnl.mean(), worst=r.pnl.min(), credit=r.credit.mean(), sl_hits=(r.why == 'SL').sum()))
o = pd.DataFrame(out).round(2)
print(o[o.tgt_prem == 30].to_string(index=False))
print('configs with exp>0:', round((o.exp > 0).mean(), 2), ' median exp:', round(o.exp.median(), 2))
