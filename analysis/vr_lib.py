import pickle
import numpy as np, pandas as pd

DAYS = pickle.load(open(r'd:\practice\python\algo7\output\vr_days.pkl', 'rb'))
LAKH = 1e5


def build_day(d, rec):
    vr, px = rec['vr'], rec['px']
    ts = vr.index
    sec = (ts.hour * 3600 + ts.minute * 60 + ts.second).values - (9 * 3600 + 15 * 60)
    out = dict(date=d, ts=ts, sec=sec, spot=vr.spot_price.values.astype(float),
               ces=vr.vr_ce_strike.values.astype(float), pes=vr.vr_pe_strike.values.astype(float),
               cev=vr.vr_ce_volume.values.astype(float), pev=vr.vr_pe_volume.values.astype(float),
               orh=vr.or_high.values.astype(float), orl=vr.or_low.values.astype(float), px=px.reindex(ts).ffill())
    out['D'] = (out['cev'] - out['pev']) / LAKH
    cols = {c: i for i, c in enumerate(px.columns)}
    out['cols'] = cols
    out['pxa'] = out['px'].values
    return out


def rich(rec):
    # full chain saved at (almost) every snapshot, not just the ATM+-100 pair
    return len(rec['vr']) > 400 and rec['px'].shape[1] >= 22 and float(rec['fresh'].values.mean()) > 0.5


def load_days(rich_only=True):
    res = []
    for d in sorted(DAYS):
        rec = DAYS[d]
        if rich_only and not rich(rec):
            continue
        res.append(build_day(d, rec))
    return res


def leg_series(day, strike, side):
    k = (float(strike), side)
    j = day['cols'].get(k)
    if j is None: return None
    return day['pxa'][:, j]


def sim_leg(day, i, strike, side, direction, tp, sl, slip=1.0, last_sec=(15 * 3600 + 10 * 60) - (9 * 3600 + 15 * 60)):
    """Enter at the next snapshot's LTP (i+1), direction +1 buy / -1 sell. Checked on every saved print."""
    p = leg_series(day, strike, side)
    if p is None or i + 2 >= len(p): return None
    sec = day['sec']
    e = i + 1
    if sec[e] > last_sec: return None
    ent = p[e]
    if not np.isfinite(ent) or ent <= 0: return None
    if direction < 0 and ent <= tp + 2:   # cannot fall tp points
        return None
    tpl = ent + direction * tp
    sll = ent - direction * sl
    n = len(p)
    for k in range(e + 1, n):
        v = p[k]
        if sec[k] >= last_sec:
            return direction * (v - ent) - slip, 'EOD', k
        if direction > 0:
            if v <= sll: return -sl - slip, 'SL', k
            if v >= tpl: return tp - slip, 'TP', k
        else:
            if v >= sll: return -sl - slip, 'SL', k
            if v <= tpl: return tp - slip, 'TP', k
    return direction * (p[-1] - ent) - slip, 'EOD', n - 1

