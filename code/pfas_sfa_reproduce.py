# %% [markdown]
# # The Fate of PFAS in Lithium-Ion Battery Recycling: substance flow analysis, uncertainty analysis and figures
#
# This notebook reproduces every number and figure of the study from the model workbook
# **data/model/PFAS_LIB_SFA_model_v4.xlsx** in the GitHub repository judebebo32/pfas-lib-recycling-sfa. It does not hard-code any results. Instead it:
#
# 1. reads the workbook and evaluates its own Excel formulas, cell by cell (S1–S4 balances, Inventory, Parameters, Precipitation and SFA summary);
# 2. checks that this evaluation reproduces the values stored in the workbook;
# 3. runs the Monte Carlo uncertainty analysis, the grouped Sobol sensitivity analysis and the one-at-a-time sensitivity analysis, using the ranges in the workbook (Parameters, Inventory and UA settings sheets);
# 4. draws Figures 1–4 and 6–8 at journal page width (7.2 in) and writes the result tables to Excel.
#
# **How to run it in Google Colab:** open it from the *Open in Colab* badge in the repository README and choose *Runtime → Run all*.
# The notebook downloads the workbook from the repository; if it cannot (for example while the repository is private), it asks you to upload `PFAS_LIB_SFA_model_v4.xlsx`.
# The figures (PNG) and the results workbook are saved in the session's working folder, and the last cell downloads them as a zip file.
# A full run takes about one to two minutes.
#
# **How to run it on your own computer:** clone the repository, run this notebook (or `python code/pfas_sfa_reproduce.py`) from the repository root, and all cells run on the local workbook (Python 3.9+ with numpy, pandas, scipy, matplotlib and openpyxl).

# %%
import os, re, io, sys, zipfile, collections
import numpy as np, pandas as pd, openpyxl
from openpyxl.utils import column_index_from_string, get_column_letter
from scipy.stats import qmc, spearmanr
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.ticker import FuncFormatter

WORKBOOK = globals().get('WORKBOOK', 'data/model/PFAS_LIB_SFA_model_v4.xlsx')
if not os.path.exists(WORKBOOK) and os.path.exists(os.path.join('..', WORKBOOK)):   # run from notebooks/ or code/
    WORKBOOK = os.path.join('..', WORKBOOK)
REPO_RAW = 'https://raw.githubusercontent.com/judebebo32/pfas-lib-recycling-sfa/main/data/model/PFAS_LIB_SFA_model_v4.xlsx'
OUT = globals().get('OUT', 'outputs')
os.makedirs(OUT, exist_ok=True)
try:                                   # Google Colab: upload the workbook if it is not already here
    from google.colab import files as _colab_files
    if not os.path.exists(WORKBOOK):
        import urllib.request
        try:
            WORKBOOK = urllib.request.urlretrieve(REPO_RAW, 'PFAS_LIB_SFA_model_v4.xlsx')[0]
            print('Workbook downloaded from GitHub')
        except Exception as _e:
            print('Could not download the workbook from GitHub (' + str(_e)[:80] + '); please upload PFAS_LIB_SFA_model_v4.xlsx')
            up = _colab_files.upload()
            WORKBOOK = list(up)[0]
except ImportError:
    pass
print('Workbook:', WORKBOOK)

# %% [markdown]
# ## 1. Evaluate the workbook's formulas
# Each formula is translated into a vectorised Python expression, so any input cell can be replaced by an array of sampled values.
# The workbook uses only `SUM`, `MAX`, `MIN`, `IF` and `SUMIF`, which are implemented below.

# %%
wbf = openpyxl.load_workbook(WORKBOOK, data_only=False)
wbv = openpyxl.load_workbook(WORKBOOK, data_only=True)
SHEETS = ['Inventory', 'Parameters', 'Precipitation', 'S1 balance', 'S2 balance',
          'S3 balance', 'S4 balance', 'SFA summary']
cells = {(s, c.coordinate): c.value for s in SHEETS for row in wbf[s].iter_rows() for c in row if c.value is not None}

TOK = re.compile(r"""(?P<str>"[^"]*")|(?P<ref>(?:(?:'(?P<sh>[^']+)'|(?P<shu>[A-Za-z_][A-Za-z0-9_.]*))!)?\$?(?P<c1>[A-Z]{1,3})\$?(?P<r1>\d+)(?::\$?(?P<c2>[A-Z]{1,3})\$?(?P<r2>\d+))?)|(?P<fn>[A-Z]+)\(|(?P<num>\d+\.?\d*(?:[eE][-+]?\d+)?)|(?P<op><>|>=|<=|[-+*/^(),<>=&])|(?P<ws>\s+)""")

def _range(sh, c1, r1, c2, r2):
    a, b = column_index_from_string(c1), column_index_from_string(c2)
    return [(sh, f'{get_column_letter(ci)}{ri}') for ri in range(int(r1), int(r2) + 1) for ci in range(a, b + 1)]

def translate(sheet, f):
    out, pos, f = [], 0, f[1:]
    while pos < len(f):
        m = TOK.match(f, pos); pos = m.end()
        if m.group('ws'): continue
        if m.group('str') is not None: out.append(repr(m.group('str')[1:-1]))
        elif m.group('ref'):
            sh = m.group('sh') or m.group('shu') or sheet
            if m.group('c2'):
                out.append('[' + ','.join(f'V({k!r})' for k in _range(sh, m.group('c1'), m.group('r1'), m.group('c2'), m.group('r2'))) + ']')
            else:
                out.append(f"V({(sh, m.group('c1') + m.group('r1'))!r})")
        elif m.group('fn'): out.append(f"F_{m.group('fn')}(")
        elif m.group('num'): out.append(m.group('num'))
        else: out.append({'^': '**', '=': '==', '<>': '!=', '&': '+'}.get(m.group('op'), m.group('op')))
    return ''.join(out)

def _flat(a):
    for x in a:
        if isinstance(x, list): yield from _flat(x)
        else: yield x
def _nums(a): return [x for x in _flat(a) if x is not None and not isinstance(x, str)]
def F_SUM(*a):
    t = 0.0
    for x in _nums(a): t = t + x
    return t
def F_MAX(*a):
    xs = _nums(a); r = xs[0]
    for x in xs[1:]: r = np.maximum(r, x)
    return r
def F_MIN(*a):
    xs = _nums(a); r = xs[0]
    for x in xs[1:]: r = np.minimum(r, x)
    return r
def F_IF(c, a, b=0): return np.where(c, a, b) if isinstance(c, np.ndarray) else (a if c else b)
def F_SUMIF(rv, crit, sv):
    t = 0.0
    for r, s in zip(rv, sv):
        if r == crit and s is not None: t = t + s
    return t
FUN = dict(F_SUM=F_SUM, F_MAX=F_MAX, F_MIN=F_MIN, F_IF=F_IF, F_SUMIF=F_SUMIF, np=np)
compiled = {k: compile(translate(k[0], v), str(k), 'eval') for k, v in cells.items() if isinstance(v, str) and v.startswith('=')}

class Model:
    """Evaluates workbook cells; `ov` replaces input cells by numbers or arrays of samples."""
    def __init__(self, ov=None): self.ov, self.memo = ov or {}, {}
    def V(self, k):
        if k not in self.memo:
            if k in self.ov: v = self.ov[k]
            elif k in compiled: v = eval(compiled[k], dict(FUN, V=self.V))
            else: v = cells.get(k)
            self.memo[k] = v
        return self.memo[k]

m0 = Model(); n = bad = 0
for k in compiled:
    cv = wbv[k[0]][k[1]].value
    if isinstance(cv, (int, float)) and not isinstance(cv, bool):
        n += 1; bad += not np.isclose(float(np.asarray(m0.V(k)).ravel()[0]), cv, rtol=1e-9, atol=1e-12)
print(f'{n} numeric formula cells evaluated; {bad} differ from the values stored in the workbook')

# %% [markdown]
# ## 2. Uncertain inputs
# * Partition parameters: every row of the Parameters sheet whose low and high values differ, sampled from a triangular(low, base, high) distribution.
# * Feed concentrations: Inventory columns C–E, sampled from a log-triangular distribution (triangular in log10).
# * Additional inputs from the UA settings sheet: the precipitation liquid-volume ratios, the black-mass yield and thermal TFA formation.

