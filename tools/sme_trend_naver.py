"""네이버 데이터랩 일간 지수 → 월별 상대지수 추이표·차트·분석 (구글 수치는 참고 시트)

사용: python3 tools/sme_trend_naver.py <폴더>
입력: <폴더>/naver_datalab_daily.json, <폴더>/google_monthly_KR.json
"""
import json, os, sys, statistics as st
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

OUT = sys.argv[1]
raw = json.load(open(os.path.join(OUT, "naver_datalab_daily.json")))
gg = json.load(open(os.path.join(OUT, "google_monthly_KR.json")))
G = {
    "랜공사": ["랜공사", "사무실랜공사", "랜선공사", "랜선설치", "랜공사비용"],
    "네트워크공사": ["네트워크공사", "사무실네트워크", "네트워크구축", "통신공사", "구내통신공사", "정보통신공사"],
    "사무실 통신": ["사무실인터넷", "사무실인터넷설치", "기업인터넷", "인터넷전화", "사무실전화"],
    "무선, 보안": ["와이파이설치", "무선AP설치", "사무실와이파이", "CCTV설치", "방화벽"],
    "이전, 개업 신호": ["사무실이전", "사무실이사", "사무실개업", "인테리어공사"],
}
M = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13)][:35]  # 2024-01 ~ 2026-11

def monthly_sum(daily):
    s = defaultdict(float)
    for p, v in daily.items():
        s[f"{p[:4]}-{p[4:6]}"] += v
    return [s.get(m, 0.0) for m in M]

def scale100(series_dict):
    mx = max(max(v) for v in series_dict.values()) or 1
    return {k: [round(x / mx * 100, 1) for x in v] for k, v in series_dict.items()}

# A. 묶음끼리 비교 (한 조회 안에서 상대지수)
bundle = scale100({g: monthly_sum(raw["묶음 비교"][g]) for g in G})
# B. 묶음 안 키워드 (한 조회 안에서 상대지수, 네트워크공사는 앵커로 이어 붙임)
kw = {}
for g, ks in G.items():
    part = {k: monthly_sum(raw[g][k]) for k in raw[g]}
    extra = raw.get(g + " (추가)")
    if extra:
        anchor = ks[0]
        a1 = sum(part[anchor]); a2 = sum(monthly_sum(extra[anchor]))
        f = a1 / a2 if a2 else 1
        for k in extra:
            if k != anchor:
                part[k] = [x * f for x in monthly_sum(extra[k])]
    kw[g] = scale100({k: part[k] for k in ks})

def by_year(v):
    y = {}
    for m, x in zip(M, v):
        y.setdefault(m[:4], {})[int(m[5:])] = x
    return y

def yoy(v, months=range(1, 12)):
    y = by_year(v); a = sum(y["2025"][m] for m in months); b = sum(y["2026"][m] for m in months)
    return round((b / a - 1) * 100, 1) if a else None

report = {}
for g, v in bundle.items():
    y = by_year(v); info = {}
    for yr, mm in y.items():
        hi = max(mm.values()); lo = min(mm.values())
        top3 = sorted(mm, key=lambda m: -mm[m])[:3]; low3 = sorted(mm, key=lambda m: mm[m])[:3]
        info[yr] = {"최고": [m for m in mm if mm[m] == hi], "최저": [m for m in mm if mm[m] == lo], "상위3": top3, "하위3": low3}
    info["2026vs2025_1_11월"] = yoy(v)
    info["월별증감"] = {m: (round((y["2026"][m] / y["2025"][m] - 1) * 100) if y["2025"][m] else None) for m in range(1, 12)}
    info["상반기증감"] = yoy(v, range(1, 7)); info["하반기(7~11)증감"] = yoy(v, range(7, 12))
    report[g] = info
kw_yoy = {k: yoy(v) for g in kw for k, v in kw[g].items()}
share = {}
for g in kw:
    for yr in ("2024", "2025", "2026"):
        tot = sum(sum(by_year(v)[yr].values()) for v in kw[g].values())
        for k, v in kw[g].items():
            share.setdefault(k, {})[yr] = round(sum(by_year(v)[yr].values()) / tot * 100, 1) if tot else None

