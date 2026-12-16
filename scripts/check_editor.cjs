const assert=require('node:assert/strict');

module.exports=async function checkEditor(page) {
  await page.evaluate(()=>{
    const parts=[['resistor','R1','10k','W1','W2'],['capacitor','C1','10n','W2','W3']];
    document.querySelector('#drawing-inspection').hidden=false;
    drawingEditor.open({sha256:'synthetic',page:1,wires:['W1','W2','W3'].map(net=>({net})),
      ports:['IN','OUT','GND'].map((label,i)=>({label,net:'W'+(i+1)})),
      components:parts.map(([kind,id,text,a,b],i)=>({kind,id,text,index:i+1,pins:[{net:a},{net:b}]}))
    },()=>{});
  });
  await page.locator('#drawing-editor summary').press('Enter');
  const last=page.locator('#edit-fields input').last();
  await last.fill('W1');
  await page.check('#edit-confirm');
  await page.click('#edit-check');
  assert.match(await page.innerText('#edit-status'),/blocked/);
  assert.ok(await page.isDisabled('#edit-vult'));
  await page.click('#edit-undo');
  await page.check('#edit-confirm');
  await page.click('#edit-check');
  await page.waitForFunction(()=>!document.querySelector('#edit-check').disabled);
  assert.match(await page.innerText('#edit-status'),/agree/);
  assert.ok(await page.isVisible('#music'));
  assert.ok(await page.isEnabled('#edit-vult'));
  await last.fill('W9');
  assert.ok(await page.isDisabled('#edit-vult'));
  assert.ok(await page.isDisabled('#edit-check'));
  console.log('Edited RC network, short rejection, validation and invalidation passed.');
};
