"""Treatment placement within the lithium-focused route S3 (manuscript Section 3.7, Table 6 and Figure 8).

The S4 treatment train (electrosorptive capture, adsorbent regeneration and BDD oxidation) is applied, with the
compound-specific efficiencies of the Parameters worksheet, at candidate points of S3:
  P1 process water before FCDI          P2 FCDI reject
  P3 Li2CO3 mother liquor               P4 oxalic leachate before Li2CO3 precipitation
  P5 combined Li-depleted water (all S3 water after lithium recovery; the recommended placement)
  P6 P1 + P5
A lithium balance of the route (Wienkamp et al., Metals 2026, 16, 1307) gives the lithium that passes through
treatment and the recovered lithium lost by co-removal. The four configurations S1-S4 are unchanged: this is an
analysis of where treatment could be placed in S3, not a fifth configuration.

The published Monte Carlo draws are reused unchanged; the three extra inputs below get their own Latin hypercube
(seed 20261210) so the original 20,000 runs are not altered.
Outputs: outputs/additional_analyses/treatment_placement.pkl and treatment_placement_S3.csv
Run from the repository root:  python code/additional_analyses/treatment_placement.py
"""
import os, sys
import numpy as np, pandas as pd
from scipy.stats import qmc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_loader import load_model, save, OUT
G = load_model()
Model, UNC, to_values, comp, Y0, U, BASE = G['Model'], G['UNC'], G['to_values'], G['comp'], G['Y'], G['U'], G['BASE']
N = len(U)

# Lithium balance of the lithium-focused route, g Li per t LIB (Wienkamp et al., Metals 2026, 16, 1307)
LI_PW = 660.0      # Li dissolved in wet-shredding process water (Sec. 4)
LI_BM = 1620.0     # Li in black mass after pyrolysis and sieving (Sec. 4)
OX_LEACH = 0.99    # Li leached by oxalic acid (Sec. 3.3)
CARB_PW = 0.70     # Li2CO3 precipitation yield, process-water route (Sec. 3.6)
CARB_BM = 0.80     # Li2CO3 precipitation yield, leachate route (Sec. 4, approximate)
LI_IN_LI2CO3 = 2 * 6.941 / 73.89
EXTRA = [('lambda', 'Lithium co-removal in the treatment train', 0.01, 0.05, 0.20, 'Analyst assumption'),
         ('fcdi', 'FCDI lithium yield to the LiOH channel', 0.59, 0.59, 0.77, 'Wienkamp Sec. 3.5 (59%; up to +30% with outlet recirculation)'),
         ('r', 'Process-water recycle fraction', 0.30, 0.50, 0.90, 'Analyst assumption')]
def tri(u, lo, mo, hi):
    c = (mo - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mo - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mo)))
UE = qmc.LatinHypercube(d=3, seed=20261210).random(N)
XE = np.column_stack([tri(UE[:, j], e[2], e[3], e[4]) for j, e in enumerate(EXTRA)])
XE_BASE = np.array([[e[3] for e in EXTRA]])
ROWS = range(5, 24)
POINTS = ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']
LABEL = {'P1': 'Process water before FCDI', 'P2': 'FCDI reject', 'P3': 'Li$_2$CO$_3$ mother liquor',
         'P4': 'Oxalic leachate before Li$_2$CO$_3$', 'P5': 'Combined Li-depleted water', 'P6': 'P1 + P5'}

