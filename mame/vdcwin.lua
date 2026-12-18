-- cut.lua inputs; log every VDC write to registers R09-R0E (frame, scanline, value, pc) to
-- vdcwin.txt. The register select is tracked from ST0 and from stores to $1FE000.
local m = manager.machine
local cpu = m.devices[":maincpu"]
local sp, ios = cpu.spaces["program"], cpu.spaces["io"]
local scr = m.screens[":screen"]
local f = io.open("vdcwin.txt", "w")
local n, sel, lo = 0, 0, 0
local function vp() local ok, v = pcall(function() return scr:vpos() end) return ok and v or -1 end
local function w(o, d)
  o = o & 3; d = d & 0xff
  if o == 0 then sel = d elseif o == 2 then lo = d
  elseif o == 3 and sel >= 9 and sel <= 14 then
    f:write(string.format("%d y=%d R%02X=%04X pc=%04X\n", n, vp(), sel, d * 256 + lo, cpu.state["CURPC"].value)); f:flush()
  end
end
local t1 = ios:install_write_tap(0, 3, "win_io", function(o, d) w(o, d) end)
local t2 = sp:install_write_tap(0x1fe000, 0x1fe003, "win_pg", function(o, d) w(o, d) end)
emu.register_frame_done(function() n = n + 1 end)
dofile(os.getenv("CUT") or "cut.lua")
