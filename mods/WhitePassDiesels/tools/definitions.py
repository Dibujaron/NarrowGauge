"""Writes pack/Definitions.json: the shovelnose locomotive(s) and their paint schemes.

Positions are Unity car space: X right, Y up from rail head, Z forward (nose),
origin midway between the knuckles. Model numbers come from blender/shovelnose.py.

  python tools/definitions.py
"""
import math
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender"))
import cab  # noqa: E402  (the cab interior: seats, levers and gauges are placed from its numbers)

OUT = os.path.join(HERE, "..", "pack", "Definitions.json")

IN = 0.0254
FT = 12 * IN
L_KNUCKLES = 45 * FT + 7.75 * IN
COUPLER_IN = 0.08                      # must match blender/shovelnose.py
H_ROOF = 12 * FT + 4.75 * IN
HW = 9.5 * FT / 2
TRUCK_SEP = 6.477                      # 21'-2 1/2" between centre plates (axle-derived)
HEADLIGHT = (0.0, H_ROOF + 0.06, 5.98)       # lens face of the round roof headlight
STACKS = {"short": (0.0, H_ROOF + 0.42, -2.45), "tall": (0.0, H_ROOF + 0.66, -2.45)}   # stack tops

LEFT = [0.0, 0.7071068, 0.0, 0.7071068]      # decal on the left (-X) side, as the F7
RIGHT = [0.0, -0.7071068, 0.0, 0.7071068]
FRONT = [0.0, 1.0, 0.0, 0.0]


def tf(pos=(0, 0, 0), rot=(0, 0, 0, 1), scale=(1, 1, 1)):
    return {"position": list(pos), "rotation": list(rot), "scale": list(scale)}


def comp(kind, name, transform=None, enabled=True, **fields):
    c = {"kind": kind, **fields, "name": name, "transform": transform or tf(), "parent": None, "enabled": enabled}
    return c


def renderer_group(style_class, material, name):
    return comp("RendererGroup", name, styleClass=style_class, material={"materialName": material}, colorGamma=1.0)


CAB_COLOUR = "8A8E6E"                        # grey-green; the game's sky light turns it bluer (no photo of either cab's inside; Customize > Cab Interior)


def quat_from_axes(xa, za):
    """Rotation whose local X is xa and local Z is za (unit, perpendicular), Unity frame."""
    ya = (za[1] * xa[2] - za[2] * xa[1], za[2] * xa[0] - za[0] * xa[2], za[0] * xa[1] - za[1] * xa[0])
    m = [[xa[i], ya[i], za[i]] for i in range(3)]
    w = math.sqrt(max(0.0, 1 + m[0][0] + m[1][1] + m[2][2])) / 2
    x = math.copysign(math.sqrt(max(0.0, 1 + m[0][0] - m[1][1] - m[2][2])) / 2, m[2][1] - m[1][2])
    y = math.copysign(math.sqrt(max(0.0, 1 - m[0][0] + m[1][1] - m[2][2])) / 2, m[0][2] - m[2][0])
    z = math.copysign(math.sqrt(max(0.0, 1 - m[0][0] - m[1][1] + m[2][2])) / 2, m[1][0] - m[0][1])
    assert w > 1e-3, "half turn: the signs above are not settled"
    return [round(v, 6) for v in (x, y, z, w)]


