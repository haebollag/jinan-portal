# 진안군 생활 포털 — jin-an.kr

진안 생활에 필요한 웹앱 5개를 한곳에 모은 **버튼형 생활 포털**입니다. 순수 정적 사이트(외부 API 호출 0, 개인정보 수집 0, 비용 0원).

- 라이브: <https://jin-an.kr> (HTTP 200 · TLS `CN=jin-an.kr`, DigiCert GeoTrust TLS RSA CA G1, 2026-12-25 ~ 2027-06-25 · Azure 도메인 만료 2027-06-26 08:59:59 UTC)
- 호스팅: Azure Static Web Apps `jinan-portal` (Free, centralus, `jinan-portal-rg`, 기본 주소 <https://gentle-grass-02d22b710.6.azurestaticapps.net>, stableInboundIP `172.168.218.80`) · GitHub `haebollag/jinan-portal` (`main`)
- 디자인: **「버터 크림 클레이」** — 깨끗한 매트 버터 크림(`#F6F2E6`, 클레이 파노라마 상단에서 픽셀 샘플링) 단색 배경 + 밀크 화이트(`#FFFDF8`) 둥근 클레이 쿠션 카드(24px·상단 하이라이트·웜 더블 섀도우) + 에스프레소 잉크(`#2E2923`), 다크모드는 따뜻한 코코아(`#1E1B18` / `#282420`). 종이·그레인·노이즈 질감 0%

## 수록 앱 5개 (`apps.json`)

| id | 이름 | 주소 | 설명 | 클레이 아이콘 | 포인트 컬러 |
|---|---|---|---|---|---|
| `bus` | 진안 버스 | <https://bus.jin-an.kr> | 진안군 버스 시간표·노선·정류장 검색 | `icon-bus.webp` | `#B45309` 앰버 |
| `calendar` | 진안 달력 | <https://calendar.jin-an.kr> | 축제·체험·교육·주민참여 일정 | `icon-calendar.webp` | `#E0491B` 코랄 |
| `apply` | 진안 구인·지원사업 | <https://apply.jin-an.kr> | 동네 구인공고와 지원사업 마감 D-day | `icon-apply.webp` | `#2563EB` 파랑 |
| `issue` | 진안 현안 따라가기 | <https://issue.jin-an.kr> | 공식 기록·보도 출처 기반 타임라인 | `icon-issue.webp` | `#4F46E5` 인디고 |
| `pay` | 빠망아 도와줘! | <https://pay.jin-an.kr> | 빠망카드 가맹점 466곳 찾기 · **픽앤고 님 제작** | `icon-pay.webp` | `#15803D` 초록 |

- 카드 순서: `진안 버스` → `진안 달력` → `진안 구인·지원사업` → `진안 현안 따라가기` → `빠망아 도와줘!`(맨 아래)
- 상단 시그니처 배너: `assets/hero-jinan-clay.webp` (2048×410, 5:1, WebP q=88) — 백승열 님이 뽑은 수제 클레이 파노라마 원본 그대로, 모바일 390px에서도 5개 오브젝트가 잘리지 않고 전체가 보임
- 푸터: `지역청년문화 사회적협동조합 해볼락` 한 줄만

## 구조

```
index.html                 단일 페이지 (인라인 CSS/JS, 외부 의존성 0)
apps.json                  수록 앱 데이터 (여기만 고치면 화면이 바뀜)
assets/hero-jinan-clay.webp  버터 크림 클레이 5:1 파노라마 배너 (2048×410)
assets/icon-{bus,pay,calendar,apply,issue}.webp  정사각 256×256 클레이 크롭 아이콘 5종
assets/logo-portal.webp    상단 헤더 로고 256×256 (2:1 원본 오른쪽 절반 — 마이산 마을집)
manifest.json, sw.js       PWA (network-first, /apps.json no-store, 캐시 jinan-portal-v9)
staticwebapp.config.json   Azure SWA 캐시·보안 헤더(CSP·HSTS·nosniff 등)
icon-192/512/maskable      PWA 아이콘 6종 (maskable 512 = 버터 크림 여백 12% · apple 180 · favicon 32·16) + favicon.ico(16/32/48) + og-image.png
scripts/make_clay_assets.py  클레이 배너·아이콘 5종·crop_check·OG 이미지 생성 (Pillow)
scripts/make_portal_logo.py  로고·PWA 아이콘 6종·favicon.ico·portal_logos_crop_check 시트 생성 (Pillow · 워터마크 클린업)
scripts/make_icons.py      이전 다크 점박이 아이콘 렌더러 (지금은 미사용)
test/test_verify.py        로컬 Playwright 검증
test/verify_live.py        라이브 검증 (HTTP·TLS·sha256·클레이 에셋·로고·아이콘·서브도메인 5곳)
preview/                   검증 스크린샷 (crop_check.png = 아이콘 5종, portal_logos_crop_check.png = 로고 2종 비교)
```

### 클레이 에셋 다시 뽑기

원본 사진 `attachments/2026-12-26/photo-b5fe01386cb04a92bfa1a3ea94f16767.jpg`(2048×410)에서 `scripts/make_clay_assets.py`가 크롭 좌표 `CROPS`대로 다시 생성합니다.

| 아이콘 | 크롭 좌상단 (x, y) | 한 변 |
|---|---|---|
| `icon-bus.webp` | (33, 66) | 340 |
| `icon-pay.webp` | (477, 100) | 292 |
| `icon-calendar.webp` | (824, 5) | 400 |
| `icon-apply.webp` | (1283, 72) | 328 |
| `icon-issue.webp` | (1697, 88) | 318 |

### 포털 로고·앱 아이콘 다시 뽑기 (2026-12-26)

원본 사진 `attachments/2026-12-26/photo-ff73d87b5ebc43838bbaf4dfa4ac5e62.jpg`(1408×704, 2:1)의 **오른쪽 절반**(마이산 쌍봉 + 마을집 + 오솔길)을 `scripts/make_portal_logo.py`가 다시 뽑습니다. 왼쪽 절반(종이 정리함)은 `work.haebollag.com` 몫입니다.

| 항목 | 값 |
|---|---|
| 크롭 | x=808, y=111, 한 변 500 → 256×256 WebP q90 (`assets/logo-portal.webp`) |
| 배경 | 버터 크림 `#F6F2E6` 로 평탄화 — 마스커블 여백과 이음새 없음 |
| 워터마크 | 오른쪽 아래 제미나이 별(x 1264~1308 · y 561~608)을 같은 y 줄 왼쪽 110px 종이 텍스처로 페더 10px 블렌드 — 잔여 편차 > 7 픽셀 625 → 0 |
| PWA 아이콘 | `icon-192.png`·`icon-512.png` 라운드(RGBA) · `icon-maskable-512.png` 버터 크림 여백 12% + 원형 세이프존(내용 반지름 189px < 204.8) · `apple-touch-icon.png` 180 불투명 · `favicon-32.png` 32 · `favicon-16.png` 16 · `favicon.ico` 16/32/48 ICO |
| 비교 시트 | `preview/portal_logos_crop_check.png` (왼쪽=해볼락 업무포털 · 오른쪽=진안 포털, 클린업 전/후 포함) |
| 헤더 | `.logo` 44×44(PC 50×50) 라운드 15px(PC 17px) 쿠션 타일 + `img` object-fit cover · 다크모드 `brightness(.88)` |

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
  "img": "/assets/icon-newapp.webp",
  "color": "#0F766E", "tint": "#E6F5F3",
  "color_dark": "#5EEAD4", "tint_dark": "#12332E",
  "note": "선택: 작은 표기 (예: 제작자 크레딧)"
}
```

- `img` 는 카드 왼쪽 정사각 클레이 아이콘 경로(256×256 WebP). 있으면 그 이미지를 쓰고, 없으면 `icon` 의 SVG 스프라이트 `ico-<icon>` 을 찾고, 그것도 없으면 기본 `ico-link` 로 표시됩니다(이미지 로드 실패 시에도 `ico-link` 로 대체).
- `color`/`tint` 는 라이트, `color_dark`/`tint_dark` 는 다크모드용(생략하면 라이트 값을 그대로 씀).
- `note` 는 선택. 있으면 설명 아래 작은 줄로 표시됩니다.
- `newTab` 은 선택. `true` 면 `target="_blank" rel="noopener noreferrer"` 로 새 창에서 열고, 없으면 **같은 창에서 이동**합니다(내부 앱 `*.jin-an.kr` 기본). 현재 `빠망아 도와줘!`(픽앤고 님 외부 제작·`pay.jin-an.kr`가 ppamang.netlify.app로 넘겨줌)만 `"newTab": true`, 나머지 내부 앱 4개(`bus`·`calendar`·`apply`·`issue`)는 같은 창. `index.html` 초기 스냅샷(크롤러·오프라인용 정적 링크)도 같은 규칙(빠망아 도와줘!만 `target="_blank"`).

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

- 로컬: `test/local_run.log` — **456 PASS / 0 FAIL**. 모바일 390×844 라이트/다크, PC 1280×800, 버터 크림 배경(#F6F2E6)·배너 이음새(이미지 상단 픽셀 ≈ 배경색)·배너 2048×410 전체 표시·클레이 아이콘 5종 256×256 로드·카드 쿠션 스타일·스태거 등장(clay-rise)·눌림 scale(.98)·`prefers-reduced-motion`, 5개 링크, 금지 문구 0, 종이/노이즈 질감 0, 픽앤고 표기, 설치 매트릭스(PC·iPhone Safari·iPhone Chrome·iPhone 카톡·Android Chrome·Samsung Internet·Android 카톡·beforeinstallprompt·standalone), apps.json 1줄 추가 자동 렌더, 가로 넘침 0px, 콘솔 오류 0, 서비스워커 v9 캐시, 헤더 로고 `logo-portal.webp` 256×256·라운드 타일·다크 brightness, PWA 아이콘 6종+favicon.ico 치수·maskable 12% 여백·원형 세이프존·워터마크 자리 잔여 0, head 아이콘 link·manifest ?v=2
- 라이브: `test/live_run.log` — **278 PASS / 0 FAIL**. `https://jin-an.kr` HTTP 200·유효 TLS·`index.html`/`apps.json`/클레이 에셋 6종+로고/og-image sha256 일치, manifest/sw/아이콘/OG 200, apex DNS(A·CNAME·TXT), 기존 서브도메인 5곳 CNAME 불변·HTTP 200 유지, 라이브 아이콘 6종+favicon.ico 치수·maskable 12% 여백, 라이브 head/manifest ?v=2·옛 SVG 참조 0, 비교 시트 `preview/live_favicons_check.png`, 카드 5개 target/rel 전수 검사(내부 4개 target 없음 · 빠망아 도와줘! `_blank`+`noopener noreferrer`), 라이브 클릭으로 내부 앱 같은 탭 이동·빠망아 도와줘! 새 탭 확인
- 같은 창 이동 전환(2026-12-27 12:28): 포털 카드를 누르면 전부 새 창이 열리던 것을 **내부 앱은 같은 창 이동, 외부/타인 제작 서비스만 새 창**으로 구분 — `apps.json`에 `빠망아 도와줘!`만 `"newTab": true`(나머지 4개 내부 앱은 필드 없음=같은 창), `index.html` 렌더는 `newTab === true`일 때만 `target="_blank" rel="noopener noreferrer"`·aria에 `새 창에서 열기` 추가, 초기 HTML 스냅샷 링크 5개도 같은 규칙으로 수정(내부 4개 target 제거·빠망아만 `_blank`+`noopener noreferrer`), sw 캐시 **v7→v8** · feat `e7e7a28`(origin/main SEO 커밋 `87a7772` 위에 리베이스) · Actions `52050449243` 성공 · 로컬 **436 PASS / 0 FAIL** · 라이브 **261 PASS / 0 FAIL** · 라이브 클릭: `진안 현안 따라가기` 같은 탭 이동(url `issue.jin-an.kr`·새 탭 0) · `빠망아 도와줘!` 새 탭(pay.jin-an.kr→ppamang.netlify.app·포털 탭 유지)
- 변경 기록(2026-12-26): 카드 순서를 `진안 버스 → 진안 달력 → 진안 구인·지원 → 진안 현안 따라가기 → 빠망아 도와줘!`로 변경, 하단 뉴스 링크 영역 삭제, sw 캐시 v3 · feat `7bcef87` · 라이브 176 PASS
- 변경 기록(2026-12-26 08:35): 상단 로고(기본 점박이 SVG → `assets/logo-portal.webp` 라운드 쿠션 타일) · PWA 아이콘 5종을 새 클레이(마이산 마을집)로 교체 · sw 캐시 **v4** · feat `bc3f09b` · Actions `51864818375` 성공 · 로컬 391 PASS / 라이브 216 PASS
- 이름 통일(2026-12-26): `issue` 카드 이름을 **`진안 현안 따라가기`**로 바꿈(apps.json·meta description·OG·twitter 설명·manifest 설명) · sw 캐시 **v5** · feat `c087b79` · Actions `51866965623` 성공 · 로컬 391 PASS / 라이브 225 PASS · 이름 390·1280에서 1줄·말줄임 없음 검사 추가 · 스크린샷 `preview/live_portal_renamed_mobile.png` (390×844)
- 카드 문구 정리(2026-12-26): `빠망아 도와줘!` 카드 note를 **`픽앤고 님 제작`만** 남김 (apps.json note·README·테스트 문구 정리, 해당 문구 잔여 0건 검사 추가) · sw 캐시 **v6** · feat `e606c79` · Actions `51869420837` 성공 · 로컬 393 PASS / 라이브 225 PASS
- 파비콘 교체(2026-12-26 09:38): 모바일 브라우저에 옛 검정 5점 파비콘이 남던 문제 — `favicon.ico`(16/32/48)·`favicon-16.png` 추가, head 아이콘 link(`shortcut icon` + 32·16 PNG + apple-touch 180) 4종과 `manifest.json` 아이콘 3종·manifest link에 `?v=2` 캐시버스터, sw 캐시 **v7** · feat `711410b` · Actions `51872033872` 성공 · 로컬 409 PASS / 0 FAIL · 라이브 240 PASS / 0 FAIL · 두 사이트(진안 포털·업무 포털) 비교 시트 `preview/live_favicons_check.png`
- 이름 변경(2026-12-28 07:18): `apply` 카드 이름을 **`진안 구인·지원사업`**으로 바꿈(apps.json·초기 HTML 스냅샷·aria-label·manifest 설명) · OG 이미지 5개 칩도 새 이름으로 다시 뽑음(`scripts/make_clay_assets.py`) · sw 캐시 **v8→v9** · feat `ba08507` · Actions `52179152042` 성공 · 로컬 **456 PASS / 0 FAIL** · 라이브 **278 PASS / 0 FAIL** · 카드 이름 320/390/430/1280 1줄·말줄임 없음 검사 추가 · 스크린샷 `preview/live_butter_mobile.png`, `preview/live_portal_mobile_320.png` (320×700)
- 증거 스크린샷(라이브): `preview/live_portal_renamed_mobile.png`, `preview/live_portal_new_logo_mobile.png`, `live_butter_mobile.png`, `live_butter_mobile_reordered.png`, `live_butter_mobile_dark.png`, `live_butter_desktop.png`, `live_butter_install_sheet.png`, `preview/portal_logos_crop_check.png`, `preview/crop_check.png`

