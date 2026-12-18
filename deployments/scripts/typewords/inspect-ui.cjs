const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE);
(async()=>{
  const browser = await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_EXECUTABLE,
    args:['--host-resolver-rules=MAP lifeyoume.icu 101.200.39.84']});
  try {
    const context = await browser.newContext({viewport:{width:1440,height:900}});
    const page = await context.newPage();
    const errors=[], failures=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('response',r=>{if(r.status()>=400)failures.push({url:r.url(),status:r.status()});});
    await page.goto('https://lifeyoume.icu/typewords/words',{waitUntil:'networkidle'});
    if(await page.locator('.shepherd-cancel-icon').isVisible()) await page.locator('.shepherd-cancel-icon').click();
    await page.getByText('CET-4',{exact:true}).click();
    await page.waitForURL(/\/typewords\/dict(?:[/?]|$)/);
    await page.waitForLoadState('networkidle');
    await page.getByText('cancel',{exact:true}).first().waitFor({timeout:10000}).catch(e=>errors.push(e.message));
    await page.getByText('学习',{exact:true}).click();
    await page.getByText('确认',{exact:true}).click();
    await page.waitForURL(/\/typewords\/practice-words\//);
    await page.getByText('取消（计划好的事情）',{exact:false}).first().waitFor({timeout:10000}).catch(e=>errors.push(e.message));
    console.log(JSON.stringify({url:page.url(),text:(await page.locator('body').innerText()).slice(0,7000),
      buttons:await page.getByRole('button').allTextContents(),inputs:await page.locator('input').evaluateAll(nodes=>nodes.map(n=>({type:n.type,placeholder:n.placeholder}))),errors,failures},null,2));
    await page.screenshot({path:path.join(process.argv[2],'words-inspect.png')});
    await context.storageState({path:path.join(process.argv[2],'browser-state.json'),indexedDB:true});
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
