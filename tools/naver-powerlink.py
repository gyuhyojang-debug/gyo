"""네이버 파워링크(검색광고) 수집기.

키워드마다 광고 더보기 페이지(ad.search.naver.com)를 읽어 순위·표시URL·제목·설명을 모으고,
경쟁사 도메인이 어느 키워드에 몇 위로 노출되는지 정리합니다.

사용법:
  python3 tools/naver-powerlink.py --watch pbiz06,plusbiz,bonanet "LTE 라우터" "고정IP" ...
결과: scan-results/powerlink.csv (전체) + 콘솔 요약(경쟁사 노출만)
"""
import argparse, csv, html, json, os, re, sys, time, urllib.parse, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def fetch(keyword):
    url = "https://ad.search.naver.com/search.naver?where=ad&query=" + urllib.parse.quote(keyword)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko-KR"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def parse(page):
    ads = []
    # 광고 한 개 = tit_wrap 앵커(제목) + 바로 뒤 desc_area(설명)
    for m in re.finditer(r'<a class="tit_wrap".*?data-nlog-params=\'(\{.*?\})\'>(.*?)</a>(.*?)(?=<a class="tit_wrap"|$)', page, re.S):
        params = json.loads(m.group(1))
        titles = [clean(t) for t in re.findall(r'<span class="lnk_tit">(.*?)</span>', m.group(2), re.S)]
        desc = re.search(r'class="link_desc"[^>]*>(.*?)</a>', m.group(3), re.S)
        ads.append({
            "rank": int(params.get("cr_rank_legacy", 0) or 0),
            "display_url": params.get("display_url", ""),
            "title": " | ".join(t for t in titles if t),
            "desc": clean(desc.group(1)) if desc else "",
        })
    # 같은 광고가 여러 블록에 반복될 수 있으니 순위+URL 기준 중복 제거
    seen, out = set(), []
    for a in ads:
        k = (a["rank"], a["display_url"])
        if k not in seen:
            seen.add(k)
            out.append(a)
    return sorted(out, key=lambda a: a["rank"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keywords", nargs="+")
    ap.add_argument("--watch", default="", help="경쟁사 도메인 일부(쉼표 구분)")
    ap.add_argument("--out", default="scan-results/powerlink.csv")
    a = ap.parse_args()
    watch = [w.strip().lower() for w in a.watch.split(",") if w.strip()]
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    rows = []
    for kw in a.keywords:
        try:
            ads = parse(fetch(kw))
        except Exception as e:
            print(f"[{kw}] 실패: {e}", file=sys.stderr)
            continue
        hits = [x for x in ads if any(w in x["display_url"].lower() for w in watch)]
        print(f"\n# {kw}  (광고 {len(ads)}개)")
        for x in hits:
            print(f"  {x['rank']:>2}위 {x['display_url']}\n      제목: {x['title']}\n      설명: {x['desc']}")
        if watch and not hits:
            print("  (경쟁사 노출 없음)")
        rows += [{"keyword": kw, **x} for x in ads]
        time.sleep(1.5)
    with open(a.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["keyword", "rank", "display_url", "title", "desc"])
        w.writeheader()
        w.writerows(rows)
    print(f"\n전체 {len(rows)}건 → {a.out}")


if __name__ == "__main__":
    main()
