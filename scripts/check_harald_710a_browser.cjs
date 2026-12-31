const assert=require('node:assert/strict');
const {launchFactoryBrowser}=require('./factory_browser.cjs');
async function check(browser,target,width){
  const page=await browser.newPage({viewport:{width,height:880}});
  try{
    const errors=[];
    page.on('pageerror',error=>errors.push(String(error)));
    await page.goto(target,{waitUntil:'load'});
    const active=await page.locator('#net').inputValue();
    await page.locator('#pre').click();
    await page.locator('#joint-references summary').click();
    const popupPromise=page.waitForEvent('popup');
    await page.locator('#joint-references a').click();
    const popup=await popupPromise;
    try{
      await popup.locator('#port-results tr').last().waitFor();
      assert.equal(await popup.locator('#port-results tr').count(),10);
      await popup.locator('#driver-a').selectOption('5');
      await popup.locator('#driver-b').selectOption('10');
      await popup.locator('#voltage-a').fill('0.1');
      await popup.locator('#voltage-b').fill('-0.1');
      await popup.locator('button[type="submit"]').focus();
      await popup.keyboard.press('Enter');
      assert.equal(await popup.locator('#port-results tr').count(),10);
      assert.match(await popup.locator('#port-results tr').nth(4).textContent(),/Driven/);
      assert.match(await popup.locator('#port-results tr').nth(9).textContent(),/Driven/);
      await popup.locator('#voltage-a').fill('');
      await popup.locator('button[type="submit"]').click();
      assert.equal(await popup.locator('#port-results tr').count(),0);
      assert.match(await popup.locator('#result-status').textContent(),/finite numeric/);
      assert.ok(await popup.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      assert.equal(await page.locator('#net').inputValue(),active);
      assert.deepEqual(errors,[]);
    }finally{await popup.close();}
  }finally{await page.close();}
}
(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    for(const target of process.argv.slice(2))for(const width of [390,1000])await check(browser,target,width);
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
