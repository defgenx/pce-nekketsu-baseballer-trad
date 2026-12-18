-- Load STATE, run AFTER frames, write work RAM to OUT (8 KiB) and print the MPRs.
local m = manager.machine
local cpu = m.devices[":maincpu"]
local sp = cpu.spaces["program"]
local AFTER = tonumber(os.getenv("AFTER") or "8")
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 2 + AFTER then
    local f = io.open(os.getenv("OUT"), "wb")
    for i = 0, 0x1fff do f:write(string.char(sp:read_u8(0x1f0000 + i))) end
    f:close()
    local t = {}
    for i = 0, 7 do
      local ok, v = pcall(function() return cpu.state["MPR" .. i].value end)
      t[#t + 1] = ok and string.format("%02x", v) or "?"
    end
    print("MPR " .. table.concat(t, " "))
    m:exit()
  end
end)
