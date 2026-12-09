import numpy as np, pandas as pd
from common import load, legs, sim

o, i = load()
LG = list(legs(o, i))
rows = []
for L in LG:
    c, h, l, v = L['c'], L['h'], L['l'], L['v']
    ic = L['ic']
    sgn = 1 if L['side'] == 'CE' else -1
    cummax = np.maximum.accumulate(h)
    cummin = np.minimum.accumulate(l)
    icum = np.cumsum(ic) / np.arange(1, len(ic) + 1)
    ihi = np.maximum.accumulate(L['ih'])
    ilo = np.minimum.accumulate(L['il'])
    for e in range(16, 335, 2):
        s = e - 1  # signal bar
        feat = dict(
            leg=L['leg'], date=L['date'], side=L['side'], dte=L['dte'], strike=L['strike'], e=e,
            prem=L['o'][e], prem0=L['o'][0],
            r5=c[s] - c[s - 5], r15=c[s] - c[s - 15], r30=c[s] - c[max(s - 30, 0)],
            fromlow=c[s] - cummin[s], fromhigh=cummax[s] - c[s], rng=cummax[s] - cummin[s],
            vs_open=c[s] - L['o'][0],
            ir5=(ic[s] - ic[s - 5]) * sgn, ir15=(ic[s] - ic[s - 15]) * sgn, ir30=(ic[s] - ic[max(s - 30, 0)]) * sgn,
            ivwap=(ic[s] - icum[s]) * sgn,
            ifromhi=ihi[s] - ic[s], ifromlo=ic[s] - ilo[s], iopen=(ic[s] - L['io'][0]) * sgn,
            volr=v[s] / (v[max(s - 20, 0):s].mean() + 1),
            otm=(L['strike'] - ic[s]) * sgn,
        )
        for name, d in (('L', 1), ('S', -1)):
            for sl in (6, 10):
                r = sim(L, e, d, 10, sl)
                feat[f'{name}{sl}'] = r[0]
                feat[f'{name}{sl}_bars'] = r[1] - e
        rows.append(feat)
df = pd.DataFrame(rows)
df.to_pickle(r'd:\practice\python\algo7\output\features.pkl')
print(df.shape)
print(df[['L6', 'L10', 'S6', 'S10']].mean())
