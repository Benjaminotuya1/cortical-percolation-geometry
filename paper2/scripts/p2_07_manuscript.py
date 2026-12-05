# -*- coding: utf-8 -*-
"""Build Paper 2 manuscript (docx) - 'The price of disconnection'."""
import os, json, re
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

WRK = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
OUT = r"C:\Users\otuya\OneDrive\Documents\001_manuscrip writing\Disconnection_Price"
os.makedirs(OUT, exist_ok=True)
FIG = os.path.join(WRK, "figs_p2")

# ----------------------------------------------------------------- references
REFS = {
 "stauffer": "Stauffer D, Aharony A. Introduction to Percolation Theory. 2nd ed. London: Taylor & Francis; 1994.",
 "sahimi": "Sahimi M. Applications of Percolation Theory. 2nd ed. Cham: Springer; 2023.",
 "dorogovtsev": "Dorogovtsev SN, Goltsev AV, Mendes JFF. Critical phenomena in complex networks. Rev Mod Phys. 2008;80:1275-1335.",
 "callaway": "Callaway DS, Newman MEJ, Strogatz SH, Watts DJ. Network robustness and fragility: percolation on random graphs. Phys Rev Lett. 2000;85:5468-5471.",
 "cohen": "Cohen R, Erez K, ben-Avraham D, Havlin S. Resilience of the Internet to random breakdowns. Phys Rev Lett. 2000;85:4626-4628.",
 "albert": "Albert R, Jeong H, Barabasi AL. Error and attack tolerance of complex networks. Nature. 2000;406:378-382.",
 "schneider": "Schneider CM, Moreira AA, Andrade JS Jr, Havlin S, Herrmann HJ. Mitigation of malicious attacks on networks. Proc Natl Acad Sci USA. 2011;108:3838-3841.",
 "bollobas": "Bollobas B, Riordan O. Robustness and vulnerability of scale-free random graphs. Internet Math. 2003;1:1-35.",
 "newman": "Newman MEJ. The structure and function of complex networks. SIAM Rev. 2003;45:167-256.",
 "watts": "Watts DJ, Strogatz SH. Collective dynamics of 'small-world' networks. Nature. 1998;393:440-442.",
 "barabasi": "Barabasi AL, Albert R. Emergence of scaling in random networks. Science. 1999;286:509-512.",
 "achard": "Achard S, Salvador R, Whitcher B, Suckling J, Bullmore E. A resilient, low-frequency, small-world human brain functional network with highly connected association cortical hubs. J Neurosci. 2006;26:63-72.",
 "hagberg": "Hagberg AA, Schult DA, Swart PJ. Exploring network structure, dynamics, and function using NetworkX. In: Proceedings of the 7th Python in Science Conference. 2008:11-15.",
 "ford": "Ford LR Jr, Fulkerson DR. Maximal flow through a network. Can J Math. 1956;8:399-404.",
 "boykov": "Boykov Y, Kolmogorov V. An experimental comparison of min-cut/max-flow algorithms for energy minimization in vision. IEEE Trans Pattern Anal Mach Intell. 2004;26:1124-1137.",
 "stoer": "Stoer M, Wagner F. A simple min-cut algorithm. J ACM. 1997;44:585-591.",
 "braak": "Braak H, Braak E. Neuropathological stageing of Alzheimer-related changes. Acta Neuropathol. 1991;82:239-259.",
 "thal": "Thal DR, Rub U, Orantes M, Braak H. Phases of Abeta-deposition in the human brain and its relevance for the development of AD. Neurology. 2002;58:1791-1800.",
 "mirra": "Mirra SS, Heyman A, McKeel D, et al. The Consortium to Establish a Registry for Alzheimer's Disease (CERAD). Part II. Standardization of the neuropathologic assessment of Alzheimer's disease. Neurology. 1991;41:479-486.",
 "hyman": "Hyman BT, Phelps CH, Beach TG, et al. National Institute on Aging-Alzheimer's Association guidelines for the neuropathologic assessment of Alzheimer's disease. Alzheimers Dement. 2012;8:1-13.",
 "jack": "Jack CR Jr, Bennett DA, Blennow K, et al. NIA-AA Research Framework: toward a biological definition of Alzheimer's disease. Alzheimers Dement. 2018;14:535-562.",
 "nelson2012": "Nelson PT, Alafuzoff I, Bigio EH, et al. Correlation of Alzheimer disease neuropathologic changes with cognitive status: a review of the literature. J Neuropathol Exp Neurol. 2012;71:362-381.",
 "nelson2019": "Nelson PT, Dickson DW, Trojanowski JQ, et al. Limbic-predominant age-related TDP-43 encephalopathy (LATE): consensus working group report. Brain. 2019;142:1503-1527.",
 "boyle": "Boyle PA, Wilson RS, Yu L, et al. Much of late life cognitive decline is not due to common neurodegenerative pathologies. Ann Neurol. 2013;74:478-489.",
 "terry": "Terry RD, Masliah E, Salmon DP, et al. Physical basis of cognitive alterations in Alzheimer's disease: synapse loss is the major correlate of cognitive impairment. Ann Neurol. 1991;30:572-580.",
 "dekosky": "DeKosky ST, Scheff SW. Synapse loss in frontal cortex biopsies in Alzheimer's disease: correlation with cognitive severity. Ann Neurol. 1990;27:457-464.",
 "scheff": "Scheff SW, Price DA. Synaptic pathology in Alzheimer's disease: a review of ultrastructural studies. Neurobiol Aging. 2003;24:1029-1046.",
 "selkoe": "Selkoe DJ. Alzheimer's disease is a synaptic failure. Science. 2002;298:789-791.",
 "delbeuck": "Delbeuck X, Van der Linden M, Collette F. Alzheimer's disease as a disconnection syndrome? Neuropsychol Rev. 2003;13:79-92.",
 "stam": "Stam CJ, van Straaten ECW. The organization of physiological brain networks. Clin Neurophysiol. 2012;123:1067-1087.",
 "bullmore": "Bullmore E, Sporns O. Complex brain networks: graph theoretical analysis of structural and functional systems. Nat Rev Neurosci. 2009;10:186-198.",
 "crossley": "Crossley NA, Mechelli A, Scott J, et al. The hubs of the human connectome are generally implicated in the anatomy of brain disorders. Brain. 2014;137:2382-2395.",
 "seeley": "Seeley WW, Crawford RK, Zhou J, Miller BL, Greicius MD. Neurodegenerative diseases target large-scale human brain networks. Neuron. 2009;62:42-52.",
 "palop": "Palop JJ, Mucke L. Amyloid-beta-induced neuronal dysfunction in Alzheimer's disease: from synapses toward neural networks. Nat Neurosci. 2010;13:812-818.",
 "raj": "Raj A, Kuceyeski A, Weiner M. A network diffusion model of disease progression in dementia. Neuron. 2012;73:1204-1215.",
 "smith2012": "Smith EE, Schneider JA, Wardlaw JM, Greenberg SM. Cerebral microinfarcts: the invisible lesions. Lancet Neurol. 2012;11:272-282.",
 "vanveluw2017": "van Veluw SJ, Shih AY, Smith EE, et al. Detection, risk factors, and functional consequences of cerebral microinfarcts. Lancet Neurol. 2017;16:730-740.",
 "arvanitakis": "Arvanitakis Z, Leurgans SE, Barnes LL, Bennett DA, Schneider JA. Microinfarct pathology, dementia, and cognitive systems. Stroke. 2011;42:722-727.",
 "wardlaw": "Wardlaw JM, Smith EE, Biessels GJ, et al. Neuroimaging standards for research into small vessel disease and its contribution to ageing and neurodegeneration. Lancet Neurol. 2013;12:822-838.",
 "iadecola": "Iadecola C. The pathobiology of vascular dementia. Neuron. 2013;80:844-866.",
 "greenberg": "Greenberg SM, Bacskai BJ, Hernandez-Guillamon M, et al. Cerebral amyloid angiopathy and Alzheimer disease - one peptide, two pathways. Nat Rev Neurol. 2020;16:30-42.",
 "charidimou": "Charidimou A, Boulouis G, Frosch MP, et al. The Boston criteria version 2.0 for cerebral amyloid angiopathy: a multicentre, retrospective, MRI-neuropathology diagnostic accuracy study. Lancet Neurol. 2022;21:714-725.",
 "gabitto": "Gabitto MI, Travaglini KJ, Rachleff VM, et al. Integrated multimodal cell atlas of Alzheimer's disease. Nat Neurosci. 2024;27:2366-2383.",
 "chen": "Chen KH, Boettiger AN, Moffitt JR, Wang S, Zhuang X. Spatially resolved, highly multiplexed RNA profiling in single cells. Science. 2015;348:aaa6090.",
 "otuya_metab": "Otuya BG. The metabolic buffer: a quantitative framework linking synaptic energy failure to the onset of sporadic Alzheimer's disease. J Alzheimers Dis. 2026. doi:10.1177/13872877261511897.",
 "otuya_p1": "Otuya BG. Lesion geometry, not disease stage, governs the percolation collapse of cortical tissue graphs. 2026 (companion manuscript, submitted).",
 "nia": "National Institute on Aging. Synaptic and axonal degeneration in aging and Alzheimer's disease: research workshop. 2026. https://www.nia.nih.gov/research/dn/workshops/synaptic-and-axonal-degeneration-aging-alzheimers-disease-ad-and-ad-related",
 "adkp": "AD Knowledge Portal. Data release 26.8: Brain_CASCADE cerebral amyloid angiopathy Xenium collection. 2026. https://news.adknowledgeportal.org/data-release-26-8-august-2026/",
}
ORDER = []

