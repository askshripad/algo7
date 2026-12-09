import numpy as np, pandas as pd
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 50)
df = pd.read_pickle(r'd:\practice\python\algo7\output\vr_dataset.pkl')
dates = sorted(df.date.unique()); cut = dates[int(len(dates) * 0.55)]
df['set'] = np.where(df.date < cut, 'train', 'test')
print('days', len(dates), 'cut', cut, '| entries', len(df))
ACTS = ['sCE', 'bPE', 'bCE', 'sPE']


def rep(mask, label, sl=10, min_n=60):
    x = df[mask]
    out = dict(cond=label, n=len(x), days=x.date.nunique())
    for a in ACTS:
        v = x[f'{a}_{sl}']
        out[a] = round(v.mean(), 2)
        out[a + '_win'] = round((v > 0).mean(), 2)
    # train/test for the best by overall
    best = max(ACTS, key=lambda a: out[a])
    out['best'] = best
    out['tr'] = round(x[x.set == 'train'][f'{best}_{sl}'].mean(), 2)
    out['te'] = round(x[x.set == 'test'][f'{best}_{sl}'].mean(), 2)
    return out if len(x) >= min_n else None


def table(conds, sl=10):
    r = [rep(m, l, sl) for l, m in conds]
    print(pd.DataFrame([x for x in r if x]).to_string(index=False))


print('\n=== PART 1: state of VR (entry every minute 09:30-14:30; TP10 / SL10; 1pt cost) ===')
print('\n-- time of day')
table([(f'{h}:{m:02d}+', (df.t >= (h - 9) * 60 + m - 15) & (df.t < (h - 9) * 60 + m - 15 + 60)) for h, m in [(9, 30), (10, 30), (11, 30), (12, 30), (13, 30)]])
print('\n-- level of CE-PE VR volume diff (lakh)')
table([('D < -100', df.D < -100), ('-100..-25', (df.D >= -100) & (df.D < -25)), ('-25..25', (df.D >= -25) & (df.D <= 25)),
       ('25..100', (df.D > 25) & (df.D <= 100)), ('D > 100', df.D > 100), ('D > 0', df.D > 0), ('D < 0', df.D < 0)])
print('\n-- VR premium: PE price vs CE price')
table([('PE px > CE px', df.pp > df.cp), ('CE px > PE px', df.cp > df.pp)])
print('\n-- spot vs opening range')
table([('spot > OR high', df.spot > df.orh), ('spot < OR low', df.spot < df.orl), ('inside OR', (df.spot <= df.orh) & (df.spot >= df.orl))])
print('\n-- spot above OR high + D sign')
table([('>ORH & D>0', (df.spot > df.orh) & (df.D > 0)), ('>ORH & D<0', (df.spot > df.orh) & (df.D < 0)),
       ('<ORL & D>0', (df.spot < df.orl) & (df.D > 0)), ('<ORL & D<0', (df.spot < df.orl) & (df.D < 0))])
print('\n-- spot move last 10 min (pts) ')
table([('spot -10m < -25', df.sret10 < -25), ('-25..-10', (df.sret10 >= -25) & (df.sret10 < -10)), ('-10..10', df.sret10.abs() <= 10),
       ('10..25', (df.sret10 > 10) & (df.sret10 <= 25)), ('> 25', df.sret10 > 25)])

print('\n=== PART 2: rate of change of D (CE-PE VR volume diff, lakh) ===')
for col in ('dD3', 'dD5', 'dD10'):
    for flt, tag in ((df.same5 | True, 'any strikes'), (df.same5 if col != 'dD10' else df.same10, 'same VR strikes')):
        print(f'\n-- {col} ({tag})')
        conds = []
        for th in (10, 25, 50, 100, 200):
            conds.append((f'{col} >= +{th}', flt & (df[col] >= th)))
        for th in (10, 25, 50, 100, 200):
            conds.append((f'{col} <= -{th}', flt & (df[col] <= -th)))
        table(conds)
