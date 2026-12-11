"""Compound-resolution test: within-class chain-length gradient of the transfer coefficients
(manuscript Section 3.9 and Figure 10c-d).

The base model applies class-level transfer coefficients to every member of a PFAS class. Here, within each class with
two or more members (bis-FASIs excluded), each coefficient is moved along its low-high range according to the
compound's perfluorinated carbon number: up with chain length for sorption/retention parameters, down for aqueous
mobility. The Monte Carlo is rerun on the same draws with the gradient value as the triangular mode, and the
per-compound aqueous shares and route totals are compared with the class-uniform model.
Outputs: outputs/additional_analyses/compound_resolution.pkl and compound_resolution.csv
Run from the repository root:  python code/additional_analyses/compound_resolution.py
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_loader import load_model, save, OUT
G = load_model()
Model, UNC, to_values, comp, cls, Y0, U = G['Model'], G['UNC'], G['to_values'], G['comp'], G['cls'], G['Y'], G['U']
N = len(U)

def tri(u, lo, mode, hi):
    if hi == lo: return np.full_like(u, lo)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))

def model_for(X):
    return Model({u['key']: X[:, j] for j, u in enumerate(UNC)})

# ---- within-class chain-length gradient --------------------------------------------------------
NCF = {'PFBA': 3, 'PFHxA': 5, 'PFHpA': 6, 'PFOA': 7, 'PFNA': 8, 'PFDA': 9, 'PFUdA': 10, 'PFDoA': 11, 'PFTrDA': 12,
       'TFMS': 1, 'PFBS': 4, 'PFHxS': 6, 'PFHpS': 7, 'PFOS': 8, 'TfNH2': 1, 'FOSA': 8, 'bis-FMeSI': 2, 'bis-FEtSI': 4, 'TFA': 1}
# +1: parameter rises with chain length (sorption / retention); -1: falls with chain length (aqueous mobility)
DIRN = {'Dry BM retention': +1, 'Wet water fraction': -1, 'Thermal parent retention': +1, 'Mineral leach': -1,
        'Oxalic leach': -1, 'Citric leach (residue)': -1, 'FCDI Li channel': -1, 'Li product diversion': +1,
        'Capture': +1, 'Regeneration': -1, 'BDD parent conversion': +1}
par = G['wbv']['Parameters']
byclass = {}
for c in comp: byclass.setdefault(cls[c], []).append(c)
grad_ov = {}
for r in range(5, par.max_row + 1):
    c, p = par.cell(r, 1).value, par.cell(r, 3).value
    if not (c and p) or p not in DIRN: continue
    members = byclass[cls[c]]
    if len(members) < 2 or cls[c] == 'Bis-FASI': continue
    if isinstance(G['cells'].get(('Parameters', f'E{r}')), str): continue
    lo, hi = float(par.cell(r, 4).value), float(par.cell(r, 6).value)
    ns = [NCF[x] for x in members]; t = (NCF[c] - min(ns)) / (max(ns) - min(ns))
    grad_ov[('Parameters', f'E{r}')] = lo + (hi - lo) * (t if DIRN[p] > 0 else 1 - t)
def comp_shares(ov):
    m = Model(ov); res = {}
    for s in ['S1', 'S2', 'S3', 'S4']:
        for i, c in enumerate(comp):
            r = 5 + i
            res[(s, c)] = float(np.asarray(m.V((f'{s} balance', f'AC{r}'))).ravel()[0]) / float(np.asarray(m.V((f'{s} balance', f'C{r}'))).ravel()[0])
        res[(s, 'TOTAL')] = float(np.asarray(m.V((f'{s} balance', 'AC24'))).ravel()[0])
    return pd.Series(res)
SH_uniform = comp_shares({}); SH_grad = comp_shares(grad_ov)
CS = pd.DataFrame({'class-uniform': SH_uniform, 'chain-length gradient': SH_grad})
# Monte Carlo with gradient applied as shift of the mode (same draws)
def run_grad(U_):
    X = to_values(U_)
    ov = {u['key']: X[:, j] for j, u in enumerate(UNC) if u['key'][0] != '__extra__'}
    for k, v in grad_ov.items():
        j = [jj for jj, u in enumerate(UNC) if u['key'] == k]
        if j: # re-sample triangular with gradient value as mode
            u = UNC[j[0]]; ov[k] = tri(U_[:, j[0]], u['lo'], v, u['hi'])
        else: ov[k] = v
    m = Model(ov); n = len(U_); o = {}
    for s in ['S1', 'S2', 'S3', 'S4']:
        o[f'{s} aqueous'] = np.asarray(m.V((f'{s} balance', 'AC24')), float) * np.ones(n)
        for i, c in enumerate(comp):
            o[f'{s} {c} share'] = np.asarray(m.V((f'{s} balance', f'AC{5+i}')), float) * np.ones(n) / (np.asarray(m.V((f'{s} balance', f'C{5+i}')), float) * np.ones(n))
    return pd.DataFrame(o)
YG = pd.concat([run_grad(U[i:i + 5000]) for i in range(0, N, 5000)], ignore_index=True)
# uniform MC per-compound shares
def run_unif_shares(U_):
    X = to_values(U_); m = model_for(X); n = len(U_); o = {}
    for s in ['S1', 'S2', 'S3', 'S4']:
        for i, c in enumerate(comp):
            o[f'{s} {c} share'] = np.asarray(m.V((f'{s} balance', f'AC{5+i}')), float) * np.ones(n) / (np.asarray(m.V((f'{s} balance', f'C{5+i}')), float) * np.ones(n))
    return pd.DataFrame(o)
YU = pd.concat([run_unif_shares(U[i:i + 5000]) for i in range(0, N, 5000)], ignore_index=True)
SC = ['S1', 'S2', 'S3', 'S4']
RANK_G = dict(S3_highest=float((YG[[f'{s} aqueous' for s in SC]].idxmax(axis=1) == 'S3 aqueous').mean()))
save(dict(CS=CS, YG=YG, YU=YU, grad_ov=grad_ov, comp=comp, cls=cls, Y0=Y0[[f'{s} aqueous' for s in SC]], RANK_G=RANK_G),
     'compound_resolution.pkl')
q = lambda s: f"{np.median(s):.3g} ({np.percentile(s, 5):.3g}–{np.percentile(s, 95):.3g})"
rows = []
for s in SC:
    for c in comp + ['TOTAL']:
        if c == 'TOTAL':
            a, b = Y0[f'{s} aqueous'], YG[f'{s} aqueous']; what = 'aqueous load (g/t LIB)'
        else:
            a, b = YU[f'{s} {c} share'], YG[f'{s} {c} share']; what = 'aqueous share of feed'
        rows.append(dict(scenario=s, compound=c, quantity=what,
                         base_class_uniform=CS.loc[(s, c), 'class-uniform'], base_gradient=CS.loc[(s, c), 'chain-length gradient'],
                         mc_median_class_uniform=np.median(a), mc_p5_class_uniform=np.percentile(a, 5), mc_p95_class_uniform=np.percentile(a, 95),
                         mc_median_gradient=np.median(b), mc_p5_gradient=np.percentile(b, 5), mc_p95_gradient=np.percentile(b, 95)))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'compound_resolution.csv'), index=False)
pd.set_option('display.width', 250)
print(CS.round(3).to_string())
print('gradient: S3 highest aqueous release in', RANK_G['S3_highest'], 'of runs')
for s in SC: print(s, 'total aqueous, gradient', q(YG[f'{s} aqueous']), 'vs class-uniform', q(Y0[f'{s} aqueous']))