# %%
inv, par, prc, uas = wbv['Inventory'], wbv['Parameters'], wbv['Precipitation'], wbv['UA settings']
comp = [inv.cell(r, 1).value for r in range(5, 24)]
cls = {inv.cell(r, 1).value: inv.cell(r, 2).value for r in range(5, 24)}
def val(sh, cell): return float(np.asarray(m0.V((sh, cell))).ravel()[0])

UNC = []
for r in range(5, par.max_row + 1):
    c, p = par.cell(r, 1).value, par.cell(r, 3).value
    if not (c and p): continue
    lo, b, hi = val('Parameters', f'D{r}'), val('Parameters', f'E{r}'), val('Parameters', f'F{r}')
    if hi > lo and not (isinstance(cells.get(('Parameters', f'E{r}')), str)):
        UNC.append(dict(key=('Parameters', f'E{r}'), lo=lo, mode=b, hi=hi, scale='lin', group=p, label=f'{c}: {p}', compound=c))
for i, c in enumerate(comp):
    r = 5 + i
    UNC.append(dict(key=('Inventory', f'D{r}'), lo=val('Inventory', f'C{r}'), mode=val('Inventory', f'D{r}'), hi=val('Inventory', f'E{r}'),
                    scale='log', group='Inventory: bis-FMeSI' if c == 'bis-FMeSI' else 'Inventory: bis-FEtSI' if c == 'bis-FEtSI' else 'Inventory: other PFAS',
                    label=f'{c}: feed concentration', compound=c))
S = {uas.cell(r, 1).value: (uas.cell(r, 2).value, uas.cell(r, 3).value, uas.cell(r, 4).value) for r in range(5, 9)}
for name, key, grp, lab, scale in [
        ('Final liquid volume ratio V/V0 (bis-FMeSI)', ('Precipitation', 'D7'), 'Precipitation V/V0', 'bis-FMeSI: final liquid volume ratio V/V0', 'lin'),
        ('Final liquid volume ratio V/V0 (bis-FEtSI)', ('Precipitation', 'D10'), 'Precipitation V/V0', 'bis-FEtSI: final liquid volume ratio V/V0', 'lin'),
        ('Black-mass yield (kg/kg LIB)', ('Inventory', 'B27'), 'Black-mass yield', 'Black-mass yield (kg/kg LIB)', 'lin'),
        ('Thermal TFA + precursor formation (g/t black mass)', ('__extra__', 'TFA_FORM'), 'Thermal TFA formation', 'Thermal TFA + precursor formation (g/t BM)', 'log')]:
    lo, b, hi = S[name]
    UNC.append(dict(key=key, lo=lo, mode=b, hi=hi, scale=scale, group=grp, label=lab, compound='-'))
N_MC = int(uas['B12'].value); N_SOBOL = int(uas['B13'].value); SEED = int(uas['B14'].value)
D = len(UNC); BASE = np.array([[u['mode'] for u in UNC]])
print(D, 'uncertain inputs;', N_MC, 'Monte Carlo samples;', N_SOBOL, 'Sobol base samples')

def tri_ppf(u, lo, mode, hi):
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))
def to_values(U):
    X = np.empty_like(U)
    for j, u in enumerate(UNC):
        if u['scale'] == 'log':
            X[:, j] = 10 ** tri_ppf(U[:, j], np.log10(u['lo']), np.log10(u['mode']), np.log10(u['hi']))
        else:
            X[:, j] = tri_ppf(U[:, j], u['lo'], u['mode'], u['hi'])
    return X

SC = ['S1', 'S2', 'S3', 'S4']; OTHER_ROWS = [r for r in range(5, 24) if r not in (21, 22)]
J_TFA = [j for j, u in enumerate(UNC) if u['key'] == ('__extra__', 'TFA_FORM')][0]
J_YLD = [j for j, u in enumerate(UNC) if u['key'] == ('Inventory', 'B27')][0]
def outputs(X):
    m = Model({u['key']: X[:, j] for j, u in enumerate(UNC) if u['key'][0] != '__extra__'}); out = {}
    for s in SC:
        V = lambda c: np.asarray(m.V((f'{s} balance', c)), dtype=float) * np.ones(len(X))
        out[f'{s} feed'] = V('C24'); out[f'{s} aqueous'] = V('AC24'); out[f'{s} solids'] = V('AD24')
        out[f'{s} unresolved thermal'] = V('AE24'); out[f'{s} gas'] = V('AF24'); out[f'{s} converted'] = V('AG24')
        out[f'{s} apparent gain'] = V('P24'); out[f'{s} balance error'] = V('AH24')
        out[f'{s} aqueous fraction'] = out[f'{s} aqueous'] / V('AI24')
        out[f'{s} aqueous non-bis-FASI'] = sum(V(f'AC{r}') for r in OTHER_ROWS)
        out[f'{s} thermal TFA formation'] = X[:, J_TFA] * X[:, J_YLD] if s in ('S2', 'S3') else np.zeros(len(X))
        if s == 'S3':
            for c, n in [('T', 'FCDI reject'), ('V', 'Li mother liquor'), ('L', 'Li-bearing oxalic leachate'), ('R', 'post-recovery liquor')]:
                out[f'S3 {n}'] = V(f'{c}24')
        if s == 'S4':
            for c, n in [('X', 'capture effluent'), ('Y', 'adsorbent retained'), ('AA', 'BDD residual'), ('AB', 'converted')]:
                out[f'S4 {n}'] = V(f'{c}24')
    out['S4 vs S1 aqueous reduction'] = 1 - out['S4 aqueous'] / out['S1 aqueous']
    return pd.DataFrame(out)
def run(U, chunk=10000):
    return pd.concat([outputs(to_values(U[i:i + chunk])) for i in range(0, len(U), chunk)], ignore_index=True)
OB = outputs(BASE)

# %% [markdown]
# ## 3. Monte Carlo uncertainty analysis, grouped Sobol indices and one-at-a-time sensitivity

# %%
U = qmc.LatinHypercube(d=D, seed=SEED).random(N_MC); Y = run(U)
print('largest balance error in any run (g/t):', float(np.abs(Y.filter(like='balance error')).max().max()))
KEYS = [f'{s} {k}' for s in SC for k in ['aqueous', 'aqueous fraction', 'solids', 'unresolved thermal', 'gas', 'converted', 'aqueous non-bis-FASI', 'thermal TFA formation']] + ['S4 vs S1 aqueous reduction']
q = Y[KEYS].quantile([0.05, 0.25, 0.5, 0.75, 0.95]).T; q.columns = ['p5', 'p25', 'median', 'p75', 'p95']
SUMMARY = pd.concat([OB[KEYS].T.rename(columns={0: 'base case'}), q, Y[KEYS].mean().rename('mean')], axis=1)
RANK = pd.Series({
    'S4 aqueous < S1 aqueous': (Y['S4 aqueous'] < Y['S1 aqueous']).mean(),
    'S2 aqueous < S1 aqueous': (Y['S2 aqueous'] < Y['S1 aqueous']).mean(),
    'S3 aqueous > S1 aqueous': (Y['S3 aqueous'] > Y['S1 aqueous']).mean(),
    'S4 aqueous < S2 aqueous': (Y['S4 aqueous'] < Y['S2 aqueous']).mean(),
    'S3 highest aqueous release': (Y[[f'{s} aqueous' for s in SC]].idxmax(axis=1) == 'S3 aqueous').mean(),
    'S2 thermal TFA formation > S2 parent gas': (Y['S2 thermal TFA formation'] > Y['S2 gas']).mean()}, name='probability')
