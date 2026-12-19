-- cut.lua inputs; from FROM to STOP, write one line per frame to band.txt: frame, white
-- pixels and other non-black pixels in the subtitle rows (screen rows 190-225, sampled).
local m = manager.machine
local scr = m.screens[":screen"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local b1, run = P.fields["P1 Button I"], P.fields["P1 Run"]
local FROM = tonumber(os.getenv("FROM") or "4000")
local STOP = tonumber(os.getenv("STOP") or "26200")
local QUIET = tonumber(os.getenv("QUIET") or "4900")
local f = io.open("band.txt", "w")
local n = 0
emu.register_frame_done(function()
  n = n + 1
  local r = (n > 1200 and n < 1206) or (n > 1500 and n < 1506) or (n > 1900 and n < 1906)
  local i1 = (n > 4000 and n < QUIET and n % 300 < 5)
  run:set_value(r and 1 or 0); b1:set_value(i1 and 1 or 0)
  if n >= FROM then
    local px, w, h = scr:pixels()
    local white, col = 0, 0
    for y = 190, 225, 2 do
      local row = y * w * 4
      for x = 0, w - 1, 4 do
        local b, g, rr = string.byte(px, row + x * 4 + 1, row + x * 4 + 3)
        local lo, hi = math.min(b, g, rr), math.max(b, g, rr)
        if lo > 200 then white = white + 1 elseif hi >= 40 then col = col + 1 end
      end
    end
    f:write(n, " ", white, " ", col, "\n")
  end
  if n >= STOP then f:close(); m:exit() end
end)
