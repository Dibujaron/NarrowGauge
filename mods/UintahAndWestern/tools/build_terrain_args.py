"""The land-cover passes' arguments, shared by tools/build_terrain.py (whole map) and tools/build_terrain_tiles.py (some
tiles), so the two always build alike."""
# greener than bare high desert: the creeks run bank-full after a strong rain, and the land blushes green with them
# (author, 2026-12-10). Montane forest kept above 2,250 m (2026-12-14: the logging districts, lore/logging/README.md).
DESERTIFY = ['--riparian', '4', '--keep-grass', '0.35', '--keep-shrub', '0.5', '--dirt', '0.3', '--upland', '2250']
GREEN = ['--grass', '0.5', '--hollow', '1.0']
