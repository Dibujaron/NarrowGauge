#!/usr/bin/env bash
# Build the White Pass Diesels pack headless: export from Blender, write definitions,
# copy pack/ into the ADK, run Unity, install to ModDev.
# Usage: tools/build.sh [--no-blender]
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ADK="${ADK:-/c/Users/dibuj/dev/railroader-adk}"
UNITY="${UNITY:-/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe}"
BLENDER="${BLENDER:-/c/Users/dibuj/tools/blender-4.2/blender.exe}"
MODDEV="${MODDEV:-$USERPROFILE/Documents/Railroader/ModDev}"
DIR=WhitePassDiesels
DEST="$ADK/Assets/AssetPacks/$DIR"

if [ "${1:-}" != "--no-blender" ]; then
  "$BLENDER" -b --factory-startup --python "$HERE/blender/shovelnose.py" -- --export "$HERE/pack" 2>&1 \
    | grep -E "^(paintmap|fbx|baked)|Error|Traceback" || true
  "$BLENDER" -b --factory-startup --python "$HERE/blender/truck.py" -- --export "$HERE/pack" 2>&1 \
    | grep -E "^fbx|Error|Traceback" || true
  "$BLENDER" -b --factory-startup --python "$HERE/blender/dl535e.py" -- --export "$HERE/pack" 2>&1 \
    | grep -E "^(paintmap|fbx|baked)|Error|Traceback" || true
  "$BLENDER" -b --factory-startup --python "$HERE/blender/alco_truck.py" -- --export "$HERE/pack" 2>&1 \
    | grep -E "^fbx|Error|Traceback" || true
fi
python "$HERE/tools/make_textures.py" >/dev/null
python "$HERE/tools/definitions.py"

mkdir -p "$DEST/Models" "$DEST/Textures" "$DEST/PaintMaps" "$DEST/Scripts"
# payload only; keep Unity's .meta files and generated Materials/prefabs in the ADK copy
cp "$HERE"/pack/*.json "$DEST/"
# models dropped from pack/ go from the ADK copy too, with their prefabs (or they still ship)
for f in "$DEST"/Models/*.fbx; do
  [ -e "$f" ] || continue; n=$(basename "$f" .fbx)
  [ -e "$HERE/pack/Models/$n.fbx" ] || rm -f "$f" "$f.meta" "$DEST/$n.prefab" "$DEST/$n.prefab.meta"
done
cp "$HERE"/pack/Models/*.fbx "$DEST/Models/"
cp "$HERE"/pack/Scripts/*.rl "$DEST/Scripts/"
for f in "$DEST"/Textures/*.png; do [ -e "$f" ] || continue; [ -e "$HERE/pack/Textures/$(basename "$f")" ] || rm -f "$f" "$f.meta"; done
cp "$HERE"/pack/Textures/*.png "$HERE"/pack/Textures/materials.txt "$DEST/Textures/"
for f in "$DEST"/PaintMaps/*.png "$DEST"/Textures/*paintmap*.png; do [ -e "$f" ] || continue; [ -e "$HERE/pack/PaintMaps/$(basename "$f")" ] || rm -f "$f" "$f.meta"; done
cp "$HERE"/pack/PaintMaps/*.png "$DEST/PaintMaps/"
cp "$HERE/tools/LocoHeadlessBuild.cs" "$ADK/Assets/Scripts/AssetPack/Editor/LocoHeadlessBuild.cs"
LOG="$HERE/build/unity.log"; mkdir -p "$HERE/build"
"$UNITY" -batchmode -quit -nographics -projectPath "$(cygpath -w "$ADK")" \
  -executeMethod AssetPack.Editor.LocoHeadlessBuild.Run -packDir "$DIR" \
  -modDev "$(cygpath -w "$MODDEV")" -logFile "$(cygpath -w "$LOG")" || true
grep -E "^(HEADLESS BUILD|prefab |material )|error CS|OVER BUDGET|Within Budget|not remapped|Violation|violation" "$LOG" | head -40
grep -q "HEADLESS BUILD OK" "$LOG"
# wear maps for the mod Years of Service (optional for players); skipped if its Modder Kit is not installed
python "$HERE/../../tools/years-of-service/wear.py" "$DIR" "$MODDEV/$DIR"
