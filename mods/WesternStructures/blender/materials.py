"""Material table shared by the Blender scripts, the texture packer and the Unity build.

name -> dict:
  src:    Poly Haven texture set in textures/ (diff, nor, rough, ao)
  tint:   sRGB target colour; the diffuse is recoloured to it (keeps grain
          and value variation, swaps the hue). None = keep the source colour
  chroma: how much of the source's own colour survives the tint (0..1)
  tile:   metres covered by one texture repeat (UVs are world metres / tile)
  metal:  metallic value
  wear:   the game shader's Wear (0..1): brown grime in occluded areas
  rough / colour: for flat materials (no src), linear RGB
  size:   texture size in the pack (default --size)
  shared: use a material from the game's shared pack instead (by name)
"""
MATERIALS = {
    # unpainted board-and-batten, sun-bleached
    "siding": dict(src="weathered_planks", tint=(0.66, 0.60, 0.52), chroma=0.25, tile=3.2, metal=0.0, wear=0.2),
    # oxide-red paint: corner boards, fascia, barge boards, doors
    "trim": dict(src="distressed_painted_planks", tint=(0.44, 0.16, 0.11), chroma=0.0, tile=1.6, metal=0.0, wear=0.15, size=512),
    "door": dict(src="distressed_painted_planks", tint=(0.44, 0.16, 0.11), chroma=0.0, tile=2.4, metal=0.0, wear=0.25, size=512),
    # cream paint: window casings, sash, muntins
    "sash": dict(src="distressed_painted_planks", tint=(0.86, 0.81, 0.69), chroma=0.0, tile=1.6, metal=0.0, wear=0.1, size=512),
    "roof": dict(src="worn_corrugated_iron", tint=None, tile=1.8, metal=0.6, wear=0.15),
    "glass": dict(shared="Window/Railroader Window Glass (Shared)", colour=(0.03, 0.035, 0.04), rough=0.05, metal=0.0),
    "stone": dict(colour=(0.42, 0.37, 0.31), rough=0.9, metal=0.0, wear=0.3),
    # --- depot (painted Victorian frame) ---
    # buff lap siding above the belt course
    "clapboard": dict(src="weathered_plank_siding", tint=(0.80, 0.69, 0.48), chroma=0.0, tile=1.6, metal=0.0, wear=0.1),
    # brown vertical-board wainscot below it, and the gable shingle bands
    "wainscot": dict(src="distressed_painted_planks", tint=(0.40, 0.25, 0.15), chroma=0.0, tile=1.6, metal=0.0, wear=0.15, size=512),
    # wood shingles (slate texture, greyed brown)
    "shingle": dict(src="roof_slates_03c", tint=(0.34, 0.29, 0.25), chroma=0.15, tile=2.6, metal=0.0, wear=0.15),
    # --- platforms ---
    # grey, foot-worn planks, and darker heavy timbers for the edges
    "deck": dict(src="weathered_planks", tint=(0.55, 0.52, 0.47), chroma=0.2, tile=3.2, metal=0.0, wear=0.25),
    "timber": dict(src="weathered_planks", tint=(0.36, 0.31, 0.26), chroma=0.2, tile=2.4, metal=0.0, wear=0.3, size=512),
    "brick": dict(src="red_brick", tint=None, tile=1.5, metal=0.0, wear=0.3, size=512),
    "iron": dict(colour=(0.018, 0.017, 0.016), rough=0.55, metal=0.7, wear=0.0),
    # --- smelter: common brick weathered by smelter smoke, soot-blackened toward the stack top ---
    "stack_brick": dict(src="red_brick", tint=(0.50, 0.33, 0.25), chroma=0.5, tile=1.5, metal=0.0, wear=0.35, size=512),
    "soot": dict(src="red_brick", tint=(0.17, 0.14, 0.13), chroma=0.25, tile=1.5, metal=0.0, wear=0.5, size=512),
    "flue_stone": dict(colour=(0.36, 0.33, 0.30), rough=0.9, metal=0.0, wear=0.4),
    # smelter works: small-pane industrial windows read as dark panels; rusty corrugated iron walls
    "window_dark": dict(colour=(0.025, 0.027, 0.03), rough=0.25, metal=0.2, wear=0.0),
    # smelter yard: dark glassy slag, the cinder bed of the slag line, slag pots, copper pigs
    # tipped slag: dark clinker (Poly Haven gravel_stones, near-black with a little rust), dull; the trodden top: finer,
    # browner cinders (rock_ground). Textured, not flat (author, 2026-12-14: the bank was "quite textureless")
    "slag": dict(src="gravel_stones", tint=(0.25, 0.22, 0.20), chroma=0.4, tile=2.5, metal=0.0, wear=0.1),   # near-black read as a flat mass in game (2026-12-14)
    "slag_crust": dict(src="rock_ground", tint=(0.31, 0.27, 0.23), chroma=0.4, tile=4.0, metal=0.0, wear=0.15),
    "cinders": dict(colour=(0.06, 0.055, 0.05), rough=0.95, metal=0.0, wear=0.0),
    "pot_iron": dict(colour=(0.07, 0.045, 0.035), rough=0.7, metal=0.5, wear=0.2),
    "copper": dict(colour=(0.45, 0.17, 0.08), rough=0.45, metal=0.85, wear=0.1),
    # logging camps: pine logs with the bark on, and sawn end grain
    "bark": dict(src="pine_bark", tint=None, tile=1.6, metal=0.0, wear=0.2, size=1024),
    "endgrain": dict(colour=(0.50, 0.36, 0.20), rough=0.85, metal=0.0, wear=0.2),
    # fresh-sawn pine boards in the lumber shed and on the mill's chain: pale, not the posts' weathered brown
    "lumber": dict(src="weathered_planks", tint=(0.74, 0.60, 0.40), chroma=0.15, tile=2.4, metal=0.0, wear=0.05, size=512),
    "rust_iron": dict(src="worn_corrugated_iron", tint=(0.42, 0.30, 0.24), chroma=0.4, tile=1.8, metal=0.4, wear=0.3),
    # gilsonite mine: pale Uinta country rock on the dumps, the black glassy ore itself, burlap ore sacks
    "waste": dict(src="rock_ground", tint=(0.62, 0.56, 0.48), chroma=0.35, tile=4.0, metal=0.0, wear=0.1),
    "gilsonite": dict(colour=(0.014, 0.013, 0.012), rough=0.2, metal=0.1, wear=0.0),
    # Moon Lake dam: placed-stone riprap, old board-formed concrete, the crest road's gravel
    "riprap": dict(src="gravel_stones", tint=(0.60, 0.56, 0.50), chroma=0.4, tile=7.0, metal=0.0, wear=0.1),
    "concrete": dict(src="rock_ground", tint=(0.72, 0.70, 0.66), chroma=0.1, tile=2.5, metal=0.0, wear=0.2),
    "gravel": dict(src="rock_ground", tint=(0.55, 0.51, 0.46), chroma=0.3, tile=3.0, metal=0.0, wear=0.1),
    # Wellington docks: freight crates, barrels, pen bedding
    "crate": dict(src="weathered_planks", tint=(0.66, 0.60, 0.52), chroma=0.25, tile=3.2, metal=0.0, wear=0.2),
    "barrel": dict(colour=(0.16, 0.09, 0.05), rough=0.8, metal=0.0, wear=0.2),
    "straw": dict(src="rock_ground", tint=(0.62, 0.52, 0.36), chroma=0.5, tile=3.0, metal=0.0, wear=0.1),
    # oil bulk plants: aluminium-painted steel tanks
    "tank": dict(colour=(0.50, 0.50, 0.48), rough=0.45, metal=0.5, wear=0.25),
    "burlap": dict(colour=(0.20, 0.145, 0.085), rough=0.95, metal=0.0, wear=0.15),
    # Wellington coal transload: spilled and stocked coal; the oil transfer's stained ground; hay for the stock pens
    "coal": dict(colour=(0.02, 0.02, 0.021), rough=0.85, metal=0.0, wear=0.0),
    "oil_stain": dict(colour=(0.035, 0.03, 0.025), rough=0.35, metal=0.0, wear=0.0),
    "hay": dict(colour=(0.42, 0.33, 0.15), rough=0.95, metal=0.0, wear=0.1),
    # vehicles (vehicles.py): wagon boxes in the makers' green and running gear red, enamel black, tyres, canvas, leather
    "wagon_box": dict(src="distressed_painted_planks", tint=(0.20, 0.30, 0.18), chroma=0.0, tile=1.6, metal=0.0, wear=0.3, size=512),
    "wagon_gear": dict(src="distressed_painted_planks", tint=(0.48, 0.14, 0.09), chroma=0.0, tile=1.6, metal=0.0, wear=0.35, size=512),
    "enamel": dict(colour=(0.012, 0.012, 0.013), rough=0.25, metal=0.3, wear=0.15),
    "tyre": dict(colour=(0.03, 0.03, 0.03), rough=0.9, metal=0.0, wear=0.0),
    "canvas": dict(colour=(0.40, 0.36, 0.28), rough=0.95, metal=0.0, wear=0.3),
    "fabric": dict(colour=(0.02, 0.02, 0.022), rough=0.8, metal=0.0, wear=0.1),
    "hay_load": dict(colour=(0.24, 0.19, 0.07), rough=0.95, metal=0.0, wear=0.1),
    "leather": dict(colour=(0.05, 0.03, 0.02), rough=0.6, metal=0.0, wear=0.1),
    # telegraph line (telegraph.py): a weathered cedar pole, the arm, green glass insulators, the wire
    "pole": dict(src="weathered_planks", tint=(0.42, 0.37, 0.31), chroma=0.2, tile=2.0, metal=0.0, wear=0.3, size=512),
    "crossarm": dict(src="weathered_planks", tint=(0.36, 0.31, 0.26), chroma=0.2, tile=2.0, metal=0.0, wear=0.3, size=512),
    "insulator": dict(colour=(0.10, 0.28, 0.22), rough=0.1, metal=0.0, wear=0.0),
    "wire": dict(colour=(0.05, 0.05, 0.05), rough=0.5, metal=0.6, wear=0.0),
    # Fremont rock art (fremont.py): desert varnish on the face, the paler pecked rock, plain sandstone, granary mud
    "varnish": dict(src="rock_ground", tint=(0.20, 0.13, 0.09), chroma=0.3, tile=3.0, metal=0.0, wear=0.1),
    "pecked": dict(src="rock_ground", tint=(0.62, 0.48, 0.34), chroma=0.3, tile=3.0, metal=0.0, wear=0.0),
    "sandstone": dict(src="rock_ground", tint=(0.55, 0.40, 0.28), chroma=0.3, tile=4.0, metal=0.0, wear=0.1),
    "adobe": dict(src="rock_ground", tint=(0.50, 0.38, 0.27), chroma=0.2, tile=2.0, metal=0.0, wear=0.1),
    "brass": dict(colour=(0.55, 0.40, 0.12), rough=0.35, metal=0.9, wear=0.2),
    # false-front stores (falsefront.py): white lap siding, dark green trim (the wagon box's paint, so one texture)
    "ff_white": dict(src="weathered_plank_siding", tint=(0.84, 0.82, 0.76), chroma=0.0, tile=1.6, metal=0.0, wear=0.12),
    "ff_green": dict(src="distressed_painted_planks", tint=(0.20, 0.30, 0.18), chroma=0.0, tile=1.6, metal=0.0, wear=0.2, size=512),
    # sign paint (signs.py), dulled by the weather: white lead, lampblack, the ochre that passed for gold
    "paint_white": dict(colour=(0.60, 0.57, 0.49), rough=0.8, metal=0.0, wear=0.1),
    "paint_black": dict(colour=(0.022, 0.021, 0.020), rough=0.75, metal=0.0, wear=0.1),
    "paint_gold": dict(colour=(0.52, 0.32, 0.07), rough=0.7, metal=0.0, wear=0.1),
    # the buildings that replaced the RTM pack's (outbuildings.py, houses.py, linedepot.py, townbuildings.py,
    # brickblock.py): barn red boards, unpainted grey and oxide-red lap siding, hewn ties, buff and painted brick
    "barn_red": dict(src="weathered_planks", tint=(0.42, 0.18, 0.13), chroma=0.1, tile=3.2, metal=0.0, wear=0.2),
    "lap_grey": dict(src="weathered_plank_siding", tint=(0.60, 0.56, 0.50), chroma=0.1, tile=1.6, metal=0.0, wear=0.2),
    "lap_red": dict(src="weathered_plank_siding", tint=(0.46, 0.19, 0.14), chroma=0.0, tile=1.6, metal=0.0, wear=0.15),
    "tie": dict(src="weathered_planks", tint=(0.52, 0.42, 0.30), chroma=0.2, tile=2.4, metal=0.0, wear=0.2, size=512),
    "brick_buff": dict(src="red_brick", tint=(0.66, 0.54, 0.38), chroma=0.3, tile=1.5, metal=0.0, wear=0.2, size=512),
    "brick_white": dict(src="red_brick", tint=(0.78, 0.76, 0.70), chroma=0.05, tile=1.5, metal=0.0, wear=0.2, size=512),
}


def diff_name(spec):
    """Name of the (possibly recoloured) diffuse texture in textures/."""
    if spec.get("tint") is None:
        return spec["src"]
    r, g, b = (int(round(c * 100)) for c in spec["tint"])
    return f'{spec["src"]}_t{r}-{g}-{b}c{int(spec.get("chroma", 0) * 100)}'
