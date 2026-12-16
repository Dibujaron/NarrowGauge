"""Writes pack/Definitions.json and pack/Textures/materials.txt for the Porter-type 0-4-0ST and
its back-truck 0-4-2ST.

Positions are Unity car space: X right, Y up from rail head, Z forward (smokebox). The
model numbers below are blender/porter.py's (Blender x right, y forward, z up), so a
Blender point (x, y, z) is u(x, y, z) = (x, z, y) here.

  python tools/definitions.py
"""
import json
import math
import os

import minecar_definitions

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, "..", "pack")

IN = 0.0254
# --- blender/porter.py numbers (keep in step) ---
DROP = 0.10                      # the body is drawn this much high and lowered at assembly
Z_COUPLER = 0.62
R = 13 * IN                      # driver radius
Y_AXF, WHEELBASE = 0.70, 60 * IN
Y_AXR = Y_AXF - WHEELBASE
HALF = 7 * 12 * IN               # 14 ft over bumpers
ZB, R_SMOKEBOX, Y_SB1 = 1.42, 0.43, 1.92
Y_STACK, H_EXTREME = 1.62, 118 * IN
Y_CAB0, Y_CAB1, Z_FLOOR, Z_EAVE, Z_CROWN = -0.29, -1.98, 1.02, 2.52, 2.70
Z_TANK_TOP, R_TANK, Y_FILLER, Y_BELL = ZB + 0.66, 0.66, 0.66, 1.00
Y_CYL0, Y_CYL1, Z_CYL = 1.33, 1.83, 0.56
CAB_HW = {"600mm": 0.74, "2ft": 0.74, "2ft3in": 0.775, "2ft6in": 0.81, "800mm": 0.83,
          "3ft": 0.88, "metre": 0.90, "cape": 0.94, "sg": 1.10}
GAUGES = {"600mm": 0.600, "2ft": 24 * IN, "2ft3in": 27 * IN, "2ft6in": 30 * IN, "800mm": 0.800,
          "3ft": 36 * IN, "metre": 1.0, "cape": 42 * IN, "sg": 56.5 * IN}
Y_BACKHEAD = Y_CAB0 - 0.75
THROTTLE_PIVOT = (0.12, Y_CAB0 - 0.82, ZB + 0.36)      # porter_details.THROTTLE_PIVOT
THROTTLE_GRIP = (0.0, -0.42, -0.10)                  # from the pivot (porter_details.controls)
REVERSER_PIVOT = (0.42, Y_CAB0 - 1.05, Z_FLOOR + 0.12)
REVERSER_GRIP = (0.0, 0.0, 0.78)
# the 0-4-2 (porter.py set_arrangement("042"), porter_trailing.py)
EXT_042 = 1.75                   # rear beam this much further back
CAB_SHIFT_042 = 0.38             # cab, backhead and controls this much further back
Y_AXT, R_T = -2.80, 8 * IN       # trailing axle, 16 in wheels
Y_BUNK0, Z_BK = -2.96, 1.86      # bunker front, bunker top
BIN_LEN, BIN_H = 0.50, 0.55      # porter_details: the 0-4-0's coal bin, back left of the cab


def bin_centre(hw, yc1):
    xo = hw - 0.05
    xi = max(0.30, xo - 0.55)
    return -(xo + xi) / 2, yc1 + 0.05 + BIN_LEN / 2

# Blender materials (porter.make_materials: linear rgb, roughness, metallic), exported as porter-<key>
MATERIALS = {
    "body": ((0.035, 0.035, 0.035), 0.45, 0), "smokebox": ((0.03, 0.03, 0.03), 0.8, 0),
    "wood": ((0.22, 0.09, 0.04), 0.55, 0), "trim": ((0.12, 0.05, 0.02), 0.5, 0),
    "cabsteel": ((0.035, 0.035, 0.035), 0.5, 0), "pilot": ((0.22, 0.09, 0.04), 0.65, 0),
    "roof": ((0.05, 0.05, 0.05), 0.7, 0), "beam": ((0.07, 0.055, 0.045), 0.7, 0),
    "chrome": ((0.9, 0.9, 0.9), 0.05, 1), "steel": ((0.42, 0.42, 0.42), 0.5, 1),
    "wheel": ((0.04, 0.04, 0.04), 0.5, 0), "tyre": ((0.40, 0.40, 0.40), 0.35, 1),
    "brass": ((0.50, 0.36, 0.15), 0.5, 1), "interior": ((0.06, 0.06, 0.06), 0.8, 0),
    "lamp": ((0.9, 0.88, 0.75), 0.1, 0), "rope": ((0.55, 0.48, 0.35), 0.9, 0),
    "lampcase": ((0.10, 0.11, 0.13), 0.35, 1), "coal": ((0.007, 0.007, 0.009), 0.28, 0),
}

