-- Test-only numeric probe in Ardour Dummy. The sink zeros the track output.
local mode = assert(os.getenv("C2D_NUMERIC_MODE"))
local phase = assert(os.getenv("C2D_NUMERIC_PHASE"))
local rate = assert(tonumber(os.getenv("C2D_NUMERIC_RATE")))
local folder = assert(os.getenv("C2D_SESSION_ROOT"))
local id = assert(os.getenv("C2D_VST_ID"))
assert(mode == "active" or mode == "host-bypass")
assert(phase == "save" or phase == "reopen")

local session
if phase == "save" then
    session = assert(create_session(folder, "leveler", rate))
    session:new_audio_track(1, 1, nil, 1, "LevelerProbe",
        ARDOUR.PresentationInfo.max_order, ARDOUR.TrackMode.Normal, true, true)
else
    session = assert(load_session(folder, "leveler"))
end
assert(session:nominal_sample_rate() == rate and session:sample_rate() == rate)
local route = session:route_by_name("LevelerProbe")
assert(not route:isnil())

local function add(name, plugin_type, index)
    local p = ARDOUR.LuaAPI.new_plugin(session, name, plugin_type, "")
    assert(not p:isnil(), "Cannot load " .. name)
    assert(route:add_processor_by_index(p, index, nil, true) == 0)
end

if phase == "save" then
    add("C2D Numeric Source", ARDOUR.PluginType.Lua, 0)
    add(id, ARDOUR.PluginType.VST3, 1)
    add("C2D Numeric Sink", ARDOUR.PluginType.Lua, 2)
end
local source, proc, sink = route:nth_plugin(0), route:nth_plugin(1), route:nth_plugin(2)
assert(source:name() == "C2D Numeric Source" and sink:name() == "C2D Numeric Sink")
local insert = proc:to_insert()
local plugin = insert:plugin(0)
assert(plugin:unique_id() == id)
dofile(assert(os.getenv("C2D_MODULE_CHECK")))
local active = mode == "active"
if phase == "save" then
    assert(insert:enabled(), "New insert must start enabled")
else
    assert(insert:enabled() == active, "Incorrect reopened host enable state")
end

local expected = {["Input gain"] = 0.75, ["Output gain"] = 0.625, Wet = 0.5}
local found = 0
for i=0,plugin:parameter_count()-1 do
    local control, valid = plugin:nth_parameter(i)
    local want = valid and expected[plugin:parameter_label(control)]
    if want then
        if phase == "save" then assert(ARDOUR.LuaAPI.set_processor_param(proc, i, want)) end
        local actual, ok = ARDOUR.LuaAPI.get_processor_param(proc, i)
        assert(ok and math.abs(actual - want) < 1e-5, "Control mismatch")
        found = found + 1
    end
end
assert(found == 3, "Expected all three controls")

local transition = ARDOUR.TransportRequestSource.TRS_UI
if phase == "save" and not active then
    -- In this Ardour pilot, changing parameters on the disabled insert left stale VST3 state.
    -- Let the enabled insert process first so the saved plugin state is current.
    local before = session:transport_sample()
    session:request_roll(transition)
    sleep(0.35)
    assert(session:transport_sample() - before >= 8192, "Parameter priming did not run")
    session:request_stop(false, false, transition)
    sleep(0.15)
    insert:enable(false)
end
assert(insert:enabled() == active, "Incorrect host enable state")
local start = session:transport_sample()
session:request_roll(transition)
sleep(0.55)
assert(session:transport_sample() - start >= 8192, "Dummy transport did not advance enough")
local meter = sink:to_insert():plugin(0)
assert(meter:parameter_count() == 5)
-- Read the latest complete block's bounds off the processing thread.
local checked1, lo, hi, frames, mismatches, checked2
for _=1,16 do
    checked1 = meter:get_parameter(2)
    lo, hi = meter:get_parameter(0), meter:get_parameter(1)
    frames, mismatches = meter:get_parameter(3), meter:get_parameter(4)
    checked2 = meter:get_parameter(2)
    if checked1 == checked2 and checked2 >= 8192 then break end
end
assert(checked1 == checked2 and checked2 >= 8192, "No stable numeric block")
session:request_stop(false, false, transition)
sleep(0.15)
if phase == "save" then assert(session:save_state("") == 0) end
meter, plugin, insert, source, proc, sink, route, session = nil,nil,nil,nil,nil,nil,nil,nil
collectgarbage()
close_session()
local report = string.format("C2D_NUMERIC %s %s %d %d %.9f %.9f", phase, mode, rate, checked2, lo, hi)
if os.getenv("C2D_NUMERIC_PATTERN") == "1" then
    report = report .. string.format(" %d %d", frames, mismatches)
end
print(report)
