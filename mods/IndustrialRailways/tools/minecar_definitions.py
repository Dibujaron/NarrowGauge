"""Definitions for the four-wheel mine car (blender/minecar.py): the car in each gauge, its
one-axle "truck" in each gauge, and its paint scheme. tools/definitions.py adds these to
pack/Definitions.json and the materials to pack/Textures/materials.txt.

Positions are Unity car space: X right, Y up from the rail head, Z forward; a minecar.py
point (x, y, z) is (x, z, y) here.
"""
import os

IN = 0.0254

# --- blender/minecar.py numbers (keep in step) ---
GAUGES = {"600mm": 0.600, "2ft": 24 * IN, "2ft3in": 27 * IN, "2ft6in": 30 * IN, "800mm": 0.800,
          "3ft": 36 * IN, "metre": 1.0, "cape": 42 * IN, "sg": 56.5 * IN}
R = 7 * IN
WHEELBASE = 1.0
L_BOX, T_PLANK = 2.10, 0.05
HL = L_BOX / 2
Z_FLOOR, Z_TOP = 0.47, 1.08
Z_COUPLER = 0.50
HEAD = HL + 0.10                 # bumper face


def box_hw(g):
    return max(0.50, g / 2 + 0.21)


# minecar.make_materials: linear rgb, roughness, metallic (exported as minecar-<key>)
MATERIALS = {
    "wood": ((0.16, 0.12, 0.085), 0.85, 0), "iron": ((0.035, 0.032, 0.03), 0.7, 0),
    "wheel": ((0.04, 0.04, 0.04), 0.6, 0), "tread": ((0.38, 0.37, 0.36), 0.4, 1),
    "steel": ((0.30, 0.30, 0.30), 0.55, 1),
}
# paint: (style class, material, Customize label); own class names, so the game's freight
# schemes (which colour "body") leave the boards their own colour
PAINT = [("minecar wood", "wood", "Boards"), ("minecar iron", "iron", "Ironwork")]
LETTERING = "D8D0BC"
# wood schemes (sRGB hex for the boards). The car requires its own styles, so the game deals
# each new car one of these at random (CarStyleSelector.AutoSelect): a string of cars comes
# out in mixed boards, as a mine's cars did after years of repairs
WOODS = [
    ("weathered", "Weathered Grey", "7A746A"),
    ("pine", "New Pine", "B08A5A"),
    ("oak", "Oak", "7A5A3A"),
    ("oiled", "Oiled Dark", "4A3D30"),
    ("oxide", "Red Oxide", "6E2E20"),
    ("faded", "Faded Red", "8C5446"),
]


def style_id(key):
    return f"dibujaron/ir-minecar-style-{key}"


def srgb(c):
    return round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))


def hexc(rgb):
    return "".join(f"{srgb(c):02X}" for c in rgb)


def material_lines():
    tex = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack", "Textures")
    out = []
    for k, (rgb, rough, metal) in MATERIALS.items():
        if os.path.exists(os.path.join(tex, f"ir-minecar-{k}-albedo.png")):     # blender/texbake_minecar.py
            out.append(f"minecar-{k}|{hexc(rgb)}|mgs_ir-minecar-{k}|1.00|ir-minecar-{k}-albedo|ir-minecar-{k}-normal")
        else:
            out.append(f"minecar-{k}|{hexc(rgb)}|{'mgs_metal' if metal else 'mgs_dielectric'}|{1 - rough:.2f}")
    return out


def tf(pos=(0, 0, 0), rot=(0, 0, 0, 1)):
    return {"position": [round(v, 4) for v in pos], "rotation": list(rot), "scale": [1.0, 1.0, 1.0]}


def comp(kind, name, transform=None, **fields):
    return {"kind": kind, **fields, "name": name, "transform": transform or tf(), "parent": None, "enabled": True}


LEFT = [0.0, 0.7071068, 0.0, 0.7071068]
RIGHT = [0.0, -0.7071068, 0.0, 0.7071068]


def truck(gauge):
    model = f"ir-minecar-axle-{gauge}"
    return {
        "identifier": f"dibujaron/{model}",
        "metadata": {"name": f"Mine Car Wheelset ({gauge})", "description": "One axle of the four-wheel mine car",
                     "tags": [], "credits": "dibujaron"},
        "definition": {
            "kind": "Truck",
            "modelIdentifier": f"./{model}",
            "diameter": round(2 * R, 4),
            "length": 0.0,
            "numberOfAxles": 1,
            # from the prefab root: the stock trucks' first element is a child named after the
            # model (their FBX root node); ours has "wheels" straight under the root
            "wheelTransforms": [{"path": ["wheels"]}],
            "brakeAnimation": {"clipName": "Brake"},
            "components": {},
        },
    }


