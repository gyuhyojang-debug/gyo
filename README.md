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
