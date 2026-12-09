import numpy as np, pandas as pd, itertools
import strat_idx as S
from strat_short_strangle import combo

pd.set_option('display.width', 220)


def run(e, tp, sl, dtes=(0, 1), slip=2.0, exit_bar=355, legs_sl=None):
    rows = []
    for d in S.dates:
        p = combo(S.days[d])
        if not p: continue
        ce, pe = p
        if ce['dte'] not in dtes: continue
        o = ce['o'] + pe['o']; h = ce['h'] + pe['h']; l = ce['l'] + pe['l']; c = ce['c'] + pe['c']
        ent = o[e]
        res = None
        for k in range(e, exit_bar):
            if h[k] >= ent + sl:
                res = (-sl, 'SL', k); break
            if tp and l[k] <= ent - tp:
                res = (tp, 'TP', k); break
        if res is None:
            res = (ent - c[exit_bar - 1], 'EOD', exit_bar - 1)
        rows.append(dict(date=d, dte=ce['dte'], prem=ent, pnl=res[0] - slip, reason=res[1], xbar=res[2]))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    out = []
    for dt in ((0,), (1,), (0, 1)):
        for e, tp, sl in itertools.product((5, 15, 45, 90), (0, 10, 15, 20), (15, 20, 30, 40, 1000)):
            r = run(e, tp, sl, dtes=dt)
            q = len(r) // 2
            out.append(dict(dte=dt, e=e, tp=tp, sl=sl, n=len(r), win=(r.pnl > 0).mean(), exp=r.pnl.mean(), tot=r.pnl.sum(),
                            h1=r.pnl[:q].mean(), h2=r.pnl[q:].mean(), worst=r.pnl.min(), ge10=(r.pnl >= 10).mean()))
    df = pd.DataFrame(out).round(2)
    print(df[df.dte == (0, 1)].to_string())
    print(df[(df.h1 > 0) & (df.h2 > 0) & (df.dte != (0, 1))].sort_values('exp', ascending=False).head(25).to_string())
