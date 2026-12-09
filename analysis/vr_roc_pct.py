import numpy as np, pandas as pd
pd.set_option('display.width', 250)
df = pd.read_pickle(r'd:\practice\python\algo7\output\vr_dataset.pkl')
dates = sorted(df.date.unique()); cut = dates[int(len(dates) * 0.55)]
df['set'] = np.where(df.date < cut, 'train', 'test')
df['D5'] = df.D - df.dD5
df['pct5'] = df.dD5 / df.D5.abs().clip(lower=1)
ACTS = ['sCE', 'bPE', 'bCE', 'sPE']


def rep(mask, label, sl):
    x = df[mask]
    if len(x) < 30: return None
    o = dict(cond=label, n=len(x), days=x.date.nunique())
    for a in ACTS:
        o[a] = round(x[f'{a}_{sl}'].mean(), 2); o[a + '_w'] = round((x[f'{a}_{sl}'] > 0).mean(), 2)
    b = max(ACTS, key=lambda a: o[a]); o['best'] = b
    o['tr'] = round(x[x.set == 'train'][f'{b}_{sl}'].mean(), 2); o['te'] = round(x[x.set == 'test'][f'{b}_{sl}'].mean(), 2)
    return o


print('Percentage rate of change of the CE-PE VR diff over 5 min, like "132 -> 216" (= +64%), TP10 SL10, early session 09:30-10:30 and all day')
res = []
for win, wm in (('09:30-10:30', df.t <= 75), ('all day', df.t >= 0)):
    for lo in (0.3, 0.5, 1.0):
        res.append(rep(wm & df.same5 & (df.D5 > 10) & (df.D > 0) & (df.pct5 >= lo), f'{win}: D>0 rising >= +{int(lo*100)}%', 10))
        res.append(rep(wm & df.same5 & (df.D5 > 10) & (df.D > 0) & (df.pct5 <= -lo + 0.0) & False, 'x', 10))
    for lo in (0.3, 0.5):
        res.append(rep(wm & df.same5 & (df.D5 < -10) & (df.D < 0) & (df.pct5 <= -lo), f'{win}: D>0 falling <= -{int(lo*100)}%', 10))
        res.append(rep(wm & df.same5 & (df.D5 < -10) & (df.D < 0) & (df.pct5 >= lo), f'{win}: D<0 growing more negative >= +{int(lo*100)}%', 10)) if False else None
    res.append(rep(wm & df.same5 & (df.D5 > 10) & (df.D > df.D5 + 60), f'{win}: jump >= +60 lakh from positive base', 10))
    res.append(rep(wm & df.same5 & (df.D5 > 10) & (df.D > df.D5 + 60), f'{win}: jump >= +60 lakh (SL15)', 15))
print(pd.DataFrame([r for r in res if r]).to_string(index=False))
