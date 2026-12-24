local session = assert(load_session(assert(os.getenv("C2D_SESSION_ROOT")), "leveler"))
assert(session:nominal_sample_rate() == 48000)
local route = session:route_by_name("LevelerProbe")
assert(not route:isnil())
local id = assert(os.getenv("C2D_VST_ID"))
local p = route:nth_plugin(0)
assert(not p:isnil())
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
assert(wet~=nil)
local actual,ok=ARDOUR.LuaAPI.get_processor_param(p,wet)
assert(ok and math.abs(actual-0.25)<1e-5)
plugin,p,route,session=nil,nil,nil,nil
collectgarbage()
close_session()
print("VST3_REOPENED " .. id .. " Wet " .. string.format("%.2f", actual))
