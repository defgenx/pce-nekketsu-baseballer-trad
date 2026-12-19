-- play_boot.lua: for play.sh. Replays nav.lua's boot inputs at full speed up to the hero's
-- room (frame 31000), then gives the pad back at normal speed.
local m = manager.machine
local B = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local run, b1 = B.fields["P1 Run"], B.fields["P1 Button I"]
local n = 0
m.video.throttled = false
emu.register_frame_done(function()
  n = n + 1
  if n > 31000 then return end
  run:set_value(0); b1:set_value(0)
  if n == 31000 then
    pcall(function() run:clear_value(); b1:clear_value() end)
    m.video.throttled = true
    return
  end
  if (n >= 600 and n < 606) or (n >= 3600 and n < 3606) then run:set_value(1) end
  if n > 4000 and n < 30400 and n % 300 < 5 then b1:set_value(1) end
end)
