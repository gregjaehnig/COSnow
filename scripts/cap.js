const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [name, url] = process.argv.slice(2);
  const dir = `data/cap/${name}`; fs.mkdirSync(dir, { recursive: true });
  const browser = await chromium.launch(process.env.HTTPS_PROXY ? { proxy: { server: process.env.HTTPS_PROXY } } : {});
  const page = await browser.newPage();
  let i = 0; const log = [];
  page.on('response', async r => {
    try {
      const ct = r.headers()['content-type'] || '';
      if (/json|text\/plain|markdown/.test(ct) && r.status() == 200) {
        const b = await r.body(); const n = i++;
        fs.writeFileSync(`${dir}/${n}.json`, b); log.push(`${n} ${b.length} ${r.url()}`);
      }
    } catch (e) {}
  });
  page.on('requestfailed', r => log.push(`FAIL ${r.url().slice(0,150)} ${r.failure() && r.failure().errorText}`));
  try { await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 }); } catch (e) { log.push('goto: ' + e.message.split('\n')[0]); }
  await page.waitForTimeout(4000);
  fs.writeFileSync(`${dir}/text.txt`, await page.evaluate(() => document.body.innerText));
  fs.writeFileSync(`${dir}/page.html`, await page.content());
  fs.writeFileSync(`${dir}/log.txt`, log.join('\n'));
  await browser.close();
})();
