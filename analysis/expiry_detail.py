import numpy as np, pandas as pd
import strat_idx as S
from strat_short_strangle import combo

pd.set_option('display.width', 250)
rows = []
for d in S.dates:
    p = combo(S.days[d])
    if not p: continue
    ce, pe = p
    if ce['dte'] != 0: continue
    c = ce['c'] + pe['c']; h = ce['h'] + pe['h']; l = ce['l'] + pe['l']; o = ce['o'] + pe['o']
    for e in (15, 45):
        ent = o[e]
        rows.append(dict(date=d, e=e, ce=ce['strike'], pe=pe['strike'], spot=round(ce['io'][e], 0),
                         ce_dist=round(ce['strike'] - ce['io'][e]), pe_dist=round(pe['strike'] - pe['io'][e]),
                         entry=round(ent, 1), max_adverse=round(h[e:355].max() - ent, 1), min=round(l[e:355].min() - ent, 1),
                         exit_eod=round(c[354] - ent, 1),
                         first_tp15=int(np.argmax(l[e:355] <= ent - 15)) if (l[e:355] <= ent - 15).any() else -1,
                         idx_range=round(ce['ih'][e:].max() - ce['il'][e:].min())))
print(pd.DataFrame(rows).to_string())
