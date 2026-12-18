-- Load STATE, run AFTER frames, write physical banks FIRST..LAST (hex) to OUT.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local AFTER = tonumber(os.getenv("AFTER") or "8")
local A, B = tonumber(os.getenv("FIRST"), 16), tonumber(os.getenv("LAST"), 16)
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 2 + AFTER then
    local f = io.open(os.getenv("OUT"), "wb")
    for b = A, B do
      local t = {}
      for i = 0, 0x1fff do t[#t + 1] = string.char(sp:read_u8(b * 0x2000 + i)) end
      f:write(table.concat(t))
    end
    f:close(); m:exit()
  end
end)
