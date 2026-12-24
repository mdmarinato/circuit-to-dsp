-- The host UID is metadata; confirm the active Linux mapping matches our file.
local path = assert(os.getenv("C2D_MODULE_PATH"))
local device = assert(os.getenv("C2D_MODULE_DEVICE"))
local inode = assert(os.getenv("C2D_MODULE_INODE"))
local digest = assert(os.getenv("C2D_MODULE_SHA256"))
local function strip_zeroes(s)
    return s:match("^0*(.+)$")
end

local maps = assert(io.open("/proc/self/maps", "r"))
local matched = false
for line in maps:lines() do
    local major, minor, entry_inode, entry_path =
        line:match("^%x+%-%x+%s+r.xp%s+%x+%s+(%x+):(%x+)%s+(%d+)%s+(.+)$")
    if entry_path == path and entry_inode == inode
        and strip_zeroes(major) .. ":" .. strip_zeroes(minor) == device then
        matched = true
        break
    end
end
maps:close()
assert(matched, "Staged VST3 executable mapping was not found in Ardour")
print("VST3_MODULE_MAPPED " .. digest)