def cite(text):
    def rep(m):
        keys = [k.strip() for k in m.group(1).split(",")]
        nums = []
        for k in keys:
            if k not in REFS:
                raise KeyError("unknown ref " + k)
            if k not in ORDER:
                ORDER.append(k)
            nums.append(ORDER.index(k) + 1)
        nums = sorted(set(nums))
        # compress runs
        out, i = [], 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                j += 1
            out.append(str(nums[i]) if j == i else (f"{nums[i]},{nums[j]}" if j == i + 1 else f"{nums[i]}-{nums[j]}"))
            i = j + 1
        return "[" + ",".join(out) + "]"
    return re.sub(r"\[\[([a-z0-9_,\s]+)\]\]", rep, text)

# ----------------------------------------------------------------- document
doc = Document()
st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
pf = st.paragraph_format
pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE
pf.space_after = Pt(0)
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(1.0)
    s.top_margin = s.bottom_margin = Inches(1.0)

words = [0]

def P(text, size=12, bold=False, italic=False, align="just", space_before=0, space_after=6,
      indent=0.0, spacing="double", keep=False):
    text = cite(text)
    p = doc.add_paragraph()
    p.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing_rule = (WD_LINE_SPACING.DOUBLE if spacing == "double"
                                            else WD_LINE_SPACING.SINGLE)
    if indent:
        p.paragraph_format.first_line_indent = Inches(indent)
    if keep:
        p.paragraph_format.keep_with_next = True
    # inline markup: **bold**, *italic*
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            r = p.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = p.add_run(tok[1:-1]); r.italic = True
        else:
            r = p.add_run(tok)
            r.bold = bold
            r.italic = italic
        r.font.size = Pt(size)
        r.font.name = "Times New Roman"
    if align == "just" or bold:
        words[0] += len(text.split())
    return p

def add_fig(path, width=6.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width))
    return p

def table(headers, rows, caption, note="", widths=None, fs=8.5):
    P(caption, size=10, bold=False, align="left", space_before=8, space_after=3, spacing="single", keep=True)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(fs)
        r.font.name = "Times New Roman"
        c.paragraphs[0].paragraph_format.space_after = Pt(0)
        c.paragraphs[0].paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(fs)
            r.font.name = "Times New Roman"
            cells[i].paragraphs[0].paragraph_format.space_after = Pt(0)
            cells[i].paragraphs[0].paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    if note:
        P(note, size=8.5, align="left", space_before=2, space_after=10, spacing="single")
    return t

# ----------------------------------------------------------------- title page
P("The price of disconnection: severity of a cortical lesion is set by the length "
  "it severs, not by the mass it removes", size=15, bold=True, align="center", space_after=10)
P("Benjamin Goodluck Otuya", size=12, bold=True, align="center", space_after=2)
P("Department of Human Physiology, Ahmadu Bello University, Zaria, Nigeria", size=11,
  italic=True, align="center", space_after=2)
P("ORCID 0009-0005-9583-6728  |  otuyabenjamin2000@gmail.com", size=10.5, align="center", space_after=14)
P("Running title: Severance, not loss", size=11, align="left", space_after=2)
P("Keywords: cortical microinfarct; cerebral amyloid angiopathy; graph theory; minimum cut; "
  "percolation; lesion geometry; selective vulnerability", size=11, align="left", space_after=12)

# ----------------------------------------------------------------- abstract
P("Abstract", size=12.5, bold=True, align="left", space_before=6, space_after=4)
P("How much a focal lesion matters is almost always answered by weighing it: lesion volume, "
  "percent area, plaque burden, microinfarct count. That convention assumes severity scales with the "
  "amount destroyed; we test it directly. Using 1,887,729 spatially resolved "
  "transcripts from the middle temporal gyrus of 27 donors, we build donor-specific cell graphs and "
  "compute, by exact minimum cut, the smallest set of cells whose simultaneous removal separates a "
  "block of cortex from the rest of the section. Severance costs **1.02% of cells** at 6,000 cells per "
  "section (IQR 0.81-1.11%) and **0.31% on whole sections of 12,000-203,000 cells** - 61 and 152 cells "
  "over an 11.6 mm path - between 34- and 64-fold cheaper than the 46.4% needed for "
  "random loss to fragment the same tissue, and an outcome that no equal-mass compact lesion can "
  "produce at any mass up to 46%. The price hardly depends on cut position (1.18-fold), scales as "
  "1/L with field size (slope -0.56), and yields a cut 38.5-fold "
  "elongated and 72 um thick that follows no natural seam. Holding mass constant, the "
  "discriminator is span: a band that traverses the section drops the largest connected component to "
  "0.50 at about 3% of cells, a half-length band of the same width leaves it at 1.000 up to 16%, and "
  "width beyond 200 um adds nothing. In three dimensions, span "
  "becomes dimension: a cylindrical lesion removing 5.0% of cells leaves the block whole (0.998), "
  "whereas sheets removing 7.5% split it cleanly (0.50-0.55). One rule therefore sorts inert from "
  "consequential pathology. Plaques, spherical and columnar microinfarcts are points or "
  "rods, which paths route around; laminar bands, bands crossing a gyrus and territorial infarcts are "
  "sheets. Severity should be reported as the area of the barrier a lesion creates.", space_after=8)

P("Highlights", size=12, bold=True, align="left", space_before=6, space_after=3)
for h in ["The cheapest way to disconnect a block of human cortex costs 1.02% of its cells, against 46.4% for random loss.",
          "Ablating the same mass as a disc never disconnects the tissue, at any mass up to 46%: a hole in a sheet leaves a connected ring.",
          "Severance price is nearly position-independent and scales as 1/L, i.e. 5.3 cells per millimetre of barrier.",
          "With mass held fixed, only a barrier that spans the section collapses the graph; width beyond ~200 um adds nothing.",
          "In three dimensions a rod is not a barrier: 5.0% of cells as a cylinder leaves the block at 0.998, whereas 7.5% as a sheet splits it at 0.50."]:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(cite(h))
    r.font.size = Pt(10.5)
    r.font.name = "Times New Roman"

# ----------------------------------------------------------------- 1 intro
doc.add_page_break()
P("1. Introduction", size=13, bold=True, align="left", space_before=0, space_after=6)