# grouped Sobol (Saltelli design, Jansen total-order and Saltelli 2010 first-order estimators)
GROUPS = sorted({u['group'] for u in UNC}); GIDX = {g: [j for j, u in enumerate(UNC) if u['group'] == g] for g in GROUPS}
SKEYS = [f'{s} aqueous' for s in SC] + [f'{s} aqueous fraction' for s in SC] + ['S4 vs S1 aqueous reduction']
AB = qmc.Sobol(d=2 * D, scramble=True, seed=11).random(N_SOBOL); A, B = AB[:, :D], AB[:, D:]
fA, fB = run(A)[SKEYS], run(B)[SKEYS]; rows = []; rng = np.random.default_rng(3)
for g in GROUPS:
    M = A.copy(); M[:, GIDX[g]] = B[:, GIDX[g]]; fAB = run(M)[SKEYS]
    for k in SKEYS:
        var = np.var(np.r_[fA[k], fB[k]], ddof=1)
        d1 = fB[k].values * (fAB[k].values - fA[k].values); d2 = (fA[k].values - fAB[k].values) ** 2
        bs = rng.integers(0, N_SOBOL, (200, N_SOBOL))
        rows.append(dict(output=k, input_group=g, first_order=d1.mean() / var, total_order=0.5 * d2.mean() / var,
                         total_order_ci_lo=np.percentile(d2[bs].mean(1), 2.5) * 0.5 / var, total_order_ci_hi=np.percentile(d2[bs].mean(1), 97.5) * 0.5 / var))
SOBOL = pd.DataFrame(rows)
# one-at-a-time: each input to its low and high value, all others at base
Xlo = np.repeat(BASE, D, 0); Xhi = np.repeat(BASE, D, 0)
for j, u in enumerate(UNC): Xlo[j, j], Xhi[j, j] = u['lo'], u['hi']
olo, ohi = outputs(Xlo), outputs(Xhi); T = []
for k in [f'{s} aqueous' for s in SC] + ['S4 vs S1 aqueous reduction']:
    for j, u in enumerate(UNC):
        T.append(dict(output=k, input=u['label'], group=u['group'], low=u['lo'], base=u['mode'], high=u['hi'],
                      output_at_low=olo[k][j], output_base=OB[k].iloc[0], output_at_high=ohi[k][j], swing=abs(ohi[k][j] - olo[k][j])))
OAT = pd.DataFrame(T).sort_values(['output', 'swing'], ascending=[True, False])
SPEAR = pd.DataFrame([dict(output=k, input=u['label'], spearman_rho=spearmanr(U[:, j], Y[k]).statistic)
                      for k in [f'{s} aqueous' for s in SC] for j, u in enumerate(UNC)])
with pd.ExcelWriter(f'{OUT}/PFAS_SFA_v4_uncertainty_results.xlsx') as xw:
    SUMMARY.to_excel(xw, sheet_name='Uncertainty summary'); RANK.to_frame().to_excel(xw, sheet_name='Ranking probabilities')
    SOBOL.to_excel(xw, sheet_name='Sobol (grouped)', index=False); OAT.to_excel(xw, sheet_name='OAT sensitivity', index=False)
    SPEAR.to_excel(xw, sheet_name='Spearman', index=False)
    pd.DataFrame(UNC).drop(columns=['key']).assign(cell=[f'{u["key"][0]}!{u["key"][1]}' for u in UNC]).to_excel(xw, sheet_name='Input distributions', index=False)
print(SUMMARY.round(3).to_string()); print(RANK.round(3).to_string())

# %% [markdown]
# ## 4. Figure style (journal page width 7.2 in; smallest text 7 pt)

# %%
plt.rcParams.update({'font.size': 8, 'axes.titlesize': 9, 'axes.labelsize': 8, 'xtick.labelsize': 7, 'ytick.labelsize': 7,
                     'legend.fontsize': 7, 'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False,
                     'axes.titlelocation': 'left', 'savefig.dpi': 400, 'savefig.bbox': 'tight', 'font.family': 'DejaVu Sans'})
SCOL = dict(S1='#0072B2', S2='#E69F00', S3='#009E73', S4='#CC79A7')
def letter(ax, l, dx=-0.16, dy=1.04): ax.text(dx, dy, l, transform=ax.transAxes, fontsize=10, fontweight='bold', va='bottom', ha='right')
def logfmt(v, _):
    if v <= 0: return ''
    e = np.log10(v)
    return f'{v:g}' if abs(e - round(e)) > 1e-9 else ('1' if round(e) == 0 else f'$10^{{{int(round(e))}}}$')

# %% [markdown]
# ## Figure 1. Process flowsheets of the four recycling configurations
# White boxes are unit operations, hatched boxes recovered products, and the coloured tags are the terminal PFAS
# destinations tracked by the mass balance (same colours as the Sankey diagrams in Figure 4). Coordinates are in inches.

# %%
from matplotlib.patches import FancyBboxPatch
KCOL = dict(aq='#0072B2', solid='#999999', gas='#D55E00', unres='#E69F00', conv='#009E73', mid='#5A6B7B')   # shared with Figure 4
FS = 8.5                                   # font size in the 7.2-in-wide figure

def flowsheet(ax, nodes, edges, y0):
    """nodes: name -> (x, y, text, kind); y is relative to the panel origin y0. kind: feed, unit, prod, aq, solid, gas, unres, conv."""
    rend = ax.figure.canvas.get_renderer(); inv = ax.transData.inverted(); boxes = {}
    for n_, (x, y, txt, k) in nodes.items():
        y = y + y0
        tc = 'white' if k in ('feed', 'aq', 'conv') else 'black'
        t = ax.text(x, y, txt, ha='center', va='center', fontsize=FS if k in ('feed', 'unit', 'prod') else FS - 0.5,
                    color=tc, linespacing=1.0, zorder=5)
        bb = t.get_window_extent(rend); (xa, ya), (xb, yb) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
        w = max(xb - xa + 0.14, 0.62 if k in ('feed', 'unit') else 0.4); h = max(yb - ya + 0.1, 0.40 if k in ('feed', 'unit', 'prod') else 0.24)
        sty = dict(feed=dict(fc='#2F3E4C', ec='#2F3E4C', lw=0.8), unit=dict(fc='white', ec='#2F3E4C', lw=0.9),
                   prod=dict(fc='white', ec='#8A8A8A', lw=0.7, hatch='/////'))
        kw = sty.get(k, dict(fc=KCOL.get(k), ec=KCOL.get(k), lw=0.6))
        p = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0,rounding_size=0.04', zorder=3, **kw)
        if k == 'prod': t.set_bbox(dict(fc='white', ec='none', pad=0.5))
        ax.add_patch(p); boxes[n_] = p
    for e in edges:
        a, b = e[:2]; style = e[2] if len(e) > 2 else 'arc3'
        (xa, ya), (xb, yb) = (nodes[a][0], nodes[a][1] + y0), (nodes[b][0], nodes[b][1] + y0)
        ax.annotate('', xy=(xb, yb), xytext=(xa, ya), zorder=2,
                    arrowprops=dict(arrowstyle='-|>,head_length=0.4,head_width=0.2', color='#444444', lw=0.8,
                                    patchA=boxes[a], patchB=boxes[b], shrinkA=0, shrinkB=0.5, connectionstyle=style))

UP, RT = 'angle,angleA=90,angleB=0', 'angle,angleA=0,angleB=90'   # elbows: vertical-then-horizontal / horizontal-then-vertical
C = [0.55, 1.75, 2.95, 4.15, 5.35, 6.55]                         # column centres (in)
A, B = 0.62, -0.62                                                # outlet rows above / below the main train
LIB = (C[0], 0, 'Discharged\nspent LIBs\n(1 t)', 'feed')

S1n = dict(feed=LIB, mech=(C[1], 0, 'Dry shredding\n& separation', 'unit'), dust=(C[1], A, 'Dust', 'solid'), oth=(C[1], B, 'Other solids', 'solid'),
           leach=(C[2], 0, 'H$_2$SO$_4$\nleaching', 'unit'), res=(C[2], B, 'Leach residue', 'solid'),
           prec=(C[3], 0, 'Sequential\nprecipitation', 'unit'), prod=(C[3], A + 0.05, 'Co/Ni/Mn salts,\nLi$_2$CO$_3$', 'prod'),
           div=(C[3], B, 'Precipitate /\nuntracked', 'solid'), liq=(C[4], 0, 'Post-recovery\nliquor', 'aq'))
S1e = [('feed', 'mech'), ('mech', 'dust'), ('mech', 'oth'), ('mech', 'leach'), ('leach', 'res'), ('leach', 'prec'),
       ('prec', 'prod'), ('prec', 'div'), ('prec', 'liq')]