FRONT = [0.0, 1.0, 0.0, 0.0]                 # turned to face -Z (into the cab, or back)
LEFT = [0.0, 0.7071068, 0.0, 0.7071068]      # decal on the left (-X) side
RIGHT = [0.0, -0.7071068, 0.0, 0.7071068]


def u(x, y, z):
    """A point on the body, in porter.py's body coordinates."""
    return (round(x, 4), round(z - DROP, 4), round(y, 4))


def srgb(c):
    return round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))


def write_materials():
    lines = ["# name | base colour (hex) | mask texture (R metallic, G occlusion, A smoothness) | smoothness"
             " [| albedo texture [| normal map]]   (or SHARED:<path>)"]
    for key, (rgb, rough, metal) in MATERIALS.items():
        hexc = "".join(f"{srgb(c):02X}" for c in rgb)
        if os.path.exists(os.path.join(PACK, "Textures", f"ir-{key}-albedo.png")):
            # baked by blender/texbake.py: the mask carries metallic, occlusion and smoothness
            lines.append(f"porter-{key}|{hexc}|mgs_ir-{key}|1.00|ir-{key}-albedo|ir-{key}-normal")
        else:
            lines.append(f"porter-{key}|{hexc}|{'mgs_metal' if metal else 'mgs_dielectric'}|{1 - rough:.2f}")
    lines.append("porter-glass|SHARED:Window/Railroader Window Glass (Shared)||")
    lines += minecar_definitions.material_lines()
    with open(os.path.join(PACK, "Textures", "materials.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def quat_from_axes(xa, za):
    """Rotation whose local X is xa and local Z is za (unit, perpendicular), Unity frame."""
    ya = (za[1] * xa[2] - za[2] * xa[1], za[2] * xa[0] - za[0] * xa[2], za[0] * xa[1] - za[1] * xa[0])
    m = [[xa[0], ya[0], za[0]], [xa[1], ya[1], za[1]], [xa[2], ya[2], za[2]]]
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1) * 2
        q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1 + m[0][0] - m[1][1] - m[2][2]) * 2
        q = (s / 4, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s)
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1 + m[1][1] - m[0][0] - m[2][2]) * 2
        q = ((m[0][1] + m[1][0]) / s, s / 4, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s)
    else:
        s = math.sqrt(1 + m[2][2] - m[0][0] - m[1][1]) * 2
        q = ((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, s / 4, (m[1][0] - m[0][1]) / s)
    return [round(v, 6) for v in q]


def tf(pos=(0, 0, 0), rot=(0, 0, 0, 1), scale=1.0):
    return {"position": list(pos), "rotation": list(rot), "scale": [scale] * 3}


def comp(kind, name, transform=None, parent=None, **fields):
    return {"kind": kind, **fields, "name": name, "transform": transform or tf(),
            "parent": {"path": parent} if parent else None, "enabled": True}


def lever(name, purpose, clip, part, grip, degrees):
    """A RadialControl riding on the animated part: rotates about car X, handle toward the grip."""
    g = (grip[0], grip[2], grip[1])
    r = math.sqrt(sum(v * v for v in g))
    h = tuple(v / r for v in g)
    return comp("RadialControl", name, tf((0, 0, 0), quat_from_axes(h, (1.0, 0.0, 0.0))), parent=[part],
                animation={"clipName": clip}, purpose=purpose, displayName=name, radius=round(r, 3),
                rotationDegrees=degrees, momentary=False, homePosition=0.0,
                collider={"kind": "Capsule", "axis": 0, "center": [round(r, 3), 0.0, 0.0], "radius": 0.04,
                          "height": 0.16})


# --- paint ---------------------------------------------------------------------------
# Each paintable material is a RendererGroup; its colour comes from the car's style (Customize
# > Paint). (style class, material key, Customize label). The cab classes share "cab" so the
# game's own ALW Steam Standard scheme gives the trim its red.
PAINT = [
    ("body", "body", "Body"),
    ("smokebox", "smokebox", "Smokebox"),
    ("cab wood", "wood", "Cab Wood"),
    ("cab steel", "cabsteel", "Cab Steel"),
    ("cab trim", "trim", "Cab Trim"),
    ("roof", "roof", "Roof"),
    ("beam", "beam", "Beams and Steps"),
    ("pilot", "pilot", "Pilot"),
    ("drivers", "wheel", "Drivers"),
    ("headlight", "lampcase", "Headlight Cases"),
    ("brass", "brass", "Brass"),
    ("interior", "interior", "Interior"),
]
LETTERING = "D9C48A"


def hexc(key):
    return "".join(f"{srgb(c):02X}" for c in MATERIALS[key][0])


def selector(style_class):
    return "Renderer." + ".".join(style_class.split())


# Paint schemes offered for the Porter (the first is the default). Only what differs from the
# engine's own colours (the first scheme, as built) is listed.
SCHEMES = [
    ("porter", "Porter Standard", {}),
    ("painted-cab", "Painted Cab", {"cab wood": "5A1A12", "cab trim": "1C1C1C", "beam": "5A1A12",
                                    "pilot": "5A1A12"}),
    ("plantation", "Plantation Green", {"body": "1F3B2B", "cab wood": "1F3B2B", "cab steel": "1F3B2B",
                                        "cab trim": "7A1A10", "beam": "7A1A10", "pilot": "7A1A10",
                                        "drivers": "7A1A10", "roof": "1C1C1C"}),
]


def scheme_id(key):
    return f"dibujaron/ir-porter-style-{key}"


# --- swappable parts (Customize > Configurations) --------------------------------------
# property, its choices (value, model name pattern) and the default; {g} is the gauge
OPTIONS = {
    "customize.smokestack": (["straight", "taper", "diamond", "balloon", "sunflower"], "ir-stack-{v}", "straight"),
    "customize.cab": (["wood", "steel"], "ir-cab-{v}-{g}", "wood"),
    "customize.front": (["steps", "footboard", "woodpilot", "ironpilot"], "ir-end-{v}-{g}", "steps"),
    "customize.rear": (["steps", "footboard"], "ir-end-{v}-{g}", "steps"),
}
TURNED = [0.0, 1.0, 0.0, 0.0]                 # 180 degrees about Y: the front-end model at the rear


def option_components(gauge, ext=0.0, cab_shift=0.0):
    """ext: how much further back the rear beam is than on the 0-4-0, cab_shift the cab (the
    part models are built for the 0-4-0)."""
    out = []
    for key, (values, pattern, default) in OPTIONS.items():
        short = key.split(".")[1]
        for v in values:
            cname = f"{short}-{v}"
            rot = TURNED if short == "rear" else (0, 0, 0, 1)
            back = ext if short == "rear" else cab_shift if short == "cab" else 0.0
            pos = (0, 0, -back) if back else (0, 0, 0)
            out.append(comp("DetailModel", cname, tf(pos, rot), model="./" + pattern.format(v=v, g=gauge),
                            offset=[0, 0, 0], count=1, cullScreenHeight=0.01))
            out[-1]["enabled"] = False
            out.append(comp("Script", f"{cname}-script", scriptAsset="rr/EnableComponentsPropertyEquals",
                            scriptInline="", parameters={"components": [cname], "key": key, "value": v,
                                                         "defaultEnabled": v == default}))
    return out


def porter(gauge, ident, name, tags, visible, arr="040"):
    hw = CAB_HW[gauge]
    trailing = arr == "042"
    cs = CAB_SHIFT_042 if trailing else 0.0
    yc0, yc1, yb = Y_CAB0 - cs, Y_CAB1 - cs, Y_BACKHEAD - cs
    ext = EXT_042 if trailing else 0.0
    tail = HALF + ext
    bunk_back = -tail + 0.16 + 0.03            # porter_trailing.bunker_back()
    y_letter = 0.62 - cs / 2                   # the tank's middle (on the 0-4-2 it reaches back by cs)
    components = [
        comp("Chuff", "Chuff", tf(u(0, Y_STACK, H_EXTREME + DROP)), engineSetIdentifier="", enableSound=True,
             enableParticles=True),
        comp("CylinderCock", "CylinderCock", tf(u(0, (Y_CYL0 + Y_CYL1) / 2, 0.30)), engineSetIdentifier="",
             radius=round(GAUGES[gauge] / 2 + 0.185, 3), forwardOffset=0.25),
        comp("FireboxEffect", "FireboxEffect", tf(u(0, yb - 0.02, Z_FLOOR + 0.44), FRONT, 0.6)),
        comp("Headlight", "Front Headlight", tf(u(0, Y_SB1 + 0.17, ZB + R_SMOKEBOX - 0.03 + 0.18), scale=0.55),
             forward=True, lighting="ShadowCasting"),
        comp("Headlight", "Rear Headlight", tf(u(0, yc1 - 0.11, Z_CROWN + 0.04 + 0.18), FRONT, 0.55),
             forward=False, lighting="ShadowCasting"),
        comp("Whistle", "Whistle", tf(u(0, yc0 - 0.18, Z_CROWN + 0.15)), defaultWhistleIdentifier=""),
        comp("Bell", "Bell", tf(u(0, Y_BELL, Z_TANK_TOP + 0.30)), animation=None, defaultBellIdentifier=None),
        comp("Compressor", "Compressor", tf(u(0.55, 1.50, ZB)), style=0, animation=None, animationSpeed=1.0),
        # backhead and cab front: boiler pressure on the backhead, air gauges on the
        # engineer's side of the front wall
        comp("Gauge", "Boiler Pressure", tf(u(-0.17, yb - 0.03, ZB + 0.30), FRONT, 0.5), style="BoilerPressure"),
        comp("Gauge", "Main Reservoir Equalizing", tf(u(0.52, yc0 - 0.03, 1.80), FRONT, 0.45),
             style="DualReservoirMainEq"),
        comp("Gauge", "Brake Cylinder", tf(u(0.70, yc0 - 0.03, 1.80), FRONT, 0.38),
             style="DualBrakeCylinderLine"),
        comp("PrefabControl", "SightGlass", tf(u(0.20, yb - 0.03, ZB - 0.02), scale=0.55), prefab="SightGlass"),
        # brake valves on the right cab wall ahead of the engineer (the S-23's arrangement)
        comp("PrefabControl", "BS6T", tf(u(hw - 0.16, yc0 - 0.40, Z_FLOOR + 0.62),
                                         [0.0, 0.8870108, 0.0, -0.46174866], 0.8), prefab="BrakeStand6Train"),
        comp("PrefabControl", "BS6L", tf(u(hw - 0.12, yc0 - 0.25, Z_FLOOR + 0.78),
                                         [0.0, 0.8191521, 0.0, -0.57357657], 0.8), prefab="BrakeStand6Locomotive"),
        comp("PrefabControl", "BS6CO", tf(u(hw - 0.14, yc0 - 0.35, Z_FLOOR + 0.30), FRONT, 0.4),
             prefab="BrakeStand6CutOut"),
        comp("PrefabControl", "HCBD", tf(u(hw - 0.06, yc0 - 0.15, Z_EAVE - 0.22), scale=0.6),
             prefab="HeadlightControlBidirectionalDimming"),
        lever("Throttle", "Throttle", "Throttle", "throttle", THROTTLE_GRIP, 30.0),
        lever("Reverser", "Reverser", "Reverser", "reverser", REVERSER_GRIP, 50.0),
        comp("Seat", "Engineer Seat", tf(u(hw - 0.30, yc1 + 0.40, Z_FLOOR + 0.62)), priority=0),
        # (on the 0-4-0 the fireman's seat box is ahead of the coal bin)
        comp("Seat", "Fireman Seat", tf(u(-(hw - 0.30), yc1 + (0.40 if trailing else 0.78), Z_FLOOR + 0.62)),
             priority=1),
        # the crew boards at the back, from the step boards under the rear beam; a ladder's
        # position is its middle: these reach from the step board up past the beam to the floor
        comp("Ladder", "Rear Ladder Right", tf(u(0.40, -tail - 0.08, 0.55 + DROP)), height=0.9),
        comp("Ladder", "Rear Ladder Left", tf(u(-0.40, -tail - 0.08, 0.55 + DROP)), height=0.9),
        comp("LightFixture", "Cab Light", tf(u(0, (yc0 + yc1) / 2, Z_EAVE + 0.10), [0.7071068, 0, 0, 0.7071068]),
             key="light.cab"),
        # coal in the bunker or the cab's bin (fuel, slot 0), water through the tank filler (slot 1)
        comp("LoadTarget", "Coal", tf(u(0, (Y_BUNK0 + bunk_back) / 2, Z_BK) if trailing else
                                      u(*bin_centre(hw, yc1), Z_FLOOR + BIN_H)), radius=1.0, slotIndex=0),
        # the coal surface goes down as the coal is used (blender/porter_coal.py, the Coal clip);
        # no loadObject, as the stock tenders: empty, a thin layer stays on the floor
        comp("LoadAnimation", "LoadAnimation Coal", animation={"clipName": "Coal"}, slotIndex=0,
             loadIdentifier="rr/coal", loadObject=None),
        comp("LoadTarget", "Water", tf(u(0, Y_FILLER, Z_TANK_TOP + 0.10)), radius=1.0, slotIndex=1),
        comp("Decal", "Left Number", tf(u(-(hw - 0.005), (yc0 + yc1) / 2, 1.55), LEFT), size=[0.55, 0.32, 0.05],
             content="RoadNumber", image=None, styleClass="lettering roadNumber cab"),
        comp("Decal", "Right Number", tf(u(hw - 0.005, (yc0 + yc1) / 2, 1.55), RIGHT), size=[0.55, 0.32, 0.05],
             content="RoadNumber", image=None, styleClass="lettering roadNumber cab"),
        comp("Decal", "Left Lettering", tf(u(-(R_TANK + 0.01), y_letter, ZB + 0.05), LEFT), size=[1.1, 0.26, 0.05],
             content="RailroadName", image=None, styleClass="lettering"),
        comp("Decal", "Right Lettering", tf(u(R_TANK + 0.01, y_letter, ZB + 0.05), RIGHT), size=[1.1, 0.26, 0.05],
             content="RailroadName", image=None, styleClass="lettering"),
    ]
    components += [comp("RendererGroup", f"paint-{mat}", styleClass=cls, material={"materialName": f"porter-{mat}"},
                        colorGamma=1.0) for cls, mat, _ in PAINT]
    if trailing:
        # the crew boards at the gangway between the cab and the bunker, from steps either side
        # (a ladder's position is its middle)
        yg = (yc1 + Y_BUNK0) / 2
        zl0, zl1 = 0.32 + DROP, Z_FLOOR
        for side, sx, rot in (("Left", -1, [0.0, 0.7071068, 0.0, 0.7071068]),
                              ("Right", 1, [0.0, 0.7071068, 0.0, -0.7071068])):
            components.append(comp("Ladder", f"Gangway Ladder {side}", tf(u(sx * (hw + 0.10), yg, (zl0 + zl1) / 2), rot),
                                   height=round(zl1 - zl0 + 0.2, 3)))
        components.append(comp("Decal", "Rear Number", tf(u(0, bunk_back - 0.005, 1.40)), size=[0.55, 0.32, 0.05],
                               content="RoadNumber", image=None, styleClass="lettering roadNumber"))
    components += option_components(gauge, ext, cs)
    head = HALF + 0.15                     # knuckle face; the open head reaches ~0.3 m past it
    tail_pos = tail + 0.15
    drivers = {"offset": round((Y_AXF + Y_AXR) / 2, 4), "length": round(WHEELBASE, 4),
               "diameter": round(2 * R, 4), "numberOfAxles": 2,
               "animation": {"clipName": "Drivers"}, "transform": {"path": None}}
    wheelsets = [drivers]
    if trailing:
        # the game puts this transform's origin on the track at the offset and turns it to the rails
        wheelsets.append({"offset": Y_AXT, "length": 0.0, "diameter": round(2 * R_T, 4), "numberOfAxles": 1,
                          "animation": {"clipName": "Trailing"}, "transform": {"path": ["trailing"]}})
    if trailing:
        desc = ("H.K. Porter 0-4-2 saddle tank: the 8 x 14 in, 26 in driver 'Kismet' with its frames carried back "
                "over a radial trailing truck (16 in wheels) under a coal bunker with a rear water tank, after "
                "Porter's back-truck engines of the 1907 catalogue. About 14 tons.")
    else:
        desc = ("H.K. Porter class B-S 0-4-0 saddle tank, 8 x 14 in cylinders, 26 in drivers, 12 tons (the 'Kismet' "
                "size of Porter's 1907 catalogue).")
    # working order: 0-4-0 24,000 lb, all on the drivers; the 0-4-2 about 28,500 lb with some
    # 6,900 lb on the truck. Empty = working order less the water (8.34 lb/gal) and the coal.
    coal, water = (900.0, 400.0) if trailing else (300.0, 250.0)
    empty = round((28500 if trailing else 24000) - coal - 8.34 * water, -2)
    return {
        "identifier": ident,
        "metadata": {"name": name, "description": desc,
                     "tags": ["steam", "industrial", *tags], "credits": "dibujaron"},
        "definition": {
            "kind": "SteamLocomotive",
            "publishedTractiveEffort": 4680,
            "positionHead": round(head, 3),
            "positionTail": round(-tail_pos, 3),
            "mainDriverIndex": 0,
            # front to back; a set's offset is its middle (the game: front axle = offset + length / 2)
            "wheelsets": wheelsets,
            "pistonDiameterInches": 8.0,
            "pistonStrokeInches": 14.0,
            "maximumBoilerPressure": 160.0,
            "totalHeatingSurface": 210.0,          # not in the table; about right for the size
            # the game holds adhesion fixed and warns above the empty weight (stock engines set them
            # equal), so the empty engine; full of water and coal it is the catalogue's 24,000 lb
            "weightOnDrivers": 21600.0,
            "length": round(head + tail_pos, 3),
            "styles": {**{selector(cls): {"color": hexc(mat), "customize-color": label} for cls, mat, label in PAINT},
                       "Decal.lettering": {"color": LETTERING, "customize-color": "Lettering"}},
            "defaultProperties": {**{k: d for k, (_, _, d) in OPTIONS.items()},
                                  "style": {"id": scheme_id(SCHEMES[0][0])}},
            "modelIdentifier": f"./ir-porter-{gauge}" if not trailing else f"./ir-porter{arr}-{gauge}",
            "carType": "LS",
            "archetype": "LocomotiveSteam",
            "visibleInPlacer": visible,
            "basePrice": 4200 if trailing else 3500,
            "baseRoadNumber": "1",
            "weightEmpty": empty,
            "truckIdentifier": "",
            "loadSlots": [
                {"maximumCapacity": coal, "loadUnits": "Pounds", "requiredLoadIdentifier": "rr/coal"},
                {"maximumCapacity": water, "loadUnits": "Gallons", "requiredLoadIdentifier": "rr/water"},
            ],
            "truckSeparation": round(WHEELBASE, 4),
            "couplerHeight": Z_COUPLER,
            "airHosePosition": [0.30, 0.55, 0.0],
            "brakeAnimations": [],
            "components": {c["name"].lower().replace(" ", "-"): c for c in components},
        },
    }


# the narrow gauges every Industrial Railways car is built for: (model key, label, Narrow Gauge tag),
# all of the Narrow Gauge mod's named gauges. Standard gauge is each family's untagged main.
NARROW = [("3ft", "3 ft", "3ft"), ("2ft", "2 ft", "2ft"), ("metre", "metre", "metre"),
          ("cape", "3 ft 6 in", "3ft6in"), ("800mm", "800 mm", "800mm"), ("2ft6in", "2 ft 6 in", "2ft6in"),
          ("2ft3in", "2 ft 3 in", "2ft3in"), ("600mm", "600 mm", "600mm")]


def main():
    write_materials()
    # standard gauge is the family's main (untagged, shown without the Narrow Gauge mod); the
    # narrow ones are tagged and hidden, and that mod lists them under the main
    objects = []
    for arr, main, name in (("040", "dibujaron/ir-porter", "H.K. Porter 0-4-0ST"),
                            ("042", "dibujaron/ir-porter042", "H.K. Porter 0-4-2ST")):
        objects.append(porter("sg", main, name, [], True, arr))
        for gauge, label, tag in NARROW:
            objects.append(porter(gauge, f"{main}-{gauge}", f"{name} ({label})", [f"gauge:{tag}", f"family:{main}"],
                                  False, arr))
    ids = [o["identifier"] for o in objects]
    for key, sname, colours in SCHEMES:
        objects.append({
            "identifier": scheme_id(key),
            "metadata": {"name": sname, "description": "Industrial Railways paint scheme", "tags": [],
                         "credits": "dibujaron"},
            "definition": {"kind": "CarStyle", "name": sname, "carIdentifiers": ids,
                           "styles": {selector(cls): {"color": c} for cls, c in colours.items()},
                           "components": {}, "defaultProperties": {}},
        })
    objects += minecar_definitions.objects()          # the four-wheel mine car
    with open(os.path.join(PACK, "Definitions.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"objects": objects}, f, indent=2)
        f.write("\n")
    print("wrote Definitions.json,", len(objects), "objects")


if __name__ == "__main__":
    main()
