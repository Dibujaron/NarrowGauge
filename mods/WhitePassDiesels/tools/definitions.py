"""Writes pack/Definitions.json: the shovelnose locomotive(s) and their paint schemes.

Positions are Unity car space: X right, Y up from rail head, Z forward (nose),
origin midway between the knuckles. Model numbers come from blender/shovelnose.py.

  python tools/definitions.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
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
    # named by railroad, the same ids on both locos (wp, ds, uw, solid; builder is the base style)
    ("wp", "White Pass", "wp", (GREEN, YELLOW, GREEN, BLACK)),   # default, green over yellow with nose wings
    # belt stripe with the nose chevron (cross-promotion for the map)
    ("uw", "Uintah & Western", "uw", ("3A3A3A", "8C2A1E", "3A3A3A", "E2C27A")),
    ("builder", "Builder's Black", "builder", (BUILDER_BLACK, BUILDER_BLACK, BUILDER_BLACK, ALUMINIUM)),
    ("solid", "Solid", "solid", (UNDER, "2B4B6F", UNDER, UNDER)),
]
# Durango & Silverton: orange over maroon on the wings map, the pinstripe in maroon
# (so not seen); second in the list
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
        # no Bell: its builder needs an Animator on the model (NRE without one)
        "compressor": comp("Compressor", "Compressor", tf((0.0, 2.0, 1.0)), style=1, animation=None, animationSpeed=1.0),
        "engineer-seat": comp("Seat", "Engineer Seat", tf((0.72, 2.85, 4.85)), priority=0),
        "conductor-seat": comp("Seat", "Conductor Seat", tf((-0.72, 2.85, 4.85)), priority=1),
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
    """Our C-C trucks (blender/truck.py), one model per gauge."""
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


def main():
    sg = "dibujaron/wpy-shovelnose"
    # not "-n3": the kitbash mod narrows the trucks of any dibujaron/*-n3 car
    n3 = "dibujaron/wpy-shovelnose-3ft"
    cape = "dibujaron/wpy-shovelnose-3ft6in"
    desc = ("GE pattern GEX3341 (1954-66), the White Pass 90 class: 84-ton C-C road switcher, "
            "Alco 6-251 engine, 800 hp. ")
    name = "GE 84-Ton C-C Shovelnose"
    objects = [truck("dibujaron/wpy-ge-truck-sg", "standard gauge"),
               truck("dibujaron/wpy-ge-truck-n3", "3 ft gauge"),
               truck("dibujaron/wpy-ge-truck-cape", "3 ft 6 in gauge"),
               locomotive(sg, name, desc + "Standard gauge.", "dibujaron/wpy-ge-truck-sg"),
               # 3 ft and Cape: hidden unless the Narrow Gauge mod is installed (it reads the tag)
               locomotive(n3, name + " (3 ft)", desc + "3 ft gauge, as built.", "dibujaron/wpy-ge-truck-n3",
                          tags=["gauge:3ft", f"family:{sg}"], visible=False),
               locomotive(cape, name + " (3 ft 6 in)", desc + "3 ft 6 in (Cape) gauge.",
                          "dibujaron/wpy-ge-truck-cape", tags=["gauge:3ft6in", f"family:{sg}"], visible=False)]
    for suffix, sname, image, colours in SCHEMES:
        if suffix == "builder":            # the game's ALW Diesel Standard (base_scheme)
            continue
        objects.append(car_style((sg, n3, cape), suffix, sname, image, colours))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"objects": objects}, f, indent=2)
        f.write("\n")
    print("wrote", os.path.normpath(OUT), len(objects), "objects")


if __name__ == "__main__":
    main()
