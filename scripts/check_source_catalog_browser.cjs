/* Real Chromium registry catalog: all cases, responsive and read-only. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {launchFactoryBrowser}=require('./factory_browser.cjs');
const catalog=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../database/schematic-test-cases.json'))).cases;
async function assertFits(page,target,width,stage){
 const layout=await page.evaluate(()=>{
  const viewport=innerWidth,scrollWidth=document.documentElement.scrollWidth;
  const overflowing=[...document.querySelectorAll('body *')].filter(e=>{
   const r=e.getBoundingClientRect();return r.width>0&&(r.right>viewport+0.5||r.left<-.5);
  }).slice(0,12).map(e=>({tag:e.tagName,id:e.id,classname:typeof e.className==='string'?e.className:'',right:Math.round(e.getBoundingClientRect().right),width:Math.round(e.getBoundingClientRect().width)}));
  return {viewport,scrollWidth,overflowing};
 });
 assert.ok(layout.scrollWidth<=layout.viewport,JSON.stringify({target,width,stage,...layout}));
}
async function check(browser,target,width){
 const page=await browser.newPage({viewport:{width,height:880}});
 const errors=[],external=[];let onCatalog=true;
 page.on('pageerror',e=>{if(onCatalog)errors.push(String(e));});
 page.on('request',r=>{if(onCatalog&&/^https?:/.test(r.url())&&new URL(r.url()).origin!==new URL(target).origin)external.push(r.url());});
 try{
  await page.goto(target,{waitUntil:'load'});
  const cards=await page.locator('details[data-state]').evaluateAll(ds=>ds.map(d=>[d.id,d.dataset.state]));
  assert.deepEqual(cards.sort(),catalog.map(c=>['case-'+c.id,c.state]).sort());
  assert.match(await page.locator('#catalog-totals').textContent(),new RegExp(catalog.length+' registered cases'));
  await page.locator('#catalog-filter').waitFor({state:'visible'});
  await assertFits(page,target,width,'initial');
  await page.selectOption('#catalog-state','observed_blocked');
  assert.equal(await page.locator('details[data-state]:visible').count(),catalog.filter(c=>c.state==='observed_blocked').length);
  await page.selectOption('#catalog-source','len-popp-synth');
  assert.equal(await page.locator('details[data-state]:visible').count(),catalog.filter(c=>c.state==='observed_blocked'&&c.source_id==='len-popp-synth').length);
  await page.fill('#catalog-query','absolutely-no-such-case');
  await page.locator('#catalog-empty').waitFor({state:'visible'});
  assert.equal(await page.locator('details[data-state]:visible').count(),0);
  await page.click('#catalog-clear');
  await assertFits(page,target,width,'cleared');
  assert.equal(await page.locator('details[data-state]:visible').count(),catalog.length);
  const blocked=catalog.find(c=>c.id==='len-popp-switches');
  assert.equal(blocked.state,'observed_blocked');
  const card=page.locator('#case-'+blocked.id);
  await card.locator('summary').click();assert.ok(await card.evaluate(d=>d.open));
  assert.match(await card.textContent(),/Remaining gate:/);
  assert.match(await card.textContent(),/physical|continuity|qualification/i);
  assert.equal(await card.locator('button,input,audio,form').count(),0);
  await assertFits(page,target,width,'expanded source details');
  await card.locator('summary').click();assert.ok(!await card.evaluate(d=>d.open));
  assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
  onCatalog=false;
  await page.getByRole('link',{name:'Return to Studio'}).click();
  const link=page.getByRole('link',{name:'Source case catalog',exact:true});
  await link.waitFor({state:'visible'});
  // A committed URL can precede the last chunk of the static catalog.
  await Promise.all([page.waitForURL(target,{waitUntil:'load'}),link.click()]);
  assert.equal(page.url(),target);
  const returned=page.locator('details[data-state]');
  assert.equal(await returned.count(),catalog.length);
  assert.deepEqual((await returned.evaluateAll(ds=>ds.map(d=>[d.id,d.dataset.state]))).sort(),cards);
  console.log('Registered source catalog browser:',target,width,'PASS');
 }finally{await page.close();}
}
(async()=>{if(process.argv.length<3)throw Error('Explicit catalog URLs required.');
 const browser=await launchFactoryBrowser();try{
  for(const target of process.argv.slice(2))for(const width of [320,390,1000])await check(browser,target,width);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
