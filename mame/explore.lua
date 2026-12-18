-- Replays the boot inputs to gameplay (frame HUB), then walks and presses buttons,
-- logging every glyph code drawn through the $AB45 wrapper (bank 0x6C).
local m = manager.machine
local cpu = m.devices[":maincpu"]
local scr = m.screens[":screen"]
local P = m.ioport.ports[":ctrl:joypad2:BUTTONS"]
local D = m.ioport.ports[":ctrl:joypad2:DIRECTION"]
local b1, b2, run = P.fields["P1 Button I"], P.fields["P1 Button II"], P.fields["P1 Run"]
local up, down, left, right = D.fields["P1 Up"], D.fields["P1 Down"], D.fields["P1 Left"], D.fields["P1 Right"]
local HUB = 31000
local total = tonumber(os.getenv("FRAMES") or "40000")
local vdump = tonumber(os.getenv("VDUMP") or "")
if cpu.debug then
  cpu.debug:bpset(0x8b45, "mpr4==6c", 'logerror "G %02x%02x\\n",b@20c5,b@20c4 ; go')
end
local n=0
emu.register_frame_done(function()
  n=n+1
  local r = (n>=600 and n<606) or (n>=3600 and n<3606)
  local i1 = (n>4000 and n<HUB-600 and n%300<5)
  local u,dn,l,rt,i2 = false,false,false,false,false
  if n>=HUB then
    local t = n-HUB
    local ph = (t//120)%8
    u = (ph==0); rt = (ph==2); dn = (ph==4); l = (ph==6)
    i1 = (t%90<4)
    i2 = (t%400>=200 and t%400<204)
  end
  run:set_value(r and 1 or 0); b1:set_value(i1 and 1 or 0); b2:set_value(i2 and 1 or 0)
  up:set_value(u and 1 or 0); down:set_value(dn and 1 or 0); left:set_value(l and 1 or 0); right:set_value(rt and 1 or 0)
  if n>=HUB and n%300==0 then scr:snapshot(string.format("e%05d.png", n)) end
  if vdump and n==vdump then
    -- Read VRAM through the VDC (MARR=1, VRR=2); this disturbs the VDC, so exit after.
    local sp = cpu.spaces["program"]
    local f = io.open(string.format("vram_%05d.bin", n), "wb")
    sp:write_u8(0x1FE000, 1); sp:write_u8(0x1FE002, 0); sp:write_u8(0x1FE003, 0)
    sp:write_u8(0x1FE000, 2)
    for i = 0, 0x7FFF do
      local lo = sp:read_u8(0x1FE002); local hi = sp:read_u8(0x1FE003)
      f:write(string.char(lo, hi))
    end
    f:close()
    scr:snapshot(string.format("v%05d.png", n))
    m:exit()
  end
  if n>=total then m:exit() end
end)
