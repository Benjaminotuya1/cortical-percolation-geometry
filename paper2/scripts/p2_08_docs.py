# -*- coding: utf-8 -*-
"""Paper 2 - supplementary information + cover letter."""
import os
import pandas as pd, numpy as np
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

WRK = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
OUT = r"C:\Users\otuya\OneDrive\Documents\001_manuscrip writing\Disconnection_Price"
os.makedirs(OUT, exist_ok=True)

prof = pd.read_csv(os.path.join(WRK, "p2_price_profile.csv"))
sw = pd.read_csv(os.path.join(WRK, "p2_sweep.csv"))
sens = pd.read_csv(os.path.join(WRK, "p2_sensitivity.csv"))
sca = pd.read_csv(os.path.join(WRK, "p2_scaling.csv"))

def mkd(big=False):
    d = Document()
    s = d.styles["Normal"]; s.font.name = "Times New Roman"
    s.font.size = Pt(11 if big else 9.5)
    s.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    p = s.paragraph_format
    p.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.space_after = Pt(4)
    for sec in d.sections:
        sec.left_margin = sec.right_margin = Inches(0.9 if not big else 1.0)
        sec.top_margin = sec.bottom_margin = Inches(0.9 if not big else 1.0)
    return d

def para(d, text, size=None, bold=False, align="just", before=0, after=4):
    p = d.add_paragraph()
    p.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    p.paragraph_format.space_before = Pt(before); p.paragraph_format.space_after = Pt(after)
    r = p.add_run(text); r.bold = bold; r.font.name = "Times New Roman"
    r.font.size = Pt(size) if size else d.styles["Normal"].font.size
    return p

def tbl(d, headers, rows, caption, note="", fs=8, widths=None):
    if caption:
        para(d, caption, size=9, bold=False, align="left", before=8, after=2)
    t = d.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(fs); r.font.name = "Times New Roman"
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(fs); r.font.name = "Times New Roman"
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    if note:
        para(d, note, size=8, after=8)

# ------------------------------------------------------------------ SI
d = mkd()
para(d, "Supplementary Information", size=15, bold=True, align="center", after=2)
para(d, "The price of disconnection: severity of a cortical lesion is set by the length it "
        "severs, not by the mass it removes", size=11, bold=True, align="center", after=2)
para(d, "Benjamin Goodluck Otuya", size=10, align="center", after=14)

para(d, "S1. Data and preprocessing", size=11, bold=True, align="left", before=6, after=3)
para(d, "The analysis uses the SEA-AD middle temporal gyrus MERFISH release. For each donor the release "
        "provides segmented cell centroids in micrometres together with per-cell metadata. We retained all "
        "cells with coordinates inside the tissue mask, with no filtering on transcript counts, so that the "
        "graph represents the tissue as segmented rather than a selected subset. Table S1 summarises the "
        "cohort. Two donors (12,496 and 13,427 cells) are below one fifth of the median cell count; they are "
        "retained because their sections have the same physical extent and their prices fall inside the "
        "cohort range, but excluding them changes the median price by less than 0.03 percentage points.")

meta = pd.read_parquet(os.path.join(WRK, "seaad_cells.parquet")).groupby("donor").size()
rows = [[k, f"{v:,}"] for k, v in meta.sort_values(ascending=False).items()]
tbl(d, ["Donor", "Cells segmented"], rows,
    "Table S1. Cells per donor in the SEA-AD MTG MERFISH release used here (sum 1,887,729 cells, 27 donors).",
    widths=[2.0, 1.6])

para(d, "S2. Graph construction", size=11, bold=True, align="left", before=8, after=3)
para(d, "Graphs are k-nearest-neighbour graphs in Euclidean space with k = 6. Edges are unweighted and "
        "undirected; duplicate edges produced by mutual nearest-neighbour pairs are collapsed, so the "
        "realised mean degree is slightly below k (median 5.3). For the sweep experiments, which require "
        "controlled geometry, sections were subsampled to n = 20,000 cells so that deleted bands and discs "
        "of known area could be placed on a fixed lattice; for the price experiments sections were "
        "subsampled to n = 6,000 so that five exact min-cut problems per donor remained tractable at 27 "
        "donors. Subsampling was uniform at random without replacement, with a fixed seed (41).")

