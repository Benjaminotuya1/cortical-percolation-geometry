# -*- coding: utf-8 -*-
"""Line-oriented fixes for the external-review points."""
import io, os

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "p2_07_manuscript.py")
L = io.open(SRC, encoding="utf-8").read().split("\n")
done = []

def find(sub, start=0):
    for i in range(start, len(L)):
        if sub in L[i]:
            return i
    raise SystemExit("NOT FOUND: " + sub[:70])

def sub_at(sub, new, tag):
    i = find(sub)
    L[i] = L[i].replace(sub, new)
    done.append(tag)

# 1. new paragraph after graph construction
i = find('P("2.3 Balanced severance"')
NEW = '''P("Two properties of this construction bound what it can mean. An edge marks proximity, not a synapse: "
  "two centroids 11 um apart need not share a process, and no projection - axonal or dendritic - is "
  "represented across a distance of more than a few cell diameters. The graph is therefore a model of "
  "local coupling, the neuropil-scale substrate that a microinfarct, a laminar band or an interstitial "
  "lesion physically destroys, and not a model of long-range tractography. The severance result survives "
  "that restriction for a reason worth stating plainly: a focal lesion does not have to be a barrier in "
  "order to interrupt an axon, because it transects every fibre that passes through it, whatever its "
  "shape. What the barrier decides is not axonal through-traffic but whether the surviving tissue is still "
  "one connected object for local propagation, and that is the only question this paper answers.")
'''.rstrip("\n").split("\n")
L[i:i] = NEW
done.append("2.2 proximity paragraph")

# 2. abstract: resolution qualifier
sub_at("(interquartile range 0.81-1.11%), or 61 cells and 144 intercellular links over an 11.6 mm path - ",
       '"at 6,000 cells per section (interquartile range 0.81-1.11%), or 61 cells and 144 links over an 11.6 mm path - "',
       "abstract n-qualifier")

# 3. abstract trims to keep under 300 words
i = find('"produce at any mass up to 46%. The price hardly depends on where the cut is "')
L[i:i+2] = ['  "produce at any mass up to 46%. The price hardly depends on cut position (1.18-fold), scales as "',
            '  "1/L with field size (slope -0.56), and yields a cut 38.5-fold "']
done.append("abstract trim 1")
sub_at('"width beyond 200 um adds nothing. Rebuilt in three dimensions, span "',
       '"width beyond 200 um adds nothing. In three dimensions, span "', "abstract trim 2")
sub_at('"consequential pathology. Plaques, spherical microinfarcts and columnar microinfarcts are points or "',
       '"consequential pathology. Plaques, spherical and columnar microinfarcts are points or "', "abstract trim 3")

# 4. 3D model named as an extrusion
sub_at('P("2.8 Three-dimensional reconstruction"', 'P("2.8 Extruded three-dimensional model"', "2.8 heading")
sub_at('"A section is a thin sample, and a line that spans a section spans only a slab, so we rebuilt the "',
       '"A section is a thin sample, and a line that spans a section spans only a slab, so we built an "', "2.8 first line")
sub_at('"neighbourhood of the densest region of five donors in depth. Section coordinates (x, y) served as the "',
       '"extruded block: the measured plane repeated in depth, not an anatomical reconstruction. There is no "', "2.8 second line")
sub_at('"tangential plane and depth z was synthesised: 40 layers separated by the donor\'s median "',
       '"laminar variation across z, no change in cell type or packing, and no vertical fibre architecture. "\n  "What the extrusion can test is the one property it does preserve, the topology of the barrier. Section "\n  "coordinates (x, y) served as the tangential plane and depth z was synthesised: 40 layers separated by the donor\'s median "',
       "2.8 caveat")

# 5. 3.9 wording
sub_at('"far could in principle be separators of drawings rather than of tissue. We rebuilt each donor\'s densest "',
       '"far could in principle be separators of drawings rather than of tissue. We therefore extruded each "', "3.9 line 1")
sub_at('"window as a block 1.2 x 1.2 mm across and 342-485 um deep, 40 layers at the measured cell spacing, and "',
       '"donor\'s densest window into a block 1.2 x 1.2 mm across and 342-485 um deep, 40 copies of the "\n  "measured plane at the measured cell spacing, with no laminar variation in composition, and "',
       "3.9 line 2")

# 6. lacune is an ovoid
sub_at('["Lacune", "sphere", "15", "5", ">10", "no", "1.000"],',
       '["Lacune", "ovoid", "15", "5", ">10", "no", "1.000"],', "table 5 lacune")
sub_at('"it is a sphere, and a sphere does not separate.',
       '"it is a compact ovoid, and a compact ovoid does not separate.', "3.8 lacune sentence")

# 7. reference 38 moved to where it belongs
sub_at('"hybridisation [[chen,adkp]]. The release analysed here contains 1,887,729 cells with segmented centroids "',
       '"hybridisation [[chen]]. The release analysed here contains 1,887,729 cells with segmented centroids "', "2.1 ref fix")
sub_at('"(rho = +0.01). Diffuse vascular loss thins the tissue; it does not pre-cut it. This matters for how "',
       '"(rho = +0.01). Spatially resolved maps of these pathologies, which would test geometry rather than stage "\n  "directly, are only now being released [[adkp]]. Diffuse vascular loss thins the tissue; it does not pre-cut it. This matters for how "',
       "3.5 adkp citation")

io.open(SRC, "w", encoding="utf-8").write("\n".join(L))
print("applied:", len(done))
for d in done:
    print("  -", d)