def run(X, XEx):
    n = len(X); m = G['Model']({u['key']: X[:, j] for j, u in enumerate(UNC)})
    V = lambda c, r: np.asarray(m.V(('S3 balance', f'{c}{r}')), float) * np.ones(n)
    P = lambda r, k: np.asarray(m.V(('Parameters', f'E{5 + 14 * (r - 5) + k}')), float) * np.ones(n)
    def tr(r, x):
        c, g, d = P(r, 11), P(r, 12), P(r, 13)
        return dict(eff=x * (1 - c), ret=x * c * (1 - g), res=x * c * g * (1 - d), conv=x * c * g * d)
    lam, fy, rr = XEx[:, 0], XEx[:, 1], XEx[:, 2]
    li_lioh = LI_PW * fy; li_prod_pw = li_lioh * CARB_PW; li_ox = LI_BM * OX_LEACH; li_prod_bm = li_ox * CARB_BM
    li_rec = li_prod_pw + li_prod_bm; li2co3_pw = li_prod_pw / LI_IN_LI2CO3; li2co3_bm = li_prod_bm / LI_IN_LI2CO3
    o = {'S3 aqueous': V('AC', 24), 'S3 Li product PFAS': V('U', 24), 'Li recovered': li_rec,
         'S3 Li2CO3 PW mg/kg': V('U', 24) * 1000 / (li2co3_pw / 1000), 'Li2CO3 PW kg/t': li2co3_pw / 1000, 'Li2CO3 BM kg/t': li2co3_bm / 1000,
         'r': rr, 'S3 FCDI reject': V('T', 24), 'S3 mother liquor': V('V', 24), 'S3 oxalic leachate': V('L', 24),
         'S3 post-recovery liquor': V('R', 24), 'S3 process water': V('G', 24)}
    # side check: PFAS that would enter leachate-route Li2CO3 if the process-water-route diversion also applied there
    o['S3 BM-route Li2CO3 mg/kg if diverted'] = sum(V('L', r) * P(r, 10) for r in ROWS) * 1000 / (li2co3_bm / 1000)
    AC, AD = V('AC', 24), V('AD', 24); recirc0 = V('T', 24) + V('V', 24)
    for p in POINTS:
        aq = np.zeros(n); sol = np.zeros(n); conv = np.zeros(n); ads = np.zeros(n); inflow = np.zeros(n); upr = np.zeros(n); recirc = np.zeros(n)
        for r in ROWS:
            Gr, Tr, Vr, Ur, Wr = V('G', r), V('T', r), V('V', r), V('U', r), V('W', r)
            if p in ('P1', 'P6'):
                t = tr(r, Gr); ch, dv = P(r, 9), P(r, 10)
                S_ = t['eff'] * ch; T_ = t['eff'] - S_; U_ = S_ * dv; V_ = S_ - U_
                W_ = Wr - Tr - Vr + T_ + V_
                ads_r, conv_r, res_r, inflow_r = t['ret'], t['conv'], t['res'], Gr
                if p == 'P6':
                    t2 = tr(r, W_); aq_r = t2['eff'] + t2['res'] + res_r
                    ads_r = ads_r + t2['ret']; conv_r = conv_r + t2['conv']; inflow_r = inflow_r + W_
                    rec_r = (T_ + V_) * (1 - P(r, 11))
                else:
                    aq_r = W_ + res_r; rec_r = T_ + V_
                aq += aq_r; ads += ads_r; conv += conv_r; inflow += inflow_r; upr += U_; recirc += rec_r
            else:
                x = {'P2': Tr, 'P3': Vr, 'P4': V('L', r), 'P5': Wr}[p]; t = tr(r, x)
                aq += Wr - x + t['eff'] + t['res']; ads += t['ret']; conv += t['conv']; inflow += x; upr += Ur
                cap_on = {'P2': Tr, 'P3': Vr, 'P4': 0 * Tr, 'P5': Tr + Vr}[p]
                recirc += Tr + Vr - cap_on * P(r, 11)
        li_through = {'P1': LI_PW + 0 * lam, 'P2': LI_PW - li_lioh, 'P3': li_lioh * (1 - CARB_PW), 'P4': li_ox + 0 * lam,
                      'P5': (LI_PW - li_lioh) + li_lioh * (1 - CARB_PW) + li_ox * (1 - CARB_BM), 'P6': LI_PW + (LI_PW - li_lioh) + li_lioh * (1 - CARB_PW) + li_ox * (1 - CARB_BM)}[p]
        li_at_risk = {'P1': li_prod_pw, 'P4': li_prod_bm, 'P6': li_prod_pw}.get(p, 0 * lam)
        li_lost = lam * li_at_risk
        eta = 1 - recirc / recirc0
        o.update({f'{p} aqueous': aq, f'{p} removed': AC - aq, f'{p} reduction': 1 - aq / AC, f'{p} converted': conv,
                  f'{p} adsorbent': ads, f'{p} inflow': inflow, f'{p} Li through': li_through, f'{p} Li lost': li_lost,
                  f'{p} Li loss %': 100 * li_lost / li_rec, f'{p} Li product PFAS': upr,
                  f'{p} Li2CO3 mg/kg': upr * 1000 / (li2co3_pw * (1 - (lam if p in ('P1', 'P6') else 0)) / 1000),
                  f'{p} eta recirc': eta, f'{p} A': 1 / (1 - rr * (1 - eta))})
    o['S3 A'] = 1 / (1 - rr)
    return pd.DataFrame(o)

YT = pd.concat([run(to_values(U[i:i + 5000]), XE[i:i + 5000]) for i in range(0, N, 5000)], ignore_index=True)
OT = run(BASE, XE_BASE)
assert np.allclose(YT['S3 aqueous'], Y0['S3 aqueous'])
for s in ['S1', 'S2', 'S4']: YT[f'{s} aqueous'] = Y0[f'{s} aqueous'].values
save(dict(YT=YT, OT=OT, EXTRA=EXTRA, LABEL=LABEL, POINTS=POINTS), 'treatment_placement.pkl')
SUM = pd.DataFrame({'Base case': OT.iloc[0], 'MC median': YT[OT.columns].median(), 'MC 5th pct': YT[OT.columns].quantile(0.05),
                    'MC 95th pct': YT[OT.columns].quantile(0.95)})
for s in ['S1', 'S2', 'S4']: SUM.loc[f'{s} aqueous', ['MC median', 'MC 5th pct', 'MC 95th pct']] = YT[f'{s} aqueous'].quantile([0.5, 0.05, 0.95]).values
SUM.index.name = 'Output'; SUM.to_csv(os.path.join(OUT, 'treatment_placement_S3.csv'))
q = lambda s: f"{np.median(s):.3g} ({np.percentile(s, 5):.3g}–{np.percentile(s, 95):.3g})"
for c in OT.columns: print(f'{c:40s} base {OT[c].iloc[0]:10.4g}   MC {q(YT[c])}')
for p in POINTS:
    print(p, 'P(<S1)', (YT[f'{p} aqueous'] < YT['S1 aqueous']).mean(), 'P(<S4)', (YT[f'{p} aqueous'] < YT['S4 aqueous']).mean(),
          'P(<S2)', (YT[f'{p} aqueous'] < YT['S2 aqueous']).mean())