def cab_components(loco, bell):
    """Bell, seats, levers, gauges and lights of a cab (blender/cab.py: x right, y forward, z up)."""
    L = cab.LOCOS[loco]
    out = {
        "cab-interior": renderer_group("cabInterior", "Cab Interior", "Cab Interior"),
        # needs the Animator and AnimationMap that LocoHeadlessBuild puts on the body (NRE without)
        "bell": comp("Bell", "Bell", tf(bell), animation=None, defaultBellIdentifier=None),
        "cab-light": comp("LightFixture", "Cab Light", tf((0.0, round(L["roof"] - 0.02, 3), L["eye"][0]),
                                                          [0.7071068, 0, 0, 0.7071068]), key="light.cab"),
        "headlight-switch": comp("PrefabControl", "Headlight Switch",
                                 tf((L["hw"] - 0.035, L["switch"][1], L["switch"][0]), scale=(0.7, 0.7, 0.7)),
                                 prefab="HeadlightControlBidirectionalDimming"),
    }
    sy, sz = cab.seat(loco)
    for i, (who, side) in enumerate((("Engineer", 1), ("Conductor", -1))):
        out[f"{who.lower()}-seat"] = comp("Seat", f"{who} Seat", tf((side * cab.SEAT_X, round(sz, 3), sy)), priority=i)
    for part, c in cab.CONTROLS.items():
        if c.get("toggle"):
            out[f"cab-{part}"] = comp("ToggleAnimation", f"{c['name']} Valve", animation={"clipName": part}, speed=10.0,
                                      key="bell", targetColliderObject={"path": [part]}, title=c["name"],
                                      messageTrue="Click to Turn Off", messageFalse="Click to Turn On")
            continue
        n = math.sqrt(sum(v * v for v in c["handle"]))
        h = (c["handle"][0] / n, c["handle"][2] / n, c["handle"][1] / n)
        swing = c["axis"] == "x"
        rot = quat_from_axes(h, (1.0, 0.0, 0.0) if swing else (0.0, 1.0, 0.0))
        r = c["length"]
        # over the grip: across the lever on the swinging ones, along the brake handles
        collider = {"kind": "Capsule", "axis": 2 if swing else 0, "radius": 0.026, "height": 0.12,
                    "center": [r, 0.0, 0.03] if swing else [round(r * 0.8, 3), 0.0, 0.012]}
        lever = comp("RadialControl", c["name"], tf(rot=rot), animation={"clipName": part}, purpose=c["purpose"],
                     displayName=c["name"], radius=r, rotationDegrees=c["degrees"],
                     momentary=c.get("momentary", False), homePosition=0.0, collider=collider)
        lever["parent"] = {"path": [part]}
        out[f"cab-{part}"] = lever
    (cy, cz), up, face = cab.panel_frame(loco)
    a = math.radians(cab.PANEL["tilt"]) / 2
    for x, style, scale in cab.GAUGES:
        out[f"gauge-{style.lower()}"] = comp("Gauge", style, tf((x, round(cz + 0.004 * face[1], 4), round(cy + 0.004 * face[0], 4)),
                                                              [0.0, round(math.cos(a), 6), round(math.sin(a), 6), 0.0],
                                                              (scale, scale, scale)), style=style)
    return out


# Default scheme (first in SCHEMES): green over yellow with nose wings, a black
# pinstripe and green roof
# (the White Pass arrangement, without its herald or lettering).
# White Pass green is a light, yellowish grass green and the yellow a warm one (photo of
# 95: about #4A7A39 and #D3AB3E in sun). The F7 palette's 2A5038 read nearly black-green.
GREEN, YELLOW, BLACK, UNDER = "3A6B3A", "E8BC3C", "141414", "1C1C1C"
# Builder's Black: a plain delivery scheme, black with an aluminium stripe and
# lettering (a generic stock look, not a documented builder's standard)
BUILDER_BLACK, ALUMINIUM = "0C0C0C", "B4B8BC"      # the black of the game's ALW Diesel Standard
# D&S orange over maroon (photo of 107, 2022: about #F8964B and #883D43 in sun)
DS_ORANGE, DS_MAROON = "E8822E", "7A2E30"
# Paint-map zones take their finish from the style string: a plain hex is smoothness 0.
# The material's _Smoothness (materials.txt, 1.0) multiplies it; 0.45 x 0.35 read matte
# next to the shiny F7. Glossy enamel, near the game's own default for paint (0.85).
PAINT_SMOOTHNESS = 0.7


def paint(hex_colour):
    return f"smooth(#{hex_colour}, {PAINT_SMOOTHNESS})"
SCHEMES = [
    # id suffix, name, image, (Extra, Primary, Secondary, Tertiary)
    # named by railroad, the same ids on both locos (wp, uw, builder; ds on the DL-535E only)
    ("wp", "White Pass", "wp", (GREEN, YELLOW, GREEN, BLACK)),   # default, green over yellow with nose wings
    # belt stripe with the nose chevron (cross-promotion for the map)
    ("uw", "Uintah & Western", "uw", ("3A3A3A", "8C2A1E", "3A3A3A", "E2C27A")),
    ("builder", "Builder's Black", "builder", (BUILDER_BLACK, BUILDER_BLACK, BUILDER_BLACK, ALUMINIUM)),
    ("solid", "Solid", "solid", (UNDER, "2B4B6F", UNDER, UNDER)),
]
# Durango & Silverton: orange over maroon on the wings map, the pinstripe in maroon
# (so not seen); after White Pass in the list, as on the DL-535E
SCHEMES.insert(1, ("ds", "Durango & Silverton", "wp", (DS_MAROON, DS_ORANGE, DS_MAROON, DS_MAROON)))


# lettering per scheme: the stripe scheme letters in its cream (red on red was unreadable)
LETTERING = {"uw": "E2C27A", "builder": ALUMINIUM, "solid": "E2C27A", "ds": "F2F2F2"}


def scheme_trim(suffix, colours):
    """Pilot, handrail and lettering colours that go with a scheme."""
    base, c1, c2, c3 = colours
    pilot = {"wp": c2, "ds": "1C1C1C"}.get(suffix, base)
    handrails = {"builder": ALUMINIUM, "ds": DS_MAROON}.get(suffix, c1)
    return {"pilot": pilot, "handrails": paint(handrails), "lettering": LETTERING.get(suffix, c1)}


