#!/usr/bin/env bash
# Build the Western Structures pack headless: copy pack/ into the ADK, run Unity, install to ModDev.
# Usage: tools/build.sh   (after blender/*.py exports and tools/pack_textures.py)
#        tools/build.sh --stage     (build and stage only, never install)
#        tools/build.sh --install   (install the last staged build only, once the game is closed)
set -euo pipefail
INSTALL_ONLY=0; [ "${1:-}" = "--install" ] && INSTALL_ONLY=1
STAGE_ONLY=0; [ "${1:-}" = "--stage" ] && STAGE_ONLY=1
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ADK="${ADK:-/c/Users/dibuj/dev/railroader-adk}"
UNITY="${UNITY:-/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe}"
COPIES="$HERE/../Hostler/tools/copies.py"   # the test copy's home; the player's own gets a build with: copies.py promote WesternStructures
MODDEV="${MODDEV:-$(python "$COPIES" moddev | tr -d '\r')}"
DIR=WesternStructures
DEST="$ADK/Assets/AssetPacks/$DIR"
# Unity builds into a staging folder, then the files are swapped into ModDev. A running game must not see the swap:
# moving the open Bundle aside is not enough. Unity notices the file at the path changed and the next asset load
# crashes ("Archive file was modified while it was opened", then "Size overflow in allocator": the crash of
# 2026-12-15 22:16, a game started 21:50, the oil plant build installed 22:03, a U&W game loaded 22:13). So while
# Railroader.exe runs, the build stays staged and is installed by tools/build.sh --install after the game closes.
STAGE="$HERE/build/stage"
OLD="$MODDEV/../.ws-old"
if [ $INSTALL_ONLY = 0 ]; then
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
  -modDev "$(cygpath -w "$STAGE")" -logFile "$(cygpath -w "$LOG")" || true
grep -E "^(HEADLESS BUILD|prefab |material )|error CS|OVER BUDGET|Within Budget|  Prop  " "$LOG" | head -80
grep -q "HEADLESS BUILD OK" "$LOG"
fi

[ -e "$STAGE/$DIR/Bundle" ] || { echo "nothing staged in $STAGE/$DIR"; exit 1; }
if [ $STAGE_ONLY = 1 ]; then echo "staged in $STAGE/$DIR, not installed; to install: tools/build.sh --install"; exit 0; fi
USING=$(python "$COPIES" using "$MODDEV" | tr -d '\r') || USING="unknown copy"
if [ "$USING" != closed ]; then
  echo "NOT INSTALLED: Railroader is running, $USING (installing now would crash it). Close that one, then: tools/build.sh --install"
  exit 0
fi

# install: clear out files set aside earlier (any still open stay for next time), move changed live files aside,
# copy the new ones in, drop files the new build no longer has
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