para(d, "S3. Price at every cut position", size=11, bold=True, align="left", before=8, after=3)
para(d, "Table S2 gives the price at each of the five cut positions for each donor, together with the size "
        "of the cut set, the fraction of cells left in the largest connected component, and the two control "
        "values (largest component after equal-mass random deletion and after equal-mass compact disc "
        "deletion). The donor price used throughout the main text is the minimum over the five positions.")
rows = []
for donor, g in prof[prof.q >= 0].sort_values(["donor", "q"]).groupby("donor"):
    for _, r in g.iterrows():
        rows.append([donor, f"{r.q:.2f}", f"{100*r.mass:.2f}", int(r.cut_cells), int(r.cut_edges),
                     f"{r.giant_after:.3f}", f"{r.second_after:.3f}"])
tbl(d, ["Donor", "q", "Price (%)", "Cut cells", "Cut edges", "Largest comp.", "Isolated frag."], rows,
    "Table S2. Full position-by-position price table (27 donors x 5 positions, n = 6,000 cells, k = 6).",
    widths=[1.2, 0.5, 0.8, 0.8, 0.8, 0.9, 0.9], fs=7)

para(d, "S4. Mass-matched geometry sweep", size=11, bold=True, align="left", before=8, after=3)
para(d, "Four geometries were swept across mass: random deletion, a compact disc centred on the section, a "
        "band of fixed width spanning half the section, and a band of the same width traversing the whole "
        "section. Table S3 reports, for each geometry, the mass at which the median largest component first "
        "falls below 0.60, and the largest component at the largest mass tested. Only the traversing band "
        "reaches the bipartition regime, and it does so at a few percent of cells.")

def first_below(g, thr=0.6):
    vals = []
    for _, d in g.groupby("donor"):
        hit = d.sort_values("mass")
        hit = hit[hit.giant < thr]
        if not hit.empty:
            vals.append(100 * hit.mass.iloc[0])
    return None if not vals else float(np.median(vals))

rows = []
for geom, lab in [("random", "Random deletion"), ("disc", "Compact disc"),
                  ("half", "Half-length band"), ("line", "Traversing band")]:
    g = sw[sw.geom == geom]
    if g.empty:
        continue
    fb = first_below(g)
    mx = g.sort_values("mass").iloc[-1]
    rows.append([lab, f"{fb:.1f}" if fb is not None else "not reached",
                 f"{mx.mass*100:.1f}", f"{mx.giant:.3f}"])
tbl(d, ["Geometry", "Mass at giant < 0.60 (%)", "Largest mass tested (%)", "Giant there"], rows,
    "Table S3. Geometry sweep summary (five donors, n = 20,000 cells per section).",
    widths=[1.9, 1.6, 1.4, 1.1])

lw = sw[sw.geom == "line"].groupby("width_um").giant.median()
rows = [[f"{int(w)}", f"{100*sw[(sw.geom=='line')&(sw.width_um==w)].mass.median():.1f}",
         f"{v:.3f}", "yes" if v < 0.9 else "no"] for w, v in lw.items()]
tbl(d, ["Band width (um)", "Median mass (%)", "Median largest component", "Disconnected"], rows,
    "Table S4. Width saturation for traversing bands. Widths below roughly twice the cell spacing leak: "
    "edges step over the gap and the graph stays whole.",
    widths=[1.4, 1.2, 1.8, 1.2])

para(d, "S5. Construction sensitivity", size=11, bold=True, align="left", before=8, after=3)
rows = [[r.donor, int(r.k), int(r.cells), f"{100*r.mass:.2f}"] for _, r in sens.sort_values(["donor", "k"]).iterrows()]
tbl(d, ["Donor", "k", "Cut cells", "Price (%)"], rows,
    "Table S5. Price at k = 4, 6, 8 for the five donors used in the sensitivity analysis (best position).",
    widths=[1.4, 0.6, 1.0, 1.0], fs=7.5)

