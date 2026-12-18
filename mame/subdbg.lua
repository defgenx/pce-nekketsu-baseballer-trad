-- substest.lua plus a breakpoint where the subtitle claim fails (BUSYAT): X, Y, A and the
-- claimed blank entry (BLANKAT). Needs -debug -debugger none -log.
local cpu = manager.machine.devices[":maincpu"]
cpu.debug:bpset(tonumber(os.getenv("BUSYAT")), "mpr6==68",
  'logerror "CLAIMFAIL x=%02x y=%02x a=%02x blank=%04x\\n",x,y,a,w@' .. os.getenv("BLANKAT") .. ' ; go')
dofile("../substest.lua")
