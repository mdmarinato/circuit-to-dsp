ardour { type = "dsp", name = "C2D Numeric Sink", description = "In-memory Dummy backend probe", license="MIT" }
function dsp_ioconfig () return {{ audio_in=1, audio_out=1 }} end
function dsp_params ()
  return {
    {type="output",name="Low",min=-2,max=2},
    {type="output",name="High",min=-2,max=2},
    {type="output",name="Checked samples",min=0,max=1000000}
  }
end
local total=0
function dsp_run(ins, outs, n)
  local ib=ins[1]:array()
  local ob=outs[1]:array()
  local low,high=ib[1],ib[1]
  local valid=true
  for i=1,n do
    local v=ib[i]
    if v~=v or math.abs(v)>2 then valid=false end
    low=math.min(low,v)
    high=math.max(high,v)
    ob[i]=0
  end
  total=total+n
  local cp=CtrlPorts:array()
  cp[3]=-total
  cp[1]=valid and low or -2
  cp[2]=high
  cp[3]=total
end