para(d, "S6. Size scaling", size=11, bold=True, align="left", before=8, after=3)
rows = [[r.donor, f"{int(r.n):,}", f"{100*r.price:.2f}"] for _, r in sca.sort_values(["donor", "n"]).iterrows()]
tbl(d, ["Donor", "Cells", "Price (%)"], rows,
    "Table S6. Price of the cheapest balanced cut at three section sizes, five donors. Log-log slope of "
    "median price against n is -0.56.",
    widths=[1.4, 1.0, 1.0], fs=7.5)

para(d, "S7. Vascular negative result", size=11, bold=True, align="left", before=8, after=3)
para(d, "We asked whether removing cells around vascular endothelial centroids disconnects tissue more "
        "cheaply than removing the same number at random. Three donors were examined at five shell radii "
        "(2, 3, 4, 6 and 8 times the median endothelial nearest-neighbour link). Table S7 gives the "
        "percolation threshold under vascular shell deletion alongside the random and compact-disc "
        "thresholds for the same sections. Vascular deletion is indistinguishable from random deletion at "
        "small radii, and never approaches the compact-disc threshold, which is the signature of a genuine "
        "barrier. Donor-level correlations between vascular pathology scores and thresholds are all "
        "non-significant (|rho| < 0.32, p > 0.11, n = 27), and are listed in Table S8.")
import json
vp = json.load(open(os.path.join(WRK, "vascular_pilot.json")))
rows = []
for donor, blk in vp["pilot"].items():
    for e in blk["fc_vascular"]:
        rows.append([donor, f"{e['r_um']:.0f}", f"{e['mult']}", f"{100*e['mass']:.1f}",
                     f"{e['fc_vascular']:.3f}", f"{blk['fc_random']:.3f}", f"{e['fc_compact_disc']:.3f}"])
tbl(d, ["Donor", "Shell radius (um)", "x link", "Mass (%)", "fc vascular", "fc random", "fc disc"], rows,
    "Table S7. Vascular shell deletion versus random and compact-disc deletion.",
    widths=[1.3, 1.1, 0.6, 0.9, 1.0, 1.0, 0.9], fs=7.5)

rows = [[k.replace("~", " vs "), f"{v['rho']:.3f}", f"{v['p']:.3f}", int(v["n"])]
        for k, v in vp["correlations"].items() if k.startswith("fc_random") or k.startswith("fc_compact")]
tbl(d, ["Correlation", "Spearman rho", "p", "n"], rows,
    "Table S8. Donor-level correlation between percolation thresholds and vascular pathology scores. "
    "fc_random is the threshold for random loss; fc_compact is the threshold for compact-disc loss.",
    widths=[2.2, 1.1, 0.8, 0.5], fs=7.5)

para(d, "S8. Implementation and reproducibility", size=11, bold=True, align="left", before=8, after=3)
para(d, "Minimum cuts were computed with NetworkX 3.x (minimum_cut, capacity='weight') on the augmented "
        "graph carrying two terminal nodes. Terminal edges received capacity 10^5, four orders of magnitude "
        "above the maximum possible number of unit-capacity edges crossing a balanced partition, which "
        "guarantees that no optimal cut severs a terminal edge. The cut set is read as the set of cell nodes "
        "that retain at least one edge crossing the partition; this is the node version of the edge cut, "
        "reported as a fraction of cells so that donors of different size are comparable. Every number in "
        "the main text and every figure is produced by the scripts archived at "
        "https://github.com/Benjaminotuya1/cortical-percolation-geometry (p2_02 to p2_10), with the derived "
        "tables included alongside.")

para(d, "S9. An extended ablation control: no mass of compact lesion severs a section",
     size=11, bold=True, align="left", before=8, after=3)
para(d, "Ablation of a compact disc leaves the section whole at 1% of cells (Section 3.2), and a ceiling "
        "always invites the objection that the mass tested was too small. The scan was therefore extended "
        "to 46% of cells, the percolation threshold of the same tissue under random loss, on five donors at "
        "ten mass fractions (1, 5, 10, 15, 20, 25, 30, 35, 40, 43 and 46%), with 20,000 cells per "
        "section and balanced bisection by breadth-first search. The largest connected component was 1.000 "
        "at every mass in every donor (Table S9). A disc cannot sever a section at any mass, because the "
        "surviving tissue forms a ring around it and a ring is connected; the operation fails for want of a "
        "boundary rather than for want of size. This is the topological statement that Section 3.9 then "
        "raises one dimension.")

