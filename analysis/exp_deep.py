import numpy as np, pandas as pd, itertools
from vr_lib import DAYS, build_day, rich, sim_leg
import exp_live_test as L
from common import load, legs, sim
pd.set_option('display.width', 250)
rng = np.random.default_rng(7)

LOT = 75
# ---------------- dataset A: strangle_data.db (1-min bars, Nov25-Mar26 + Oct26)  ----------------
o, i = load()
A = []
for lg in legs(o, i):
    if lg['dte'] != 0: continue
    e = 45
    prem = lg['o'][e]
    if not (15 <= prem <= 60): continue
    r = sim(lg, e, -1, 12, 25, slip=1.0, last=355)
    mae_full = lg['h'][e:355].max() - prem
    A.append(dict(src='A', date=lg['date'], side=lg['side'], prem=prem, pnl=r[0], why=r[2], mae_full=mae_full))
A = pd.DataFrame(A)
# ---------------- dataset B: live DB (30s snapshots, full chain, Mar-Jul 2026) ----------------
B = L.run(45, 12, 25, 30)
B['src'] = 'B'
mf = []
for _, r in B.iterrows():
    day = L.D[r.date]; j = day['cols'][(r.strike, r.side)]
    i0 = int(np.searchsorted(day['sec'], 45 * 60)) + 1
    mf.append(day['pxa'][i0:, j].max() - day['pxa'][i0, j])
B['mae_full'] = mf
P = pd.concat([A, B], ignore_index=True)


def ci(df, col='pnl', n=4000):
    days = df.date.unique()
    g = {d: df[df.date == d][col].values for d in days}
    means = []
    for _ in range(n):
        s = np.concatenate([g[d] for d in rng.choice(days, len(days))])
        means.append(s.mean())
    return np.percentile(means, [2.5, 50, 97.5]), (np.array(means) > 0).mean()


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


print('=== A. BASE RULE on two independent datasets (sell OTM leg 10:00, premium 15-60, TP 12, SL 25, 1pt cost) ===')
for name, d in (('A  strangle_data (1-min)', A), ('B  live snapshots (30s)', B), ('A+B pooled', P)):
    k = int((d.pnl > 0).sum()); lo, hi = wilson(k, len(d))
    (c_lo, c_md, c_hi), pp = ci(d)
    print(f'{name:26s} legs={len(d):3d} days={d.date.nunique():2d} win={k/len(d):.2f} (95% CI {lo:.2f}-{hi:.2f}) '
          f'avg={d.pnl.mean():+.2f} pts  boot 95% CI [{c_lo:+.1f}, {c_hi:+.1f}]  P(avg>0)={pp:.2f}  SLs={int((d.why=="SL").sum())}')

print('\n=== per-DAY P&L if BOTH legs sold (sum of the two legs, points) ===')
pdays = P.groupby(['src', 'date']).pnl.sum()
print(pdays.describe().round(2).to_string())
print('losing days:', int((pdays < 0).sum()), 'of', len(pdays), '| worst day', pdays.min(), '| best', pdays.max())
eq = pdays.sort_index(level='date').cumsum()
print('max drawdown (pts):', round((eq.cummax() - eq).max(), 1))

print('\n=== B. TAIL: how far did the sold leg rise AFTER entry (max to EOD, if no stop) ===')
q = P.mae_full
print('  share of legs whose premium rose >= :', {x: round((q >= x).mean(), 2) for x in (15, 25, 40, 60, 100, 150)})
print('  max rise seen: %.0f pts | 90th pct %.0f | 95th pct %.0f' % (q.max(), q.quantile(.9), q.quantile(.95)))
big = P[P.mae_full >= 60][['src', 'date', 'side', 'prem', 'mae_full', 'pnl', 'why']]
print(big.round(1).to_string(index=False))

print('\n=== C. STRESS: worse costs and worse stop fills (set B, set A re-simulated) ===')
res = []
for slip in (1, 2, 3):
    for sl_extra in (0, 5, 10):
        pb = B.copy()
        pa = A.copy()
        for d in (pb, pa):
            d['adj'] = d.pnl - (slip - 1) - np.where(d.why == 'SL', sl_extra, 0)
        a = pd.concat([pa, pb])
        res.append(dict(cost_pts=slip, stop_slip_pts=sl_extra, avg=round(a.adj.mean(), 2), win=round((a.adj > 0).mean(), 2),
                        avg_B_only=round(pb.adj.mean(), 2)))
print(pd.DataFrame(res).to_string(index=False))

print('\n=== D. CONTROL: same rule on NON-expiry days (set B chains, days to expiry) ===')
codes = L.codes; last_day = L.last_day
ctrl = []
for dte_label, days in (('expiry day', L.EXP),):
    pass
def dte_of(d):
    code = codes[d]; ex = last_day[code]
    return int((pd.Timestamp(ex) - pd.Timestamp(d)).days)
alld = [d for d in sorted(DAYS) if rich(DAYS[d])]
for d in alld:
    day = build_day(d, DAYS[d]) if d not in L.D else L.D[d]
    sec = day['sec']; i0 = int(np.searchsorted(sec, 45 * 60))
    if i0 >= len(sec) - 3: continue
    for side in ('CE', 'PE'):
        c = L.pick(day, i0, side, 30)
        if not c: continue
        r = sim_leg(day, i0, c[0], side, -1, 12, 25)
        if r: ctrl.append(dict(date=d, dte=dte_of(d), side=side, pnl=r[0], why=r[1]))
ctrl = pd.DataFrame(ctrl)
ctrl['bucket'] = pd.cut(ctrl.dte, [-1, 0, 1, 3, 10], labels=['0 (expiry)', '1', '2-3', '4+'])
print(ctrl.groupby('bucket', observed=True).apply(lambda x: pd.Series(dict(legs=len(x), days=x.date.nunique(), win=(x.pnl > 0).mean(), avg=x.pnl.mean(), sl_rate=(x.why == 'SL').mean())), include_groups=False).round(2).to_string())

print('\n=== E. average premium path of sold legs after 10:00 (points vs entry; sets A and B) ===')
paths = []
for _, r in B.iterrows():
    day = L.D[r.date]; j = day['cols'][(r.strike, r.side)]; sec = day['sec']
    i0 = int(np.searchsorted(sec, 45 * 60)) + 1
    row = {}
    for m in (15, 30, 60, 120, 180, 240, 300):
        k = int(np.searchsorted(sec, sec[i0] + m * 60))
        row[m] = day['pxa'][min(k, len(sec) - 1), j] - day['pxa'][i0, j]
    paths.append(row)
pp = pd.DataFrame(paths)
print('minutes after entry ->', pp.mean().round(1).to_dict())
print('median              ->', pp.median().round(1).to_dict())
P.to_csv(r'd:\practice\python\algo7\output\expiry_theta_pooled.csv', index=False)
