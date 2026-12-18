const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE);
const folder = process.argv[2];
(async()=>{
  const browser = await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_EXECUTABLE,
    args:['--host-resolver-rules=MAP lifeyoume.icu 101.200.39.84']});
  const report = {};
  try {
    const context = await browser.newContext({viewport:{width:1920,height:1080},acceptDownloads:true});
    const page = await context.newPage();
    const errors=[], failures=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('response',r=>{if(r.status()>=400 && r.url().startsWith('https://lifeyoume.icu/')) failures.push({url:r.url(),status:r.status()});});
    await page.goto('https://lifeyoume.icu/typewords/words',{waitUntil:'networkidle'});
    if(await page.locator('.shepherd-cancel-icon').isVisible()) await page.locator('.shepherd-cancel-icon').click();
    await page.getByText('CET-4',{exact:true}).click();
    await page.getByText('2607条',{exact:true}).waitFor();
    await page.getByText('学习',{exact:true}).click();
    await page.getByText('确认',{exact:true}).click();
    await page.waitForURL(/\/typewords\/practice-words\//);
    const input = page.locator('input[type=text]');
    await input.waitFor({state:'attached'});
    await input.focus();
    await input.pressSequentially('cancel',{delay:80});
    await input.press('Space');
    console.log(JSON.stringify({after_typing:(await page.locator('body').innerText()).slice(0,900),input:await input.inputValue()}));
    await page.screenshot({path:path.join(folder,'typing-result.png')});
    await page.getByText('/ ɪkˈsploʊsɪv /',{exact:true}).waitFor({timeout:10000});
    report.word_typing = 'cancel completed; explosive shown';
    await page.waitForFunction(async()=>{
      const db=await new Promise((resolve,reject)=>{const r=indexedDB.open('keyval-store');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)});
      try {const saved=await new Promise((resolve,reject)=>{const r=db.transaction('keyval').objectStore('keyval').get('PracticeSaveWord');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)});
        const data=typeof saved==='string'?JSON.parse(saved):saved; return data?.val?.practiceData?.index===1;
      } finally {db.close()}
    },null,{timeout:10000,polling:200});
    await page.reload({waitUntil:'networkidle'});
    console.log(JSON.stringify({reload_url:page.url(),reload_text:(await page.locator('body').innerText()).slice(0,800)}));
    if(!page.url().includes('/practice-words/')) {
      await page.getByText('继续学习',{exact:true}).first().click();
    }
    assert.match(page.url(), /\/typewords\/practice-words\/1/);
    report.practice_route_reload = true;
    report.practice_resume = !(await page.getByText('/ ˈkæns(ə)l /',{exact:true}).isVisible());
    report.resume_limitation = report.practice_resume ? null : 'Refresh can restart the current group from its first word.';
    await page.screenshot({path:path.join(folder,'desktop-practice.png')});
    await page.getByText('文章',{exact:true}).first().click();
    await page.waitForURL(/\/typewords\/articles(?:[/?]|$)/);
    await page.getByText('新概念英语1',{exact:true}).first().waitFor();
    await page.getByText('新概念英语1',{exact:true}).first().click();
    await page.waitForURL(/\/typewords\/book\//);
    await page.waitForLoadState('networkidle');
    await page.getByText('Excuse me!',{exact:false}).first().waitFor();
    console.log(JSON.stringify({article_url:page.url(),article_text:(await page.locator('body').innerText()).slice(-4500)}));
    await page.screenshot({path:path.join(folder,'desktop-articles.png')});
    report.browser_autoplay_blocked = errors.filter(e=>e.includes("user didn't interact"));
    const unexpectedErrors = errors.filter(e=>!e.includes("user didn't interact"));
    assert.equal(unexpectedErrors.length,0,unexpectedErrors.join('\n'));
    assert.equal(failures.length,0,JSON.stringify(failures));
    await context.storageState({path:path.join(folder,'verified-state.json'),indexedDB:true});
    report.page_errors = unexpectedErrors; report.failed_own_resources = failures;
    await context.close();
    const mobile = await browser.newContext({viewport:{width:375,height:812},isMobile:true,hasTouch:true});
    const phone = await mobile.newPage();
    await phone.goto('https://lifeyoume.icu/typewords/',{waitUntil:'networkidle'});
    await phone.getByRole('heading',{name:/Type Words/}).waitFor();
    report.mobile_landing = await phone.locator('body').innerText();
    report.mobile_overflow = await phone.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
    await phone.screenshot({path:path.join(folder,'mobile-home.png')});
    await mobile.close();
    fs.writeFileSync(path.join(folder,'ui-verification.json'),JSON.stringify(report,null,2));
    console.log(JSON.stringify(report));
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