P("Neuropathology grades a lesion by its size. Plaque burden is a percentage of cortical area; "
  "neurofibrillary change is a stage of spread [[braak,thal]]; neuritic plaques are counted per field "
  "[[mirra,hyman]]; microinfarcts are counted per section; white-matter hyperintensity is a volume "
  "[[wardlaw]]; and when a biomarker is validated, it is validated against how much pathology is present "
  "[[jack]]. The convention is so deeply embedded that its central premise is rarely stated: that the "
  "consequence of a lesion is proportional to the quantity of tissue it destroys. Two lesions of equal "
  "volume are, for practical purposes, the same lesion.")

P("There are reasons to doubt this. The property that couples pathology to cognition is not the amount "
  "of tissue present but whether the surviving tissue can still communicate with itself. Alzheimer's "
  "disease has been described as a disconnection syndrome for two decades [[delbeuck]], the loss of "
  "synapses that predicts cognitive state is a loss of transmission rather than of volume [[terry,dekosky,scheff,selkoe]], "
  "and network accounts of degeneration formalise the idea that pathology propagates along, and is "
  "expressed through, connectivity [[bullmore,seeley,palop,raj,stam]]. The most recent programme "
  "statements place cross-scale integration and selective vulnerability of specific projections at the "
  "top of the field's unanswered questions [[nia]]. If disconnection is the operative variable, then a "
  "metric built on mass is measuring the wrong quantity, however precisely it is measured.")

P("The formal language for that claim is graph theory: cells or regions as nodes, connections as edges, "
  "and organisation described by clustering, short path length and hubs [[watts,barabasi,newman,achard]]. "
  "Once a tissue is written as a graph, two different questions become available, and they are not the "
  "same question in disguise.")

P("Percolation theory supplies the quantitative version of the mass question. Treat tissue as a graph of "
  "cells joined to their neighbours; remove nodes at random; ask at what fraction the graph falls apart. "
  "For cortical tissue the answer is a threshold near 0.46, tightly conserved across donors and "
  "insensitive to disease stage [[otuya_p1]]. That result is a statement about tolerance: how much tissue "
  "can be lost before the remainder ceases to be a single object. But lesions are not random, and the "
  "same study showed that geometry, not burden, governs collapse - a compact lesion occupying a fifth of "
  "a section leaves the graph intact, while a barrier occupying four percent of it divides the section in "
  "two [[otuya_p1]].")

P("Once geometry governs, the natural question changes. It is no longer how much tissue can be lost, but "
  "how little it takes: what is the cheapest cut? This is the dual problem, and it has an exact solution. "
  "Minimum cut - the smallest set of edges whose removal separates a source from a sink - is one of the "
  "oldest results in combinatorial optimisation [[ford]], with polynomial algorithms that remain "
  "practical at millions of nodes [[stoer,boykov]]. It is the workhorse of image segmentation, where the "
  "same operation decides which pixels belong to an object. So far as we can determine, it has never been "
  "used to price a histological lesion. The omission matters because tolerance and severance are not "
  "reciprocals. A network can be extremely tolerant of random failure and extremely cheap to cut "
  "deliberately; that asymmetry between error and attack is one of the founding observations of network "
  "science [[albert,schneider,bollobas,callaway,cohen]].")

P("The clinical lesions that motivate the question are, almost without exception, not round. Cortical "
  "microinfarcts are columnar, spanning the thickness of the cortex over a few hundred micrometres "
  "[[smith2012,vanveluw2017]]; laminar necrosis forms bands parallel to the surface; lacunes and "
  "territorial infarcts are elongated by the geometry of the vessels that produce them; an electrode "
  "tract is a cylinder one or two millimetres long and a millimetre wide. All of these are graded by "
  "volume, and their volumes are often small. A column 300 um across and 2.5 mm deep and a sphere 300 um "
  "in diameter differ in volume by more than an order of magnitude and in span by a factor of eight. If "
  "span is what matters, the current grading of exactly these lesions is inverted with respect to their "
  "consequences.")

P("Cerebral amyloid angiopathy makes the point sharply. Vessel-wall amyloid is graded by the proportion "
  "of vessels involved [[greenberg,charidimou]], yet the outcome that has been argued to track cognition "
  "most directly is the loss of structural connectivity produced by vascular injury, and the lesion held "
  "responsible - the microinfarct - is the one that imaging cannot see [[smith2012,vanveluw2017,iadecola]]. "
  "A framework in which lesions are priced by the length they sever would convert an unmeasurable count "
  "into a computable quantity.")

P("Here we compute that price. We use spatial transcriptomics of the human middle temporal gyrus across "
  "27 donors [[gabitto]], build cell-resolution graphs from cell centroids, and solve the balanced "
  "minimum-cut problem for each donor: the cheapest set of cells that separates a substantial block of "
  "cortex from the remainder. We then ask six questions in sequence. What does severance cost? Does "
  "removing the same mass by any other shape achieve it? Does the location of the cut matter? How does "
  "the price scale with the size of the piece being priced? What does the cut look like anatomically, and "
  "does it follow vessels? And finally, with mass held exactly constant, what property of a lesion "
  "separates the inert from the fatal? The answers reduce lesion severity to a single measurable "
  "dimension, and they reclassify a century of lesion descriptions along it.")

# ----------------------------------------------------------------- 2 methods
P("2. Methods", size=13, bold=True, align="left", space_before=12, space_after=6)

P("2.1 Data", size=11.5, bold=True, align="left", space_before=6, space_after=3)
P("We used the SEA-AD middle temporal gyrus (MTG) MERFISH resource [[gabitto]], a spatially resolved "
  "single-cell transcriptomic dataset generated with multiplexed error-robust fluorescence in situ "
  "hybridisation [[chen]]. The release analysed here contains 1,887,729 cells with segmented centroids "
  "across 27 donors (median 53,555 cells per donor; range 12,496-203,040), each section spanning "
  "approximately 11.6 x 13.2 mm of cortical grey matter and underlying white matter. Every cell carries "
  "donor identity, Braak stage, a composite cognitive score, and, for 330,127 cells, a cortical layer "
  "label. No new data were generated; all analyses are computational reanalyses of openly available, "
  "de-identified material, and are therefore exempt from additional ethics review under the terms of the "
  "original data-use agreement. Cell coordinates are in micrometres; the median nearest-neighbour "
  "distance is 11.0 um.")

P("2.2 Graph construction", size=11.5, bold=True, align="left", space_before=6, space_after=3)
P("Each cell is a node. Edges were placed between each cell and its k = 6 nearest neighbours within the "
  "same section, unweighted, undirected, and self-loops excluded, giving a mean degree of approximately "
  "6 and a median of 5.3 edges per node after deduplication. The value k = 6 was chosen before analysis "
  "as the smallest neighbourhood that makes the graph locally connected without closing triangles across "
  "the section; because the choice is arbitrary in principle, all headline quantities were recomputed at "
  "k = 4 and k = 8 (Section 3.7). Graphs were built with NetworkX [[hagberg]]. Because the graph is "
  "geometric, its percolation threshold depends on k; the companion study reports the full dependence "
  "[[otuya_p1]].")

P("Two properties of this construction bound what it can mean. An edge marks proximity, not a synapse: "
  "two centroids 11 um apart need not share a process, and no projection - axonal or dendritic - is "
  "represented across a distance of more than a few cell diameters. The graph is therefore a model of "
  "local coupling, the neuropil-scale substrate that a microinfarct, a laminar band or an interstitial "
  "lesion physically destroys, and not a model of long-range tractography. The severance result survives "
  "that restriction for a reason worth stating plainly: a focal lesion does not have to be a barrier in "
  "order to interrupt an axon, because it transects every fibre that passes through it, whatever its "
  "shape. What the barrier decides is not axonal through-traffic but whether the surviving tissue is still "
  "one connected object for local propagation, and that is the only question this paper answers.")
