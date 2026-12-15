"""Notion 체크리스트/이슈 로그 JSON -> Obsidian 노트(frontmatter) + .base 보기.
usage: python3 -I to_obsidian.py <checklist.json> <issues.json> <vault_dir>
노트 파일은 매번 다시 만든다(노션이 원본). 노트 본문 아래 '## 메모' 이하에 적은 내용만 보존한다.
"""
import json, re, sys, os, unicodedata

ck_path, is_path, vault = sys.argv[1:4]
MEMO = "## 메모"

def yaml_str(v):
    if v is None or v == "":
        return '""'
    return json.dumps(str(v), ensure_ascii=False)  # JSON string == valid YAML double-quoted scalar

def safe_name(title, nid):
    t = unicodedata.normalize("NFC", title or "제목 없음")
    t = re.sub(r'[\\/:*?"<>|#^\[\]\n\r\t]', " ", t)
    t = re.sub(r"\s+", " ", t).strip()[:80].rstrip(" .")
    return f"{t or '제목 없음'} ({nid[-8:]})"

def nid_of(url):
    m = re.search(r"([0-9a-f]{32})", (url or "").replace("-", ""))
    return m.group(1) if m else (url or "x" * 32)

def keep_memo(path):
    if not os.path.exists(path):
        return ""
    s = open(path, encoding="utf-8").read()
    i = s.find("\n" + MEMO)
    return s[i + 1:] if i >= 0 else ""

def write_notes(rows, folder, fields, title_key, body_keys, extra=None):
    os.makedirs(folder, exist_ok=True)
    existing = {f for f in os.listdir(folder) if f.endswith(".md")}
    written = set()
    for r in rows:
        nid = nid_of(r.get("url"))
        fname = safe_name(r.get(title_key), nid) + ".md"
        # 제목이 바뀌어도 같은 노션 ID 파일을 이어받는다
        old = next((f for f in existing if f.endswith(f"({nid[-8:]}).md")), None)
        memo = keep_memo(os.path.join(folder, old)) if old else ""
        if old and old != fname:
            os.remove(os.path.join(folder, old))
        lines = ["---"]
        for k, prop in fields:
            v = r.get(k)
            if prop in ("완료",):
                lines.append(f"{prop}: {'true' if v == '__YES__' else 'false'}")
            else:
                lines.append(f"{prop}: {yaml_str(v)}")
        lines.append(f"notion: {yaml_str(r.get('url'))}")
        lines.append("---")
        lines.append(f"# {r.get(title_key) or '제목 없음'}")
        for bk, label in body_keys:
            v = r.get(bk)
            if v:
                lines.append(f"\n## {label}\n{v}")
        out = "\n".join(lines) + "\n\n" + (memo or MEMO + "\n")
        with open(os.path.join(folder, fname), "w", encoding="utf-8") as f:
            f.write(out)
        written.add(fname)
    # 노션에서 지워진 항목은 _삭제됨 폴더로 옮긴다(바로 지우지 않음)
    for f in existing - written:
        if any(f.endswith(f"({nid_of(r.get('url'))[-8:]}).md") for r in rows):
            continue
        os.makedirs(os.path.join(folder, "_삭제됨"), exist_ok=True)
        os.replace(os.path.join(folder, f), os.path.join(folder, "_삭제됨", f))
    return len(written)

ck = json.load(open(ck_path, encoding="utf-8"))
iss = json.load(open(is_path, encoding="utf-8")) if os.path.exists(is_path) else []

n1 = write_notes(
    ck, os.path.join(vault, "체크리스트"),
    [("상태", "상태"), ("프로젝트", "프로젝트"), ("완료", "완료"),
     ("date:기간:start", "시작"), ("date:기간:end", "종료"),
     ("출처", "출처"), ("createdTime", "생성"), ("최종 갱신", "노션_갱신")],
    "할일", [("내용", "내용"), ("다음 액션", "다음 액션"), ("비고", "비고")])
n2 = write_notes(
    iss, os.path.join(vault, "이슈 로그"),
    [("Status", "상태"), ("date:Due:start", "기한"), ("createdTime", "생성")],
    "Task name", [])
print(f"checklist notes={n1} issue notes={n2}")
