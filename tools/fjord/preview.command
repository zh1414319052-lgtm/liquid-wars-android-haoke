#!/bin/bash
# Stage a developer-only preview beside the Android source, never on top of it.
set -euo pipefail
cd "$(dirname "$0")/../.."
export ANDROID_ADB_SERVER_PORT="${FJORD_STUDIO_ADB_PORT:-5149}"
EDITOR_BIN="${FJORD_GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}"
dest="${FJORD_PREVIEW:-$PWD/build/WideStudio}"
if [ ! -x "$EDITOR_BIN" ];then echo "Set FJORD_GODOT to a Godot 4.7 or 4.8 executable.";exit 2;fi
if [ -e "$dest" ] && [ ! -f "$dest/.fjord-preview" ];then
 echo "Select a new FJORD_PREVIEW directory. This one contains unrelated files.";exit 2
fi
bash tools/fjord/build-native.sh --desktop
mkdir -p "$dest/preview"
touch "$dest/.fjord-preview"
# Blender's full pictures stay out: the game reads the packed fields.
rsync -a --exclude=.godot/ --exclude=export_presets.cfg --exclude='*.tmp' --exclude=.DS_Store --exclude='bay*.glb*' --exclude='earth*' --exclude='height*' --exclude='tier*' --exclude='tokens/' app/fjord/ "$dest/"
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
    logs="$(mktemp -d -t fjord-check)"
    trap 'rm -rf "$logs"' EXIT
    # One name, the line that proves a complete run, then any options.
    probe() {
        local name="$1" proof="$2";shift 2
        "$EDITOR_BIN" --headless --audio-driver Dummy --path "$dest" --script "res://preview/$name.gd" -- --fjord-test "$@" >"$logs/$name.txt" 2>&1 || true
        if grep -qiE 'ERROR:|WARNING:|SCRIPT ERROR' "$logs/$name.txt" || ! grep -qE "$proof" "$logs/$name.txt";then
            echo "FAILED $name";tail -25 "$logs/$name.txt";touch "$logs/failed"
        else echo "PASS $name · $(grep -E "$proof" "$logs/$name.txt"|tail -1)";fi
    }
    probe check 'Fjord preview · OK' &
    if [ "$1" = "--check-all" ];then
        probe placement_check 'Placement · .* errors 0$' &
        probe detail_check 'Details · .* errors 0$' &
        wait
        probe control_check 'Controls · .* issues 0$' &
        probe glimpse_check 'Close-ups · 20 tested, .* errors 0$' --extended &
        probe loop 'Classic • all' &
    fi
    wait
    [ ! -e "$logs/failed" ]
    ;;
 --play) exec "$EDITOR_BIN" --path "$dest" ;;
 *) exec "$EDITOR_BIN" --editor --path "$dest" ;;
esac
