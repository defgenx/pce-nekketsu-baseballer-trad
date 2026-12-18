-- Load STATE and log, for FRAMES frames, each pass through $6022 (BXR/BYR copy): flags, $08, BXR source.
local m = manager.machine
local cpu = m.devices[":maincpu"]
cpu.debug:bpset(0x6022, "mpr3==74", 'logerror "C6022 p=%02x z08=%02x bxr=%04x vpos=%d\\n",p,b@2008,w@2042,beamy ; go')
cpu.debug:bpset(0x5CF3, "1", 'logerror "VSENTRY p=%02x z08=%02x vpos=%d\\n",p,b@2008,beamy ; go')
cpu.debug:bpset(0x41CF, "1", 'logerror "MAINDONE p=%02x vpos=%d\\n",p,beamy ; go')
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  if n == 2 + tonumber(os.getenv("FRAMES") or "10") then m:exit() end
end)
