import pickle, re
import numpy as np, pandas as pd
from vr_lib import DAYS, rich
pd.set_option('display.width', 220)
# expiry code of the dominant contract per day; expiry day = last day that contract is dominant
codes = {d: rec['exp'].replace('NSE:NIFTY', '') for d, rec in DAYS.items()}
last_day = {}
for d in sorted(codes):
    last_day[codes[d]] = d
rows = []
for d in sorted(DAYS):
    rec = DAYS[d]
    code = codes[d]
    rows.append(dict(date=d, dow=pd.Timestamp(d).day_name()[:3], code=code, is_expiry_day=(last_day[code] == d),
                     rich=rich(rec), snaps=len(rec['vr']), strikes=rec['px'].shape[1] // 2))
t = pd.DataFrame(rows)
e = t[t.is_expiry_day]
print(e.to_string(index=False))
print('expiry days:', len(e), ' rich:', int(e.rich.sum()))
