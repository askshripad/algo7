import numpy as np, pandas as pd
pd.set_option('display.width', 200)
df = pd.read_pickle(r'd:\practice\python\algo7\output\features.pkl')
dates = sorted(df.date.unique())
cut = dates[int(len(dates) * 0.55)]
df['set'] = np.where(df.date < cut, 'train', 'test')
print('cut', cut)
df['hr'] = (df.e // 30)  # 30-min buckets
df['near'] = df.dte <= 1


def tab(col, bins=None, q=None):
    x = df.copy()
    x['b'] = pd.qcut(x[col], q, duplicates='drop') if q else pd.cut(x[col], bins)
    g = x.groupby(['b', 'set'], observed=True).agg(n=('L10', 'size'), L=('L10', 'mean'), S=('S10', 'mean'),
                                                  Lwin=('L10', lambda s: (s > 0).mean()),
                                                  Swin=('S10', lambda s: (s > 0).mean()))
    print('\n==', col)
    print(g.round(2).unstack('set').to_string())


for col in ['r5', 'r15', 'r30', 'fromlow', 'fromhigh', 'ir15', 'ir30', 'ivwap', 'iopen', 'volr', 'otm', 'prem']:
    tab(col, q=6)
tab('e', bins=[0, 45, 75, 105, 135, 165, 195, 225, 255, 285, 340])
print(df.groupby(['dte']).agg(n=('L10', 'size'), L=('L10', 'mean'), S=('S10', 'mean')).head(10))
print(df.groupby(['side', 'set']).agg(n=('L10', 'size'), L=('L10', 'mean'), S=('S10', 'mean')))
