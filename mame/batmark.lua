-- Load STATE, fill BAT rows ROWS (comma list) of the 32x32 map with tile TILE (hex),
-- run 2 frames and save snapshot mark.png.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local scr = m.screens[":screen"]
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 6 then
    local tile = tonumber(os.getenv("TILE"), 16)
    for r in string.gmatch(os.getenv("ROWS"), "%d+") do
      local a = tonumber(r) * 32
      sp:write_u8(0x1fe000, 0); sp:write_u8(0x1fe002, a & 0xff); sp:write_u8(0x1fe003, a >> 8)
      sp:write_u8(0x1fe000, 2)
      for c = 0, 31 do sp:write_u8(0x1fe002, tile & 0xff); sp:write_u8(0x1fe003, tile >> 8) end
    end
    sp:write_u8(0x1fe000, sp:read_u8(0x1f00f7))
  end
  if n == 9 then scr:snapshot("mark.png"); m:exit() end
end)
