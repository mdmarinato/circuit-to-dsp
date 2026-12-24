-- Test the host-visible control only, with an empty track and Dummy transport.
local root = assert(os.getenv("C2D_SESSION_ROOT"))
local mode = assert(os.getenv("C2D_ENVELOPE_MODE"))
assert(mode == "Save" or mode == "Play" or mode == "Off")
local uid = assert(os.getenv("C2D_VST_ID"))
local session, route, processor
if mode == "Save" then
    session = assert(create_session(root, "leveler", 48000))
    session:new_audio_track(1, 1, nil, 1, "WetEnvelope",
        ARDOUR.PresentationInfo.max_order, ARDOUR.TrackMode.Normal, false, false)
    route = session:route_by_name("WetEnvelope")
    assert(not route:isnil())
    processor = ARDOUR.LuaAPI.new_plugin(session, uid, ARDOUR.PluginType.VST3, "")
    assert(not processor:isnil())
    assert(route:add_processor_by_index(processor, 0, nil, true) == 0)
else
    session = assert(load_session(root, "leveler"))
    route = session:route_by_name("WetEnvelope")
    assert(not route:isnil())
    processor = route:nth_plugin(0)
    assert(not processor:isnil())
end
assert(session:nominal_sample_rate() == 48000)
local plugin = processor:to_insert():plugin(0)
assert(plugin:unique_id() == uid)
if os.getenv("C2D_MODULE_CHECK") then
    dofile(assert(os.getenv("C2D_MODULE_CHECK")))
end
local wet, control_id
for index = 0, plugin:parameter_count() - 1 do
    local parameter, found = plugin:nth_parameter(index)
    if found and plugin:parameter_label(parameter) == "Wet" then
        wet, control_id = index, parameter
        break
    end
end
assert(wet ~= nil)
local lane, list, descriptor = ARDOUR.LuaAPI.plugin_automation(processor, wet)
local control
if mode == "Save" then
    assert(list:editor_add(Temporal.timepos_t(0), 0.25, false))
    assert(list:editor_add(Temporal.timepos_t(2400), 0.75, false))
    assert(session:save_state("") == 0)
else
    assert(list:eval(Temporal.timepos_t(0)) == 0.25)
    assert(list:eval(Temporal.timepos_t(1200)) == 0.5)
    assert(list:eval(Temporal.timepos_t(2400)) == 0.75)
    assert(session:transport_sample() == 0)
    local key = Evoral.Parameter(ARDOUR.AutomationType.PluginAutomation, 0, control_id)
    control = processor:to_automatable():automation_control(key, false)
    assert(not control:isnil())
    local state = ARDOUR.AutoState[mode]
    control:set_automation_state(state)
    assert(control:automation_state() == state)
    local ui = ARDOUR.TransportRequestSource.TRS_UI
    session:request_roll(ui)
    local seen, cursor = {}, 0
    local probes = {[1024] = true, [2048] = true, [3072] = true}
    local deadline = ARDOUR.LuaAPI.monotonic_time() + 2000000
    while cursor <= 4096 and ARDOUR.LuaAPI.monotonic_time() < deadline do
        cursor = session:transport_sample()
        if probes[cursor] and not seen[cursor] then
            local control_value = control:get_value()
            local plugin_value, plugin_ok = ARDOUR.LuaAPI.get_processor_param(processor, wet)
            -- The 8.12 binding returns {processor, parameter ordinal, ok}.
            if type(plugin_ok) == "table" then
                assert(plugin_ok[2] == wet, "wrong VST3 parameter read")
                plugin_ok = plugin_ok[3]
            end
            assert(plugin_ok == true, "VST3 host parameter read failed")
            if session:transport_sample() == cursor then
                print(string.format("WET_TRACE %d %.9f %.9f", cursor, control_value, plugin_value))
                seen[cursor] = true
            end
        end
        ARDOUR.LuaAPI.usleep(500)
    end
    session:request_stop(false, false, ui)
    sleep(0.15)
    assert(cursor > 4096, "Dummy transport did not complete")
    for frame in pairs(probes) do
        assert(seen[frame], "missed required 1024-frame Dummy probe: " .. frame)
    end
end
session, route, processor, plugin, lane, list, descriptor, control =
    nil, nil, nil, nil, nil, nil, nil, nil
collectgarbage()
close_session()
print(string.format("WET_ENVELOPE %s %s 48000", mode, uid))
