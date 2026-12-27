#!/usr/bin/env python3
"""진안군 생활 포털(jin-an.kr) 로컬 검증 — 버터 크림 클레이 리뉴얼.

검증 항목
  1. apps.json 데이터 — 수록 앱 5개, 이름·설명·URL·클레이 아이콘 img, 빠망아 도와줘! 원 제작자 표기,
     금지 문구('진안읍 사용 불가'·'진안읍') 0건, 진안신문 링크 0건(삭제), 푸터 문구, OG 메타, 종이 노이즈/그레인 없음
  2. 클레이 에셋 — hero-jinan-clay.webp 2048×410 · 아이콘 5종 256×256 · og-image.png 1200×630 ·
     로고 logo-portal.webp 256×256(워터마크 자리 잔여 0) · PWA 아이콘 6종(192/512/maskable 512/apple 180/favicon 32·16)+favicon.ico(16/32/48)
     — maskable 사방 12% 버터 크림 여백 + 원형 세이프존(반지름 204.8) 안
  3. 모바일 390×844 라이트 — 버터 크림 배경(#F6F2E6), 배너 이음새(이미지 상단 픽셀 ≈ 배경색)·
     배너 전체 표시(잘림 0), 5개 카드(클레이 아이콘·href·색·노트)·스태거 모션·눌림 scale(.98)·
     첫 화면 안·가로 넘침 0px·콘솔 오류 0
  4. 모바일 390×844 다크 — 따뜻한 코코아(#1E1B18 / #282420)·배너 filter·넘침 0·오류 0
  5. PC 1280×800 — 2열 그리드(첫 카드 전체 폭), 모든 카드 첫 화면 안, 설치 버튼 헤더 컴팩트 배치
  6. apps.json 자동 렌더 — 6번째 앱 1줄 추가 시 카드 6장·이미지 없는 앱은 기본 SVG 아이콘
  7. prefers-reduced-motion — 카드 등장 애니메이션 꺼짐
  8. 홈 화면에 추가 — 슬림 바, 안내 시트 2컷 매트릭스(PC / iPhone Safari / iPhone Chrome /
     iPhone 카톡 / Android Chrome / Samsung Internet / Android 카톡), 다시 보지 않기 localStorage,
     beforeinstallprompt 1탭 설치, standalone 자동 숨김
  9. PWA — manifest(버터 크림 theme_color·아이콘 ?v=2)·아이콘 6종+ICO·OG 200, 서비스워커 v8 등록·활성·assets 캐시, 헤더 로고 이미지 타일
 10. 같은 창 vs 새 창 — 내부 앱 4개(bus·calendar·apply·issue)는 target 없이 같은 창 이동, 외부 서비스 빠망아 도와줘!(newTab: true)만
     target=_blank rel="noopener noreferrer". 클릭 시 내부 앱은 같은 탭 이동·새 탭 0, 빠망아 도와줘!만 새 탭
"""
import functools
import json
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW = os.path.join(ROOT, "preview")
os.makedirs(PREVIEW, exist_ok=True)
PORT = 8139
BASE = f"http://127.0.0.1:{PORT}"

BUTTER = "#F6F2E6"
BUTTER_DARK = "#1E1B18"
CARD_DARK = "#282420"
CARD_LIGHT = "#FFFDF8"

EXPECTED = [
    ("bus", "진안 버스", "진안군 버스 시간표·노선·정류장 검색", "https://bus.jin-an.kr",
     "/assets/icon-bus.webp", "rgb(180, 83, 9)", "rgb(251, 241, 225)", "rgb(242, 192, 120)", "rgb(53, 38, 15)", "ico-bus"),
    ("calendar", "진안 달력", "축제·체험·교육·주민참여 일정", "https://calendar.jin-an.kr",
     "/assets/icon-calendar.webp", "rgb(224, 73, 27)", "rgb(255, 240, 233)", "rgb(255, 156, 114)", "rgb(58, 30, 18)", "ico-calendar"),
    ("apply", "진안 구인·지원사업", "동네 구인공고와 지원사업 마감 D-day", "https://apply.jin-an.kr",
     "/assets/icon-apply.webp", "rgb(37, 99, 235)", "rgb(236, 243, 255)", "rgb(138, 180, 255)", "rgb(21, 35, 60)", "ico-job"),
    ("issue", "진안 현안 따라가기", "공식 기록·보도 출처 기반 타임라인", "https://issue.jin-an.kr",
     "/assets/icon-issue.webp", "rgb(79, 70, 229)", "rgb(238, 240, 254)", "rgb(165, 180, 252)", "rgb(30, 33, 64)", "ico-issue"),
    ("pay", "빠망아 도와줘!", "빠망카드 가맹점 466곳 찾기", "https://pay.jin-an.kr",
     "/assets/icon-pay.webp", "rgb(21, 128, 61)", "rgb(230, 245, 235)", "rgb(123, 214, 154)", "rgb(19, 41, 27)", "ico-card"),
]
PAY_NOTE = "픽앤고 님 제작"
FORBIDDEN = "진안읍 사용 불가"
FOOTER = "지역청년문화 사회적협동조합 해볼락"
HERO = "/assets/hero-jinan-clay.webp"

IOS_SAFARI = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
IOS_CHROME = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/125.0.6422.80 Mobile/15E148 Safari/604.1"
IOS_KAKAO = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 KAKAOTALK 10.5.0"
ANDROID_CHROME = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36"
ANDROID_SAMSUNG = "Mozilla/5.0 (Linux; Android 14; SM-S921N) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0.0.0 Mobile Safari/537.36"
ANDROID_KAKAO = "Mozilla/5.0 (Linux; Android 14; SM-S921N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36 KAKAOTALK 10.5.0"


class Quiet(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".webp": "image/webp"}

    def log_message(self, *a):
        pass


def serve():
    h = functools.partial(Quiet, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class T:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.fails = []

    def ok(self, cond, msg):
        if cond:
            self.passed += 1
        else:
            self.failed += 1
            self.fails.append(msg)
            print("  FAIL:", msg)


t = T()


def open_page(browser, w=390, h=844, scheme="light", ua=None, init=None, sw=False, route_apps=None, reduced_motion=None):
    kw = dict(
        viewport={"width": w, "height": h}, color_scheme=scheme,
        device_scale_factor=2 if w < 500 else 1,
        user_agent=ua or None, service_workers="allow" if sw else "block",
    )
    if reduced_motion:
        kw["reduced_motion"] = reduced_motion
    ctx = browser.new_context(**kw)
    if init:
        ctx.add_init_script(init)
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    if route_apps is not None:
        page.route("**/apps.json", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(route_apps)))
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_selector(".app", timeout=8000)
    page.wait_for_timeout(250)
    return ctx, page, errors


def overflow(page):
    return page.evaluate("() => document.scrollingElement.scrollWidth - window.innerWidth")


def shot(page, name):
    page.wait_for_timeout(1000)  # 스태거 등장 애니메이션 끝난 뒤
    page.screenshot(path=os.path.join(PREVIEW, name))


