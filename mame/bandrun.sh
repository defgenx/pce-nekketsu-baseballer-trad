#!/bin/sh
# bandrun.sh DIR CHD [env...]: run bandscan.lua headless on a disc.
dir=$1; chd=$2; shift 2
mkdir -p "$dir" && cd "$dir" && rm -f band.txt
env "$@" mame pce -cart "$HOME/.mednafen/firmware/syscard3.pce" -cdrom "$chd" -video none -sound none \
  -nothrottle -seconds_to_run 100000 -autoboot_script ../bandscan.lua > out.txt 2>&1