P("2.3 Balanced severance", size=11.5, bold=True, align="left", space_before=6, space_after=3)
P("The object we price is a cut that divides the section into two parts of comparable size, not one that "
  "shaves a corner. For each donor we projected all cell centroids onto the first principal axis of the "
  "point cloud, chose a quantile q of that projection, and assigned cells below q to a source terminal and "
  "cells above q to a sink terminal. Terminal edges received capacity 10^5, large enough that the "
  "algorithm never severs a terminal connection, so every cut must pass through tissue. We then solved "
  "the exact minimum s-t cut with a max-flow algorithm [[ford,hagberg]] and read the cut set as the cells "
  "that retain at least one edge crossing the partition. The price of severance at q is the size of that "
  "set divided by the number of cells in the section. We evaluated q in {0.20, 0.35, 0.50, 0.65, 0.80}; "
  "the donor's price is the minimum over q, i.e. the cheapest cut an adversary could place. Sections were "
  "subsampled to n = 6,000 cells (without replacement) so that flow problems remained tractable and so "
  "that prices were comparable across donors; the effect of n is reported separately (Section 3.6).")

P("2.4 Controls and comparisons", size=11.5, bold=True, align="left", space_before=6, space_after=3)
P("Four comparison operations were run on the same graphs. (i) Random deletion of the same number of "
  "cells as the cut, with the largest connected component measured after deletion. (ii) Deletion of a "
  "compact disc of equal area, centred on the section centroid. (iii) Deletion of a band of equal area "
  "whose length spans the section ('traversing band') versus a band of equal area and equal width but "
  "half the length ('half band'), swept across mass fractions from 0.2% to 20%, extending to 23% where the geometry allowed. (iv) Deletion of "
  "traversing bands of fixed mass at widths from 20 to 800 um. In all cases the outcome variable is the "
  "fraction of surviving cells in the largest connected component, with values near 1.0 indicating an "
  "intact section and values near 0.5 indicating a clean bipartition. The 46.4% reference for random "
  "removal is the percolation threshold of the same graphs, taken from the companion study [[otuya_p1]].")

P("2.5 Anatomy of the cut", size=11.5, bold=True, align="left", space_before=6, space_after=3)
P("For each optimal cut we measured elongation as the ratio of the major to the minor axis of the cut "
  "set's covariance ellipse, thickness as the minor axis in micrometres, and the spacing ratio as the "
  "median nearest-neighbour distance among cut cells divided by the median for the whole section. A "
  "spacing ratio near 1 indicates that the cut passes through ordinary tissue rather than exploiting a "
  "pre-existing gap. To test whether vessels constitute a natural cut set, we deleted shells of cells "
  "surrounding vascular endothelial centroids at increasing radii and measured the largest remaining "
  "component, and we correlated donor-level severance price with donor-level vascular pathology scores "
  "(cerebral amyloid angiopathy, microinfarcts, arteriolosclerosis, Thal phase) by Spearman rank "
  "correlation. This is reported as a negative result in Section 3.5.")

P("2.6 Size scaling and sensitivity", size=11.5, bold=True, align="left", space_before=6, space_after=3)
P("To establish how price depends on the size of the piece being priced, we subsampled five donors to "
  "n = 3,000, 6,000 and 12,000 cells, recomputed the full five-position minimum cut at each size, and "
  "fitted a line to log(price) against log(n). To establish dependence on graph construction we "
  "recomputed prices at k = 4, 6 and 8 for the same five donors and positions. Statistical summaries are "
  "medians with interquartile ranges across donors; paired comparisons use the Wilcoxon signed-rank test; "
  "the position profile across five quantiles uses the Friedman test. No model was fitted to donor "
  "metadata and no outcome data were used to select parameters.")
P("2.7 Alternative constructions and an extended ablation control", size=11.5, bold=True, align="left",
  space_before=6, space_after=3)
P("Two further graphs were built from the same coordinates to ask whether the price is an artefact of the "
  "k-nearest-neighbour rule. The first is a Delaunay triangulation, whose median degree is 6. The second "
  "is a geometric graph joining every pair of cells closer than a fixed radius, with that radius bisected "
  "per donor until the mean degree also equalled 6 (radius 97-166 um, median 117 um); matching degree "
  "removes the confound between neighbour rule and connectivity. The compact-disc control was also "
  "extended from 1% to 46% of cells, the point at which random loss fragments the same graphs, so that the "
  "claim about ablation could be stated without a ceiling.")

P("2.8 Extruded three-dimensional model", size=11.5, bold=True, align="left", space_before=6,
  space_after=3)
P("A section is a thin sample, and a line that spans a section spans only a slab, so we built an "
  "extruded block: the measured plane repeated in depth, not an anatomical reconstruction. There is no "
  "laminar variation across z, no change in cell type or packing, and no vertical fibre architecture. "
  "What the extrusion can test is the one property it does preserve, the topology of the barrier. Section "
  "coordinates (x, y) served as the tangential plane and depth z was synthesised: 40 layers separated by the donor's median "
  "nearest-neighbour distance (342-485 um in total), each layer a copy of the window's cells jittered by "
  "0.25 of that distance, in a window 1.2 x 1.2 mm centred on the densest 0.4 mm bin and capped at 5,000 "
  "cells per layer. Graphs were built in three dimensions with k = 6, as before. Three lesions were then "
  "cut from the same block at fixed mass: a cylinder whose radius was set so that its volume was 4.5% of "
  "the block (78-91 um), and two sheets 80 um thick, one perpendicular to x and one perpendicular to y, "
  "each spanning the whole block. The outcome variable was again the largest connected component as a "
  "fraction of survivors.")
# ----------------------------------------------------------------- 3 results
doc.add_page_break()
P("3. Results", size=13, bold=True, align="left", space_before=0, space_after=6)

P("3.1 Severing a block of cortex costs one percent of its cells", size=11.5, bold=True, align="left",
  space_before=8, space_after=3)
P("Figure 1a fixes the question. Given a section of cortex represented as a cell graph, we look for the "
  "cheapest set of cells whose simultaneous removal leaves a substantial block with no path to the rest: "
  "an adversary's cut, not a random hole. Across 27 donors the median price is **1.02% of cells** "
  "(interquartile range 0.81-1.11%; full range 0.72-1.37%), corresponding to a median of 61 cells and 144 "
  "intercellular links (Table 1). Because the cut is a line of cells, the price can be restated per unit "
  "length: 61 cells across a path of 11.6 mm is **5.3 cells per millimetre of barrier**, a constant that "
  "does not depend on the size of the piece being priced. The consequence is a clean bipartition rather "
  "than a shattering: after the optimal cut the largest connected component holds a median 0.798 of "
  "surviving cells and the isolated fragment 0.202 (Figure 1b). The cut does not nibble at the margin; it "
  "divides the section into two objects of comparable size.")

P("The between-donor spread is modest - a 1.9-fold range from the cheapest to the most expensive cortex - "
  "and it does not track disease. Price is not correlated with Braak stage, with the composite cognitive "
  "score, or with any vascular pathology score (all |rho| < 0.3, all p > 0.15; Section 3.5). Whatever "
  "sets the price, it is a property of how cortical tissue is packed, not of how diseased it is.")

P("One property of the estimate needed checking before any of it could be believed. Every section was "
  "thinned to 6,000 cells before the cut was computed, because the graph tools used at that stage did not "
  "solve the whole section in reasonable time; thinning widens the spacing between cells and could bend the "
  "cheapest boundary into a shape that no real tissue would support. We therefore recomputed the same "
  "estimand on the un-thinned sections, from 12,496 to 203,040 cells (median 53,555), using a C "
  "implementation of the max-flow that solves each of the five bisections in about a third of a second "
  "(Section 2.2, Table S12). The exact cut on the full section is **0.31% of cells** (interquartile range "
  "0.22-0.35%; full range 0.12-0.52%), a median of 152 cells. Subsampling was therefore conservative: "
  "resolving the tissue more finely makes severance cheaper as a fraction, not dearer, and the 1.02% "
  "reported above is an upper bound on the price rather than a lower one. Across donors the price falls as "
  "n raised to -0.42, close to the -0.56 measured within donors over a narrower range (Section 3.6). The "
  "absolute count moves the other way, from 61 to 152 cells, because a denser boundary is resolved into "
  "more nodes: the fraction, not the count, is the scale-free quantity, and the per-millimetre length "
  "constant of 5.3 cells is the value at the analysed resolution (13 cells per millimetre at full "
  "density). No conclusion in this paper depends on which of the two resolutions is used.")

