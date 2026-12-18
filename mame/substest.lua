-- cut.lua inputs; every EVERY frames (15) from FROM on, log the subtitle state to subs.log.
-- VARS: physical address of st_state, as a SUBS_MAME=1 build.py prints it; the offsets follow
-- the variable order in tools/subs.s. DUMPAT (comma list of frames) writes VRAM to
-- vb_<frame>.bin; IOAT logs one frame of VDC writes to io_<frame>.txt.
local sp = manager.machine.devices[":maincpu"].spaces["program"]
local V = tonumber(os.getenv("VARS")) or error("set VARS")
local f = io.open("subs.log", "w")
local n = 0
local dumpat = {}
for d in string.gmatch(os.getenv("DUMPAT") or "", "%d+") do dumpat[tonumber(d)] = true end
local function vdump(path)
  local f = io.open(path, "wb")
  sp:write_u8(0x1fe000, 1); sp:write_u8(0x1fe002, 0); sp:write_u8(0x1fe003, 0)
  sp:write_u8(0x1fe000, 2)
  local t = {}
  for i = 0, 0x7fff do t[#t + 1] = string.char(sp:read_u8(0x1fe002), sp:read_u8(0x1fe003)) end
  f:write(table.concat(t)); f:close()
  sp:write_u8(0x1fe000, sp:read_u8(0x1f00f7))
end
local cpu = manager.machine.devices[":maincpu"]
local scr = manager.machine.screens[":screen"]
local ioat, iof, iot1, iot2 = {}, nil, nil, nil
for d in string.gmatch(os.getenv("IOAT") or "", "%d+") do ioat[tonumber(d)] = true end
local function vp() local ok, v = pcall(function() return scr:vpos() end) return ok and v or -1 end
emu.register_frame_done(function()
  n = n + 1
  if dumpat[n] then vdump(string.format("vb_%d.bin", n)) end
  if iof then iot1:remove(); iot2:remove(); iof:close(); iof = nil end
  if ioat[n] then
    iof = io.open(string.format("io_%d.txt", n), "w")
    iot1 = cpu.spaces["io"]:install_write_tap(0, 3, "io", function(o, d)
      iof:write(string.format("IO y=%d o=%x d=%02x pc=%04x\n", vp(), o, d & 0xff, cpu.state["CURPC"].value))
    end)
    iot2 = sp:install_write_tap(0x1fe000, 0x1fe003, "pg", function(o, d)
      iof:write(string.format("PG y=%d o=%x d=%02x pc=%04x\n", vp(), o & 3, d & 0xff, cpu.state["CURPC"].value))
    end)
  end
  if n % (tonumber(os.getenv("EVERY") or "15")) == 0 and n > (tonumber(os.getenv("FROM") or "4000")) then
    local b = {}
    for i = 0, 23 do b[i] = sp:read_u8(V + i) end
    for i = 24, 31 do b[i] = sp:read_u8(V + i) end
    f:write(string.format("%d state=%d idle=%d want=%d shown=%d lost=%d clock=%d blank=%02x%02x mark=%02x%02x quad=%d over=%d retry=%d bxr=%02x%02x byr=%02x%02x\n",
      n, b[0], b[1], b[2], b[3], b[4], b[16] + 256 * b[17], b[23], b[22], sp:read_u8(0x10e000), sp:read_u8(0x10e001),
      b[25], b[26], b[27], sp:read_u8(0x1f020d), sp:read_u8(0x1f020c), sp:read_u8(0x1f0211), sp:read_u8(0x1f0210)))
    f:flush()
  end
end)
dofile(os.getenv("CUT") or "cut.lua")
