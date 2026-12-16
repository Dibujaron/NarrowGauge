"""The Porter's two cabs, each its own model so the game can swap them (Customize > Cab).

  wood   the catalogue's standard cab, after the No. 26 photograph: posts, rails and a
         mullion standing proud of a recessed panelled wall, a moulding round the big lower
         panel, two equal windows a side, each two tall panes (no meeting rail), and a deep
         cornice under the roof overhang.
  steel  the catalogue's extra-cost steel cab (p. 80 and 82, class B-S-I): one sheet a side
         with angle-iron corners, beaded window openings, the same wooden sashes, and a
         sheet roof with a rolled edge.

Both keep the wood cab's footprint, eave and crown, so the roof fittings (whistle, rear
headlight, the bell rope) and the game's cab components fit either. Coordinates as porter.py:
X across, Y forward, Z up, metres, body (undropped) heights.
"""
import math

import porter as P
from geom import rivet, tube

# side layout (from the cab front wall back): post, window, mullion, window, post
POST_F, WIN, MULLION = 0.13, 0.66, 0.12
SIDE_WINS = []


def refresh():
    """Recompute the numbers that follow the cab's position (porter.set_arrangement)."""
    global SIDE_WINS
    SIDE_WINS = [(P.Y_CAB0 - POST_F, P.Y_CAB0 - POST_F - WIN),
                 (P.Y_CAB0 - POST_F - WIN - MULLION, P.Y_CAB0 - POST_F - 2 * WIN - MULLION)]


refresh()
Z_SILL0, Z_SILL1 = P.Z_FLOOR - 0.06, P.Z_FLOOR + 0.08     # sill rail
Z_BELT0 = P.Z_WIN0 - 0.10                                  # belt rail under the windows
PANEL = 0.025                                              # the wood panel sits this far behind the frame
STILE = 0.006                                              # posts stand this much proud of the rails
DOOR = 0.28                                                # half-width of the back doorway


def front_wins(hw):
    return [(-hw + 0.10, -0.30), (0.30, hw - 0.10)]


def back_wins(hw):
    return [(-hw + 0.12, -0.40), (0.40, hw - 0.12)]


# --- boxes measured from a wall face -----------------------------------------------------

def xbox(m, mat, s, hw, d0, d1, y0, y1, z0, z1):
    """A box on the side wall s (-1 left, 1 right): d0..d1 outward from the face x = s*hw."""
    m.box(mat, *sorted((s * (hw + d0), s * (hw + d1))), *sorted((y0, y1)), z0, z1)


def ybox(m, mat, ye, out, d0, d1, x0, x1, z0, z1):
    """A box on an end wall whose outer face is y = ye, facing out (+1 front, -1 back)."""
    m.box(mat, *sorted((x0, x1)), *sorted((ye + out * d0, ye + out * d1)), z0, z1)


def sash_x(m, s, hw, a0, a1, b0, b1, d0=-0.06, d1=-0.035, w=0.035):
    """Window sash in a side opening a0..a1 (y), b0..b1 (z), set back into the wall: two tall
    panes with a vertical bar, no meeting rail (No. 26)."""
    a0, a1 = sorted((a0, a1))
    # stiles between the rails: overlapping boxes at the corners merged into dark, flipped faces
    for pa0, pa1, pb0, pb1 in ((a0, a1, b0, b0 + w), (a0, a1, b1 - w, b1), (a0, a0 + w, b0 + w, b1 - w),
                               (a1 - w, a1, b0 + w, b1 - w)):
        xbox(m, "trim", s, hw, d0, d1, pa0, pa1, pb0, pb1)
    mid = (a0 + a1) / 2
    xbox(m, "trim", s, hw, d0, d1, mid - 0.013, mid + 0.013, b0 + w, b1 - w)
    xbox(m, "glass", s, hw, (d0 + d1) / 2 - 0.002, (d0 + d1) / 2 + 0.002, a0, a1, b0, b1)


