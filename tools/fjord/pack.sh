#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Use the editor that matches the Maven engine. Isolate its own adb port.
set -euo pipefail
cd "$(dirname "$0")/../.."
export ANDROID_ADB_SERVER_PORT="${FJORD_PACK_ADB_PORT:-5147}"
editor="${FJORD_GODOT:-godot}"
version=$("$editor" --version)
case "$version" in
    4.7.2.stable.*) ;;
    *) echo "Set FJORD_GODOT to the Godot 4.7.2 stable executable matching the Android runtime (found $version)" >&2; exit 2 ;;
esac
mkdir -p build/fjord app/src/main/assets
for stage in import bake pack;do
  log="build/fjord/$stage.log"
  flags=(--editor --import)
  if [ "$stage" = bake ];then flags=(--script "$PWD/tools/shoals/mobile_bays.gd");fi
  if [ "$stage" = pack ]; then flags=(--export-pack "Android data" ../../build/fjord/fjord.pck);fi
  "$editor" --headless --path app/fjord "${flags[@]}" >"$log" 2>&1 || { tail -36 "$log" >&2;exit 1;}
  if grep -iE 'SCRIPT ERROR|ERROR:|Parse Error:|Failed to load' "$log";then exit 1;fi
  if [ "$stage" = bake ]; then
    grep -q 'Mobile atlas .* OK' "$log" || { tail -15 "$log";exit 1; }
    # Refresh the file inventory after the headless packing step.
    "$editor" --headless --path app/fjord --editor --import >build/fjord/refresh.log 2>&1
    if grep -iE 'SCRIPT ERROR|ERROR:|Parse Error:|Failed to load' build/fjord/refresh.log;then exit 1;fi
  fi
done
test -s build/fjord/fjord.pck
mv build/fjord/fjord.pck app/src/main/assets/fjord.pck
python3 tools/shoals/pack_receipt.py
echo "$version"
ls -lh app/src/main/assets/fjord.pck
