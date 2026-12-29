"""Recolour source textures and pack them for the game's Standard Environment Metallic shader.

1. For each tinted material, writes textures/<diff_name>_diff.png (used by the
   Blender previews too): the source diffuse's luminance, normalised, times the
   tint, with `chroma` of the source colour mixed back in.
2. Writes into pack/Textures/ (textures shared between materials):
     <name>_albedo.png  base colour (sRGB)
     <name>_normal.png  tangent-space normal, OpenGL / Y+ (Poly Haven nor_gl)
     <name>_mgs.png     R = metallic, G = AO, B = 0, A = smoothness (1 - roughness)
     materials.txt      "<material> <albedo|SHARED:path> <normal> <mgs> <wear> <tint strength> <tint colour>" per
                        line, read by HeadlessBuild.cs: one line for each material the models in pack/Models use,
                        so run this after the models are built. "<material>_g<level>" is its grimy copy (grime.py)
Textured materials are resized to SIZE; flat ones are 32 px swatches.

Run: python tools/pack_textures.py [--size 1024]
"""
import argparse
import os
import re
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
from materials import MATERIALS, diff_name  # noqa: E402
from grime import LEVELS  # noqa: E402

SRC = os.path.join(ROOT, "textures")
OUT = os.path.join(ROOT, "pack", "Textures")


def load(prefix, suffix, size, mode):
    im = Image.open(os.path.join(SRC, f"{prefix}_{suffix}.png")).convert(mode)
    return im.resize((size, size), Image.LANCZOS) if size else im


def lin_to_srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def recolour(spec):
    """Write the tinted diffuse into textures/ (cached by name)."""
    name = diff_name(spec)
    path = os.path.join(SRC, f"{name}_diff.png")
    if spec.get("tint") is None or os.path.exists(path):
        return name
    im = np.asarray(load(spec["src"], "diff", None, "RGB"), float) / 255
    lum = im @ np.array([0.299, 0.587, 0.114])
    rel = (lum / max(lum.mean(), 1e-3))[..., None]  # value variation around 1
    rel = 1 + (rel - 1) * 0.8  # soften it a little
    tinted = rel * np.array(spec["tint"])
    ch = spec.get("chroma", 0.0)
    src_scaled = im * (np.array(spec["tint"]).mean() / max(im.mean(), 1e-3))
    out = np.clip((1 - ch) * tinted + ch * src_scaled, 0, 1)
    Image.fromarray((out * 255).round().astype(np.uint8)).save(path)
    print(f"  recoloured {name}: mean {out.mean(axis=(0, 1)).round(2)}")
    return name


def write_mgs(key, metal, ao, rough):
    s = ao.shape[0]
    mgs = np.zeros((s, s, 4))
    mgs[..., 0] = metal
    mgs[..., 1] = ao
    mgs[..., 3] = 1 - rough
    Image.fromarray((mgs * 255).round().astype(np.uint8), "RGBA").save(os.path.join(OUT, f"{key}_mgs.png"))


def used():
    """The material names in the exported models (binary FBX: b"<name>\\0\\1Material")."""
    names = set()
    for f in os.listdir(os.path.join(ROOT, "pack", "Models")):
        if f.endswith(".fbx"):
            with open(os.path.join(ROOT, "pack", "Models", f), "rb") as h:
                names |= {n.decode() for n in re.findall(rb"([a-z][a-z0-9_]*)\x00\x01Material", h.read())}
    return names


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--size", type=int, default=1024)
    a = p.parse_args()
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".png") or f == "materials.txt":
            os.remove(os.path.join(OUT, f))
    lines, done, names = [], set(), used()
    assert names, "no materials found in pack/Models"
    for name, spec in MATERIALS.items():
        wear = spec.get("wear", 0.0)
        if spec.get("shared"):
            lines.append(f"{name} SHARED:{spec['shared'].replace(' ', '%20')} - - 0 0 000000")
            print(f"{name}: shared {spec['shared']}")
            continue
        if spec.get("src"):
            s = spec.get("size", a.size)
            alb = recolour(spec)
            nor = spec["src"]
            mgs_key = f'{spec["src"]}_m{int(spec.get("metal", 0) * 100)}'
            if ("a", alb) not in done:
                load(alb, "diff", s, "RGB").save(os.path.join(OUT, f"{alb}_albedo.png"))
            if ("n", nor) not in done:
                load(nor, "nor", s, "RGB").save(os.path.join(OUT, f"{nor}_normal.png"))
            if ("m", mgs_key) not in done:
                rough = np.asarray(load(nor, "rough", s, "L"), float) / 255
                ao = np.asarray(load(nor, "ao", s, "L"), float) / 255
                write_mgs(mgs_key, spec.get("metal", 0.0), ao, rough)
        else:
            s = 32
            alb = nor = mgs_key = f"flat_{name}"
            rgb = (lin_to_srgb(spec["colour"]) * 255).astype(np.uint8)
            Image.new("RGB", (s, s), tuple(int(v) for v in rgb)).save(os.path.join(OUT, f"{alb}_albedo.png"))
            Image.new("RGB", (s, s), (128, 128, 255)).save(os.path.join(OUT, f"{nor}_normal.png"))
            write_mgs(mgs_key, spec.get("metal", 0.0), np.ones((s, s)), np.full((s, s), spec["rough"]))
        done |= {("a", alb), ("n", nor), ("m", mgs_key)}
        if name in names:
            lines.append(f"{name} {alb}_albedo {nor}_normal {mgs_key}_mgs {wear} 0 000000")
        for lv, g in LEVELS.items():
            if f"{name}_g{lv}" in names:
                hexed = "".join(f"{round(c * 255):02x}" for c in g["colour"])
                lines.append(f"{name}_g{lv} {alb}_albedo {nor}_normal {mgs_key}_mgs {min(1.0, wear + g['wear']):.2f} {g['tint']} {hexed}")
        print(f"{name}: {alb} / {nor} / {mgs_key} wear {wear}")
    lost = names - {x.split()[0] for x in lines}
    if lost:
        sys.exit(f"materials in the models but not in materials.py: {sorted(lost)}")
    with open(os.path.join(OUT, "materials.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


main()
