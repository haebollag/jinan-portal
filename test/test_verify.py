#!/usr/bin/env python3
"""진안군 생활 포털(jin-an.kr) 로컬 검증 — 로컬 HTTP 서버 + Playwright.

검증 항목
  1. apps.json 데이터 — 수록 앱 5개, 이름·설명·URL·포인트 컬러, 빠망아 도와줘! 원 제작자 표기,
     금지 문구('진안읍 사용 불가') 없음, 진안신문 링크, 푸터 문구, OG 메타
  2. 모바일 390×844 라이트 — 헤더·5개 카드(정확한 href·target·rel·색)·한눈에(5장 모두 첫 화면 안)·
     푸터 한 줄·진안신문 한 줄 링크·가로 넘침 0px·콘솔 오류 0
  3. 모바일 390×844 다크 — 다크 팔레트·포인트 컬러 다크 변형·넘침 0·오류 0
  4. PC 1280×800 — 2열 그리드(첫 카드 전체 폭), 모든 카드 첫 화면 안, 설치 버튼 헤더 컴팩트 배치
  5. apps.json 자동 렌더 — 6번째 앱 1줄 추가 시 카드 6장·알 수 없는 아이콘은 기본 아이콘으로 대체
  6. 홈 화면에 추가 — 슬림 바, 안내 시트 2컷 매트릭스(PC / iPhone Safari / iPhone Chrome /
     iPhone 카톡 / Android Chrome / Samsung Internet / Android 카톡), 다시 보지 않기 localStorage,
     beforeinstallprompt 1탭 설치, standalone 자동 숨김
  7. PWA — manifest·아이콘 5종·OG 이미지 200, 서비스워커 등록·활성
"""
import functools
import json
import os
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW = os.path.join(ROOT, "preview")
os.makedirs(PREVIEW, exist_ok=True)
PORT = 8139
BASE = f"http://127.0.0.1:{PORT}"

EXPECTED = [
    ("bus", "진안 버스", "진안군 버스 시간표·노선·정류장 검색", "https://bus.jin-an.kr",
     "rgb(180, 83, 9)", "rgb(251, 241, 225)", "rgb(242, 192, 120)", "rgb(53, 38, 15)", "ico-bus"),
    ("pay", "빠망아 도와줘!", "빠망카드 가맹점 466곳 찾기", "https://pay.jin-an.kr",
     "rgb(21, 128, 61)", "rgb(230, 245, 235)", "rgb(123, 214, 154)", "rgb(19, 41, 27)", "ico-card"),
    ("calendar", "진안 달력", "축제·체험·교육·주민참여 일정", "https://calendar.jin-an.kr",
     "rgb(224, 73, 27)", "rgb(255, 240, 233)", "rgb(255, 156, 114)", "rgb(58, 30, 18)", "ico-calendar"),
    ("apply", "진안 구인·지원", "동네 구인공고와 지원사업 마감 D-day", "https://apply.jin-an.kr",
     "rgb(37, 99, 235)", "rgb(236, 243, 255)", "rgb(138, 180, 255)", "rgb(21, 35, 60)", "ico-job"),
    ("issue", "진안 현안 추적", "공식 기록·보도 출처 기반 타임라인", "https://issue.jin-an.kr",
     "rgb(79, 70, 229)", "rgb(238, 240, 254)", "rgb(165, 180, 252)", "rgb(30, 33, 64)", "ico-issue"),
]
PAY_NOTE = "픽앤고 님 제작 · 허락 받아 연결"
FORBIDDEN = "진안읍 사용 불가"
FOOTER = "지역청년문화 사회적협동조합 해볼락"
NEWS_URL = "https://www.janews.co.kr/"

IOS_SAFARI = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
IOS_CHROME = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/125.0.6422.80 Mobile/15E148 Safari/604.1"
IOS_KAKAO = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 KAKAOTALK 10.5.0"
ANDROID_CHROME = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36"
ANDROID_SAMSUNG = "Mozilla/5.0 (Linux; Android 14; SM-S921N) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0.0.0 Mobile Safari/537.36"
ANDROID_KAKAO = "Mozilla/5.0 (Linux; Android 14; SM-S921N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36 KAKAOTALK 10.5.0"


class Quiet(SimpleHTTPRequestHandler):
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


