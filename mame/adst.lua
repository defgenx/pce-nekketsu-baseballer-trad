-- Load STATE and print the CD/ADPCM registers $1800-$180F (physical 0x1FF800) every 30 frames for FRAMES frames.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local FRAMES = tonumber(os.getenv("FRAMES") or "90")
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n > 3 and n % 30 == 0 then
    local t = {}
    for i = 0, 15 do t[#t + 1] = string.format("%02x", sp:read_u8(0x1ff800 + i)) end
    print("CD " .. n .. " " .. table.concat(t, " "))
  end
  if n == 3 + FRAMES then m:exit() end
end)