disc = pd.read_csv(os.path.join(WRK, "p2_disc_sweep.csv"))
g = disc.groupby("mass").giant.agg(["median", "min", "max"])
tbl(d, ["Mass removed (% of cells)", "Largest component (median)", "Minimum", "Maximum"],
    [[f"{m:g}", f"{r['median']:.3f}", f"{r['min']:.3f}", f"{r['max']:.3f}"] for m, r in g.iterrows()],
    "Table S9. Compact-disc ablation extended to the percolation threshold. Five donors, 20,000 cells per "
    "section, node deletion in a disc centred on the densest bin of the section.",
    widths=[1.6, 1.8, 1.1, 1.1], fs=7.5)

para(d, "S10. Alternative graph constructions", size=11, bold=True, align="left", before=8, after=3)
para(d, "The k-nearest-neighbour rule is a choice, so two constructions that share a mean degree with "
        "k = 6 but not a topology were built on the same coordinates of the same five donors (Section 2.7). "
        "A Delaunay triangulation has a median degree of 5.99-6.11 and gives a median price of 1.30%; a "
        "geometric graph joining all pairs closer than a fixed radius, that radius bisected per donor until "
        "the mean degree was 6, gives 0.77% at radii of 97-166 um (median 117 um). With the k = 4, 6 and 8 "
        "results of Section 3.7 (0.82, 1.17 and 1.35%), the price spans 0.77-1.35% across four graphs, "
        "1.7-fold, and the ratio to the random-loss threshold of 46.4% stays between 34 and 56 in every one "
        "of them. The absolute price is therefore a property of how many neighbours a cell has, and only "
        "weakly of which rule assigned them (Table S10).")

rad = pd.read_csv(os.path.join(WRK, "p2_radius_matched.csv"))
con = pd.read_csv(os.path.join(WRK, "p2_constructions.csv"))
rowsS10 = []
for _, r in con.iterrows():
    m = rad[rad.donor == r.donor].iloc[0]
    rowsS10.append([r.donor, f"{r.degree_delaunay:.2f}", f"{100*r.price_delaunay:.2f}",
                    f"{r.radius_um:.0f}", f"{m.degree:.2f}", f"{100*m.price:.2f}"])
tbl(d, ["Donor", "Degree (Delaunay)", "Price (%)", "Radius (um)", "Degree (radius graph)", "Price (%)"],
    rowsS10,
    "Table S10. Two constructions matched in mean degree to k = 6. Price is the minimum over five cut "
    "positions, as a fraction of cells at n = 20,000. The second radius column repeats the matched radius "
    "obtained by bisection.",
    widths=[1.0, 1.1, 0.8, 0.9, 1.3, 0.8], fs=7)

d.add_page_break()
para(d, "S11. Extruded three-dimensional model", size=11, bold=True, align="left", before=0, after=3)
para(d, "A section is a slab, so a line that spans it may span only the slab. For each of five donors the "
        "densest 0.4 mm bin of the section was extruded into a block - the measured plane repeated in depth, "
        "not an anatomical reconstruction of the cortical column: 40 layers in z separated by the donor's "
        "median nearest-neighbour distance, each layer a copy of the window's (x, y) cells jittered by 0.25 "
        "of that distance, in a window 1.2 x 1.2 mm centred on the bin and capped at 5,000 cells per layer. "
        "Blocks contained 92,640-200,000 nodes and were 342-485 um thick. k = 6 graphs were built in three "
        "dimensions. Three lesions of fixed mass were cut from the same block: a cylinder whose radius was "
        "set so that its volume was 4.5% of the block (76.6-91.3 um), and two sheets 80 um thick, one "
        "perpendicular to x and one perpendicular to y, each spanning the block. The outcome was the "
        "largest connected component as a fraction of survivors (Table S11). The rod, removing a median "
        "5.0% of cells, left 0.998 (0.985-1.000); the two sheets, removing 7.5% and 7.7% and therefore more "
        "tissue, bipartitioned the block to 0.504 (0.497-0.573) and 0.552 (0.520-0.572). Mass favours the "
        "rod in this comparison, and the rod still fails. The limitation is stated in Section 4.1: the z "
        "axis carries the measured cell spacing but not measured laminar composition, so this establishes "
        "the topological principle rather than a measured price for a 2.5 mm column.")

