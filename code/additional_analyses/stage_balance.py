"""Stage-by-stage PFAS input, formation, release and pass-through for S1-S4
(manuscript Section 3.9, Table 7 and Figure 10).

For every unit operation of each configuration the script reports the parent PFAS entering the stage, the mass formed
(thermal TFA + precursor formation potential in S2 and S3, reported separately from the parent balance; the capped
precipitation gain of Equation 4, which is zero), and the mass sent to water, gas, solids or product,
thermally unresolved or converted (BDD), and passed to the next stage. Each stage balance is checked to close.
Values are base case and Monte Carlo median with 5th-95th percentiles over the published 20,000 runs.
Outputs: outputs/additional_analyses/stage_balance.pkl and stage_balance.csv
Run from the repository root:  python code/additional_analyses/stage_balance.py
"""
import os, sys
import numpy as np, pandas as pd
import warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_loader import load_model, save, OUT
G = load_model()
UNC, to_values, Y0, U, BASE = G['UNC'], G['to_values'], G['Y'], G['U'], G['BASE']
N = len(U)
COLS = ['C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V','W','X','Y','Z','AA','AB','AC','AD']
def run(X):
    n = len(X); m = G['Model']({u['key']: X[:, j] for j, u in enumerate(UNC)})
    o = {}
    for s in ['S1', 'S2', 'S3', 'S4']:
        for c in COLS:
            o[f'{s} {c}'] = np.asarray(m.V((f'{s} balance', f'{c}24')), float) * np.ones(n)
    return pd.DataFrame(o)
Y = pd.concat([run(to_values(U[i:i + 5000])) for i in range(0, N, 5000)], ignore_index=True)
O = run(BASE)
for s in ['S1', 'S2', 'S3', 'S4']:
    assert np.allclose(Y[f'{s} AC'], Y0[f'{s} aqueous']), s
    Y[f'{s} TFA'] = Y0[f'{s} thermal TFA formation'].values
O_TFA = {s: float(np.asarray(G['OB'][f'{s} thermal TFA formation']).ravel()[0]) for s in ['S1','S2','S3','S4']}

Y = Y.copy(); O = O.copy()
for s in ['S1', 'S2', 'S3', 'S4']: O[f'{s} TFA'] = O_TFA[s]
Z = lambda s: 0
# each stage: (scenario, stage, input, formed, water, gas, solids, unresolved/converted, passed, formation note)
def st(s):
    v = lambda c: (lambda D: D[f'{s} {c}'])
    z = lambda D: 0 * D[f'{s} C']
    tfa = lambda D: D[f'{s} TFA'] if f'{s} TFA' in D else 0 * D[f'{s} C']
    rows = []
    if s == 'S3':
        rows += [('Wet shredding and separation', v('C'), None, z, z, lambda D: D[f'{s} E'] + D[f'{s} F'], z, lambda D: D[f'{s} G'] + D[f'{s} H']),
                 ('FCDI', v('G'), None, v('T'), z, z, z, v('S')),
                 ('Li₂CO₃ precipitation (process water)', v('S'), None, v('V'), z, v('U'), z, z),
                 ('Thermal conditioning', v('H'), 'tfa', z, v('J'), z, v('K'), v('I')),
                 ('Oxalic acid leaching', v('I'), None, v('L'), z, z, z, v('M')),
                 ('Citric acid leaching', v('M'), None, z, z, v('O'), z, v('N')),
                 ('Mixed oxalate precipitation', v('N'), 'gain', v('R'), z, v('Q'), z, z)]
        return rows
    rows.append(('Dry shredding and separation', v('C'), None, v('D'), z, lambda D: D[f'{s} E'] + D[f'{s} F'], z, v('H')))
    if s == 'S2':
        rows.append(('Thermal conditioning', v('H'), 'tfa', z, v('J'), z, v('K'), v('I')))
    rows.append(('H₂SO₄ leaching', v('I'), None, z, z, v('M'), z, v('L')))
    if s == 'S4':
        rows.append(('Sequential precipitation', v('L'), 'gain', z, z, v('Q'), z, v('R')))
        rows += [('Electrosorptive capture', v('W'), None, v('X'), z, z, z, lambda D: D[f'{s} Y'] + D[f'{s} Z']),
                 ('Regeneration', lambda D: D[f'{s} Y'] + D[f'{s} Z'], None, z, z, v('Y'), z, v('Z')),
                 ('BDD oxidation', v('Z'), 'bdd', v('AA'), z, z, v('AB'), z)]
    else:
        rows.append(('Sequential precipitation', v('L'), 'gain', v('R'), z, v('Q'), z, z))
    return rows
