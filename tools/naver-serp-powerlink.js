// 네이버 통합검색(PC·모바일) 파워링크 영역 수집기 + 대상 업체 광고 캡처
// - 광고는 클릭하지 않는다(읽기·캡처만). 검색 사이 5~10초 대기.
// 사용법: node tools/naver-serp-powerlink.js <출력폴더> <키워드...>
const { chromium, devices } = require('playwright');
const fs = require('fs');
const path = require('path');

const TARGETS = [
  ['보나넷', /bonanet\.co\.kr/i],
  ['드레니', /bizlgu\.com/i],
  ['플러스비즈', /m2mplus\.co\.kr|pbiz06\.cafe24\.com|plusbiz\.net|smartstore\.naver\.com\/plussmart/i],
  ['라우터랩', /lguplusit\.co\.kr/i],
  ['엑티브비즈통신', /active-biz\.co\.kr/i],
];
const who = (url, site) => (TARGETS.find(([, re]) => re.test(url || '') || re.test(site || '')) || [''])[0];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const safe = (s) => s.replace(/[\\/:*?"<>|\s]+/g, '_');

async function collect(page, kw, dev, outDir) {
  const base = dev === 'PC' ? 'https://search.naver.com/search.naver?query=' : 'https://m.search.naver.com/search.naver?query=';
  await page.goto(base + encodeURIComponent(kw), { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForTimeout(2500);
  const body = page.locator('#power_link_body');
  if (!(await body.count())) return { ads: [], note: '파워링크 영역 없음' };
  await body.first().scrollIntoViewIfNeeded();
  await page.waitForTimeout(1500);
  const items = body.first().locator(':scope > ul > li, :scope > li');
  const n = await items.count();
  const ads = [];
  for (let i = 0; i < n; i++) {
    const li = items.nth(i);
    const ad = await li.evaluate((el) => {
      const t = (q) => [...el.querySelectorAll(q)].map((e) => e.innerText.replace(/\s+/g, ' ').trim()).filter(Boolean);
      const parts = {};
      for (const a of el.querySelectorAll('[data-nlog-area]')) {
        const area = (a.getAttribute('data-nlog-area') || '').split('.').pop();
        const txt = a.innerText.replace(/\s+/g, ' ').trim();
        const imgs = [...a.querySelectorAll('img')].map((im) => im.currentSrc || im.src || im.getAttribute('data-lazysrc1') || '').filter((s) => s && !s.includes('favicon') && !s.startsWith('data:'));
        (parts[area] = parts[area] || []).push({ txt, imgs });
      }
      const href = [...el.querySelectorAll('[data-nlog-params]')].map((e) => { try { return JSON.parse(e.getAttribute('data-nlog-params')).display_url; } catch { return null; } }).find(Boolean);
      return {
        site: t('.site')[0] || '',
        url: t('.lnk_url, .url')[0] || href || '',
        titles: t('.lnk_tit, .tit'),
        desc: t('.link_desc, a.desc')[0] || '',
        cls: el.className,
        parts,
        fullText: el.innerText.replace(/\s+\n/g, '\n').trim(),
      };
    });
    ad.rank = i + 1;
    ad.target = who(ad.url, ad.site);
    if (ad.target) {
      const file = `${safe(ad.target)}_${dev}_${safe(kw)}_${ad.rank}위.png`;
      try {
        await li.scrollIntoViewIfNeeded();
        // 화면 위에 고정된 검색창·탭이 광고를 가리지 않게 숨긴다(캡처용, 클릭 없음)
        await page.evaluate(() => { for (const e of document.querySelectorAll('body *')) { const p = getComputedStyle(e).position; if (p === 'fixed' || p === 'sticky') e.style.visibility = 'hidden'; } });
        await page.waitForTimeout(1200);
        await li.screenshot({ path: path.join(outDir, 'capture', file) });
        ad.capture = file;
      } catch (e) { ad.capture = '캡처 실패: ' + e.message.split('\n')[0]; }
    }
    ads.push(ad);
  }
  return { ads };
}

(async () => {
  const [outDir, ...keywords] = process.argv.slice(2);
  fs.mkdirSync(path.join(outDir, 'capture'), { recursive: true });
  const browser = await chromium.launch();
  const ctx = {
    PC: await browser.newContext({ locale: 'ko-KR', viewport: { width: 1280, height: 1800 }, deviceScaleFactor: 1 }),
    MO: await browser.newContext({ ...devices['iPhone 13'], locale: 'ko-KR' }),
  };
  const pages = { PC: await ctx.PC.newPage(), MO: await ctx.MO.newPage() };
  const results = [];
  for (const kw of keywords) {
    for (const dev of (process.env.DEVICES || 'MO,PC').split(',')) {
      let r;
      try { r = await collect(pages[dev], kw, dev, outDir); } catch (e) { r = { ads: [], note: '수집 실패: ' + e.message.split('\n')[0] }; }
      results.push({ keyword: kw, device: dev, collectedAt: new Date().toISOString(), ...r });
      const hits = r.ads.filter((a) => a.target).map((a) => `${a.target}${a.rank}`).join(', ');
      console.log(`${kw} ${dev}: 광고 ${r.ads.length}개 ${r.note || ''} ${hits ? '| 대상: ' + hits : ''}`);
      fs.writeFileSync(path.join(outDir, 'raw.json'), JSON.stringify(results, null, 2));
      await sleep(5000 + Math.random() * 5000);
    }
  }
  await browser.close();
})();
