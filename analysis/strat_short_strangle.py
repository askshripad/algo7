import numpy as np, pandas as pd, itertools
import strat_idx as S

pd.set_option('display.width', 220)


def combo(ent):
    ce, pe = ent['CE'], ent['PE']
    if ce['dte'] != pe['dte']: return None
    return ce, pe


def run(e, tp, sl, slip=2.0, exit_bar=355):
    rows = []
    for d in S.dates:
        p = combo(S.days[d])
        if not p: continue
        ce, pe = p
        o = ce['o'] + pe['o']; h = ce['h'] + pe['h']; l = ce['l'] + pe['l']; c = ce['c'] + pe['c']
        ent = o[e]
        res = None
        for k in range(e, exit_bar):
            # approx: combined high/low = sum of highs/lows (conservative for the SL side)
            if h[k] >= ent + sl:
                res = (-sl, 'SL'); break
            if tp and l[k] <= ent - tp:
                res = (tp, 'TP'); break
        if res is None:
            res = (ent - c[exit_bar - 1], 'EOD')
        rows.append(dict(date=d, dte=ce['dte'], prem=ent, pnl=res[0] - slip, reason=res[1]))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    out = []
    for e, tp, sl in itertools.product((5, 15, 45), (0, 10, 20, 30), (15, 25, 40, 1000)):
        r = run(e, tp, sl)
        half = len(r) // 2
        out.append(dict(e=e, tp=tp, sl=sl, n=len(r), win=(r.pnl > 0).mean(), exp=r.pnl.mean(), tot=r.pnl.sum(),
                        h1=r.pnl[:half].mean(), h2=r.pnl[half:].mean(), worst=r.pnl.min(),
                        ge10=(r.pnl >= 10).mean()))
    print(pd.DataFrame(out).round(2).to_string())
    r = run(15, 0, 1000)
    print(r.groupby('dte').pnl.agg(['size', 'mean']).head(8))
    r['m'] = r.date.str[:7]
    print(r.groupby('m').pnl.agg(['size', 'mean', 'sum']))
