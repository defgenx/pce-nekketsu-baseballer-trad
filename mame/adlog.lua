-- cut.lua inputs; log $180C/$180D (CD/ADPCM status) each frame from FROM to STOP when they change.
local sp = manager.machine.devices[":maincpu"].spaces["program"]
local FROM = tonumber(os.getenv("FROM") or "14000")
local f = io.open("adlog.txt", "w")
local n, last = 0, ""
emu.register_frame_done(function()
  n = n + 1
  if n >= FROM then
    local s = string.format("%02x %02x %02x", sp:read_u8(0x1ff80c), sp:read_u8(0x1ff80d), sp:read_u8(0x1ff803))
    if s ~= last then f:write(n, " ", s, "\n"); f:flush(); last = s end
  end
end)
dofile(os.getenv("CUT") or "cut.lua")
