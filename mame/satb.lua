-- Load STATE and print every VDC register write (register, 16-bit value) for 3 frames.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local n, reg, lo, t, t2 = 0, 0, 0, nil, nil
local regs = {}
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 3 then
    t = sp:install_write_tap(0x1fe000, 0x1fe003, "s", function(o, d, mk)
      o = o & 3
      if o == 0 then reg = d & 0x1f
      elseif o == 2 then lo = d & 0xff
      elseif o == 3 then print(string.format("R%02x %04x", reg, lo | ((d & 0xff) << 8))) end
    end)
    t2 = m.devices[":maincpu"].spaces["io"]:install_write_tap(0, 3, "i", function(o, d, mk)
      o = o & 3
      if o == 0 then reg = d & 0x1f
      elseif o == 2 then lo = d & 0xff
      elseif o == 3 then print(string.format("R%02x %04x", reg, lo | ((d & 0xff) << 8))) end
    end)
  end
  if n == 6 then t:remove(); t2:remove(); m:exit() end
end)
