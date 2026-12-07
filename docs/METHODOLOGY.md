# Methodology

This document describes how the dataset was compiled and how the substance flow model, the uncertainty analysis and the sensitivity analysis work. Section numbers follow the order of the analysis; worksheet names refer to `data/model/PFAS_LIB_SFA_model_v4.xlsx`.

- [1. Literature compilation](#1-literature-compilation)
- [2. Occurrence and composition](#2-occurrence-and-composition)
- [3. System definition](#3-system-definition)
- [4. Target compounds](#4-target-compounds)
- [5. Feed inventory](#5-feed-inventory)
- [6. Mass balance structure](#6-mass-balance-structure)
- [7. Transfer coefficients](#7-transfer-coefficients)
- [8. Precipitation reconstruction](#8-precipitation-reconstruction)
- [9. Thermal TFA formation](#9-thermal-tfa-formation)
- [10. Treatment and water-reuse models](#10-treatment-and-water-reuse-models)
- [11. Uncertainty analysis](#11-uncertainty-analysis)
- [12. Sensitivity analysis](#12-sensitivity-analysis)
- [13. Verification and reproducibility](#13-verification-and-reproducibility)

---

## 1. Literature compilation

Peer-reviewed publications available up to 6 December 2026 were found by targeted searches and citation tracing. Search terms combined *lithium-ion battery*, *battery recycling*, *black mass*, *PFAS*, *bis-FASI*, *TFSI*, *trifluoroacetic acid*, *leaching*, *precipitation*, *wet shredding*, *thermal treatment*, *process water* and *electrochemical treatment*.

A study was included when it reported at least one of: quantitative PFAS concentrations, compound-specific transfer information, carrier-stream inventories (masses, volumes, yields) or PFAS treatment performance relevant to recycling streams. Reviews and mechanistic studies were kept as context. The search was purposive, not a registered systematic review, so database hit counts are not reported.

Extraction rules:

| Rule | Implementation |
|---|---|
| Original units and qualifiers kept | ng/g, ng/L, µg/kg, mg/kg, %, kg/kg as reported; "ND", "approx.", ranges and single values preserved (`data/raw/`) |
| No pooling of unlike statistics | Range endpoints, maxima, single values and estimates are not treated as replicates (`literature_ranges.csv`) |
| Measured and assumed values separated | Measured values in the raw registers; inferred values and assumptions in the model worksheets, flagged "A" in the evidence column |
| Locators recorded | Table, figure or section of the source for each value (`references.csv`, `model_sources.csv`) |

## 2. Occurrence and composition

The targeted dataset of Qi et al. (2024) covers 16 PFAS in six soil samples and one sample each of dust, sediment, wastewater and crushed battery powder (160 compound-by-matrix entries; `qi_raw.csv`).

For each matrix the detection frequency, minimum, median, mean, maximum and the sum of detected targets were calculated (`occurrence_stats.csv`). Non-detects are treated as missing in detected-only statistics and as zero in relative composition. Solid concentrations (ng/g) and aqueous concentrations (ng/L) are never pooled.

The contribution of compound *i* to the detected sum in matrix *j* is

$$x_{i,j} = 100 \times \frac{C_{i,j}}{\sum_k C_{k,j}} \qquad (1)$$

Class shares (`class_shares.csv`) sum $x_{i,j}$ over the compounds of each class. These shares describe the analytical panel only; they are not the full PFAS composition of the stream, because the panel excludes bis-FASIs, TFA and unidentified compounds.

## 3. System definition

| Item | Definition |
|---|---|
| Functional unit | 1,000 kg (1 t) of spent lithium-ion batteries |
| Feed | Identical in all scenarios, so that differences reflect the process alone |
| Start of system | Electrically discharged spent batteries (no PFAS enter discharge water) |
| End of system | Recovered products, residues, gas or condensate, aqueous outlets and treatment outputs |
| Outside scope | Environmental transport, exposure, toxicity and life-cycle impacts |

Scenario definitions (see the flowsheets in the README):

| ID | Sequence | Basis |
|---|---|---|
| S1 | Dry shredding/separation → H₂SO₄ leaching → sequential precipitation | Representative hydrometallurgical route (Harper et al. 2019; Wagner-Wenz et al. 2023) |
| S2 | As S1 with thermal conditioning of black mass before leaching | Representative thermally assisted route |
| S3 | Wet shredding → FCDI + Li₂CO₃ precipitation (water side); thermal conditioning → oxalic acid leach → citric acid leach of residue → mixed oxalate precipitation (solids side) | Wienkamp et al. (2026a, b) |
| S4 | S1 + electrosorptive capture → regeneration → BDD oxidation of the regenerant | Concept of Saeidi et al. (2026) |

An aqueous outlet is not necessarily a discharge: it may be a process liquor, recycle water or wastewater. Mass associated with solids is not evidence that a marketable product is contaminated.

## 4. Target compounds

Nineteen small-molecule PFAS are modelled: the 16 targets of Qi et al. (2024) plus bis-FMeSI, bis-FEtSI and TFA. They are grouped into eight classes:

| Class | Compounds |
|---|---|
| Bis-FASI | bis-FMeSI, bis-FEtSI |
| Ultrashort PFCA | TFA |
| Short PFCA | PFBA, PFHxA, PFHpA |
| Long PFCA | PFOA, PFNA, PFDA, PFUdA, PFDoA, PFTrDA |
| Ultrashort PFSA | TFMS |
| Short PFSA | PFBS |
| Long PFSA | PFHxS, PFHpS, PFOS |
| Sulfonamide | TfNH₂, FOSA |

Fluoropolymers (PVDF, PTFE), unidentified PFAS and non-PFAS fluorinated salts (LiPF₆, LiFSI) are excluded; including them would need a separate elemental fluorine balance.

## 5. Feed inventory

Whole-battery concentrations are not available for all 19 compounds, so a synthetic reference inventory is built from black-mass (BM) concentrations and dry-retention fractions (`inventory.csv`):

$$M_{i,\mathrm{feed}} = \frac{m_\mathrm{LIB} \cdot Y_\mathrm{BM} \cdot C_{i,\mathrm{BM}}}{10^{6} \cdot f_{i,\mathrm{BM}}} \qquad (2)$$

| Symbol | Meaning | Base value |
|---|---|---|
| $M_{i,\mathrm{feed}}$ | Feed mass of compound *i* | g per t LIB |
| $m_\mathrm{LIB}$ | Battery mass | 1,000 kg |
| $Y_\mathrm{BM}$ | Black-mass yield | 0.49 kg/kg LIB (Wienkamp et al. 2026a); range 0.40–0.55 |
| $C_{i,\mathrm{BM}}$ | Black-mass concentration | µg/kg, compound-specific |
| $f_{i,\mathrm{BM}}$ | Fraction retained in dry-reference black mass | compound-specific, ±0.05 |

Source priority for $C_{i,\mathrm{BM}}$: black-mass measurements (Vo et al. 2026; Meiers et al. 2025) first; crushed-cell powder (Qi et al. 2024) only for compounds without black-mass data. The bis-FEtSI concentration was reconstructed from its reported leachate concentration (2.4–2.7 µg/L), the liquid-to-solid ratio (100 L/kg) and the mobilisation fraction (0.63–0.70). TfNH₂ was not detected and has a nominal 0.1 µg/kg for exploratory purposes. In the base case the 19 compounds sum to 8.63 g/t LIB, of which bis-FMeSI is about 95%.

## 6. Mass balance structure

Each unit operation splits the parent mass it receives among mutually exclusive outlets with conditional transfer coefficients $T_{i,k}$ that sum to one. For each compound and route:

$$M_\mathrm{feed} = M_\mathrm{aq} + M_\mathrm{solid/diverted} + M_\mathrm{gas} + M_\mathrm{unresolved} + M_\mathrm{converted} \qquad (3)$$

- **Aqueous**: post-recovery liquor (S1, S2), FCDI reject, Li₂CO₃ mother liquor, Li-bearing oxalic leachate and post-recovery liquor (S3), capture effluent and BDD residual (S4).
- **Solid / diverted**: dust, other solids, leach residues, precipitate or untracked diversion, recovered product, adsorbent retained.
- **Gas** and **unresolved** arise only from thermal conditioning; unresolved mass is not assumed to be mineralised.
- **Converted** (S4 only) is parent-equivalent disappearance in BDD oxidation, not measured defluorination.

In S3 the wet-water fraction is removed first and dry-reference retention is applied to the remainder, with the complement split between dust and other solids. This sequential rule approximates, rather than measures, wet separation.

The per-compound balances are in the `S1 balance` to `S4 balance` worksheets (one row per compound, one column per stream); the closure column is zero to machine precision.

## 7. Transfer coefficients

Only the H₂SO₄ leaching fractions of bis-FMeSI (58%) and bis-FEtSI (midpoint 66.5% of 63–70%) are measured (Vo et al. 2026). All other coefficients are screening assumptions chosen to be chemically plausible: short and ultrashort chains are given greater transfer to water, longer chains greater retention in solids (Ateia et al. 2019). They are not equilibrium partition constants. Poorly constrained steps (thermal retention, organic-acid leaching, FCDI partitioning, treatment) carry broad ranges.

Selected base values (%); full low/base/high values for all compounds are in `parameters.csv`:

| Parameter | bis-FMeSI | bis-FEtSI | TFA | PFBA | PFBS | PFOA |
|---|---|---|---|---|---|---|
| Dry black-mass retention | 90 | 90 | 65 | 75 | 82 | 92 |
| Wet-water fraction (S3) | 45 | 45 | 80 | 65 | 55 | 20 |
| Thermal parent retention | 50 | 50 | 35 | 50 | 50 | 55 |
| Gas share of non-retained | 40 | 40 | 45 | 40 | 35 | 30 |
| Mineral-acid leaching | 58 | 66.5 | 85 | 55 | 45 | 20 |
| Oxalic leaching | 45 | 45 | 75 | 55 | 45 | 20 |
| Citric leaching (residue) | 55 | 55 | 75 | 60 | 55 | 30 |
| FCDI lithium channel | 20 | 20 | 40 | 30 | 25 | 10 |
| Capture | 75 | 75 | 25 | 65 | 75 | 90 |
| Regeneration | 80 | 80 | 85 | 80 | 75 | 65 |
| BDD parent conversion | 65 | 65 | 40 | 90 | 75 | 90 |

## 8. Precipitation reconstruction

Concentration ratios measured during precipitation do not give mass transfer directly, because the liquid volume changes. The fraction of parent mass remaining in the liquid is reconstructed from the cumulative concentration ratio $r_C$ and the liquid-volume ratio $r_V$, capped at one so that the step cannot create mass (`precipitation.csv`):

$$R_i = \min\!\left(1,\ \frac{C_{i,f}}{C_{i,0}} \cdot \frac{V_f}{V_0}\right) = \min(1,\ r_C\, r_V) \qquad (4)$$

The pH 11 concentration ratios (1.47 for bis-FMeSI, 1.77 for bis-FEtSI) were read from Vo et al. (2026). The base volume ratio $r_V$ = 0.55 is a hypothetical net reduction of collected liquor, not a measurement, and is varied from 0.40 to 1.00. Liquid-phase loss is labelled "precipitate or untracked diversion", not confirmed co-precipitation.

## 9. Thermal TFA formation

Meiers et al. (2025) reported TFA and precursor formation during thermal treatment of LFP black mass equivalent to 7.5–60 g per t of black mass. This is carried as a separate *formed-product* output for S2 and S3:

$$M_\mathrm{TFA,formed} = F_\mathrm{TFA} \times Y_\mathrm{BM} \qquad [\mathrm{g/t\ LIB}]$$

with $F_\mathrm{TFA}$ log-triangular (7.5, 33.75, 60 g/t BM). It is not added to the parent balance (Eq. 3), because it is formed from non-target precursors.

## 10. Treatment and water-reuse models

**Treatment train (S4).** The aqueous mass $M_\mathrm{aq}$ leaving S1 precipitation is partitioned by capture efficiency $\eta_c$, regeneration efficiency $\eta_r$ and BDD parent conversion $\eta_d$ into four endpoints:

$$M_\mathrm{eff} = M_\mathrm{aq}(1-\eta_c), \qquad M_\mathrm{ret} = M_\mathrm{aq}\,\eta_c(1-\eta_r) \qquad (5)$$

$$M_\mathrm{res} = M_\mathrm{aq}\,\eta_c\,\eta_r(1-\eta_d), \qquad M_\mathrm{conv} = M_\mathrm{aq}\,\eta_c\,\eta_r\,\eta_d \qquad (6)$$

The S4 aqueous load is $M_\mathrm{eff} + M_\mathrm{res}$.

**Process-water reuse.** For complete mixing, constant volume, a fixed new PFAS input per cycle, recycle fraction *r* and removal fraction η before reuse, the steady-state accumulation factor is

$$A = \frac{1}{1 - r(1-\eta)}, \qquad r(1-\eta) < 1 \qquad (7)$$

It illustrates potential internal accumulation, not plant dynamics.

## 11. Uncertainty analysis

| Setting | Value |
|---|---|
| Method | Monte Carlo with Latin hypercube sampling (McKay et al. 1979) |
| Runs | 20,000 |
| Random seed | 20261206 |
| Uncertain inputs | 287 |
| — partition parameters | 245 (every Parameters row whose low and high differ) |
| — feed concentrations | 19 (Inventory columns C–E) |
| — precipitation volume ratios | 2 (bis-FMeSI, bis-FEtSI) |
| — black-mass yield | 1 |
| — thermal TFA formation factor | 1 |
| Distributions | Triangular (low, base, high) for fractions, volume ratios and yield; triangular on a log scale for concentrations and TFA formation |
| Dependence | Independent sampling; a class-correlated variant changed the 5th, 50th and 95th percentiles of aqueous loads by < 2% |

Every sample is evaluated with the workbook's own formulas (Section 13), so the probabilistic results use exactly the same model as the base case. The settings, including the seed and sample sizes, are read from the `UA settings` worksheet; the sampled distributions of all 287 inputs are listed in `data/results/input_distributions.csv`.

Reported outputs per scenario: aqueous load, aqueous share of feed, solids, gas, thermal unresolved, converted, aqueous load excluding bis-FASIs, thermal TFA formation, the S4-versus-S1 reduction, and ranking probabilities (`uncertainty_summary.csv`, `ranking_probabilities.csv`).

## 12. Sensitivity analysis

**Global (Sobol).** First- and total-order Sobol indices were computed for 20 input groups: each parameter type across all compounds, the bis-FMeSI, bis-FEtSI and other-PFAS feed concentrations, the precipitation volume ratios, the black-mass yield and TFA formation. A Saltelli design with N = 4,096 base samples was used, with the Saltelli first-order estimator and the Jansen total-order estimator (Saltelli et al. 2010). Confidence intervals come from bootstrap resampling (`sobol_grouped.csv`). The sum of first-order indices is 0.96–1.00 for every output, so interactions are small.

**Local (OAT).** Each input is moved to its low and high value with all others at base, and the swing in each output is recorded (`oat_sensitivity.csv`).

**Rank correlation.** Spearman's ρ between every input and output across the Monte Carlo sample (`spearman.csv`).

**Deterministic stress bundles.** Low-aqueous and high-aqueous bundles (`Stress tests`, `S1 low` … `S4 high` worksheets) set all inputs to the end that minimises or maximises aqueous release. They bound the plausible range but are not confidence intervals.

## 13. Verification and reproducibility

The notebook `notebooks/PFAS_SFA_reproduce.ipynb` (also `code/pfas_sfa_reproduce.py`):

1. reads the workbook and translates each Excel formula in the Inventory, Parameters, Precipitation, S1–S4 balance and SFA summary sheets into vectorised Python;
2. evaluates all 4,144 numeric formula cells and confirms that they match the values stored in the workbook (no differences);
3. runs the Monte Carlo, Sobol and OAT analyses on these translated formulas;
4. checks mass closure in every run (largest error 8 × 10⁻¹⁵ g/t);
5. draws all figures and writes the results workbook and CSV files.

Software: Python 3.9+, numpy, pandas, scipy (`scipy.stats.qmc` for Latin hypercube and Sobol sampling), matplotlib, openpyxl.

---

### References cited in this document

- Ateia, M., et al. (2019). The overlooked short- and ultrashort-chain poly- and perfluorinated substances: a review. *Chemosphere* 220, 866–882.
- Harper, G., et al. (2019). Recycling lithium-ion batteries from electric vehicles. *Nature* 575, 75–86. https://doi.org/10.1038/s41586-019-1682-5
- McKay, M. D., Beckman, R. J., & Conover, W. J. (1979). A comparison of three methods for selecting values of input variables in the analysis of output from a computer code. *Technometrics* 21, 239–245.
- Meiers, E., et al. (2025). Development and evaluation of analytical strategies for the monitoring of PFAS from lithium-ion battery recycling materials. *Anal. Bioanal. Chem.* 417, 6567–6583. https://doi.org/10.1007/s00216-025-06165-8
- Qi, Z., et al. (2024). Nontarget analysis of legacy and emerging PFAS in a lithium-ion power battery recycling park. *Environ. Sci. Technol.* 58, 14530–14540. https://doi.org/10.1021/acs.est.4c03552
- Saeidi, N., et al. (2026). A two-step electrochemical approach for an efficient destruction of short-chain PFAS in water. *Chem. Eng. J.* 531, 172856. https://doi.org/10.1016/j.cej.2026.172856
- Saltelli, A., et al. (2010). Variance based sensitivity analysis of model output. *Comput. Phys. Commun.* 181, 259–270. https://doi.org/10.1016/j.cpc.2009.09.018
- Vo, P. H. N., et al. (2026). PFAS released from the metals recovery process of the lithium-ion battery black mass. *J. Hazard. Mater.* 509, 141978. https://doi.org/10.1016/j.jhazmat.2026.141978
- Wagner-Wenz, R., et al. (2023). Recycling routes of lithium-ion batteries: a critical review. *MRS Energy Sustain.* 10, 1–34. https://doi.org/10.1557/s43581-022-00053-9
- Wienkamp, K., et al. (2026a). An integrated lithium-focused recycling process for lithium-ion batteries. *Metals* 16, 1307. https://doi.org/10.3390/met16121307
- Wienkamp, K., et al. (2026b). Lithium recovery from battery recycling water via salt metathesis using flow-electrode capacitive deionization. *Desalination* 627, 119961. https://doi.org/10.1016/j.desal.2026.119961
