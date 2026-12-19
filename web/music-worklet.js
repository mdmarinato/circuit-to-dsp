import './live-kernels.js?v=0.8.0-rc.1';
import './dsp-core.js?v=0.8.0-rc.1';
import './performance.js?v=0.8.0-rc.1';

class CircuitPerformance extends AudioWorkletProcessor {
  constructor({processorOptions}) {
    super();
    this.engine=new PerformanceEngine(processorOptions);
    this.count=0;
    this.port.onmessage=({data})=>{
      if (data.stop) this.stopped=true;
      if (data.reference) this.engine.setReference(data.reference);
      if (data.config) this.engine.configure(data.config);
      if (data.controls) this.engine.controls=data.controls;
      if (data.record!==undefined) this.record=data.record;
    };
  }
  process(inputs,outputs) {
    if (this.stopped) return false;
    const out=outputs[0], size=out[0].length*this.engine.count;
    if (this.pcm?.length!==size) this.pcm=new Float32Array(size);
    try {
      this.engine.render(inputs[0],out,this.pcm);
      const display=this.count++%8===0;
      if (this.record || display)
        this.port.postMessage({pcm:this.record?this.pcm:null,record:this.record,
          scope:display?this.engine.scope:null,position:this.engine.position,beat:(this.engine.groove.tick>>2)%4});
      if (this.engine.done) this.port.postMessage({done:true});
      return !this.engine.done;
    } catch(error) {
      this.port.postMessage({error:error.message});
      return false;
    }
  }
}
registerProcessor('circuit-performance',CircuitPerformance);
