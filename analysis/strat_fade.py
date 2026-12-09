import numpy as np, pandas as pd, itertools
import strat_idx as S
from common import sim

pd.set_option('display.width', 220)


def run(orb, tp, sl, act, slip=1.0, vw=False):
    rows = []
    for d in S.dates:
        ent = S.days[d]
        sig = S.idx_signals(ent['CE'], orb, vw=vw)
        if not sig: continue
        e, dr = sig
        if act == 'fadebuy':      # up-break -> buy PE ; down-break -> buy CE
            L = ent['PE'] if dr > 0 else ent['CE']; dd = 1
        elif act == 'fadesell':   # up-break -> sell CE ; down-break -> sell PE
            L = ent['CE'] if dr > 0 else ent['PE']; dd = -1
        r = sim(L, e, dd, tp, sl, slip=slip)
        rows.append(dict(date=d, pnl=r[0], reason=r[2], dte=L['dte'], dr=dr, e=e))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    res = []
    for orb, act, sl in itertools.product((15, 30, 60), ('fadebuy', 'fadesell'), (6, 10, 15, 25)):
        r = run(orb, 10, sl, act)
        half = len(r) // 2
        res.append(dict(orb=orb, act=act, sl=sl, n=len(r), win=(r.pnl > 0).mean(), tp=(r.reason == 'TP').mean(),
                        exp=r.pnl.mean(), tot=r.pnl.sum(), h1=r.pnl[:half].mean(), h2=r.pnl[half:].mean()))
    print(pd.DataFrame(res).round(2).to_string())
