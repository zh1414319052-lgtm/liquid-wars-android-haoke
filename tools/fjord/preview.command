#!/bin/bash
# Stage a developer-only preview beside the Android source, never on top of it.
set -euo pipefail
cd "$(dirname "$0")/../.."
export ANDROID_ADB_SERVER_PORT="${FJORD_STUDIO_ADB_PORT:-5149}"
EDITOR_BIN="${FJORD_GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}"
dest="${FJORD_PREVIEW:-$PWD/build/ClassicsStudio}"
if [ ! -x "$EDITOR_BIN" ];then echo "Set FJORD_GODOT to a Godot 4.7 or 4.8 executable.";exit 2;fi
if [ -e "$dest" ] && [ ! -f "$dest/.fjord-preview" ];then
 echo "Select a new FJORD_PREVIEW directory. This one contains unrelated files.";exit 2
fi
bash tools/fjord/build-native.sh --desktop
mkdir -p "$dest/preview"
touch "$dest/.fjord-preview"
rsync -a --exclude=.godot/ --exclude=export_presets.cfg --exclude='*.tmp' --exclude=.DS_Store app/fjord/ "$dest/"
cp tools/fjord/preview/*.gd "$dest/preview/"
cp app/src/main/assets/shoals/bay??.bin "$dest/preview/"
cp build/fjord/editor "$dest/preview/fjord-core"
cp LICENSE THIRD_PARTY.md app/src/main/assets/licenses/NotoSansSC-OFL.txt "$dest/"
chmod 755 "$dest/preview/fjord-core"
sed -i '' 's/config\/name="Liquid Wars 3D"/config\/name="Liquid Wars · Studio"/' "$dest/project.godot"
# The editor may return success even after a GDScript parse error.
import_log="$(mktemp -t atlas-import)"
trap 'rm -f "$import_log"' EXIT
"$EDITOR_BIN" --headless --editor --import --path "$dest" 2>&1 | tee "$import_log"
if grep -iE 'SCRIPT ERROR|ERROR:|Parse Error:|Failed to load' "$import_log";then exit 1;fi
rm -f "$import_log"
trap - EXIT
echo "Ready to import $dest/project.godot"
case "${1:-}" in
 --prepare) ;;
 --check|--check-all)
    trace="$(mktemp -t fjord-check)"
    trap 'rm -f "$trace"' EXIT
    "$EDITOR_BIN" --headless --audio-driver Dummy --path "$dest" --script res://preview/check.gd -- --fjord-test 2>&1 | tee "$trace"
    if grep -iE 'ERROR:|WARNING:|SCRIPT ERROR' "$trace" || ! grep -q 'Fjord preview · OK' "$trace";then exit 1;fi
    if [ "$1" = "--check-all" ];then
        "$EDITOR_BIN" --headless --audio-driver Dummy --path "$dest" --script res://preview/loop.gd -- --fjord-test 2>&1 | tee "$trace"
        if grep -iE 'ERROR:|WARNING:|SCRIPT ERROR' "$trace" || ! grep -q 'Classic • all' "$trace";then exit 1;fi
        "$EDITOR_BIN" --headless --audio-driver Dummy --path "$dest" --script res://preview/control_check.gd -- --fjord-test 2>&1 | tee "$trace"
        if grep -iE 'ERROR:|WARNING:|SCRIPT ERROR' "$trace" || ! grep -q 'Controls · .* issues 0$' "$trace";then exit 1;fi
        "$EDITOR_BIN" --headless --audio-driver Dummy --path "$dest" --script res://preview/placement_check.gd -- --fjord-test 2>&1 | tee "$trace"
        if grep -iE 'ERROR:|WARNING:|SCRIPT ERROR' "$trace" || ! grep -q 'Placement · .* errors 0$' "$trace";then exit 1;fi
        "$EDITOR_BIN" --headless --audio-driver Dummy --path "$dest" --script res://preview/glimpse_check.gd -- --fjord-test --extended 2>&1 | tee "$trace"
        if grep -iE 'ERROR:|WARNING:|SCRIPT ERROR' "$trace" || ! grep -q 'Close-ups · 20 tested, .* errors 0$' "$trace";then exit 1;fi
    fi
    ;;
 --play) exec "$EDITOR_BIN" --path "$dest" ;;
 *) exec "$EDITOR_BIN" --editor --path "$dest" ;;
esac