# The game's own "ALW Diesel Standard" (rr/style-alw-diesel, car-styles pack) applies to
# every diesel (carTypeFilter LD) and sets only the base colour, to black; the other
# zones, the trim and the paint map come from the loco's base style. So the base style
# is Builder's Black: ALW Diesel Standard then *is* Builder's Black, and the mod ships
# no style of its own for it.
def base_scheme(schemes):
    return next(sc for sc in schemes if sc[0] == "builder")


def body_style(image, colours, prefix="wpy-shovelnose"):
    base, c1, c2, c3 = colours
    return {"color": paint(base), "color1": paint(c1), "color2": paint(c2), "color3": paint(c3),
            "image": f"./{prefix}-paintmap-{image}"}


WEATHERING_SCRIPT = """
// Swaps the body's albedo and mask for the chosen weathering look. The textures
// are baked per look by blender/shovelnose.py (clean, weathered).
var _observer = null

func apply(car) {
    var look = car.properties["customize.weathering"] ?? "clean"
    for group in car.getComponentsForStyle("Renderer.body") {
        group.material.setTexture("_MainTex", "./wpy-shovelnose-albedo-" + look)
        group.material.setTexture("_MetallicGlossMap", "./mgs_wpy-shovelnose-" + look)
    }
}

func onModelLoad(car) {
    apply(car)
    _observer = car.properties.observe("customize.weathering", false, (changed) => apply(car))
}

func onModelUnload(car) {
    _observer?.dispose()
    _observer = null
}
"""