def sash_y(m, ye, out, a0, a1, b0, b1, d0=-0.06, d1=-0.035, w=0.035):
    a0, a1 = sorted((a0, a1))
    # stiles between the rails: overlapping boxes at the corners merged into dark, flipped faces
    for pa0, pa1, pb0, pb1 in ((a0, a1, b0, b0 + w), (a0, a1, b1 - w, b1), (a0, a0 + w, b0 + w, b1 - w),
                               (a1 - w, a1, b0 + w, b1 - w)):
        ybox(m, "trim", ye, out, d0, d1, pa0, pa1, pb0, pb1)
    mid = (a0 + a1) / 2
    ybox(m, "trim", ye, out, d0, d1, mid - 0.013, mid + 0.013, b0 + w, b1 - w)
    ybox(m, "glass", ye, out, (d0 + d1) / 2 - 0.002, (d0 + d1) / 2 + 0.002, a0, a1, b0, b1)


def roof_z(x, span):
    """Underside of the arched roof at x, for a roof reaching out to +-span."""
    return P.Z_EAVE + (P.Z_CROWN - P.Z_EAVE) * (1 - (x / span) ** 2) + 0.02


def gables(m, mat, hw, d0, d1, span):
    """Close the end walls up into the roof arch, d0..d1 outward from each end face."""
    for ye, out in ((P.Y_CAB0, 1), (P.Y_CAB1, -1)):
        arc = [(x, roof_z(x, span) + 0.015) for x in [-hw + 2 * hw * i / 20 for i in range(21)]]
        y = ye + out * (d0 + d1) / 2
        h = abs(d1 - d0) / 2
        m.prism(mat, [(-hw, P.Z_EAVE - 0.01)] + arc + [(hw, P.Z_EAVE - 0.01)],
                (0, y, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), h, h)


def roof(m, hw, ov_x, ov_f, ov_r, th=0.045):
    span = hw + ov_x
    xs = [-span + 2 * span * i / 24 for i in range(25)]
    outline = [(x, roof_z(x, span) + th) for x in xs] + [(x, roof_z(x, span)) for x in reversed(xs)]
    y0, y1 = P.Y_CAB1 - ov_r, P.Y_CAB0 + ov_f
    m.prism("roof", outline, (0, (y0 + y1) / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), (y1 - y0) / 2, (y1 - y0) / 2)
    return span, y0, y1


def roof_hatch(m, span):
    """Hatch over the backhead with its hinges and lift handle."""
    def zr(x):
        return roof_z(x, span) + 0.045

    xs = [-0.24 + 0.48 * i / 12 for i in range(13)]
    lid = [(x, zr(x) + 0.022) for x in xs] + [(x, zr(x) - 0.004) for x in reversed(xs)]
    ya, yb = P.Y_CAB0 - 0.92, P.Y_CAB0 - 0.58
    m.prism("roof", lid, (0, (ya + yb) / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), (yb - ya) / 2, (yb - ya) / 2)
    for x in (-0.15, 0.15):
        m.cyl("steel", (x, yb + 0.008, zr(x) + 0.012), "x", 0.009, 0.07, seg=8)
    m.box("steel", -0.03, 0.03, ya - 0.015, ya, zr(0) + 0.005, zr(0) + 0.018)


# --- wood ------------------------------------------------------------------------------

def panel_moulding(m, box, a0, a1, b0, b1, w=0.03):
    """A moulding round the inside of a frame opening a0..a1, b0..b1; box(mat, d0, d1, a0, a1, b0, b1)."""
    a0, a1 = sorted((a0, a1))
    for pa0, pa1, pb0, pb1 in ((a0, a1, b0, b0 + w), (a0, a1, b1 - w, b1), (a0, a0 + w, b0 + w, b1 - w),
                               (a1 - w, a1, b0 + w, b1 - w)):
        box("trim", -PANEL, -0.008, pa0, pa1, pb0, pb1)
    # a quirk bead just inside it
    w2 = 0.012
    a0, a1, b0, b1 = a0 + w + 0.015, a1 - w - 0.015, b0 + w + 0.015, b1 - w - 0.015
    for pa0, pa1, pb0, pb1 in ((a0, a1, b0, b0 + w2), (a0, a1, b1 - w2, b1), (a0, a0 + w2, b0 + w2, b1 - w2),
                               (a1 - w2, a1, b0 + w2, b1 - w2)):
        box("trim", -PANEL, -PANEL + 0.008, pa0, pa1, pb0, pb1)


