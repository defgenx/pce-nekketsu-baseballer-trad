local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local scr = m.screens[":screen"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local run, b1 = P.fields["P1 Run"], P.fields["P1 Button I"]
local out = io.open("chars.log","w")
local n=0; local last=-1
local total=tonumber(os.getenv("FRAMES") or "16000")
emu.register_frame_done(function()
  n=n+1
  local r = (n>=600 and n<606) or (n>=3600 and n<3606)
  local b = (n>4000 and n%300<5)
  run:set_value(r and 1 or 0); b1:set_value(b and 1 or 0)
  local v = sp:read_u8(0x1f067e)*256+sp:read_u8(0x1f067f)
  if v~=last then last=v; out:write(string.format("%d %04x\n",n,v)); out:flush() end
  if n%300==0 and n>=3300 then scr:snapshot(string.format("p%05d.png", n)) end
  if n>=total then out:close(); m:exit() end
end)