def locomotive(ident, name, description, truck, tags=(), visible=True):
    default_suffix, _, default_image, default = base_scheme(SCHEMES)
    trim = scheme_trim(default_suffix, default)
    components = {
        "body": renderer_group("body", "Exterior Colorable", "Body"),
        "paint-apply": comp("Script", "Paint Apply", scriptAsset="rr/PaintMapRendererGroup", scriptInline="",
                            parameters={"styleClasses": ["Renderer.body"]}),
        "underframe": renderer_group("underframe", "Underframe", "Underframe"),
        "pilot": renderer_group("pilot", "Pilot", "Pilot"),
        "exhausts": renderer_group("exhausts", "Exhausts", "Exhausts"),
        "grilles": renderer_group("grilles", "Grille", "Grilles"),
        "handrails": renderer_group("handrails", "Handrails", "Handrails"),
        # front end: snow plow or plain pilot (Customize > Configurations)
        "front-plow": comp("DetailModel", "Front Plow", model="./wpy-shovelnose-plow", offset=[0, 0, 0],
                           count=1, cullScreenHeight=0.02, enabled=False),
        "front-pilot": comp("DetailModel", "Front Pilot", model="./wpy-shovelnose-pilot", offset=[0, 0, 0],
                            count=1, cullScreenHeight=0.02, enabled=False),
        "front-plow-script": comp("Script", "Front Plow Script", scriptAsset="rr/EnableComponentsPropertyEquals",
                                  scriptInline="", parameters={"components": ["front-plow"],
                                                               "key": "customize.front", "value": "plow",
                                                               "defaultEnabled": True}),
        "front-pilot-script": comp("Script", "Front Pilot Script", scriptAsset="rr/EnableComponentsPropertyEquals",
                                   scriptInline="", parameters={"components": ["front-pilot"],
                                                                "key": "customize.front", "value": "pilot",
                                                                "defaultEnabled": False}),
        # body weathering: swaps the body's albedo and mask (Customize > Weathering)
        "weathering": comp("Script", "Weathering", scriptInline=WEATHERING_SCRIPT),
        # stack: low square (default) or the tall Alco stack with the cab heater stack (Customize)
        **{f"stack-{k}": comp("DetailModel", f"Stack {k}", model=f"./wpy-shovelnose-stack-{k}", offset=[0, 0, 0],
                              count=1, cullScreenHeight=0.01, enabled=False) for k in STACKS},
        **{f"dieselexhaust-{k}": comp("DieselExhaust", f"DieselExhaust {k}", tf(top), enabled=False)
           for k, top in STACKS.items()},
        **{f"stack-{k}-script": comp("Script", f"Stack {k} Script", scriptAsset="rr/EnableComponentsPropertyEquals",
                                     scriptInline="", parameters={"components": [f"stack-{k}", f"dieselexhaust-{k}"],
                                                                  "key": "customize.stack", "value": k,
                                                                  "defaultEnabled": k == "short"})
           for k in STACKS},
        "front-headlight": comp("Headlight", "Front Headlight", tf(HEADLIGHT), forward=True, lighting="ShadowCasting"),
        "rear-headlight": comp("Headlight", "Rear Headlight", tf((0.0, 3.45, -6.72), FRONT, (0.8, 0.8, 0.8)),
                               forward=False, lighting="ShadowCasting"),
        "horn": comp("Horn", "Horn", tf((0.0, H_ROOF + 0.12, 3.9)), defaultHornIdentifier="rr/horn-nathan-m3"),
        **cab_components("shovelnose", (0.0, H_ROOF + 0.1, 3.6)),
        "compressor": comp("Compressor", "Compressor", tf((0.0, 2.0, 1.0)), style=1, animation=None, animationSpeed=1.0),
        "left-cab-ladder": comp("Ladder", "Left Cab Ladder", tf((-HW - 0.05, 1.05, 4.25), [0.0, 0.7071068, 0.0, -0.7071068]), height=1.4),
        "right-cab-ladder": comp("Ladder", "Right Cab Ladder", tf((HW + 0.05, 1.05, 4.25), [0.0, 0.7071068, 0.0, 0.7071068]), height=1.4),
        "loadtarget": comp("LoadTarget", "LoadTarget", tf((0.0, 0.8, 0.0)), radius=1.8, slotIndex=0),
        "left-lettering": comp("Decal", "Left Lettering", tf((-HW - 0.01, 1.75, -0.6), LEFT), size=[5.5, 0.6, 0.05],
                               content="RailroadName", image=None),
        "right-lettering": comp("Decal", "Right Lettering", tf((HW + 0.01, 1.75, -0.6), RIGHT), size=[5.5, 0.6, 0.05],
                                content="RailroadName", image=None),
        "left-roadnum": comp("Decal", "Left Road Number", tf((-HW - 0.01, 1.95, 4.9), LEFT), size=[0.6, 0.4, 0.08],
                             content="RoadNumber", image=None, styleClass="roadNumber, cab"),
        "right-roadnum": comp("Decal", "Right Road Number", tf((HW + 0.01, 1.95, 4.9), RIGHT), size=[0.6, 0.4, 0.08],
                              content="RoadNumber", image=None, styleClass="roadNumber, cab"),
        "front-roadnum": comp("Decal", "Front Road Number", tf((0.0, 1.95, 6.55), FRONT), size=[0.5, 0.3, 0.3],
                              content="RoadNumber", image=None, styleClass="roadNumber, front"),
    }
    return {
        "identifier": ident,
        "metadata": {"name": name, "description": description, "tags": ["diesel", "ge", "narrow gauge", *tags],
                     "credits": "dibujaron"},
        "definition": {
            "kind": "DieselLocomotive",
            "startingTractiveEffort": 50220,     # GE diagram: 30% adhesion
            "numMotors": 6,                      # six GE-842
            "gearRatio": [74, 11],
            "wheelDiameterIn": 34.0,
            "maxHorsepower": 800.0,              # Alco 6-251 (90-91); 92 up had 900
            "maxSpeedMph": 40.0,
            "notchRpm": [400.0, 400.0, 475.0, 550.0, 625.0, 700.0, 775.0, 850.0, 1000.0],
            "maxVoltage": 600.0,
            "motorContinuousAmps": 600.0,
            "styles": {
                "Renderer.body": body_style(default_image, default),
                "Renderer.underframe": {"color": UNDER, "customize-color": "Underframe"},
                "Renderer.pilot": {"color": trim["pilot"], "customize-color": "Plow / Pilot"},
                "Renderer.truck": {"color": UNDER, "customize-color": "Trucks"},
                "Renderer.exhausts": {"color": "4E3426", "customize-color": "Stack"},
                "Renderer.grilles": {"color": "2A2A2A", "customize-color": "Grilles"},
                "Renderer.cabInterior": {"color": CAB_COLOUR, "customize-color": "Cab Interior"},
                "Renderer.handrails": {"color": trim["handrails"], "customize-color": "Handrails"},
                "Decal.railroadName": {"color": trim["lettering"], "customize-color": "Lettering", "customize-text": "Railroad Name"},
                "Decal.roadNumber": {"color": trim["lettering"], "customize-color": "Numbers"},
            },
            "defaultProperties": {"customize.front": "plow", "customize.stack": "short",
                                  "customize.weathering": "clean"},
            "modelIdentifier": "./wpy-shovelnose",
            "carType": "LD",
            "visibleInPlacer": visible,
            "basePrice": 30000,
            "baseRoadNumber": "90",
            "weightEmpty": 164600,               # 167,400 lb loaded, less 400 gal of fuel
            "truckIdentifier": truck,
            "loadSlots": [{"maximumCapacity": 400.0, "loadUnits": "Gallons",
                           "requiredLoadIdentifier": "rr/diesel-fuel"}],
            "truckSeparation": TRUCK_SEP,
            # coupled length: the diagram's 45'-7 3/4" less 8 cm each end, or the game's
            # coupler stood too far out (blender/shovelnose.py COUPLER_IN)
            "length": round(L_KNUCKLES - 2 * COUPLER_IN, 3),
            "couplerHeight": 0.835,
            "airHosePosition": [-0.345, 0.877, 0.1],
            "brakeAnimations": [],
            "maximumCurveDegrees": 40.0,
            "components": components,
        },
    }


