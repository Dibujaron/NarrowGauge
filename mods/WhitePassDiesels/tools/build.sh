#!/usr/bin/env bash
# Build the White Pass Diesels pack headless: export from Blender, write definitions,
# copy pack/ into the ADK, run Unity, install to ModDev.
# Usage: tools/build.sh [--no-blender]
#        tools/build.sh --install   (install the last staged build only, once the game is closed)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ADK="${ADK:-/c/Users/dibuj/dev/railroader-adk}"
UNITY="${UNITY:-/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe}"
BLENDER="${BLENDER:-/c/Users/dibuj/tools/blender-4.2/blender.exe}"
COPIES="$HERE/../Hostler/tools/copies.py"   # the test copy's home; the player's own gets a build with: copies.py promote WhitePassDiesels
MODDEV="${MODDEV:-$(python "$COPIES" moddev | tr -d '\r')}"
DIR=WhitePassDiesels
DEST="$ADK/Assets/AssetPacks/$DIR"

# Unity builds into a staging folder, then the files are copied into ModDev. A running game holds
# the old Bundle open and reads it lazily: changing it crashes the game on its next load, even with
# the old file moved aside. While Railroader.exe runs the build stays staged.
STAGE="$HERE/build/stage"

if [ "${1:-}" != "--install" ]; then
if [ "${1:-}" != "--no-blender" ]; then
  # one Blender per model, side by side
  for s in shovelnose truck dl535e alco_truck; do
    ( "$BLENDER" -b --factory-startup --python "$HERE/blender/$s.py" -- --export "$HERE/pack" 2>&1 \
      | grep -E "^(paintmap|fbx|baked|cab )|Error|Traceback" || true ) &
  done
  wait
fi
python "$HERE/tools/make_textures.py" >/dev/null
python "$HERE/tools/definitions.py"

mkdir -p "$STAGE" "$DEST/Models" "$DEST/Textures" "$DEST/PaintMaps" "$DEST/Scripts"
# payload only; keep Unity's .meta files and generated Materials/prefabs in the ADK copy
cp "$HERE"/pack/*.json "$DEST/"
# models dropped from pack/ go from the ADK copy too, with their prefabs (or they still ship)
for f in "$DEST"/Models/*.fbx; do
  [ -e "$f" ] || continue; n=$(basename "$f" .fbx)
  [ -e "$HERE/pack/Models/$n.fbx" ] || rm -f "$f" "$f.meta" "$DEST/$n.prefab" "$DEST/$n.prefab.meta"
done
cp "$HERE"/pack/Models/*.fbx "$HERE"/pack/Models/*-clips.txt "$DEST/Models/"
cp "$HERE"/pack/Scripts/*.rl "$DEST/Scripts/"
for f in "$DEST"/Textures/*.png; do [ -e "$f" ] || continue; [ -e "$HERE/pack/Textures/$(basename "$f")" ] || rm -f "$f" "$f.meta"; done
cp "$HERE"/pack/Textures/*.png "$HERE"/pack/Textures/materials.txt "$DEST/Textures/"
for f in "$DEST"/PaintMaps/*.png "$DEST"/Textures/*paintmap*.png; do [ -e "$f" ] || continue; [ -e "$HERE/pack/PaintMaps/$(basename "$f")" ] || rm -f "$f" "$f.meta"; done
cp "$HERE"/pack/PaintMaps/*.png "$DEST/PaintMaps/"
cp "$HERE/tools/LocoHeadlessBuild.cs" "$ADK/Assets/Scripts/AssetPack/Editor/LocoHeadlessBuild.cs"
LOG="$HERE/build/unity.log"; mkdir -p "$HERE/build"
"$UNITY" -batchmode -quit -nographics -projectPath "$(cygpath -w "$ADK")" \
  -executeMethod AssetPack.Editor.LocoHeadlessBuild.Run -packDir "$DIR" \
  -modDev "$(cygpath -w "$STAGE")" -logFile "$(cygpath -w "$LOG")" || true
grep -E "^(HEADLESS BUILD|prefab |material |cab )|error CS|OVER BUDGET|Within Budget|not remapped|Violation|violation" "$LOG" | head -60
grep -q "HEADLESS BUILD OK" "$LOG"
# wear maps for the mod Years of Service (optional for players); skipped if its Modder Kit is not installed
python "$HERE/../../tools/years-of-service/wear.py" "$DIR" "$STAGE/$DIR"
fi

[ -e "$STAGE/$DIR/Bundle" ] || { echo "nothing staged in $STAGE/$DIR"; exit 1; }
USING=$(python "$COPIES" using "$MODDEV" | tr -d '\r') || USING="unknown copy"
if [ "$USING" != closed ]; then
  echo "NOT INSTALLED: Railroader is running, $USING (installing now would crash it). Close that one, then: tools/build.sh --install"
  exit 0
fi
# mirror the staged pack into ModDev/WhitePassDiesels (a plain build output folder)
mkdir -p "$MODDEV/$DIR"
( cd "$MODDEV/$DIR" && find . -type f ) | while read -r f; do
  [ -e "$STAGE/$DIR/$f" ] || rm -f "$MODDEV/$DIR/$f"
done
cp -r "$STAGE/$DIR/." "$MODDEV/$DIR/"
echo "installed to $MODDEV/$DIR"
