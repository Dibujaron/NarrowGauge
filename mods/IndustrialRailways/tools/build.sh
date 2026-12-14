#!/usr/bin/env bash
# Build the Industrial Railways pack headless: export from Blender, write definitions,
# copy pack/ into the ADK, run Unity, install to ModDev/IndustrialRailways.
# Usage: tools/build.sh [--no-blender]
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ADK="${ADK:-/c/Users/dibuj/dev/railroader-adk}"
UNITY="${UNITY:-/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe}"
BLENDER="${BLENDER:-/c/Users/dibuj/tools/blender-4.2/blender.exe}"
MODDEV="${MODDEV:-$USERPROFILE/Documents/Railroader/ModDev}"
DIR=IndustrialRailways
DEST="$ADK/Assets/AssetPacks/$DIR"

# the game keeps ModDev bundles open: rewriting one under a running game crashes it on next load
if tasklist //FI "IMAGENAME eq Railroader.exe" 2>/dev/null | grep -qi railroader.exe; then
  echo "Railroader is running: close it before building (the install would crash it)." >&2
  exit 1
fi

if [ "${1:-}" != "--no-blender" ]; then
  for g in sg 3ft 2ft metre cape; do
    ( "$BLENDER" -b --factory-startup --python "$HERE/blender/export.py" -- --pack "$HERE/pack" --gauge "$g" 2>&1 \
      | grep -E "^fbx|Error|Traceback" || true ) &
  done
  wait
fi
python "$HERE/tools/make_textures.py" >/dev/null
python "$HERE/tools/definitions.py"

mkdir -p "$DEST/Models" "$DEST/Textures"
# payload only; keep Unity's .meta files and generated Materials/prefabs/clips in the ADK copy
cp "$HERE"/pack/*.json "$DEST/"
for f in "$DEST"/Models/*.fbx; do
  [ -e "$f" ] || continue; n=$(basename "$f" .fbx)
  [ -e "$HERE/pack/Models/$n.fbx" ] || rm -f "$f" "$f.meta" "$DEST/Models/$n-clips.json"* "$DEST/$n.prefab" "$DEST/$n.prefab.meta"
done
cp "$HERE"/pack/Models/*.fbx "$HERE"/pack/Models/*-clips.json "$DEST/Models/"
for f in "$DEST"/Textures/*.png; do [ -e "$f" ] || continue; [ -e "$HERE/pack/Textures/$(basename "$f")" ] || rm -f "$f" "$f.meta"; done
cp "$HERE"/pack/Textures/*.png "$HERE"/pack/Textures/materials.txt "$DEST/Textures/"
cp "$HERE/tools/IndustrialHeadlessBuild.cs" "$ADK/Assets/Scripts/AssetPack/Editor/IndustrialHeadlessBuild.cs"
LOG="$HERE/build/unity.log"; mkdir -p "$HERE/build"
"$UNITY" -batchmode -quit -nographics -projectPath "$(cygpath -w "$ADK")" \
  -executeMethod AssetPack.Editor.IndustrialHeadlessBuild.Run -packDir "$DIR" \
  -modDev "$(cygpath -w "$MODDEV")" -logFile "$(cygpath -w "$LOG")" || true
grep -E "^(HEADLESS BUILD|prefab |material |porter |clip )|error CS|OVER BUDGET|Within Budget|not remapped|Violation|violation|Exception" "$LOG" | head -60
grep -q "HEADLESS BUILD OK" "$LOG"
