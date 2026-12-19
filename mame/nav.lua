-- Load STATE, then follow PATH: ";"-separated steps. "x,y" walks toward (x,y) (stops when
-- reached or stuck 30 frames); "Dn"/"Un"/"Ln"/"Rn" hold a direction n frames; "In"/"Tn"
-- press button I/II n frames; "Pn" answers n message pages with I (gives up after 600 frames without one); "Wn" waits. Logs position to nav.log. POKE: see below.
-- STATE=boot starts from power-on (disc reads then work, unlike after a state load).
local m = manager.machine
local cpu = m.devices[":maincpu"]
local sp = cpu.spaces["program"]
local scr = m.screens[":screen"]
local B = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local D = m.ioport.ports[":ctrl:joypad2:DIRECTION"]
local f = {I = B.fields["P1 Button I"], T = B.fields["P1 Button II"], N = B.fields["P1 Run"],
           U = D.fields["P1 Up"], D = D.fields["P1 Down"], L = D.fields["P1 Left"], R = D.fields["P1 Right"]}
local steps = {}
for s in (os.getenv("PATH_") or ""):gmatch("[^;]+") do steps[#steps + 1] = s end
local every = tonumber(os.getenv("SNAPEVERY") or "30")
local tail = tonumber(os.getenv("TAIL") or "120")
if cpu.debug then
  cpu.debug:bpset(0xe060, "1", 'logerror "F %02x%02x ret=%04x m4=%02x m5=%02x m6=%02x\\n",b@20f9,b@20f8,w@(2101+s)+1,mpr4,mpr5,mpr6 ; go')
  cpu.debug:bpset(0x94ee, "mpr4==6d", 'logerror "P ba=%02x m5=%02x m6=%02x ret=%04x\\n",b@20ba,mpr5,mpr6,w@(2101+s)+1 ; go')
  cpu.debug:bpset(0x94f1, "mpr4==6d", 'logerror "Q ptr=%04x\\n",w@20d0 ; go')
  if os.getenv("BPADDR") then   -- one extra breakpoint: BPADDR (hex), BPCOND, BPACT
    cpu.debug:bpset(tonumber(os.getenv("BPADDR"), 16), os.getenv("BPCOND") or "1", os.getenv("BPACT") .. " ; go")
  end
  if os.getenv("WPADDR") then   -- one watchpoint: WPADDR (hex, physical), WPLEN, WPMODE r/w; logs PC and banks
    cpu.debug:wpset(sp, os.getenv("WPMODE") or "r", tonumber(os.getenv("WPADDR"), 16), tonumber(os.getenv("WPLEN") or "1"), "1", 'logerror "W pc=%04x m2=%02x m3=%02x m4=%02x m5=%02x m6=%02x\\n",pc,mpr2,mpr3,mpr4,mpr5,mpr6 ; go')
  end
  cpu.debug:bpset(0x8b45, "mpr4==6c",'logerror "G %02x%02x be=%02x buf=%04x c3=%02x m2=%02x m3=%02x m5=%02x m6=%02x r1=%04x\\n",b@20c5,b@20c4,b@20be,w@20c6,b@20c3,mpr2,mpr3,mpr5,mpr6,w@(2101+s)+1 ; go')
end
-- The page wait ($9543, bank 0x6D) prints to the debugger console; Lua counts the lines.
local dbg = m.debugger
if cpu.debug then cpu.debug:bpset(0x9543, "mpr4==6d", 'printf "W" ; go') end
local seen = 0
local log = io.open("nav.log", "w")
local function pos() return sp:read_u8(0x1f0042) + 256 * sp:read_u8(0x1f0043), sp:read_u8(0x1f0044) + 256 * sp:read_u8(0x1f0045) end
local waiting, pwait, pidle = false, 0, 0
local n, si, left, doneAt, stuck, lastp, steptime = 0, 1, nil, nil, 0, nil, nil
local function release() for _, fld in pairs(f) do fld:set_value(0) end end
emu.register_frame_done(function()
  n = n + 1
  if os.getenv("STATE") == "boot" then  -- no state: replay explore.lua's boot inputs to the room
    if n < 31000 then
      release()
      if (n >= 600 and n < 606) or (n >= 3600 and n < 3606) then f.N:set_value(1) end
      if n > 4000 and n < 30400 and n % 300 < 5 then f.I:set_value(1) end
      if n % 1000 == 0 then log:write(string.format("boot %d\n", n)); log:flush() end
      return
    end
  elseif n == 2 then m:load(os.getenv("STATE") or "hub") return end
  if n == tonumber(os.getenv("POKEAT") or "3") and os.getenv("POKE") then
    -- POKE file: lines "<physical address hex> <bytes hex>", written after the state loads.
    for line in io.lines(os.getenv("POKE")) do
      local a, hex = line:match("^(%x+) (%x+)$")
      if a then
        a = tonumber(a, 16)
        for k = 1, #hex, 2 do sp:write_u8(a + (k - 1) // 2, tonumber(hex:sub(k, k + 1), 16)) end
      end
    end
  end
  if n == tonumber(os.getenv("POKEAT") or "3") and os.getenv("VPOKE") then
    -- VPOKE: "<VRAM word address hex> <bytes hex>", written through the VDC (MAWR, VWR).
    local a, hex = os.getenv("VPOKE"):match("^(%x+) (%x+)$")
    a = tonumber(a, 16)
    sp:write_u8(0x1FE000, 0); sp:write_u8(0x1FE002, a & 0xFF); sp:write_u8(0x1FE003, a >> 8)
    sp:write_u8(0x1FE000, 2)
    for k = 1, #hex, 4 do
      sp:write_u8(0x1FE002, tonumber(hex:sub(k, k + 1), 16)); sp:write_u8(0x1FE003, tonumber(hex:sub(k + 2, k + 3), 16))
    end
  end
  if n < 4 then return end
  release()
  local lines = dbg and #dbg.consolelog or 0
  waiting = lines > seen
  if os.getenv("PADLOG") then log:write(string.format("pad %d %d\n", n, lines - seen)) end
  seen = lines
  local x, y = pos()
  if n % every == 0 then scr:snapshot(string.format("n%05d.png", n)) end
  if n == tonumber(os.getenv("VRAMAT") or "-1") then  -- VRAMAT: write VRAM to vram.bin and exit (reading disturbs the VDC)
    local fh = io.open("vram.bin", "wb")
    sp:write_u8(0x1FE000, 1); sp:write_u8(0x1FE002, 0); sp:write_u8(0x1FE003, 0)
    sp:write_u8(0x1FE000, 2)
    for i = 0, 0x7FFF do fh:write(string.char(sp:read_u8(0x1FE002), sp:read_u8(0x1FE003))) end
    fh:close(); log:close(); m:exit(); return
  end
  if n == tonumber(os.getenv("RAMAT") or "-1") then  -- RAMAT: write work RAM to ram.bin
    local fh = io.open("ram.bin", "wb")
    for a = tonumber(os.getenv("RAMLO") or "1f0000", 16), tonumber(os.getenv("RAMHI") or "1f1fff", 16) do fh:write(string.char(sp:read_u8(a))) end
    fh:close()
  end
  if dbg and n == tonumber(os.getenv("TRACEAT") or "-1") then  -- TRACEAT..TRACEEND: CPU trace to trace.log
    dbg:command('trace trace.log,maincpu,noloop,{tracelog "%02x %02x%02x%02x %02x ",mpr2,mpr3,mpr4,mpr5,s}')
  end
  if dbg and n == tonumber(os.getenv("TRACEEND") or "-1") then dbg:command("trace off,maincpu") end
  if os.getenv("ERRLOG") then  -- ERRLOG: size of MAME's error.log each frame (finds when warnings start)
    local fh = io.open("error.log", "r")
    if fh then log:write(string.format("err %d %d\n", n, fh:seek("end"))); fh:close() end
  end
  if os.getenv("MPRLOG") then  -- MPRLOG: MPR0-7 each frame
    local t = {}
    for k = 0, 7 do t[#t + 1] = string.format("%02x", cpu.state["MPR" .. k].value) end
    log:write(string.format("mpr %d %s pc=%04x\n", n, table.concat(t, " "), cpu.state["PC"].value))
  end
  if os.getenv("ZPLOG") then
    log:write(string.format("z %d trg=%02x pc=%04x\n", n, sp:read_u8(0x1f002d), cpu.state["PC"].value))
  end
  if n % 10 == 0 then log:write(string.format("%d %d %d step %d\n", n, x, y, si)); log:flush() end
  local st = steps[si]
  if not st then
    doneAt = doneAt or n
    if n >= doneAt + tail then
      if os.getenv("SAVEAS") then m:save(os.getenv("SAVEAS")) end
      log:close(); m:exit()
    end
    return
  end
  local tx, ty = st:match("^(%d+),(%d+)$")
  if tx then
    tx, ty = tonumber(tx), tonumber(ty)
    local p = x .. "," .. y
    if p == lastp then stuck = stuck + 1 else stuck = 0 end
    lastp = p
    steptime = (steptime or 0) + 1
    if (x == tx and y == ty) or stuck > 30 or steptime > 400 then
      steptime = nil
      log:write(string.format("%d reached/stuck at %d %d for %s\n", n, x, y, st)); si = si + 1; stuck = 0
      return
    end
    if x < tx then f.R:set_value(1) elseif x > tx then f.L:set_value(1)
    elseif y < ty then f.D:set_value(1) elseif y > ty then f.U:set_value(1) end
    return
  end
  local k, v = st:match("^(%a)(%d+)$")
  left = left or tonumber(v)
  if k == "P" then  -- Pn: answer n page waits of the map printer ($9543) with I, then go on
    if waiting then
      pwait = pwait + 1
      if pwait > 8 and pwait <= 12 then f.I:set_value(1) end
      if pwait == 9 then left = left - 1; log:write(string.format("%d page\n", n)) end
      pidle = 0
    else pwait = 0; pidle = pidle + 1 end
    if left <= 0 or pidle > 600 then si = si + 1; left = nil; pidle = 0 end
    return
  end
  if k ~= "W" then f[k]:set_value(1) end
  left = left - 1
  if left <= 0 then si = si + 1; left = nil end
end)