S2n = dict(feed=LIB, mech=S1n['mech'], dust=S1n['dust'], oth=S1n['oth'],
           th=(C[2], 0, 'Thermal\nconditioning', 'unit'), gas=(C[2], A, 'Gas / condensate', 'gas'), unr=(C[2], B, 'Thermal\nunresolved', 'unres'),
           leach=(C[3], 0, 'H$_2$SO$_4$\nleaching', 'unit'), res=(C[3], B, 'Leach residue', 'solid'),
           prec=(C[4], 0, 'Sequential\nprecipitation', 'unit'), prod=(C[4], A + 0.05, 'Co/Ni/Mn salts,\nLi$_2$CO$_3$', 'prod'),
           div=(C[4], B, 'Precipitate /\nuntracked', 'solid'), liq=(C[5], 0, 'Post-recovery\nliquor', 'aq'))
S2e = [('feed', 'mech'), ('mech', 'dust'), ('mech', 'oth'), ('mech', 'th'), ('th', 'gas'), ('th', 'unr'), ('th', 'leach'),
       ('leach', 'res'), ('leach', 'prec'), ('prec', 'prod'), ('prec', 'div'), ('prec', 'liq')]

U, L = 0.7, -0.7                                                  # S3: water train above, solids train below
S3n = dict(feed=LIB, wet=(C[1], 0, 'Wet shredding\n& separation', 'unit'), ds=(C[1], L - 0.1, 'Dust +\nother solids', 'solid'),
           fcdi=(C[2], U, 'FCDI', 'unit'), rej=(C[2], U + 0.62, 'FCDI reject', 'aq'),
           lic=(C[3], U, 'Li$_2$CO$_3$\nprecipitation', 'unit'), liprod=(C[3], U + 0.67, 'Li$_2$CO$_3$', 'prod'),
           ml=(C[4], U, 'Li$_2$CO$_3$\nmother liquor', 'aq'),
           th=(C[2], L, 'Thermal\nconditioning', 'unit'), gas=(C[2] - 0.5, L - 0.66, 'Gas / condensate', 'gas'),
           unr=(C[2] + 0.62, L - 0.66, 'Thermal\nunresolved', 'unres'),
           ox=(C[3], L, 'Oxalic acid\nleaching', 'unit'), oxl=(C[3] + 0.6, 0.0, 'Li-bearing\noxalic leachate', 'aq'),
           cit=(C[4], L, 'Citric acid\nleaching', 'unit'), fres=(C[4], L - 0.66, 'Final leach\nresidue', 'solid'),
           mo=(C[5], L, 'Mixed oxalate\nprecipitation', 'unit'), moprod=(C[5], 0.0, 'Mixed metal\noxalates', 'prod'),
           liq=(C[5], L - 0.66, 'Post-recovery\nliquor', 'aq'))
S3e = [('feed', 'wet'), ('wet', 'ds'), ('wet', 'fcdi', UP), ('fcdi', 'rej'), ('fcdi', 'lic'), ('lic', 'liprod'), ('lic', 'ml'),
       ('wet', 'th', RT), ('th', 'gas'), ('th', 'unr'), ('th', 'ox'), ('ox', 'oxl'),
       ('ox', 'cit'), ('cit', 'fres'), ('cit', 'mo'), ('mo', 'moprod'), ('mo', 'liq')]

R = -1.25                                                         # S4: treatment train below the main train
S4n = dict(feed=LIB, mech=S1n['mech'], dust=S1n['dust'], oth=S1n['oth'], leach=S1n['leach'], res=S1n['res'],
           prec=S1n['prec'], prod=S1n['prod'], div=S1n['div'],
           cap=(C[4], 0, 'Electrosorptive\ncapture', 'unit'), eff=(C[5], 0, 'Capture\neffluent', 'aq'),
           reg=(C[4], R, 'Regeneration', 'unit'), ads=(C[3], R, 'Adsorbent\nretained', 'solid'),
           bdd=(C[5], R, 'BDD\noxidation', 'unit'), bres=(C[5], R + 0.62, 'BDD residual', 'aq'),
           conv=(C[5], R - 0.62, 'Parent converted', 'conv'))
S4e = [('feed', 'mech'), ('mech', 'dust'), ('mech', 'oth'), ('mech', 'leach'), ('leach', 'res'), ('leach', 'prec'),
       ('prec', 'prod'), ('prec', 'div'), ('prec', 'cap'), ('cap', 'eff'), ('cap', 'reg'), ('reg', 'ads'), ('reg', 'bdd'),
       ('bdd', 'bres'), ('bdd', 'conv')]

# panels stacked from the top: (nodes, edges, height of panel in inches, y of main train below panel top, title)
panels = [(S1n, S1e, 1.95, 1.0, 'S1  Conventional hydrometallurgy (reference route)'),
          (S2n, S2e, 1.95, 1.0, 'S2  Thermally assisted hydrometallurgy'),
          (S3n, S3e, 3.2, 1.55, 'S3  Lithium-focused wet recycling'),
          (S4n, S4e, 3.05, 1.0, 'S4  S1 with electrosorptive capture, regeneration and BDD oxidation')]
HT = sum(p[2] for p in panels) + 0.5
fig = plt.figure(figsize=(7.2, HT)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 7.2); ax.set_ylim(0, HT); ax.axis('off')
top = HT
for i, (n_, e_, h, yo, ttl) in enumerate(panels):
    ax.text(0.05, top - 0.05, 'abcd'[i], fontsize=10, fontweight='bold', va='top')
    ax.text(0.25, top - 0.05, ttl, fontsize=9, va='top')
    flowsheet(ax, n_, e_, top - yo - 0.12)
    top -= h
ax.legend(handles=[Patch(fc='white', ec='#2F3E4C', label='Unit operation'), Patch(fc='white', ec='#8A8A8A', hatch='/////', label='Recovered product'),
                   Patch(color=KCOL['aq'], label='Aqueous outlet'), Patch(color=KCOL['solid'], label='Solid / diverted'),
                   Patch(color=KCOL['gas'], label='Gas / condensate'), Patch(color=KCOL['unres'], label='Thermal unresolved'),
                   Patch(color=KCOL['conv'], label='Parent converted')],
          loc='lower center', ncol=4, bbox_to_anchor=(0.5, 0.0), bbox_transform=ax.transAxes, fontsize=8, frameon=False)
fig.savefig(f'{OUT}/Figure1_flowsheets.png', dpi=400, bbox_inches='tight', pad_inches=0.05); plt.close(fig)
print('saved Figure1_flowsheets.png')

# %% [markdown]
# ## Figure 2. PFAS occurrence at a battery recycling park (Qi et al. 2024)

# %%
qr = wbv['Qi raw']; analytes = [qr.cell(r, 1).value for r in range(5, 21)]
mcols = {'Soil S1': 2, 'Soil S2': 3, 'Soil S3': 4, 'Soil S4': 5, 'Soil S5': 6, 'Soil S6': 7, 'Dust': 9, 'Sediment': 10, 'Wastewater': 11, 'Crushed powder': 12}
num = lambda v: float(v) if isinstance(v, (int, float)) else np.nan
Q = pd.DataFrame({k: [num(qr.cell(r, c).value) for r in range(5, 21)] for k, c in mcols.items()}, index=analytes)
occ = wbv['Occurrence stats']; det = pd.DataFrame([[occ.cell(r, 1).value, occ.cell(r, 2).value, occ.cell(r, 3).value] for r in range(30, 40)], columns=['sample', 'Detected', 'ND'])
fig, axs = plt.subplots(2, 2, figsize=(7.2, 7.6), gridspec_kw=dict(height_ratios=[1, 1.45], hspace=0.55, wspace=0.42))
ax = axs[0, 0]; x = np.arange(len(det))
ax.bar(x, det.Detected, color='#0072B2', label='Detected'); ax.bar(x, det.ND, bottom=det.Detected, color='#BBBBBB', label='Not detected')
ax.set_xticks(x); ax.set_xticklabels(det['sample'], rotation=45, ha='right'); ax.set_ylabel('Targeted analytes (of 16)'); ax.set_ylim(0, 17.5)
ax.set_title('Most targeted PFAS occur in every matrix'); ax.legend(loc='lower left', bbox_to_anchor=(0, 1.08), ncol=2, borderaxespad=0, handlelength=1); letter(ax, 'a', dy=1.16)
ax = axs[0, 1]; solids = [k for k in mcols if k != 'Wastewater']; rng = np.random.default_rng(1)
for i, k in enumerate(solids):
    v = Q[k].dropna().values
    ax.scatter(i + rng.uniform(-0.15, 0.15, len(v)), v, s=9, color='#0072B2', alpha=0.6, lw=0)
    ax.plot([i - 0.28, i + 0.28], [np.median(v)] * 2, color='black', lw=1.6)