REC = []
for s in ['S1', 'S2', 'S3', 'S4']:
    for name, fin, form, fw, fg, fs, fu, fp in st(s):
        for D, kind in [(Y, 'mc'), (O, 'base')]:
            vals = dict(input=fin(D), water=fw(D), gas=fg(D), solids=fs(D), unres=fu(D), passed=fp(D))
            vals['formed'] = D[f'{s} TFA'] if form == 'tfa' else (D[f'{s} P'] if form == 'gain' else np.nan * D[f'{s} C'])
            close = vals['input'] - vals['water'] - vals['gas'] - vals['solids'] - vals['unres'] - vals['passed'] + (vals['formed'] if form == 'gain' else 0)
            assert np.allclose(close, 0, atol=1e-9), (s, name, float(np.max(np.abs(close))))
            for k, a in vals.items():
                a = np.asarray(a, float)
                REC.append(dict(scenario=s, stage=name, form=form, kind=kind, var=k, median=np.nanmedian(a) if kind == 'mc' else a[0],
                                p5=np.nanpercentile(a, 5) if kind == 'mc' else np.nan, p95=np.nanpercentile(a, 95) if kind == 'mc' else np.nan))
R = pd.DataFrame(REC)

save(R, 'stage_balance.pkl')
# table in the layout of the results workbook (one row per stage and stream)
STREAM = [('input', 'Parent input'), ('formed', 'Formed'), ('water', 'To water'), ('gas', 'To gas'), ('solids', 'To solids or product'),
          ('unres', 'Unresolved or converted'), ('passed', 'Passed to next stage')]
NOTE = dict(tfa='Formed = TFA + precursor formation potential (not parent PFAS)', gain='Formed = apparent gain, set to zero by Equation 4',
            bdd='Unresolved or converted = parent converted by BDD; products not tracked')
rows = []
for (s, stg), g in R.groupby(['scenario', 'stage'], sort=False):
    form = g.form.iloc[0]
    for k, lab in STREAM:
        b = g[(g.kind == 'base') & (g['var'] == k)].iloc[0]; m = g[(g.kind == 'mc') & (g['var'] == k)].iloc[0]
        note = NOTE.get(form) if (form and k in ('formed', 'unres') and not (form == 'bdd' and k == 'formed')) else None
        if k == 'formed' and form is None:
            rows.append([s, stg, lab, 'not modeled', None, None, None, note])
        else:
            rows.append([s, stg, lab, b['median'], m['median'], m['p5'], m['p95'], note])
T = pd.DataFrame(rows, columns=['Scenario', 'Stage', 'Stream', 'Base case (g/t LIB)', 'MC median', 'MC 5th pct', 'MC 95th pct', 'Note'])
T.to_csv(os.path.join(OUT, 'stage_balance.csv'), index=False, encoding='utf-8')
mc = R[R.kind == 'mc']
f = lambda r: '–' if (np.isnan(r['median'])) else ('0' if r['p95'] < 5e-4 else f"{r['median']:.2f} ({r['p5']:.2f}–{r['p95']:.2f})")
for (s, st_), g in mc.groupby(['scenario', 'stage'], sort=False):
    print(s, st_, ' | '.join(f"{k}={f(g[g['var']==k].iloc[0])}" for k in ['input','formed','water','gas','solids','unres','passed']))
