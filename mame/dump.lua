local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local run, b1 = P.fields["P1 Run"], P.fields["P1 Button I"]
local at = {}
for s in (os.getenv("AT") or "600,3000,6000,9000,12000"):gmatch("%d+") do at[tonumber(s)]=true end
local total = tonumber(os.getenv("FRAMES") or "12100")
local n=0
local function dump(name, lo, hi)
  local f=io.open(name,"wb")
  for a=lo,hi-1 do f:write(string.char(sp:read_u8(a))) end
  f:close()
end
emu.register_frame_done(function()
  n=n+1
  local ph=n%60
  run:set_value((n>400 and ph<4 and (n//60)%2==0) and 1 or 0)
  b1:set_value((n>400 and ph<4 and (n//60)%2==1) and 1 or 0)
  if at[n] then
    dump(string.format("dumps/ssc_%d.bin",n),0x0d0000,0x100000)
    dump(string.format("dumps/cdram_%d.bin",n),0x100000,0x110000)
    dump(string.format("dumps/wram_%d.bin",n),0x1f0000,0x1f2000)
  end
  if n>=total then m:exit() end
end)
