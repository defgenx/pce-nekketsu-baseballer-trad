#!/bin/sh
# navrun.sh DIR PATH [extra env...]: run nav.lua headless from the hub state (disc: $CHD).
dir=$1; path=$2; shift 2
mkdir -p "$dir" && cd "$dir" && rm -f error.log nav.log && rm -rf snap
env PATH_="$path" "$@" mame pce -cart "$HOME/.mednafen/firmware/syscard3.pce" \
  -cdrom "${CHD:-$HOME/Documents/Nekketsu Legend - Baseballer (Japan).chd}" -video none -sound none \
  -nothrottle -seconds_to_run 100000 -state_directory "$(cd .. && pwd)/sta" -debug -debugger none -log \
  -autoboot_script ../nav.lua -snapshot_directory "$PWD/snap" > out.txt 2>&1
