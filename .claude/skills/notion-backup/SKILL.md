---
name: notion-backup
description: 노션 체크리스트 DB와 이슈/블로커 로그를 Obsidian 노트(vault/)로 백업·동기화할 때 사용. "노션 백업", "체크리스트 백업", "옵시디언 동기화", "vault 갱신" 같은 요청에 사용. 노션이 원본이고 vault는 읽기용 사본이다.
---

# 노션 → Obsidian 백업 (단방향)

노션이 원본입니다. 이 스킬은 노션을 **읽기만** 하고, 노션에는 아무것도 쓰지 않습니다.

## 전제

- 이 저장소(gyo)가 **비공개**여야 합니다. 먼저 확인:
  `gh api repos/gyuhyojang-debug/gyo --jq .private` → `true`가 아니면 멈추고 프로님께 알립니다(광고주 이름·정산 메모가 들어감).

## 대상

| 노션 | data source | vault 폴더 |
|---|---|---|
| ✅ 체크리스트 (테이블) | `collection://4a6b9892-79d7-4138-ba98-ff9771dba3de` | `vault/체크리스트/` |
| 🧱 이슈 / 블로커 로그 | `collection://f0047c34-e0d2-441f-a1e6-d478cd5b2c7d` | `vault/이슈 로그/` |

## 순서

1. `notion-query-data-sources` SQL로 행 수 확인: `SELECT COUNT(*) FROM "collection://4a6b...a3de"`.
2. 전 행을 `ORDER BY createdTime, url` 로 60행씩 읽어 JSON 배열로 저장(작업 폴더, 저장소 밖).
   체크리스트 열: url, createdTime, 출처, 비고, 완료, 최종 갱신, 프로젝트, date:기간:start, date:기간:end,
   date:기간:is_datetime, 내용, 다음 액션, 상태, 할일. 이슈 로그 열: url, createdTime, Task name, Assignee,
   Status, date:Due:start, date:Due:end, date:Due:is_datetime. 값은 받은 그대로(요약·번역·수정 금지).
3. 검증: 행 수 일치, url 중복 없음, 그리고 노션에서
   `length(할일)||'.'||length(내용)||'.'||length(다음 액션)||'.'||length(비고)` 를 다시 뽑아 JSON과 전부 대조.
   하나라도 다르면 그 행을 다시 읽는다.
4. 변환: `python3 -I scripts/notion_to_obsidian.py <checklist.json> <issues.json> vault`
   - 노트 파일명은 `할일 (노션ID 끝 8자리).md`. 제목이 바뀌어도 같은 파일을 이어받는다.
   - 노트의 `## 메모` 아래에 프로님이 직접 쓴 내용은 보존된다.
   - 노션에서 지워진 항목은 `_삭제됨/` 폴더로 옮긴다(바로 지우지 않음).
5. `vault/체크리스트.base` 가 없으면 `vault-template/체크리스트.base` 를 복사.
6. 커밋 메시지 `vault: 노션 백업 YYYY-MM-DD (체크리스트 N, 이슈 M)` 로 커밋·푸시.

## 하지 않는 것

- 노션 페이지 본문(백업 폴더, AMPM X 엑티브아이티 등)은 아직 대상 아님. 범위를 넓힐 때는 프로님께 먼저 묻는다.
- vault에서 고친 내용을 노션으로 되돌려 쓰지 않는다.