add_fig(os.path.join(FIG, "Fig1_concept.png"), 6.3)
P("Figure 1. The price of severance. (a) Schematic of the problem: cells (nodes) joined to their nearest "
  "neighbours; a cut set (red) whose removal separates the left block from the right. (b) Distribution "
  "across 27 donors of the fraction of cells in the cheapest cut, overlaid on the percolation threshold "
  "for random loss of the same graphs (46.4%). (c) Outcome of three operations at matched mass: random "
  "deletion, deletion of a compact disc, and severance. Only severance disconnects the graph; the disc "
  "leaves the section whole at every mass tested.", size=9, align="left", space_before=2, space_after=10,
  spacing="single")

P("3.2 Removing the same mass by any other shape does nothing", size=11.5, bold=True, align="left",
  space_before=8, space_after=3)
P("The price is only meaningful against what the same expenditure of tissue buys elsewhere. Deleting 1% of "
  "cells at random leaves the largest connected component at 1.000: the section is untouched as an object. "
  "Deleting 1% of cells as a compact disc also leaves it at 1.000, and no disc disconnected the graph at "
  "any mass we tested, up to 46% - the point at which random loss itself fragments the tissue (Figure 1c, "
  "Table 2). A compact lesion therefore does not fail for want of mass; it fails for want of a boundary. "
  "Removing a disc from a sheet leaves a ring of surviving tissue around it, and a ring is connected "
  "however wide it grows; the graph breaks only when the hole reaches two opposite edges. Severance is "
  "34- to 64-fold cheaper than random loss (median 45-fold), and cannot be reproduced by ablation of this "
  "shape at any mass at all.")

P("This is the error-versus-attack asymmetry of network theory appearing in histology [[albert,schneider]]. "
  "Cortical tissue is extraordinarily tolerant of undirected damage and extraordinarily vulnerable to "
  "directed damage. A metric that reports only how much tissue is gone cannot distinguish the two, and "
  "will rank a 20% spherical lesion above a 4% linear one - which is exactly what current grading does.")

P("3.3 The cut has almost no preferred location", size=11.5, bold=True, align="left", space_before=8,
  space_after=3)
P("If the tissue contained privileged planes - a natural cleavage line, a dominant fibre bundle, a "
  "vascular watershed - a minimum cut would find it and the price would vary sharply with position. It "
  "does not. Across the middle 60% of the section the median price moves only from 1.12% to 1.32%, a "
  "1.18-fold range (Figure 3b, Table 3), and the Friedman test across the five quantiles is not "
  "significant (chi-square = 3.6, p = 0.46). The cheapest position is not the middle but the far "
  "quantile, where the cut is shortest; the gradient is the trivial geometric one of cutting a "
  "rectangular field near its edge.")

P("The implication is conceptual. If every cut costs the same, the price is not a property of a region "
  "but of the material: a surface energy per unit length. Cortical tissue behaves, under this operation, "
  "like a homogeneous medium with no grain. That is a strong and testable statement about cortical "
  "architecture, and it is the reason a single number can be used to price lesions anywhere in the "
  "section.")

P("3.4 Span, not mass, decides whether a lesion matters", size=11.5, bold=True, align="left",
  space_before=8, space_after=3)
P("The preceding sections price a cut that already spans the section. The decisive experiment asks what "
  "happens when a lesion does not span it. We held mass exactly constant and varied only the length of "
  "the barrier (Figure 2, Table 2). A band that traverses the section drives the largest connected "
  "component to 0.50 once it occupies about 3% of cells (median 2.8% across donors, range 2.1-5.7%). A band of identical width but half the length "
  "leaves the component at 1.000 even at 16% of cells - four times the mass, no effect. Compact discs and "
  "random deletion are flat at 1.000 across the entire scan.")

P("The reason is topological rather than statistical. A finite obstacle in a two-dimensional sheet can be "
  "walked around; the surviving cells simply route their connections past its ends. Only when the "
  "obstacle reaches both boundaries does the set of paths from one side to the other become empty, and "
  "the graph splits. Connectivity is a global property, and the relevant measure of a lesion is "
  "therefore the length over which it interrupts paths, not the area over which it destroys cells. In "
  "the language of percolation this is the difference between lowering the occupation probability, which "
  "acts on the whole lattice, and removing a line of bonds, which acts on the lattice's topology "
  "[[stauffer,sahimi,dorogovtsev]].")

add_fig(os.path.join(FIG, "Fig2_sweep.png"), 6.3)
P("Figure 2. Mass-matched geometry sweep. Largest connected component after deleting a fixed mass of "
  "cells, for four geometries: random, compact disc, half-length band, and traversing band. Mass is "
  "matched at every point. Only the traversing band disconnects the tissue, and it does so abruptly at "
  "about 4% of cells; a half-length band of the same width is inert to 16%.", size=9, align="left",
  space_before=2, space_after=10, spacing="single")

P("3.5 The cut runs through matter, not along vessels", size=11.5, bold=True, align="left",
  space_before=8, space_after=3)
P("Anatomy of the optimal cut is unambiguous (Figure 5, Table 3). Its median elongation is 38.5 to 1, its "
  "median thickness 72 um - about six cell diameters, the raggedness of an interface rather than a "
  "structural feature - and the nearest-neighbour spacing among cut cells is 1.06 times the section "
  "median. The cut therefore passes through ordinary, densely packed tissue. It exploits no gap, follows "
  "no cleft, and respects no cytoarchitectonic boundary.")

P("We tested the most plausible candidate for a natural cut set, the vasculature, in two ways, and both "
  "were negative. Deleting shells of cells around vascular endothelial centroids at increasing radius "
  "produced disconnection at f_c = 0.49-0.55, statistically indistinguishable from random deletion of the "
  "same cells (0.45-0.48), whereas a plaque-shaped disc of the same mass required 0.78-0.86. And at the "
  "donor level, severance price was uncorrelated with cerebral amyloid angiopathy severity (rho = -0.27, "
  "p = 0.17), microinfarct count (rho = +0.23, p = 0.24), arteriolosclerosis (rho = +0.03), or Thal phase "
  "(rho = +0.01). Spatially resolved maps of these pathologies, which would test geometry rather than stage "
  "directly, are only now being released [[adkp]]. Diffuse vascular loss thins the tissue; it does not pre-cut it. This matters for how "
  "vascular contributions to cognitive impairment are modelled: vessels are not a ready-made partition, "
  "so vascular damage must produce its effects by creating discrete barriers, not by degrading a network "
  "of perivascular channels [[iadecola,wardlaw]].")

add_fig(os.path.join(FIG, "Fig5_anatomy.png"), 6.3)
P("Figure 5. Anatomy of the optimal cut. (a) Elongation of the minimum cut across 27 donors, "
  "median 38.5:1: the separator is a line, not a ring. (b) Thickness of the cut set, median 72 um - about "
  "six cell diameters, the raggedness of an interface rather than a structural feature. (c) "
  "Nearest-neighbour spacing among cut cells normalised to the section median, 1.06: the cut passes "
  "through ordinary tissue and follows no natural seam.", size=9, align="left", space_before=2,
  space_after=10, spacing="single")

P("3.6 The price is a length, so it scales as 1/L", size=11.5, bold=True, align="left", space_before=8,
  space_after=3)
P("Price is a fraction, and fractions of what matter. When we varied the size of the priced piece across "
  "five donors, the median price fell from 1.80% at 3,000 cells to 1.12% at 6,000 and 0.83% at 12,000 "
  "(Figure 3a, Table 4), a log-log slope of -0.56. A cut is a line through an area: its cost grows with "
  "the linear dimension L while the denominator grows with L squared, so the ratio must fall as 1/L. The "
  "measured slope is close to that expectation and rules out a constant-fraction law.")

