// Real browser interactions; configure PLAYWRIGHT_MODULE and CHROMIUM_EXECUTABLE.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const build = process.argv[2];
const origin = process.argv[3] || 'https://lifeyoume.icu';
const catalog = JSON.parse(fs.readFileSync(path.join(build,'site/catalog.json')));
const expectedCount = value => '找到 ' + value.toLocaleString('en-US') + ' 份资料';
const pages = Math.ceil(catalog.files.length/40);
const reports = [];
(async()=>{
  const browser = await chromium.launch({headless:true, executablePath:process.env.CHROMIUM_EXECUTABLE,
    args:['--host-resolver-rules=MAP lifeyoume.icu 101.200.39.84']});
  try {
    for (const viewport of [{width:1440,height:900},{width:375,height:812}]) {
      const context = await browser.newContext({viewport,acceptDownloads:true});
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror',error=>errors.push(error.message));
      page.on('console',message=>{if(message.type()==='error')errors.push(message.text());});
      const response = await page.goto(origin+'/english/',{waitUntil:'networkidle'});
      assert.equal(response.status(),200);
      await page.locator('#result-count').filter({hasText:expectedCount(catalog.files.length)}).waitFor();
      assert.equal(await page.locator('.resource').count(),40);
      await page.locator('#next').click();
      assert.equal(await page.locator('#page-number').innerText(),'2 / '+pages);
      await page.locator('#prev').click();
      assert.equal(await page.locator('#page-number').innerText(),'1 / '+pages);
      const category = catalog.categories.find(c=>c.name==='7.雅思');
      if(viewport.width>760) await page.locator('#categories button').filter({hasText:'7.雅思'}).click();
      else await page.locator('#category-select').selectOption(category.name);
      assert.equal(await page.locator('#result-count').innerText(),expectedCount(category.count));
      await page.locator('#format').selectOption('.pdf');
      assert.equal(await page.locator('#result-count').innerText(),expectedCount(catalog.files.filter(f=>f.category===category.name&&f.ext==='.pdf').length));
      await page.locator('#clear').click();
      await page.locator('#search').fill('no-such-resource-983172');
      assert.equal(await page.locator('#result-count').innerText(),expectedCount(0));
      assert.equal(await page.locator('.empty').count(),1);
      await page.locator('#clear').click();
      await page.locator('#sort').selectOption('size');
      const largest = [...catalog.files].sort((a,b)=>b.size-a.size)[0];
      assert.equal(await page.locator('.resource h3').first().innerText(),largest.name);
      const downloads = [];
      for(const ext of ['.xlsx','.pdf']) {
        const file = catalog.files.filter(f=>f.ext===ext).sort((a,b)=>a.size-b.size)[0];
        await page.locator('#clear').click();
        await page.locator('#format').selectOption(ext);
        await page.locator('#search').fill(file.name);
        const row = page.locator('.resource').filter({has:page.getByRole('heading',{name:file.name,exact:true})});
        assert.equal(await row.count(),1);
        const pending = page.waitForEvent('download');
        await row.locator('.download').click();
        const download = await pending;
        const actual = fs.readFileSync(await download.path());
        const source = fs.readFileSync(path.join(build,'site/files',file.path));
        assert.equal(download.suggestedFilename(),file.name);
        assert.equal(crypto.createHash('sha256').update(actual).digest('hex'),crypto.createHash('sha256').update(source).digest('hex'));
        downloads.push({name:file.name,bytes:actual.length,sha256_match:true});
      }
      await page.locator('#clear').click();
      await page.locator('#sort').selectOption('name');
      await page.locator('.masthead').scrollIntoViewIfNeeded();
      const layout = await page.evaluate(()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,
        mobileCategory:getComputedStyle(document.querySelector('.mobile-category')).display,
        sidebar:getComputedStyle(document.querySelector('#categories')).display}));
      assert.ok(layout.scrollWidth<=layout.width,JSON.stringify(layout));
      assert.equal(layout.mobileCategory,viewport.width>760?'none':'block');
      assert.deepEqual(errors,[]);
      const screenshot = path.join(build,viewport.width>760?'desktop.png':'mobile.png');
      await page.screenshot({path:screenshot,fullPage:false});
      if(viewport.width<760) {
        await page.locator('.library').scrollIntoViewIfNeeded();
        await page.screenshot({path:path.join(build,'mobile-library.png'),fullPage:false});
      }
      reports.push({viewport,downloads,layout,errors,screenshot,checks:['initial catalog','pagination','category','format','empty search','clear','size sort','download hash']});
      await context.close();
    }
    fs.writeFileSync(path.join(build,'browser-verification.json'),JSON.stringify(reports,null,2));
    console.log(JSON.stringify(reports));
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
