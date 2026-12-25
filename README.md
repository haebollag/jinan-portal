# 진안군 생활 포털 — jin-an.kr

진안 생활에 필요한 웹앱 5개를 한곳에 모은 **버튼형 생활 포털**입니다. 순수 정적 사이트(외부 API 호출 0, 개인정보 수집 0, 비용 0원).

- 라이브: <https://jin-an.kr>
- 호스팅: Azure Static Web Apps `jinan-portal` (Free, centralus) · GitHub `haebollag/jinan-portal` (`main`)
- 디자인: A안 화이트 미니멀 (`#F7F8FA` / `#FFFFFF` / `#191F28`, 다크모드 자동) — 진안 달력·진안 구인·지원·진안 현안 추적과 패밀리 룩

## 수록 앱 5개 (`apps.json`)

| id | 이름 | 주소 | 설명 | 포인트 컬러 |
|---|---|---|---|---|
| `bus` | 진안 버스 | <https://bus.jin-an.kr> | 진안군 버스 시간표·노선·정류장 검색 | `#B45309` 한지 앰버 |
| `pay` | 빠망아 도와줘! | <https://pay.jin-an.kr> | 빠망카드 가맹점 466곳 찾기 · **픽앤고 님 제작 · 허락 받아 연결** | `#15803D` 초록 |
| `calendar` | 진안 달력 | <https://calendar.jin-an.kr> | 축제·체험·교육·주민참여 일정 | `#E0491B` 주황 |
| `apply` | 진안 구인·지원 | <https://apply.jin-an.kr> | 동네 구인공고와 지원사업 마감 D-day | `#2563EB` 파랑 |
| `issue` | 진안 현안 추적 | <https://issue.jin-an.kr> | 공식 기록·보도 출처 기반 타임라인 | `#4F46E5` 인디고 |

- 하단: `진안신문 바로가기 ↗`(https://www.janews.co.kr/, 새 창) 한 줄
- 푸터: `지역청년문화 사회적협동조합 해볼락` 한 줄만

## 구조

```
index.html                 단일 페이지 (인라인 CSS/JS, 외부 의존성 0)
apps.json                  수록 앱 데이터 (여기만 고치면 화면이 바뀜)
manifest.json, sw.js       PWA (network-first, /apps.json 은 no-store)
staticwebapp.config.json   Azure SWA 캐시·보안 헤더(CSP·HSTS·nosniff 등)
icon-192/512/maskable      PWA 아이콘 5종 + og-image.png (scripts/make_icons.py 로 생성)
scripts/make_icons.py      Pillow 아이콘·OG 이미지 렌더러 (외부 이미지 API 없음)
test/test_verify.py        로컬 Playwright 검증
test/verify_live.py        라이브 검증 (HTTP·TLS·sha256·서브도메인 5곳)
preview/                   검증 스크린샷
```

## 새 앱 한 줄 추가하기

`apps.json` 의 `apps` 배열 끝에 한 줄(객체)만 추가합니다. 목록·개수 칩이 자동으로 갱신됩니다.

```json
{
  "id": "newapp",
  "name": "새 앱 이름",
  "desc": "한 줄 설명",
  "url": "https://new.jin-an.kr",
  "host": "new.jin-an.kr",
  "icon": "bus",
  "color": "#0F766E", "tint": "#E6F5F3",
  "color_dark": "#5EEAD4", "tint_dark": "#12332E",
  "note": "선택: 작은 표기 (예: 제작자 크레딧)"
}
```

- `icon` 은 `index.html` 의 SVG 스프라이트 `ico-<icon>` 을 찾습니다. 없으면 기본 `ico-link` 로 표시됩니다.
- `color`/`tint` 는 라이트, `color_dark`/`tint_dark` 는 다크모드용(생략하면 라이트 값을 그대로 씀).
- `note` 는 선택. 있으면 설명 아래 작은 줄로 표시됩니다.

## 홈 화면에 추가 (PWA 설치)

- `홈 화면에 추가` 버튼: 모바일은 헤더 아래 슬림 바, PC(≥720px)는 헤더 오른쪽 컴팩트 버튼.
- Android Chrome·Edge·Samsung Internet: `beforeinstallprompt` 가 있으면 클릭 1번으로 OS 설치 창.
- iPhone Safari/Chrome/Firefox · Android · Samsung Internet · 카카오톡 인앱: 플랫폼별 2컷 안내 시트.
- `다시 보지 않기`(또는 바의 ✕) → `localStorage['jinan-portal-install-dismissed'] = '1'` 로 저장해 다시 띄우지 않음.
- 홈 화면에서 단독 실행(`display-mode: standalone`)이면 자동 숨김.

## 검증

```bash
# 로컬 (Playwright, Chromium 은 sysroot 라이브러리가 필요)
LD_LIBRARY_PATH=/workspace/.local/sysroot/usr/lib/x86_64-linux-gnu python3 test/test_verify.py
# 라이브
python3 test/verify_live.py
```

- 로컬: `test/local_run.log` — 모바일 390×844 라이트/다크, PC 1280×800, 5개 링크, 금지 문구 0, 픽앤고 표기, 설치 매트릭스, 가로 넘침 0px, 콘솔 오류 0
- 라이브: `test/live_run.log` — `https://jin-an.kr` HTTP 200·유효 TLS·`index.html` sha256 일치, manifest/sw/아이콘 200, 기존 서브도메인 5곳 200 유지

## 배포

`main` 에 푸시하면 Azure Static Web Apps GitHub Action(`azure-static-web-apps-*.yml`)이 자동 배포합니다.
도메인: 가비아 DNS `jin-an.kr` 의 apex(`@`)만 Azure Static Web Apps 에 연결되어 있고, 기존 `bus`·`pay`·`calendar`·`apply`·`issue` CNAME 레코드는 건드리지 않습니다.