P("This is not a technicality. It says that there is no single price for disconnecting cortex; there is a "
  "price per unit length, and the fraction depends on the piece. In absolute terms the cut is 61 cells "
  "wide across an 11 mm section; scaling to a 1 mm cortical column predicts that the same operation would "
  "cost several percent of the column. That is the correct way to translate a lesion size between "
  "preparations - mouse slice to human gyrus, biopsy to whole hemisphere - and it explains why "
  "fraction-of-tissue metrics do not transfer between scales.")

P("3.7 The absolute price depends on graph construction; the comparison does not", size=11.5, bold=True,
  align="left", space_before=8, space_after=3)
P("Because k is chosen rather than measured, we recomputed everything at k = 4, 6 and 8. Median prices "
  "are 0.82%, 1.17% and 1.35% (Figure 4, Table 3): a 1.6-fold range, which we report as a genuine "
  "limitation on the absolute number. The same is true of the rule that defines a neighbour. A Delaunay "
  "triangulation of the same cells, whose median degree is also 6, gives a median price of 1.30%, and a "
  "radius graph whose radius was bisected per donor until the mean degree matched at 6 gives 0.77%. Across "
  "three constructions that share a mean degree of 6 but not a topology, the price spans 1.7-fold, so it is "
  "set mainly by how many neighbours a cell has and only weakly by which rule produced them. The comparison "
  "that carries the argument is unaffected in every construction: the price of severance stays 34- to "
  "56-fold below the random threshold, and the mass-matched disc never disconnects. The claim of this paper "
  "is a ratio and a shape dependence, not a constant.")

add_fig(os.path.join(FIG, "Fig4_sensitivity.png"), 6.0)
P("Figure 4. Sensitivity to graph construction. Price of severance as a function of k (4, 6, 8) for "
  "five donors, on a logarithmic scale, with the random-removal threshold of the same graphs (46.4%) shown "
  "for reference. The absolute price shifts by a factor of 1.6 across the three constructions; the ratio "
  "to random loss stays between 34 and 56 at every k.", size=9, align="left", space_before=2,
  space_after=10, spacing="single")

add_fig(os.path.join(FIG, "Fig3_scale_position.png"), 6.3)
P("Figure 3. Scale and position. (a) Price of severance against section size on log-log axes (five "
  "donors, three sizes, five positions each); the fitted slope is -0.56, close to the -0.5 expected when "
  "cost grows with the length of the cut while the denominator grows with its area. (b) Price at each of "
  "five cut positions across 27 donors, with interquartile range: a 1.18-fold span and no preferred "
  "plane.", size=9, align="left", space_before=2, space_after=10, spacing="single")

P("3.8 One rule sorts human lesion geometry", size=11.5, bold=True, align="left", space_before=8,
  space_after=3)
P("The results condense into a map (Figure 6, Table 5). Plot each lesion by the length it spans against "
  "its width; the equal-mass contours are hyperbolae, and the cortical thickness is a vertical line at "
  "about 2.5 mm. Lesions that fall in the point region - amyloid plaques at 50 um, spherical microinfarcts "
  "at 300 um, individual CAA-affected vessels - cannot disconnect anything, whatever their number. "
  "Lesions that are barriers in the sense that matters - a laminar band running millimetres parallel to "
  "the surface, a band of necrosis crossing a gyrus from pia to white matter, the wall of a territorial "
  "infarct with surviving tissue on both sides - span the section and sever. The map also contains a class "
  "that the two-dimensional picture cannot settle: lesions that are lines on a slide but rods in tissue, "
  "such as the columnar microinfarct and the electrode tract. Section 3.9 separates that class from the "
  "sheet.")

P("The clinical consequence is a reclassification, not a refinement. Two lesions of equal volume can sit "
  "on opposite sides of the divide: a 300 um sphere and a 300 um-thick band are both 'small lesions' by "
  "volume, and one is inert while the other severs a column of cortex from its neighbours. Conversely, a "
  "lacune that occupies a large volume is not severe because of that volume, nor because it is 15 mm long: "
  "it is a compact ovoid, and a compact ovoid does not separate. Volume and severity come apart precisely where the "
  "current literature treats them as synonyms [[smith2012,vanveluw2017,arvanitakis]].")

add_fig(os.path.join(FIG, "Fig6_clinical.png"), 6.3)
P("Figure 6. Geometry map of human lesions. Span against width, both logarithmic; grey contours mark "
  "lesions of equal mass as a fraction of an 11 mm block; the blue line marks the cortical thickness. "
  "Colour gives the dimensionality of the barrier, which is what decides the outcome: sheets (red) "
  "separate a block, rods (amber) separate a section but not a block, points (grey) do nothing. The map "
  "is drawn in the plane in which this paper's measurements were made; Figure 7 supplies the third "
  "dimension.", size=9, align="left", space_before=2, space_after=12, spacing="single")

P("3.9 In three dimensions only a sheet separates a block", size=11.5, bold=True, align="left",
  space_before=8, space_after=3)
P("A line that spans a section spans only a slab of the block it was cut from, so the separators priced so "
  "far could in principle be separators of drawings rather than of tissue. We therefore extruded each "
  "donor's densest window into a block 1.2 x 1.2 mm across and 342-485 um deep, 40 copies of the "
  "measured plane at the measured cell spacing, with no laminar variation in composition, and "
  "cut three lesions of fixed mass from the same block (Figure 7, Table 5). A cylinder 78-91 um in radius, "
  "removing 5.0% of the cells, left the largest component at 0.998 (range 0.985-1.000): the block stays "
  "whole, because paths route around a rod in the plane perpendicular to it. Two sheets 80 um thick, "
  "removing 7.5% and 7.7% - more tissue than the rod - split the block cleanly, to 0.504 and 0.552.")

P("The distinction is one of codimension, not of degree. A curve in three dimensions has a connected "
  "complement; a surface does not. The rod can be walked around in the two directions the block offers and "
  "the sheet cannot, and no amount of mass converted into length changes that. This is the argument that "
  "explained the failure of the disc in two dimensions, raised one dimension: in a plane a wall is a line "
  "segment and a rod is a point; in a block a wall is a sheet and a rod is a line. Lesion geometry must "
  "therefore be classified by dimension and not by aspect ratio.")

P("This corrects the intuition that motivated the study, and it does so in a way that sharpens the "
  "clinical claim. On a section, a 100 um column that crosses the cortical thickness severs it, and the "
  "microinfarct literature counts such a column as a lesion of consequence. In tissue it is not one: a rod "
  "2.5 mm long is still a rod. What severs is a barrier with extent in two directions - a laminar band "
  "along the surface, a band crossing a gyrus from pia to white matter - which is the shape pathologists "
  "already describe as a band rather than as a focus, and the shape that carries most of the variance in "
  "layered necrosis. The count of consequential lesions is smaller than the two-dimensional map implies, "
  "and the lesions it retains are the ones whose geometry is already recorded in words.")

add_fig(os.path.join(FIG, "Fig7_threeD.png"), 6.3)
P("Figure 7. The same block, three lesions. (a) A rod can be routed around; a sheet cannot. (b) Largest "
  "connected component as a fraction of survivors after cutting each lesion from the reconstructed block "
  "(five donors; bars are medians, whiskers the full range). A cylinder removing 5.0% of the cells leaves "
  "the block at 0.998; sheets removing 7.5% and 7.7% bipartition it. Mass favours the rod, and the rod "
  "still fails.", size=9, align="left", space_before=2, space_after=12, spacing="single")

# ---- tables
P("Tables", size=13, bold=True, align="left", space_before=10, space_after=6)

