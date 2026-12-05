"""Add a companion-paper disclosure to Paper 1's cover letter (inserted after the practical points)."""
import copy, os
from docx import Document

P = r"C:\Users\otuya\OneDrive\Documents\001_manuscrip writing\Percolation_Paper\03_Cover_Letter.docx"
d = Document(P)
paras = d.paragraphs

anchor = None
for p in paras:
    if p.text.startswith("Some practical points."):
        anchor = p
        break
assert anchor is not None

TEXT = ("A companion manuscript by the same author uses the same data release and the same graph "
        "construction to ask the complementary question: how little tissue a focal lesion must remove "
        "to divide a column of cortex from its neighbours. It cites the present paper for the "
        "random-loss threshold against which that price is measured. The two papers share the dataset "
        "and the graph construction and nothing else \u2014 no text, no figure, no result \u2014 and each "
        "is written to stand alone. The companion is being submitted separately, and I am disclosing it "
        "here so that neither submission can be read as a divided publication.")

new = copy.deepcopy(anchor._p)
anchor._p.addnext(new)
from docx.text.paragraph import Paragraph
para = Paragraph(new, anchor._parent)
for r in list(para.runs)[1:]:
    r._r.getparent().remove(r._r)
para.runs[0].text = TEXT

d.save(P)
print("paper 1 cover letter:", len(" ".join(x.text for x in d.paragraphs).split()), "words")
