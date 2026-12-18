-- Load STATE, log raw io-space writes (ST0/ST1/ST2) and program writes to 0x1FE000-3
-- with frame and scanline for FRAMES frames to iolog.txt.
local m = manager.machine
local cpu = m.devices[":maincpu"]
local sp, ios = cpu.spaces["program"], cpu.spaces["io"]
local scr = m.screens[":screen"]
local FRAMES = tonumber(os.getenv("FRAMES") or "3")
local n, f, t1, t2 = 0, nil, nil, nil
local function vp()
  local ok, v = pcall(function() return scr:vpos() end)
  return ok and v or -1
end
local function pc()
  local ok, v = pcall(function() return cpu.state["CURPC"].value end)
  return ok and v or -1
end
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 3 then
    f = io.open("iolog.txt", "w")
    t1 = ios:install_write_tap(0, 3, "io", function(o, d, mk)
      f:write(string.format("IO f=%d y=%d o=%x d=%02x pc=%04x\n", n, vp(), o, d & 0xff, pc()))
    end)
    t2 = sp:install_write_tap(0x1fe000, 0x1fe003, "pg", function(o, d, mk)
      if o & 3 == 0 then f:write(string.format("PG f=%d y=%d o=%x d=%02x pc=%04x\n", n, vp(), o, d & 0xff, pc())) end
    end)
  end
  if n == 3 + FRAMES then t1:remove(); t2:remove(); f:close(); m:exit() end
end)
