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
H_ROOF = 12 * FT + 4.75 * IN
HW = 9.5 * FT / 2
TRUCK_SEP = 6.477                      # 21'-2 1/2" between centre plates (axle-derived)
HEADLIGHT = (0.0, H_ROOF + 0.06, 5.96)       # lamp face of the roof headlight box
STACK = (0.0, H_ROOF + 0.42, -2.45)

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
# Colours from the game's own diesel palette (F7 styles), so they sit right next to them.
GREEN, YELLOW, BLACK, UNDER = "2A5038", "E6BA23", "141414", "1C1C1C"
# Paint-map zones take their finish from the style string: a plain hex is smoothness 0
# (dead matte, flat "cartoon" shading in game). Semi-gloss enamel, a little worn.
PAINT_SMOOTHNESS = 0.45


def paint(hex_colour):
    return f"smooth(#{hex_colour}, {PAINT_SMOOTHNESS})"
SCHEMES = [
    # id suffix, name, image, (Extra, Primary, Secondary, Tertiary)
    ("wings", "Two-Tone with Nose Wings", "wings", (GREEN, YELLOW, GREEN, BLACK)),   # default (user's pick)
    ("twotone", "Two-Tone", "twotone", (GREEN, YELLOW, GREEN, BLACK)),
    ("stripe", "Belt Stripe", "stripe", ("3A3A3A", "8C2A1E", "3A3A3A", "E2C27A")),
    ("solid", "Solid", "solid", (UNDER, "2B4B6F", UNDER, UNDER)),
]


def body_style(image, colours):
    base, c1, c2, c3 = colours
    return {"color": paint(base), "color1": paint(c1), "color2": paint(c2), "color3": paint(c3),
            "image": f"./wpy-shovelnose-paintmap-{image}"}


def locomotive(ident, name, description, truck):
    _, _, default_image, default = SCHEMES[0]
    components = {
        "body": renderer_group("body", "Exterior Colorable", "Body"),
        "paint-apply": comp("Script", "Paint Apply", scriptAsset="rr/PaintMapRendererGroup", scriptInline="",
                            parameters={"styleClasses": ["Renderer.body"]}),
        "underframe": renderer_group("underframe", "Underframe", "Underframe"),
        "pilot": renderer_group("pilot", "Pilot", "Pilot"),
        "exhausts": renderer_group("exhausts", "Exhausts", "Exhausts"),
        "grilles": renderer_group("grilles", "Grille", "Grilles"),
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
        "dieselexhaust": comp("DieselExhaust", "DieselExhaust", tf(STACK)),
        "front-headlight": comp("Headlight", "Front Headlight", tf(HEADLIGHT), forward=True, lighting="ShadowCasting"),
        "rear-headlight": comp("Headlight", "Rear Headlight", tf((0.0, 3.45, -6.62), FRONT, (0.8, 0.8, 0.8)),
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
        "metadata": {"name": name, "description": description, "tags": ["diesel", "ge", "narrow gauge"],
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
                "Renderer.pilot": {"color": GREEN, "customize-color": "Plow / Pilot"},
                "Renderer.truck": {"color": UNDER, "customize-color": "Trucks"},
                "Renderer.exhausts": {"color": UNDER, "customize-color": "Stack"},
                "Renderer.grilles": {"color": "2A2A2A", "customize-color": "Grilles"},
                "Decal.railroadName": {"color": YELLOW, "customize-color": "Lettering", "customize-text": "Railroad Name"},
                "Decal.roadNumber": {"color": YELLOW, "customize-color": "Numbers"},
            },
            "defaultProperties": {"customize.front": "plow"},
            "modelIdentifier": "./wpy-shovelnose",
            "carType": "LD",
            "visibleInPlacer": True,
            "basePrice": 30000,
            "baseRoadNumber": "90",
            "weightEmpty": 164600,               # 167,400 lb loaded, less 400 gal of fuel
            "truckIdentifier": truck,
            "loadSlots": [{"maximumCapacity": 400.0, "loadUnits": "Gallons",
                           "requiredLoadIdentifier": "rr/diesel-fuel"}],
            "truckSeparation": TRUCK_SEP,
            "length": round(L_KNUCKLES, 3),
            "couplerHeight": 0.835,
            "airHosePosition": [-0.345, 0.877, 0.1],
            "brakeAnimations": [],
            "maximumCurveDegrees": 40.0,
            "components": components,
        },
    }


def car_style(loco_id, suffix, name, image, colours):
    base, c1, c2, c3 = colours
    return {
        "identifier": f"{loco_id}-{suffix}",
        "metadata": {"name": name, "description": "", "tags": [], "credits": "dibujaron"},
        "definition": {
            "kind": "CarStyle",
            "name": name,
            "carIdentifiers": [loco_id],
            "styles": {
                "Renderer.body": body_style(image, colours),
                "Renderer.pilot": {"color": c2 if suffix in ("twotone", "wings") else base},
                "Renderer.underframe": {"color": UNDER},
                "Renderer.truck": {"color": UNDER},
                "Decal.railroadName": {"color": c1 if c2 != c1 else c3},
                "Decal.roadNumber": {"color": c1 if c2 != c1 else c3},
            },
        },
    }


def main():
    sg = "dibujaron/wpy-shovelnose"
    objects = [locomotive(sg, 'GE 84-Ton C-C "Shovelnose"',
                          "GE pattern GEX3341 (1954-66), the White Pass 90 class: 84-ton C-C road switcher, "
                          "Alco 6-251 engine, 800 hp. "
                          "Standard-gauge version on EMD Flexicoil trucks.",
                          "rr/truck.emd.flexcoil")]
    for suffix, name, image, colours in SCHEMES:
        objects.append(car_style(sg, suffix, name, image, colours))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"objects": objects}, f, indent=2)
        f.write("\n")
    print("wrote", os.path.normpath(OUT), len(objects), "objects")


if __name__ == "__main__":
    main()
