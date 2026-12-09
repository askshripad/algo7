"""Independent test of expiry-day OTM selling on the live snapshot DB (full chains, Mar-Jul 2026)."""
import numpy as np, pandas as pd, itertools
from vr_lib import DAYS, build_day, rich, sim_leg
pd.set_option('display.width', 250)

codes = {d: rec['exp'].replace('NSE:NIFTY', '') for d, rec in DAYS.items()}
last_day = {}
for d in sorted(codes): last_day[codes[d]] = d
EXP = [d for d in sorted(DAYS) if last_day[codes[d]] == d and rich(DAYS[d])]
print('rich expiry days', len(EXP), EXP)
D = {d: build_day(d, DAYS[d]) for d in EXP}


def pick(day, i, side, target, lo=15, hi=60):
    """OTM leg whose premium (known at snapshot i) is closest to `target`, within [lo,hi]."""
    spot = day['spot'][i]
    best = None
    for (k, s), j in day['cols'].items():
        if s != side: continue
        if side == 'CE' and k <= spot: continue
        if side == 'PE' and k >= spot: continue
        p = day['pxa'][i, j]
        if not np.isfinite(p) or not (lo <= p <= hi): continue
        if best is None or abs(p - target) < abs(best[1] - target):
            best = (k, p)
    return best


def run(entry_min, tp, sl, target=30, slip=1.0, lo=15, hi=60):
    rows = []
    for d in EXP:
        day = D[d]; sec = day['sec']
        i = int(np.searchsorted(sec, entry_min * 60))
        if i >= len(sec) - 3: continue
        for side in ('CE', 'PE'):
            c = pick(day, i, side, target, lo, hi)
            if not c: continue
            r = sim_leg(day, i, c[0], side, -1, tp, sl, slip=slip)
            if r: rows.append(dict(date=d, side=side, strike=c[0], prem=c[1], pnl=r[0], why=r[1],
                                   exit_min=round(sec[r[2]] / 60), mae=np.nan))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    out = []
    for em, tp, sl, tg in itertools.product((30, 45, 60, 75), (10, 12, 15), (15, 20, 25, 30, 40), (20, 30, 40)):
        r = run(em, tp, sl, tg)
        if len(r) == 0: continue
        out.append(dict(entry=f'{9 + (15 + em) // 60}:{(15 + em) % 60:02d}', tp=tp, sl=sl, tgt_prem=tg, n=len(r), days=r.date.nunique(),
                        win=(r.pnl > 0).mean(), exp=r.pnl.mean(), tot=r.pnl.sum(), worst=r.pnl.min()))
    o = pd.DataFrame(out).round(2)
    print(o[(o.tp == 12) & (o.sl == 25)].to_string(index=False))
    print('\nAcross ALL', len(o), 'configs: share with exp>0 =', round((o.exp > 0).mean(), 2), ' median exp =', round(o.exp.median(), 2),
          ' median win =', round(o.win.median(), 2))
    print(o.groupby('entry').exp.agg(['mean', 'min', 'max']).round(2))
    print(o.groupby('sl').exp.agg(['mean', 'min', 'max']).round(2))
    print(o.groupby('tp').exp.agg(['mean', 'min', 'max']).round(2))
    print(o.groupby('tgt_prem').exp.agg(['mean', 'min', 'max']).round(2))
    r = run(45, 12, 25)
    print(r.round(1).to_string(index=False))
