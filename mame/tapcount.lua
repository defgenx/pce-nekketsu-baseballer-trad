-- Load STATE, count writes seen by taps on program 0x1FE000-0x1FE7FF and io 0-3 for 60 frames.
local m = manager.machine
local cpu = m.devices[":maincpu"]
local sp, io = cpu.spaces["program"], cpu.spaces["io"]
local n, c1, c2, regs = 0, 0, 0, {}
local t1, t2
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 3 then
    t1 = sp:install_write_tap(0x1fe000, 0x1fe7ff, "a", function(o, d, mk) c1 = c1 + 1; local k = string.format("%x", o); regs[k] = (regs[k] or 0) + 1 end)
    t2 = io:install_write_tap(0, 3, "b", function(o, d, mk) c2 = c2 + 1 end)
  end
  if n == 63 then
    print("PROG " .. c1 .. " IO " .. c2)
    for k, v in pairs(regs) do print("A " .. k .. " " .. v) end
    m:exit()
  end
end)
