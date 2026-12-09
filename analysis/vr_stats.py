"""Pure statistics: does the rate of change of VR (CE-PE) volume diff say anything about the NEXT 5/10/15 minutes?"""
import numpy as np, pandas as pd
from scipy import stats
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 50)
df = pd.read_pickle(r'd:\practice\python\algo7\output\vr_dataset.pkl')
dates = sorted(df.date.unique()); cut = dates[int(len(dates) * 0.55)]
df['set'] = np.where(df.date < cut, 'train', 'test')

print('Spearman corr (all entries) of signal vs forward move   [fs=spot pts, fCE/fPE = VR leg premium pts]')
rows = []
for sig in ('D', 'dD3', 'dD5', 'dD10'):
    for tgt in ('fs10', 'fCE10', 'fPE10', 'fs5', 'fs15'):
        x = df[[sig, tgt, 'date', 'set']].dropna()
        # day-level correlations so autocorrelated minutes do not inflate significance
        dc = x.groupby('date').apply(lambda g: stats.spearmanr(g[sig], g[tgt])[0] if g[sig].nunique() > 3 else np.nan, include_groups=False).dropna()
        t = stats.ttest_1samp(dc, 0)
        rows.append(dict(signal=sig, target=tgt, pooled=round(stats.spearmanr(x[sig], x[tgt])[0], 3),
                         mean_day_corr=round(dc.mean(), 3), t_stat=round(t.statistic, 2), days=len(dc),
                         pos_days=round((dc > 0).mean(), 2),
                         train=round(stats.spearmanr(x[x.set == 'train'][sig], x[x.set == 'train'][tgt])[0], 3),
                         test=round(stats.spearmanr(x[x.set == 'test'][sig], x[x.set == 'test'][tgt])[0], 3)))
print(pd.DataFrame(rows).to_string(index=False))

print('\nForward 10-min moves after a SPIKE in dD5 (same strikes), by direction (mean over entries; per-day mean t-test)')
def spike(mask, label):
    x = df[mask]
    out = dict(cond=label, n=len(x), days=x.date.nunique())
    for t in ('fs10', 'fCE10', 'fPE10'):
        dm = x.groupby('date')[t].mean().dropna()
        out[t] = round(x[t].mean(), 2)
        out[t + '_t'] = round(stats.ttest_1samp(dm, 0).statistic, 2) if len(dm) > 2 else np.nan
    out['P(spot dn)'] = round((x.fs10 < 0).mean(), 2)
    return out
base = dict(cond='ALL ENTRIES', n=len(df), days=df.date.nunique(), fs10=round(df.fs10.mean(), 2), fCE10=round(df.fCE10.mean(), 2),
            fPE10=round(df.fPE10.mean(), 2), **{'P(spot dn)': round((df.fs10 < 0).mean(), 2)})
res = [base]
for th in (25, 50, 100, 200):
    res.append(spike(df.same5 & (df.dD5 >= th), f'dD5 >= +{th}'))
for th in (25, 50, 100, 200):
    res.append(spike(df.same5 & (df.dD5 <= -th), f'dD5 <= -{th}'))
print(pd.DataFrame(res).to_string(index=False))
