"""Figures 5, 9 and 10 of the manuscript, drawn from the outputs of the three additional analyses.

  Figure 9  Treatment placement within S3 (treatment_placement.py)
  Figure 10 Data basis of the inventory and compound-resolution test (compound_resolution.py, model workbook)
  Figure 5  Stage-by-stage PFAS formation and release (stage_balance.py)
Run the three analysis scripts first (or run_all.py). Figures are written as PNG and SVG to
outputs/additional_analyses/figures/.
Run from the repository root:  python code/additional_analyses/figures_5_9_10.py
"""
import os, sys
import numpy as np, pandas as pd, openpyxl, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_loader import load, WORKBOOK, OUT as OUT_DATA
plt.rcParams.update({'font.size': 8, 'axes.titlesize': 9, 'axes.labelsize': 8, 'xtick.labelsize': 7, 'ytick.labelsize': 7,
                     'legend.fontsize': 7, 'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False,
                     'axes.titlelocation': 'left', 'savefig.dpi': 400, 'savefig.bbox': 'tight', 'font.family': 'DejaVu Sans', 'svg.fonttype': 'none'})
SCOL = dict(S1='#0072B2', S2='#E69F00', S3='#009E73', S4='#CC79A7')
OUT = os.path.join(OUT_DATA, 'figures'); os.makedirs(OUT, exist_ok=True)
def letter(ax, l, dx=-0.16, dy=1.04): ax.text(dx, dy, l, transform=ax.transAxes, fontsize=10, fontweight='bold', va='bottom', ha='right')
def logfmt(v, _):
    if v <= 0: return ''
    e = np.log10(v)
    return f'{v:g}' if abs(e - round(e)) > 1e-9 else ('1' if round(e) == 0 else f'$10^{{{int(round(e))}}}$')
pct = lambda s, p: np.percentile(s, p)
dt = load('treatment_placement.pkl'); YT, OT = dt['YT'], dt['OT']
de = load('compound_resolution.pkl'); YG, YU, comp, cls = de['YG'], de['YU'], de['comp'], de['cls']
Y0 = de['Y0']
def box(ax, data, pos, color, base=None, w=0.55, alpha=0.65):
    bp = ax.boxplot(data, positions=pos, widths=w, whis=(5, 95), showfliers=False, patch_artist=True, medianprops=dict(color='black'))
    for p_, c in zip(bp['boxes'], color if isinstance(color, list) else [color] * len(data)): p_.set_facecolor(c); p_.set_alpha(alpha); p_.set_edgecolor('none')
    if base is not None: ax.scatter(pos, base, marker='D', s=16, facecolor='white', edgecolor='black', zorder=4)

# ---------------- Figure 9: treatment placement within the lithium-focused route S3 ----------------
P = ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']
LAB = {'S3': 'S3\nuntreated', 'P1': 'P1', 'P2': 'P2', 'P3': 'P3', 'P4': 'P4', 'P5': 'P5', 'P6': 'P6'}
PCOL = {'P1': '#56B4E9', 'P2': '#0072B2', 'P3': '#999999', 'P4': '#E69F00', 'P5': '#D55E00', 'P6': '#CC79A7'}
fig, axs = plt.subplots(2, 2, figsize=(7.4, 7.0), gridspec_kw=dict(hspace=0.55, wspace=0.6))
ax = axs[0, 0]; keys = ['S3'] + P
box(ax, [YT['S3 aqueous']] + [YT[f'{p} aqueous'] for p in P], range(7), ['#009E73'] + [PCOL[p] for p in P],
    [OT['S3 aqueous'].iloc[0]] + [OT[f'{p} aqueous'].iloc[0] for p in P])
for s, ls in [('S1', '--'), ('S4', ':')]:
    ax.axhline(np.median(YT[f'{s} aqueous']), color=SCOL[s], ls=ls, lw=1)
    ax.text(-0.45, np.median(YT[f'{s} aqueous']) + 0.15, f'{s} median', color=SCOL[s], fontsize=6.5, va='bottom', ha='left')
ax.set_xticks(range(7)); ax.set_xticklabels([LAB[k] for k in keys])
ax.set_ylabel('Aqueous parent PFAS (g t$^{-1}$ LIB)'); ax.set_title('Treating Li-depleted water halves the load'); letter(ax, 'a')
ax = axs[0, 1]
for p in P:
    x, y = YT[f'{p} Li lost'], YT[f'{p} removed']
    xm, ym = np.median(x), np.median(y)
    ax.errorbar(xm, ym, xerr=[[xm - pct(x, 5)], [pct(x, 95) - xm]], yerr=[[ym - pct(y, 5)], [pct(y, 95) - ym]], fmt='o', color=PCOL[p], ms=5, capsize=2, lw=0.8)
    off = {'P1': (6, 4), 'P2': (6, 2), 'P3': (6, -2), 'P4': (-4, 6), 'P5': (6, 2), 'P6': (6, 4)}[p]
    ax.annotate(p, (xm, ym), textcoords='offset points', xytext=off, fontsize=7, color=PCOL[p], fontweight='bold', ha='right' if p == 'P4' else 'left')
