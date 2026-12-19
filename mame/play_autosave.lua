-- play_autosave.lua: for play.sh. Saves a state every 30 s (auto0-auto9, rotating) and on F2
-- (keep_N, numbered); never touches the pad. play_autosave.log lists every save.
local m = manager.machine
local inp = m.input
local f2 = inp:code_from_token("KEYCODE_F2")
local log = io.open(os.getenv("AUTOSAVE_LOG") or "play_autosave.log", "a")
local n, slot, keep, held = 0, 0, 0, false
local function save(name)
  m:save(name)
  log:write(string.format("%s frame %d -> %s\n", os.date("%H:%M:%S"), n, name)); log:flush()
end
emu.register_frame_done(function()
  n = n + 1
  if n % 1800 == 0 then save("auto" .. slot); slot = (slot + 1) % 10 end
  local down = inp:code_pressed(f2)
  if down and not held then keep = keep + 1; save("keep_" .. keep); m:popmessage("State saved: keep_" .. keep) end
  held = down
end)
