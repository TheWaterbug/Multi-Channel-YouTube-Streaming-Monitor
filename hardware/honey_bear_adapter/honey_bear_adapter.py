"""
Honey-bear jar transfer adapter.

A double-female threaded coupler that mates two honey-bear bottle necks
mouth-to-mouth so one can be poured into the other with zero leakage.

Sealing principle
-----------------
Screw threads always weep a little along the helix, so we do NOT rely on
them to seal.  Instead the coupler has a solid internal flange (a "septum")
midway along its length.  As each bottle is tightened, the flat top rim
(lip) of its neck is pressed against this flange face, forming a flat
face-seal.  The flange has a central bore so honey flows through when the
assembly is inverted.  Honey's high viscosity makes the face-seal very
forgiving.

Default dimensions target the SPI/GPI 38-400 neck finish (~38 mm thread
OD, 6 TPI single start).  All values are parametric -- if the fit is
loose or tight, adjust NECK below and re-run.  Everything is in millimetres.
"""

import cadquery as cq

# ---------------------------------------------------------------------------
# Neck finish (SPI 38-400).  Measure your own bottle and override if needed.
# ---------------------------------------------------------------------------
TPI            = 6.0                 # threads per inch (400 finish, 38 mm)
PITCH          = 25.4 / TPI          # axial distance between thread crests
THREAD_MAJOR_D = 37.85               # neck thread outside (crest) diameter
THREAD_MINOR_D = 35.20               # neck thread root diameter
NECK_BORE_D    = 32.36               # inside opening of the bottle neck

# ---------------------------------------------------------------------------
# Printing / fit
# ---------------------------------------------------------------------------
CLEAR_RAD      = 0.25                # radial clearance so it threads by hand
THREAD_LEN     = 9.0                 # engaged thread length per side
FLANGE_T       = 3.0                 # thickness of central sealing flange
FLANGE_BORE_D  = 30.0               # flow hole through the flange (< neck bore
                                     # so the flange face overlaps the lip)
WALL           = 4.3                 # wall thickness around the female thread
LEAD_IN        = 1.2                 # chamfer at each mouth to start the thread

# ---------------------------------------------------------------------------
# Derived geometry
# ---------------------------------------------------------------------------
r_core   = THREAD_MINOR_D / 2.0 + CLEAR_RAD          # clearance bore radius
r_crest  = THREAD_MAJOR_D / 2.0 + CLEAR_RAD          # groove outer radius
th_depth = r_crest - r_core                          # radial thread depth
th_width = PITCH * 0.55                              # axial width of the tooth
outer_r  = r_crest + WALL
H        = 2 * THREAD_LEN + FLANGE_T                 # total height


def male_thread_solid(z0, length):
    """A right-handed 'male' thread envelope (neck root cylinder + helical
    tooth), inflated by clearance.  Subtracting this from the body carves a
    matching female thread."""
    core = cq.Solid.makeCylinder(r_core, length, cq.Vector(0, 0, z0))

    # add a little extra height so the helix fully spans the region
    helix = cq.Wire.makeHelix(pitch=PITCH, height=length + PITCH, radius=r_core)
    helix = helix.translate(cq.Vector(0, 0, z0 - PITCH / 2.0))
    profile = (
        cq.Workplane("XZ", origin=(r_core, 0, z0))
        .moveTo(0, -th_width / 2.0)
        .lineTo(th_depth, 0)
        .lineTo(0, th_width / 2.0)
        .close()
    )
    tooth = profile.sweep(cq.Workplane(obj=helix), isFrenet=True).val()

    thread = core.fuse(tooth)
    # trim the helical overhang back to the region so it can't eat the flange
    clip = cq.Solid.makeCylinder(outer_r + 5, length, cq.Vector(0, 0, z0))
    return thread.intersect(clip)


# ---- solid body: cylinder, then cut both female threads and the flow bore --
body = cq.Solid.makeCylinder(outer_r, H)

bottom = male_thread_solid(0.0, THREAD_LEN)
top    = male_thread_solid(H - THREAD_LEN, THREAD_LEN)
body = body.cut(bottom).cut(top)

# central flow bore through the flange only (the thread regions are already
# opened up by the core cylinders above)
flange_bore = cq.Solid.makeCylinder(FLANGE_BORE_D / 2.0, H)
body = body.cut(flange_bore)

# ---- lead-in countersinks at both mouths so the bottle starts easily ------
# A short cone funnels the neck into the thread start.
cone_bottom = cq.Solid.makeCone(r_crest + 0.8, r_core, LEAD_IN,
                                cq.Vector(0, 0, 0))
cone_top = cq.Solid.makeCone(r_core, r_crest + 0.8, LEAD_IN,
                             cq.Vector(0, 0, H - LEAD_IN))
body = body.cut(cone_bottom).cut(cone_top)

# ---- hex grip flats on the outside (aid a firm hand grip) -----------------
import math
flat_radius = outer_r - 0.6
vertex_dia = 2 * flat_radius / math.cos(math.pi / 6)
hex_prism = cq.Workplane("XY").polygon(6, vertex_dia).extrude(H).val()
body = body.intersect(hex_prism)

result = cq.Workplane(obj=body)

# ---------------------------------------------------------------------------
solid = result.val()
print("valid   :", solid.isValid())
bb = solid.BoundingBox()
print("bbox mm :", round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2))
print("volume  :", round(solid.Volume() / 1000.0, 2), "cm^3")

cq.exporters.export(result, "honey_bear_adapter_38-400.step")
cq.exporters.export(result, "honey_bear_adapter_38-400.stl")
print("exported STEP + STL")