ax.set_yscale('log'); ax.yaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_xticks(range(len(solids))); ax.set_xticklabels(solids, rotation=45, ha='right')
ax.set_ylabel('Concentration (ng g$^{-1}$)'); ax.set_title('Solid-matrix levels span four orders'); ax.margins(x=0.04, y=0.08); letter(ax, 'b')
ax = axs[1, 0]; ww = Q['Wastewater'].dropna().sort_values()
ax.hlines(range(len(ww)), ww.min() / 3, ww.values, color='#BBBBBB', lw=0.8); ax.scatter(ww.values, range(len(ww)), color='#0072B2', s=22, zorder=3)
ax.set_xscale('log'); ax.xaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_yticks(range(len(ww))); ax.set_yticklabels(ww.index)
ax.set_xlabel('Concentration (ng L$^{-1}$)'); ax.set_title('PFBA dominates site wastewater'); ax.set_xlim(ww.min() / 3, ww.max() * 3); letter(ax, 'c')
ax = axs[1, 1]; pct = Q.div(Q.sum(skipna=True), axis=1) * 100
im = ax.imshow(pct.fillna(0).values, cmap='YlGnBu', vmin=0, vmax=100, aspect='auto')
for (i, j), v in np.ndenumerate(pct.values):
    ax.text(j, i, 'nd' if np.isnan(v) else ('<1' if v < 0.5 else f'{v:.0f}'), ha='center', va='center', fontsize=7, color='white' if (not np.isnan(v) and v > 55) else '#333333')
ax.set_xticks(range(len(mcols))); ax.set_xticklabels(list(mcols), rotation=45, ha='right'); ax.set_yticks(range(len(analytes))); ax.set_yticklabels(analytes)
for s_ in ax.spines.values(): s_.set_visible(False)
ax.tick_params(length=0); cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03); cb.set_label('Share of detected sum (%)'); cb.outline.set_visible(False)
ax.set_title('Profiles differ by matrix'); letter(ax, 'd', dx=-0.30)
fig.savefig(f'{OUT}/Figure2_occurrence.png'); plt.close(fig)

# %% [markdown]
# ## Figure 3. Inventory, composition and measured anchors

# %%
cs = wbv['Class shares']; classes_c = [cs.cell(4, c).value for c in range(2, 8)]
CS = pd.DataFrame([[cs.cell(r, c).value for c in range(2, 8)] for r in range(5, 15)], columns=classes_c, index=[cs.cell(r, 1).value for r in range(5, 15)])
CCOL = dict(zip(classes_c, ['#56B4E9', '#0072B2', '#E69F00', '#D55E00', '#CC79A7', '#009E73']))
feed = pd.Series({c: float(np.asarray(m0.V(('S1 balance', f'C{5+i}'))).ravel()[0]) * 1000 for i, c in enumerate(comp)})   # mg/t LIB
Xl, Xh = BASE.copy(), BASE.copy()
for j, u in enumerate(UNC):
    if u['key'][0] == 'Inventory' and u['key'][1].startswith('D'): Xl[0, j], Xh[0, j] = u['lo'], u['hi']