prof = pd.read_csv(os.path.join(WRK, "p2_price_profile.csv"))
pp = pd.read_csv(os.path.join(WRK, "p2_price_stats.json").replace("p2_price_stats.json", "p2_price_profile.csv"))
best = prof.loc[prof.groupby("donor").mass.idxmin()].sort_values("donor")
cells = pd.read_parquet(os.path.join(WRK, "seaad_cells.parquet"))
meta = cells.groupby("donor").agg(braak=("braak", "first"), cog=("cog", "first"), n=("x", "size"))
ROM = {"0": 0, "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}
def braak_num(v):
    s = str(v).replace("Braak", "").strip()
    return ROM.get(s, s) if s in ROM else s
rows = []
for _, r in best.iterrows():
    m = meta.loc[r.donor]
    rows.append([r.donor, int(m.n), braak_num(m.braak), round(r.mass * 100, 2), int(r.cut_cells),
                 f"{r.giant_after:.3f}", f"{r.second_after:.3f}"])
table(["Donor", "Cells", "Braak", "Price (%)", "Cut cells", "Largest comp.", "Isolated frag."],
      rows,
      "Table 1. Price of severance in 27 donors. Price is the fraction of cells in the cheapest balanced "
      "cut at n = 6,000 cells; cut cells is the absolute size of that set; the last two columns give the "
      "fraction of surviving cells in the largest connected component and in the isolated fragment after "
      "the cut.",
      note="Median price 1.02% (IQR 0.81-1.11); median 61 cut cells; median largest component 0.798.",
      widths=[1.3, 0.8, 0.6, 0.8, 0.9, 1.1, 1.1])

table(["Operation at matched mass", "Mass (% of cells)", "Largest component", "Disconnects?"],
      [["Random deletion", "46.4", "0.50", "yes, at threshold"],
       ["Random deletion", "1.0", "1.000", "no"],
       ["Compact disc", "1.0", "1.000", "no"],
       ["Compact disc", "up to 46", "1.000", "no, at any mass tested"],
       ["Unbalanced cut (corner stranded)", "0.52", "0.91", "partially (9% stranded)"],
       ["Balanced severance (this study)", "1.02", "0.798", "yes (20% stranded)"],
       ["Traversing band", "3", "0.50", "yes"],
       ["Half-length band", "16", "1.000", "no"]],
      "Table 2. The price ladder. Equal expenditures of tissue produce categorically different outcomes "
      "depending on their shape. Values are medians across donors for the cut-based rows and across "
      "sweeps for the band rows.",
      widths=[2.2, 1.1, 1.1, 1.5])

table(["Quantity", "Median", "IQR"],
      [["Cut at q = 0.20", "1.28%", "1.12-1.47%"],
       ["Cut at q = 0.35", "1.32%", "1.18-1.58%"],
       ["Cut at q = 0.50", "1.23%", "1.10-1.40%"],
       ["Cut at q = 0.65", "1.20%", "1.08-1.47%"],
       ["Cut at q = 0.80", "1.12%", "0.88-1.28%"],
       ["k = 4 (5 donors)", "0.82%", "-"],
       ["k = 6 (5 donors)", "1.17%", "-"],
       ["k = 8 (5 donors)", "1.35%", "-"],
       ["Elongation of the cut set", "38.5 : 1", "31-52"],
       ["Thickness of the cut set", "72 um", "54-96"],
       ["Cut spacing / section spacing", "1.06", "1.02-1.11"]],
      "Table 3. Position profile, construction sensitivity and cut anatomy. The first five rows are the 27 "
      "donors at k = 6 (price as a fraction of cells at each cut position); the next three are the "
      "five-donor subset used for the k sweep; the last three summarise the geometry of the optimal cut.",
      note="Friedman test across the five positions: chi-square = 3.6, p = 0.46.",
      widths=[2.4, 1.3, 1.2])

sc = pd.read_csv(os.path.join(WRK, "p2_scaling.csv"))
g = sc.groupby("n").price.agg(["median", "min", "max"])
rows4 = [[f"{int(n):,}", f"{g['median'][n]*100:.2f}",
          f"{g['min'][n]*100:.2f}-{g['max'][n]*100:.2f}", "-"] for n in g.index]
rows4 += [["3,000 -> 6,000", "1.80 -> 1.12", "", "x0.60"],
          ["6,000 -> 12,000", "1.12 -> 0.83", "", "x0.60"]]
table(["Cells per section", "Median price (%)", "Range (%)", "Expected for 1/L"],
      rows4,
      "Table 4. Size scaling. Log-log slope of price against section size is -0.56 (five donors, three "
      "sizes, five positions each), consistent with a cost proportional to the length of the cut divided "
      "by the area of the piece.",
      widths=[1.6, 1.5, 1.4, 1.4])

table(["Lesion", "Shape", "Span (mm)", "Width (mm)", "Mass (%)", "Severs?", "Largest comp."],
      [["Amyloid plaque", "sphere", "0.05", "0.05", "<0.1", "no", "1.000"],
       ["Spherical microinfarct", "sphere", "0.30", "0.30", "~0.1", "no", "1.000"],
       ["CAA-affected vessel", "tube", "0.10", "0.05", "<0.1", "no", "1.000"],
       ["Columnar microinfarct", "rod", "2.5", "0.10", "~1", "no", "0.998"],
       ["Electrode tract (DBS)", "rod", "2.5", "1.27", "~3", "no", "0.998"],
       ["Lacune", "ovoid", "15", "5", ">10", "no", "1.000"],
       ["Laminar band (necrosis)", "sheet", "8.0", "0.08", "~2", "yes", "0.50"],
       ["Band crossing a gyrus", "sheet", "2.5", "0.08", "~1", "yes", "0.50"],
       ["Territorial infarct wall", "sheet", "30", "0.5", ">10", "yes", "0.50"]],
      "Table 5. Geometry of human lesions against the computed threshold. Mass is the fraction of an "
      "11.6 mm block removed by a spanning lesion of the stated dimensions, computed for a column through "
      "the 2.5 mm cortical thickness and, for sheets, for a band of the stated span and thickness; the "
      "verdict follows from Figure 2 for the two-dimensional comparison and from Figure 7 for the "
      "three-dimensional one, which is why rods and spheres carry 1.000 or 0.998.",
      widths=[1.6, 0.6, 0.75, 0.8, 0.75, 0.7, 0.85])

# ----------------------------------------------------------------- 4 discussion
doc.add_page_break()
P("4. Discussion", size=13, bold=True, align="left", space_before=0, space_after=6)

P("The result of this study is a change of variable. Lesion severity in cortex has been expressed as a "
  "quantity of tissue - volume, area, burden, count - for as long as these lesions have been described. "
  "We find that the quantity that determines whether a lesion disconnects the tissue is a length: the "
  "distance over which it interrupts paths, and, in a block of tissue, the two-dimensional extent over "
  "which it does so. A sheet that spans the cortex severs it at 1% of cells; a "
  "barrier of four times that mass which does not span it does nothing at all. The two are not points on "
  "a continuum of severity. They are different operations on a graph.")

P("This reframes a set of persistent puzzles. Plaque burden correlates weakly with cognition and much "
  "late-life decline is unattributed to common pathologies [[nelson2012,boyle]]; part of the explanation "
  "has been sought in soluble oligomers, in co-pathology, and in reserve [[nelson2019]]. Geometry offers a "
  "complementary and simpler account: plaques are points, 50 um across, and no arrangement of points of "
  "that size can disconnect a cortical graph, so a burden metric built on them is measuring something "
  "that cannot act through the mechanism that matters. The same argument applies with more force to "
  "microinfarct counts, which treat a 300 um sphere and a 300 um column as one event each "
  "[[smith2012,vanveluw2017,arvanitakis]]. Both are inert in the three-dimensional reconstruction, which "
  "is the simplest account of why microinfarct counts have been so hard to tie to cognition: the counts "
  "enumerate shapes that cannot disconnect, and the currency of the count is not convertible. What is "
  "convertible is the laminar band, which the same series record in words rather than in numbers.")

P("The same variable supplies a mechanism for a success of network neuroimaging. Hub-based models predict "
  "the anatomy of many brain disorders because hubs concentrate paths [[crossley]]: a lesion placed on a "
  "hub, or a line drawn through one, severs more routes than its size implies. Severance length and hub "
  "status are two descriptions of the same fact about paths, one measured in tissue and one in a "
  "connectome.")

P("The vascular result deserves emphasis because it is negative and constrains models. We expected vessels "
  "to act as natural cut sets, since perivascular spaces are the tissue's only pre-existing linear "
  "discontinuities [[iadecola]]. They do not: deleting perivascular shells disconnects tissue no more "
  "cheaply than deleting random cells, and the optimal cut ignores them. Cortical tissue is, under this "
  "operation, structureless - a homogeneous medium with no grain, which is why the price is nearly "
  "independent of position. Vascular injury must therefore act by creating discrete barriers (the "
  "laminar band, the band that crosses a gyrus) rather than by degrading a network of favoured channels. "
  "This is "
  "consistent with the observation that it is the focal, not the diffuse, vascular lesion that carries "
  "the cognitive signal [[arvanitakis,smith2012]].")

P("The relation to percolation theory is one of duality, and the duality is useful. Percolation asks how "
  "much can be removed before the graph falls apart; the answer for cortex is 46.4% and it is a property "
  "of the tissue's connectivity [[otuya_p1]]. Severance asks how little must be removed to divide it; the "
  "answer is 1% and it is a property of the tissue's geometry. The two are not inverses, and neither "
  "implies the other: a graph can be robust to error and fragile to attack by construction, and cortex "
  "is [[albert,schneider]]. Reporting only one of them, as the burden literature effectively does, "
  "describes half the object.")

P("Three predictions follow, and each is testable with existing data. First, in any preparation where "
  "lesion geometry can be manipulated independently of lesion volume, a sheet lesion should produce a "
  "larger disruption of evoked or resting coherence than an equal-volume rod; this can be tested in "
  "organotypic slice with two-photon lesioning, where the two geometries are easy to create and the "
  "outcome is measurable. Second, in human tissue, the per-lesion effect size of laminar bands on regional "
  "measures should exceed that of columnar microinfarcts once volume is matched, and the effect of the "
  "column should be no larger than that of an equal-volume sphere - a prediction that runs against the "
  "microinfarct literature and is therefore the sharper test. Third, the price per unit area of barrier "
  "should be conserved across cortical areas and across species, since it depends on packing rather than on "
  "cytoarchitecture; a comparably resolved dataset from mouse or macaque cortex would confirm or refute "
  "it. Each prediction has a clear falsifier: if a sheet and a rod of matched mass produce equal deficits, "
  "the account fails.")

P("For clinical practice the proposal is concrete and cheap. Lesion severity should be reported as the "
  "area of barrier a lesion creates: for a laminar band, its extent along the surface multiplied by its "
  "thickness; for a band crossing a gyrus, the length of the crossing. Where such a barrier spans the "
  "thickness, the lesion is by our computation capable of isolating a column of cortex however thin it is, "
  "which is a statement that volume-based grading cannot make. And the complementary statement matters "
  "just as much: a focus that is a rod - the columnar microinfarct, the lacune, the electrode tract - is "
  "incapable of isolating anything, however long it is, and that is a prediction about the clinic that "
  "volume grading gets exactly backwards.")

P("The most immediate application is to trajectories. Deep brain stimulation, biopsy, and cell-delivery "
  "catheters all create rods whose length is chosen by the surgeon and whose volume is incidental. The "
  "three-dimensional reconstruction says that such a tract does not sever a column of cortex at all, at "
  "3% of the local tissue or at any other mass, because the tissue routes around it; the 1.5% of tissue a "
  "1.27 mm tract removes is a cost in cells, not a disconnection. That is reassuring for the procedures and "
  "unflattering for the intuition, and it follows from the same codimension argument that makes a sheet "
  "lethal at 2-3%.")

P("4.1 Limitations", size=11.5, bold=True, align="left", space_before=8, space_after=3)
P("Five limitations bound the claims. The data are two-dimensional sections, and although Section 3.9 "
  "rebuilds a block in depth, that block is a synthetic extrusion of a measured plane: the z axis carries "
  "the measured cell spacing but not measured laminar structure, cell-type composition, or the real "
  "trajectories of fibres and vessels, so the three-dimensional test establishes a topological principle "
  "rather than a measured price for a 2.5 mm column. Edges are unweighted and undirected: a synapse-dense "
  "pair and a sparse pair are treated alike, and no direction of information flow is represented, so we "
  "price structural possibility rather than communication. The absolute price depends on k and on the "
  "neighbour rule by a factor of 1.6-1.7, which is reported rather than hidden. Only one cortical region, "
  "the middle temporal gyrus, is analysed; the position-independence result suggests the price will "
  "transfer, but that is a prediction, not a measurement. And the minimum cut is an adversarial "
  "construction: it prices what a lesion could do, not what a particular lesion did, so it is a bound on "
  "severity rather than an estimate of any individual's deficit.")

P("4.2 Relation to our earlier work", size=11.5, bold=True, align="left", space_before=8, space_after=3)
P("The companion study established that lesion geometry, not disease stage, governs percolation collapse, "
  "and that the random-removal threshold of cortical tissue is conserved at 0.46 [[otuya_p1]]. The present "
  "work takes the geometry result to its dual and shows that the conserved quantity on the other side of "
  "the duality is a price per unit length. A separate framework proposed that synaptic energy failure "
  "sets the timing of onset in sporadic disease [[otuya_metab]]; the two are compatible, since energy "
  "failure degrades edges while geometry determines which edges matter. Neither earlier study computed a "
  "minimum cut, and neither could have produced the mass-matched comparison that carries the argument "
  "here.")

P("5. Conclusion", size=13, bold=True, align="left", space_before=12, space_after=6)
P("Cortical tissue is cheap to cut and expensive to wear away. One percent of its cells, arranged as a "
  "sheet that spans it, divides it into two objects; forty-six percent, scattered at random, is required "
  "to do the same; and no compact lesion of any size will do it at all. Whether a lesion severs therefore "
  "depends on two things that pathology rarely records: whether its barrier has extent in two directions, "
  "and how far that extent runs. A rod - the columnar microinfarct, the electrode tract, the lacune - does "
  "not sever, however long it is; a band does, at 2-3% of the tissue. The severity of a focal lesion is a "
  "barrier area, not a mass, and the lesions that matter are the ones whose geometry current volume-based "
  "grading discards. Measuring that geometry is free, and it is the measurement the physics of the tissue "
  "asks for.")

# ----------------------------------------------------------------- declarations
P("Declarations", size=12, bold=True, align="left", space_before=12, space_after=4)
for t in ["**Ethics.** This study is a computational reanalysis of de-identified, publicly available human "
          "post-mortem tissue data released under the SEA-AD data-use agreement. No new human subjects "
          "research was performed.",
          "**Funding.** None. This work received no grant or institutional support.",
          "**Competing interests.** The author declares no competing interests.",
          "**Author contributions.** B.G.O. conceived the study, performed all analyses, wrote the "
          "manuscript, and approved the final version.",
          "**Data availability.** All primary data are available from the SEA-AD portal "
          "(https://sea-ad.org) under its data-use terms. Derived tables generated in this study are "
          "provided in the supplementary information and in the code repository.",
          "**Code availability.** All code required to reproduce every number and figure, including the "
          "exact minimum-cut implementation, is archived at "
          "https://github.com/Benjaminotuya1/cortical-percolation-geometry.",
          "**Acknowledgements.** The author thanks the SEA-AD consortium and the donors and families who "
          "made the tissue available."]:
    P(t, size=10.5, space_after=4)

# ----------------------------------------------------------------- references
P("References", size=13, bold=True, align="left", space_before=14, space_after=4)
for i, k in enumerate(ORDER, 1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Inches(0.35)
    p.paragraph_format.first_line_indent = Inches(-0.35)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    r = p.add_run(f"{i}. {REFS[k]}")
    r.font.size = Pt(10)
    r.font.name = "Times New Roman"

path = os.path.join(OUT, "01_Manuscript.docx")
doc.save(path)
missing = [k for k in REFS if k not in ORDER]
print("saved", path)
print("REFS cited", len(ORDER), "defined", len(REFS), "uncited", missing)
print("body words approx", words[0])
