# The Fate of Per- and Polyfluoroalkyl Substances (PFAS) in Lithium-Ion Battery Recycling

**A Substance Flow Analysis and Evaluation of Mitigation Strategies: dataset, model and reproducible code**

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/judebebo32/pfas-lib-recycling-sfa/blob/main/notebooks/PFAS_SFA_reproduce.ipynb)
![Data licence: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-blue)
![Code licence: MIT](https://img.shields.io/badge/code-MIT-green)

This repository holds the data, model and code behind the study *The Fate of Per- and Polyfluoroalkyl Substances (PFAS) in Lithium-Ion Battery Recycling: A Substance Flow Analysis and Evaluation of Mitigation Strategies*. It contains the literature data that were compiled, the substance flow model as a working Excel workbook, the uncertainty and sensitivity results, and a notebook that rebuilds every number and figure of the study from the workbook. The manuscript itself is not part of this repository.

---

## Contents

1. [Why this study](#1-why-this-study)
2. [What we are trying to do](#2-what-we-are-trying-to-do)
3. [The four recycling configurations](#3-the-four-recycling-configurations)
4. [Approach in brief](#4-approach-in-brief)
5. [Model outputs at a glance](#5-model-outputs-at-a-glance)
6. [Repository structure](#6-repository-structure)
7. [Reproducing the analysis](#7-reproducing-the-analysis)
8. [Data sources](#8-data-sources)
9. [Assumptions and limitations](#9-assumptions-and-limitations)
10. [How to cite](#10-how-to-cite)
11. [Licence and contact](#11-licence-and-contact)

Further documentation: [Methodology](docs/METHODOLOGY.md) · [Data dictionary](docs/DATA_DICTIONARY.md) · [Model revisions and assumptions](docs/MODEL_REVISIONS.md)

---

## 1. Why this study

Lithium-ion batteries (LIBs) contain fluorinated chemicals by design. PVDF binders, fluorinated electrolyte salts and additives, separator coatings and, in some cells, bis(perfluoroalkanesulfonyl)imides (bis-FASIs) used as electrolyte components are all part of a modern cell. As battery recycling scales up to meet circular-economy targets, the question of where these substances go during recycling becomes practical: recycling plants crush, heat, leach and precipitate battery materials, and each step can move PFAS into dust, solids, gas, process liquors or wastewater.

Field studies have already detected PFAS around battery recycling facilities, and laboratory studies have measured PFAS release during black-mass leaching and thermal treatment. What has been missing is a **process-level mass balance** that follows individual PFAS from the battery feed to every outlet of a recycling plant, compares alternative process routes on the same basis, and tests whether dedicated treatment can reduce what reaches water.

## 2. What we are trying to do

The study answers four questions:

| # | Question | How it is addressed |
|---|----------|--------------------|
| Q1 | Which PFAS occur at battery recycling sites, and in which matrices? | Descriptive statistics and composition profiles of published field data (16 targeted PFAS in soil, dust, sediment, wastewater and crushed battery powder). |
| Q2 | How much of each PFAS enters a recycling plant with 1 t of spent batteries? | A synthetic reference inventory of 19 PFAS built from black-mass measurements and retention fractions. |
| Q3 | Where do these PFAS go in different recycling routes? | A compound-specific substance flow analysis (SFA) of four process configurations, with a closed mass balance for every compound and route. |
| Q4 | How robust are the conclusions, and which mitigation measures matter most? | Monte Carlo uncertainty analysis (20,000 runs, 287 inputs), grouped Sobol sensitivity indices, one-at-a-time sensitivity, an end-of-pipe treatment train and a process-water reuse model. |

The intended users are researchers working on PFAS and battery recycling, process designers who need to know which unit operations control PFAS release, and regulators who need to know which numbers are measured and which are assumed. **Every value in the dataset is labelled as measured, reconstructed or assumed**, and the workbook keeps the original units, qualifiers and sources.

## 3. The four recycling configurations

![Process flowsheets of the four recycling configurations](docs/images/flowsheets.png)

*White boxes are unit operations, hatched boxes recovered products and coloured tags the terminal PFAS destinations tracked by the mass balance. Every configuration starts from 1 t of electrically discharged spent LIBs.*

| ID | Configuration | Why it was included |
|----|---------------|---------------------|
| **S1** | Dry shredding and separation → H₂SO₄ leaching → sequential precipitation | A widely used hydrometallurgical route; the reference case. |
| **S2** | S1 with thermal conditioning of the black mass before leaching | Isolates the effect of thermal pretreatment, which opens gas-phase and transformation pathways (for example TFA formation). |
| **S3** | Wet shredding → flow-electrode capacitive deionisation (FCDI) and Li₂CO₃ precipitation on the water side; thermal conditioning → oxalic and citric acid leaching → mixed oxalate precipitation on the solids side | Represents the emerging lithium-first wet route, which deliberately moves electrolyte-derived species into process water early. |
| **S4** | S1 followed by electrosorptive capture, adsorbent regeneration and boron-doped diamond (BDD) oxidation | Tests whether end-of-pipe capture and destruction can offset the aqueous release of the reference route. |

Comparing S2, S3 and S4 with S1 isolates the effect of thermal pretreatment, an early water route and dedicated treatment, respectively. Pyrometallurgical smelting and direct recycling were not modelled because no compound-specific PFAS partitioning data exist for them.

## 4. Approach in brief

A full description, with equations, is in [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

1. **Literature compilation.** Peer-reviewed studies up to December 2026 reporting PFAS concentrations, transfer fractions, process inventories or treatment performance for LIBs and LIB recycling were screened. Values are stored with their original units, qualifiers and locators (`data/raw/`).
2. **Occurrence and composition.** Detection frequency, summary statistics and relative composition were calculated for the 16 targeted PFAS of Qi et al. (2024) across ten sample columns. Solid (ng/g) and aqueous (ng/L) concentrations are never pooled.
3. **Feed inventory.** Nineteen PFAS (the 16 targets plus bis-FMeSI, bis-FEtSI and TFA) were given a feed mass per tonne of batteries from black-mass concentrations, black-mass yield and dry-retention fractions.
4. **Substance flow analysis.** Each unit operation splits its incoming mass among mutually exclusive outlets with conditional transfer coefficients that sum to one. Mass balance closes for every compound and route (largest error in any Monte Carlo run: 8 × 10⁻¹⁵ g/t).
5. **Uncertainty and sensitivity.** 20,000 Latin hypercube samples of 287 uncertain inputs were run through the workbook's own formulas; grouped first- and total-order Sobol indices (Saltelli design, N = 4,096) and one-at-a-time swings identify the controlling inputs.
6. **Mitigation.** S4 partitions the aqueous load into capture effluent, adsorbent retained, BDD residual and parent converted; a steady-state model gives the accumulation factor A = 1/[1 − r(1 − η)] for process-water reuse with recycle fraction r and removal fraction η.

## 5. Model outputs at a glance

All loads are grams of parent PFAS per tonne of spent LIBs (sum of 19 compounds; feed = 8.63 g/t in the base case). Monte Carlo values are medians with 5th–95th percentiles. Full tables are in `data/results/`.

| Output | S1 | S2 | S3 | S4 |
|---|---|---|---|---|
| Aqueous load, base case | 3.68 | 1.85 | 5.37 | 1.72 |
| Aqueous load, Monte Carlo | 5.29 (3.36–10.07) | 2.63 (1.26–5.51) | 7.04 (4.55–13.32) | 2.47 (1.41–4.83) |
| Aqueous share of feed (%) | 48 (36–55) | 23 (12–36) | 63 (50–74) | 22 (15–29) |
| Aqueous load without bis-FASIs | 0.085 (0.040–0.179) | 0.045 (0.019–0.105) | 0.153 (0.074–0.319) | 0.063 (0.029–0.136) |
| Gas / condensate (parent) | – | 1.98 (0.89–4.36) | 1.08 (0.46–2.45) | – |
| TFA formed during thermal treatment | – | 12.6 (5.3–22.7) | 12.6 (5.3–22.7) | – |

Key probabilistic comparisons (share of the 20,000 runs):

- S4 releases less to water than S1 in **100%** of runs; the median reduction is **53% (41–66%)**.
- S2 releases less to water than S1 in **100%** of runs; S3 releases the most in **95%** of runs.
- S2 and S4 cannot be separated (S4 < S2 in 59% of runs).
- Thermal TFA formation exceeds parent gas transfer in S2 in **99.7%** of runs.

Main controlling inputs (total-order Sobol indices): the bis-FMeSI feed concentration dominates the absolute aqueous load in every route (0.55–0.86); thermal retention matters in S2 (0.41); capture efficiency (0.55) and BDD parent conversion (0.38) control the S4 benefit.

## 6. Repository structure

```
pfas-lib-recycling-sfa/
├── README.md                     this page
├── CITATION.cff                  citation metadata
├── LICENSE                       MIT licence (code)
├── LICENSE-DATA.md               CC BY 4.0 licence (data) and third-party data notice
├── requirements.txt              Python packages for local runs
├── data/
│   ├── model/
│   │   ├── PFAS_LIB_SFA_model_v4.xlsx    the complete model workbook (formulas live)
│   │   └── *.csv                         one CSV per model worksheet (values only)
│   ├── raw/
│   │   └── *.csv                         literature data as extracted (original units)
│   └── results/
│       ├── PFAS_SFA_v4_uncertainty_results.xlsx
│       └── *.csv                         Monte Carlo, Sobol, OAT and Spearman results
├── notebooks/
│   └── PFAS_SFA_reproduce.ipynb  Colab notebook: rebuilds all numbers and figures
├── code/
│   └── pfas_sfa_reproduce.py     the same code as a plain Python script
└── docs/
    ├── METHODOLOGY.md            methods, equations and parameter choices
    ├── DATA_DICTIONARY.md        every file and column explained
    ├── MODEL_REVISIONS.md        corrections made to the first model version
    └── images/flowsheets.png
```

The workbook is the primary dataset. The CSV files are value-only exports of its worksheets for readers who do not use Excel; if they ever disagree, the workbook is authoritative.

## 7. Reproducing the analysis

**In Google Colab (no installation).** Click the *Open in Colab* badge at the top, then *Runtime → Run all*. The notebook downloads the workbook from this repository (if it cannot, it asks you to upload `data/model/PFAS_LIB_SFA_model_v4.xlsx`), evaluates all 4,144 formula cells and checks them against the stored values, runs the uncertainty and sensitivity analyses, draws all figures and offers a zip of the outputs. A run takes one to two minutes.

**On your own computer.**

```bash
git clone https://github.com/judebebo32/pfas-lib-recycling-sfa.git
cd pfas-lib-recycling-sfa
pip install -r requirements.txt
python code/pfas_sfa_reproduce.py        # or open notebooks/PFAS_SFA_reproduce.ipynb
```

Outputs are written to `outputs/`. The random seed (20261206), the number of Monte Carlo runs and the Sobol sample size are set in the `UA settings` worksheet, so changing them there changes the analysis without editing code.

**Changing assumptions.** Edit a low, base or high value in the `Parameters` or `Inventory` worksheet (blue cells), save the workbook and rerun the notebook. The base case is recalculated by Excel; the uncertainty ranges are read by the notebook. The `Figure guide` worksheet lists the cell ranges behind every figure panel.

## 8. Data sources

The quantitative anchors come from the following studies; the `References` and `Model sources` worksheets give the exact table, figure or section used for each value.

| Source | Used for |
|---|---|
| Qi et al. (2024) *Environ. Sci. Technol.* 58, 14530. [doi:10.1021/acs.est.4c03552](https://doi.org/10.1021/acs.est.4c03552) | Field occurrence of 16 PFAS at a recycling park; crushed-powder proxy for compounds without black-mass data |
| Vo et al. (2026) *J. Hazard. Mater.* 509, 141978. [doi:10.1016/j.jhazmat.2026.141978](https://doi.org/10.1016/j.jhazmat.2026.141978) | Black-mass bis-FASI concentrations; H₂SO₄ leaching fractions; precipitation concentration ratios |
| Meiers et al. (2025) *Anal. Bioanal. Chem.* 417, 6567. [doi:10.1007/s00216-025-06165-8](https://doi.org/10.1007/s00216-025-06165-8) | PFBS and TFA in black mass; thermal TFA and precursor formation |
| Wienkamp et al. (2026) *Metals* 16, 1307. [doi:10.3390/met16121307](https://doi.org/10.3390/met16121307) | Black-mass yield; lithium-first wet route (S3) |
| Wienkamp et al. (2026) *Desalination* 627, 119961. [doi:10.1016/j.desal.2026.119961](https://doi.org/10.1016/j.desal.2026.119961) | FCDI lithium recovery from recycling water (S3) |
| Guelfo et al. (2024) *Nat. Commun.* 15, 5548. [doi:10.1038/s41467-024-49753-5](https://doi.org/10.1038/s41467-024-49753-5) | bis-FASI inventories in battery components |
| Saeidi et al. (2026) *Chem. Eng. J.* 531, 172856. [doi:10.1016/j.cej.2026.172856](https://doi.org/10.1016/j.cej.2026.172856) | Electrosorption and BDD oxidation concept (S4) |
| McKay et al. (1979) *Technometrics* 21, 239; Saltelli et al. (2010) *Comput. Phys. Commun.* 181, 259 | Latin hypercube sampling; Sobol estimators |

Further context studies (Shojaei et al. 2025; Chen et al. 2025; Ge et al. 2026; Rensmo et al. 2023; Buchmann et al. 2026; Tawalbeh et al. 2026; Wang et al. 2025) are listed with DOIs in `data/raw/references.csv`.

## 9. Assumptions and limitations

- **Transfer coefficients are mostly assumptions.** Only the H₂SO₄ leaching fractions of bis-FMeSI (58%) and bis-FEtSI (63–70%) are measured. All other coefficients are screening values chosen to reflect known chain-length-dependent mobility, and they carry broad ranges in the uncertainty analysis.
- **The inventory is synthetic.** It combines black-mass data from different studies and chemistries; it represents no particular battery type or plant.
- **Parent compounds only.** Fluoropolymers, unidentified PFAS and non-PFAS fluorinated salts (LiPF₆, LiFSI) are excluded. "Parent converted" in S4 is parent-equivalent disappearance, not measured defluorination.
- **Aqueous outlets are not necessarily discharges.** In S3 especially, aqueous mass includes valuable lithium-bearing process liquors.
- **Thermal TFA formation is extrapolated** from one LFP study and is reported separately from the parent balance.
- **The water-reuse model is idealised** (complete mixing, constant volume, steady state).

See [docs/MODEL_REVISIONS.md](docs/MODEL_REVISIONS.md) for the corrections made after review of the first model version and the assumption adopted for each.

## 10. How to cite

If you use this dataset or code, please cite the associated article (details will be added on publication) and this repository. Citation metadata are in [`CITATION.cff`](CITATION.cff); GitHub shows a *Cite this repository* button built from it. A permanent DOI can be minted by archiving a release on Zenodo.

## 11. Licence and contact

- Code (`code/`, `notebooks/`): MIT licence, see [`LICENSE`](LICENSE).
- Compiled data, model workbook and results (`data/`, `docs/`): Creative Commons Attribution 4.0, see [`LICENSE-DATA.md`](LICENSE-DATA.md). Values extracted from published studies remain the findings of their authors; cite the original sources listed above when you reuse them.

Questions and corrections: please open an issue in this repository or contact Jude A. Okolie.
