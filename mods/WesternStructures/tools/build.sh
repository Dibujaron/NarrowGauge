#!/usr/bin/env bash
# Build the Western Structures pack headless: copy pack/ into the ADK, run Unity, install to ModDev.
# Usage: tools/build.sh   (after blender/*.py exports and tools/pack_textures.py)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ADK="${ADK:-/c/Users/dibuj/dev/railroader-adk}"
UNITY="${UNITY:-/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe}"
MODDEV="${MODDEV:-$USERPROFILE/Documents/Railroader/ModDev}"
DIR=WesternStructures
DEST="$ADK/Assets/AssetPacks/$DIR"
mkdir -p "$DEST"
# payload only; keep Unity's .meta files and generated Materials/prefabs in the ADK copy
cp "$HERE"/pack/*.json "$DEST/"
mkdir -p "$DEST/Models" "$DEST/Textures"
cp "$HERE"/pack/Models/*.fbx "$DEST/Models/"
# textures: mirror (drop stale ones, keep .meta of survivors)
for f in "$DEST"/Textures/*.png; do [ -e "$f" ] || continue; [ -e "$HERE/pack/Textures/$(basename "$f")" ] || rm -f "$f" "$f.meta"; done
cp "$HERE"/pack/Textures/*.png "$HERE"/pack/Textures/materials.txt "$DEST/Textures/"
cp "$HERE/tools/HeadlessBuild.cs" "$ADK/Assets/Scripts/AssetPack/Editor/HeadlessBuild.cs"
LOG="$HERE/build/unity.log"; mkdir -p "$HERE/build"
"$UNITY" -batchmode -quit -nographics -projectPath "$(cygpath -w "$ADK")" \
  -executeMethod AssetPack.Editor.HeadlessBuild.Run -packDir "$DIR" \
  -modDev "$(cygpath -w "$MODDEV")" -logFile "$(cygpath -w "$LOG")" || true
grep -E "^(HEADLESS BUILD|prefab |material )|error CS|OVER BUDGET|Within Budget|  Prop  " "$LOG" | head -40
grep -q "HEADLESS BUILD OK" "$LOG"
