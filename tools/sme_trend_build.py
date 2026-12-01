"""SME 공사·네트워크 키워드 월별 추이 자료 생성 (추이표.xlsx, 차트 PNG, 분석 수치 출력).

입력: <폴더>/google_monthly_KR.json (Builders HQ, Google Ads 키워드플래너 월별 검색수)
사용: python3 tools/sme_trend_build.py <폴더>
"""
import json, os, sys, statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

OUT = sys.argv[1]
d = json.load(open(os.path.join(OUT, "google_monthly_KR.json")))
M = d["_months"]
G = {
    "1 랜공사": ["랜공사", "사무실랜공사", "랜선공사", "랜선설치", "랜공사비용"],
    "2 네트워크공사": ["네트워크공사", "사무실네트워크", "네트워크구축", "통신공사", "구내통신공사", "정보통신공사"],
    "3 사무실 통신": ["사무실인터넷", "사무실인터넷설치", "기업인터넷", "인터넷전화", "사무실전화"],
    "4 무선, 보안": ["와이파이설치", "무선AP설치", "사무실와이파이", "CCTV설치", "방화벽"],
    "5 이전, 개업 신호": ["사무실이전", "사무실이사", "사무실개업", "인테리어공사"],
}
# 평소(중앙값)의 5배를 넘는 달이 있는 키워드 = 변동 이상 키워드
OUTLIER = {k for ks in G.values() for k in ks if any(x > 5 * st.median(d[k]) for x in d[k])}
LEVEL_SHIFT = {"CCTV설치"}  # 2026-05부터 수준이 1/10로 떨어짐(구조 변화, 원인 미확인)
UNSTABLE = OUTLIER | LEVEL_SHIFT

def gsum(ks):
    return [sum(d[k][i] for k in ks) for i in range(len(M))]

series = {}
for g, ks in G.items():
    series[(g, "전체")] = gsum(ks)
    stable = [k for k in ks if k not in UNSTABLE]
    if stable and len(stable) < len(ks):
        series[(g, "안정 키워드만")] = gsum(stable)

def by_year(v):
    y = {}
    for m, x in zip(M, v):
        y.setdefault(m[:4], {})[int(m[5:])] = x
    return y

# ---------- 분석 수치 ----------
report = {}
for (g, kind), v in series.items():
    y = by_year(v)
    info = {}
    for yr, mm in y.items():
        hi = max(mm.values()); lo = min(mm.values())
        info[yr] = {"성수기": [m for m, x in mm.items() if x == hi], "비수기": [m for m, x in mm.items() if x == lo], "합계": sum(mm.values()), "개월": len(mm)}
    s25 = sum(y["2025"][m] for m in range(1, 11)); s26 = sum(y["2026"][m] for m in range(1, 11))
    info["2026vs2025_1_10월"] = round((s26 / s25 - 1) * 100, 1) if s25 else None
    info["월별증감"] = {m: (round((y["2026"][m] / y["2025"][m] - 1) * 100) if y["2025"][m] else None) for m in range(1, 11)}
    report[f"{g} [{kind}]"] = info
kw_yoy = {}
for ks in G.values():
    for k in ks:
        y = by_year(d[k]); s25 = sum(y["2025"][m] for m in range(1, 11)); s26 = sum(y["2026"][m] for m in range(1, 11))
        kw_yoy[k] = round((s26 / s25 - 1) * 100, 1) if s25 else None

# 시차: 이전·개업 신호(안정 키워드) 전월 대비 변화와 공사 묶음(안정 키워드) 변화의 상관, 0~3개월 늦춤
def pct_change(v):
    return [(v[i] / v[i - 1] - 1) if v[i - 1] else 0 for i in range(1, len(v))]
def corr(a, b):
    n = min(len(a), len(b)); a, b = a[:n], b[:n]
    ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
    return round(num / den, 2) if den else None
sig = pct_change(gsum(["사무실이전", "사무실이사", "인테리어공사"]))
lag = {}
for name, ks in {"랜선설치": ["랜선설치"], "네트워크(안정)": ["사무실네트워크", "네트워크구축", "통신공사", "구내통신공사", "정보통신공사"], "사무실 통신": G["3 사무실 통신"], "와이파이설치": ["와이파이설치"]}.items():
    tgt = pct_change(gsum(ks))
    lag[name] = {L: corr(sig[: len(sig) - L], tgt[L:]) for L in range(0, 4)}

json.dump({"report": report, "kw_yoy": kw_yoy, "lag": lag, "outlier": sorted(OUTLIER), "level_shift": sorted(LEVEL_SHIFT)}, open(os.path.join(OUT, "analysis.json"), "w"), ensure_ascii=False, indent=1)

