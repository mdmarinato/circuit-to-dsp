/* One warmed, local DSP worker per Studio. Jobs are isolated by ID. */
(function (root) {
  'use strict';
  function create(createWorker,timeoutMs=45000) {
    let worker, pending, serial=0;
    const unavailable = 'The diode drive processor is unavailable. Reconnect Studio and choose the WAV again.';

    function finish(job,error,result) {
      if (pending !== job) return;
      pending = undefined;
      clearTimeout(job.timer);
      if (error) job.reject(Error(error));
      else job.resolve(result);
    }
    function failed(instance,error) {
      if (worker !== instance) return;
      worker = undefined;
      instance.terminate();
      if (pending) finish(pending,error);
    }
    function warm() {
      if (worker) return worker;
      const instance = createWorker();
      worker = instance;
      instance.onmessage = ({data}) => {
        const job = pending;
        if (worker !== instance || !job || data.id !== job.id) return;
        if (data.type === 'progress') job.progress(data.percent);
        else if (data.type === 'complete') finish(job,null,data);
        else if (data.type === 'failed') finish(job,data.message || unavailable);
      };
      instance.onerror = () => failed(instance,unavailable);
      instance.onmessageerror = () => failed(instance,unavailable);
      return instance;
    }
    function cancel() {
      const job = pending;
      if (!job) return;
      finish(job,'WAV processing canceled.');
      try { worker?.postMessage({type:'cancel',id:job.id}); }
      catch (_) { if (worker) failed(worker,unavailable); }
    }
    function run(dry,model,progress) {
      cancel();
      return new Promise((resolve,reject) => {
        let instance;
        try { instance = warm(); }
        catch (_) { reject(Error(unavailable)); return; }
        const job = pending = {id:++serial,resolve,reject,progress};
        job.timer = setTimeout(() => failed(instance,'Diode drive processing took too long. Try a shorter WAV.'),timeoutMs);
        try {
          const {kind,resistance_ohms,isat_amperes,emission_coefficient,temperature_c,processing} = model;
          instance.postMessage({type:'render',id:job.id,dry,
            model:{kind,resistance_ohms,isat_amperes,emission_coefficient,temperature_c,processing}},[dry]);
        } catch (_) {
          failed(instance,unavailable);
        }
      });
    }
    return {warm,cancel,run};
  }
  const api={create};
  if (typeof module === 'object' && module.exports) module.exports=api;
  else root.driveWavClient=api;
})(globalThis);
