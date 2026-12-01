"""네이버 데이터랩 검색어트렌드 조회 (로그인 없이, 웹 화면과 같은 요청).

- 한 번에 주제어 최대 5개, 주제어마다 검색어 최대 20개.
- 웹 화면이 월간 단위 요청을 이 경로로는 거절해서(INVALID_PARAMS), 일간 지수를 받아 월별로 합산한다.
- 월별 값은 같은 조회 안에서 가장 큰 달을 100으로 다시 맞춘 상대지수다(데이터랩 원리와 같음).
"""
import http.cookiejar, json, re, time, urllib.parse, urllib.request
from collections import defaultdict

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
BASE = "https://datalab.naver.com"
_jar = http.cookiejar.CookieJar()
_op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(_jar))


def _req(url, data=None, xhr=False):
    h = {"User-Agent": UA, "Referer": BASE + "/keyword/trendSearch.naver"}
    if xhr:
        h["X-Requested-With"] = "XMLHttpRequest"
    body = urllib.parse.urlencode(data).encode() if data else None
    with _op.open(urllib.request.Request(url, data=body, headers=h), timeout=40) as r:
        return r.read().decode("utf-8")


def query_daily(groups, start="20240101", end="20261130", device="", gender="", age=""):
    """groups: {주제어: [검색어,...]} (최대 5개). 반환: {주제어: {YYYYMMDD: 값}}"""
    assert 1 <= len(groups) <= 5
    _req(BASE + "/keyword/trendSearch.naver")
    qg = "__OUML__".join(f"{name}__SZLIG__{','.join(kws)}" for name, kws in groups.items())
    res = json.loads(_req(BASE + "/qcHash.naver", {"queryGroups": qg, "startDate": start, "endDate": end, "timeUnit": "date", "gender": gender, "age": age, "device": device}, xhr=True))
    if not res.get("success"):
        raise RuntimeError(res)
    html = _req(f"{BASE}/keyword/trendResult.naver?hashKey={res['hashKey']}")
    m = re.search(r'data-timedimension="date">(\[.*?\])</', html, re.S)
    if not m:
        raise RuntimeError("결과 데이터를 찾지 못함")
    out = {}
    for item in json.loads(m.group(1)):
        out[item["title"]] = {d["period"]: float(d["value"]) for d in item["data"]}
    return out


def to_monthly(daily):
    """일간 → 월 합계 → 조회 전체에서 가장 큰 달 = 100"""
    sums = {t: defaultdict(float) for t in daily}
    for t, s in daily.items():
        for p, v in s.items():
            sums[t][f"{p[:4]}-{p[4:6]}"] += v
    mx = max(v for s in sums.values() for v in s.values()) or 1
    return {t: {m: round(v / mx * 100, 2) for m, v in sorted(s.items())} for t, s in sums.items()}


if __name__ == "__main__":
    import sys
    groups = json.loads(sys.argv[1])
    print(json.dumps(to_monthly(query_daily(groups)), ensure_ascii=False, indent=1))
    time.sleep(1)
