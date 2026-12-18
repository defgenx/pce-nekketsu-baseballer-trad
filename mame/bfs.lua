-- Breadth-first walk over a map from STATE: one save state per reached position, each
-- expanded in four directions. Stops when the script bank ($2739) changes or the hero
-- jumps (map transition), saving that state as "bfs_exit". Logs to bfs.log.
local m = manager.machine
local sp = m.devices[":maincpu"].spaces["program"]
local D = m.ioport.ports[":ctrl:joypad2:DIRECTION"]
local names = {"P1 Up", "P1 Right", "P1 Down", "P1 Left"}
local HOLD = tonumber(os.getenv("HOLD") or "12")
local MAXN = tonumber(os.getenv("MAXN") or "400")
local log = io.open("bfs.log", "w")
local function pos() return sp:read_u16(0x1f0042), sp:read_u16(0x1f0044) end
local function press(h) for i = 1, 4 do D.fields[names[i]]:set_value(i == h and 1 or 0) end end

local queue, seen, qi, count = {}, {}, 1, 0
local cur, dir, phase, t, bank0, from = nil, 0, "start", 0, nil, nil
local function key(x, y) return x .. "_" .. y end

emu.register_frame_done(function()
  t = t + 1
  if phase == "start" then
    if t == 2 then m:load(os.getenv("STATE") or "hub") end
    if t == 60 then
      local x, y = pos()
      bank0 = sp:read_u8(0x1f0739)
      seen[key(x, y)] = true
      m:save("bfs_" .. key(x, y))
      queue[1] = {x = x, y = y, path = ""}
      phase, t = "next", 0
    end
    return
  end
  if phase == "next" then
    if dir == 0 or dir == 4 then
      if qi > #queue or count >= MAXN then
        log:write("done, visited " .. count .. "\n"); log:close(); m:exit(); return
      end
      cur = queue[qi]; qi = qi + 1; dir = 0; count = count + 1
    end
    dir = dir + 1
    m:load("bfs_" .. key(cur.x, cur.y))
    phase, t = "hold", 0
    return
  end
  if phase == "hold" then
    if t < 3 then press(0) return end
    if t < 3 + HOLD then press(dir) return end
    press(0)
    if t < 3 + HOLD + 20 then return end
    local x, y = pos()
    local bank = sp:read_u8(0x1f0739)
    local jump = math.abs(x - cur.x) + math.abs(y - cur.y) > 32
    local p = cur.path .. string.sub("URDL", dir, dir)
    if bank ~= bank0 or jump then
      log:write(string.format("EXIT from %d,%d dir %d -> %d,%d bank %02x path %s\n", cur.x, cur.y, dir, x, y, bank, p))
      m:save("bfs_exit"); log:close()
      phase = "quit"; t = 0
      return
    end
    if not seen[key(x, y)] then
      seen[key(x, y)] = true
      m:save("bfs_" .. key(x, y))
      queue[#queue + 1] = {x = x, y = y, path = p}
      log:write(string.format("%d,%d via %s\n", x, y, p)); log:flush()
    end
    phase = "next"
    return
  end
  if phase == "quit" and t > 10 then m:exit() end
end)