def pct(v): return [(v[i] / v[i - 1] - 1) if v[i - 1] else 0 for i in range(1, len(v))]
def corr(a, b):
    n = min(len(a), len(b)); a, b = a[:n], b[:n]; ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b)); den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5
    return round(num / den, 2) if den else None
sig = pct(bundle["이전, 개업 신호"])
lag = {g: {L: corr(sig[: len(sig) - L], pct(bundle[g])[L:]) for L in range(4)} for g in G if g != "이전, 개업 신호"}
# 같은 달 수준끼리 상관(계절 패턴 유사도)
level_corr = {g: corr(bundle["이전, 개업 신호"], bundle[g]) for g in G if g != "이전, 개업 신호"}
json.dump({"bundle": bundle, "kw": kw, "report": report, "kw_yoy": kw_yoy, "share": share, "lag": lag, "level_corr": level_corr}, open(os.path.join(OUT, "analysis_naver.json"), "w"), ensure_ascii=False, indent=1)

# ---------- 엑셀 ----------
H = Font(bold=True, color="FFFFFF"); HF = PatternFill("solid", fgColor="1F2937")
wb = Workbook(); ws = wb.active; ws.title = "안내"
for r in [
    ["SME 공사·네트워크 키워드 검색어 추이 (작성 2026-12-01)"], [""],
    ["주 자료", "네이버 데이터랩 검색어트렌드 (전체 기기, 전체 성별, 전체 연령). 2024-01-01 ~ 2026-11-30 일간 지수를 받아 월별로 합산"],
    ["값의 뜻", "상대지수. 같은 조회 안에서 검색량이 가장 많은 달 = 100. 다른 시트(조회)끼리는 숫자를 직접 비교할 수 없음"],
    ["월간 대신 일간", "데이터랩 웹 요청에서 월간 단위는 거절되어(INVALID_PARAMS) 일간을 받아 합산함. 월 합계 기준이라 데이터랩 화면의 월간 값과 소수점 차이가 날 수 있음"],
    ["묶음 비교 시트", "5개 묶음을 한 번에 조회한 값(묶음끼리 크기 비교 가능)"],
    ["키워드별 시트", "묶음마다 키워드를 따로 조회한 값(같은 묶음 안에서만 비교 가능). 네트워크공사 묶음은 키워드가 6개라 2번 조회하고 '네트워크공사'를 기준으로 이어 붙임"],
    ["0 값", "데이터랩은 검색량이 적은 날을 0으로 줌. 무선AP설치, 사무실와이파이, 사무실개업, 구내통신공사는 0인 날이 많아 월 값이 거칠다"],
    ["절대 검색수", "네이버 키워드도구 최근 30일 PC, 모바일 검색수는 미확인(검색광고 API 접근 불가). '구글 참고' 시트에 구글 월 검색수를 참고로 둠"],
]: ws.append(r)
ws.column_dimensions["A"].width = 18; ws.column_dimensions["B"].width = 120; ws["A1"].font = Font(bold=True, size=13)

def sheet(title, head, rows, widths, freeze="B2"):
    s = wb.create_sheet(title); s.append(head)
    for c in s[1]: c.font = H; c.fill = HF; c.alignment = Alignment(horizontal="center")
    for r in rows: s.append(r)
    for i, w in enumerate(widths, 1): s.column_dimensions[get_column_letter(i)].width = w
    s.freeze_panes = freeze; return s

