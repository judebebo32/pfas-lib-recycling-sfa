# Data dictionary

All masses in the model are **grams of parent compound per tonne of spent lithium-ion batteries (g/t LIB)** unless stated otherwise. Fractions are between 0 and 1. In the CSV exports the first three rows of each worksheet (title, note, blank) are kept, so the column header is on **row 4**; the results CSVs written by the notebook have the header on row 1.

The workbook `data/model/PFAS_LIB_SFA_model_v4.xlsx` is authoritative; the CSV files are value-only exports of its worksheets.

## Abbreviations

| Abbreviation | Meaning |
|---|---|
| LIB | Lithium-ion battery |
| BM | Black mass (the fine electrode-material fraction after shredding) |
| bis-FASI | Bis(perfluoroalkanesulfonyl)imide; here bis-FMeSI (bis(trifluoromethanesulfonyl)imide, TFSI) and bis-FEtSI (bis(pentafluoroethanesulfonyl)imide) |
| TFA | Trifluoroacetic acid |
| TFMS | Trifluoromethanesulfonic acid |
| TfNH₂ | Trifluoromethanesulfonamide |
| FOSA | Perfluorooctane sulfonamide |
| PFCA / PFSA | Perfluoroalkyl carboxylic / sulfonic acid |
| FCDI | Flow-electrode capacitive deionisation |
| BDD | Boron-doped diamond (electrochemical oxidation) |
| ND | Not detected |
| A (evidence column) | Analyst assumption, not a measured value |
| V/V0, r_V | Final-to-initial liquid volume ratio |
| C/C0, r_C | Final-to-initial concentration ratio |

## `data/raw/` — literature data as extracted

| File | Content | Key columns |
|---|---|---|
| `qi_raw.csv` | Targeted concentrations of 16 PFAS from Qi et al. (2024), Table 1, ND kept as text | PFAS; Soil S1–S6, Soil mean, Dust, Sediment, Crushed powder (ng/g); Wastewater (ng/L) |
| `other_raw.csv` | Other occurrence data (battery components, cells, binders, environmental samples) | Source ID, Compound/group, Stage, Sample, Low/value, High/value, Reported unit, Statistic/qualifier, Locator, Interpretation, Source DOI |
| `transfer_raw.csv` | Reported transfer fractions (leaching) | Compound, Operation, Fraction low/high, Evidence type, Conditions, Locator, Source DOI |
| `process_raw.csv` | Process inventories (yields, volumes, solid loadings) | Source, Stage, Parameter, Low/value, High/value, Unit, Feed or basis, Locator, Notes, DOI |
| `evidence_by_stage.csv` | Which PFAS classes have evidence at which process stage | Stage, PFAS class, Representative analytes, Evidence status, Route relevance, Source ID, Scope |
| `additional_evidence.csv` | Further literature observations kept as context | Source ID, Sample/stage, Analyte/class, Value low/high, Unit, Evidence type, Interpretation, URL, Locator |
| `literature_ranges.csv` | Cross-study reported observations by compound and stage (not pooled) | Compound, Stage, Sample, Low/value, High/value, Unit, Qualifier, DOI |
| `references.csv` | Source register with the use of each reference | ID, Citation, Title, Use, DOI, Landing page, Access and extraction |
| `model_sources.csv` | Exact locators of the values used as model anchors | ID, Citation, Locator, Data/limitation, URL |

Source IDs used across files: Q = Qi et al. 2024; V = Vo et al. 2026; M = Meiers et al. 2025; W = Wienkamp et al. 2026; G = Guelfo et al. 2024; S = Shojaei et al. 2025; C = Chen et al. 2025; A = analyst assumption (full list in `references.csv`).

## `data/model/` — model worksheets

