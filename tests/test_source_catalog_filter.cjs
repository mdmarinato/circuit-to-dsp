const test=require('node:test'),assert=require('node:assert/strict');
const {matches}=require('../web/source-catalog-filter.js');
const record={state:"observed_blocked",source:"len-popp-synth",text:"Filter2 original switch contact review"};
test("independent local filters combine without changing evidence status",()=>{
 assert.equal(matches(record,{query:" filter2 "}),true);
 assert.equal(matches(record,{state:"known_profile"}),false);
 assert.equal(matches(record,{source:"barton"}),false);
 assert.equal(matches(record,{query:"SWITCH",state:"observed_blocked",source:"len-popp-synth"}),true);
 assert.equal(matches(record,{query:"not here",state:"observed_blocked",source:"len-popp-synth"}),false);
 assert.equal(matches(record,{}),true);
});
