#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
src=app/src/main/cpp/application
b=build/"${SHOAL_PATH:-fjord}"
mkdir -p "$b"
# Share the exact native implementation between tests and the optional Godot editor view.
compile() {
 local src="$1"
 local obj="$b/$(basename "$1").o"
 if [[ ! -e "$obj" || "$src" -nt "$obj" || "$b/headers" -nt "$obj" ]]; then
  "${CXX:-clang++}" -std=c++17 -O3 -fno-fast-math -ffp-contract=off -Wno-deprecated-declarations -Itools/difficulty-check/stubs -Iapp/src/main/cpp/application -Iapp/src/main/cpp/aclib -DLODEPNG_COMPILE_DISK -c "$src" -o "$obj"
 fi
}
if [[ ! -e "$b/headers" ]] || find "$src" tools/shoals -name '*.hpp' -newer "$b/headers" | grep -q .; then touch "$b/headers"; fi
export b
export -f compile
sources=( "$src"/{shoal_state,shoal,expedition,garden_scene,operations,state,items,move,map,ai,local_tactics,dot,player,random,spiral,info,visual_texture,modes_ext}.cpp app/src/main/cpp/aclib/lodepng.cpp )
targets=(shoals)
case "${1:-}" in
    --desktop) targets=(editor) ;;
esac
programs=()
objects=()
for file in "${sources[@]}";do objects+=("$b/$(basename "$file").o");done
for name in "${targets[@]}";do
    if [ "$name" = shoals ];then programs+=("tools/shoals/shoals.cpp");else programs+=("tools/fjord/$name.cpp");fi
done
printf '%s\n' "${sources[@]}" "${programs[@]}" | xargs -n1 -P "${SHOAL_JOBS:-4}" bash -c 'compile "$1"' _
for name in "${targets[@]}";do
    "${CXX:-clang++}" "${objects[@]}" "$b/$name.cpp.o" -o "$b/$name"
done