| File | Content |
|---|---|
| `PFAS_LIB_SFA_model_v4.xlsx` | Complete model with live formulas (39 worksheets) |
| `occurrence_stats.csv` | Detection frequency and detected-only statistics per sample (Analysis 1) |
| `profiles.csv` | Share of each compound in the detected sum per sample (Eq. 1) |
| `class_shares.csv` | Class shares per sample |
| `inventory.csv` | Feed inventory: low/base/high BM concentration (µg/kg BM), dry retention, base feed (g/t LIB), provenance |
| `parameters.csv` | Conditional transfer coefficients per compound and parameter type: low, base, high, evidence/rationale (A = assumption) |
| `precipitation.csv` | Precipitation reconstruction: pH, C/C0, V/V0, retained fraction M/M0, net diversion |
| `s1_balance.csv` … `s4_balance.csv` | Base-case substance flow balance, one row per compound (see stream columns below) |
| `s1_low.csv` … `s4_high.csv` | The same balances for the low- and high-aqueous deterministic stress bundles |
| `stress_tests.csv` | Totals of the stress bundles per scenario |
| `sfa_summary.csv` | Terminal fate per scenario (feed, aqueous, solids/diverted, unresolved, gas, converted, closure error) and per class and compound |
| `measured_anchor.csv` | Independent leaching-only anchor for 1 t of black mass (Vo et al.) |
| `thermal_overlay.csv` | Thermal TFA + precursor formation (g/t BM and g/t LIB) |
| `compound_sankeys.csv` | Source–target–mass edge tables for Sankey diagrams |
| `ua_settings.csv` | Settings read by the notebook: extra uncertain inputs, number of runs, Sobol sample size, random seed |
| `change_log.csv` | Every cell edited in version 4: sheet, cell, previous content, new content, reason |

### Stream columns of the balance sheets

| Column | Meaning |
|---|---|
| Feed g | Feed mass from the inventory |
| Discharge water | PFAS to electrical-discharge water (zero by definition) |
| Dust, Other solids | Mechanical-separation losses |
| Wet process water | Mass moved to water by wet shredding (S3) |
| BM parent | Parent mass in black mass |
| Thermal retained, Gas/condensate, Thermal unresolved | Split of black-mass parent in thermal conditioning (S2, S3) |
| Leach 1 liquid / residue | First leaching step (H₂SO₄ in S1/S2/S4; oxalic acid in S3) |
| Leach 2 liquid, Final leach residue | Second leaching step (citric acid in S3) |
| Precip apparent gain | Mass apparently created in precipitation; zero in version 4 |
| Precip/cake/untracked | Liquid-phase loss during precipitation |
| Post recovery liquid | Liquor after metal recovery |
| FCDI LiOH stream, FCDI reject | FCDI outlets (S3) |
| Li product/cake, Li mother liquor | Li₂CO₃ precipitation outlets (S3) |
| Aqueous before treatment … Parent converted equiv | Treatment-train streams (S4; Eqs. 5–6) |
| Total aqueous parent, Total solid-associated, Unresolved thermal, Total gas, Total parent converted | Terminal fate used in all summaries |
| Balance error | Feed minus all terminal outlets (zero to machine precision) |

## `data/results/` — uncertainty and sensitivity results

