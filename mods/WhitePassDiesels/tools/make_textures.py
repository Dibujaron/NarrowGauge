"""Small utility textures for the car materials (white albedo, flat normal, mask maps).

The car shader reads _MetallicGlossMap as a mask: R metallic, G ambient occlusion,
A smoothness (times _Smoothness). G must be white or the part gets no ambient light."""
import os, sys
from PIL import Image
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack", "Textures")
Image.new("RGBA", (8, 8), (255, 255, 255, 255)).save(os.path.join(out, "white.png"))
Image.new("RGBA", (8, 8), (128, 128, 255, 255)).save(os.path.join(out, "flat_normal.png"))
Image.new("RGBA", (8, 8), (0, 255, 0, 255)).save(os.path.join(out, "mgs_dielectric.png"))
Image.new("RGBA", (8, 8), (255, 255, 0, 255)).save(os.path.join(out, "mgs_metal.png"))
print("ok")
