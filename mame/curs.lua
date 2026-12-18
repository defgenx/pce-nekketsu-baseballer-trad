-- Load STATE, open the field menu, dump work RAM, move the cursor down, dump again.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local B = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local D = m.ioport.ports[":ctrl:joypad2:DIRECTION"]
local I, Dn = B.fields["P1 Button I"], D.fields["P1 Down"]
local n = 0
local function dump(name)
  local f = io.open(name, "wb")
  for a = 0x1f0000, 0x1f1fff do f:write(string.char(sp:read_u8(a))) end
  f:close()
end
emu.register_frame_done(function()
  n = n + 1
  if n == 2 then m:load(os.getenv("STATE")) return end
  I:set_value((n >= 62 and n < 66) and 1 or 0)
  Dn:set_value((n >= 142 and n < 146) and 1 or 0)
  if n == 130 then dump("r1.bin"); m.screens[":screen"]:snapshot("a.png") end
  if n == 210 then dump("r2.bin"); m.screens[":screen"]:snapshot("b.png") end
  if n == 215 then m:exit() end
end)
