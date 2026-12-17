"""The land-cover passes' arguments, shared by tools/build_terrain.py (whole map) and tools/build_terrain_tiles.py (some
tiles), so the two always build alike."""
# greener than bare high desert: the creeks run bank-full after a strong rain, and the land blushes green with them
# (author, 2026-12-10). Montane forest kept above 2,250 m (2026-12-14: the logging districts, lore/logging/README.md).
# The Hanna district's woods stand lower (punchlist 73, author 2026-12-17: "bring the forest lower here"): the fetched
# cover has pinyon-pine woods on its slopes from 2,050 m (34-56% Trees at 2,050-2,200 m), kept from 2,040 m in its box.
DESERTIFY = ['--riparian', '4', '--keep-grass', '0.35', '--keep-shrub', '0.5', '--dirt', '0.3', '--upland', '2250',
             '--upland-box', '-61500,18000,-54500,27000,2040']
GREEN = ['--grass', '0.5', '--hollow', '1.0']
