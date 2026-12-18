-- Print memory shares, regions and banks MAME exposes, then exit.
local m = manager.machine
local n = 0
emu.register_frame_done(function()
  n = n + 1
  if n == 3 then
    for k, v in pairs(m.memory.shares) do print("SHARE " .. k .. " " .. v.size) end
    for k, v in pairs(m.memory.regions) do print("REGION " .. k .. " " .. v.size) end
    m:exit()
  end
end)
