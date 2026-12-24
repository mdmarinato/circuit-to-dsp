ardour { type = "dsp", name = "C2D Numeric Source", description = "In-memory Dummy backend probe", license="MIT" }
function dsp_ioconfig () return {{ audio_in=1, audio_out=1 }} end
function dsp_run(ins, outs, n)
  local ob = outs[1]:array()
  for i=1,n do ob[i] = 0.5 end
end
