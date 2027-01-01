/* Bounded generic ideal transfer. No actual hardware or plug-in claim. */
(function () {
  "use strict";
  const kernel = globalThis.idealLoadedBlendKernel;
  if (!kernel || kernel.id !== "ideal-loaded-blend-100k-load-v1" ||
      typeof kernel.create !== "function") throw Error("Ideal loaded blend kernel missing.");
  const MAX_FRAMES = 65536;
  function ownValue(array, index) {
    const d = Object.getOwnPropertyDescriptor(array, String(index));
    if (!d || !Object.prototype.hasOwnProperty.call(d, "value")) throw Error("Require dense data arrays.");
    return d.value;
  }
  function validate(frames, partition) {
    if (!Array.isArray(frames) || frames.length < 1 || frames.length > MAX_FRAMES)
      throw Error("Require a bounded, nonempty frame array.");
    const clean = [];
    for (let i = 0; i < frames.length; i++) {
      const frame = ownValue(frames, i);
      if (!Array.isArray(frame) || frame.length !== 6) throw Error("Require four inputs and two controls per frame.");
      const checked = [];
      for (let j = 0; j < 6; j++) {
        const v = ownValue(frame, j);
        if (!Number.isFinite(v) || (j < 4 ? Math.abs(v) > 1 : v < 0 || v > 1))
          throw Error("Outside ideal loaded blend signal/control scope.");
        checked.push(v);
      }
      clean.push(checked);
    }
    if (partition === undefined) return {clean, parts:[clean.length]};
    if (!Array.isArray(partition) || partition.length < 1 || partition.length > clean.length)
      throw Error("Invalid block partition.");
    const parts = [];
    let n = 0;
    for (let i = 0; i < partition.length; i++) {
      const count = ownValue(partition, i);
      if (!Number.isSafeInteger(count) || count < 1 || count > clean.length - n)
        throw Error("Invalid block partition.");
      n += count; parts.push(count);
    }
    if (n !== clean.length) throw Error("Incomplete block partition.");
    return {clean,parts};
  }
  function render(frames, partition) {
    // Validate and snapshot the complete request before constructing the DSP host.
    const {clean, parts} = validate(frames, partition);
    const api = kernel.create(), ctx = api.Circuit_route_init(), output = [];
    let i = 0;
    for (const count of parts) {
      for (let j = 0; j < count; j++) {
        api.Circuit_route(ctx, ...clean[i++]);
        const a = api.Circuit_route_ret_0(ctx), b = api.Circuit_route_ret_1(ctx);
        if (!Number.isFinite(a) || !Number.isFinite(b)) throw Error("Invalid DSP output.");
        output.push([a,b]);
      }
    }
    return output;
  }
  const api = Object.freeze({id:kernel.id, sourceSha256:kernel.sourceSha256, maxFrames:MAX_FRAMES, render});
  globalThis.idealLoadedBlendRuntime = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})();
