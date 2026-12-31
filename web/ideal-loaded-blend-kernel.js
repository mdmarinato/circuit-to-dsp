// Generated static ideal loaded-blend kernel; no runtime eval.
globalThis.idealLoadedBlendKernel = Object.freeze({id:"ideal-loaded-blend-100k-load-v1",sourceSha256:"d6a3561cedde5543ce565b9a89e9d82246b57ba38e15310632877c87b11cd783",jsSha256:"903cfddcc49d6f3e65f291db1478cabf1bba1e5bcac20dccda38cf8e09bbae7d",create:function(){
  const e={};
  (function(){
this.Circuit_branch = function(f) { return (f / (1. + (2. * f))); }
this.Circuit_blend = function(l,r,f) { return (2.17821782178 * ((l * this.Circuit_branch(f)) + (r * this.Circuit_branch((1. + (- f)))))); }
this.Circuit__ctx_type_2_init = function(){
   var _ctx = {};
   _ctx.route_ret_1 = 0.;
   _ctx.route_ret_0 = 0.;
   return _ctx;
}
this.Circuit_route_init = function() { return this.Circuit__ctx_type_2_init(); }
this.Circuit_route = function(_ctx,l1,r1,l2,r2,f1,f2){
   _ctx.route_ret_0 = this.Circuit_blend(l1,r1,f1);
   _ctx.route_ret_1 = this.Circuit_blend(l2,r2,f2);
   return ;
}
this.Circuit_route_ret_0_init = function() { return this.Circuit__ctx_type_2_init(); }
this.Circuit_route_ret_0 = function(_ctx) { return _ctx.route_ret_0; }
this.Circuit_route_ret_1_init = function() { return this.Circuit__ctx_type_2_init(); }
this.Circuit_route_ret_1 = function(_ctx) { return _ctx.route_ret_1; }
this.Circuit_process = function(x) { return this.Circuit_blend(x,0.,0.5); }
this.Circuit_noteOn = function(_ctx,note,velocity,channel){
}
this.Circuit_noteOff = function(_ctx,note,channel){
}
this.Circuit_controlChange = function(_ctx,control,value,channel){
}

  }).call(e);
  return e;
}});
