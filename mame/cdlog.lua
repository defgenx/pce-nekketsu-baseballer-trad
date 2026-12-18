local m = manager.machine
local cpu = m.devices[":maincpu"]
local sp = cpu.spaces["program"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local run, b1 = P.fields["P1 Run"], P.fields["P1 Button I"]
local total = tonumber(os.getenv("FRAMES") or "14000")
local out = io.open("cdlog.txt","w")
local n=0
local last=""
sp:install_write_tap(0x1ff800,0x1ff80f,"cdio",function(off,data,mask)
  out:write(string.format("f=%d pc=%04x w[%04x]=%02x\n",n,cpu.state["PC"].value,off,data)); out:flush()
end)
-- zero page $F8-$FF lives at logical $20F8-$20FF (RAM bank MPR1)
sp:install_write_tap(0x1f00f8,0x1f00ff,"cdparams",function(off,data,mask)
  local t={}
  for a=0x1f00f8,0x1f00ff do t[#t+1]=string.format("%02x",sp:read_u8(a)) end
  local s=table.concat(t," ")
  if s~=last then
    last=s
    out:write(string.format("f=%d pc=%04x zp[f8..ff]=%s\n",n,cpu.state["PC"].value,s)); out:flush()
  end
end)
emu.register_frame_done(function()
  n=n+1
  local ph=n%60
  run:set_value((n>400 and ph<4 and (n//60)%2==0) and 1 or 0)
  b1:set_value((n>400 and ph<4 and (n//60)%2==1) and 1 or 0)
  if n>=total then out:close(); m:exit() end
end)