ml, mh = Model({u['key']: Xl[0, j] for j, u in enumerate(UNC) if u['key'][0] != '__extra__'}), Model({u['key']: Xh[0, j] for j, u in enumerate(UNC) if u['key'][0] != '__extra__'})
feed_lo = pd.Series({c: float(np.asarray(ml.V(('S1 balance', f'C{5+i}'))).ravel()[0]) * 1000 for i, c in enumerate(comp)})
feed_hi = pd.Series({c: float(np.asarray(mh.V(('S1 balance', f'C{5+i}'))).ravel()[0]) * 1000 for i, c in enumerate(comp)})
ma = wbv['Measured anchor']; MA = pd.DataFrame([[ma.cell(r, 1).value, ma.cell(r, 2).value, ma.cell(r, 3).value] for r in range(11, 14)], columns=['acid', 'leach', 'unalloc'])
PV = pd.DataFrame([[prc.cell(r, 1).value, prc.cell(r, 3).value, prc.cell(r, 5).value] for r in range(14, 21)], columns=['V', 'FMeSI', 'FEtSI'])
fig, axs = plt.subplots(2, 2, figsize=(7.2, 7.0), gridspec_kw=dict(hspace=0.8, wspace=0.55))
ax = axs[0, 0]; bot = np.zeros(len(CS)); x = np.arange(len(CS))
for c in classes_c: ax.bar(x, CS[c] * 100, bottom=bot, color=CCOL[c], label=c, width=0.8); bot += CS[c].values * 100
ax.set_xticks(x); ax.set_xticklabels(CS.index, rotation=45, ha='right'); ax.set_ylabel('Share of detected sum (%)'); ax.set_ylim(0, 100)
ax.legend(loc='lower left', bbox_to_anchor=(0, 1.1), ncol=3, handlelength=1, columnspacing=0.8, borderaxespad=0)
ax.set_title('Class mix shifts across matrices'); letter(ax, 'a', dy=1.34)
ax = axs[0, 1]; order = feed.sort_values().index; y = np.arange(len(order))
ax.hlines(y, feed_lo[order], feed_hi[order], color='#999999', lw=1.2)
ax.scatter(feed[order], y, color=['#D55E00' if c.startswith('bis') else '#0072B2' for c in order], s=16, zorder=3)
ax.set_xscale('log'); ax.xaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_yticks(y); ax.set_yticklabels(order, fontsize=7)
ax.set_xlabel('Parent feed (mg t$^{-1}$ LIB)'); ax.set_title('bis-FASIs dominate the modelled feed'); letter(ax, 'b', dx=-0.3)
ax = axs[1, 0]; x = np.arange(3)
ax.bar(x, MA.leach, color='#0072B2', label='In leachate'); ax.bar(x, MA.unalloc, bottom=MA.leach, color='#BBBBBB', label='Not allocated')
for i, r_ in MA.iterrows(): ax.text(i, r_.leach / 2, f'{r_.leach / (r_.leach + r_.unalloc) * 100:.0f}%', ha='center', va='center', color='white', fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(['H$_2$SO$_4$', 'HNO$_3$', 'HCl']); ax.set_ylabel('bis-FMeSI (g t$^{-1}$ black mass)'); ax.set_ylim(0, 62)
ax.legend(loc='lower left', bbox_to_anchor=(0, 1.1), ncol=2, borderaxespad=0, handlelength=1); ax.set_title('H$_2$SO$_4$ leaches the most bis-FMeSI'); letter(ax, 'c', dy=1.22)
ax = axs[1, 1]
ax.axhspan(1, 2.25, color='#F2F2F2', lw=0); ax.axhline(1, color='black', lw=0.7, ls='--')
ax.plot(PV.V, PV.FMeSI, ':o', color='#0072B2', ms=3, alpha=0.5); ax.plot(PV.V, PV.FEtSI, ':s', color='#D55E00', ms=3, alpha=0.5)
ax.plot(PV.V, np.minimum(PV.FMeSI, 1), '-o', color='#0072B2', ms=4); ax.plot(PV.V, np.minimum(PV.FEtSI, 1), '-s', color='#D55E00', ms=4)
ax.text(1.24, 0.9, 'capped\n(both)', va='top', fontsize=7); ax.text(1.24, PV.FMeSI.iloc[-1], 'bis-FMeSI\n(uncapped)', color='#0072B2', va='center', fontsize=7)
ax.text(1.24, PV.FEtSI.iloc[-1], 'bis-FEtSI\n(uncapped)', color='#D55E00', va='center', fontsize=7)
ax.axvline(0.55, color='#666666', lw=0.7, ls=':'); ax.text(0.57, 0.2, 'base V/V$_0$ = 0.55', fontsize=7, color='#666666')
ax.text(0.37, 2.12, 'gain region (M/M$_0$ > 1)', fontsize=7, color='#555555')
ax.set_xlabel('Final liquid volume ratio V/V$_0$'); ax.set_ylabel('Inferred mass ratio M/M$_0$'); ax.set_xlim(0.35, 1.6); ax.set_ylim(0, 2.25); ax.set_xticks([0.4, 0.6, 0.8, 1.0, 1.2])
ax.set_title('Capping removes the artefactual gain'); letter(ax, 'd')
fig.savefig(f'{OUT}/Figure3_inventory_anchors.png'); plt.close(fig)

# %% [markdown]
# ## Figure 4. Base-case Sankey diagrams for S1–S4 (parent PFAS, g/t LIB)

# %%
def flows(s):
    g = lambda c: float(np.asarray(m0.V((f'{s} balance', f'{c}24'))).ravel()[0])
    if s == 'S1': return [('Battery feed', 'Dust', g('E')), ('Battery feed', 'Other solids', g('F')), ('Battery feed', 'Black mass', g('H')),
                          ('Black mass', 'H$_2$SO$_4$ leachate', g('L')), ('Black mass', 'Leach residue', g('O')),
                          ('H$_2$SO$_4$ leachate', 'Precipitate / untracked', g('Q')), ('H$_2$SO$_4$ leachate', 'Post-recovery liquor', g('R'))]
    if s == 'S2': return [('Battery feed', 'Dust', g('E')), ('Battery feed', 'Other solids', g('F')), ('Battery feed', 'Black mass', g('H')),
                          ('Black mass', 'Thermal retained', g('I')), ('Black mass', 'Gas / condensate', g('J')), ('Black mass', 'Thermal unresolved', g('K')),
                          ('Thermal retained', 'H$_2$SO$_4$ leachate', g('L')), ('Thermal retained', 'Leach residue', g('O')),
                          ('H$_2$SO$_4$ leachate', 'Precipitate / untracked', g('Q')), ('H$_2$SO$_4$ leachate', 'Post-recovery liquor', g('R'))]
    if s == 'S3': return [('Battery feed', 'Wet process water', g('G')), ('Battery feed', 'Dust + other solids', g('E') + g('F')), ('Battery feed', 'Black mass', g('H')),
                          ('Wet process water', 'FCDI reject', g('T')), ('Wet process water', 'FCDI Li stream', g('S')),
                          ('FCDI Li stream', 'Li$_2$CO$_3$ mother liquor', g('V')), ('FCDI Li stream', 'Li product / cake', g('U')),
                          ('Black mass', 'Thermal retained', g('I')), ('Black mass', 'Gas / condensate', g('J')), ('Black mass', 'Thermal unresolved', g('K')),
                          ('Thermal retained', 'Li-bearing oxalic leachate', g('L')), ('Thermal retained', 'Oxalic residue', g('M')),
                          ('Oxalic residue', 'Citric leachate', g('N')), ('Oxalic residue', 'Final leach residue', g('O')),
                          ('Citric leachate', 'Precipitate / untracked', g('Q')), ('Citric leachate', 'Post-recovery liquor', g('R'))]
    if s == 'S4': return [('Battery feed', 'Dust', g('E')), ('Battery feed', 'Other solids', g('F')), ('Battery feed', 'Black mass', g('H')),
                          ('Black mass', 'H$_2$SO$_4$ leachate', g('L')), ('Black mass', 'Leach residue', g('O')),
                          ('H$_2$SO$_4$ leachate', 'Precipitate / untracked', g('Q')), ('H$_2$SO$_4$ leachate', 'Liquor to treatment', g('W')),
                          ('Liquor to treatment', 'Capture effluent', g('X')), ('Liquor to treatment', 'Adsorbent retained', g('Y')), ('Liquor to treatment', 'Regenerant to BDD', g('Z')),
                          ('Regenerant to BDD', 'BDD residual parent', g('AA')), ('Regenerant to BDD', 'Parent converted', g('AB'))]
KIND = {'Post-recovery liquor': 'aq', 'Capture effluent': 'aq', 'BDD residual parent': 'aq', 'FCDI reject': 'aq', 'Li$_2$CO$_3$ mother liquor': 'aq',
        'Li-bearing oxalic leachate': 'aq', 'Gas / condensate': 'gas', 'Thermal unresolved': 'unres', 'Parent converted': 'conv'}
SHORT = {'Battery feed': 'Feed', 'Black mass': 'Black\nmass', 'Wet process water': 'Process\nwater', 'FCDI Li stream': 'FCDI Li', 'Thermal retained': 'Thermal\nretained', 'Oxalic residue': 'Oxalic\nresidue', 'Citric leachate': 'Citric\nleachate', 'Liquor to treatment': 'To\ntreatment', 'Regenerant to BDD': 'To\nBDD', 'H$_2$SO$_4$ leachate': 'H$_2$SO$_4$\nleachate'}
KCOL = dict(aq='#0072B2', solid='#999999', gas='#D55E00', unres='#E69F00', conv='#009E73', mid='#5A6B7B')

def sankey(ax, edges, title):
    nodes = []; parents = collections.defaultdict(list); children = collections.defaultdict(list)
    for a, b, v in edges:
        for n_ in (a, b):
            if n_ not in nodes: nodes.append(n_)
        children[a].append((b, v)); parents[b].append((a, v))
    col = {}
    def depth(n_): return 0 if not parents[n_] else 1 + max(depth(p) for p, _ in parents[n_])
    for n_ in nodes: col[n_] = depth(n_)
    terminal = [n_ for n_ in nodes if not children[n_]]
    ncol = max(col.values()) + 1
    for n_ in terminal: col[n_] = ncol              # all outlets in one right-hand column
    size = {n_: max(sum(v for _, v in children[n_]), sum(v for _, v in parents[n_])) for n_ in nodes}
    total = size[nodes[0]]; H = 1.0; pos = {}
    for c in range(ncol + 1):
        col_nodes = [n_ for n_ in nodes if col[n_] == c]
        gap = 0.035 if c == ncol else min(0.16, 0.4 / max(len(col_nodes) - 1, 1))
        tot = sum(size[n_] for n_ in col_nodes) / total * H + gap * (len(col_nodes) - 1)
        y = H
        for n_ in col_nodes:
            h = size[n_] / total * H; pos[n_] = (c, y - h, h); y -= h + gap
    W = 0.04; xs = lambda c: c / (ncol) * 1.0
    out_off = collections.defaultdict(float); in_off = collections.defaultdict(float)
    top = lambda n_: pos[n_][1] + pos[n_][2]
    # order each node's outgoing bands by the vertical position of the child, and incoming bands by the parent
    out_order = {a: [b for b, _ in sorted(children[a], key=lambda bv: -top(bv[0]))] for a in nodes}
    in_order = {b: [a for a, _ in sorted(parents[b], key=lambda av: -top(av[0]))] for b in nodes}
    yout, yin = {}, {}
    for a in nodes:
        off = 0.0
        for b in out_order[a]:
            v = dict(children[a])[b]; h = v / total * H; yout[(a, b)] = top(a) - off - h; off += h
    for b in nodes:
        off = 0.0
        for a in in_order[b]:
            v = dict(children[a])[b]; h = v / total * H; yin[(a, b)] = top(b) - off - h; off += h
    for a, b, v in edges:
        if v <= 0: continue
        ca = pos[a][0]; cb = pos[b][0]; h = v / total * H; y0a = yout[(a, b)]; y0b = yin[(a, b)]
        x0, x1 = xs(ca) + W, xs(cb); xm = (x0 + x1) / 2
        verts = [(x0, y0a), (xm, y0a), (xm, y0b), (x1, y0b), (x1, y0b + h), (xm, y0b + h), (xm, y0a + h), (x0, y0a + h), (x0, y0a)]
        codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY]
        k = KIND.get(b, 'solid' if not children[b] else 'mid')
        ax.add_patch(PathPatch(Path(verts, codes), facecolor=KCOL[k], alpha=0.35 if k == 'mid' else 0.5, lw=0))
    term_labels = []
    for n_, (c, y, h) in pos.items():
        k = KIND.get(n_, 'solid' if not children[n_] else 'mid')
        ax.add_patch(Rectangle((xs(c), y), W, max(h, 0.003), color=KCOL[k] if not children[n_] else '#2F3E4C'))
        v_ = f'{size[n_]:.2f}' if size[n_] >= 0.005 else '<0.01'
        if children[n_]:
            first = n_ == max((m_ for m_ in nodes if col[m_] == c), key=top)
            if first: ax.text(xs(c) + W / 2, y + h + 0.012, f'{SHORT.get(n_, n_)}\n{v_}', ha='center', va='bottom', fontsize=8.5, linespacing=0.95)
            else: ax.text(xs(c) + W / 2, y - 0.012, f'{SHORT.get(n_, n_)}\n{v_}', ha='center', va='top', fontsize=8.5, linespacing=0.95)
        else:
            term_labels.append([y + h / 2, y + h / 2, f'{n_}  {v_}', xs(c) + W + 0.015])
    # spread outlet labels so that they do not overlap (minimum spacing 0.062), with a thin leader when moved
    term_labels.sort(key=lambda t: -t[0]); last = None
    for t in term_labels:
        if last is not None and last - t[1] < 0.085: t[1] = last - 0.085
        last = t[1]
    for y0, y1, lab, x in term_labels:
        ax.text(x + (0.02 if abs(y1 - y0) > 1e-6 else 0), y1, lab, ha='left', va='center', fontsize=8.5)
        if abs(y1 - y0) > 1e-6: ax.plot([x - 0.008, x + 0.015], [y0, y1], color='#777777', lw=0.5)
    ax.set_xlim(-0.02, 1.5); ax.set_ylim(min(p[1] for p in pos.values()) - 0.14, H + 0.42); ax.axis('off'); ax.set_title(title, loc='left', fontsize=10, x=0.03)

