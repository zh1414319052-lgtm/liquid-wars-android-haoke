#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Extra host-only safety checks. Leaves optimized Android and Mac objects alone.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p build/fjord/checks
p=app/src/main/cpp/application
sources=( "$p"/{fjord,expedition,garden_scene,operations,state,items,move,map,ai,local_tactics,dot,player,random,spiral,info,visual_texture,modes_ext}.cpp app/src/main/cpp/aclib/lodepng.cpp )
name=rules
test_source=tools/fjord/rules.cpp
case "${1:-}" in
    --atlas) name=field;test_source=tools/worlds/field.cpp ;;
    "") ;;
    *) echo "Supported option is --atlas" >&2;exit 2 ;;
esac
"${CXX:-clang++}" -std=c++17 -g -O1 -fno-omit-frame-pointer -fno-fast-math -ffp-contract=off \
    -fsanitize=address,undefined -fno-sanitize-recover=all -Wno-deprecated-declarations \
    -Itools/difficulty-check/stubs -I"$p" -Iapp/src/main/cpp/aclib -DLODEPNG_COMPILE_DISK \
    "${sources[@]}" "$test_source" -o "build/fjord/checks/$name"
export UBSAN_OPTIONS=print_stacktrace=1
if [ "$name" = rules ]; then
    build/fjord/checks/rules
else
    # Verify five independent routes, both teams, blockers and 20 s of live simulation.
    build/fjord/checks/field 1 59 -1
    build/fjord/checks/field 1 59 0 0 1 21807
    build/fjord/checks/field 1 59 1 1 2 21807
fi
