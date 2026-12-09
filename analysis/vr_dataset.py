import numpy as np, pandas as pd
from vr_lib import load_days, sim_leg, LAKH

days = load_days()
print('rich days', len(days), days[0]['date'], days[-1]['date'])
ACTS = {'sCE': ('CE', -1), 'bCE': ('CE', 1), 'sPE': ('PE', -1), 'bPE': ('PE', 1)}
rows = []
for day in days:
    sec = day['sec']; n = len(sec)
    # entries: snapshot nearest each full minute from 09:30 to 14:30
    marks = np.arange(15 * 60, (14 * 3600 + 30 * 60 - (9 * 3600 + 15 * 60)) + 1, 60)
    idxs = sorted({int(np.searchsorted(sec, m)) for m in marks if np.searchsorted(sec, m) < n - 3})

    def back(i, s):
        return max(int(np.searchsorted(sec, sec[i] - s, 'right') - 1), 0)
    for i in idxs:
        ces, pes = day['ces'][i], day['pes'][i]
        if not (np.isfinite(ces) and np.isfinite(pes)): continue
        j3, j5, j10 = back(i, 180), back(i, 300), back(i, 600)
        cp = day['pxa'][i, day['cols'].get((ces, 'CE'), 0)] if (ces, 'CE') in day['cols'] else np.nan
        pp = day['pxa'][i, day['cols'].get((pes, 'PE'), 0)] if (pes, 'PE') in day['cols'] else np.nan
        f = dict(date=day['date'], i=i, t=sec[i] / 60, ces=ces, pes=pes, spot=day['spot'][i], D=day['D'][i],
                 cev=day['cev'][i] / LAKH, pev=day['pev'][i] / LAKH,
                 dD3=day['D'][i] - day['D'][j3], dD5=day['D'][i] - day['D'][j5], dD10=day['D'][i] - day['D'][j10],
                 same5=bool(day['ces'][j5] == ces and day['pes'][j5] == pes),
                 same10=bool(day['ces'][j10] == ces and day['pes'][j10] == pes),
                 dCE5=(day['cev'][i] - day['cev'][j5]) / LAKH, dPE5=(day['pev'][i] - day['pev'][j5]) / LAKH,
                 sret5=day['spot'][i] - day['spot'][j5], sret10=day['spot'][i] - day['spot'][j10],
                 sret_open=day['spot'][i] - day['spot'][0],
                 orh=day['orh'][i], orl=day['orl'][i], cp=cp, pp=pp)
        for h in (5, 10, 15):
            jf = int(np.searchsorted(sec, sec[i] + 60 * h))
            if jf < n:
                f[f'fs{h}'] = day['spot'][jf] - day['spot'][i + 1]
                for side, k in (('CE', ces), ('PE', pes)):
                    ps = day['pxa'][:, day['cols'][(k, side)]] if (k, side) in day['cols'] else None
                    f[f'f{side}{h}'] = (ps[jf] - ps[i + 1]) if ps is not None else np.nan
            else:
                f[f'fs{h}'] = f[f'fCE{h}'] = f[f'fPE{h}'] = np.nan
        for a, (side, dr) in ACTS.items():
            strike = ces if side == 'CE' else pes
            for sl in (10, 15):
                r = sim_leg(day, i, strike, side, dr, 10, sl)
                f[f'{a}_{sl}'] = np.nan if r is None else r[0]
                if sl == 10:
                    f[f'{a}_why'] = None if r is None else r[1]
        rows.append(f)
df = pd.DataFrame(rows)
df.to_pickle(r'd:\practice\python\algo7\output\vr_dataset.pkl')
print(df.shape)
print(df[[c for c in df.columns if c.endswith('_10') or c.endswith('_15')]].mean().round(2))
