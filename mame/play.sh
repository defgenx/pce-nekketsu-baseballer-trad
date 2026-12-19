#!/bin/sh
# play.sh [en|fr]: play the built disc in a MAME window. play_autosave.lua saves a state every
# 30 s and on F2; FASTBOOT=1 runs play_boot.lua instead (scripted boot to the hero's room).
# States go to sta/, the game's own saves to play_nvram/, keys to play_cfg/.
lang=${1:-fr}
here=$(cd "$(dirname "$0")" && pwd)
boot="-autoboot_script $here/play_autosave.lua"
[ -n "$FASTBOOT" ] && boot="-autoboot_script $here/play_boot.lua"
exec mame pce -cart "$HOME/.mednafen/firmware/syscard3.pce" \
  -cdrom "$here/../work/game_$lang.chd" -window -nomaximize -skip_gameinfo \
  -state_directory "$here/sta" -nvram_directory "$here/play_nvram" \
  -cfg_directory "$here/play_cfg" -snapshot_directory "$here/play_snap" $boot
