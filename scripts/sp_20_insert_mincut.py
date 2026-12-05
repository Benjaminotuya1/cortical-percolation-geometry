import copy, shutil, os, docx
from docx.text.paragraph import Paragraph

SRC = r"C:\Users\otuya\OneDrive\Documents\001_manuscrip writing\Percolation_Paper\01_Manuscript.docx"
BAK = os.path.join(os.environ["TEMP"], "01_Manuscript_backup_pre_mincut.docx")
shutil.copy2(SRC, BAK)

TXT = ("A fourth quantity follows from the same construction, and it sets the scale for the comparison. "
       "The global minimum cut between opposing margins of a patch is its cheapest disconnection. Across all "
       "27 donors it costs a median of 31 cells out of 6,000 \u2014 0.52% (IQR 0.34\u20130.58%), 48 links \u2014 and "
       "the price falls as the patch grows: 0.67% at 3,000 cells, 0.52% at 6,000 and 0.34% at 12,000, a "
       "log\u2013log slope of \u22120.52, which is the 1/L scaling that a through-going cut requires. This is an "
       "exchange rate rather than an observation: no donor here carries a mapped lesion of that kind, and an "
       "infarct extracts the price only if it happens to lie at the geometric waist of the section. Read "
       "against 46% for scattered loss and 0.644 for the compact field of Section 3.7, it says that the "
       "difference between a silent lesion and a catastrophic one is entirely a difference of arrangement.")

d = docx.Document(SRC)
anchor = None
for p in d.paragraphs:
    if p.text.strip().startswith("Third, edges rather than nodes"):
        anchor = p
        break
assert anchor is not None, "anchor not found"
assert "min-cut" not in " ".join(x.text for x in d.paragraphs), "already inserted"

new_el = copy.deepcopy(anchor._p)
anchor._p.addnext(new_el)
np_ = Paragraph(new_el, anchor._parent)
runs = np_.runs
runs[0].text = TXT
for r in runs[1:]:
    r._r.getparent().remove(r._r)
d.save(SRC)

chk = docx.Document(SRC)
hit = [i for i, p in enumerate(chk.paragraphs) if p.text.startswith("A fourth quantity")]
print("inserted at paragraph", hit)
print("words in new paragraph:", len(TXT.split()))
print("total body words:", sum(len(p.text.split()) for p in chk.paragraphs))
