-- Boot, get through the slot menu, then let the opening play with no input; snapshot every SNAP frames.
-- SNAPAT (comma list) snapshots those frames too. SAVEAT (comma list of frames) saves states SAVEAS_<frame>.
local m = manager.machine
local scr = m.screens[":screen"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local b1, run = P.fields["P1 Button I"], P.fields["P1 Run"]
local STOP = tonumber(os.getenv("STOP") or "40000")
local SNAP = tonumber(os.getenv("SNAP") or "30")
local QUIET = tonumber(os.getenv("QUIET") or "4900")
local n = 0
emu.register_frame_done(function()
  n = n + 1
  local r = (n >= 600 and n < 606) or (n >= 3600 and n < 3606)
  local i1 = (n > 4000 and n < QUIET and n % 300 < 5)
  run:set_value(r and 1 or 0); b1:set_value(i1 and 1 or 0)
  if n >= 4000 and n % SNAP == 0 then scr:snapshot(string.format("c%05d.png", n)) end
  for f in string.gmatch(os.getenv("SNAPAT") or "", "%d+") do
    if n == tonumber(f) then scr:snapshot(string.format("c%05d.png", n)) end
  end
  for f in string.gmatch(os.getenv("SAVEAT") or "", "%d+") do
    if n == tonumber(f) then m:save((os.getenv("SAVEAS") or "cut") .. "_" .. f) end
  end
  if n == STOP then m:exit() end
end)
