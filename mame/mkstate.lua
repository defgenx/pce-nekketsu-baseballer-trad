local m = manager.machine
local scr = m.screens[":screen"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local run, b1 = P.fields["P1 Run"], P.fields["P1 Button I"]
local n=0
local at=tonumber(os.getenv("AT") or "31000")
emu.register_frame_done(function()
  n=n+1
  local r = (n>=600 and n<606) or (n>=3600 and n<3606)
  local b = (n>4000 and n<at-600 and n%300<5)
  run:set_value(r and 1 or 0); b1:set_value(b and 1 or 0)
  if n==at then scr:snapshot("state_at.png"); m:save("hub") end
  if n==at+5 then m:exit() end
end)
