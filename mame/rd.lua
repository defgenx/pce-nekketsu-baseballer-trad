-- Load STATE and print work RAM bytes at ADDR (logical $2000-based, hex) x N.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 10 then
    local a, c = tonumber(os.getenv("ADDR"), 16), tonumber(os.getenv("N") or "16")
    local t = {}
    for i = 0, c - 1 do t[#t + 1] = string.format("%02x", sp:read_u8(0x1f0000 + a - 0x2000 + i)) end
    print("RD " .. table.concat(t, " "))
    m:exit()
  end
end)
