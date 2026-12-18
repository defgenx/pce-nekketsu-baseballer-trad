-- Load STATE, trace the main CPU (loops collapsed) to TRACE for FRAMES frames, then exit.
-- Needs -debug -debugger none.
local m = manager.machine
local FRAMES = tonumber(os.getenv("FRAMES") or "60")
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 4 then m.debugger:command("trace " .. os.getenv("TRACE") .. ",maincpu,noloop") end
  if n == 4 + FRAMES then m.debugger:command("trace off,maincpu"); m:exit() end
end)
