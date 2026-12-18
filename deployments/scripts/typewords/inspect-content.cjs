const fs=require('node:fs');const path=require('node:path');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE);
(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_EXECUTABLE,args:['--host-resolver-rules=MAP lifeyoume.icu 101.200.39.84']});
try {const reports=[];
for(const viewport of [{width:1920,height:1080},{width:375,height:812}]){
 const context=await browser.newContext({viewport,isMobile:viewport.width<500,hasTouch:viewport.width<500});
 const page=await context.newPage(); const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('https://lifeyoume.icu/typewords/',{waitUntil:'networkidle'});
 reports.push({viewport,home:(await page.locator('body').innerText()).slice(0,2000),broken_images:await page.locator('img').evaluateAll(ns=>ns.filter(n=>n.complete&&n.naturalWidth===0).map(n=>n.src)),overflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)});
 await page.screenshot({path:path.join(process.argv[2],viewport.width<500?'mobile-home.png':'desktop-home.png')});
 if(viewport.width>500){
  await page.getByRole('link',{name:'文章',exact:true}).click();
  await page.getByText('新概念英语1',{exact:true}).first().waitFor();
  await page.getByText('新概念英语1',{exact:true}).first().click();
  await page.waitForURL(/\/typewords\/book\//);
  await page.waitForLoadState('networkidle');
  await page.getByText('Excuse me!',{exact:false}).first().waitFor();
  await page.getByText('1. Excuse me!',{exact:true}).click();
  await page.locator('audio').first().waitFor({state:'attached'});
  reports.push({article_url:page.url(),article_text:(await page.locator('body').innerText()).slice(0,3000),audio:await page.locator('audio').evaluateAll(ns=>ns.map(n=>({src:n.src,readyState:n.readyState,error:n.error?.code}))),errors});
  await page.screenshot({path:path.join(process.argv[2],'desktop-articles.png')});
 }
 await context.close();
} fs.writeFileSync(path.join(process.argv[2],'content-verification.json'),JSON.stringify(reports,null,2));console.log(JSON.stringify(reports));
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
