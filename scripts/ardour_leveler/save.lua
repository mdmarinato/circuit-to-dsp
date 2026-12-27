local session = assert(create_session(assert(os.getenv("C2D_SESSION_ROOT")), "leveler", 48000))
assert(session:nominal_sample_rate() == 48000)
session:new_audio_track(1, 1, nil, 1, "LevelerProbe", ARDOUR.PresentationInfo.max_order, ARDOUR.TrackMode.Normal, true, true)
local route = session:route_by_name("LevelerProbe")
assert(not route:isnil())
local id = assert(os.getenv("C2D_VST_ID"))
local p = ARDOUR.LuaAPI.new_plugin(session,id,ARDOUR.PluginType.VST3,"")
assert(not p:isnil(), "expected exact VST3")
assert(route:add_processor_by_index(p,0,nil,true)==0, "cannot insert")
local plugin = p:to_insert():plugin(0)
assert(plugin:unique_id()==id)
if os.getenv("C2D_MODULE_CHECK") then
    dofile(assert(os.getenv("C2D_MODULE_CHECK")))
end
local wet = nil
for i=0,plugin:parameter_count()-1 do
 local ctrl,found=plugin:nth_parameter(i)
 if found and plugin:parameter_label(ctrl)=="Wet" then wet=i; break end
end
assert(wet~=nil,"Wet parameter not identified")
assert(ARDOUR.LuaAPI.set_processor_param(p,wet,0.25))
local actual,ok=ARDOUR.LuaAPI.get_processor_param(p,wet)
assert(ok and math.abs(actual-0.25)<1e-5)
local source = ARDOUR.TransportRequestSource.TRS_UI
assert(source ~= nil)
local start = session:transport_sample()
session:request_roll(source)
sleep(0.4)
local finish = session:transport_sample()
assert(finish > start, "Dummy transport did not advance")
print("DUMMY_TRANSPORT_FRAMES " .. tostring(finish - start))
session:request_stop(false,false,source)
sleep(0.15)
assert(session:save_state("")==0)
plugin,p,route,session=nil,nil,nil,nil
collectgarbage()
close_session()
print("VST3_SAVED " .. id .. " Wet " .. string.format("%.2f", actual))
