"""End equipment under the bumper beams, each its own model (Customize > Front End / Rear End).

The catalogue's construction-details code words (p. 209) offer, at the front or each end:
step boards (standard), a hanging step-board with hand-rail, a wooden pilot, an iron pilot.
Each is built at the front (+Y); the game turns the same model round for the rear.
Coordinates as porter.py (body heights, before the DROP).
"""
from mathutils import Vector

import porter as P
from geom import tube
import porter_details as D

Z_PILOT_BOT = 0.09 + P.DROP          # pilot sill 9 cm above the rail


def beam_hw(gauge):
    return P.planes(gauge)["cyl"] + 0.16


def ref_span(inset):
    """Width across the end between the insets on 3 ft, for spaced(ref=...)."""
    return 2 * (beam_hw(P.GAUGES["3ft"]) - 0.02 - inset)


def slab(m, mat, p0, p1, wdir, w, t):
    """A box along p0 -> p1, w wide along wdir (made square to the run), t thick."""
    p0, p1 = Vector(p0), Vector(p1)
    run = (p1 - p0).normalized()
    wv = Vector(wdir)
    wv = (wv - run * wv.dot(run)).normalized()
    tv = run.cross(wv).normalized()
    c = [p + a * wv * w / 2 + b * tv * t / 2 for p in (p0, p1) for a in (-1, 1) for b in (-1, 1)]
    # corners: index = 4 * end + 2 * (a > 0) + (b > 0)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    m.faces(mat, [[c[i] for i in q] for q in quads])


def steps(m, gauge):
    """Step boards either side of the drawhead, reaching out past the beam (No. 26's rear step),
    hung from under the beam end; they stop short of the knuckle (HALF + 0.15)."""
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.22, s * 0.58))
        y0, y1 = P.HALF - 0.08, P.HALF + 0.13
        zs = P.Z_STEP
        m.box("beam", x0, x1, y0, y1, zs, zs + 0.03)
        for xh in (s * 0.25, s * 0.55):
            m.box("body", xh - 0.012, xh + 0.012, P.HALF - 0.05, P.HALF - 0.02, zs + 0.03, P.Z_BEAM0)
            # a brace from the hanger out under the board's outer edge
            m.box("body", xh - 0.01, xh + 0.01, P.HALF - 0.05, y1 - 0.02, zs - 0.012, zs)
        for xx in D.spaced(x0 + 0.03, x1 - 0.03, 0.06):
            m.box("steel", xx - 0.004, xx + 0.004, y0 + 0.01, y1 - 0.01, zs + 0.03, zs + 0.035)


def footboard(m, gauge):
    """Hanging step-board across the end, with a hand-rail on posts from the beam top."""
    hw = beam_hw(gauge) - 0.02
    zs = P.Z_STEP
    y0, y1 = P.HALF - 0.14, P.HALF + 0.12          # stops short of the knuckle (HALF + 0.15)
    m.box("beam", -hw, hw, y0, y1, zs, zs + 0.045)
    m.box("steel", -hw, hw, y1 - 0.004, y1 + 0.004, zs - 0.01, zs + 0.045)           # angle nosing
    for xh in (-hw + 0.06, -0.24, 0.24, hw - 0.06):
        m.box("body", xh - 0.03, xh + 0.03, y0 + 0.02, y0 + 0.032, zs, P.Z_BEAM0 + 0.05)    # hangers
        tube(m, "body", [(xh, y0 + 0.03, zs + 0.02), (xh, y1 - 0.02, zs + 0.02)], 0.01, seg=6)
    for xx in D.spaced(-hw + 0.05, hw - 0.05, 0.08, ref=ref_span(0.05)):
        m.box("steel", xx - 0.004, xx + 0.004, y0 + 0.01, y1 - 0.01, zs + 0.045, zs + 0.05)
    # hand-rail: two posts on the beam top, the rail across between them
    zt = P.Z_BEAM1 + 0.01
    yr = P.HALF - 0.07
    zr = zt + 0.72
    for xp in (-hw + 0.08, hw - 0.08):
        m.cyl("body", (xp, yr, zt + 0.015), "z", 0.035, 0.03, seg=10)               # foot flange
    tube(m, "steel", [(-hw + 0.08, yr, zt), (-hw + 0.08, yr, zr - 0.06), (-hw + 0.14, yr, zr),
                      (hw - 0.14, yr, zr), (hw - 0.08, yr, zr - 0.06), (hw - 0.08, yr, zt)], 0.016, seg=8)