# ---------- 엑셀 ----------
H = Font(bold=True, color="FFFFFF"); HF = PatternFill("solid", fgColor="1F2937")
RED = PatternFill("solid", fgColor="FEE2E2"); YEL = PatternFill("solid", fgColor="FEF9C3")
wb = Workbook()
ws = wb.active; ws.title = "안내"
notes = [
    ["SME 공사·네트워크 키워드 검색 추이 (작성 2026-12-01)"],
    [""],
    ["출처", "Google Ads 키워드플래너 (Builders HQ 경유), 대한민국, 한국어, 구글 검색 네트워크"],
    ["값의 뜻", "구글 월 검색수 추정치 (절대값, 구글이 정한 구간으로 반올림). 네이버 데이터랩 상대지수(최대 100)가 아님"],
    ["기간", "2024-01 ~ 2026-10 (2026-11 값은 아직 제공되지 않음)"],
    ["네이버 데이터랩", "미확인. 이 작업 환경에서 datalab.naver.com 접속이 허용되지 않아 조회하지 못함"],
    ["네이버 키워드도구 최근 30일", "미확인. Docca 네이버 검색광고 조회가 유료 플랜 필요로 막힘. '최근 30일' 시트에 구글 2026-10 값을 참고로만 적음"],
    ["주의 1 (변동 이상)", "평소(중앙값)의 5배를 넘는 달이 있는 키워드: " + ", ".join(sorted(OUTLIER)) + ". 원인 미확인. 이 키워드들이 묶음 합계를 좌우하므로 '안정 키워드만' 값도 함께 봄"],
    ["주의 2 (수준 변화)", "CCTV설치: 2026-05부터 월 1.3~1.6천으로 이전(1~3만)의 약 1/10. 원인 미확인(구글 집계 방식 변화 가능성, 추정)"],
    ["색 표시", "키워드별 시트에서 빨간 칸 = 그 키워드 중앙값의 5배 초과 달"],
]
for r in notes: ws.append(r)
ws.column_dimensions["A"].width = 26; ws.column_dimensions["B"].width = 120
ws["A1"].font = Font(bold=True, size=13)

def sheet(title, head, rows, widths):
    s = wb.create_sheet(title); s.append(head)
    for c in s[1]: c.font = H; c.fill = HF; c.alignment = Alignment(horizontal="center")
    for r in rows: s.append(r)
    for i, w in enumerate(widths, 1): s.column_dimensions[get_column_letter(i)].width = w
    s.freeze_panes = "C2"
    return s

rows = [[g, kind] + v for (g, kind), v in series.items()]
sheet("묶음별 월별", ["묶음", "구분"] + M, rows, [18, 14] + [8] * len(M))
rows = []
for g, ks in G.items():
    for k in ks: rows.append([g, k] + d[k])
s = sheet("키워드별 월별", ["묶음", "키워드"] + M, rows, [18, 16] + [8] * len(M))
for row in s.iter_rows(min_row=2):
    k = row[1].value; med = st.median(d[k])
    for c in row[2:]:
        if c.value > 5 * med: c.fill = RED
rows = []
for g, ks in G.items():
    tot = {yr: sum(sum(by_year(d[k])[yr].values()) for k in ks) for yr in ["2024", "2025", "2026"]}
    for k in ks:
        y = by_year(d[k])
        rows.append([g, k] + [round(sum(y[yr].values()) / tot[yr] * 100, 1) if tot[yr] else None for yr in ["2024", "2025", "2026"]] + [kw_yoy[k], "변동 이상" if k in OUTLIER else ("수준 변화" if k in LEVEL_SHIFT else "")])
sheet("묶음 안 비중", ["묶음", "키워드", "2024 비중%", "2025 비중%", "2026(1~10월) 비중%", "2026 vs 2025 (1~10월) 증감%", "주의"], rows, [18, 16, 11, 11, 16, 22, 10])
rows = []
for name, info in report.items():
    rows.append([name] + [info["월별증감"][m] for m in range(1, 11)] + [info["2026vs2025_1_10월"]])
sheet("2026 vs 2025 같은 달", ["묶음 [구분]"] + [f"{m}월 증감%" for m in range(1, 11)] + ["1~10월 합계 증감%"], rows, [34] + [10] * 11)
rows = [[g, k, d[k][-1], "미확인", "미확인"] for g, ks in G.items() for k in ks]
sheet("최근 30일", ["묶음", "키워드", "구글 2026-10 월 검색수 (참고)", "네이버 PC 30일", "네이버 모바일 30일"], rows, [18, 16, 26, 16, 18])
wb.save(os.path.join(OUT, "추이표.xlsx"))

# ---------- 차트 ----------
fp = font_manager.FontProperties(fname=[f.fname for f in font_manager.fontManager.ttflist if "WenQuanYi Zen Hei" in f.name][0])
plt.rcParams["font.family"] = fp.get_name()
os.makedirs(os.path.join(OUT, "차트"), exist_ok=True)
COL = {"2024": "#9CA3AF", "2025": "#2563EB", "2026": "#DC2626"}
for g in G:
    kinds = [k for (gg, k) in series if gg == g]
    fig, axes = plt.subplots(1, len(kinds), figsize=(7 * len(kinds), 4.2), dpi=150, squeeze=False)
    for ax, kind in zip(axes[0], kinds):
        y = by_year(series[(g, kind)])
        for yr, mm in y.items():
            xs = sorted(mm); ax.plot(xs, [mm[m] for m in xs], marker="o", lw=2, color=COL[yr], label=yr + ("(1~10월)" if yr == "2026" else ""))
        ax.set_xticks(range(1, 13)); ax.set_xticklabels([f"{m}월" for m in range(1, 13)])
        ax.set_title(f"{g} [{kind}]", fontsize=12); ax.set_ylabel("구글 월 검색수")
        ax.grid(alpha=0.25); ax.legend()
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.text(0.5, 0.015, "출처: Google Ads 키워드플래너(한국). 네이버 데이터랩 아님", ha="center", fontsize=9)
    fig.savefig(os.path.join(OUT, "차트", f"{g.replace(', ', '_').replace(' ', '_')}.png")); plt.close(fig)
print(json.dumps({"report": report, "kw_yoy": kw_yoy, "lag": lag, "outlier": sorted(OUTLIER)}, ensure_ascii=False, indent=1))
