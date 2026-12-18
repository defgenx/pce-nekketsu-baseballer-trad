-- cut.lua inputs; log each scene voice start ($8267 in bank 0x6E): CPU flags, stack, $08 and MPRs.
-- Needs -debug -debugger none -log (output in error.log).
local cpu = manager.machine.devices[":maincpu"]
cpu.debug:bpset(0x8267, "mpr4==6e", 'logerror "PLAY p=%02x s=%02x z08=%02x m=%02x%02x%02x%02x ret=%04x %04x %04x sec=%02x%02x%02x\\n",p,s,b@2008,mpr3,mpr4,mpr5,mpr6,w@(2101+s),w@(2103+s),w@(2105+s),b@20fc,b@20fd,b@20fe ; go')
dofile(os.getenv("CUT") or "cut.lua")