def open_page(browser, w=390, h=844, scheme="light", ua=None, init=None, sw=False, route_apps=None):
    ctx = browser.new_context(
        viewport={"width": w, "height": h}, color_scheme=scheme,
        device_scale_factor=2 if w < 500 else 1,
        user_agent=ua or None, service_workers="allow" if sw else "block",
    )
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


def main():
    # ─────────────────────────────────────────────────────────
    print("== 1. apps.json 데이터")
    data = json.load(open(os.path.join(ROOT, "apps.json"), encoding="utf-8"))
    apps = data["apps"]
    t.ok(len(apps) == 5, f"수록 앱 5개 ({len(apps)})")
    for i, (aid, name, desc, url, *_rest) in enumerate(EXPECTED):
        a = apps[i]
        t.ok(a["id"] == aid, f"[{aid}] id")
        t.ok(a["name"] == name, f"[{aid}] 이름 {name}")
        t.ok(a["desc"] == desc, f"[{aid}] 설명")
        t.ok(a["url"] == url, f"[{aid}] URL {url} ({a['url']})")
    t.ok(apps[1].get("note") == PAY_NOTE, f"빠망아 도와줘! 원 제작자 표기 ({apps[1].get('note')!r})")
    t.ok(all("note" not in a for j, a in enumerate(apps) if j != 1), "다른 앱에는 note 없음")
    t.ok(data["footer"] == FOOTER, "footer 문구")
    t.ok(data["news"]["url"] == NEWS_URL, "진안신문 URL")
    t.ok(data["news"]["label"] == "진안신문 바로가기 ↗", f"진안신문 라벨 ({data['news']['label']!r})")
    raw_all = ""
    for f in ["apps.json", "index.html", "manifest.json", "README.md"]:
        pth = os.path.join(ROOT, f)
        if os.path.exists(pth):
            raw_all += open(pth, encoding="utf-8").read()
    t.ok(FORBIDDEN not in raw_all, f"금지 문구 '{FORBIDDEN}' 없음")
    t.ok("진안읍" not in raw_all, "'진안읍' 언급 없음")
    t.ok("픽앤고" in raw_all, "'픽앤고' 표기 존재")
    html_raw = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    for prop in ['property="og:title"', 'property="og:description"', 'property="og:image"',
                 'property="og:url"', 'property="og:type"', 'name="twitter:card"']:
        t.ok(prop in html_raw, f"OG 메타 {prop}")
    t.ok('content="https://jin-an.kr/og-image.png"' in html_raw, "og:image 절대 URL")
    t.ok('content="https://jin-an.kr/"' in html_raw and 'rel="canonical" href="https://jin-an.kr/"' in html_raw, "og:url·canonical")

    srv = serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        # ── 2. 모바일 라이트 ────────────────────────────────
        print("== 2. 모바일 390×844 라이트")
        ctx, page, errors = open_page(browser, 390, 844, "light")
        t.ok("진안군 생활 포털" in page.locator(".hero h1").inner_text(), "헤더 제목 '진안군 생활 포털'")
        t.ok("진안 생활 도구를 한곳에 모았어요" in page.locator(".hero .sub").inner_text(), "헤더 부제")
        t.ok(page.locator("#appCount").inner_text().strip() == "생활 도구 5개", f"개수 칩 ({page.locator('#appCount').inner_text()!r})")
        t.ok(page.locator(".app").count() == 5, f"카드 5장 ({page.locator('.app').count()})")
        for i, (aid, name, desc, url, col, tint, cdk, tdk, sym) in enumerate(EXPECTED):
            card = page.locator(f'.app[data-app="{aid}"]')
            t.ok(card.count() == 1, f"[{aid}] 카드 존재")
            t.ok(card.get_attribute("href") == url, f"[{aid}] href {url} ({card.get_attribute('href')})")
            t.ok(card.get_attribute("target") == "_blank", f"[{aid}] target=_blank")
            rel = (card.get_attribute("rel") or "").split()
            t.ok("noopener" in rel, f"[{aid}] rel noopener ({card.get_attribute('rel')})")
            txt = card.inner_text()
            t.ok(name in txt, f"[{aid}] 이름 표시")
            t.ok(desc in txt, f"[{aid}] 설명 표시")
            t.ok(card.locator(".app-name").inner_text().strip() == name, f"[{aid}] 이름 정확")
            t.ok(card.locator(".app-desc").inner_text().strip() == desc, f"[{aid}] 설명 정확")
            ico = card.locator(".app-ico")
            t.ok(ico.evaluate("e => getComputedStyle(e).backgroundColor") == tint, f"[{aid}] 아이콘 타일 tint (라이트) {tint}")
            t.ok(ico.evaluate("e => getComputedStyle(e).color") == col, f"[{aid}] 포인트 컬러 (라이트) {col}")
            href_attr = card.locator(".app-ico use").get_attribute("href")
            t.ok(href_attr == f"#{sym}", f"[{aid}] 아이콘 심볼 #{sym} ({href_attr})")
        pay = page.locator('.app[data-app="pay"]')
        t.ok(PAY_NOTE in pay.inner_text(), "빠망아 도와줘! 카드에 '픽앤고 님 제작 · 허락 받아 연결'")
        t.ok(pay.locator(".app-note").inner_text().strip() == PAY_NOTE, "note 정확 문구")
        t.ok(page.locator('.app[data-app="pay"] .app-note').is_visible(), "note 보임")
        body_txt = page.inner_text("body")
        t.ok(FORBIDDEN not in body_txt and "진안읍" not in body_txt, "화면에 금지 문구 없음")
        t.ok(page.locator("footer .org").inner_text().strip() == FOOTER, f"푸터 '{FOOTER}'")
        t.ok(page.locator("footer").inner_text().strip() == FOOTER, "푸터는 한 줄만")
        nl = page.locator("#newsLink")
        t.ok(nl.count() == 1 and nl.is_visible(), "진안신문 링크 보임")
        ntxt = " ".join(nl.inner_text().split())
        t.ok(ntxt == "진안신문 바로가기 ↗", f"진안신문 문구 ({ntxt!r})")
        t.ok(nl.get_attribute("href") == NEWS_URL, f"진안신문 href ({nl.get_attribute('href')})")
        t.ok(nl.get_attribute("target") == "_blank", "진안신문 target=_blank")
        nrel = (nl.get_attribute("rel") or "").split()
        t.ok("noopener" in nrel and "noreferrer" in nrel, f"진안신문 rel ({nl.get_attribute('rel')})")
        t.ok(text_block_height(page, "#newsLink") <= 24, "진안신문 1줄")
        # 5개 카드가 첫 화면(844) 안에 모두 들어오는지
        boxes = [page.locator(f'.app[data-app="{e[0]}"]').bounding_box() for e in EXPECTED]
        t.ok(all(b and b["height"] >= 44 for b in boxes), "카드 터치 높이 ≥ 44px")
        t.ok(all(b and b["y"] + b["height"] <= 844 for b in boxes), "5개 카드 모두 첫 화면 안")
        t.ok(page.locator("footer .org").bounding_box()["y"] + 30 <= 844, "푸터도 첫 화면 안")
        # 카드 순서
        order = page.evaluate("() => Array.from(document.querySelectorAll('.app')).map(e => e.dataset.app)")
        t.ok(order == [e[0] for e in EXPECTED], f"카드 순서 {order}")
        t.ok(overflow(page) <= 0, f"가로 넘침 0px ({overflow(page)})")
        t.ok(not errors, f"콘솔 오류 0 ({errors[:2]})")
        t.ok(page.locator("#installBar").is_visible(), "홈 화면에 추가 바 보임")
        t.ok("홈 화면에 추가" in page.locator("#installBtn").inner_text(), "홈 화면에 추가 버튼 라벨")
        bb = page.locator("#installBar").bounding_box()
        t.ok(bb and bb["width"] <= 362 + 1 and bb["height"] >= 40, f"설치 바 모바일 인라인 크기 ({bb})")
        shot(page, "local_portal_mobile.png")

        # ── 3. 모바일 다크 ───────────────────────────────────
        print("== 3. 모바일 390×844 다크")
        ctx, page, errors = open_page(browser, 390, 844, "dark")
        bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
        t.ok(bg == "rgb(16, 18, 22)", f"다크 배경 #101216 ({bg})")
        card_bg = page.locator(".app").first.evaluate("e => getComputedStyle(e).backgroundColor")
        t.ok(card_bg == "rgb(25, 28, 34)", f"다크 카드 #191C22 ({card_bg})")
        for aid, name, desc, url, col, tint, cdk, tdk, sym in EXPECTED:
            ico = page.locator(f'.app[data-app="{aid}"] .app-ico')
            t.ok(ico.evaluate("e => getComputedStyle(e).backgroundColor") == tdk, f"[{aid}] 아이콘 타일 (다크) {tdk}")
            t.ok(ico.evaluate("e => getComputedStyle(e).color") == cdk, f"[{aid}] 포인트 컬러 (다크) {cdk}")
        t.ok(page.locator(".app").count() == 5, "다크 카드 5장")
        t.ok(overflow(page) <= 0, f"다크 가로 넘침 0px ({overflow(page)})")
        t.ok(not errors, f"다크 콘솔 오류 0 ({errors[:2]})")
        shot(page, "local_portal_mobile_dark.png")
        ctx.close()

        # ── 4. PC 1280×800 ──────────────────────────────────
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
        t.ok(overflow(page) <= 0, f"PC 가로 넘침 0px ({overflow(page)})")
        t.ok(not errors, f"PC 콘솔 오류 0 ({errors[:2]})")
        shot(page, "local_portal_desktop.png")
        ctx.close()

        # ── 5. apps.json 자동 렌더 ──────────────────────────
        print("== 5. apps.json 1줄 추가 → 자동 렌더")
        d2 = json.loads(json.dumps(data))
        d2["apps"].append({"id": "test-app", "name": "새 앱", "desc": "데이터만 추가한 테스트 앱",
                           "url": "https://new.jin-an.kr", "icon": "unknown-icon",
                           "color": "#0F766E", "tint": "#E6F5F3"})
        ctx, page, errors = open_page(browser, 390, 844, "light", route_apps=d2)
        t.ok(page.locator(".app").count() == 6, f"카드 6장 ({page.locator('.app').count()})")
        last = page.locator('.app[data-app="test-app"]')
        t.ok(last.count() == 1 and last.get_attribute("href") == "https://new.jin-an.kr", "새 앱 카드 렌더·href")
        t.ok(last.locator(".app-ico use").get_attribute("href") == "#ico-link", "모르는 아이콘 → 기본 아이콘")
        t.ok(page.locator("#appCount").inner_text().strip() == "생활 도구 6개", "개수 칩 자동 갱신 6개")
        ctx.close()

        # ── 6. 홈 화면에 추가 ───────────────────────────────
        print("== 6. 홈 화면에 추가 (바 · 시트 · 매트릭스 · standalone)")
        # 6-1 기본(PC UA) → 안내 시트 2컷
        ctx, page, errors = open_page(browser, 390, 844, "light")
        page.locator("#installBtn").click()
        page.wait_for_selector("#installGuide:not([hidden])")
        t.ok(page.locator("#installGuide").is_visible(), "버튼 → 안내 시트 열림")
        t.ok(page.locator("#installGuide .ig-steps li").count() == 2, "2컷(2단계) 안내")
        st = page.locator("#installGuide").inner_text()
        t.ok("PC 브라우저" in st and "앱 설치" in st, "PC UA: PC 2단계 안내")
        t.ok(page.locator("#ig-never").is_visible() and "다시 보지 않기" in page.locator("#ig-never").inner_text(), "다시 보지 않기 버튼")
        t.ok(overflow(page) <= 0, f"시트 열림 시 가로 넘침 0 ({overflow(page)})")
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

        # 6-2 iPhone Safari
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=IOS_SAFARI)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok("아이폰 사파리" in st and "공유" in st and "홈 화면에 추가" in st, "iPhone Safari: 공유 → 홈 화면에 추가")
        t.ok("화면 아래" in st, "iPhone Safari: 화면 아래 공유")
        t.ok(page.locator("#ig-kakao").is_hidden(), "iPhone Safari: 카톡 안내 숨김")
        page.wait_for_timeout(300)
        shot(page, "local_install_sheet_ios.png")
        ctx.close()

        # 6-3 iPhone Chrome
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=IOS_CHROME)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok("아이폰 크롬" in st and "주소창 옆" in st and "아래로 내려" in st, "iPhone Chrome: 주소창 옆 공유 → 아래로 내려")
        ctx.close()

        # 6-4 iPhone 카톡 인앱
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=IOS_KAKAO)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok(page.locator("#ig-kakao").is_visible(), "iPhone 카톡: 카톡 인앱 안내 표시")
        t.ok("Safari로 열기" in st, "iPhone 카톡: 'Safari로 열기' 안내")
        ctx.close()

        # 6-5 Android Chrome
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=ANDROID_CHROME)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok("안드로이드 크롬" in st and "⋮" in st and "앱 설치" in st, "Android Chrome: ⋮ 메뉴 → 앱 설치")
        ctx.close()

        # 6-6 Samsung Internet
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=ANDROID_SAMSUNG)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok("삼성 인터넷" in st and "≡" in st and "홈 화면에 추가" in st, "Samsung Internet: ≡ 메뉴 → 홈 화면에 추가")
        ctx.close()

        # 6-7 Android 카톡 인앱
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=ANDROID_KAKAO)
        page.locator("#installBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installGuide").inner_text()
        t.ok(page.locator("#ig-kakao").is_visible() and "Chrome으로 열기" in st, "Android 카톡: 'Chrome으로 열기' 안내")
        ctx.close()

        # 6-8 다시 보지 않기 → localStorage 저장 · 새로고침 유지
        ctx, page, errors = open_page(browser, 390, 844, "light")
        page.locator("#installBtn").click(); page.wait_for_timeout(80)
        page.locator("#ig-never").click(); page.wait_for_timeout(120)
        t.ok(page.locator("#installGuide").is_hidden(), "다시 보지 않기 → 시트 닫힘")
        t.ok(page.locator("#installBar").is_hidden(), "다시 보지 않기 → 바 숨김")
        t.ok(page.evaluate("() => localStorage.getItem('jinan-portal-install-dismissed')") == "1", "localStorage 저장")
        page.reload(wait_until="networkidle"); page.wait_for_selector(".app"); page.wait_for_timeout(200)
        t.ok(page.locator("#installBar").is_hidden(), "새로고침 후에도 숨김 유지")
        ctx.close()

        # 6-9 바의 ✕ → 숨김 + 저장
        ctx, page, errors = open_page(browser, 390, 844, "light")
        page.locator("#installBarClose").click(); page.wait_for_timeout(100)
        t.ok(page.locator("#installBar").is_hidden(), "바 ✕ → 숨김")
        t.ok(page.evaluate("() => localStorage.getItem('jinan-portal-install-dismissed')") == "1", "바 ✕ → localStorage 저장")
        ctx.close()

        # 6-10 beforeinstallprompt → 클릭 1번으로 OS 설치 창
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

        # 6-11 standalone → 자동 숨김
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

        # ── 7. PWA ──────────────────────────────────────────
        print("== 7. PWA (manifest · 아이콘 · OG · 서비스워커)")
        ctx, page, errors = open_page(browser, 390, 844, "light", sw=True)
        for pth in ["/manifest.json", "/icon-192.png", "/icon-512.png", "/icon-maskable-512.png",
                    "/apple-touch-icon.png", "/favicon-32.png", "/og-image.png", "/sw.js", "/apps.json"]:
            r = page.request.get(BASE + pth)
            t.ok(r.status == 200, f"{pth} 200 ({r.status})")
        mf = page.request.get(BASE + "/manifest.json").json()
        t.ok(mf["name"] == "진안군 생활 포털" and mf["short_name"] == "진안 포털", "manifest 이름")
        t.ok(mf["display"] == "standalone" and mf["start_url"] == "/", "manifest standalone·start_url")
        t.ok(len(mf["icons"]) == 3 and any(i["purpose"] == "maskable" for i in mf["icons"]), "manifest 아이콘 3종(any 2 + maskable)")
        swtxt = page.request.get(BASE + "/sw.js").text()
        t.ok("jinan-portal-v1" in swtxt and "no-store" in swtxt, "서비스워커 캐시 버전·no-store")
        page.wait_for_timeout(1200)
        sw_state = page.evaluate("""async () => {
            const reg = await navigator.serviceWorker.getRegistration();
            return reg ? { active: !!reg.active, scope: reg.scope } : null;
        }""")
        t.ok(sw_state and sw_state["active"], f"서비스워커 활성 ({sw_state})")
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