fig, axs = plt.subplots(4, 1, figsize=(7.2, 11.6), gridspec_kw=dict(hspace=0.1))
for ax, s, ttl in zip(axs, SC, ['S1 dry mechanical → H$_2$SO$_4$ leach → precipitation', 'S2 = S1 with thermal conditioning of black mass',
                              'S3 wet shredding → FCDI; black mass → thermal → oxalic/citric leach', 'S4 = S1 + electrosorption → regeneration → BDD oxidation']):
    sankey(ax, flows(s), ttl); ax.text(0.0, 1.0, 'abcd'[SC.index(s)], transform=ax.transAxes, fontsize=10, fontweight='bold', va='bottom', ha='left')
fig.legend(handles=[Patch(color=KCOL[k], label=l) for k, l in [('aq', 'Aqueous outlet'), ('solid', 'Solid / diverted'), ('gas', 'Gas / condensate'), ('unres', 'Thermal unresolved'), ('conv', 'Parent converted')]],
           loc='lower center', ncol=3, bbox_to_anchor=(0.5, 0.06), fontsize=8.5)
fig.savefig(f'{OUT}/Figure4_sankeys.png'); plt.close(fig)

# %% [markdown]
# ## Figure 6. Comparative fate of parent PFAS across scenarios

# %%
sf = wbv['SFA summary']
FATE = pd.DataFrame({k: [OB[f'{s} {c}'].iloc[0] for s in SC] for k, c in [('Aqueous', 'aqueous'), ('Solids / diverted', 'solids'), ('Thermal unresolved', 'unresolved thermal'), ('Gas / condensate', 'gas'), ('Converted', 'converted')]}, index=SC)
FCOL = {'Aqueous': '#0072B2', 'Solids / diverted': '#999999', 'Thermal unresolved': '#E69F00', 'Gas / condensate': '#D55E00', 'Converted': '#009E73'}
AF = pd.DataFrame([[sf.cell(r, c).value for c in range(3, 7)] for r in range(39, 58)], columns=SC, index=[sf.cell(r, 1).value for r in range(39, 58)])
CL = pd.DataFrame([[sf.cell(r, c).value for c in range(2, 6)] for r in range(61, 69)], columns=SC, index=[sf.cell(r, 1).value for r in range(61, 69)])
fig = plt.figure(figsize=(7.2, 8.0)); gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.35], hspace=0.55, wspace=0.75)
ax = fig.add_subplot(gs[0, 0]); bot = np.zeros(4)
for c in FATE.columns: ax.bar(range(4), FATE[c], bottom=bot, color=FCOL[c], label=c, width=0.7); bot += FATE[c].values
ax.set_xticks(range(4)); ax.set_xticklabels(SC); ax.set_ylabel('Parent PFAS (g t$^{-1}$ LIB)'); ax.set_ylim(0, 9.5)
ax.legend(loc='upper left', bbox_to_anchor=(1.0, 1.0), handlelength=1); ax.set_title('S3 sends most parent mass to water'); letter(ax, 'a')
ax = fig.add_subplot(gs[0, 1])
data = [Y['S2 gas'], Y['S2 thermal TFA formation'], Y['S3 gas'], Y['S3 thermal TFA formation']]
bp = ax.boxplot(data, positions=[0, 1, 2.5, 3.5], widths=0.6, whis=(5, 95), showfliers=False, patch_artist=True, medianprops=dict(color='black'))
for p_, c in zip(bp['boxes'], ['#D55E00', '#7F7F7F', '#D55E00', '#7F7F7F']): p_.set_facecolor(c); p_.set_alpha(0.7); p_.set_edgecolor('none')
ax.set_xticks([0, 1, 2.5, 3.5]); ax.set_xticklabels(['S2 parent\ngas', 'S2 TFA\nformed', 'S3 parent\ngas', 'S3 TFA\nformed']); ax.set_yscale('log')
ax.yaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_ylabel('g t$^{-1}$ LIB'); ax.set_title('Thermal TFA formation exceeds\nparent gas transfer'); letter(ax, 'b', dx=-0.25)
ax = fig.add_subplot(gs[1, 0]); order = CL.mean(axis=1).sort_values().index; y = np.arange(len(order))
for j, s in enumerate(SC): ax.scatter(CL.loc[order, s], y + (j - 1.5) * 0.17, color=SCOL[s], s=16, label=s, zorder=3)
for yy in y: ax.axhline(yy, color='#EEEEEE', lw=0.6, zorder=0)
ax.set_xscale('log'); ax.xaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_yticks(y); ax.set_yticklabels(order)
ax.set_xlabel('Aqueous parent load (g t$^{-1}$ LIB)'); ax.set_title('bis-FASIs dominate the aqueous load'); ax.legend(loc='lower right', handletextpad=0.2); letter(ax, 'c', dx=-0.55)
ax = fig.add_subplot(gs[1, 1]); im = ax.imshow(AF.values * 100, cmap='Blues', vmin=0, vmax=100, aspect='auto')
for (i, j), v in np.ndenumerate(AF.values * 100): ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=7, color='white' if v > 55 else '#222222')
ax.set_xticks(range(4)); ax.set_xticklabels(SC); ax.set_yticks(range(len(AF))); ax.set_yticklabels(AF.index)
for s_ in ax.spines.values(): s_.set_visible(False)
ax.tick_params(length=0); cb = fig.colorbar(im, ax=ax, fraction=0.06, pad=0.04); cb.set_label('Aqueous share of feed (%)'); cb.outline.set_visible(False)
ax.set_title('Short-chain and ultrashort PFAS\nare most mobile'); letter(ax, 'd', dx=-0.42)
fig.savefig(f'{OUT}/Figure6_comparative_fate.png'); plt.close(fig)

# %% [markdown]
# ## Figure 7. Uncertainty and global sensitivity

# %%
def boxes(ax, key, scale=1):
    bp = ax.boxplot([Y[f'{s} {key}'] * scale for s in SC], positions=range(4), widths=0.55, whis=(5, 95), showfliers=False, patch_artist=True, medianprops=dict(color='black', lw=1.2))
    for p_, s in zip(bp['boxes'], SC): p_.set_facecolor(SCOL[s]); p_.set_alpha(0.75); p_.set_edgecolor('none')
    ax.scatter(range(4), [OB[f'{s} {key}'].iloc[0] * scale for s in SC], marker='D', s=18, facecolor='white', edgecolor='black', zorder=4)
    ax.set_xticks(range(4)); ax.set_xticklabels(SC)
