ardour { type = "dsp", name = "C2D Numeric Sink", description = "In-memory Dummy backend probe", license="MIT" }
function dsp_ioconfig () return {{ audio_in=1, audio_out=1 }} end
function dsp_params ()
  return {
    {type="output",name="Low",min=-2,max=2},
    {type="output",name="High",min=-2,max=2},
    {type="output",name="Checked samples",min=0,max=1000000},
    {type="output",name="Block frames",min=0,max=8192},
    {type="output",name="Mismatches",min=0,max=8192}
  }
end
local total=0
local pattern=false -- C2D_PATTERN
-- Independent signed sequence oracle; the source is not consulted at runtime.
local sequence={-0.5, 0.125, 0.5, -0.25, 0, 0.375, -0.125, 0.25}
function dsp_run(ins, outs, n)
  local ib=ins[1]:array()
  local ob=outs[1]:array()
  local low,high=ib[1],ib[1]
  local valid=true
  local mismatches=0
  for i=1,n do
    local v=ib[i]
    if v~=v or math.abs(v)>2 then valid=false end
    low=math.min(low,v)
    high=math.max(high,v)
    if pattern and v~=sequence[(i-1)%8+1] then mismatches=mismatches+1 end
    ob[i]=0
  end
  total=total+n
  local cp=CtrlPorts:array()
  cp[3]=-total
  cp[1]=valid and low or -2
  cp[2]=high
  cp[4]=n
  cp[5]=mismatches
  cp[3]=total
end
