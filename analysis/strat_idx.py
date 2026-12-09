"""Index-signal -> option-leg trade. One trade per day per signal, TP/SL in option points."""
import numpy as np, pandas as pd, itertools
from common import load, legs, sim

pd.set_option('display.width', 220)
o, i = load()
LG = list(legs(o, i))
# one CE + one PE per day: the highest-premium (closest to ATM) leg of the nearest expiry
byday = {}
for L in LG:
    byday.setdefault(L['date'], {}).setdefault(L['side'], []).append(L)
days = {}
for d, sd in byday.items():
    ent = {}
    for s, ls in sd.items():
        mn = min(x['dte'] for x in ls)
        ls = [x for x in ls if x['dte'] == mn]
        ent[s] = max(ls, key=lambda x: x['o'][0])
    if 'CE' in ent and 'PE' in ent:
        days[d] = ent
dates = sorted(days)
print('days with both legs', len(dates))


def idx_signals(L, orb=30, mode='orb', vw=True):
    """yield first signal (bar e (entry open), idxdir +1/-1)"""
    ic, ih, il = L['ic'], L['ih'], L['il']
    hi = ih[:orb].max(); lo = il[:orb].min()
    vwap = np.cumsum(ic) / np.arange(1, len(ic) + 1)
    for s in range(orb, 330):
        if ic[s] > hi and (not vw or ic[s] > vwap[s]):
            return s + 1, 1
        if ic[s] < lo and (not vw or ic[s] < vwap[s]):
            return s + 1, -1
    return None


def run(orb, vw, tp, sl, act, slip=1.0, tmax=330):
    rows = []
    for d in dates:
        ent = days[d]
        sig = idx_signals(ent['CE'], orb, vw=vw)
        if not sig: continue
        e, dr = sig
        if e >= tmax: continue
        # act: 'buy' => buy CE on up / PE on down ; 'sell' => sell PE on up / CE on down
        if act == 'buy':
            L = ent['CE'] if dr > 0 else ent['PE']; dd = 1
        else:
            L = ent['PE'] if dr > 0 else ent['CE']; dd = -1
        r = sim(L, e, dd, tp, sl, slip=slip)
        rows.append(dict(date=d, pnl=r[0], reason=r[2], dte=L['dte'], dr=dr))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    res = []
    for orb, vw, act, sl in itertools.product((15, 30, 60), (True, False), ('buy', 'sell'), (6, 10, 15, 25)):
        r = run(orb, vw, 10, sl, act)
        half = len(r) // 2
        res.append(dict(orb=orb, vw=vw, act=act, sl=sl, n=len(r), win=(r.pnl > 0).mean(), tp=(r.reason == 'TP').mean(),
                        exp=r.pnl.mean(), tot=r.pnl.sum(), h1=r.pnl[:half].mean(), h2=r.pnl[half:].mean()))
    print(pd.DataFrame(res).round(2).to_string())
