# gyo
규효의 클라우드 저장소

## Craft Anything: 경쟁사 랜딩 분석 설정

[Craft Anything](https://github.com/storytold/craft-anything)을 **Clean room 전용**으로 Claude Code에 연결합니다.
방문자 화면(캡처, 텍스트, 레이아웃, 색상)만 보고, 페이지 코드·로그인·Deep 모드는 쓰지 않습니다.

| 파일 | 역할 |
|---|---|
| `bin/craft-anything-mcp` | `craft-anything-cli --clean-room mcp --restricted --allow-web --allow-capture` 실행 |
| `.mcp.json` | 이 폴더에서 Claude Code를 열면 MCP 서버 연결 |
| `.claude/settings.json` | 분석용 도구 18개는 자동 허용, Deep 전환·로그인·JS 분석 등 17개는 차단 |
| `.claude/skills/competitor-landing-review` | 분석 순서와 리포트 양식 |

### 쓰는 법 (내 컴퓨터에서)
1. Craft Anything 앱 설치 (README의 Downloads)
2. 이 저장소를 클론하고 그 폴더에서 `claude` 실행 → MCP 승인
3. "https://… 경쟁사 랜딩 분석해줘" → `reports/landing/`에 리포트 저장

화면이 있는 컴퓨터에서만 동작합니다(클라우드 세션 불가).

## 마케팅 스킬 (coreyhaines31/marketingskills에서 5개)

영어 원문 그대로 넣었습니다. 한국어로 물어보면 한국어로 답합니다. 출처·라이선스는 `third_party/marketingskills/`.

| 스킬 | 이럴 때 |
|---|---|
| `ad-creative` | 메타·구글 소재 문구 변형, 후킹 문구, 소재 피로 대응 |
| `copywriting` | 랜딩·상세페이지 카피 작성과 다듬기 |
| `cro` | "이 랜딩 왜 전환이 안 나와?", 폼 항목 줄이기 |
| `ab-testing` | 테스트 가설, 표본 수, 결과 판정 |
| `marketing-psychology` | 가격 표기, 긴급성, 사회적 증거 등 설득 장치 점검 |

`.claude/product-marketing.md`에 광고주별 제품·타깃·금지 표현을 적어 두면 위 스킬들이 먼저 읽습니다(선택).

## 노션 → Obsidian 백업

노션이 원본이고 `vault/`는 읽기용 사본입니다(단방향). `notion-backup` 스킬로 갱신합니다.

- 대상: ✅ 체크리스트 DB, 🧱 이슈/블로커 로그
- 변환: `scripts/notion_to_obsidian.py` (노트 `## 메모` 아래 직접 쓴 내용은 보존)
- 보기: `vault/체크리스트.base` (진행 중 / 프로젝트별 / 전체)
- Obsidian 스킬: `obsidian-markdown`, `obsidian-bases`, `json-canvas` (출처 `third_party/obsidian-skills/`)
- **이 저장소가 비공개일 때만** `vault/`를 올립니다.
