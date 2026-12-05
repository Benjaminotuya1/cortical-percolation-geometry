# Cortical percolation geometry

Code and derived results for the manuscript *Lesion geometry, not disease stage, governs the
percolation collapse of cortical tissue graphs: a single-cell spatial audit of 1.9 million cells
from 27 human donors*.

The central question is whether the percolation threshold of a cortical tissue graph can be read as
a disease parameter. It cannot: the threshold is fixed by graph construction and is insensitive to
Braak stage, while the geometry of cell loss decides whether collapse is possible at all.

## Headline numbers

| Quantity | Value |
|---|---|
| collapse threshold across 27 donors | 0.464 +/- 0.006 (CV 1.3%) |
| threshold vs Braak stage | Spearman rho = -0.30, p = 0.13 |
| threshold vs continuous pseudo-progression | rho = 0.01, p = 0.96 |
| threshold vs construction (k = 4 -> 12) | 0.282 -> 0.695, rho = 1.00 |
| Moran's I, synaptic deficit vs blank probes | 0.118 vs 0.044 (2.7x) |
| donor-level XGBoost, leave-one-out | rho = -0.23, R2 = -0.90, permutation p = 0.71 |
| compact lesions (12 x r = 300 um) | f_c rises to 0.644 |
| single transecting barrier | no crossing; largest component 0.50-0.51 |
| two crossed barriers | f_c = 0.030 |
| synthetic crossed cuts, L = 60 -> 240 | 0.055 -> 0.012 (slope -1.12) |
| synthetic cut width, 1 -> 16 link lengths | 0.028 -> 0.025 (no effect) |
| compact loss vs scattered, all donors | +0.189, Wilcoxon p = 6e-08, 25/26 donors up |
| crossed cuts, all donors | 27/27 collapse, median f_c = 0.040 (0.033-0.140) |
| single cut, all donors | no crossing in 18/27; unstable in the other 9 |
| threshold by layer (n = 16 donors) | L2/3 0.452, L4 0.391, L5 0.405, L6 0.418 |
| layer effect vs stage effect | within-donor spread 0.104 vs 0.026 across Braak |

## Data

SEA-AD middle temporal gyrus MERFISH, release 2024-12-11. Open, credential-free:

```
aws s3 cp --no-sign-request \
  s3://sea-ad-spatial-transcriptomics/SEAAD_MTG_MERFISH.2024-12-11.h5ad .
```

475 MB. Described at <https://brain-map.org/consortia/sea-ad>. The object is read with `h5py`
directly; loading it whole with `anndata` needs several GB of RAM and is not required.

## Running

```bash
pip install -r requirements.txt
python scripts/sp_01_meta.py        # donor and coordinate audit
python scripts/sp_02_scores.py      # per-cell programme scores (chunked read)
python scripts/sp_03_percolation.py # thresholds and removal orders, 27 donors
python scripts/sp_04_controls.py    # Moran's I, k-sweep, bootstrap intervals
python scripts/sp_05_geometry.py    # compact / barrier / crossed-barrier experiments
python scripts/sp_07_quick_shap.py  # donor table, SHAP, cell-level CV comparison
python scripts/sp_08_null.py        # label permutation null, bootstrap rank stability
python scripts/sp_09_figures.py     # figures and the statistics block
python scripts/sp_13_synthetic.py   # propositions tested on Poisson tissue, no biology
python scripts/sp_14_geometry_all.py # all four geometries in all 27 donors
python scripts/sp_15_depth.py       # per-layer thresholds from depth annotation
python scripts/sp_16_fig6.py        # Figure 6 (replication and layer dependence)
```

Roughly 95 minutes end to end on an 8-core laptop. `scripts/sp_06_attribution.py` is the
single-process version of `sp_07` + `sp_08` and is kept for reference; it is much slower.

## Design notes

**Normalisation.** The collapse curve is the largest connected component divided by the number of
*surviving* cells, not by the original population. This asks whether what remains is one object,
not how much remains.

**Why a threshold alone is not enough.** A single transecting cut splits the tissue into two halves
of nearly equal size, so the largest component settles at one half and the statistic never crosses
0.5. No threshold exists, yet the graph has already disintegrated. Always plot the curve.

**Blank probes as an empirical null.** The panel contains 40 blank probes. Scoring them exactly like
the biological programmes gives a measurement of what the panel reports when there is nothing to
report: detection artefacts, segmentation spillover, region-specific background. Every biological
statistic is reported against this null.

**Synthetic controls before biology.** `sp_13_synthetic.py` runs the entire geometry argument on
Poisson point processes, with no genes and no disease. It is a unit test for the theory: it confirmed
the bounded-lesion proposition, refuted the width dependence we had assumed for a transecting cut
(the correct scale is the link length, not the lesion width), and established that a single cut
cannot produce a crossing because the largest component settles at one half.

**Replication, not a single section.** The four geometries were run on every donor (sp_14) because one section cannot separate a property of cortex from a property of that section. Compact loss raised the threshold in 25 of 26 donors; crossed cuts collapsed all 27; the single cut failed to produce a crossing in 18 and gave an unstable one in the rest.

**Layers are not interchangeable.** Layer labels exist for 330,127 cells and 16 donors carry all four layers. Thresholds differ by layer (Friedman p = 0.001) and the within-donor spread across layers, 0.104, is four times the entire spread across Braak stages, 0.026 (sp_15).

