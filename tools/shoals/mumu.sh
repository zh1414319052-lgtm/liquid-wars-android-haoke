#!/bin/bash
# This Mac's test guest stays open. Stop just this game including its
# :fjord child on every return, also when an exercise fails or is interrupted.
set -euo pipefail
# SPDX-License-Identifier: GPL-3.0-or-later
# macOS, MuMu Player guest 1. No install or wipe. Require a matching
# installed signed APK and an already running dedicated test guest.
# Usage: bash tools/shoals/mumu.sh APK NEW-DIR TAG CURRENT [options] 01-50
# Or after TAG: playbook 50 50 active | scenario 50 tour 1-50 | classics
if [ "$#" -lt 4 ];then echo "Expect APK NEW-DIR TAG and a scenario";exit 2;fi
MT="${MUMU_TOOL:-/Applications/MuMuPlayer.app/Contents/MacOS/mumutool}"
PY="${PYTHON:-python3}"
export ANDROID_SERIAL=127.0.0.1:16416 ANDROID_ADB_SERVER_PORT=5139
apk="$1";tag="$3";test -s "$apk" && test -x "$MT" || exit 2
[[ "$tag" =~ ^[A-Za-z0-9][A-Za-z0-9_-]+$ ]] || exit 2
local_hash=$(shasum -a 256 "$apk"|cut -d' ' -f1)
mkdir -p "$2"
QA="$(cd "$2" && pwd)"
export QA
test ! -e "$QA/$tag" && test ! -e "$QA/$tag-resources.log" || exit 5
shift 3
TF="$(cd "$(dirname "$0")" && pwd)"
package=$(aapt2 dump badging "$apk" | awk -F"'" '/^package: name=/{print $2}')
case "$package" in
  com.xenris.liquidwarsos.haoke|com.xenris.liquidwarsos.haoke.atlas.lite) ;;
  *) echo "Unknown package"; exit 4 ;;
esac
export TEST_PACKAGE="$package"
device_no=1
used_game=0
guest_pid=""
own_server=0
log="$QA/$tag-resources.log"
snapshot(){ "$MT" info "$device_no"|grep -E '"(state|pid|index|adb_port)"' || :; }
out(){ printf '%s ' "$(date -u +%FT%TZ)" >>"$log";printf '%s\n' "$*"|tee -a "$log"; }
bridge(){ adb -P 5139 -s "$ANDROID_SERIAL" "$@"; }
game_pids(){
    bridge shell 'ps -A -o PID,NAME' | tr -d '\r' | awk -v app="$package" '$2==app || index($2,app":")==1 {print $1, $2}'
}
shutdown(){
    local ok=$? state focus live
    trap - EXIT INT TERM HUP
    set +e
    if [ "$used_game" = 1 ]; then
        state=$(snapshot)
        if [ -n "$guest_pid" ] && echo "$state" |grep -q "\"pid\" : $guest_pid,"; then
            live=$(bridge shell "pidof $package:fjord" 2>/dev/null |tr -d '\r')
            if [ -n "$live" ];then bridge logcat -d --pid="$live" >"$QA/$tag-device.log" 2>/dev/null;fi
            out "Before force-stop process IDs: $(game_pids)"
            if ! bridge shell am force-stop "$package";then ok=17;fi
            live=error
            for n in {1..25};do
                live=$(game_pids) || live=error
                [ -z "$live" ] && break
                sleep .2
            done
            if [ -n "$live" ];then
                out "Game still running or unverifiable: $live"
                ok=17
            else
                out "Game closed: no processes under $package including :fjord"
            fi
            if snapshot|grep -q "\"pid\" : $guest_pid,";then
                out "MuMu instance 1 kept running (PID $guest_pid)"
            else
                out "Instance changed externally"
            fi
        else
            out "Different or stopped instance. No action taken."
            ok=19
        fi
    fi
    if [ "$own_server" = 1 ]; then
        adb -P 5139 kill-server >/dev/null 2>&1
        for n in {1..24};do
            lsof -tiTCP:5139 -sTCP:LISTEN >/dev/null 2>&1 || break
            sleep 0.25
        done
        if lsof -tiTCP:5139 -sTCP:LISTEN >/dev/null 2>&1;then out "Private server still active";ok=18;else out "Private ADB server stopped";fi
    fi
    out "Exit $ok"
    exit "$ok"
}
: >"$log"
test "$ANDROID_ADB_SERVER_PORT" = 5139 && test "$ANDROID_SERIAL" = 127.0.0.1:16416 || exit 4


if lsof -tiTCP:5139 -sTCP:LISTEN >/dev/null 2>&1;then out "ADB session already active";exit 7;fi
trap shutdown EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
if snapshot|grep -q '"state" : "stopped"'; then
    out "Open test instance 1 first"
    exit 8
else
    out "Reusing test instance"
fi
own_server=1
adb -P 5139 start-server 2>>"$log"
ready=no
for n in {1..90};do
    if snapshot|grep -q '"adb_port" : 16416';then
        guest_pid=$(snapshot |awk '/"pid"/{gsub(/,/,"",$3);print $3}')
        if [ -n "$guest_pid" ];then
            if ! bridge get-state 2>/dev/null | grep -qx device;then adb -P 5139 connect "$ANDROID_SERIAL" >>"$log" 2>&1 || :;fi
            if bridge shell getprop sys.boot_completed 2>/dev/null|tr -d '\r'|grep -qx 1;then ready=yes;break;fi
        fi
    fi
    sleep 1
done
test "$ready" = yes
out "Connected to MuMu 1, process $guest_pid"
focus=""
for n in {1..14};do
  focus=$(bridge shell 'dumpsys window | grep mCurrentFocus'|tr -d '\r'|head -1)
  if echo "$focus"|grep -Eq 'app.lawnchair|com.android.launcher|com.netease.nemu.launcher|com\.xenris\.liquidwarsos\.haoke(\.atlas\.lite)?/';then break;fi
  sleep .4
done
if ! echo "$focus"|grep -Eq 'app.lawnchair|com.android.launcher|com.netease.nemu.launcher|com\.xenris\.liquidwarsos\.haoke(\.atlas\.lite)?/'; then
    out "Another app active. Leaving it alone."
    exit 6
fi
remote=$(bridge shell pm path "$package"|head -1|cut -d: -f2|tr -d '\r')
remote_hash=$(bridge shell sha256sum "$remote"|tr -d '\r'|cut -d' ' -f1)
test "$remote_hash" = "$local_hash" || { out "Installed game differs. No action taken.";exit 10; }
out "$remote_hash  MuMu/base.apk"
used_game=1
bridge shell am force-stop "$package"
bridge shell am start -W -n "$package/com.xenris.liquidwarsos.activities.FjordActivity"|grep -E 'Status|TotalTime'
sleep 3.3
bridge shell 'dumpsys window | grep mCurrentFocus'|grep -Fq "$package" || exit 11
bridge exec-out screencap -p > "$QA/$tag-menu.png"
if [ "$1" = playbook ];then
    shift
    "$PY" -u "$TF/powers.py" --package "$package" --dest "$QA/$tag" --phase home --current "$@"
elif [ "$1" = scenario ];then
    shift
    "$PY" -u "$TF/scenario.py" --package "$package" --dest "$QA/$tag" --measure --phase home --current "$@"
elif [ "$1" = classics ];then
    export TEST_TAG="$tag"
    shift
    "$PY" -u "$TF/classics.py" "$@"
else
    "$PY" -u "$TF/emulate.py" --package "$package" --dest "$QA/$tag" --phase home --current "$@"
fi