fig = plt.figure(figsize=(5.35, 9.0)); gs = fig.add_gridspec(3, 2, height_ratios=[1, 0.95, 0.85], hspace=0.85, wspace=0.5)
ax = fig.add_subplot(gs[0, 0]); boxes(ax, 'aqueous'); ax.set_ylabel('Aqueous parent PFAS (g t$^{-1}$ LIB)'); ax.set_ylim(0, None)
ax.set_title(f'S3 releases most to water\n(highest in {RANK["S3 highest aqueous release"]*100:.0f}% of runs)'); letter(ax, 'a', dx=-0.34)
ax = fig.add_subplot(gs[0, 1]); boxes(ax, 'aqueous fraction', 100); ax.set_ylabel('Aqueous share of feed (%)'); ax.set_ylim(0, 80)
ax.set_title('S3 > S1 > S2 ≈ S4\nin aqueous share'); letter(ax, 'b', dx=-0.34)
OUTS = ['S1 aqueous', 'S2 aqueous', 'S3 aqueous', 'S4 aqueous', 'S4 vs S1 aqueous reduction']
ST = SOBOL.pivot(index='input_group', columns='output', values='total_order')[OUTS].clip(lower=0)
ST = ST[ST.max(axis=1) >= 0.01]; ST = ST.loc[ST.max(axis=1).sort_values(ascending=False).index]
LAB = {'Inventory: bis-FMeSI': 'bis-FMeSI feed conc.', 'Precipitation V/V0': 'Precip. V/V$_0$', 'Inventory: other PFAS': 'Other PFAS feed', 'Thermal parent retention': 'Thermal retention',
       'BDD parent conversion': 'BDD conversion', 'Wet water fraction': 'Wet-water fraction', 'Black-mass yield': 'Black-mass yield', 'Dry BM retention': 'Dry BM retention'}
ax = fig.add_subplot(gs[1, :]); im = ax.imshow(ST.T.values, cmap='Purples', vmin=0, vmax=1, aspect='auto')
for (i, j), v in np.ndenumerate(ST.T.values): ax.text(j, i, '<.01' if v < 0.005 else f'{v:.2f}', ha='center', va='center', fontsize=7, color='white' if v > 0.55 else '#222222')
ax.set_xticks(range(len(ST))); ax.set_xticklabels([LAB.get(g, g) for g in ST.index], rotation=35, ha='right')
ax.set_yticks(range(len(OUTS))); ax.set_yticklabels(['S1 aqueous', 'S2 aqueous', 'S3 aqueous', 'S4 aqueous', 'S4 vs S1 reduction'])
for s_ in ax.spines.values(): s_.set_visible(False)
ax.tick_params(length=0); cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02); cb.set_label('Total-order Sobol index'); cb.outline.set_visible(False)
ax.set_title('bis-FMeSI inventory drives the spread;\ncapture and BDD drive the treatment gain'); letter(ax, 'c', dx=-0.26)
ax = fig.add_subplot(gs[2, :]); t_ = OAT[OAT.output == 'S4 vs S1 aqueous reduction'].head(6).iloc[::-1]; b0 = t_.output_base.iloc[0] * 100
for i, (_, r_) in enumerate(t_.iterrows()):
    ax.barh(i, r_.output_at_low * 100 - b0, left=b0, color='#BBBBBB', height=0.6); ax.barh(i, r_.output_at_high * 100 - b0, left=b0, color='#0072B2', height=0.6)
ax.axvline(b0, color='black', lw=0.8); ax.text(b0 + 0.3, -0.75, f'base {b0:.0f}%', fontsize=7, va='center'); ax.set_ylim(-1.1, len(t_) - 0.4)
ax.set_yticks(range(len(t_))); ax.set_yticklabels(t_.input); ax.set_xlabel('Aqueous reduction, S4 vs S1 (%)')
ax.set_title('bis-FMeSI capture and BDD conversion\nset the S4 benefit')
ax.legend(handles=[Patch(color='#BBBBBB', label='Input at low'), Patch(color='#0072B2', label='Input at high')], loc='lower right', handlelength=1); letter(ax, 'd', dx=-0.62)
fig.savefig(f'{OUT}/Figure7_uncertainty_sensitivity.png'); plt.close(fig)

# %% [markdown]
# ## Figure 8. Aqueous outlets, treatment endpoints and process-water accumulation

# %%
fig, axs = plt.subplots(2, 2, figsize=(7.2, 6.8), gridspec_kw=dict(hspace=0.85, wspace=0.75))
ax = axs[0, 0]; s3o = ['FCDI reject', 'Li mother liquor', 'Li-bearing oxalic leachate', 'post-recovery liquor']
bp = ax.boxplot([Y[f'S3 {k}'] for k in s3o], positions=range(4), widths=0.55, whis=(5, 95), showfliers=False, patch_artist=True, medianprops=dict(color='black'))
for p_ in bp['boxes']: p_.set_facecolor('#009E73'); p_.set_alpha(0.6); p_.set_edgecolor('none')
ax.scatter(range(4), [OB[f'S3 {k}'].iloc[0] for k in s3o], marker='D', s=16, facecolor='white', edgecolor='black', zorder=4)
ax.set_xticks(range(4)); ax.set_xticklabels(['FCDI reject', 'Li$_2$CO$_3$ mother liquor', 'Li-bearing oxalic leachate', 'Post-recovery liquor'], rotation=30, ha='right')
ax.set_ylabel('Parent PFAS (g t$^{-1}$ LIB)'); ax.set_title('FCDI reject is the largest S3 outlet'); letter(ax, 'a')
ax = axs[0, 1]; s4o = ['capture effluent', 'adsorbent retained', 'BDD residual', 'converted']; c4 = ['#0072B2', '#999999', '#56B4E9', '#009E73']
bp = ax.boxplot([Y[f'S4 {k}'] for k in s4o], positions=range(4), widths=0.55, whis=(5, 95), showfliers=False, patch_artist=True, medianprops=dict(color='black'))
for p_, c in zip(bp['boxes'], c4): p_.set_facecolor(c); p_.set_alpha(0.7); p_.set_edgecolor('none')
ax.scatter(range(4), [OB[f'S4 {k}'].iloc[0] for k in s4o], marker='D', s=16, facecolor='white', edgecolor='black', zorder=4)
ax.set_xticks(range(4)); ax.set_xticklabels(['Capture\neffluent', 'Adsorbent\nretained', 'BDD\nresidual', 'Parent\nconverted'])
ax.set_ylabel('Parent PFAS (g t$^{-1}$ LIB)'); ax.set_title('Less than half of treated mass is converted'); letter(ax, 'b')
ax = axs[1, 0]; r_ = np.linspace(0, 0.95, 200)
for eta, c in zip([0, 0.25, 0.5, 0.75, 0.9], ['#000000', '#555555', '#0072B2', '#56B4E9', '#009E73']):
    A_ = 1 / (1 - r_ * (1 - eta)); ax.plot(r_, A_, color=c, label=f'η = {eta:.2f}')
ax.set_yscale('log'); ax.yaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_xlabel('Process-water recycle fraction r'); ax.set_ylabel('Steady-state accumulation factor')
ax.set_xlim(0, 1.0); ax.legend(title='Removal before reuse', loc='upper left', title_fontsize=7); ax.set_title('Reuse concentrates PFAS'); letter(ax, 'c')
ax = axs[1, 1]; rk = RANK.drop('S2 thermal TFA formation > S2 parent gas') * 100
ax.barh(range(len(rk)), rk.values, color='#0072B2', height=0.6)
for i, v in enumerate(rk.values): ax.text(v + 1, i, f'{v:.0f}%', va='center', fontsize=7)
ax.set_yticks(range(len(rk))); ax.set_yticklabels(rk.index); ax.set_xlim(0, 115); ax.set_xlabel('Share of Monte Carlo runs (%)')
ax.set_title('Only S2 vs S4 cannot be separated'); letter(ax, 'd', dx=-0.66)
fig.savefig(f'{OUT}/Figure8_treatment_water.png'); plt.close(fig)

# %% [markdown]
# ## 5. Download the outputs (Colab)

# %%
with zipfile.ZipFile('PFAS_SFA_outputs.zip', 'w') as z_:
    for f in sorted(os.listdir(OUT)): z_.write(os.path.join(OUT, f), f)
try:
    _colab_files.download('PFAS_SFA_outputs.zip')
except Exception:
    print('Outputs written to', os.path.abspath(OUT))