def car_style(loco_ids, suffix, name, image, colours, prefix="wpy-shovelnose", trim=None, extra=None):
    base, c1, c2, c3 = colours
    trim = trim or scheme_trim(suffix, colours)
    return {
        "identifier": f"{loco_ids[0]}-{suffix}",
        "metadata": {"name": name, "description": "", "tags": [], "credits": "dibujaron"},
        "definition": {
            "kind": "CarStyle",
            "name": name,
            "carIdentifiers": list(loco_ids),
            "styles": {
                "Renderer.body": body_style(image, colours, prefix),
                "Renderer.pilot": {"color": trim["pilot"]},
                "Renderer.handrails": {"color": trim["handrails"]},
                "Renderer.underframe": {"color": UNDER},
                "Renderer.truck": {"color": UNDER},
                "Decal.railroadName": {"color": trim["lettering"]},
                "Decal.roadNumber": {"color": trim["lettering"]},
                **(extra or {}),
            },
        },
    }


WHEEL_D = 34 * IN
TRUCK_LEN = 4.22                       # side frame length (blender/truck.py: 2 x LEN)


def truck(ident, gauge_name, kind="GE C-C truck, 34 in wheels", diameter=WHEEL_D, length=TRUCK_LEN):
    """Our C-C trucks (blender/truck.py, blender/alco_truck.py), one model per gauge."""
    return {
        "identifier": ident,
        "metadata": {"name": ident.split("/")[1], "description": f"{kind}, {gauge_name}",
                     "tags": [], "credits": "dibujaron"},
        "definition": {
            "kind": "Truck",
            "modelIdentifier": "./" + ident.split("/")[1],
            "diameter": round(diameter, 4),
            "length": length,
            "numberOfAxles": 3,
            "wheelTransforms": [{"path": [f"Wheelset{i}"]} for i in range(3)],
            "brakeAnimation": {"clipName": "Brakes"},
            "components": {"renderergroup-truck": renderer_group("truck", "Truck", "RendererGroup Truck")},
            "defaultProperties": {},
        },
    }


# --- MLW DL-535E ------------------------------------------------------------
# Model numbers from blender/dl535e.py (Blender X right, Y forward, Z up ->
# Unity X, Z, Y here).

DL = "wpy-dl535e"
DL_KNUCKLES = 46 * FT + 8 * IN
DL_TRUCK_SEP = 23 * FT
DL_HW_HOOD = 9.5 * FT / 2                    # cab
DL_HW_LONG = 1.00                            # long hood (blender/dl535e.py HW_LONG)
DL_HW_DECK = 1.56
DL_Y_SILL = 22 * FT
DL_Y_CAB_F = DL_Y_SILL - 0.46 - 2.30          # blender/dl535e.py Y_CAB_F: a 2.3 m short hood
DL_CAB_POINT = 0.30                          # CAB_POINT: the cab front's point stands this far ahead
DL_Y_CAB_R = DL_Y_CAB_F - 1.80               # Y_CAB_R
DL_Y_HOOD_R = -DL_Y_SILL + 0.50
DL_Z_HOOD = 12 * FT + 8 * IN
DL_STACK_Y = DL_Y_CAB_F - 5.50               # STACK_Y
DL_STACK = (0.30, DL_Z_HOOD + 0.50, DL_STACK_Y)  # STACK_X: off the centre line
DL_Z_CAB = 13 * FT                           # Z_CAB, the cab roof's crown
DL_WHEEL_D = 40 * IN
DL_TRUCK_LEN = 2 * (63 * IN + 0.55)          # blender/alco_truck.py: 2 x LEN

DL_SCHEMES = [
    # id suffix, name, paint-map image, (Extra = roofs, Primary = upper, Secondary = lower, Tertiary = stripe)
    ("wp", "White Pass", "wp", (GREEN, YELLOW, GREEN, BLACK)),          # default
    ("ds", "Durango & Silverton", "ds", (DS_MAROON, DS_ORANGE, DS_MAROON, DS_MAROON)),
    ("uw", "Uintah & Western", "uw", ("3A3A3A", "8C2A1E", "3A3A3A", "E2C27A")),
    ("builder", "Builder's Black", "builder", (BUILDER_BLACK, BUILDER_BLACK, BUILDER_BLACK, ALUMINIUM)),
    ("solid", "Solid", "solid", (UNDER, "2B4B6F", UNDER, UNDER)),
]