| File | Columns | Content |
|---|---|---|
| `PFAS_SFA_v4_uncertainty_results.xlsx` | — | All results tables below in one workbook |
| `uncertainty_summary.csv` | output, base case, p5, p25, median, p75, p95, mean | Monte Carlo summary of 33 outputs (20,000 runs) |
| `ranking_probabilities.csv` | comparison, probability | Share of runs in which each scenario comparison holds |
| `sobol_grouped.csv` | output, input_group, first_order, total_order, total_order_ci_lo, total_order_ci_hi | Grouped Sobol indices with bootstrap 95% CI |
| `oat_sensitivity.csv` | output, input, group, low, base, high, output_at_low, output_base, output_at_high, swing | One-at-a-time swings for every input and output |
| `spearman.csv` | output, input, spearman_rho | Rank correlation between each input and output |
| `input_distributions.csv` | lo, mode, hi, scale, group, label, compound, cell | The 287 sampled inputs: bounds, mode, linear or log scale, group and source cell |
| `workbook_ua_results.csv`, `workbook_sobol_results.csv`, `workbook_oat_results.csv` | — | Copies of the result worksheets stored in the model workbook |
| `PFAS_results_treatment_placement_and_stages.xlsx` | — | Results of the additional analyses in one workbook: sheet `Stage balance` (= `stage_balance.csv`) and sheet `Treatment placement S3` (= `treatment_placement_s3.csv`) |
| `stage_balance.csv` | Scenario, Stage, Stream, Base case (g/t LIB), MC median, MC 5th pct, MC 95th pct, Note | Manuscript Table 4: for each unit operation of S1–S4, the parent input, mass formed, mass to water, gas, solids or product, unresolved or converted, and passed to the next stage. "Formed" is thermal TFA + precursor formation potential (not parent PFAS) or the capped precipitation gain (zero); "not modeled" where the model has no formation term |
| `treatment_placement_s3.csv` | Output, Base case, MC median, MC 5th pct, MC 95th pct | Manuscript Table 7: treatment at points P1–P6 within S3 and the lithium balance of the route (names below) |
| `compound_resolution.csv` | scenario, compound, quantity, base_class_uniform, base_gradient, mc_median/p5/p95 for each model | Within-class chain-length gradient test: aqueous share of feed per compound (and the total aqueous load in the TOTAL rows) under class-uniform coefficients and with the gradient |

These three CSV files are written by the scripts in `code/additional_analyses/` (run `python code/additional_analyses/run_all.py`); the scripts reproduce the workbook values exactly.

### Output names

`S# aqueous` (g/t), `S# aqueous fraction` (share of feed), `S# solids`, `S# gas`, `S# unresolved thermal`, `S# converted`, `S# aqueous non-bis-FASI` (aqueous load excluding bis-FMeSI and bis-FEtSI), `S# thermal TFA formation` (formed TFA, not parent), `S4 vs S1 aqueous reduction` (fraction).

### Output names in `treatment_placement_s3.csv`

Treatment points: `P1` process water before FCDI, `P2` FCDI reject, `P3` Li₂CO₃ mother liquor, `P4` oxalic leachate before Li₂CO₃ precipitation, `P5` combined lithium-depleted water (all S3 water after lithium recovery), `P6` P1 + P5.

`P# aqueous` (g/t, aqueous parent PFAS after treatment), `P# removed` (g/t), `P# reduction` (fraction of the untreated S3 aqueous load), `P# converted` (parent converted by BDD, g/t), `P# adsorbent` (retained on spent adsorbent, g/t), `P# inflow` (PFAS entering treatment, g/t), `P# Li through` (lithium passing through treatment, g Li/t LIB), `P# Li lost` (recovered lithium lost by co-removal, g Li/t LIB), `P# Li loss %` (share of recovered lithium), `P# Li product PFAS` (g/t in Li₂CO₃ from process water), `P# Li2CO3 mg/kg` (model-implied PFAS concentration in that Li₂CO₃), `P# eta recirc` (fraction of recirculated PFAS removed before reuse), `P# A` (steady-state accumulation factor). Untreated references: `S3 aqueous`, `S3 Li2CO3 PW mg/kg`, `S3 A`, the S3 stream loads (`S3 process water`, `S3 FCDI reject`, `S3 mother liquor`, `S3 oxalic leachate`, `S3 post-recovery liquor`), lithium flows (`Li recovered`, g Li/t LIB; `Li2CO3 PW kg/t`, `Li2CO3 BM kg/t`), the sampled recycle fraction `r`, `S3 BM-route Li2CO3 mg/kg if diverted` (side check: PFAS in leachate-route Li₂CO₃ if the process-water diversion coefficients applied there), and `S1/S2/S4 aqueous` (Monte Carlo only) for comparison.
