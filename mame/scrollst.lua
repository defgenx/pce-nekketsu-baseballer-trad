-- Load STATE, print the BIOS BXR/BYR copies ($220C, $2210) and the live VDC values for 4 frames.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n > 3 then
    print(string.format("%s %d bxr=%02x%02x byr=%02x%02x", os.getenv("STATE"), n,
      sp:read_u8(0x1f020d), sp:read_u8(0x1f020c), sp:read_u8(0x1f0211), sp:read_u8(0x1f0210)))
  end
  if n == 7 then m:exit() end
end)
