# Model revisions and assumptions (version 4)

The first version of the substance flow model was reviewed before the uncertainty analysis. Six problems were found. Each was corrected with an explicit, conservative assumption. The corrections leave the **base case unchanged**, because they act on input ranges or on conditions the base case does not reach, but they change the uncertainty results substantially. Every edited cell is listed, with its previous and new content, in the `Change log` worksheet (`data/model/change_log.csv`).

| # | Problem in version 1 | Correction and assumption adopted | Effect |
|---|---|---|---|
| 1 | The precipitation reconstruction created PFAS mass whenever the concentration ratio times the volume ratio exceeded one. This happened in 81% of Monte Carlo runs for S1, S2 and S4 (S1 apparent gain up to 1.72 g/t at the 95th percentile). | The retained liquid fraction is capped at one: R = min(1, r_C × r_V) (Methodology, Eq. 4). The S3 bis-FASI retention uses the same capped ratio. The "apparent gain" columns are set to zero. | Apparent gain is zero in every run; the upper tail of the S1, S2 and S4 aqueous loads is reduced. |
| 2 | Feed concentration bounds mixed black-mass and crushed-powder sources (the PFOA high value was 129 times the base). | Bounds from black-mass studies only: PFOA 0.1–1 µg/kg and PFBS 6–7 µg/kg (high values 1.0 and 7.0). Crushed-powder values are kept for compounds without black-mass data. | Inventory ranges are internally consistent. |
| 3 | The bis-FMeSI mineral-acid leaching range used an HCl measurement in a sulfuric-acid route. | Range set to 0.53–0.63, i.e. ±0.05 around the measured H₂SO₄ value of 0.58. Acid choice is treated as a scenario, not as uncertainty. | Leaching uncertainty reflects the route actually modelled. |
| 4 | Dry black-mass retention had a single value and was stored in two places (Inventory and Parameters) that could drift apart. | Range of ±0.05 around each base value (maximum 0.98). The Inventory sheet now reads retention from Parameters. | Retention uncertainty propagates to the feed, dust and other solids. |
| 5 | The black-mass yield came from a wet route and was applied to all routes without a range. | Triangular distribution 0.40–0.49–0.55 kg/kg LIB. | Absolute loads carry yield uncertainty (total-order Sobol index 0.02–0.04). |
| 6 | Thermal TFA formation was shown only as a side calculation. | Carried as a formed-product output for S2 and S3: 7.5–33.75–60 g/t black mass (log-triangular, Meiers et al. 2025) × black-mass yield. Not added to the parent balance. | Formation can be compared directly with parent gas transfer (formation larger in 99.7% of runs). |

## Values that remain assumptions

The following inputs are not measured and should be replaced if better data become available. All are editable in the workbook (blue cells in `Parameters`, `Inventory`, `Precipitation` and `UA settings`).

- All transfer coefficients except the H₂SO₄ leaching of bis-FMeSI and bis-FEtSI.
- The final liquid-volume ratio during precipitation (base 0.55, range 0.40–1.00).
- The nominal TfNH₂ black-mass concentration (0.1 µg/kg).
- Treatment efficiencies (capture, regeneration, BDD conversion) for saline recycling streams; the Saeidi et al. (2026) data were obtained for cleaner matrices.
- Independence of inputs in the Monte Carlo analysis (a class-correlated variant changed the key percentiles by less than 2%).

## Provenance notes in the workbook

Some free-text provenance notes in the `Inventory` worksheet predate these revisions (for example, the PFOA note still mentions the powder proxy in the upper bound). Where a note and the change log disagree, the change log and the cell values are correct.