t3 = pd.read_csv(os.path.join(WRK, "p2_threeD.csv"))
rowsS11 = []
for donor, sub in t3.groupby("donor"):
    gg = sub.set_index("lesion")
    rowsS11.append([donor,
                    f"{gg.spacing.iloc[0]:.1f}", f"{gg.thickness.iloc[0]:.0f}",
                    f"{gg.loc['rod', 'radius_or_half']:.1f}",
                    f"{100*gg.loc['rod', 'mass']:.1f} / {gg.loc['rod', 'giant']:.3f}",
                    f"{100*gg.loc['sheet_x', 'mass']:.1f} / {gg.loc['sheet_x', 'giant']:.3f}",
                    f"{100*gg.loc['sheet_y', 'mass']:.1f} / {gg.loc['sheet_y', 'giant']:.3f}"])
tbl(d, ["Donor", "Spacing (um)", "Thickness (um)", "Rod radius (um)",
        "Rod: mass % / component", "Sheet x: mass % / component", "Sheet y: mass % / component"],
    rowsS11,
    "Table S11. Lesions cut from the reconstructed block. Each cell gives the fraction of cells removed "
    "and the largest connected component as a fraction of survivors. Spheres and rods are codimension 2 "
    "and cannot separate; sheets are codimension 1 and do.",
    widths=[0.95, 0.7, 0.8, 0.8, 1.15, 1.15, 1.15], fs=7)

d.add_page_break()
para(d, "S12. Exact cut on the un-thinned section", size=11, bold=True, align="left", before=0, after=3)
para(d, "The analysed graphs were thinned to 6,000 cells to keep the cut tractable. The same estimand (the "
        "cheapest of five bisections along the principal axis, as a fraction of cells) was then computed on "
        "each donor's full, un-thinned cell set with a C implementation of the maximum-flow algorithm "
        "(scipy.sparse.csgraph.maximum_flow), which solves 135 cuts in 44 s. Thinning lowered the price "
        "rather than inflating it: the median full-section price was 0.31% of cells against 1.02% for the "
        "same 27 donors at 6,000 cells, a 3.3-fold difference. The absolute cut grew from a median of 61 to "
        "152 cells because a denser boundary resolves into more nodes, and the exponent of price against n "
        "across donors was -0.42, close to the -0.56 measured within donors in Section 3.6.")
t4 = pd.read_csv(os.path.join(WRK, "p2_fullres.csv"))
t4 = t4.sort_values("n_full", ascending=False)
rowsS12 = [[r.donor, f"{int(r.n_full):,}", f"{r.cut_full:.0f}", f"{r.price_full:.2f}",
            f"{r.price_sub:.2f}", f"{r.price_full/r.price_sub:.2f}"] for r in t4.itertuples()]
tbl(d, ["Donor", "Cells (full)", "Cut cells", "Price full (%)", "Price at 6,000 (%)", "Ratio"],
    rowsS12,
    "Table S12. Price of severance at full resolution. Price is the fraction of cells in the cheapest of "
    "five bisections. The last column is the full-section price divided by the 6,000-cell price, so values "
    "below 1 mean that thinning made the cut look more expensive.",
    widths=[1.0, 1.05, 0.85, 1.0, 1.25, 0.7], fs=7)

d.save(os.path.join(OUT, "02_Supplementary_Information.docx"))
print("SI saved")