def dl_trim(suffix, colours):
    """Plow, railing, roof-equipment and lettering colours per scheme (photos):
    WP green plow, yellow railings, black lettering; D&S black plow, maroon
    railings, white lettering."""
    base, c1, c2, c3 = colours
    return {
        "wp": {"pilot": GREEN, "handrails": paint(YELLOW), "topside": paint(GREEN), "lettering": "141414"},
        "ds": {"pilot": "1C1C1C", "handrails": paint(DS_MAROON), "topside": paint(DS_MAROON), "lettering": "F2F2F2"},
        "uw": {"pilot": "3A3A3A", "handrails": paint("E2C27A"), "topside": paint("3A3A3A"), "lettering": "E2C27A"},
        "builder": {"pilot": BUILDER_BLACK, "handrails": paint(ALUMINIUM), "topside": paint(BUILDER_BLACK),
                    "lettering": ALUMINIUM},
    }.get(suffix, {"pilot": base, "handrails": paint(c1), "topside": paint(base), "lettering": "E2C27A"})


DL_WEATHERING_SCRIPT = WEATHERING_SCRIPT.replace("wpy-shovelnose", DL).replace("blender/shovelnose.py", "blender/dl535e.py")


def dl_face_rot(sx):
    """Decal rotation for the cab front half on side sx (+1 right): FRONT turned
    by the half's angle (CAB_POINT over the cab's half-width)."""
    phi = math.pi + sx * math.atan2(DL_CAB_POINT, DL_HW_HOOD)
    return [0.0, round(math.sin(phi / 2), 7), 0.0, round(math.cos(phi / 2), 7)]