sheet("묶음 비교 (네이버)", ["묶음"] + M, [[g] + v for g, v in bundle.items()], [16] + [7] * len(M))
rows = [[g, k] + v for g in kw for k, v in kw[g].items()]
sheet("키워드별 (네이버)", ["묶음", "키워드"] + M, rows, [16, 16] + [7] * len(M), "C2")
rows = [[g, k, share[k]["2024"], share[k]["2025"], share[k]["2026"], kw_yoy[k]] for g in kw for k in kw[g]]
sheet("묶음 안 비중 (네이버)", ["묶음", "키워드", "2024 비중%", "2025 비중%", "2026(1~11월) 비중%", "2026 vs 2025 (1~11월) 증감%"], rows, [16, 16, 11, 11, 18, 24], "C2")
rows = [[g] + [report[g]["월별증감"][m] for m in range(1, 12)] + [report[g]["상반기증감"], report[g]["하반기(7~11)증감"], report[g]["2026vs2025_1_11월"]] for g in G]
sheet("2026 vs 2025 같은 달", ["묶음"] + [f"{m}월%" for m in range(1, 12)] + ["1~6월%", "7~11월%", "1~11월%"], rows, [16] + [8] * 14)
rows = [[g, ", ".join(f"{m}월" for m in report[g][yr]["상위3"]), ", ".join(f"{m}월" for m in report[g][yr]["하위3"]), yr] for g in G for yr in ("2024", "2025", "2026")]
sheet("성수기 비수기", ["묶음", "상위 3개월(높은 순)", "하위 3개월(낮은 순)", "연도"], rows, [16, 26, 26, 8])
rows = [[g, k, "미확인", "미확인", gg[k][-1]] for g, ks in G.items() for k in ks]
sheet("최근 30일", ["묶음", "키워드", "네이버 PC 30일", "네이버 모바일 30일", "참고: 구글 2026-10 월 검색수"], rows, [16, 16, 14, 16, 26], "C2")
rows = [[g, k] + gg[k] for g, ks in G.items() for k in ks]
sheet("구글 참고", ["묶음", "키워드"] + gg["_months"], rows, [16, 16] + [7] * len(gg["_months"]), "C2")
wb.save(os.path.join(OUT, "추이표.xlsx"))

# ---------- 차트 ----------
fp = font_manager.FontProperties(fname=[f.fname for f in font_manager.fontManager.ttflist if "WenQuanYi Zen Hei" in f.name][0])
plt.rcParams["font.family"] = fp.get_name()
cdir = os.path.join(OUT, "차트")
for f in os.listdir(cdir): os.remove(os.path.join(cdir, f))
COL = {"2024": "#9CA3AF", "2025": "#2563EB", "2026": "#DC2626"}
for i, g in enumerate(G, 1):
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.4), dpi=150)
    y = by_year(bundle[g])
    for yr, mm in y.items():
        xs = sorted(mm); axes[0].plot(xs, [mm[m] for m in xs], marker="o", lw=2, color=COL[yr], label=yr + ("(1~11월)" if yr == "2026" else ""))
    axes[0].set_xticks(range(1, 13)); axes[0].set_xticklabels([f"{m}월" for m in range(1, 13)])
    axes[0].set_title(f"{g} 묶음 월별 (연도 비교)"); axes[0].set_ylabel("상대지수 (5개 묶음 중 최대 달 = 100)"); axes[0].grid(alpha=.25); axes[0].legend()
    for k, v in kw[g].items():
        axes[1].plot(range(len(M)), v, lw=1.6, label=k)
    axes[1].set_xticks(range(0, len(M), 3)); axes[1].set_xticklabels([M[j][2:] for j in range(0, len(M), 3)], rotation=45)
    axes[1].set_title(f"{g} 묶음 안 키워드별"); axes[1].set_ylabel("상대지수 (묶음 안 최대 = 100)"); axes[1].grid(alpha=.25); axes[1].legend(fontsize=8)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.text(.5, .015, "출처: 네이버 데이터랩 검색어트렌드 (일간 지수를 월 합산, 2024-01 ~ 2026-11)", ha="center", fontsize=9)
    fig.savefig(os.path.join(cdir, f"{i}_{g.replace(', ', '_').replace(' ', '_')}.png")); plt.close(fig)
# 묶음 전체 비교 한 장
fig, ax = plt.subplots(figsize=(12, 4.6), dpi=150)
for g, v in bundle.items(): ax.plot(range(len(M)), v, lw=2, label=g)
ax.set_xticks(range(0, len(M), 2)); ax.set_xticklabels([M[j][2:] for j in range(0, len(M), 2)], rotation=45)
ax.set_title("5개 묶음 월별 비교"); ax.set_ylabel("상대지수 (최대 달 = 100)"); ax.grid(alpha=.25); ax.legend()
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.text(.5, .015, "출처: 네이버 데이터랩 검색어트렌드", ha="center", fontsize=9)
fig.savefig(os.path.join(cdir, "0_묶음_전체비교.png")); plt.close(fig)
