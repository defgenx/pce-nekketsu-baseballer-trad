-- cut.lua inputs; every EVERY frames from FROM to STOP log, per sample: tiles 0x80-0x7FF
-- that are all zero (16-tile groups), 64-wide BAT rows whose 32 visible entries differ,
-- BG palettes in use and empty 2 KiB blocks of CD RAM. VRAM is read through the ports; the register
-- select is restored from the BIOS copy at $F7.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local b1, run = P.fields["P1 Button I"], P.fields["P1 Run"]
local FROM = tonumber(os.getenv("FROM") or "4500")
local STOP = tonumber(os.getenv("STOP") or "28000")
local EVERY = tonumber(os.getenv("EVERY") or "60")
local QUIET = 4900
local cdram = m.memory.shares[":cd_ram"]
local log = io.open(os.getenv("OUT") or "survey.txt", "w")
local n = 0
local function sample()
  sp:write_u8(0x1fe000, 1); sp:write_u8(0x1fe002, 0); sp:write_u8(0x1fe003, 0)
  sp:write_u8(0x1fe000, 2)
  local v = {}
  for i = 0, 0x7fff do
    local a = sp:read_u8(0x1fe002); local b = sp:read_u8(0x1fe003)
    v[i] = a | (b << 8)
  end
  sp:write_u8(0x1fe000, sp:read_u8(0x1f0000 + 0xf7))
  local free = {}
  for g = 0x08, 0x7f do
    local z = true
    for w = g * 256, g * 256 + 255 do if v[w] ~= 0 then z = false break end end
    free[#free + 1] = z and "0" or "x"
  end
  local rows, pals = {}, {}
  for r = 0, 31 do
    local any = false
    local e0 = v[r * 64]
    for c = 0, 31 do
      local e = v[r * 64 + c]
      if e ~= e0 then any = true end
      pals[e >> 12] = true
    end
    rows[#rows + 1] = any and "#" or "."
  end
  local pl = {}
  for p = 0, 15 do pl[#pl + 1] = pals[p] and string.format("%x", p) or "." end
  local cz = {}
  for blk = 0, 31 do
    local z = true
    for i = blk * 2048, blk * 2048 + 2047, 64 do if cdram:read_u8(i) ~= 0 then z = false break end end
    cz[#cz + 1] = z and "0" or "x"
  end
  log:write(string.format("f=%d free=%s rows=%s pal=%s cd=%s\n", n, table.concat(free), table.concat(rows), table.concat(pl), table.concat(cz)))
  log:flush()
end
emu.register_frame_done(function()
  n = n + 1
  local r = (n >= 600 and n < 606) or (n >= 3600 and n < 3606)
  local i1 = (n > 4000 and n < QUIET and n % 300 < 5)
  run:set_value(r and 1 or 0); b1:set_value(i1 and 1 or 0)
  if n >= FROM and n % EVERY == 0 then sample() end
  if n == STOP then log:close(); m:exit() end
end)