def dl_locomotive(ident, name, description, truck_id, tags=(), visible=True):
    suffix, _, image, colours = base_scheme(DL_SCHEMES)
    trim = dl_trim(suffix, colours)
    yf = DL_Y_CAB_F
    components = {
        "body": renderer_group("body", "DL535E Exterior Colorable", "Body"),
        "paint-apply": comp("Script", "Paint Apply", scriptAsset="rr/PaintMapRendererGroup", scriptInline="",
                            parameters={"styleClasses": ["Renderer.body"]}),
        "underframe": renderer_group("underframe", "Underframe", "Underframe"),
        "pilot": renderer_group("pilot", "Pilot", "Pilot"),
        "exhausts": renderer_group("exhausts", "Exhausts", "Exhausts"),
        "grilles": renderer_group("grilles", "Grille", "Grilles"),
        "handrails": renderer_group("handrails", "Handrails", "Handrails"),
        "topside": renderer_group("topside", "Topside", "Topside"),
        # front end: snow plow or plain pilot (Customize > Configurations)
        **{f"front-{k}": comp("DetailModel", f"Front {k}", model=f"./{DL}-{k}", offset=[0, 0, 0],
                              count=1, cullScreenHeight=0.02, enabled=False) for k in ("plow", "pilot")},
        **{f"front-{k}-script": comp("Script", f"Front {k} Script", scriptAsset="rr/EnableComponentsPropertyEquals",
                                     scriptInline="", parameters={"components": [f"front-{k}"], "key": "customize.front",
                                                                  "value": k, "defaultEnabled": k == "plow"})
           for k in ("plow", "pilot")},
        # roof equipment (box behind the cab, stack box, radiator housing is in the body):
        # its own model so it takes the Roof Equipment colour
        # (its own key: sharing "topside" with the RendererGroup above dropped the group, and the
        # roof equipment showed unpainted white)
        "topside-model": comp("DetailModel", "Topside", model=f"./{DL}-topside", offset=[0, 0, 0],
                        count=1, cullScreenHeight=0.01),
        "dieselexhaust": comp("DieselExhaust", "DieselExhaust", tf(DL_STACK)),
        "weathering": comp("Script", "Weathering", scriptInline=DL_WEATHERING_SCRIPT),
        # one headlight each end, the game light on its lens (blender/dl535e.py HEADLIGHT_FRONT / _REAR):
        # front: the left lens of the twin beams on the cab's point, scaled down so the game's glow disc
        # covers that lens only (at full size it spread over both); rear: left of centre on the hood's end
        "front-headlight": comp("Headlight", "Front Headlight", tf((-0.11, 3.72, yf + DL_CAB_POINT + 0.14), scale=(0.5, 0.5, 0.5)), forward=True,
                                lighting="ShadowCasting"),
        "rear-headlight": comp("Headlight", "Rear Headlight", tf((-0.33, 3.32, DL_Y_HOOD_R - 0.16), FRONT, (0.8, 0.8, 0.8)),
                               forward=False, lighting="ShadowCasting"),
        "horn": comp("Horn", "Horn", tf((-0.55, DL_Z_HOOD + 0.16, yf - 0.40)), defaultHornIdentifier="rr/horn-nathan-m3"),
        "compressor": comp("Compressor", "Compressor", tf((0.0, 2.0, 0.5)), style=1, animation=None, animationSpeed=1.0),
        **cab_components("dl535e", (0.55, 4.16, yf - 0.45)),       # at the bell on the cab roof
        **{f"{side}-{end}-ladder": comp("Ladder", f"{side.title()} {end.title()} Ladder",
                                        tf((sx * (DL_HW_DECK + 0.05), 1.0, ey * (DL_Y_SILL - 0.38)),
                                           [0.0, 0.7071068, 0.0, sx * 0.7071068]), height=1.4)
           for side, sx in (("left", -1), ("right", 1)) for end, ey in (("front", 1), ("rear", -1))},
        "loadtarget": comp("LoadTarget", "LoadTarget", tf((0.0, 0.8, 0.0)), radius=1.8, slotIndex=0),
        "left-lettering": comp("Decal", "Left Lettering", tf((-DL_HW_LONG - 0.01, 3.00, DL_Y_CAB_F - 5.95), LEFT),
                               size=[3.6, 0.80, 0.05], content="RailroadName", image=None),
        "right-lettering": comp("Decal", "Right Lettering", tf((DL_HW_LONG + 0.01, 3.00, DL_Y_CAB_F - 5.95), RIGHT),
                                size=[3.6, 0.80, 0.05], content="RailroadName", image=None),
        "left-roadnum": comp("Decal", "Left Road Number", tf((-DL_HW_HOOD - 0.01, 2.05, yf - 0.90), LEFT),
                             size=[0.75, 0.5, 0.08], content="RoadNumber", image=None, styleClass="roadNumber, cab"),
        "right-roadnum": comp("Decal", "Right Road Number", tf((DL_HW_HOOD + 0.01, 2.05, yf - 0.90), RIGHT),
                              size=[0.75, 0.5, 0.08], content="RoadNumber", image=None, styleClass="roadNumber, cab"),
        # a number board over the outer half of each windshield, on the two angled halves
        # of the cab front (blender/dl535e.py NB_X, NB_Z)
        **{f"front-roadnum-{side}": comp("Decal", f"Front Road Number {side.title()}",
                                         tf((sx * 0.68, 3.61, yf + DL_CAB_POINT * (1 - 0.68 / DL_HW_HOOD) + 0.06),
                                            dl_face_rot(sx)),
                                         size=[0.40, 0.13, 0.14], content="RoadNumber", image=None,
                                         styleClass="roadNumber, front")
           for side, sx in (("left", -1), ("right", 1))},
        "rear-roadnum": comp("Decal", "Rear Road Number", tf((0.45, 3.32, DL_Y_HOOD_R - 0.08)),
                             size=[0.40, 0.16, 0.12], content="RoadNumber", image=None, styleClass="roadNumber, rear"),
    }
    return {
        "identifier": ident,
        "metadata": {"name": name, "description": description,
                     "tags": ["diesel", "alco", "mlw", "narrow gauge", *tags], "credits": "dibujaron"},
        "definition": {
            "kind": "DieselLocomotive",
            "startingTractiveEffort": 43200,     # MLW sheet, 25% adhesion
            "numMotors": 6,                      # six GE 764
            "gearRatio": [90, 17],
            "wheelDiameterIn": 40.0,
            "maxHorsepower": 1200.0,             # Alco 6-251D
            "maxSpeedMph": 40.0,
            "notchRpm": [400.0, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0, 1100.0],
            "maxVoltage": 800.0,
            "motorContinuousAmps": 750.0,
            "styles": {
                "Renderer.body": body_style(image, colours, DL),
                "Renderer.underframe": {"color": UNDER, "customize-color": "Underframe"},
                "Renderer.pilot": {"color": trim["pilot"], "customize-color": "Plow / Pilot"},
                "Renderer.truck": {"color": UNDER, "customize-color": "Trucks"},
                "Renderer.exhausts": {"color": "1C1C1C", "customize-color": "Stack"},
                "Renderer.grilles": {"color": "2A2A2A", "customize-color": "Grilles"},
                "Renderer.cabInterior": {"color": CAB_COLOUR, "customize-color": "Cab Interior"},
                "Renderer.handrails": {"color": trim["handrails"], "customize-color": "Handrails"},
                "Renderer.topside": {"color": trim["topside"], "customize-color": "Roof Equipment"},
                "Decal.railroadName": {"color": trim["lettering"], "customize-color": "Lettering", "customize-text": "Railroad Name"},
                "Decal.roadNumber": {"color": trim["lettering"], "customize-color": "Numbers"},
            },
            "defaultProperties": {"customize.front": "plow",
                                  "customize.weathering": "clean"},
            "modelIdentifier": f"./{DL}",
            "carType": "LD",
            "visibleInPlacer": visible,
            "basePrice": 45000,
            "baseRoadNumber": "101",
            "weightEmpty": 208900,               # 216,000 lb loaded, less 1,000 gal of fuel
            "truckIdentifier": truck_id,
            "loadSlots": [{"maximumCapacity": 1000.0, "loadUnits": "Gallons",
                           "requiredLoadIdentifier": "rr/diesel-fuel"}],
            "truckSeparation": round(DL_TRUCK_SEP, 3),
            "length": round(DL_KNUCKLES - 2 * COUPLER_IN, 3),
            "couplerHeight": 0.835,
            "airHosePosition": [-0.345, 0.877, 0.1],
            "brakeAnimations": [],
            "maximumCurveDegrees": 40.0,
            "components": components,
        },
    }


