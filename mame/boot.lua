-- Boot a disc with the recorded inputs (Run at frames 600/3600, I every 300 frames from
-- 4000) to the first gameplay frame HUB; snapshot every SNAP frames; save SAVEAS there.
local m = manager.machine
local scr = m.screens[":screen"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local b1, run = P.fields["P1 Button I"], P.fields["P1 Run"]
local HUB = tonumber(os.getenv("HUB") or "31000")
local SNAP = tonumber(os.getenv("SNAP") or "600")
local n = 0
emu.register_frame_done(function()
  n = n + 1
  local r = (n >= 600 and n < 606) or (n >= 3600 and n < 3606)
  local i1 = (n > 4000 and n < HUB - 600 and n % 300 < 5)
  run:set_value(r and 1 or 0); b1:set_value(i1 and 1 or 0)
  if n % SNAP == 0 then scr:snapshot(string.format("b%05d.png", n)) end
  if n == HUB then m:save(os.getenv("SAVEAS") or "hub_boot") end
  if n == HUB + 10 then m:exit() end
end)
