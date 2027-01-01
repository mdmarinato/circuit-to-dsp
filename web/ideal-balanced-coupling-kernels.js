// Generated static generic ideal matched differential profiles; no runtime eval.
globalThis.idealBalancedCouplingKernels = Object.freeze([
  Object.freeze({"loadOhm":600,"rateHz":48000,"sourceSha256":"f7655386abf84aebab1218c1a7c10c5dfab6e6bcb7acb6e2dbd434145913ba50","jsSha256":"b12bb23dedb7a15aaafe5e0f5610388ac2e79355906b4be021738948cda953cc","holdoutQualified":false,create:function(){
    const e={};
    (function(){
this.Circuit__ctx_type_0_init = function(){
   var _ctx = {};
   _ctx.route_ret_1 = 0.;
   _ctx.route_ret_0 = 0.;
   _ctx.prev = 0.;
   _ctx.lp = 0.;
   return _ctx;
}
this.Circuit_route_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route = function(_ctx,x){
   var next = ((0.0018065309027 * _ctx.prev) + (0.00180871318097 * x) + (0.996384755916 * _ctx.lp));
   _ctx.lp = next;
   _ctx.prev = x;
   var p = (0.230769230769 * (x + (- next)));
   _ctx.route_ret_0 = p;
   _ctx.route_ret_1 = (- p);
   return ;
}
this.Circuit_route_ret_0_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route_ret_0 = function(_ctx) { return _ctx.route_ret_0; }
this.Circuit_route_ret_1_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route_ret_1 = function(_ctx) { return _ctx.route_ret_1; }
this.Circuit__ctx_type_1_init = function(){
   var _ctx = {};
   _ctx._inst193 = this.Circuit__ctx_type_0_init();
   return _ctx;
}
this.Circuit_process_init = function() { return this.Circuit__ctx_type_1_init(); }
this.Circuit_process = function(_ctx,x){
   var a = 0.0;
   var b = 0.0;
   this.Circuit_route(_ctx._inst193,x);
   a = this.Circuit_route_ret_0(_ctx._inst193);
   b = this.Circuit_route_ret_1(_ctx._inst193);
   return a;
}
this.Circuit_noteOn = function(_ctx,note,velocity,channel){
}
this.Circuit_noteOff = function(_ctx,note,channel){
}
this.Circuit_controlChange = function(_ctx,control,value,channel){
}

    }).call(e);
    return e;
  }}),
  Object.freeze({"loadOhm":2000,"rateHz":48000,"sourceSha256":"f70392c849deeba52d6046a84d9f8201242ec6cf4416299e433b04bf254aba47","jsSha256":"55ff8dc21af01f31f3f7ecce81a45000236cf0a1d54c299991ba9b25b828c166","holdoutQualified":true,create:function(){
    const e={};
    (function(){
this.Circuit__ctx_type_0_init = function(){
   var _ctx = {};
   _ctx.route_ret_1 = 0.;
   _ctx.route_ret_0 = 0.;
   _ctx.prev = 0.;
   _ctx.lp = 0.;
   return _ctx;
}
this.Circuit_route_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route = function(_ctx,x){
   var next = ((0.00124791861849 * _ctx.prev) + (0.00124895898405 * x) + (0.997503122397 * _ctx.lp));
   _ctx.lp = next;
   _ctx.prev = x;
   var p = (0.5 * (x + (- next)));
   _ctx.route_ret_0 = p;
   _ctx.route_ret_1 = (- p);
   return ;
}
this.Circuit_route_ret_0_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route_ret_0 = function(_ctx) { return _ctx.route_ret_0; }
this.Circuit_route_ret_1_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route_ret_1 = function(_ctx) { return _ctx.route_ret_1; }
this.Circuit__ctx_type_1_init = function(){
   var _ctx = {};
   _ctx._inst193 = this.Circuit__ctx_type_0_init();
   return _ctx;
}
this.Circuit_process_init = function() { return this.Circuit__ctx_type_1_init(); }
this.Circuit_process = function(_ctx,x){
   var a = 0.0;
   var b = 0.0;
   this.Circuit_route(_ctx._inst193,x);
   a = this.Circuit_route_ret_0(_ctx._inst193);
   b = this.Circuit_route_ret_1(_ctx._inst193);
   return a;
}
this.Circuit_noteOn = function(_ctx,note,velocity,channel){
}
this.Circuit_noteOff = function(_ctx,note,channel){
}
this.Circuit_controlChange = function(_ctx,control,value,channel){
}

    }).call(e);
    return e;
  }}),
  Object.freeze({"loadOhm":10000,"rateHz":48000,"sourceSha256":"6429819ea4413395cc0f4ee3346dc0d26040491e2659f0de5a4f047349d03fd7","jsSha256":"bd0e8f0c2ff2c668f183477178094fdefdbafaa8b5791118dcde9fae0f36e7d4","holdoutQualified":false,create:function(){
    const e={};
    (function(){
this.Circuit__ctx_type_0_init = function(){
   var _ctx = {};
   _ctx.route_ret_1 = 0.;
   _ctx.route_ret_0 = 0.;
   _ctx.prev = 0.;
   _ctx.lp = 0.;
   return _ctx;
}
this.Circuit_route_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route = function(_ctx,x){
   var next = ((0.000555144204339 * _ctx.prev) + (0.000555349851382 * x) + (0.998889505944 * _ctx.lp));
   _ctx.lp = next;
   _ctx.prev = x;
   var p = (0.833333333333 * (x + (- next)));
   _ctx.route_ret_0 = p;
   _ctx.route_ret_1 = (- p);
   return ;
}
this.Circuit_route_ret_0_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route_ret_0 = function(_ctx) { return _ctx.route_ret_0; }
this.Circuit_route_ret_1_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route_ret_1 = function(_ctx) { return _ctx.route_ret_1; }
this.Circuit__ctx_type_1_init = function(){
   var _ctx = {};
   _ctx._inst193 = this.Circuit__ctx_type_0_init();
   return _ctx;
}
this.Circuit_process_init = function() { return this.Circuit__ctx_type_1_init(); }
this.Circuit_process = function(_ctx,x){
   var a = 0.0;
   var b = 0.0;
   this.Circuit_route(_ctx._inst193,x);
   a = this.Circuit_route_ret_0(_ctx._inst193);
   b = this.Circuit_route_ret_1(_ctx._inst193);
   return a;
}
this.Circuit_noteOn = function(_ctx,note,velocity,channel){
}
this.Circuit_noteOff = function(_ctx,note,channel){
}
this.Circuit_controlChange = function(_ctx,control,value,channel){
}

    }).call(e);
    return e;
  }}),
  Object.freeze({"loadOhm":100000,"rateHz":48000,"sourceSha256":"6853fec6557e6f2085f104ad5a99c02f06113ab13edd1e86f491669b80b1f731","jsSha256":"84ddfb23f56fb708a3a1f015f99b57b1922cbee28119bcf9cb6f1e624993a5a8","holdoutQualified":true,create:function(){
    const e={};
    (function(){
this.Circuit__ctx_type_0_init = function(){
   var _ctx = {};
   _ctx.route_ret_1 = 0.;
   _ctx.route_ret_0 = 0.;
   _ctx.prev = 0.;
   _ctx.lp = 0.;
   return _ctx;
}
this.Circuit_route_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route = function(_ctx,x){
   var next = ((0.000249100232445 * _ctx.prev) + (0.000249141616912 * x) + (0.999501758151 * _ctx.lp));
   _ctx.lp = next;
   _ctx.prev = x;
   var p = (0.980392156863 * (x + (- next)));
   _ctx.route_ret_0 = p;
   _ctx.route_ret_1 = (- p);
   return ;
}
this.Circuit_route_ret_0_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route_ret_0 = function(_ctx) { return _ctx.route_ret_0; }
this.Circuit_route_ret_1_init = function() { return this.Circuit__ctx_type_0_init(); }
this.Circuit_route_ret_1 = function(_ctx) { return _ctx.route_ret_1; }
this.Circuit__ctx_type_1_init = function(){
   var _ctx = {};
   _ctx._inst193 = this.Circuit__ctx_type_0_init();
   return _ctx;
}
this.Circuit_process_init = function() { return this.Circuit__ctx_type_1_init(); }
this.Circuit_process = function(_ctx,x){
   var a = 0.0;
   var b = 0.0;
   this.Circuit_route(_ctx._inst193,x);
   a = this.Circuit_route_ret_0(_ctx._inst193);
   b = this.Circuit_route_ret_1(_ctx._inst193);
   return a;
}
this.Circuit_noteOn = function(_ctx,note,velocity,channel){
}
this.Circuit_noteOff = function(_ctx,note,channel){
}
this.Circuit_controlChange = function(_ctx,control,value,channel){
}

    }).call(e);
    return e;
  }})
]);
