-- Load STATE, after 3 frames write VRAM (64 KiB) to OUT and a snapshot OUT.png; the
-- register select is restored from $F7.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 5 then
    local out = os.getenv("OUT")
    local f = io.open(out, "wb")
    sp:write_u8(0x1fe000, 1); sp:write_u8(0x1fe002, 0); sp:write_u8(0x1fe003, 0)
    sp:write_u8(0x1fe000, 2)
    local t = {}
    for i = 0, 0x7fff do t[#t + 1] = string.char(sp:read_u8(0x1fe002), sp:read_u8(0x1fe003)) end
    f:write(table.concat(t)); f:close()
    sp:write_u8(0x1fe000, sp:read_u8(0x1f00f7))
    m.screens[":screen"]:snapshot(out .. ".png")
    m:exit()
  end
end)