def text_block_height(page, sel):
    return page.evaluate("""(sel) => {
        const el = document.querySelector(sel);
        if (!el) return -1;
        const r = document.createRange();
        r.selectNodeContents(el);
        let top = Infinity, bottom = -Infinity;
        for (const rect of r.getClientRects()) {
            if (rect.width > 0 && rect.height > 0) { top = Math.min(top, rect.top); bottom = Math.max(bottom, rect.bottom); }
        }
        return bottom > top ? Math.round(bottom - top) : 0;
    }""", sel)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def main():
    # ─────────────────────────────────────────────────────────
    print("== 1. apps.json 데이터 · 정적 규칙")
    data = json.load(open(os.path.join(ROOT, "apps.json"), encoding="utf-8"))
    apps = data["apps"]
    t.ok(len(apps) == 5, f"수록 앱 5개 ({len(apps)})")
    for i, (aid, name, desc, url, img, *_rest) in enumerate(EXPECTED):
        a = apps[i]
        t.ok(a["id"] == aid, f"[{aid}] id")
        t.ok(a["name"] == name, f"[{aid}] 이름 {name}")
        t.ok(a["desc"] == desc, f"[{aid}] 설명")
        t.ok(a["url"] == url, f"[{aid}] URL {url} ({a['url']})")
        t.ok(a.get("img") == img, f"[{aid}] 클레이 아이콘 img {img} ({a.get('img')})")
    t.ok(apps[4].get("note") == PAY_NOTE, f"빠망아 도와줘! 원 제작자 표기 ({apps[4].get('note')!r})")
    t.ok(all("note" not in a for j, a in enumerate(apps) if j != 4), "다른 앱에는 note 없음")
    # 내부 앱은 같은 창(newTab 없음/false), 외부 제작 빠망아 도와줘!만 newTab: true
    t.ok(apps[4].get("newTab") is True, f"빠망아 도와줘! newTab: true ({apps[4].get('newTab')!r})")
    t.ok(all(a.get("newTab") in (None, False) for a in apps[:4]),
         f"내부 앱 4개는 newTab 없음(false) ({[a.get('newTab') for a in apps[:4]]})")
    t.ok(data["footer"] == FOOTER, "footer 문구")
    t.ok("news" not in data, "apps.json news 항목 없음(진안신문 링크 삭제)")
    t.ok(apps[-1]["id"] == "pay", "마지막 앱은 빠망아 도와줘!")
    raw_all = ""
    for f in ["apps.json", "index.html", "manifest.json", "sw.js", "README.md"]:
        pth = os.path.join(ROOT, f)
        if os.path.exists(pth):
            raw_all += open(pth, encoding="utf-8").read()
    t.ok(FORBIDDEN not in raw_all, f"금지 문구 '{FORBIDDEN}' 없음")
    t.ok("진안읍" not in raw_all, "'진안읍' 언급 없음")
    t.ok("진안신문" not in raw_all and "janews" not in raw_all, "진안신문 링크·문구 0건(삭제)")
    t.ok("픽앤고" in raw_all, "'픽앤고' 표기 존재")
    t.ok("허락 받아 연결" not in raw_all, "'허락 받아 연결' 문구 0건(제거)")
    html_raw = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    low = html_raw.lower()
    # 한지/종이 질감·노이즈 0% — SVG 필터 그레인, 노이즈 이미지, 반복 패턴 질감 금지
    for bad in ["feturbulence", "fractalnoise", "fecomponenttransfer", "noise.svg", "data:image/svg", "texture", "grain", "종이 질감", "한지"]:
        t.ok(bad not in low, f"종이/노이즈 질감 요소 없음: '{bad}'")
    bgimg = "background-image" in html_raw
    t.ok(not bgimg or "none" in low, "배경 background-image 질감 없음(단색)")
    for prop in ['property="og:title"', 'property="og:description"', 'property="og:image"',
                 'property="og:url"', 'property="og:type"', 'name="twitter:card"']:
        t.ok(prop in html_raw, f"OG 메타 {prop}")
    t.ok('content="https://jin-an.kr/og-image.png"' in html_raw, "og:image 절대 URL")
    t.ok('content="https://jin-an.kr/"' in html_raw and 'rel="canonical" href="https://jin-an.kr/"' in html_raw, "og:url·canonical")
    t.ok('name="theme-color" content="#F6F2E6"' in html_raw, "meta theme-color 버터 크림(라이트)")
    t.ok('name="theme-color" content="#1E1B18"' in html_raw, "meta theme-color 코코아(다크)")
    t.ok('<meta name="viewport"' in html_raw and 'viewport-fit=cover' in html_raw, "viewport")
    t.ok(".app:active{transform:scale(.98)}" in html_raw, "눌림 scale(.98) 규칙")
    t.ok("@keyframes clay-rise" in html_raw, "등장 스태거 keyframes clay-rise")
    t.ok("prefers-reduced-motion" in html_raw and "animation:none" in html_raw, "prefers-reduced-motion 존중")
    t.ok("calc(70ms + var(--i, 0) * 60ms)" in html_raw, "카드별 스태거 지연(--i)")
    t.ok("if (newTab) {" in html_raw and "el.target = '_blank';" in html_raw
         and html_raw.index("if (newTab) {") < html_raw.index("el.target = '_blank';"),
         "index.html: newTab: true일 때만 target=_blank (조건부)")
    t.ok("el.rel = 'noopener noreferrer';" in html_raw, "index.html: 새 창 카드 rel noopener noreferrer")
    # 초기 HTML 스냅샷(크롤러·JS 꺼짐·오프라인)도 같은 규칙: 내부 4개는 target 없음, 빠망아 도와줘!만 새 창
    t.ok(html_raw.count('target="_blank"') == 1
         and 'href="https://pay.jin-an.kr" target="_blank" rel="noopener noreferrer"' in html_raw,
         f"index.html 초기 스냅샷: 새 창은 빠망아 도와줘! 1곳만 ({html_raw.count('target=\"_blank\"')})")
    for _u in ["https://bus.jin-an.kr", "https://calendar.jin-an.kr", "https://apply.jin-an.kr", "https://issue.jin-an.kr"]:
        t.ok(f'href="{_u}" data-app=' in html_raw, f"index.html 초기 스냅샷: {_u} 같은 창(target 없음)")
    t.ok('id="heroBanner"' in html_raw and HERO in html_raw, "배너 img hero-jinan-clay.webp")
    t.ok('/assets/logo-portal.webp' in html_raw and 'class="logo"' in html_raw, "헤더 로고 img logo-portal.webp")
    t.ok('<div class="logo" aria-hidden="true">\n      <img src="/assets/logo-portal.webp"' in html_raw, "헤더 로고 타일 = 라운드 쿠션 img")
    t.ok('.logo svg' not in html_raw and 'class="dot"' not in html_raw, "헤더 기본 점박이 SVG 제거")
    t.ok('.logo img{display:block; width:100%; height:100%; object-fit:cover' in html_raw, "로고 img cover 스타일")
    t.ok("/assets/hero-jinan-clay.webp" in open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read(), "sw.js SHELL에 배너 포함")
    t.ok("/assets/logo-portal.webp" in open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read(), "sw.js SHELL에 로고 포함")

    print("== 1b. 클레이 에셋 파일 (Pillow)")
    hp = os.path.join(ROOT, HERO.lstrip("/"))
    im = Image.open(hp)
    t.ok(im.size == (2048, 410), f"배너 2048×410 ({im.size})")
    t.ok(im.format == "WEBP", f"배너 WebP ({im.format})")
    t.ok(os.path.getsize(hp) < 120_000, f"배너 경량 ({os.path.getsize(hp)}B)")
    for aid, _n, _d, _u, img, *_r in EXPECTED:
        ip = os.path.join(ROOT, img.lstrip("/"))
        ic = Image.open(ip)
        t.ok(ic.size == (256, 256) and ic.format == "WEBP", f"[{aid}] 아이콘 256×256 WebP ({ic.size}, {ic.format})")
        # 배경이 아니라 오브젝트가 가운데에 있는지: 중앙 120×120 영역의 색 분산이 충분
        g = ic.convert("RGB").resize((32, 32))
        px = list(g.getdata())
        mean = [sum(p[k] for p in px) / len(px) for k in range(3)]
        var = sum(sum((p[k] - mean[k]) ** 2 for k in range(3)) for p in px) / len(px)
        t.ok(var > 800, f"[{aid}] 아이콘 중앙에 오브젝트 선명 (분산 {var:.0f})")
    ogp = os.path.join(ROOT, "og-image.png")
    og = Image.open(ogp)
    t.ok(og.size == (1200, 630), f"og-image 1200×630 ({og.size})")
    o0 = og.convert("RGB").getpixel((3, 3))
    t.ok(o0 == hexrgb(BUTTER), f"og 모서리 색 버터 크림 ({o0})")
    cc = os.path.join(PREVIEW, "crop_check.png")
    t.ok(os.path.exists(cc), "preview/crop_check.png 존재")
    cc2 = os.path.join(PREVIEW, "portal_logos_crop_check.png")
    t.ok(os.path.exists(cc2) and os.path.getsize(cc2) > 20_000, "preview/portal_logos_crop_check.png 두 아이콘 크롭 비교 시트")

    print("== 1c. 포털 로고·PWA 아이콘 (2:1 원본 오른쪽 절반, 워터마크 잔여 0)")
    butter_rgb = hexrgb(BUTTER)
    lp = os.path.join(ROOT, "assets", "logo-portal.webp")
    li = Image.open(lp)
    t.ok(li.size == (256, 256) and li.format == "WEBP", f"로고 logo-portal.webp 256×256 WebP ({li.size}, {li.format})")
    t.ok(os.path.getsize(lp) < 40_000, f"로고 경량 ({os.path.getsize(lp)}B)")
    lrgb = li.convert("RGB")
    # 워터마크 잔여 0 — 별이 있던 오른쪽 아래 모서리(230~256, 226~256)가 여백 크림과 사실상 같음
    wmpx = list(lrgb.crop((230, 226, 256, 256)).getdata())
    wmdev = max(max(abs(p[k] - butter_rgb[k]) for k in range(3)) for p in wmpx)
    t.ok(wmdev <= 5, f"로고 오른쪽 아래 제미나이 별 자리 잔여 0 (최대 편차 {wmdev})")
    # 다른 여백 모서리와 같은 수준(차이 3 이내) — 클린업 자국 없음
    tlpx = list(lrgb.crop((0, 0, 26, 26)).getdata())
    tldev = max(max(abs(p[k] - butter_rgb[k]) for k in range(3)) for p in tlpx)
    t.ok(abs(wmdev - tldev) <= 3, f"클린업 모서리 편차({wmdev}) ≈ 왼쪽 위 여백 편차({tldev})")
    # 오른쪽 절반(마이산 마을집) — 초록 산 + 테라코타 지붕, 중앙은 배경이 아님
    lp256 = list(lrgb.getdata())
    green = sum(1 for p in lp256 if p[1] > p[0] + 8 and p[1] > p[2] + 8) / len(lp256)
    terra = sum(1 for p in lp256 if p[0] > p[1] + 30 and p[1] > p[2] + 10) / len(lp256)
    t.ok(green > 0.18 and terra > 0.015, f"로고 = 마이산 마을집(초록 {green:.2f} · 테라코타 {terra:.3f})")
    cpx = lrgb.getpixel((128, 128))
    t.ok(max(abs(cpx[k] - butter_rgb[k]) for k in range(3)) > 30, f"로고 중앙에 오브젝트 ({cpx})")
    # 배경 평탄화 — 네 모서리 모두 버터 크림 #F6F2E6
    for name, xy in [("TL", (3, 3)), ("TR", (252, 3)), ("BL", (3, 252))]:
        c = lrgb.getpixel(xy)
        t.ok(max(abs(c[k] - butter_rgb[k]) for k in range(3)) <= 5, f"로고 {name} 여백 = #F6F2E6 ({c})")

    for fn, sz, opaque in [("icon-192.png", 192, False), ("icon-512.png", 512, False),
                           ("icon-maskable-512.png", 512, True), ("apple-touch-icon.png", 180, True),
                           ("favicon-32.png", 32, False), ("favicon-16.png", 16, False)]:
        ip = os.path.join(ROOT, fn)
        ic = Image.open(ip)
        t.ok(ic.size == (sz, sz) and ic.format == "PNG", f"PWA 아이콘 {fn} {sz}×{sz} PNG ({ic.size}, {ic.format})")
        ia = ic.convert("RGBA")
        if opaque:
            t.ok(ia.getpixel((0, 0))[3] == 255 and ia.getpixel((sz - 1, sz - 1))[3] == 255, f"{fn} 불투명 풀블리드")
        else:
            t.ok(ia.getpixel((0, 0))[3] == 0 and ia.getpixel((sz // 2, sz // 2))[3] == 255, f"{fn} 라운드(모서리 투명·가운데 불투명)")
        # 예전 다크 점박이 타일이 아니라 새 클레이 사진 — 위 가장자리 가운데가 버터 크림 여백
        top = ia.convert("RGB").getpixel((sz // 2, max(1, sz // 40)))
        t.ok(max(abs(top[k] - butter_rgb[k]) for k in range(3)) <= 8, f"{fn} 위 여백 버터 크림 ({top})")
        ctr = ia.convert("RGB").getpixel((sz // 2, sz // 2))
        t.ok(max(abs(ctr[k] - butter_rgb[k]) for k in range(3)) > 25, f"{fn} 가운데 오브젝트 ({ctr})")
    ico = Image.open(os.path.join(ROOT, "favicon.ico"))
    t.ok(ico.format == "ICO" and ico.info.get("sizes") == {(16, 16), (32, 32), (48, 48)}, f"favicon.ico 16/32/48 멀티사이즈 ICO ({ico.format}, {ico.info.get('sizes')})")
    ico.size = (16, 16); ico.load()
    t.ok(ico.convert("RGBA").getpixel((0, 0))[3] == 0 and ico.convert("RGBA").getpixel((8, 8))[3] == 255, "favicon.ico 16px 라운드(모서리 투명)")
    # 파비콘 캐시버스터: index.html 모든 아이콘·manifest 링크에 ?v=2
    ih = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    t.ok(all(s in ih for s in ['href="/favicon.ico?v=2"', 'href="/favicon-32.png?v=2"', 'href="/favicon-16.png?v=2"',
                               'href="/apple-touch-icon.png?v=2"', 'href="/manifest.json?v=2"']),
         "index.html 아이콘·manifest link ?v=2 캐시버스터")
    t.ok(all(s not in ih for s in ['href="/favicon-32.png"', 'href="/apple-touch-icon.png"', 'href="/manifest.json"',
                                   '"/icon.svg"', '"favicon.svg"']),
         "index.html 옛 무버전 아이콘·SVG 참조 없음")
    mfj = json.loads(open(os.path.join(ROOT, "manifest.json"), encoding="utf-8").read())
    t.ok([i["src"] for i in mfj["icons"]] == ["/icon-192.png?v=2", "/icon-512.png?v=2", "/icon-maskable-512.png?v=2"],
         f"manifest icons src ?v=2 ({[i['src'] for i in mfj['icons']]})")
    mk = Image.open(os.path.join(ROOT, "icon-maskable-512.png")).convert("RGB")
    t.ok(all(max(abs(mk.getpixel(xy)[k] - butter_rgb[k]) for k in range(3)) <= 2
             for xy in [(8, 256), (256, 8), (503, 256), (256, 503), (60, 256), (256, 60)]),
         "maskable 사방 12% 여백 = 버터 크림 #F6F2E6")
    import numpy as _np
    ma = _np.asarray(mk).astype(int)
    yy, xx = _np.mgrid[0:512, 0:512]
    devm = _np.abs(ma - _np.array(butter_rgb)).max(axis=2)
    rrm = _np.sqrt((xx - 255.5) ** 2 + (yy - 255.5) ** 2)
    t.ok(float(rrm[devm > 40].max()) <= 512 * 0.40, f"maskable 내용이 원형 세이프 존(반지름 204.8) 안 ({rrm[devm > 40].max():.1f})")

    srv = serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        # ── 3. 모바일 라이트 ────────────────────────────────
        print("== 2. 모바일 390×844 라이트 (버터 크림)")
        ctx, page, errors = open_page(browser, 390, 844, "light")
        bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
        t.ok(bg == "rgb(246, 242, 230)", f"라이트 배경 {BUTTER} ({bg})")
        t.ok(page.evaluate("() => getComputedStyle(document.body).backgroundImage") == "none", "배경 단색(그레인 없음)")
        t.ok(page.evaluate("() => getComputedStyle(document.body).color") == "rgb(46, 41, 35)", "본문 잉크 #2E2923")
        t.ok("진안군 생활 포털" in page.locator(".hero h1").inner_text(), "헤더 제목 '진안군 생활 포털'")
        t.ok("진안 생활 도구를 한곳에 모았어요" in page.locator(".hero .sub").inner_text(), "헤더 부제")
        t.ok(page.locator("#appCount").inner_text().strip() == "생활 도구 5개", f"개수 칩 ({page.locator('#appCount').inner_text()!r})")

        # 헤더 로고 타일 — logo-portal.webp 라운드 쿠션 타일
        lg = page.locator(".logo img")
        t.ok(lg.count() == 1 and lg.get_attribute("src") == "/assets/logo-portal.webp", "헤더 로고 이미지 logo-portal.webp")
        t.ok(page.locator(".logo svg").count() == 0, "헤더 기본 점박이 SVG 제거")
        t.ok(page.locator(".logo").is_visible(), "헤더 로고 타일 보임")
        lst = lg.evaluate("e => [e.naturalWidth, e.naturalHeight, e.complete]")
        t.ok(lst == [256, 256, True], f"헤더 로고 로드 256×256 ({lst})")
        lb = page.locator(".logo").bounding_box()
        t.ok(lb and abs(lb["width"] - 44) <= 0.5 and abs(lb["height"] - 44) <= 0.5, f"헤더 로고 타일 모바일 44×44 ({lb})")
        lcs = page.locator(".logo").evaluate("e => { const s = getComputedStyle(e); return [s.borderRadius, s.overflow, s.backgroundImage]; }")
        t.ok(lcs[0] == "15px" and lcs[1] == "hidden", f"헤더 로고 타일 라운드 15px·overflow hidden ({lcs})")
        t.ok(lg.evaluate("e => getComputedStyle(e).objectFit") == "cover", "헤더 로고 object-fit cover")
        t.ok(lg.evaluate("e => getComputedStyle(e).filter") == "none", "라이트 모드 로고 필터 없음")
        t.ok(lg.evaluate("e => Math.round(e.getBoundingClientRect().width)") == 44, "헤더 로고 이미지가 타일을 꽉 채움(44px)")
        t.ok(lb["y"] >= 0 and lb["y"] + lb["height"] <= 260, f"헤더 로고가 첫 화면 상단에 위치 ({round(lb['y'])})")

        # 배너
        hero = page.locator("#heroBanner")
        t.ok(hero.count() == 1 and hero.is_visible(), "시그니처 배너 보임")
        hb = hero.bounding_box()
        hn = hero.evaluate("e => [e.naturalWidth, e.naturalHeight, e.complete]")
        t.ok(hn[0] == 2048 and hn[1] == 410 and hn[2], f"배너 원본 로드 2048×410 ({hn})")
        t.ok(hb and hb["x"] >= 0 and hb["x"] + hb["width"] <= 390 + 0.5, f"배너 가로 잘림 0 ({hb})")
        t.ok(abs(hb["width"] - 362) <= 2, f"배너 폭 362 (좌우 14 여백) ({hb['width']})")
        t.ok(abs(hb["height"] / hb["width"] - 410 / 2048) < 0.01, f"배너 5:1 비율 유지 ({hb['height']}/{hb['width']})")
        t.ok(hero.evaluate("e => getComputedStyle(e).objectFit") in ("fill", "none"), "배너 object-fit: 전체 표시(잘림 없음)")
        t.ok(page.locator(".banner").evaluate("e => getComputedStyle(e).borderRadius") == "22px", "배너 모서리 22px")
        t.ok(hb["y"] >= 0 and hb["y"] <= 20, f"배너가 최상단 ({hb['y']})")
        # 이음새: 이미지 위쪽 픽셀들이 페이지 배경색과 사실상 같음
        samples = page.evaluate("""() => {
            const img = document.getElementById('heroBanner');
            const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
            const g = c.getContext('2d'); g.drawImage(img, 0, 0);
            const W = img.naturalWidth, H = img.naturalHeight;
            const pts = [[2,2],[W-3,2],[Math.floor(W/2),2],[2,30],[W-3,30],[Math.floor(W/2),30],[2,60],[W-3,60]];
            return pts.map(([x,y]) => Array.from(g.getImageData(x,y,1,1).data).slice(0,3));
        }""")
        want = hexrgb(BUTTER)
        maxdiff = max(max(abs(p[k] - want[k]) for k in range(3)) for p in samples)
        t.ok(maxdiff <= 6, f"배너 상단 크림 = 배경색 이음새 없음 (최대 채널차 {maxdiff}, 샘플 {samples[0]})")
        # 다섯 오브젝트가 파노라마 가로 전 구간에 고루 있는지(이미지 열 색 분산)
        span = page.evaluate("""() => {
            const img = document.getElementById('heroBanner');
            const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
            const g = c.getContext('2d'); g.drawImage(img, 0, 0);
            const W = img.naturalWidth, H = img.naturalHeight;
            const out = [];
            for (let i = 0; i < 5; i++) {
                const x0 = Math.floor(W * i / 5), x1 = Math.floor(W * (i + 1) / 5);
                const d = g.getImageData(x0, 0, x1 - x0, H).data;
                let colored = 0, n = 0;
                for (let k = 0; k < d.length; k += 4 * 17) {
                    n++;
                    const r = d[k], gg = d[k+1], b = d[k+2];
                    if (Math.max(r, gg, b) - Math.min(r, gg, b) > 28 || (r + gg + b) < 480) colored++;
                }
                out.push(colored / n);
            }
            return out;
        }""")
        t.ok(all(v > 0.2 for v in span), f"파노라마 5구간 모두 오브젝트 존재 {['%.2f' % v for v in span]}")

        # 카드
        t.ok(page.locator(".app").count() == 5, f"카드 5장 ({page.locator('.app').count()})")
        for i, (aid, name, desc, url, img, col, tint, cdk, tdk, sym) in enumerate(EXPECTED):
            card = page.locator(f'.app[data-app="{aid}"]')
            t.ok(card.count() == 1, f"[{aid}] 카드 존재")
            t.ok(card.get_attribute("href") == url, f"[{aid}] href {url} ({card.get_attribute('href')})")
            if aid == "pay":
                t.ok(card.get_attribute("target") == "_blank", f"[{aid}] 외부 제작 → target=_blank")
                rel = (card.get_attribute("rel") or "").split()
                t.ok("noopener" in rel and "noreferrer" in rel, f"[{aid}] rel noopener noreferrer ({card.get_attribute('rel')})")
                t.ok("새 창에서 열기" in (card.get_attribute("aria-label") or ""), f"[{aid}] aria-label 새 창 안내")
            else:
                t.ok(card.get_attribute("target") is None, f"[{aid}] 내부 앱 → target 없음(같은 창) ({card.get_attribute('target')!r})")
                t.ok(card.get_attribute("rel") is None, f"[{aid}] 내부 앱 → rel 없음 ({card.get_attribute('rel')!r})")
                t.ok("새 창" not in (card.get_attribute("aria-label") or ""), f"[{aid}] aria-label 새 창 문구 없음")
            txt = card.inner_text()
            t.ok(name in txt, f"[{aid}] 이름 표시")
            t.ok(desc in txt, f"[{aid}] 설명 표시")
            t.ok(card.locator(".app-name").inner_text().strip() == name, f"[{aid}] 이름 정확")
            t.ok(card.locator(".app-desc").inner_text().strip() == desc, f"[{aid}] 설명 정확")
            ico = card.locator(".app-ico")
            t.ok(ico.evaluate("e => getComputedStyle(e).backgroundColor") == tint, f"[{aid}] 아이콘 타일 tint (라이트) {tint}")
            t.ok(ico.evaluate("e => getComputedStyle(e).color") == col, f"[{aid}] 포인트 컬러 (라이트) {col}")
            imgel = card.locator(".app-ico img.app-ico-img")
            t.ok(imgel.count() == 1, f"[{aid}] 클레이 아이콘 img")
            t.ok(imgel.get_attribute("src") == img, f"[{aid}] img src {img} ({imgel.get_attribute('src')})")
            st = imgel.evaluate("e => [e.naturalWidth, e.naturalHeight, e.complete]")
            t.ok(st[0] == 256 and st[1] == 256 and st[2], f"[{aid}] 아이콘 로드 256×256 ({st})")
            ib = imgel.bounding_box()
            t.ok(ib and abs(ib["width"] - 52) <= 1 and abs(ib["height"] - 52) <= 1, f"[{aid}] 아이콘 표시 52×52 ({ib and round(ib['width'],1)}×{ib and round(ib['height'],1)})")
            t.ok(ico.evaluate("e => getComputedStyle(e).borderRadius") == "16px", f"[{aid}] 아이콘 모서리 16px 쿠션 타일")
            t.ok(ico.evaluate("e => getComputedStyle(e).overflow") == "hidden", f"[{aid}] 아이콘 타일 overflow hidden")
            sb = ico.evaluate("e => getComputedStyle(e).boxShadow")
            t.ok(sb != "none" and "rgba(72, 60, 42" in sb or "rgba(0, 0, 0" in sb, f"[{aid}] 아이콘 매트 그림자 ({sb[:48]})")
            t.ok(card.locator(".app-ico em").count() == 0, f"[{aid}] 이모지 아이콘 없음")
            # 카드 쿠션 스타일
            cs = card.evaluate("e => { const s = getComputedStyle(e); return {bg:s.backgroundColor, r:s.borderRadius, sh:s.boxShadow, anim:s.animationName, delay:s.animationDelay}; }")
            t.ok(cs["bg"] == "rgb(255, 253, 248)", f"[{aid}] 카드 밀크 화이트 {CARD_LIGHT} ({cs['bg']})")
            t.ok(cs["r"] == "24px", f"[{aid}] 카드 모서리 24px ({cs['r']})")
            t.ok("inset" in cs["sh"] and "rgba(72, 60, 42" in cs["sh"], f"[{aid}] 카드 상단 하이라이트 + 웜 더블 섀도우 ({cs['sh'][:70]})")
            t.ok(cs["anim"] == "clay-rise", f"[{aid}] 등장 애니메이션 clay-rise ({cs['anim']})")
            t.ok(cs["delay"] == f"{0.07 + i * 0.06:.2f}s", f"[{aid}] 스태거 지연 {0.07 + i * 0.06:.2f}s ({cs['delay']})")
        pay = page.locator('.app[data-app="pay"]')
        t.ok(PAY_NOTE in pay.inner_text(), "빠망아 도와줘! 카드에 '픽앤고 님 제작'")
        t.ok("허락 받아 연결" not in page.inner_text("body") and "허락" not in pay.inner_text(), "빠망아 도와줘! 카드에 '허락' 문구 없음")
        t.ok(pay.locator(".app-note").inner_text().strip() == PAY_NOTE, "note 정확 문구")
        t.ok(pay.locator(".app-note").is_visible(), "note 보임")
        t.ok(pay.locator(".app-note").evaluate("e => getComputedStyle(e).color") == "rgb(21, 128, 61)", "note 포인트 컬러(라이트)")
        body_txt = page.inner_text("body")
        t.ok(FORBIDDEN not in body_txt and "진안읍" not in body_txt, "화면에 금지 문구 없음")
        t.ok(page.locator("footer .org").inner_text().strip() == FOOTER, f"푸터 '{FOOTER}'")
        t.ok(page.locator("footer").inner_text().strip() == FOOTER, "푸터는 한 줄만")
        t.ok(page.locator("#newsLink").count() == 0, "진안신문 링크 없음(#newsLink 0개)")
        t.ok(page.locator(".below").count() == 0, "진안신문 링크 자리(.below) 없음")
        t.ok("진안신문" not in body_txt and "janews" not in body_txt, "화면에 진안신문 문구 없음")
        boxes = [page.locator(f'.app[data-app="{e[0]}"]').bounding_box() for e in EXPECTED]
        t.ok(all(b and b["height"] >= 44 for b in boxes), "카드 터치 높이 ≥ 44px")
        t.ok(all(b and b["y"] + b["height"] <= 844 for b in boxes), "5개 카드 모두 첫 화면 안")
        t.ok(page.locator("footer .org").bounding_box()["y"] + 30 <= 844, "푸터도 첫 화면 안")
        order = page.evaluate("() => Array.from(document.querySelectorAll('.app')).map(e => e.dataset.app)")
        t.ok(order == [e[0] for e in EXPECTED], f"카드 순서 {order}")
        t.ok(overflow(page) <= 0, f"가로 넘침 0px ({overflow(page)})")
        t.ok(not errors, f"콘솔 오류 0 ({errors[:2]})")
        t.ok(page.locator("#installBar").is_visible(), "홈 화면에 추가 바 보임")
        t.ok("홈 화면에 추가" in page.locator("#installBtn").inner_text(), "홈 화면에 추가 버튼 라벨")
        bb = page.locator("#installBar").bounding_box()
        t.ok(bb and bb["width"] <= 362 + 1 and bb["height"] >= 40, f"설치 바 모바일 인라인 크기 ({bb})")
        # 등장 애니메이션 끝난 뒤: opacity 1 · transform none
        page.wait_for_timeout(1000)
        fin = page.locator(".app").last.evaluate("e => { const s = getComputedStyle(e); return [s.opacity, s.transform]; }")
        t.ok(fin[0] == "1" and fin[1] == "none", f"애니메이션 종료 후 카드 정상 상태 ({fin})")
        shot(page, "local_portal_mobile.png")

        # 눌림 scale(.98)
        cb = page.locator('.app[data-app="calendar"]').bounding_box()
        page.mouse.move(cb["x"] + cb["width"] / 2, cb["y"] + cb["height"] / 2)
        page.mouse.down()
        page.wait_for_timeout(260)
        tr = page.locator('.app[data-app="calendar"]').evaluate("e => getComputedStyle(e).transform")
        page.mouse.up()
        page.wait_for_timeout(100)
        t.ok(tr.startswith("matrix(0.98, 0, 0, 0.98"), f"눌림 scale(0.98) ({tr})")
        ctx.close()

        # ── 4. 모바일 다크 ───────────────────────────────────
        print("== 3. 모바일 390×844 다크 (따뜻한 코코아)")
        ctx, page, errors = open_page(browser, 390, 844, "dark")
        bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
        t.ok(bg == "rgb(30, 27, 24)", f"다크 배경 {BUTTER_DARK} ({bg})")
        card_bg = page.locator(".app").first.evaluate("e => getComputedStyle(e).backgroundColor")
        t.ok(card_bg == "rgb(40, 36, 32)", f"다크 카드 {CARD_DARK} ({card_bg})")
        t.ok(page.locator(".app").first.evaluate("e => getComputedStyle(e).borderRadius") == "24px", "다크 카드 모서리 24px")
        dfilt = page.locator("#heroBanner").evaluate("e => getComputedStyle(e).filter")
        t.ok("brightness(0.88)" in dfilt and "contrast(1.03)" in dfilt, f"다크 배너 filter ({dfilt})")
        t.ok(page.evaluate("() => getComputedStyle(document.body).backgroundImage") == "none", "다크 배경 단색")
        t.ok(page.locator(".hero h1").evaluate("e => getComputedStyle(e).color") == "rgb(244, 238, 227)", "다크 잉크 #F4EEE3")
        t.ok("brightness(0.88)" in page.locator(".logo img").evaluate("e => getComputedStyle(e).filter"), f"다크 로고 filter ({page.locator('.logo img').evaluate('e => getComputedStyle(e).filter')})")
        t.ok(page.locator(".logo img").evaluate("e => getComputedStyle(e).filter") == page.locator("#heroBanner").evaluate("e => getComputedStyle(e).filter"), "다크 로고 = 배너와 같은 brightness 필터")
        for aid, name, desc, url, img, col, tint, cdk, tdk, sym in EXPECTED:
            ico = page.locator(f'.app[data-app="{aid}"] .app-ico')
            t.ok(ico.evaluate("e => getComputedStyle(e).backgroundColor") == tdk, f"[{aid}] 아이콘 타일 (다크) {tdk}")
            t.ok(ico.evaluate("e => getComputedStyle(e).color") == cdk, f"[{aid}] 포인트 컬러 (다크) {cdk}")
            st = page.locator(f'.app[data-app="{aid}"] .app-ico img').evaluate("e => [e.naturalWidth, e.complete]")
            t.ok(st == [256, True], f"[{aid}] 다크에서도 클레이 아이콘 로드 ({st})")
        t.ok(page.locator('.app[data-app="pay"] .app-note').evaluate("e => getComputedStyle(e).color") == "rgb(123, 214, 154)", "다크 note 포인트 컬러")
        t.ok(page.locator(".app").count() == 5, "다크 카드 5장")
        t.ok(overflow(page) <= 0, f"다크 가로 넘침 0px ({overflow(page)})")
        t.ok(not errors, f"다크 콘솔 오류 0 ({errors[:2]})")
        shot(page, "local_portal_mobile_dark.png")
        ctx.close()

        # ── 5. PC 1280×800 ──────────────────────────────────
        print("== 4. PC 1280×800")
        ctx, page, errors = open_page(browser, 1280, 800, "light")
        t.ok(page.locator(".app").count() == 5, "PC 카드 5장")
        cols = page.evaluate("() => getComputedStyle(document.querySelector('.apps')).gridTemplateColumns.split(' ').length")
        t.ok(cols == 2, f"PC 2열 그리드 ({cols})")
        b0 = page.locator(".app").first.bounding_box()
        b1 = page.locator(".app").nth(1).bounding_box()
        b2 = page.locator(".app").nth(2).bounding_box()
        t.ok(b0["width"] > b1["width"] * 1.6, "첫 카드(진안 버스) 전체 폭")
        t.ok(abs(b1["y"] - b2["y"]) < 2, "2~3번째 카드 같은 줄")
        pboxes = [page.locator(".app").nth(i).bounding_box() for i in range(5)]
        t.ok(all(b["y"] + b["height"] <= 800 for b in pboxes), "PC 5개 카드 첫 화면 안")
        wrap_w = page.locator(".wrap").bounding_box()["width"]
        t.ok(wrap_w <= 920 + 1, f"본문 최대 폭 ≤ 920 ({wrap_w})")
        t.ok(page.locator("#installBar .ib-txt").is_hidden(), "PC: 설치 바 텍스트 숨김(컴팩트)")
        t.ok(page.locator("#installBtn").is_visible(), "PC: 홈 화면에 추가 버튼 보임")
        t.ok(page.locator("#installBar").evaluate("e => e.closest('.hero') !== null"), "PC: 설치 버튼 헤더에 배치")
        t.ok(page.locator(".app-ico img").first.evaluate("e => Math.round(e.getBoundingClientRect().width)") == 64, "PC 첫 카드 아이콘 64px")
        plb = page.locator(".logo").bounding_box()
        t.ok(plb and abs(plb["width"] - 50) <= 0.5 and abs(plb["height"] - 50) <= 0.5, f"PC 헤더 로고 50×50 ({plb})")
        t.ok(page.locator(".logo").evaluate("e => getComputedStyle(e).borderRadius") == "17px", "PC 헤더 로고 라운드 17px")
        t.ok(page.locator(".logo img").evaluate("e => [e.naturalWidth, e.complete]") == [256, True], "PC 헤더 로고 로드 256px")
        hd = page.locator("#heroBanner").bounding_box()
        t.ok(hd and hd["width"] > 850 and abs(hd["height"] / hd["width"] - 410 / 2048) < 0.01, f"PC 배너 5:1 큰 배너 ({hd})")
        t.ok(overflow(page) <= 0, f"PC 가로 넘침 0px ({overflow(page)})")
        t.ok(not errors, f"PC 콘솔 오류 0 ({errors[:2]})")
        shot(page, "local_portal_desktop.png")
        ctx.close()

        # ── 4-1. 카드 이름 '진안 구인·지원사업' 폭별 한 줄·말줄임 없음 (320/390/430/1280) ──
        print("== 4-1. 카드 이름 '진안 구인·지원사업' 폭별 한 줄·말줄임 없음 (320/390/430/1280)")
        for ww, hh in ((320, 700), (390, 844), (430, 932), (1280, 800)):
            ctx2, page2, errors2 = open_page(browser, ww, hh, "light")
            nm_el = page2.locator('.app[data-app="apply"] .app-name')
            t.ok(nm_el.inner_text().strip() == "진안 구인·지원사업", f"[{ww}] apply 카드 이름")
            nb = nm_el.bounding_box()
            t.ok(nb and nb["height"] <= 24, f"[{ww}] apply 카드 이름 1줄 ({round(nb['height'], 1) if nb else None}px)")
            nov = nm_el.evaluate("e => e.scrollWidth - e.clientWidth")
            t.ok(nov <= 1, f"[{ww}] apply 카드 이름 말줄임 없음 (overflow {nov}px)")
            t.ok(overflow(page2) <= 0, f"[{ww}] 가로 넘침 0px ({overflow(page2)})")
            t.ok(not errors2, f"[{ww}] 콘솔 오류 0 ({errors2[:2]})")
            if ww in (320, 430):
                shot(page2, f"local_portal_mobile_{ww}.png")
            ctx2.close()

        # ── 6. apps.json 자동 렌더 ──────────────────────────
        print("== 5. apps.json 1줄 추가 → 자동 렌더")
        d2 = json.loads(json.dumps(data))
        d2["apps"].append({"id": "test-app", "name": "새 앱", "desc": "데이터만 추가한 테스트 앱",
                           "url": "https://new.jin-an.kr", "icon": "unknown-icon",
                           "color": "#0F766E", "tint": "#E6F5F3"})
        d2["apps"].append({"id": "test-ext", "name": "새 외부 앱", "desc": "newTab: true 테스트 앱",
                           "url": "https://ext.example.com", "icon": "unknown-icon",
                           "color": "#0F766E", "tint": "#E6F5F3", "newTab": True})
        ctx, page, errors = open_page(browser, 390, 844, "light", route_apps=d2)
        t.ok(page.locator(".app").count() == 7, f"카드 7장 ({page.locator('.app').count()})")
        last = page.locator('.app[data-app="test-app"]')
        t.ok(last.count() == 1 and last.get_attribute("href") == "https://new.jin-an.kr", "새 앱 카드 렌더·href")
        t.ok(last.get_attribute("target") is None, "newTab 없는 새 앱 → 같은 창(target 없음)")
        ext = page.locator('.app[data-app="test-ext"]')
        t.ok(ext.get_attribute("target") == "_blank" and "noopener" in (ext.get_attribute("rel") or "") and "noreferrer" in (ext.get_attribute("rel") or ""),
             f"newTab: true 새 앱 → 새 창 + rel noopener noreferrer ({ext.get_attribute('rel')})")
        t.ok(last.locator(".app-ico use").get_attribute("href") == "#ico-link", "img 없는 앱 → 기본 SVG 아이콘")
        t.ok(last.locator(".app-ico img").count() == 0, "img 없는 앱엔 img 없음")
        t.ok(page.locator("#appCount").inner_text().strip() == "생활 도구 7개", "개수 칩 자동 갱신 7개")
        t.ok(not errors, f"새 앱 추가 콘솔 오류 0 ({errors[:2]})")
        ctx.close()

        # ── 7. prefers-reduced-motion ───────────────────────
        print("== 6. prefers-reduced-motion")
        ctx, page, errors = open_page(browser, 390, 844, "light", reduced_motion="reduce")
        rm = page.locator(".app").first.evaluate("e => { const s = getComputedStyle(e); return [s.animationName, s.transitionDuration]; }")
        t.ok(rm[0] == "none", f"모션 줄이기: 카드 애니메이션 none ({rm})")
        t.ok(page.locator(".app").first.evaluate("e => getComputedStyle(e).opacity") == "1", "모션 줄이기: 카드 바로 보임")
        ctx.close()

        # ── 8. 홈 화면에 추가 ───────────────────────────────
        print("== 7. 홈 화면에 추가 (바 · 시트 · 매트릭스 · standalone)")
        ctx, page, errors = open_page(browser, 390, 844, "light")
        page.locator("#installBtn").click()
        page.wait_for_selector("#installGuide:not([hidden])")
        t.ok(page.locator("#installGuide").is_visible(), "버튼 → 안내 시트 열림")
        t.ok(page.locator("#installGuide .ig-steps li").count() == 2, "2컷(2단계) 안내")
        st = page.locator("#installGuide").inner_text()
        t.ok("PC 브라우저" in st and "앱 설치" in st, "PC UA: PC 2단계 안내")
        t.ok(page.locator("#ig-never").is_visible() and "다시 보지 않기" in page.locator("#ig-never").inner_text(), "다시 보지 않기 버튼")
        t.ok(page.locator(".ig-sheet").evaluate("e => getComputedStyle(e).borderRadius").startswith("26px"), "시트 모서리 26px(버터 크림)")
        t.ok(page.locator(".ig-sheet").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(255, 253, 248)", "시트 밀크 화이트")
        t.ok(overflow(page) <= 0, f"시트 열림 시 가로 넘침 0 ({overflow(page)})")
        page.wait_for_timeout(300)  # 시트 등장 애니메이션(0.2s) 끝난 뒤 측정
        sb = page.locator(".ig-sheet").bounding_box()
        t.ok(sb["y"] >= 0 and sb["y"] + sb["height"] <= 844 + 1, f"시트 전체가 화면 안 ({sb and round(sb['y'])}~{sb and round(sb['y'] + sb['height'])})")
        page.wait_for_timeout(300)
        shot(page, "local_install_sheet.png")
        page.locator(".ig-ok").click(); page.wait_for_timeout(100)
        t.ok(page.locator("#installGuide").is_hidden(), "확인했어요 → 시트 닫힘")
        page.locator("#installBtn").click(); page.wait_for_timeout(80)
        page.keyboard.press("Escape"); page.wait_for_timeout(80)
        t.ok(page.locator("#installGuide").is_hidden(), "Escape → 시트 닫힘")
        page.locator("#installBtn").click(); page.wait_for_timeout(80)
        page.locator(".ig-x").click(); page.wait_for_timeout(80)
        t.ok(page.locator("#installGuide").is_hidden(), "✕ → 시트 닫힘")
        ctx.close()

        # 7-2 iPhone Safari
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=IOS_SAFARI)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok("아이폰 사파리" in st and "공유" in st and "홈 화면에 추가" in st, "iPhone Safari: 공유 → 홈 화면에 추가")
        t.ok("화면 아래" in st, "iPhone Safari: 화면 아래 공유")
        t.ok(page.locator("#ig-kakao").is_hidden(), "iPhone Safari: 카톡 안내 숨김")
        page.wait_for_timeout(300)
        shot(page, "local_install_sheet_ios.png")
        ctx.close()

        # 7-3 iPhone Chrome
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=IOS_CHROME)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok("아이폰 크롬" in st and "주소창 옆" in st and "아래로 내려" in st, "iPhone Chrome: 주소창 옆 공유 → 아래로 내려")
        ctx.close()

        # 7-4 iPhone 카톡 인앱
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=IOS_KAKAO)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok(page.locator("#ig-kakao").is_visible(), "iPhone 카톡: 카톡 인앱 안내 표시")
        t.ok("Safari로 열기" in st, "iPhone 카톡: 'Safari로 열기' 안내")
        ctx.close()

        # 7-5 Android Chrome
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=ANDROID_CHROME)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok("안드로이드 크롬" in st and "⋮" in st and "앱 설치" in st, "Android Chrome: ⋮ 메뉴 → 앱 설치")
        ctx.close()

        # 7-6 Samsung Internet
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=ANDROID_SAMSUNG)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok("삼성 인터넷" in st and "≡" in st and "홈 화면에 추가" in st, "Samsung Internet: ≡ 메뉴 → 홈 화면에 추가")
        ctx.close()

        # 7-7 Android 카톡 인앱
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=ANDROID_KAKAO)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok(page.locator("#ig-kakao").is_visible() and "Chrome으로 열기" in st, "Android 카톡: 'Chrome으로 열기' 안내")
        ctx.close()

        # 7-8 다시 보지 않기 → localStorage 저장 · 새로고침 유지
        ctx, page, errors = open_page(browser, 390, 844, "light")
        page.locator("#installBtn").click(); page.wait_for_timeout(80)
        page.locator("#ig-never").click(); page.wait_for_timeout(120)
        t.ok(page.locator("#installGuide").is_hidden(), "다시 보지 않기 → 시트 닫힘")
        t.ok(page.locator("#installBar").is_hidden(), "다시 보지 않기 → 바 숨김")
        t.ok(page.evaluate("() => localStorage.getItem('jinan-portal-install-dismissed')") == "1", "localStorage 저장")
        page.reload(wait_until="networkidle"); page.wait_for_selector(".app"); page.wait_for_timeout(200)
        t.ok(page.locator("#installBar").is_hidden(), "새로고침 후에도 숨김 유지")
        ctx.close()

        # 7-9 바의 ✕ → 숨김 + 저장
        ctx, page, errors = open_page(browser, 390, 844, "light")
        page.locator("#installBarClose").click(); page.wait_for_timeout(100)
        t.ok(page.locator("#installBar").is_hidden(), "바 ✕ → 숨김")
        t.ok(page.evaluate("() => localStorage.getItem('jinan-portal-install-dismissed')") == "1", "바 ✕ → localStorage 저장")
        ctx.close()

        # 7-10 beforeinstallprompt → 클릭 1번으로 OS 설치 창
        ctx, page, errors = open_page(browser, 390, 844, "light")
        page.evaluate("""() => {
            window.__promptCalled = 0;
            const e = new Event('beforeinstallprompt', { cancelable: true });
            e.prompt = function(){ window.__promptCalled++; return Promise.resolve(); };
            e.userChoice = Promise.resolve({ outcome: 'accepted' });
            window.dispatchEvent(e);
        }""")
        page.locator("#installBtn").click(); page.wait_for_timeout(120)
        t.ok(page.evaluate("() => window.__promptCalled") == 1, "beforeinstallprompt → prompt() 1회 호출")
        t.ok(page.locator("#installGuide").is_hidden(), "프롬프트 있으면 시트 대신 OS 설치 창")
        t.ok(page.locator("#installBar").is_hidden(), "설치 수락 → 바 숨김")
        ctx.close()

        # 7-11 standalone → 자동 숨김
        init_standalone = """
        (function(){
          const orig = window.matchMedia ? window.matchMedia.bind(window) : null;
          window.matchMedia = function(q){
            if (q && q.indexOf('display-mode: standalone') >= 0) return { matches: true, media: q, addListener(){}, removeListener(){}, addEventListener(){}, removeEventListener(){} };
            return orig ? orig(q) : { matches: false, media: q, addListener(){}, removeListener(){}, addEventListener(){}, removeEventListener(){} };
          };
        })();
        """
        ctx, page, errors = open_page(browser, 390, 844, "light", init=init_standalone)
        t.ok(page.locator("#installBar").is_hidden(), "standalone: 설치 바 자동 숨김")
        ctx.close()

        # ── 9. 내부 앱 같은 창 이동 · 외부만 새 창 ───────────────
        print("== 8. 클릭: 내부 앱 4개 같은 탭 이동 · 빠망아 도와줘!만 새 탭")
        stub = "<!doctype html><html><head><meta charset=utf-8><title>STUB</title></head><body><h1>stub</h1></body></html>"
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
        page = ctx.new_page()
        def stub_handler(s):
            return lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=stub.replace("stub", s))
        for sub in ["bus", "calendar", "apply", "issue"]:
            page.route(f"https://{sub}.jin-an.kr/**", stub_handler(sub))
        ctx.route("https://pay.jin-an.kr/**", stub_handler("pay"))
        popups = []
        page.on("popup", lambda p: popups.append(p))
        for sub in ["bus", "calendar", "apply", "issue"]:
            page.goto(BASE + "/", wait_until="networkidle")
            page.wait_for_selector(".app")
            page.locator(f'.app[data-app="{sub}"]').click(no_wait_after=True)
            try:
                page.wait_for_url(f"https://{sub}.jin-an.kr/**", timeout=8000)
                moved = page.url.startswith(f"https://{sub}.jin-an.kr/")
            except Exception:
                moved = False
            page.wait_for_timeout(150)
            t.ok(moved, f"[{sub}] 클릭 → 같은 탭에서 {sub}.jin-an.kr 이동 (url={page.url})")
            t.ok(len(popups) == 0 and len(ctx.pages) == 1, f"[{sub}] 새 탭 0 (popups={len(popups)}, pages={len(ctx.pages)})")
        # 빠망아 도와줘!는 새 탭
        page2 = ctx.new_page()
        page2.goto(BASE + "/", wait_until="networkidle")
        page2.wait_for_selector(".app")
        with page2.expect_popup() as pi:
            page2.locator('.app[data-app="pay"]').click()
        pp = pi.value
        pp.wait_for_load_state("domcontentloaded")
        t.ok(pp.url.startswith("https://pay.jin-an.kr/"), f"[pay] 클릭 → 새 탭 {pp.url}")
        t.ok(page2.url.rstrip("/") == BASE, f"[pay] 새 탭이라 원래 포털 탭은 그대로 ({page2.url})")
        t.ok(len(ctx.pages) == 3, f"[pay] 페이지 수 = 포털 2 + 새 탭 1 ({len(ctx.pages)})")
        ctx.close()

        # ── 10. PWA ──────────────────────────────────────────
        print("== 9. PWA (manifest · 아이콘 · OG · 클레이 에셋 · 서비스워커 v8)")
        ctx, page, errors = open_page(browser, 390, 844, "light", sw=True)
        for pth in ["/manifest.json", "/icon-192.png", "/icon-512.png", "/icon-maskable-512.png",
                    "/apple-touch-icon.png", "/favicon-32.png", "/favicon-16.png", "/favicon.ico", "/og-image.png", "/sw.js", "/apps.json",
                    "/assets/logo-portal.webp", HERO] + [e[4] for e in EXPECTED]:
            r = page.request.get(BASE + pth)
            t.ok(r.status == 200, f"{pth} 200 ({r.status})")
            ct = r.headers.get("content-type", "")
            if pth.endswith(".webp"):
                t.ok(ct == "image/webp" and len(r.body()) > 1000, f"{pth} image/webp ({ct}, {len(r.body())}B)")
        mf = page.request.get(BASE + "/manifest.json").json()
        t.ok(mf["name"] == "진안군 생활 포털" and mf["short_name"] == "진안 포털", "manifest 이름")
        t.ok(mf["display"] == "standalone" and mf["start_url"] == "/", "manifest standalone·start_url")
        t.ok(mf["theme_color"] == BUTTER and mf["background_color"] == BUTTER, f"manifest theme/background {BUTTER} ({mf['theme_color']}/{mf['background_color']})")
        t.ok(len(mf["icons"]) == 3 and any(i["purpose"] == "maskable" for i in mf["icons"]), "manifest 아이콘 3종(any 2 + maskable)")
        t.ok(all(i["src"].endswith("?v=2") for i in mf["icons"]), f"manifest 아이콘 src ?v=2 캐시버스터 ({[i['src'] for i in mf['icons']]})")
        hd = page.evaluate("() => [...document.querySelectorAll('link[rel*=icon]')].map(l => l.getAttribute('href'))")
        t.ok(hd == ["/favicon.ico?v=2", "/favicon-32.png?v=2", "/favicon-16.png?v=2", "/apple-touch-icon.png?v=2"], f"head 아이콘 link 4종 ?v=2 ({hd})")
        t.ok(page.get_attribute("link[rel=manifest]", "href") == "/manifest.json?v=2", "manifest link ?v=2")
        t.ok(page.evaluate("() => [...document.querySelectorAll('link[rel*=icon]')].every(l => l.href.startsWith(location.origin)) "), "head 아이콘 link 모두 same-origin")
        swtxt = page.request.get(BASE + "/sw.js").text()
        t.ok("jinan-portal-v9" in swtxt and "jinan-portal-v8" not in swtxt and "jinan-portal-v7" not in swtxt and "no-store" in swtxt, "서비스워커 캐시 버전 v9·no-store")
        t.ok("/assets/hero-jinan-clay.webp" in swtxt and "/assets/logo-portal.webp" in swtxt and all(e[4] in swtxt for e in EXPECTED), "서비스워커 SHELL에 클레이 에셋 6종+로고")
        t.ok(all(s in swtxt for s in ["/favicon.ico?v=2", "/favicon-16.png?v=2", "/favicon-32.png?v=2", "/apple-touch-icon.png?v=2"]), "서비스워커 SHELL에 파비콘 ?v=2 4종")
        page.wait_for_timeout(1500)
        sw_state = page.evaluate("""async () => {
            const reg = await navigator.serviceWorker.getRegistration();
            if (!reg) return null;
            const keys = await caches.keys();
            let cached = 0;
            for (const k of keys) { const c = await caches.open(k); cached += (await c.keys()).length; }
            return { active: !!reg.active, scope: reg.scope, cache: keys, cached };
        }""")
        t.ok(sw_state and sw_state["active"], f"서비스워커 활성 ({sw_state})")
        t.ok(sw_state and sw_state["cache"] == ["jinan-portal-v9"] and sw_state["cached"] >= 19, f"캐시 v9에 셸+클레이+로고+파비콘 저장 ({sw_state and sw_state['cached']}개)")
        t.ok(not errors, f"PWA 콘솔 오류 0 ({errors[:2]})")
        ctx.close()

        browser.close()
    srv.shutdown()

    print(f"\n결과: {t.passed} PASS / {t.failed} FAIL")
    if t.failed:
        for f in t.fails:
            print(" -", f)
    with open(os.path.join(ROOT, "test", "local_run.log"), "w", encoding="utf-8") as fh:
        fh.write(f"{t.passed} PASS / {t.failed} FAIL\n")
        for f in t.fails:
            fh.write("FAIL: " + f + "\n")
    return 0 if t.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
