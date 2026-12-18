-- Boot replay with light input; logs every font fetch ($E060) and text-printer entry
-- ($94EE, bank 0x6D at $8000) to error.log, with snapshots every 100 frames.
local m = manager.machine
local cpu = m.devices[":maincpu"]
local scr = m.screens[":screen"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local b1, run = P.fields["P1 Button I"], P.fields["P1 Run"]
local total = tonumber(os.getenv("FRAMES") or "36000")
local snap0 = tonumber(os.getenv("SNAP0") or "28000")
if cpu.debug then
cpu.debug:bpset(0xe060, "1", 'logerror "F %02x%02x ret=%04x m4=%02x m5=%02x\\n",b@20f9,b@20f8,w@(2101+s)+1,mpr4,mpr5 ; go')
cpu.debug:bpset(0x94ee, "mpr4==6d", 'logerror "P d0=%04x m5=%02x m6=%02x ret=%04x\\n",w@20d0,mpr5,mpr6,w@(2101+s)+1 ; go')
end
local sp = cpu.spaces["program"]
local dumpat = {}
for v in (os.getenv("DUMPAT") or ""):gmatch("%d+") do dumpat[tonumber(v)] = true end
local function dump(name, lo, hi)
  local f = io.open(name, "wb")
  for a = lo, hi - 1 do f:write(string.char(sp:read_u8(a))) end
  f:close()
end
local n = 0
emu.register_frame_done(function()
  n = n + 1
  local r = (n >= 600 and n < 606) or (n >= 3600 and n < 3606)
  local i1 = (n > 4000 and n < 28000 and n % 300 < 5) or (n >= 28000 and n % 200 < 4)
  run:set_value(r and 1 or 0); b1:set_value(i1 and 1 or 0)
  if n >= snap0 and n % 100 == 0 then scr:snapshot(string.format("t%05d.png", n)) end
  if dumpat[n] then
    -- Physical: Super System Card RAM, CD RAM, work RAM.
    dump(string.format("ssc_%d.bin", n), 0x0d0000, 0x100000)
    dump(string.format("cdram_%d.bin", n), 0x100000, 0x110000)
    dump(string.format("wram_%d.bin", n), 0x1f0000, 0x1f2000)
  end
  if n % 1000 == 0 then emu.print_info("frame " .. n) end
  if n >= total then m:exit() end
end)