def _pilot_lines(gauge):
    """Top rail (straight, under the beam) and the V-shaped sill, as x -> (y_top, y_bot)."""
    hw = beam_hw(gauge) - 0.02
    y_top = P.HALF - 0.03
    nose, wing = P.HALF + 0.14, P.HALF - 0.04

    def y_bot(x):
        return nose - (nose - wing) * abs(x) / hw
    return hw, y_top, y_bot


def wood_pilot(m, gauge):
    """Wooden pilot: slats from a header under the beam down to a V sill, iron-strapped."""
    hw, y_top, y_bot = _pilot_lines(gauge)
    zt, zb = P.Z_BEAM0, Z_PILOT_BOT
    m.box("pilot", -hw, hw, y_top - 0.10, y_top + 0.01, zt - 0.07, zt)           # header
    for x in D.spaced(-hw + 0.03, hw - 0.03, 0.085, ref=ref_span(0.03)):
        slab(m, "pilot", (x, y_top - 0.01, zt - 0.06), (x, y_bot(x) - 0.01, zb + 0.03), (1, 0, 0), 0.05, 0.035)
    # sill: two timbers meeting at the nose, iron shoe on the bottom
    for s in (-1, 1):
        slab(m, "pilot", (0, y_bot(0), zb + 0.03), (s * hw, y_bot(hw), zb + 0.03), (0, 0, 1), 0.07, 0.05)
        slab(m, "body", (0, y_bot(0) + 0.005, zb - 0.003), (s * hw, y_bot(hw) + 0.005, zb - 0.003), (0, 1, 0),
             0.06, 0.012)
    # iron nose strap from the header down to the point
    slab(m, "body", (0, y_top + 0.012, zt - 0.05), (0, y_bot(0) + 0.016, zb + 0.06), (1, 0, 0), 0.07, 0.01)
    # braces back to the frames
    xf = P.planes(gauge)["frame_in"] - 0.03
    for s in (-1, 1):
        tube(m, "body", [(s * xf, P.Y_BEAM_F - 0.05, P.Z_BEAM0 - 0.02), (s * xf * 0.6, y_bot(0) - 0.12, zb + 0.10)],
             0.014, seg=6)


def iron_pilot(m, gauge):
    """Iron pilot: round bars from a header to a flat-bar V sill."""
    hw, y_top, y_bot = _pilot_lines(gauge)
    zt, zb = P.Z_BEAM0, Z_PILOT_BOT
    m.box("pilot", -hw, hw, y_top - 0.06, y_top + 0.01, zt - 0.05, zt)
    for x in D.spaced(-hw + 0.03, hw - 0.03, 0.065, ref=ref_span(0.03)):
        tube(m, "pilot", [(x, y_top - 0.01, zt - 0.04), (x, y_bot(x) - 0.01, zb + 0.03)], 0.014, seg=6)
    for s in (-1, 1):
        slab(m, "pilot", (0, y_bot(0), zb + 0.03), (s * hw, y_bot(hw), zb + 0.03), (0, 0, 1), 0.06, 0.016)
    xf = P.planes(gauge)["frame_in"] - 0.03
    for s in (-1, 1):
        tube(m, "body", [(s * xf, P.Y_BEAM_F - 0.05, P.Z_BEAM0 - 0.02), (s * xf * 0.6, y_bot(0) - 0.10, zb + 0.10)],
             0.014, seg=6)


ENDS = {"steps": steps, "footboard": footboard, "woodpilot": wood_pilot, "ironpilot": iron_pilot}
REAR_ENDS = ("steps", "footboard")   # the crew boards at the back, so no pilot there