ax.set_xlabel('Recovered lithium lost (g Li t$^{-1}$ LIB)'); ax.set_ylabel('Parent PFAS removed from water (g t$^{-1}$ LIB)')
ax.set_xlim(-10, 230); ax.set_ylim(0, None); ax.set_title('Treatment after Li recovery loses no Li'); letter(ax, 'b')
ax = axs[1, 0]
box(ax, [YT['S3 Li2CO3 PW mg/kg'], YT['P1 Li2CO3 mg/kg']], [0, 1], ['#009E73', PCOL['P1']], [OT['S3 Li2CO3 PW mg/kg'].iloc[0], OT['P1 Li2CO3 mg/kg'].iloc[0]])
ax.set_xticks([0, 1]); ax.set_xticklabels(['No treatment, P2–P5', 'P1 or P6\n(treated before FCDI)'])
ax.set_yscale('log'); ax.yaxis.set_major_formatter(FuncFormatter(logfmt))
ax.set_ylabel('Parent PFAS in Li$_2$CO$_3$ from process water\n(mg kg$^{-1}$, model-implied)'); ax.set_title('Only upstream treatment cleans Li$_2$CO$_3$'); letter(ax, 'c')
ax = axs[1, 1]; ak = ['S3', 'P3', 'P2', 'P5', 'P6']
box(ax, [YT['S3 A']] + [YT[f'{p} A'] for p in ak[1:]], range(5), ['#009E73'] + [PCOL[p] for p in ak[1:]],
    [OT['S3 A'].iloc[0]] + [OT[f'{p} A'].iloc[0] for p in ak[1:]])
ax.set_xticks(range(5)); ax.set_xticklabels(['S3, no\ntreatment', 'P3', 'P2', 'P1 or P5', 'P6'])
ax.set_ylabel('Steady-state accumulation factor'); ax.set_ylim(1, None); ax.set_title('Removal before reuse limits accumulation'); letter(ax, 'd')
fig.savefig(f'{OUT}/Figure9_lithium_route_treatment.png'); fig.savefig(f'{OUT}/Figure9_lithium_route_treatment.svg'); plt.close(fig)

# ---------------- Figure 10: data basis of the inventory and compound-resolution test ----------------
wb = openpyxl.load_workbook(WORKBOOK, data_only=True); inv = wb['Inventory']; qi = wb['Qi raw']
INV = pd.DataFrame([[inv.cell(r, c).value for c in range(1, 8)] for r in range(5, 24)], columns=['comp', 'cls', 'lo', 'base', 'hi', 'ret', 'gt'])
BASIS = {'bis-FMeSI': 'Measured in black mass', 'PFBS': 'Measured in black mass', 'TFA': 'Measured in black mass', 'PFOA': 'Measured in black mass',
         'PFOS': 'Measured in black mass', 'bis-FEtSI': 'Inferred from black-mass leachate', 'TfNH2': 'Assumed (not detected)'}