**Donor grouping.** Coordinates fingerprint the donor: a cell-level classifier using x and y reaches
AUC 1.000 under both random and donor-grouped cross-validation. Excluding coordinates gives
0.696 (random) versus 0.669 (donor-grouped), so pseudoreplication is real but modest for this
endpoint.

## License

MIT for the code. The derived tables in `results/` are released under CC-BY-4.0.

## Follow-up analyses (paper 2 pilots)

`scripts/sp_17_vascular.py` asks whether the vasculature, traced by its own endothelial cells,
works as a built-in cut set. It does not: an endothelial-ordered attack collapses the graph at
f_c = 0.49-0.55, no cheaper than random removal (0.45-0.48), while a compact plaque-like hole
needs 0.78-0.86. Diffuse perivascular loss is ordinary thinning, not disconnection.
`results/vascular_pilot.json`, `results/seaad_vascular_fc.csv`.

`scripts/sp_18_mincut.py` and `scripts/sp_19_mincut_all.py` price the cheapest disconnection with a
global minimum cut, the second across all 27 donors at three patch sizes. Median cost is 31 cells out
of 6,000 (0.52%, 48 links); the price falls as 1/L (log-log slope -0.52), and the cut sits at the
geometric waist of the section. `results/mincut_pilot.json`, `results/seaad_mincut_all.csv`,
`results/mincut_stats.json`.

Donor-level vascular pathology does not move the threshold: CAA score rho = -0.27 (p = 0.17),
arteriolosclerosis +0.03, microinfarct count +0.23 (p = 0.24), Thal phase +0.01.

## Paper 2: the price of disconnection

`paper2/` holds the full analysis for the companion manuscript *The price of disconnection: severity
of a cortical lesion is set by the length it severs, not by the mass it removes*. Paper 1 asked how
much tissue can be lost before cortex falls apart (tolerance, answered by the random-removal
threshold). Paper 2 asks the dual question: how little must be removed to divide it (severance,
answered by an exact minimum cut).

```
python paper2/scripts/p2_02_price_profile.py   # 27 donors x 5 cut positions, exact min cut
python paper2/scripts/p2_03_sweep.py           # mass-matched geometry sweep, 5 donors
python paper2/scripts/p2_04_sensitivity.py     # k = 4, 6, 8
python paper2/scripts/p2_05_figures.py         # Figures 1-6
python paper2/scripts/p2_06_scaling.py         # price vs section size, 3k / 6k / 12k cells
python paper2/scripts/p2_07_manuscript.py      # manuscript docx from the derived tables
python paper2/scripts/p2_08_docs.py            # supplementary information and cover letter
python paper2/scripts/p2_09_extra.py           # disc sweep to 46%, Delaunay graph
python paper2/scripts/p2_09b_radius.py         # radius graph matched to mean degree 6
python paper2/scripts/p2_09c_threeD.py         # pseudo-3D block: rod vs sheet
python paper2/scripts/p2_10_fig7.py            # Figure 7
python paper2/scripts/p2_11_fullres.py        # exact cut on the un-thinned sections (Table S12)
```

| Quantity | Value |
|---|---|
| price of severance, 27 donors, n = 6,000 | 1.02% of cells (IQR 0.81-1.11%), 61 cells, 144 links |
| price on the un-thinned sections, n = 12,496-203,040 | 0.31% of cells (IQR 0.22-0.35%), 152 cells, 3.3-fold cheaper than at n = 6,000 |
| after the cut | largest component 0.798, isolated fragment 0.202 |
| same mass, random deletion | largest component 1.000 |
| same mass, compact disc | 1.000 at every mass to 46%, i.e. to the random threshold |
| price on a Delaunay graph (degree 6) | 1.30% |
| price on a radius graph matched to degree 6 | 0.77% (r = 97-166 um) |
| 3D block, cylinder removing 5.0% | largest component 0.998 (0.985-1.000) |
| 3D block, sheet removing 7.5% / 7.7% | 0.504 / 0.552, clean bipartition |
| random-removal threshold of the same graphs | 46.4% (paper 1) |
| ratio severance : random | 34-64 fold (median 45) |
| price at five cut positions | 1.28 / 1.32 / 1.23 / 1.20 / 1.12 %, 1.18-fold span |
| traversing band collapses at | 2.8% of cells (2.1-5.7 across donors) |
| half-length band of the same width | 1.000 up to 16% of cells |
| widening a traversing band, 200 -> 800 um | 0.5004 -> 0.5002, no effect |
| price vs section size, 3k / 6k / 12k | 1.80 / 1.12 / 0.83 %, slope -0.56 |
| cut elongation, thickness, spacing ratio | 38.5 : 1, 72 um, 1.06 |
| k = 4 / 6 / 8 | 0.82 / 1.17 / 1.35 %, ratio to random stable |
| price per unit length of barrier | 61 cells over 11.6 mm = 5.3 cells per mm |

**Design note: why the cut must be balanced.** A global min cut between the two margins of a section
does not divide the tissue; it shaves the cheapest corner (0.52% of cells, 9% stranded). The physical
quantity of interest is a cut that separates two comparable blocks, so terminals are placed on either
side of a quantile along the principal axis and given capacity 10^5, which forces every cut through
tissue. Only then does the price describe a lesion that divides a column of cortex from its
neighbours. Both numbers are reported: the unbalanced one in `results/seaad_mincut_all.csv`, the
balanced one in `results/p2_price_profile.csv`.

