import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

df = pd.read_pickle(r'd:\practice\python\algo7\output\features.pkl')
df['sgn'] = (df.side == 'CE').astype(int)
df['dte_c'] = df.dte.clip(upper=7)
feats = ['e', 'prem', 'prem0', 'r5', 'r15', 'r30', 'fromlow', 'fromhigh', 'rng', 'vs_open', 'ir5', 'ir15', 'ir30',
         'ivwap', 'ifromhi', 'ifromlo', 'iopen', 'volr', 'otm', 'sgn', 'dte_c']
dates = sorted(df.date.unique())
nf = 5
edges = np.linspace(len(dates) * 0.4, len(dates), nf + 1).astype(int)
for tgt in ('L10', 'S10'):
    out = []
    for k in range(nf):
        tr = df[df.date.isin(dates[:edges[k]])]
        te = df[df.date.isin(dates[edges[k]:edges[k + 1]])]
        m = HistGradientBoostingRegressor(max_depth=3, max_iter=80, learning_rate=0.05, min_samples_leaf=300)
        m.fit(tr[feats], tr[tgt])
        p = m.predict(te[feats])
        te = te.assign(p=p)
        top = te[te.p >= te.p.quantile(0.9)]
        out.append(dict(fold=k, n=len(te), corr=np.corrcoef(p, te[tgt])[0, 1], all=te[tgt].mean(), top10=top[tgt].mean(),
                        top_win=(top[tgt] > 0).mean(), top_days=top.date.nunique()))
    print(tgt); print(pd.DataFrame(out).round(3))
