import numpy as np
from vr_lib import load_days, sim_leg
days = load_days()
day = days[10]
sec = day['sec']
for hh, mm in [(10, 15), (11, 15)]:
    t = (hh - 9) * 3600 + (mm - 15) * 60
    i = int(np.searchsorted(sec, t))
    print(hh, mm, t, i, day['ts'][i], day['ces'][i], day['pes'][i], sim_leg(day, i, day['ces'][i], 'CE', -1, 10, 15))