## 배포

`main` 에 푸시하면 Azure Static Web Apps GitHub Action(`azure-static-web-apps-gentle-grass-02d22b710.yml`)이 자동 배포합니다.

## 도메인 (가비아 DNS `jin-an.kr`)

기존 서브도메인 `bus`·`pay`·`calendar`·`apply`·`issue` CNAME 5개는 건드리지 않았고, apex(`@`)에만 3개를 추가했습니다.

| 타입 | 호스트 | 값 | 용도 |
|---|---|---|---|
| TXT | `@` | `_905ymh2uzbzr9dxuuesz1986r9x4k7r` | Azure 도메인 소유권 검증 토큰 |
| CNAME | `@` | `gentle-grass-02d22b710.6.azurestaticapps.net.` | 트래픽 레코드 (Azure 포털 "확인됨") |
| A | `@` | `172.168.218.80` | SWA `stableInboundIP` (지역 직접 호스트) |

- 왜 CNAME `@` 까지인가: Azure Static Web Apps 포털은 2025년 10월경부터 apex 도메인에 **A 레코드를 트래픽 레코드로 받지 않습니다**("A records aren't supported on this Static Web App resource", Azure/static-web-apps#1703). 가비아 DNS는 `@` 호스트 CNAME 을 허용하므로, TXT 검증 + CNAME `@`(기본 주소) + A `@`(stableInboundIP)를 함께 두어 Azure 검증과 실제 라우팅을 모두 통과시키고 있습니다. 이 3개는 임의로 삭제하면 안 됩니다.
- `www.jin-an.kr` 은 만들지 않았습니다(선택 사항).