def dl535e_objects():
    sg, n3, cape = f"dibujaron/{DL}", f"dibujaron/{DL}-3ft", f"dibujaron/{DL}-3ft6in"
    metre = f"dibujaron/{DL}-metre"
    desc = ("MLW DL-535E (1969-71), the White Pass 100 class: 1,200 hp C-C hood unit, Alco 6-251D "
            "engine, six GE 764 motors. ")
    name = "MLW DL-535E"
    kind = "Alco/MLW cast C-C truck, 40 in wheels"
    out = [truck(f"dibujaron/wpy-alco-truck-{k}", g, kind, DL_WHEEL_D, round(DL_TRUCK_LEN, 3))
           for k, g in (("sg", "standard gauge"), ("n3", "3 ft gauge"), ("cape", "3 ft 6 in gauge"), ("metre", "metre gauge"))]
    out += [dl_locomotive(sg, name, desc + "Standard gauge.", "dibujaron/wpy-alco-truck-sg"),
            dl_locomotive(n3, name + " (3 ft)", desc + "3 ft gauge, as built.", "dibujaron/wpy-alco-truck-n3",
                          tags=["gauge:3ft", f"family:{sg}"], visible=False),
            dl_locomotive(cape, name + " (3 ft 6 in)", desc + "3 ft 6 in (Cape) gauge.",
                          "dibujaron/wpy-alco-truck-cape", tags=["gauge:3ft6in", f"family:{sg}"], visible=False),
            dl_locomotive(metre, name + " (metre)", desc + "Metre gauge.",
                          "dibujaron/wpy-alco-truck-metre", tags=["gauge:metre", f"family:{sg}"], visible=False)]
    for suffix, sname, image, colours in DL_SCHEMES:
        if suffix == "builder":            # the game's ALW Diesel Standard (base_scheme)
            continue
        trim = dl_trim(suffix, colours)
        out.append(car_style((sg, n3, cape, metre), suffix, sname, image, colours, prefix=DL, trim=trim,
                             extra={"Renderer.topside": {"color": trim["topside"]}}))
    return out


def main():
    sg = "dibujaron/wpy-shovelnose"
    # not "-n3": the kitbash mod narrows the trucks of any dibujaron/*-n3 car
    n3 = "dibujaron/wpy-shovelnose-3ft"
    cape = "dibujaron/wpy-shovelnose-3ft6in"
    metre = "dibujaron/wpy-shovelnose-metre"
    desc = ("GE pattern GEX3341 (1954-66), the White Pass 90 class: 84-ton C-C road switcher, "
            "Alco 6-251 engine, 800 hp. ")
    name = "GE 84-Ton C-C Shovelnose"
    objects = [truck("dibujaron/wpy-ge-truck-sg", "standard gauge"),
               truck("dibujaron/wpy-ge-truck-n3", "3 ft gauge"),
               truck("dibujaron/wpy-ge-truck-cape", "3 ft 6 in gauge"),
               truck("dibujaron/wpy-ge-truck-metre", "metre gauge"),
               locomotive(sg, name, desc + "Standard gauge.", "dibujaron/wpy-ge-truck-sg"),
               # 3 ft, Cape and metre: hidden unless the Narrow Gauge mod is installed (it reads the tag)
               locomotive(n3, name + " (3 ft)", desc + "3 ft gauge, as built.", "dibujaron/wpy-ge-truck-n3",
                          tags=["gauge:3ft", f"family:{sg}"], visible=False),
               locomotive(cape, name + " (3 ft 6 in)", desc + "3 ft 6 in (Cape) gauge.",
                          "dibujaron/wpy-ge-truck-cape", tags=["gauge:3ft6in", f"family:{sg}"], visible=False),
               locomotive(metre, name + " (metre)", desc + "Metre gauge.",
                          "dibujaron/wpy-ge-truck-metre", tags=["gauge:metre", f"family:{sg}"], visible=False)]
    for suffix, sname, image, colours in SCHEMES:
        if suffix == "builder":            # the game's ALW Diesel Standard (base_scheme)
            continue
        objects.append(car_style((sg, n3, cape, metre), suffix, sname, image, colours))
    objects += dl535e_objects()
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"objects": objects}, f, indent=2)
        f.write("\n")
    print("wrote", os.path.normpath(OUT), len(objects), "objects")


if __name__ == "__main__":
    main()
