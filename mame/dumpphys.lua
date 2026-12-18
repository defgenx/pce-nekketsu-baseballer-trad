-- Load STATE, run N frames (pressing Run at frame RUNAT if set), dump physical banks
-- 0x68-0x87 to phys.bin and the MPR registers to mpr.txt.
local m = manager.machine
local cpu = m.devices[":maincpu"]
local sp = cpu.spaces["program"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local run = P.fields["P1 Run"]
local n, N = 0, tonumber(os.getenv("N") or "60")
local RUNAT = tonumber(os.getenv("RUNAT") or "-1")
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) end
  run:set_value((n >= RUNAT and n < RUNAT + 5) and 1 or 0)
  if n == N then
    local f = io.open("phys.bin", "wb")
    for a = 0x68 * 0x2000, 0x88 * 0x2000 - 1 do f:write(string.char(sp:read_u8(a))) end
    f:close()
    m:exit()
  end
end)
