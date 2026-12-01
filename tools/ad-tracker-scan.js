// 경쟁사 웹사이트의 광고/분석 추적 스크립트를 탐지해 어떤 광고 채널을 쓰는지 추정합니다.
// 사용법: node tools/ad-tracker-scan.js https://example.com [https://other.com ...]
// 결과: 콘솔 표 + scan-results/<도메인>.json
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

// [이름, 채널, 의미, 요청 URL 정규식, (선택) 계정 ID 추출 정규식]
const SIGNATURES = [
  ['Meta Pixel', 'Meta(FB/IG) 광고', '전환 추적/리타게팅', /connect\.facebook\.net|facebook\.com\/tr/, /[?&]id=(\d+)/],
  ['Google Ads (gtag AW)', 'Google 검색/GDN/YouTube 광고', '전환 추적/리마케팅', /googleadservices\.com|googleads\.g\.doubleclick\.net|google\.com\/pagead|gtag\/js\?id=AW-/, /(AW-\d+)/],
  ['Google Analytics 4', '분석', '트래픽 분석', /google-analytics\.com\/g\/collect|gtag\/js\?id=G-/, /(G-[A-Z0-9]+)/],
  ['Google Tag Manager', '태그 관리', '다른 태그를 띄우는 컨테이너', /googletagmanager\.com\/gtm\.js/, /(GTM-[A-Z0-9]+)/],
  ['Google Ads 전환 라벨', 'Google Ads 전환 액션 설정됨', '실제 전환(문의·구매)을 광고 최적화에 사용 중', /send_to['"]?\s*[:,]\s*['"]AW-\d+\/[\w-]+/, /(AW-\d+\/[\w-]+)/],
  ['Floodlight (CM360·DV360)', 'Google 대행사급 디스플레이', '대규모 프로그래매틱 집행 신호', /fls\.doubleclick\.net|\/activityi/, /src=(\d+)/],
  ['Google Merchant Center', 'Google 쇼핑 광고', '상품 피드 연동(쇼핑/PMax 가능성)', /merchant-center-analytics\.goog/, null],
  ['BizSpring Logger', '국내 로그분석(광고 ROI)', '네이버·카카오 SA 유입/전환 분석에 주로 사용', /bizspring\.net|logger\.co\.kr/, /u=(\d+)/],
  ['Kakao JS SDK', '카카오 연동', '카톡 채널/공유/로그인(광고 픽셀은 아님)', /kakao(\.min)?\.js|kakao_js_sdk/, null],
  ['Naver 프리미엄 로그분석(wcs)', '네이버 검색광고', '네이버 SA 전환 추적', /wcs\.naver\.(net|com)/, /wa=([a-z0-9]+)/i],
  ['Naver GFA / 성과형 DA', '네이버 GFA(디스플레이)', '네이버 DA 전환 추적', /tivan\.naver\.com|gfa\.naver|nam\.veta\.naver/, null],
  ['Kakao Pixel', '카카오모먼트', '카카오 광고 전환 추적', /t1\.daumcdn\.net\/kas\/static\/kp\.js|kakao.*pixel|bc\.ad\.daum\.net/, null],
  ['TikTok Pixel', 'TikTok 광고', '전환 추적', /analytics\.tiktok\.com/, /sdkid=([A-Z0-9]+)/],
  ['X(Twitter) Pixel', 'X 광고', '전환 추적', /static\.ads-twitter\.com|analytics\.twitter\.com|t\.co\/i\/adsct/, /txn_id=([a-z0-9]+)/i],
  ['LinkedIn Insight', 'LinkedIn 광고', 'B2B 타겟팅', /snap\.licdn\.com|px\.ads\.linkedin\.com/, /pid=(\d+)/],
  ['Microsoft/Bing UET', 'Bing 검색광고', '전환 추적', /bat\.bing\.com/, /ti=(\d+)/],
  ['Pinterest Tag', 'Pinterest 광고', '전환 추적', /ct\.pinterest\.com|s\.pinimg\.com\/ct/, /tid=(\d+)/],
  ['Snap Pixel', 'Snapchat 광고', '전환 추적', /sc-static\.net|tr\.snapchat\.com/, null],
  ['Reddit Pixel', 'Reddit 광고', '전환 추적', /redditstatic\.com\/ads|alb\.reddit\.com/, null],
  ['Criteo', 'Criteo 리타게팅', '상품 리타게팅(커머스)', /criteo\.(com|net)/, null],
  ['Mobon / Dable / Taboola / Outbrain', '네이티브/리타게팅 네트워크', '국내외 네이티브 광고', /mobon\.net|dable\.io|taboola\.com|outbrain\.com/, null],
  ['Moloco', 'Moloco', '프로그래매틱 리타게팅', /moloco/, null],
  ['AppsFlyer / Adjust / Airbridge / Branch', 'MMA(앱 광고 측정)', '앱 설치 캠페인 집행 신호', /appsflyer\.com|adjust\.com|airbridge\.io|branch\.io/, null],
  ['Hotjar / Clarity', 'UX 분석', '히트맵/세션 녹화', /hotjar\.com|clarity\.ms/, null],
  ['Amplitude / Mixpanel', '제품 분석', '퍼널 분석', /amplitude\.com|mixpanel\.com/, null],
  ['Channel.io / Braze / HubSpot', 'CRM/마케팅 자동화', '리텐션 마케팅', /channel\.io|braze\.com|hs-scripts\.com|hubspot\.com/, null],
  ['Impact / PartnerStack / CJ / Rakuten', '제휴(어필리에이트)', '제휴 마케팅 운영 신호', /impact\.com|impactradius|partnerstack|emjcd\.com|linksynergy/, null],
];

async function scan(url) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ locale: 'ko-KR', userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36' });
  const page = await ctx.newPage();
  const requests = [];
  let loadError = null;
  let mainStatus = null;
  page.on('response', (r) => { if (r.request().isNavigationRequest() && r.frame() === page.mainFrame()) mainStatus = r.status(); });
  page.on('request', (r) => requests.push(r.url()));
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await page.waitForTimeout(6000); // 지연 로드 태그(GTM 하위 태그 등) 대기
    await page.mouse.wheel(0, 3000); // 스크롤 트리거 태그
    await page.waitForTimeout(3000);
  } catch (e) {
    loadError = e.message.split('\n')[0];
  }
  const html = await page.content().catch(() => '');
  const status = mainStatus;
  await browser.close();

  const haystack = requests.concat([html]);
  const found = [];
  for (const [name, channel, meaning, re, idRe] of SIGNATURES) {
    const hits = haystack.filter((u) => re.test(u));
    if (!hits.length) continue;
    const ids = new Set();
    if (idRe) for (const h of hits) { const g = new RegExp(idRe.source, 'g' + idRe.flags.replace('g', '')); let m; while ((m = g.exec(h))) ids.add(m[1]); }
    found.push({ name, channel, meaning, ids: [...ids].slice(0, 5), sampleRequest: hits.find((h) => h !== html)?.slice(0, 200) || '(HTML 소스에서 발견)' });
  }
  const thirdPartyHosts = [...new Set(requests.map((u) => { try { return new URL(u).hostname; } catch { return null; } }).filter(Boolean))]
    .filter((h) => !h.endsWith(new URL(url).hostname.replace(/^www\./, '')));
  if (status >= 400) loadError = `HTTP ${status} (접근 차단/오류 페이지 — 해외·클라우드 IP 차단 가능성)`;
  return { url, status, loadError, scannedAt: new Date().toISOString(), requestCount: requests.length, found, thirdPartyHosts };
}

(async () => {
  const urls = process.argv.slice(2);
  if (!urls.length) { console.log('사용법: node tools/ad-tracker-scan.js <URL> [URL...]'); process.exit(1); }
  fs.mkdirSync('scan-results', { recursive: true });
  for (const url of urls) {
    const r = await scan(url);
    const file = path.join('scan-results', new URL(url).hostname + '.json');
    fs.writeFileSync(file, JSON.stringify(r, null, 2));
    console.log(`\n=== ${url}  (요청 ${r.requestCount}건) ===`);
    if (r.loadError && (r.requestCount <= 1 || r.status >= 400)) { console.log(`접속 실패: ${r.loadError}`); continue; }
    if (r.loadError) console.log(`(로드 경고: ${r.loadError} — 일부 결과만 수집)`);
    if (!r.found.length) console.log('알려진 광고/분석 태그 미발견 (서버사이드 태깅 또는 동의 배너 뒤 로드 가능성)');
    for (const f of r.found) console.log(`- ${f.name} → ${f.channel} | ${f.meaning}${f.ids.length ? ' | ID: ' + f.ids.join(', ') : ''}`);
    console.log(`  기타 3rd-party 호스트 ${r.thirdPartyHosts.length}개 → ${file}`);
  }
})();