for c_ in ['lo','base','hi','ret']: INV[c_] = pd.to_numeric(INV[c_])
INV['gt'] = 1000 * 0.49 * INV['base'] / 1e6 / INV['ret']
INV['basis'] = INV['comp'].map(BASIS).fillna('Crushed-battery-powder proxy')
QI = {qi.cell(r, 1).value: qi.cell(r, 12).value for r in range(5, 21)}
INV['qi_powder'] = INV['comp'].map(lambda c: QI.get(c) if isinstance(QI.get(c), (int, float)) else (0 if c in QI else np.nan))
CLS_ORDER = ['Bis-FASI', 'Ultrashort PFSA', 'Short PFSA', 'Short PFCA', 'Ultrashort PFCA', 'Long PFCA', 'Long PFSA', 'Sulfonamide']
agg = INV.groupby('cls').agg(lo=('lo', 'sum'), base=('base', 'sum'), hi=('hi', 'sum'), gt=('gt', 'sum'), qi=('qi_powder', lambda s: s.sum(min_count=1))).reindex(CLS_ORDER)
bas_share = INV.groupby('basis')['gt'].sum() / INV['gt'].sum()
cls_basis = INV.groupby(['cls', 'basis'])['gt'].sum().unstack(fill_value=0).reindex(CLS_ORDER)
BCOL = {'Measured in black mass': '#0072B2', 'Inferred from black-mass leachate': '#56B4E9', 'Crushed-battery-powder proxy': '#E69F00', 'Assumed (not detected)': '#BBBBBB'}
dom = cls_basis.idxmax(axis=1)
fig, axs = plt.subplots(2, 2, figsize=(7.4, 7.0), gridspec_kw=dict(hspace=0.75, wspace=0.85, width_ratios=[1.25, 1]))
ax = axs[0, 0]; yy = np.arange(len(CLS_ORDER))[::-1]
ax.barh(yy, agg['base'], color=[BCOL[dom[c]] for c in CLS_ORDER], height=0.6, alpha=0.85)
ax.errorbar(agg['base'], yy, xerr=[agg['base'] - agg['lo'], agg['hi'] - agg['base']], fmt='none', ecolor='black', lw=0.8, capsize=2)
ax.scatter(agg['qi'], yy, marker='o', s=18, facecolor='white', edgecolor='black', zorder=4)
ax.set_xscale('log'); ax.xaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_yticks(yy); ax.set_yticklabels(CLS_ORDER)
ax.set_xlabel('Reference black-mass concentration (µg kg$^{-1}$)'); ax.set_title('Class profile of the reference black mass'); letter(ax, 'a', dx=-0.42)
HANDLES = [Patch(color=BCOL[k], label=k) for k in BCOL] + [Line2D([], [], marker='o', ls='', mfc='white', mec='black', label='Crushed battery powder (Qi et al.)')]
ax = axs[0, 1]; left = 0
for k in BCOL:
    v = bas_share.get(k, 0) * 100; ax.barh(0, v, left=left, color=BCOL[k], height=0.5); left += v
ax.set_xlim(0, 100); ax.set_yticks([]); ax.set_xlabel('Share of modeled feed mass (%)'); ax.spines['left'].set_visible(False)
for k, xx in [('Measured in black mass', 47), ('Inferred from black-mass leachate', 97), ('Crushed-battery-powder proxy', 99.5)]:
    pass
ax.text(47, 0, f"{bas_share['Measured in black mass'] * 100:.1f}%", color='white', ha='center', va='center', fontsize=8, fontweight='bold')
ax.set_ylim(-2.2, 0.5)
ax.legend(handles=HANDLES, loc='upper left', bbox_to_anchor=(-0.02, 0.66), fontsize=6.5, title='Data basis (panels a, b)', title_fontsize=6.5, alignment='left')
ax.set_title('Basis of the modeled PFAS inventory'); letter(ax, 'b', dx=-0.08)
SHOW = [c for c in comp if cls[c] not in ('Bis-FASI',) and c not in ('TFA', 'TFMS', 'PFBS')]
for ax, s, l in [(axs[1, 0], 'S3', 'c'), (axs[1, 1], 'S4', 'd')]:
    x = np.arange(len(SHOW))
    for k, (Y, col, dx, lab) in enumerate([(YU, '#999999', -0.17, 'Class-level coefficients'), (YG, SCOL[s], 0.17, 'Chain-length gradient')]):
        med = [np.median(Y[f'{s} {c} share']) * 100 for c in SHOW]; lo = [pct(Y[f'{s} {c} share'], 5) * 100 for c in SHOW]; hi = [pct(Y[f'{s} {c} share'], 95) * 100 for c in SHOW]
        ax.errorbar(x + dx, med, yerr=[np.subtract(med, lo), np.subtract(hi, med)], fmt='o', ms=3, color=col, lw=0.8, capsize=1.5, label=lab)
    ax.set_xticks(x); ax.set_xticklabels(SHOW, rotation=60, ha='right', fontsize=6.5); ax.set_ylabel(f'{s} aqueous share of feed (%)'); ax.set_ylim(0, 100)
    tot_u, tot_g = np.median(Y0[f'{s} aqueous']), np.median(YG[f'{s} aqueous'])
    ax.set_title(f'{s}: compound shares move, totals do not'); letter(ax, l, dx=-0.16 if l == 'c' else -0.2)
    ax.text(0.98, 0.97, f'Median total: {tot_u:.2f} vs {tot_g:.2f} g t$^{{-1}}$', transform=ax.transAxes, ha='right', va='top', fontsize=6.5)
