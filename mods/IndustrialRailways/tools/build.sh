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

# Unity builds into a staging folder, then the files are swapped into ModDev. A running game
# holds the old Bundle open and reads it lazily: rewriting it in place crashes the game on its
# next load ("Archive file was modified while it was opened"). Renaming an open file is allowed,
# so each old file is moved aside (the game keeps reading it) and the new one is put in its place.
# The game picks up the new build on its next launch.
STAGE="$HERE/build/stage"
OLD="$MODDEV/../.ir-old"

if [ "${1:-}" != "--no-blender" ]; then
  rm -f "$HERE"/pack/Models/*.fbx "$HERE"/pack/Models/*-clips.json
  for g in sg 3ft 2ft metre cape 800mm 2ft6in 2ft3in 600mm; do
    extra=""; [ "$g" = sg ] && extra="--stacks"     # stacks are the same for every gauge
    ( "$BLENDER" -b --factory-startup --python "$HERE/blender/export.py" -- --pack "$HERE/pack" --gauge "$g" $extra 2>&1 \
      | grep -E "^fbx|Error|Traceback" || true ) &
    ( "$BLENDER" -b --factory-startup --python "$HERE/blender/export.py" -- --pack "$HERE/pack" --gauge "$g" --arr 042 2>&1 \
      | grep -E "^fbx|Error|Traceback" || true ) &
    ( "$BLENDER" -b --factory-startup --python "$HERE/blender/export_minecar.py" -- --pack "$HERE/pack" --gauge "$g" 2>&1 \
      | grep -E "^fbx|Error|Traceback" || true ) &
  done
  wait
fi
python "$HERE/tools/make_textures.py" >/dev/null
python "$HERE/tools/definitions.py"

mkdir -p "$DEST/Models" "$DEST/Textures" "$DEST/Scripts"
# payload only; keep Unity's .meta files and generated Materials/prefabs/clips in the ADK copy
cp "$HERE"/pack/*.json "$DEST/"
rm -f "$DEST"/Scripts/*.rl; cp "$HERE"/pack/Scripts/*.rl "$DEST/Scripts/"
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
  -modDev "$(cygpath -w "$STAGE")" -logFile "$(cygpath -w "$LOG")" || true
grep -E "^(HEADLESS BUILD|material |porter |minecar |clip )|error CS|OVER BUDGET|Within Budget|not remapped|Violation|violation|Exception" "$LOG" | head -60
grep -q "HEADLESS BUILD OK" "$LOG"

# install: clear out files set aside by earlier installs (any still open are left for next time),
# move the live files aside, copy the new ones in, and drop files the new build no longer has
mkdir -p "$OLD" "$MODDEV/$DIR"
rm -rf "$OLD"/* 2>/dev/null || true
stamp=$(date +%Y%m%d-%H%M%S)
( cd "$MODDEV/$DIR" && find . -type f ) | while read -r f; do
  f=${f#./}
  if [ ! -e "$STAGE/$DIR/$f" ] || ! cmp -s "$STAGE/$DIR/$f" "$MODDEV/$DIR/$f"; then
    mkdir -p "$(dirname "$OLD/$stamp/$f")"
    mv "$MODDEV/$DIR/$f" "$OLD/$stamp/$f"
  fi
done
( cd "$STAGE/$DIR" && find . -type f ) | while read -r f; do
  f=${f#./}
  [ -e "$MODDEV/$DIR/$f" ] && continue
  mkdir -p "$(dirname "$MODDEV/$DIR/$f")"
  cp "$STAGE/$DIR/$f" "$MODDEV/$DIR/$f"
done
echo "installed to $MODDEV/$DIR (a running game keeps the old build until it restarts)"