def casing(m, box, a0, a1, b0, b1, w=0.018):
    """A thin stop bead lining a window opening, a little proud of the frame."""
    a0, a1 = sorted((a0, a1))
    for pa0, pa1, pb0, pb1 in ((a0 - w, a1 + w, b0 - w, b0), (a0 - w, a1 + w, b1, b1 + w),
                               (a0 - w, a0, b0, b1), (a1, a1 + w, b0, b1)):
        box("trim", -0.035, 0.008, pa0, pa1, pb0, pb1)


def cab_wood(m, gname):
    hw = P.CAB_HW[gname]
    t = 0.04
    side_holes = [(a, b, P.Z_WIN0, P.Z_WIN1) for a, b in SIDE_WINS]
    yb_post = SIDE_WINS[1][1]
    for s in (-1, 1):
        def box(mat, d0, d1, a0, a1, b0, b1, s=s):
            xbox(m, mat, s, hw, d0, d1, a0, a1, b0, b1)

        # sheathing, recessed behind the frame
        P.wall_x(m, "wood", s * (hw - PANEL - t / 2), t, P.Y_CAB0, P.Y_CAB1, Z_SILL0, P.Z_EAVE, side_holes)
        # frame: front post, mullion, back post; sill, belt and top rails
        box("wood", -PANEL, STILE, P.Y_CAB0, P.Y_CAB0 - POST_F, Z_SILL0, P.Z_EAVE)
        box("wood", -PANEL, STILE, SIDE_WINS[0][1], SIDE_WINS[1][0], Z_BELT0, P.Z_EAVE)
        box("wood", -PANEL, STILE, yb_post, P.Y_CAB1, Z_SILL0, P.Z_EAVE)
        box("wood", -PANEL, 0, P.Y_CAB0, P.Y_CAB1, Z_SILL0, Z_SILL1)
        box("wood", -PANEL, 0, P.Y_CAB0, P.Y_CAB1, Z_BELT0, P.Z_WIN0)
        box("wood", -PANEL, 0, P.Y_CAB0, P.Y_CAB1, P.Z_WIN1, P.Z_EAVE)
        # a drip ledge on the belt rail, a heavier sill board at the foot
        box("trim", 0, 0.025, P.Y_CAB0, P.Y_CAB1, P.Z_WIN0 - 0.025, P.Z_WIN0)
        box("trim", 0, 0.02, P.Y_CAB0, P.Y_CAB1, Z_SILL0 - 0.02, Z_SILL0 + 0.05)
        # the big lower panel and its moulding
        panel_moulding(m, box, P.Y_CAB0 - POST_F, yb_post, Z_SILL1, Z_BELT0)
        # windows: a stop bead round each opening, sashes set well back
        for a, b in SIDE_WINS:
            casing(m, box, a, b, P.Z_WIN0, P.Z_WIN1)
            sash_x(m, s, hw, a, b, P.Z_WIN0, P.Z_WIN1)
        # cornice: frieze up to the roof, a cove under the overhang
        box("wood", -PANEL, 0, P.Y_CAB0, P.Y_CAB1, P.Z_EAVE - 0.01, roof_z(hw, hw + 0.10) + 0.01)
        box("trim", 0, 0.035, P.Y_CAB0 + 0.02, P.Y_CAB1 - 0.02, P.Z_EAVE - 0.06, P.Z_EAVE + 0.01)
        box("trim", 0, 0.10, P.Y_CAB0 + 0.08, P.Y_CAB1 - 0.14, P.Z_EAVE + 0.0, P.Z_EAVE + 0.02)
    # front wall: windows either side of the boiler
    yf, yr = P.Y_CAB0, P.Y_CAB1
    fw = front_wins(hw)
    P.wall_y(m, "wood", yf - PANEL - t / 2, t, -hw + PANEL, hw - PANEL, Z_SILL0, P.Z_EAVE,
             [(a, b, P.Z_WIN0 + 0.04, P.Z_WIN1) for a, b in fw])
    for sx in (-1, 1):
        def fbox(mat, d0, d1, a0, a1, b0, b1):
            ybox(m, mat, yf, 1, d0, d1, a0, a1, b0, b1)
        xin = sx * 0.30
        fbox("wood", -PANEL, STILE, xin, xin - sx * 0.08, P.Z_WIN0 - 0.06, P.Z_EAVE)        # stile inboard
        fbox("wood", -PANEL, 0, xin, sx * hw, P.Z_WIN0 - 0.06, P.Z_WIN0 + 0.04)        # sill under the window
        fbox("wood", -PANEL, STILE, sx * (hw - 0.10), sx * hw, Z_SILL0, P.Z_EAVE)         # stile at the corner
        a, b = sorted((xin, sx * (hw - 0.10)))
        casing(m, fbox, a, b, P.Z_WIN0 + 0.04, P.Z_WIN1)
        sash_y(m, yf, 1, a, b, P.Z_WIN0 + 0.04, P.Z_WIN1)
    ybox(m, "wood", yf, 1, -PANEL, 0, -hw, hw, P.Z_WIN1, P.Z_EAVE)
    # back wall: the doorway in the middle, a window each side, panels below them
    bw = back_wins(hw)
    P.wall_y(m, "wood", yr + PANEL + t / 2, t, -hw + PANEL, hw - PANEL, Z_SILL0, P.Z_EAVE,
             [(a, b, P.Z_WIN0, P.Z_WIN1) for a, b in bw] + [(-DOOR, DOOR, Z_SILL0, P.Z_WIN1)])
    for sx in (-1, 1):
        def bbox(mat, d0, d1, a0, a1, b0, b1):
            ybox(m, mat, yr, -1, d0, d1, a0, a1, b0, b1)
        bbox("wood", -PANEL, STILE, sx * DOOR, sx * (DOOR + 0.10), Z_SILL0, P.Z_EAVE)        # door post
        bbox("wood", -PANEL, STILE, sx * (hw - 0.12), sx * hw, Z_SILL0, P.Z_EAVE)            # corner stile
        bbox("wood", -PANEL, 0, sx * (DOOR + 0.10), sx * hw, Z_SILL0, Z_SILL1)
        bbox("wood", -PANEL, 0, sx * (DOOR + 0.10), sx * hw, Z_BELT0, P.Z_WIN0)
        bbox("trim", 0, 0.025, sx * (DOOR + 0.10), sx * hw, P.Z_WIN0 - 0.025, P.Z_WIN0)
        a, b = sorted((sx * (DOOR + 0.10), sx * (hw - 0.12)))
        if b - a > 0.15:
            panel_moulding(m, bbox, a, b, Z_SILL1, Z_BELT0, w=0.025)
        a, b = sorted((sx * 0.40, sx * (hw - 0.12)))
        casing(m, bbox, a, b, P.Z_WIN0, P.Z_WIN1)
        sash_y(m, yr, -1, a, b, P.Z_WIN0, P.Z_WIN1)
        # door frame and the post's stop bead
        bbox("trim", -0.035, 0.008, sx * DOOR, sx * (DOOR + 0.02), Z_SILL0, P.Z_WIN1 + 0.02)
    ybox(m, "wood", yr, -1, -PANEL, 0, -hw, hw, P.Z_WIN1, P.Z_EAVE)
    ybox(m, "trim", yr, -1, 0, 0.04, -DOOR - 0.06, DOOR + 0.06, P.Z_WIN1 + 0.02, P.Z_WIN1 + 0.07)   # drip over the door
    gables(m, "wood", hw, -PANEL - t, 0, hw + 0.10)
    # corner posts, standing proud of both faces
    for sx in (-1, 1):
        for ye, out in ((yf, 1), (yr, -1)):
            m.box("wood", *sorted((sx * (hw - 0.10), sx * (hw + 0.015))),
                  *sorted((ye + out * 0.015, ye - out * 0.10)), Z_SILL0 - 0.02, P.Z_EAVE)
            m.box("trim", *sorted((sx * (hw - 0.02), sx * (hw + 0.025))),
                  *sorted((ye + out * 0.025, ye - out * 0.02)), Z_SILL0 - 0.02, P.Z_EAVE)    # corner bead
    span, y0, y1 = roof(m, hw, 0.10, 0.10, 0.16)
    # fascia boards along the eaves and across the ends, gutters along the eaves
    for s in (-1, 1):
        x = s * span
        m.box("trim", *sorted((x + s * 0.008, x - s * 0.022)), y0 + 0.004, y1 - 0.004, P.Z_EAVE - 0.05,
              P.Z_EAVE + 0.035)
        m.box("roof", *sorted((x, x + s * 0.025)), y0 + 0.005, y1 - 0.005, P.Z_EAVE + 0.025, P.Z_EAVE + 0.045)
    for ye in (y0, y1):
        xs = [-span + 2 * span * i / 24 for i in range(25)]
        board = [(x, roof_z(x, span) + 0.02) for x in xs] + [(x, roof_z(x, span) - 0.05) for x in reversed(xs)]
        m.prism("trim", board, (0, ye, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 0.011, 0.011)
    roof_hatch(m, span)


# --- steel -------------------------------------------------------------------------------

def rivet_row(m, a, b, n, normal, step=0.09):
    ln = math.dist(a, b)
    k = max(1, int(ln / step))
    for i in range(k + 1):
        f = i / k
        rivet(m, "cabsteel", tuple(p + (q - p) * f for p, q in zip(a, b)), normal, r=0.009)


def bead(m, box, a0, a1, b0, b1, w=0.03):
    """A flat bead round an opening in the sheet."""
    a0, a1 = sorted((a0, a1))
    for pa0, pa1, pb0, pb1 in ((a0 - w, a1 + w, b0 - w, b0), (a0 - w, a1 + w, b1, b1 + w),
                               (a0 - w, a0, b0, b1), (a1, a1 + w, b0, b1)):
        box("cabsteel", 0, 0.007, pa0, pa1, pb0, pb1)


def cab_steel(m, gname):
    hw = P.CAB_HW[gname]
    t = 0.008
    ov = 0.05
    span = hw + ov
    ztop = roof_z(hw, span) + 0.01
    side_holes = [(a, b, P.Z_WIN0, P.Z_WIN1) for a, b in SIDE_WINS]
    for s in (-1, 1):
        def box(mat, d0, d1, a0, a1, b0, b1, s=s):
            xbox(m, mat, s, hw, d0, d1, a0, a1, b0, b1)
        P.wall_x(m, "cabsteel", s * (hw - t / 2), t, P.Y_CAB0, P.Y_CAB1, Z_SILL0, ztop, side_holes)
        for a, b in SIDE_WINS:
            bead(m, box, a, b, P.Z_WIN0, P.Z_WIN1)
            sash_x(m, s, hw, a, b, P.Z_WIN0, P.Z_WIN1, d0=-0.035, d1=-0.012)
        # angle along the foot, riveted; a half-round bead along the belt line
        box("cabsteel", 0, 0.008, P.Y_CAB0, P.Y_CAB1, Z_SILL0, Z_SILL0 + 0.06)
        rivet_row(m, (s * (hw + 0.008), P.Y_CAB0 - 0.06, Z_SILL0 + 0.03),
                  (s * (hw + 0.008), P.Y_CAB1 + 0.06, Z_SILL0 + 0.03), 0, (s, 0, 0))
        tube(m, "cabsteel", [(s * (hw + 0.002), P.Y_CAB0, Z_BELT0 + 0.04), (s * (hw + 0.002), P.Y_CAB1, Z_BELT0 + 0.04)],
             0.009, seg=6)
        # angle-iron stiffener behind the window pier, rivets down it
        ym = (SIDE_WINS[0][1] + SIDE_WINS[1][0]) / 2
        rivet_row(m, (s * hw, ym, Z_SILL0 + 0.10), (s * hw, ym, Z_BELT0 - 0.02), 0, (s, 0, 0), step=0.11)
    yf, yr = P.Y_CAB0, P.Y_CAB1
    P.wall_y(m, "cabsteel", yf - t / 2, t, -hw, hw, Z_SILL0, P.Z_EAVE,
             [(a, b, P.Z_WIN0 + 0.04, P.Z_WIN1) for a, b in front_wins(hw)])
    for a, b in front_wins(hw):
        bead(m, lambda mat, d0, d1, a0, a1, b0, b1: ybox(m, mat, yf, 1, d0, d1, a0, a1, b0, b1),
             a, b, P.Z_WIN0 + 0.04, P.Z_WIN1)
        sash_y(m, yf, 1, a, b, P.Z_WIN0 + 0.04, P.Z_WIN1, d0=-0.035, d1=-0.012)
    P.wall_y(m, "cabsteel", yr + t / 2, t, -hw, hw, Z_SILL0, P.Z_EAVE,
             [(a, b, P.Z_WIN0, P.Z_WIN1) for a, b in back_wins(hw)] + [(-DOOR, DOOR, Z_SILL0, P.Z_WIN1)])

    def bbox(mat, d0, d1, a0, a1, b0, b1):
        ybox(m, mat, yr, -1, d0, d1, a0, a1, b0, b1)
    for a, b in back_wins(hw):
        bead(m, bbox, a, b, P.Z_WIN0, P.Z_WIN1)
        sash_y(m, yr, -1, a, b, P.Z_WIN0, P.Z_WIN1, d0=-0.035, d1=-0.012)
    # doorway: bead up the sides and over the top
    for sx in (-1, 1):
        bbox("cabsteel", 0, 0.007, sx * DOOR, sx * (DOOR + 0.03), Z_SILL0, P.Z_WIN1 + 0.03)
    bbox("cabsteel", 0, 0.007, -DOOR - 0.03, DOOR + 0.03, P.Z_WIN1, P.Z_WIN1 + 0.03)
    gables(m, "cabsteel", hw, -t, 0, span)
    # angle-iron corners with rivets on both legs
    for sx in (-1, 1):
        for ye, out in ((yf, 1), (yr, -1)):
            m.box("cabsteel", *sorted((sx * hw, sx * (hw + 0.008))), *sorted((ye, ye - out * 0.06)),
                  Z_SILL0, P.Z_EAVE)
            m.box("cabsteel", *sorted((sx * (hw - 0.06), sx * (hw + 0.008))), *sorted((ye, ye + out * 0.008)),
                  Z_SILL0, P.Z_EAVE)
            rivet_row(m, (sx * (hw + 0.008), ye - out * 0.03, Z_SILL0 + 0.05),
                      (sx * (hw + 0.008), ye - out * 0.03, P.Z_EAVE - 0.05), 0, (sx, 0, 0))
            rivet_row(m, (sx * (hw - 0.03), ye + out * 0.008, Z_SILL0 + 0.05),
                      (sx * (hw - 0.03), ye + out * 0.008, P.Z_EAVE - 0.05), 0, (0, out, 0))
    # sheet roof on carlines with a rolled edge, a row of rivets along each eave
    span, y0, y1 = roof(m, hw, ov, 0.08, 0.12, th=0.012)
    for s in (-1, 1):
        x = s * (span - 0.006)
        tube(m, "roof", [(x, y0, roof_z(x, span) + 0.006), (x, y1, roof_z(x, span) + 0.006)], 0.014, seg=8)
        xr = s * (hw - 0.02)
        rivet_row(m, (xr, y0 + 0.08, roof_z(xr, span) + 0.012), (xr, y1 - 0.08, roof_z(xr, span) + 0.012), 0,
                  (s * 0.3, 0, 1), step=0.12)
    roof_hatch(m, span)


CABS = {"wood": cab_wood, "steel": cab_steel}


def cab_floor(m, gname):
    """What stays with the engine whichever cab is fitted: floor, the sills under it."""
    hw = P.CAB_HW[gname]
    m.box("interior", -hw + 0.06, hw - 0.06, P.Y_CAB1 + 0.06, P.Y_CAB0 - 0.06, P.Z_FLOOR - 0.04, P.Z_FLOOR)
    m.box("body", -hw, hw, P.Y_CAB1 - 0.02, P.Y_CAB0, P.Z_FLOOR - 0.12, P.Z_FLOOR - 0.04)