axs[1, 0].legend(loc='upper right', bbox_to_anchor=(1, 0.9), fontsize=6.5)
axs[1, 1].set_ylim(0, 40)
fig.savefig(f'{OUT}/Figure10_profiles_compound_resolution.png'); fig.savefig(f'{OUT}/Figure10_profiles_compound_resolution.svg'); plt.close(fig)
agg.to_csv(os.path.join(OUT_DATA, 'figure9_class_profile.csv')); bas_share.rename('share of modeled feed mass').to_csv(os.path.join(OUT_DATA, 'figure9_inventory_basis.csv'))
print(agg.round(3)); print(bas_share.round(5)); print(cls_basis.round(4))

# ---------------- Figure 5: stage-by-stage PFAS formation and release ----------------
def letter(ax, l, dx=-0.02, dy=1.04): ax.text(dx, dy, l, transform=ax.transAxes, fontsize=10, fontweight='bold', va='bottom', ha='right')
R = load('stage_balance.pkl')
COL = dict(water='#0072B2', gas='#D55E00', solids='#999999', unres='#E69F00', conv='#009E73')
TITLE = dict(S1='S1  Conventional hydrometallurgy', S2='S2  Thermally assisted hydrometallurgy', S3='S3  Lithium-focused wet recycling', S4='S4  S1 with capture, regeneration and BDD oxidation')
SHORT = {'Li₂CO₃ precipitation (process water)': 'Li$_2$CO$_3$ precipitation', 'H₂SO₄ leaching': 'H$_2$SO$_4$ leaching'}
fig, axs = plt.subplots(4, 1, figsize=(7.2, 9.6), gridspec_kw=dict(height_ratios=[3, 4, 7, 6], hspace=0.55))
for ax, s, l in zip(axs, ['S1', 'S2', 'S3', 'S4'], 'abcd'):
    g = R[(R.scenario == s)]
    stages = list(dict.fromkeys(g.stage))
    for i, stg in enumerate(stages):
        b = g[(g.stage == stg) & (g.kind == 'base')].set_index('var')['median']
        m = g[(g.stage == stg) & (g.kind == 'mc')].set_index('var')
        y = len(stages) - 1 - i; x0 = 0
        uk = 'conv' if stg == 'BDD oxidation' else 'unres'
        for k, c in [('water', COL['water']), ('gas', COL['gas']), ('solids', COL['solids']), ('unres', COL[uk])]:
            if b[k] > 0: ax.barh(y, b[k], left=x0, color=c, height=0.62, edgecolor='white', lw=0.4); x0 += b[k]
        if b['passed'] > 0:
            ax.barh(y, b['passed'], left=x0, color='white', height=0.62, edgecolor='#555555', lw=0.6, hatch='////')
        ax.text(b['input'] + 0.12, y, f"{b['input']:.2f}", va='center', fontsize=6.5, color='#333333')
        if g[(g.stage == stg)].form.iloc[0] == 'tfa':
            yy = y - 0.43
            ax.errorbar(m.loc['formed', 'median'], yy, xerr=[[m.loc['formed', 'median'] - m.loc['formed', 'p5']], [m.loc['formed', 'p95'] - m.loc['formed', 'median']]],
                        fmt='D', ms=4, color='#CC79A7', mec='black', mew=0.4, capsize=2, lw=0.9)
    ax.set_yticks(range(len(stages))); ax.set_yticklabels([SHORT.get(t, t) for t in stages][::-1])
    ax.set_xlim(0, 23); ax.set_ylim(-0.9, len(stages) - 0.4)
    ax.set_title(TITLE[s]); letter(ax, l, dx=-0.36)
    if s == 'S4': ax.set_xlabel('Parent PFAS (g t$^{-1}$ LIB); TFA + precursor formation potential (g t$^{-1}$ LIB)')
h = [Patch(color=COL['water'], label='To water'), Patch(color=COL['gas'], label='To gas / condensate'), Patch(color=COL['solids'], label='To solids or product'),
     Patch(color=COL['unres'], label='Thermally unresolved'), Patch(color=COL['conv'], label='Parent converted'),
     Patch(facecolor='white', edgecolor='#555555', hatch='////', label='Passed to next stage'),
     Line2D([], [], marker='D', ls='-', color='#CC79A7', mec='black', mew=0.4, ms=4, label='TFA + precursor formation (median, 5th–95th)')]
fig.legend(handles=h, loc='lower center', ncol=4, bbox_to_anchor=(0.5, 0.0))
fig.subplots_adjust(bottom=0.09)
for ext in ['png', 'svg']: fig.savefig(f'{OUT}/Figure5_stage_balance.{ext}')
plt.close(fig)
print('Figures 5, 9 and 10 written to', OUT)