# ------------------------------------------------------------------ cover letter
c = mkd(big=True)
para(c, "5 December 2026", size=11, align="left", after=10)
para(c, "The Editors\nJournal of Theoretical Biology", size=11, align="left", after=10)
para(c, "Dear Editors,", size=11, align="left", after=8)
para(c, "Please consider the enclosed manuscript, \u201cThe price of disconnection: severity of a cortical "
        "lesion is set by the length it severs, not by the mass it removes\u201d, for publication in the "
        "Journal of Theoretical Biology as an Article.", size=11, after=8)
para(c, "The manuscript asks a question that the lesion literature has never posed in quantitative form. "
        "Neuropathology grades every focal lesion by how much tissue it contains: volume, area, burden, "
        "count. That convention presumes that severity scales with mass. We test the presumption directly "
        "by computing, on cell-resolution graphs of human cortex, the exact minimum cut: the smallest set "
        "of cells whose simultaneous removal divides a block of cortex from the rest. Across 27 donors and "
        "1.89 million spatially resolved cells the answer is 1.02% of cells, and 0.31% when whole un-thinned sections are priced \u2014 34- to 64-fold cheaper "
        "than the 46.4% required for random loss to fragment the same tissue, and an outcome that no "
        "compact lesion of any size can produce. Holding mass exactly constant, only a barrier that spans "
        "the section collapses the graph; a half-length barrier of four times the mass leaves it intact. "
        "Because a section is a slab, we then rebuilt the tissue in depth, and the result sharpens rather "
        "than weakens: a cylinder removing 5.0% of the cells leaves the block whole (largest component "
        "0.998), while two sheets removing 7.5% split it cleanly (0.50-0.55). Mass favours the rod and the "
        "rod still fails, because a curve in three dimensions can be walked around and a surface cannot. "
        "Severity, in other words, is the area of a barrier, and only sheet-like lesions have one.",
     size=11, after=8)
para(c, "I believe the work fits the Journal of Theoretical Biology specifically rather than a clinical or "
        "neuroimaging journal, for three reasons. First, the result is a theoretical statement about tissue "
        "architecture \u2014 that cortical tissue behaves, under this operation, as a medium with no grain "
        "\u2014 derived from, and stated in the language of, percolation and graph theory. Second, the paper "
        "supplies the dual of a classical percolation quantity, and shows that tolerance and severance are "
        "not reciprocals; that duality is of general interest beyond the cortex. Third, the analysis is "
        "explicitly falsifiable: three predictions are stated with their falsifiers, including a "
        "mass-matched sheet-versus-rod experiment that any laboratory with two-photon lesioning capacity "
        "could run.", size=11, after=8)
para(c, "A companion manuscript by the same author uses the same data release and the same graph "
        "construction to ask the complementary question: how much random loss cortex tolerates before it "
        "fragments. The present paper takes that threshold as its baseline and asks what a focal lesion "
        "must do to divide the tissue instead. The two share the dataset and the graph construction and "
        "nothing else - no text, no figure, no result - and each stands alone. The companion is being "
        "submitted separately, and I disclose it here so that neither submission can be read as a divided "
        "publication.", size=11, after=8)
para(c, "The manuscript is a single-author computational study. It uses only openly available, "
        "de-identified human tissue data, generates no new data, involves no human subjects, and has no "
        "funding to declare. All code and derived tables are archived publicly, so every number and figure "
        "can be reproduced from the repository without contacting the author. The manuscript is not under "
        "consideration elsewhere and has not been published. I have no competing interests.", size=11, after=8)
para(c, "I would be glad to suggest reviewers with expertise in percolation on spatial networks, in "
        "cerebral small-vessel pathology, and in network models of neurodegeneration, and to respond to any "
        "request for revision.", size=11, after=10)
para(c, "Yours sincerely,", size=11, align="left", after=14)
para(c, "Benjamin Goodluck Otuya", size=11, bold=True, align="left", after=2)
para(c, "Department of Human Physiology, Ahmadu Bello University, Zaria, Nigeria", size=10, align="left", after=2)
para(c, "otuyabenjamin2000@gmail.com  |  ORCID 0009-0005-9583-6728", size=10, align="left", after=2)
c.save(os.path.join(OUT, "03_Cover_Letter.docx"))
print("cover letter saved")
