ardour { type = "dsp", name = "C2D Numeric Source", description = "In-memory Dummy backend probe", license="MIT" }
function dsp_ioconfig () return {{ audio_in=1, audio_out=1 }} end
local pattern = false -- C2D_PATTERN
local sequence = {-0.5, 0.125, 0.5, -0.25, 0, 0.375, -0.125, 0.25}
function dsp_run(ins, outs, n)
  local ob = outs[1]:array()
  for i=1,n do ob[i] = pattern and sequence[(i-1)%8+1] or 0.5 end
end
