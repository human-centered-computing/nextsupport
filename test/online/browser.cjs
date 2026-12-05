// Run with NODE_PATH pointing to a temporary installation of playwright.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  const page = await browser.newPage();
  const requests=[];
  page.on('request',r=>{if(r.url().includes('/api/nextsupport/'))requests.push({url:r.url(),method:r.method()});});
  await page.goto('http://localhost:18294/nextsupport?help=new&module=nextnotify');
  await page.locator('#username').fill('pilot');
  await page.locator('#password').fill('synthetic-pilot-only');
  await page.locator('#kc-login').click();
  await page.getByRole('heading',{name:'Yapay zekâ teknik desteği'}).waitFor();
  assert.equal(await page.locator('#support-module').inputValue(),'nextnotify');
  await page.getByText('NextNotify is the NextLife application workspace', {exact:false}).waitFor();
  assert.equal(await page.getByRole('button',{name:'Talep aç',exact:true}).count(),0);
  if(process.env.OUTAGE!=='true') {
  await page.locator('#support-question').fill('NextNotify nedir?');
  await page.getByRole('button',{name:'Yapay zekâya sor',exact:true}).click();
  await page.locator('.answer').waitFor({timeout:90000});
  assert.ok((await page.locator('.answer').innerText()).length>20);
  assert.equal(await page.locator('article a[href*="bdfc2c495ef11d62a833d79d09013308949bd9bb"]').count(),2);
  assert.ok(requests.every(r=>r.method==='GET' || r.url.includes('/online/')),'online entry must not write ticket APIs');
  console.log('PASS browser NextID login, module context, cited real Qwen answer, no ticket writes');
  }
  await page.goto('http://localhost:18294/nextsupport?help=new');
  await page.getByRole('heading',{name:'Yapay zekâ teknik desteği'}).waitFor();
  assert.equal(await page.locator('#support-module').inputValue(),'');
  await page.locator('#support-module option[value="nextnotify"]').waitFor({state:'attached'});
  await page.locator('#support-module').selectOption('nextnotify');
  console.log('PASS homepage entry has same NextNotify pilot context');
  await page.goto('http://localhost:18294/nextsupport/nextnotify');
  const help = page.locator('.support-actions a').first();
  await help.waitFor();
  await help.click();
  await page.getByRole('heading',{name:'Yapay zekâ teknik desteği'}).waitFor();
  assert.equal(await page.locator('#support-module').inputValue(),'nextnotify');
  console.log('PASS NextNotify documentation help entry preserves module context');
  await page.screenshot({path:process.env.SCREENSHOT || require('node:path').join(require('node:os').tmpdir(),'nextsupport-online-pilot.png'),fullPage:true});
  if(process.env.OUTAGE==='true') {
    await page.locator('#support-question').fill('NextNotify nedir?');
    await page.getByRole('button',{name:'Yapay zekâya sor',exact:true}).click();
    await page.getByText('Yapay zekâ desteği şu anda kullanılamıyor.',{exact:false}).waitFor({timeout:90000});
    await page.getByText('NextNotify is the NextLife application workspace',{exact:false}).waitFor();
    console.log('PASS browser model outage preserves readable guide excerpts');
  }
  await browser.close();
})().catch(e=>{console.error(e);process.exit(1);});