def car(gauge, ident, name, tags, visible):
    g = GAUGES[gauge]
    hw = box_hw(g)
    iw, il = hw - T_PLANK, HL - T_PLANK
    depth = Z_TOP - Z_FLOOR
    volume = 2 * iw * 2 * il * depth                 # m3, level full
    # coal at about 50 lb/ft3 (800 kg/m3) heaped a little: the 3 ft car takes about 2 1/2 tons
    capacity = round(volume * 1.1 * 800 / 0.4536, -2)
    empty = round(1000 + 900 * (2 * hw), -1)          # oak box and iron: ~2,200 lb for the 3 ft car
    length = 2 * (HEAD + 0.15)                        # to the knuckle faces (as the Porter)
    components = [
        comp("LoadTarget", "Load", tf((0, Z_TOP + 0.2, 0)), radius=1.5, slotIndex=0),
        comp("LoadModelVolume", "LoadModelVolume", tf((0, (Z_FLOOR + Z_TOP + 0.25) / 2, 0)), slotIndex=0,
             size=[round(2 * iw, 3), round(depth + 0.25, 3), round(2 * il, 3)]),
        # the game's heap for bulk loads (coal, ore, gravel): a layer on the floor rising to a
        # low crown over the top
        comp("AggregateLoadModel", "AggregateLoadModel", keyframes=[
            {"percentFull": 0.0, "size": [round(2 * iw - 0.1, 3), 0.0, round(2 * il - 0.3, 3)],
             "position": [0.0, Z_FLOOR, 0.0]},
            {"percentFull": 0.5, "size": [round(2 * iw, 3), 0.15, round(2 * il, 3)],
             "position": [0.0, round(Z_FLOOR + depth * 0.45, 3), 0.0]},
            {"percentFull": 1.0, "size": [round(2 * iw, 3), 0.25, round(2 * il, 3)],
             "position": [0.0, round(Z_TOP - 0.02, 3), 0.0]},
        ]),
        comp("Decal", "Left Number", tf((-(hw + 0.003), Z_TOP - 0.20, -0.70), LEFT), size=[0.36, 0.16, 0.05],
             content="RoadNumber", image=None, styleClass="lettering roadNumber"),
        comp("Decal", "Right Number", tf((hw + 0.003, Z_TOP - 0.20, 0.70), RIGHT), size=[0.36, 0.16, 0.05],
             content="RoadNumber", image=None, styleClass="lettering roadNumber"),
        comp("Decal", "Left Name", tf((-(hw + 0.003), Z_TOP - 0.20, 0.0), LEFT), size=[0.55, 0.14, 0.05],
             content="ReportingMark", image=None, styleClass="lettering"),
        comp("Decal", "Right Name", tf((hw + 0.003, Z_TOP - 0.20, 0.0), RIGHT), size=[0.55, 0.14, 0.05],
             content="ReportingMark", image=None, styleClass="lettering"),
    ]
    components += [comp("RendererGroup", f"paint-{mat}", styleClass=cls, material={"materialName": f"minecar-{mat}"},
                        colorGamma=1.0) for cls, mat, _ in PAINT]
    return {
        "identifier": ident,
        "metadata": {"name": name, "description": (
            "Four-wheel wooden mine car: a plank box with iron corners and straps, an end door hung from "
            "the top rod for dumping at the tipple, 14 in plate wheels on a 39 in wheelbase. After the coal "
            "cars of American mines around 1900."), "tags": ["freight", "industrial", *tags], "credits": "dibujaron"},
        "definition": {
            "kind": "Car",
            "modelIdentifier": f"./ir-minecar-{gauge}",
            # G: a gondola (open box, emptied by tipping), not a hopper. "GMC" is our own subtype,
            # so industries ordering by "GB", "G*" or "H*" never draw these little cars; they
            # come from the placer or the equipment window only
            "carType": "GMC",
            "archetype": "Gondola",
            "visibleInPlacer": visible,
            "basePrice": 180,
            "baseRoadNumber": "100",
            "weightEmpty": int(empty),
            "truckIdentifier": f"dibujaron/ir-minecar-axle-{gauge}",
            "loadSlots": [{"maximumCapacity": capacity, "loadUnits": "Pounds", "requiredLoadIdentifier": ""}],
            # one axle each; the game raises a separation under 1 m to half the length
            "truckSeparation": WHEELBASE,
            "length": round(length, 3),
            "couplerHeight": Z_COUPLER,
            "airHosePosition": [0.25, 0.42, 0.0],
            "brakeAnimations": [],
            "styles": {**{"Renderer." + ".".join(cls.split()): {"color": hexc(MATERIALS[mat][0]),
                                                               "customize-color": label}
                          for cls, mat, label in PAINT},
                       "Decal.lettering": {"color": LETTERING, "customize-color": "Lettering"}},
            "requiresDedicatedStyles": True,
            "components": {c["name"].lower().replace(" ", "-"): c for c in components},
        },
    }


def objects():
    out = [car("sg", "dibujaron/ir-minecar", "Four-Wheel Mine Car", [], True)]
    from definitions import NARROW
    for gauge, label, tag in NARROW:
        out.append(car(gauge, f"dibujaron/ir-minecar-{gauge}", f"Four-Wheel Mine Car ({label})",
                       [f"gauge:{tag}", "family:dibujaron/ir-minecar"], False))
    ids = [o["identifier"] for o in out]
    out += [truck(g) for g in GAUGES]
    for key, sname, colour in WOODS:
        out.append({
            "identifier": style_id(key),
            "metadata": {"name": f"Mine Car {sname}", "description": "Industrial Railways mine car boards",
                         "tags": [], "credits": "dibujaron"},
            "definition": {"kind": "CarStyle", "name": sname, "carIdentifiers": ids,
                           "styles": {"Renderer.minecar.wood": {"color": colour}},
                           "components": {}, "defaultProperties": {}},
        })
    return out
