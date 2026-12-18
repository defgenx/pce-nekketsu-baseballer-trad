-- cut.lua plus a log of System Card CD/ADPCM calls (frame, args _al.._dh).
local m = manager.machine
local cpu = m.devices[":maincpu"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local b1, run = P.fields["P1 Button I"], P.fields["P1 Run"]
local STOP = tonumber(os.getenv("STOP") or "31000")
local QUIET = tonumber(os.getenv("QUIET") or "4900")
local n = 0
local calls = {["e00f"]="CD_READ",["e018"]="CD_PLAY",["e01e"]="CD_PAUSE",["e033"]="AD_TRANS",["e036"]="AD_READ",["e03c"]="AD_PLAY",["e03f"]="AD_CPLAY",["e042"]="AD_STOP"}
local set = false
emu.register_frame_done(function()
  n = n + 1
  if not set then
    set = true
    for a, name in pairs(calls) do
      cpu.debug:bpset(tonumber(a, 16), "", 'logerror "' .. name .. ' f=%d al..dh=%02x %02x %02x %02x %02x %02x %02x %02x\\n", frame, b@20f8, b@20f9, b@20fa, b@20fb, b@20fc, b@20fd, b@20fe, b@20ff ; go')
    end
  end
  local r = (n >= 600 and n < 606) or (n >= 3600 and n < 3606)
  local i1 = (n > 4000 and n < QUIET and n % 300 < 5)
  run:set_value(r and 1 or 0); b1:set_value(i1 and 1 or 0)
  if n == STOP then m:exit() end
end)
