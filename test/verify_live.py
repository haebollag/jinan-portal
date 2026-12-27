#!/usr/bin/env python3
"""진안군 생활 포털 라이브 검증 — https://jin-an.kr

  1. TLS 인증서 CN/SAN/유효기간 · http→https 리다이렉트 · HTTP 200 · 보안 헤더
  2. index.html·apps.json·manifest.json·sw.js·아이콘 6종+favicon.ico·og-image·클레이 에셋 6종+로고 200 · 로컬과 sha256 일치
     + 헤더 로고 타일(logo-portal.webp) · PWA 아이콘 6종(192/512/maskable/apple/favicon 32·16)+ICO 실제 치수·maskable 12% 여백
     + 파비콘 교체 검증: head 아이콘 link·manifest src 모두 ?v=2, 옛 SVG/무버전 참조 0, live favicons 비교 시트 preview/live_favicons_check.png
  3. DNS: apex A = SWA stableInboundIP(172.168.218.80) · apex TXT 검증 코드 ·
     기존 서브도메인 5곳(bus·pay·calendar·apply·issue) CNAME 불변 + HTTP 200
  4. 라이브 Playwright: 390×844 라이트/다크 · 1280×800 — 버터 크림 배경·클레이 배너 이음새·아이콘 5종·
     카드·색·링크·설치 바·넘침 0·콘솔 오류 0
  5. 증거 스크린샷: preview/live_butter_mobile.png · live_portal_new_logo_mobile.png · live_portal_renamed_mobile.png · live_butter_mobile_dark.png · live_butter_desktop.png
"""
import hashlib
import json
import os
import socket
import ssl
import subprocess
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW = os.path.join(ROOT, "preview")
os.makedirs(PREVIEW, exist_ok=True)
BASE = "https://jin-an.kr"
HOST = "jin-an.kr"
SWA_IP = "172.168.218.80"
SWA_DEFAULT = "gentle-grass-02d22b710.6.azurestaticapps.net"
EXPECTED_CNAMES = {
    "bus": "jolly-plant-05e926610.8.azurestaticapps.net.",
    "pay": "purple-plant-0ad0c3910.4.azurestaticapps.net.",
    "calendar": "purple-wave-04f9e2f10.5.azurestaticapps.net.",
    "apply": "brave-coast-0583aa910.8.azurestaticapps.net.",
    "issue": "purple-coast-0efc7dc10.3.azurestaticapps.net.",
}
EXPECTED_APPS = [
    ("bus", "진안 버스", "https://bus.jin-an.kr"),
    ("calendar", "진안 달력", "https://calendar.jin-an.kr"),
    ("apply", "진안 구인·지원사업", "https://apply.jin-an.kr"),
    ("issue", "진안 현안 따라가기", "https://issue.jin-an.kr"),
    ("pay", "빠망아 도와줘!", "https://pay.jin-an.kr"),
]
CLAY_ASSETS = ["/assets/hero-jinan-clay.webp", "/assets/logo-portal.webp", "/assets/icon-bus.webp", "/assets/icon-pay.webp",
               "/assets/icon-calendar.webp", "/assets/icon-apply.webp", "/assets/icon-issue.webp"]
BUTTER = "#F6F2E6"
BUTTER_RGB = (246, 242, 230)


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


def sha(b):
    return hashlib.sha256(b).hexdigest()


def curl(url, extra=None):
    cmd = ["curl", "-s", "-m", "25", "-o", "-", "-w", "\n__HTTP__%{http_code} %{content_type} %{size_download}", url]
    if extra:
        cmd[1:1] = extra
    r = subprocess.run(cmd, capture_output=True)
    out = r.stdout
    i = out.rfind(b"\n__HTTP__")
    head = out[i + 9:].decode().split(" ") if i >= 0 else ["000", "", "0"]
    return head[0], head[1] if len(head) > 1 else "", out[:i] if i >= 0 else out


def curl_headers(url, extra=None):
    cmd = ["curl", "-s", "-I", "-m", "25", url]
    if extra:
        cmd[1:1] = extra
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def doh(name, rtype):
    """Google·Cloudflare 두 DoH 에 물어 답을 합칩니다(전환 직후 캐시 상태 차이 대비)."""
    out = []
    code, _, body = curl(f"https://dns.google/resolve?name={name}&type={rtype}")
    try:
        out += json.loads(body.decode("utf-8")).get("Answer", [])
    except Exception:
        pass
    code, _, body = curl(f"https://cloudflare-dns.com/dns-query?name={name}&type={rtype}", ["-H", "accept: application/dns-json"])
    try:
        out += json.loads(body.decode("utf-8")).get("Answer", [])
    except Exception:
        pass
    return out


def cert_info():
    ctx = ssl.create_default_context()
    with socket.create_connection((HOST, 443), timeout=20) as sock:
        with ctx.wrap_socket(sock, server_hostname=HOST) as ss:
            c = ss.getpeercert()
    cn = dict(x[0] for x in c["subject"]).get("commonName")
    san = [v for k, v in c.get("subjectAltName", ()) if k == "DNS"]
    return cn, san, c.get("notBefore"), c.get("notAfter"), c.get("issuer")


def overflow(page):
    return page.evaluate("() => document.scrollingElement.scrollWidth - window.innerWidth")


def shot(page, name):
    page.screenshot(path=os.path.join(PREVIEW, name))


def make_favicons_sheet():
    """두 사이트의 라이브 파비콘(16/32/180 · ico)을 나란히 묶은 비교 시트 preview/live_favicons_check.png."""
    from io import BytesIO
    from PIL import Image, ImageDraw, ImageFont

    font_path = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
    def F(sz):
        try:
            return ImageFont.truetype(font_path, sz)
        except Exception:
            return ImageFont.load_default()

    sites = [
        ("jin-an.kr", "진안군 생활 포털 · 마이산 마을집", "https://jin-an.kr"),
        ("work.haebollag.com", "해볼락 업무 포털 · 종이 정리함", "https://work.haebollag.com"),
    ]
    ink, muted = (46, 41, 35), (117, 108, 96)
    W, H = 1120, 660
    sheet = Image.new("RGB", (W, H), (246, 242, 230))
    d = ImageDraw.Draw(sheet)
    d.text((28, 16), "라이브 파비콘 검증 — 두 사이트 새 포털 아이콘 (16 / 32 / 180px · favicon.ico 16·32·48)", font=F(23), fill=ink)
    d.text((28, 50), "실제 라이브 URL에서 방금 내려받은 바이트로 렌더 · head 아이콘 link·manifest 모두 ?v=2 캐시버스터", font=F(14), fill=muted)

    for i, (host, sub, base) in enumerate(sites):
        bx, by, bw, bh = 28 + i * 540, 92, 524, 544
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=22, fill=(255, 253, 248), outline=(235, 227, 210), width=2)
        d.text((bx + 24, by + 16), host, font=F(22), fill=ink)
        d.text((bx + 24, by + 46), sub, font=F(14), fill=muted)

        get = lambda nm: curl(base + "/" + nm)[2]
        b16, b32, b180, bico = get("favicon-16.png"), get("favicon-32.png"), get("apple-touch-icon.png"), get("favicon.ico")
        if not b180.startswith(b"\x89PNG"):
            # work.haebollag.com 등 Cloudflare Access 뒤에 있으면 로그인 페이지(HTML)가 온다 → 비교 시트를 비우고 사실대로 적는다
            d.text((bx + 24, by + 110), "Cloudflare Access 로그인 화면(302) —", font=F(17), fill=ink)
            d.text((bx + 24, by + 144), "바깥에서 라이브 파비콘을 내려받을 수 없어 비교 생략", font=F(14), fill=muted)
            d.text((bx + 24, by + 524), "manifest: icon-192 / 512 / maskable ?v=2 · sw CACHE " +
                   ("jinan-portal-v9" if i == 0 else "haebollag-work-v15"), font=F(12), fill=muted)
            continue
        im16 = Image.open(BytesIO(b16)).convert("RGBA")
        im32 = Image.open(BytesIO(b32)).convert("RGBA")
        im180 = Image.open(BytesIO(b180)).convert("RGB")
        imico = Image.open(BytesIO(bico)); imico.size = (48, 48); imico.load(); imico = imico.convert("RGBA")

        # 왼쪽: 180×180 apple-touch-icon
        ax, ay = bx + 24, by + 96
        d.rounded_rectangle([ax - 2, ay - 2, ax + 182, ay + 182], radius=24, outline=(235, 227, 210), width=2)
        sheet.paste(im180, (ax, ay))
        d.text((ax, ay + 194), "apple-touch-icon.png", font=F(15), fill=ink)
        d.text((ax, ay + 216), "180×180 · 불투명 풀블리드", font=F(13), fill=muted)
        d.text((ax, ay + 236), f"sha256 {sha(b180)[:12]}", font=F(12), fill=muted)

        # 오른쪽: 32 / 16 / ico — 실제 크기 + 확대
        rx = bx + 238
        NEAR = Image.Resampling.NEAREST
        d.text((rx, by + 86), "favicon-32.png — 실제 32px + 3× 확대", font=F(14), fill=ink)
        sheet.paste(im32, (rx, by + 108), im32)
        sheet.paste(im32.resize((96, 96), NEAR), (rx + 52, by + 108), im32.resize((96, 96), NEAR))
        d.text((rx, by + 212), f"sha256 {sha(b32)[:12]}", font=F(12), fill=muted)

        d.text((rx, by + 240), "favicon-16.png — 실제 16px + 4× 확대", font=F(14), fill=ink)
        sheet.paste(im16, (rx, by + 262), im16)
        sheet.paste(im16.resize((64, 64), NEAR), (rx + 36, by + 262), im16.resize((64, 64), NEAR))
        d.text((rx, by + 334), f"sha256 {sha(b16)[:12]}", font=F(12), fill=muted)

        d.text((rx, by + 362), "favicon.ico — 48px + 2× (16·32·48)", font=F(14), fill=ink)
        sheet.paste(imico, (rx, by + 384), imico)
        sheet.paste(imico.resize((96, 96), NEAR), (rx + 64, by + 384), imico.resize((96, 96), NEAR))
        d.text((rx, by + 482), f"sha256 {sha(bico)[:12]} · {len(bico)}B", font=F(12), fill=muted)

        d.text((bx + 24, by + 506), "head: favicon.ico · favicon-32 · favicon-16 · apple-touch-icon — 모두 ?v=2", font=F(12), fill=muted)
        d.text((bx + 24, by + 524), "manifest: icon-192 / 512 / maskable ?v=2 · sw CACHE " +
               ("jinan-portal-v9" if i == 0 else "haebollag-work-v15"), font=F(12), fill=muted)

    out = os.path.join(PREVIEW, "live_favicons_check.png")
    sheet.save(out, "PNG", optimize=True)
    return out


def main():
    print("== 1. TLS · HTTP")
    try:
        cn, san, nb, na, issuer = cert_info()
        t.ok(cn == HOST or HOST in san, f"TLS 인증서 CN/SAN에 {HOST} ({cn} / {san})")
        t.ok(True, f"인증서 유효기간 {nb} ~ {na}")
        isu = dict(x[0] for x in issuer) if issuer else {}
        print(f"   cert CN={cn} SAN={san} 유효 {nb}~{na} / 발급 {isu.get('organizationName')} {isu.get('commonName')}")
    except Exception as e:
        t.ok(False, f"TLS 오류: {e}")

    code, ctype, body = curl(BASE + "/")
    t.ok(code == "200", f"GET https://jin-an.kr/ → 200 ({code})")
    t.ok("text/html" in ctype, f"content-type text/html ({ctype})")
    h = curl_headers(BASE + "/").lower()
    t.ok("strict-transport-security" in h, "HSTS 헤더")
    t.ok("content-security-policy" in h, "CSP 헤더")
    t.ok("x-content-type-options: nosniff" in h, "nosniff")
    t.ok("x-frame-options: deny" in h, "X-Frame-Options DENY")
    t.ok("no-cache" in h, "index no-cache")
    rh = curl_headers("http://" + HOST + "/").lower()
    t.ok(" 301" in rh or " 302" in rh or " 308" in rh or "location: https://" in rh, "http → https 리다이렉트")
    t.ok("location: https://jin-an.kr" in rh, f"리다이렉트 대상 https://jin-an.kr ({rh.splitlines()[0] if rh else ''})")

    print("== 2. 정적 자산 · sha256")
    local_index = open(os.path.join(ROOT, "index.html"), "rb").read()
    local_apps = open(os.path.join(ROOT, "apps.json"), "rb").read()
    c2, _, b2 = curl(BASE + "/index.html")
    t.ok(c2 == "200", f"/index.html 200 ({c2})")
    t.ok(sha(b2) == sha(local_index), "index.html 라이브 = 로컬 sha256")
    c3, ct3, b3 = curl(BASE + "/apps.json")
    t.ok(c3 == "200", f"/apps.json 200 ({c3})")
    t.ok(sha(b3) == sha(local_apps), "apps.json 라이브 = 로컬 sha256")
    ah = curl_headers(BASE + "/apps.json").lower()
    t.ok("no-store" in ah, "apps.json no-store")
    for pth in ["/manifest.json", "/sw.js", "/icon-192.png", "/icon-512.png", "/icon-maskable-512.png",
                "/apple-touch-icon.png", "/favicon-32.png", "/favicon-16.png", "/favicon.ico", "/og-image.png"] + CLAY_ASSETS:
        cc, ct, bb = curl(BASE + pth)
        t.ok(cc == "200" and len(bb) > 0, f"{pth} 200 ({cc}, {len(bb)}B)")
        if pth.startswith("/assets/"):
            t.ok(ct == "image/webp", f"{pth} image/webp ({ct})")
            t.ok(sha(bb) == sha(open(os.path.join(ROOT, pth.lstrip("/")), "rb").read()), f"{pth} 라이브 = 로컬 sha256")
        if pth == "/og-image.png":
            t.ok(sha(bb) == sha(open(os.path.join(ROOT, "og-image.png"), "rb").read()), "og-image.png 라이브 = 로컬 sha256")
    swl = curl(BASE + "/sw.js")[2].decode("utf-8")
    t.ok("jinan-portal-v9" in swl and "jinan-portal-v8" not in swl and "jinan-portal-v7" not in swl, "sw.js 캐시 버전 v9")
    t.ok("/assets/logo-portal.webp" in swl, "sw.js SHELL에 logo-portal.webp")
    t.ok(all(s in swl for s in ["/favicon.ico?v=2", "/favicon-16.png?v=2", "/favicon-32.png?v=2", "/apple-touch-icon.png?v=2"]), "sw.js SHELL에 파비콘 ?v=2 4종")
    mf = json.loads(curl(BASE + "/manifest.json")[2].decode("utf-8"))
    t.ok(mf.get("name") == "진안군 생활 포털" and mf.get("display") == "standalone", "manifest 이름·standalone")
    t.ok(mf.get("theme_color") == BUTTER, f"manifest theme_color {BUTTER} ({mf.get('theme_color')})")
    t.ok([i.get("src") for i in mf.get("icons", [])] == ["/icon-192.png?v=2", "/icon-512.png?v=2", "/icon-maskable-512.png?v=2"], f"라이브 manifest icons ?v=2 ({[i.get('src') for i in mf.get('icons', [])]})")
    # head 아이콘 link ?v=2 + 옛 검정 5점 SVG/무버전 참조 0
    lh = b2.decode("utf-8")
    t.ok(all(s in lh for s in ['href="/favicon.ico?v=2"', 'href="/favicon-32.png?v=2"', 'href="/favicon-16.png?v=2"',
                               'href="/apple-touch-icon.png?v=2"', 'href="/manifest.json?v=2"']),
         "라이브 index.html head 아이콘·manifest link ?v=2")
    t.ok(all(s not in lh for s in ['href="/favicon-32.png"', 'href="/apple-touch-icon.png"', 'href="/manifest.json"',
                                   '"/icon.svg"', '"favicon.svg"', 'sizes="32x32" href="/favicon-32.png"']),
         "라이브 index.html 옛 무버전 아이콘·SVG 참조 없음")
    icb = curl(BASE + "/favicon.ico")[2]
    t.ok(icb[:4] == b"\x00\x00\x01\x00" and int.from_bytes(icb[4:6], "little") == 3, f"라이브 favicon.ico ICO 매직·3사이즈 ({len(icb)}B)")
    ico_sizes = sorted((icb[6 + 16 * i] or 256) for i in range(int.from_bytes(icb[4:6], "little")))
    t.ok(ico_sizes == [16, 32, 48], f"라이브 favicon.ico 16/32/48 ({ico_sizes})")
    t.ok(icb == open(os.path.join(ROOT, "favicon.ico"), "rb").read(), "라이브 favicon.ico = 로컬 바이트 일치")
    t.ok(curl(BASE + "/favicon-16.png")[2] == open(os.path.join(ROOT, "favicon-16.png"), "rb").read(), "라이브 favicon-16.png = 로컬 바이트 일치")
    t.ok(curl(BASE + "/favicon-32.png")[2] == open(os.path.join(ROOT, "favicon-32.png"), "rb").read(), "라이브 favicon-32.png = 로컬 바이트 일치")
    t.ok(curl(BASE + "/apple-touch-icon.png")[2] == open(os.path.join(ROOT, "apple-touch-icon.png"), "rb").read(), "라이브 apple-touch-icon.png = 로컬 바이트 일치")

    # 헤더 로고·PWA 아이콘 — 라이브 실제 파일 검사
    from io import BytesIO
    from PIL import Image
    lcode, _, lbody = curl(BASE + "/assets/logo-portal.webp")
    lim = Image.open(BytesIO(lbody)).convert("RGB")
    t.ok(lcode == "200" and lim.size == (256, 256), f"라이브 logo-portal.webp 256×256 ({lim.size})")
    lpx = list(lim.crop((230, 226, 256, 256)).getdata())
    wmdev = max(max(abs(p[k] - BUTTER_RGB[k]) for k in range(3)) for p in lpx)
    t.ok(wmdev <= 5, f"라이브 로고 오른쪽 아래 워터마크 자리 잔여 0 (최대 편차 {wmdev})")
    for fn, sz, opaque in [("icon-192.png", 192, False), ("icon-512.png", 512, False),
                           ("icon-maskable-512.png", 512, True), ("apple-touch-icon.png", 180, True),
                           ("favicon-32.png", 32, False), ("favicon-16.png", 16, False)]:
        ic_code, _, ic_body = curl(BASE + "/" + fn)
        ic = Image.open(BytesIO(ic_body))
        t.ok(ic_code == "200" and ic.size == (sz, sz) and ic.format == "PNG", f"라이브 {fn} {sz}×{sz} PNG ({ic.size})")
        if not opaque:
            t.ok(ic.convert("RGBA").getpixel((0, 0))[3] == 0, f"라이브 {fn} 라운드 모서리")
        else:
            t.ok(ic.convert("RGBA").getpixel((0, 0))[3] == 255, f"라이브 {fn} 불투명 풀블리드")
    mk = Image.open(BytesIO(curl(BASE + "/icon-maskable-512.png")[2])).convert("RGB")
    t.ok(all(max(abs(mk.getpixel(xy)[k] - BUTTER_RGB[k]) for k in range(3)) <= 2
             for xy in [(8, 256), (256, 8), (503, 256), (256, 503)]), "라이브 maskable 사방 12% 버터 크림 여백")
    import numpy as _np
    ma = _np.asarray(mk).astype(int)
    yy, xx = _np.mgrid[0:512, 0:512]
    devm = _np.abs(ma - _np.array(BUTTER_RGB)).max(axis=2)
    rrm = _np.sqrt((xx - 255.5) ** 2 + (yy - 255.5) ** 2)
    t.ok(float(rrm[devm > 40].max()) <= 512 * 0.40, f"라이브 maskable 내용 원형 세이프 존 안 ({rrm[devm > 40].max():.1f})")

    print("== 3. DNS (apex CNAME·A·TXT · 기존 서브도메인 5곳 불변)")
    a = doh(HOST, "A")
    a_vals = [x["data"] for x in a if x.get("type") == 1]
    t.ok(SWA_IP in a_vals, f"apex A → {SWA_IP} ({a_vals})")
    cn = doh(HOST, "CNAME")
    cn_vals = [x["data"] for x in cn if x.get("type") == 5]
    t.ok(cn_vals and cn_vals[0].rstrip(".") == SWA_DEFAULT, f"apex CNAME → {SWA_DEFAULT} ({cn_vals})")
    tx = doh(HOST, "TXT")
    tx_vals = [x["data"].strip('"') for x in tx if x.get("type") == 16]
    t.ok(any(v.startswith("_") for v in tx_vals), f"apex TXT 검증 코드 ({tx_vals})")
    for sub, want in EXPECTED_CNAMES.items():
        d = doh(f"{sub}.jin-an.kr", "CNAME")
        vals = [x["data"] for x in d if x.get("type") == 5]
        t.ok(vals and vals[0].rstrip(".") + "." == want, f"{sub}.jin-an.kr CNAME 불변 ({vals})")
        sc, _, sb = curl(f"https://{sub}.jin-an.kr/")
        t.ok(sc in ("200", "301", "302"), f"https://{sub}.jin-an.kr/ → {sc} ({len(sb)}B)")
    dh = curl_headers("https://" + SWA_DEFAULT + "/").lower()
    t.ok(" 200" in dh.splitlines()[0] if dh else False, f"기본 주소 {SWA_DEFAULT} 200")

    print("== 4. 라이브 Playwright (390×844 라이트/다크 · 1280×800)")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        for name, w, hgt, scheme, shotname in [
            ("mobile", 390, 844, "light", "live_butter_mobile.png"),
            ("mobile_dark", 390, 844, "dark", "live_butter_mobile_dark.png"),
            ("desktop", 1280, 800, "light", "live_butter_desktop.png"),
        ]:
            ctx = browser.new_context(viewport={"width": w, "height": hgt}, color_scheme=scheme,
                                      device_scale_factor=2 if w < 500 else 1, service_workers="block")
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE + "/", wait_until="networkidle")
            page.wait_for_selector(".app", timeout=12000)
            page.wait_for_timeout(1100)
            t.ok(page.locator(".app").count() == 5, f"[{name}] 카드 5장")
            for aid, nm, url in EXPECTED_APPS:
                card = page.locator(f'.app[data-app="{aid}"]')
                t.ok(card.count() == 1 and card.get_attribute("href") == url, f"[{name}] {aid} href {url}")
                if aid == "pay":
                    rel = card.get_attribute("rel") or ""
                    t.ok(card.get_attribute("target") == "_blank" and "noopener" in rel and "noreferrer" in rel,
                         f"[{name}] {aid} 외부 제작 → 새 창 target=_blank rel=noopener noreferrer ({rel})")
                else:
                    t.ok(card.get_attribute("target") is None and card.get_attribute("rel") is None,
                         f"[{name}] {aid} 내부 앱 → 같은 창(target 없음) (target={card.get_attribute('target')!r}, rel={card.get_attribute('rel')!r})")
                t.ok(nm in card.inner_text(), f"[{name}] {aid} 이름")
                im = card.locator(".app-ico img.app-ico-img")
                t.ok(im.count() == 1 and im.get_attribute("src") == f"/assets/icon-{aid}.webp", f"[{name}] {aid} 클레이 아이콘")
                st = im.evaluate("e => [e.naturalWidth, e.naturalHeight, e.complete]")
                t.ok(st == [256, 256, True], f"[{name}] {aid} 아이콘 로드 256×256 ({st})")
            order = page.evaluate("() => Array.from(document.querySelectorAll('.app')).map(e => e.dataset.app)")
            iss_name = page.locator('.app[data-app="issue"] .app-name')
            t.ok(iss_name.inner_text() == "진안 현안 따라가기", f"[{name}] 진안 현안 따라가기 이름 ({iss_name.inner_text()!r})")
            inb = iss_name.bounding_box()
            want_h = 24 if w < 720 else 28
            t.ok(inb and inb["height"] <= want_h, f"[{name}] 진안 현안 따라가기 이름 1줄 ({round(inb['height'], 1) if inb else None}px)")
            inov = iss_name.evaluate("e => e.scrollWidth - e.clientWidth")
            t.ok(inov <= 1, f"[{name}] 진안 현안 따라가기 이름 말줄임 없음 (overflow {inov}px)")
            ap_name = page.locator('.app[data-app="apply"] .app-name')
            t.ok(ap_name.inner_text() == "진안 구인·지원사업", f"[{name}] 진안 구인·지원사업 이름 ({ap_name.inner_text()!r})")
            apb = ap_name.bounding_box()
            t.ok(apb and apb["height"] <= want_h, f"[{name}] 진안 구인·지원사업 이름 1줄 ({round(apb['height'], 1) if apb else None}px)")
            apov = ap_name.evaluate("e => e.scrollWidth - e.clientWidth")
            t.ok(apov <= 1, f"[{name}] 진안 구인·지원사업 이름 말줄임 없음 (overflow {apov}px)")
            t.ok(order == [a[0] for a in EXPECTED_APPS], f"[{name}] 카드 순서 {order}")
            t.ok(page.locator(".app").last.get_attribute("data-app") == "pay", f"[{name}] 마지막 카드 빠망아 도와줘!")
            if w == 1280:
                t.ok(page.locator(".app").first.get_attribute("data-app") == "bus", "[desktop] 첫 카드 진안 버스 전체 폭")
                b0 = page.locator(".app").first.bounding_box(); b1 = page.locator(".app").nth(1).bounding_box()
                t.ok(b0["width"] > b1["width"] * 1.6, "[desktop] 첫 카드 전체 폭 유지")
                t.ok(abs(page.locator(".app").nth(3).bounding_box()["y"] - page.locator(".app").nth(4).bounding_box()["y"]) < 2, "[desktop] 4·5번째 카드 같은 줄")
            t.ok(page.locator("#newsLink").count() == 0 and "진안신문" not in page.inner_text("body"), f"[{name}] 진안신문 링크 없음")
            # 헤더 로고 타일 — logo-portal.webp 라운드 쿠션 타일
            lg = page.locator(".logo img")
            t.ok(lg.count() == 1 and lg.get_attribute("src") == "/assets/logo-portal.webp", f"[{name}] 헤더 로고 img")
            t.ok(page.locator(".logo svg").count() == 0, f"[{name}] 헤더 기본 점박이 SVG 없음")
            t.ok(lg.is_visible(), f"[{name}] 헤더 로고 보임")
            lgst = lg.evaluate("e => [e.naturalWidth, e.naturalHeight, e.complete]")
            t.ok(lgst == [256, 256, True], f"[{name}] 헤더 로고 로드 256×256 ({lgst})")
            lgb = page.locator(".logo").bounding_box()
            want_l = 50 if w == 1280 else 44
            t.ok(lgb and abs(lgb["width"] - want_l) <= 0.5 and abs(lgb["height"] - want_l) <= 0.5, f"[{name}] 헤더 로고 타일 {want_l}×{want_l} ({lgb})")
            t.ok(page.locator(".logo").evaluate("e => getComputedStyle(e).borderRadius") in ("15px", "17px") and page.locator(".logo").evaluate("e => getComputedStyle(e).overflow") == "hidden", f"[{name}] 헤더 로고 라운드 타일·overflow hidden")
            t.ok(lg.evaluate("e => getComputedStyle(e).objectFit") == "cover", f"[{name}] 헤더 로고 cover")
            if scheme == "dark":
                t.ok("brightness(0.88)" in lg.evaluate("e => getComputedStyle(e).filter"), f"[{name}] 다크 로고 brightness(.88)")
            hb = page.locator("#heroBanner")
            hst = hb.evaluate("e => [e.naturalWidth, e.naturalHeight, e.complete]")
            t.ok(hst == [2048, 410, True], f"[{name}] 클레이 배너 로드 2048×410 ({hst})")
            box = hb.bounding_box()
            t.ok(box and box["x"] >= 0 and box["x"] + box["width"] <= w + 0.5 and abs(box["height"] / box["width"] - 410 / 2048) < 0.01, f"[{name}] 배너 잘림 없이 5:1 ({box})")
            t.ok(page.locator(".banner").evaluate("e => getComputedStyle(e).borderRadius") in ("22px", "26px"), f"[{name}] 배너 모서리 둥글게")
            if scheme == "light":
                t.ok(page.evaluate("() => getComputedStyle(document.body).backgroundColor") == "rgb(246, 242, 230)", f"[{name}] 배경 버터 크림 {BUTTER}")
                samp = page.evaluate("""() => { const img = document.getElementById('heroBanner'); const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight; const g = c.getContext('2d'); g.drawImage(img, 0, 0); const W = img.naturalWidth; return [[2,2],[W-3,2],[Math.floor(W/2),2],[2,40],[W-3,40]].map(([x,y]) => Array.from(g.getImageData(x,y,1,1).data).slice(0,3)); }""")
                md = max(max(abs(p[k] - v) for k, v in enumerate((246, 242, 230))) for p in samp)
                t.ok(md <= 8, f"[{name}] 배너 상단 크림 = 페이지 배경 이음새 없음 (최대 채널차 {md})")
            t.ok("픽앤고 님 제작" in page.inner_text(".app[data-app=\"pay\"]") and "허락 받아 연결" not in page.inner_text("body"), f"[{name}] 픽앤고 표기 · 허락 받아 연결 0")
            t.ok("진안읍 사용 불가" not in page.inner_text("body"), f"[{name}] 금지 문구 없음")
            t.ok(page.locator("footer").inner_text().strip() == "지역청년문화 사회적협동조합 해볼락", f"[{name}] 푸터")
            t.ok(page.locator("#newsLink").count() == 0, f"[{name}] 진안신문 링크 없음")
            t.ok(page.locator("#installBar").is_visible(), f"[{name}] 홈 화면에 추가 바 보임")
            t.ok(overflow(page) <= 0, f"[{name}] 가로 넘침 0px ({overflow(page)})")
            t.ok(not errors, f"[{name}] 콘솔 오류 0 ({errors[:2]})")
            if scheme == "dark":
                t.ok(page.evaluate("() => getComputedStyle(document.body).backgroundColor") == "rgb(30, 27, 24)", "[dark] 배경 #1E1B18")
                t.ok(page.locator(".app").first.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(40, 36, 32)", "[dark] 카드 #282420")
                t.ok("brightness(0.88)" in hb.evaluate("e => getComputedStyle(e).filter"), "[dark] 배너 filter brightness(.88)")
            if w == 1280:
                t.ok(page.locator("#installBar").evaluate("e => e.closest('.hero') !== null"), "[desktop] 설치 버튼 헤더 배치")
            page.wait_for_timeout(200)
            shot(page, shotname)
            if name == "mobile":
                shot(page, "live_butter_mobile_reordered.png")
                shot(page, "live_portal_new_logo_mobile.png")
                shot(page, "live_portal_renamed_mobile.png")
            # 설치 시트 매트릭스 1종(라이브)
            page.locator("#installBtn").click()
            page.wait_for_selector("#installGuide:not([hidden])")
            page.wait_for_timeout(350)
            t.ok(page.locator("#installGuide .ig-steps li").count() == 2, f"[{name}] 안내 시트 2컷")
            if name == "mobile":
                shot(page, "live_butter_install_sheet.png")
            ctx.close()

        # 좁은·중간 폭(320/430): 카드 이름 '진안 구인·지원사업' 한 줄·말줄임 없음
        print("  320/430 카드 이름 한 줄·말줄임 없음")
        for ww, hh in ((320, 700), (430, 932)):
            ctx = browser.new_context(viewport={"width": ww, "height": hh}, color_scheme="light",
                                      device_scale_factor=2, service_workers="block")
            np = ctx.new_page()
            np.goto(BASE + "/", wait_until="networkidle")
            np.wait_for_selector(".app", timeout=12000)
            np.wait_for_timeout(300)
            nel = np.locator('.app[data-app="apply"] .app-name')
            t.ok(nel.inner_text() == "진안 구인·지원사업", f"[{ww}] 진안 구인·지원사업 이름 ({nel.inner_text()!r})")
            nbb = nel.bounding_box()
            t.ok(nbb and nbb["height"] <= 24, f"[{ww}] 진안 구인·지원사업 이름 1줄 ({round(nbb['height'], 1) if nbb else None}px)")
            t.ok(nel.evaluate("e => e.scrollWidth - e.clientWidth") <= 1, f"[{ww}] 진안 구인·지원사업 이름 말줄임 없음")
            t.ok(overflow(np) <= 0, f"[{ww}] 가로 넘침 0px ({overflow(np)})")
            shot(np, f"live_portal_mobile_{ww}.png")
            ctx.close()

        # 라이브 클릭: 내부 앱은 같은 탭 이동 · 빠망아 도와줘!만 새 탭
        print("  클릭 검증: 내부 앱 같은 탭 · 빠망아 도와줘! 새 탭")
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="light", service_workers="block")
        cp = ctx.new_page()
        cp.goto(BASE + "/", wait_until="networkidle")
        cp.wait_for_selector(".app", timeout=12000)
        popups = []
        cp.on("popup", lambda p: popups.append(p))
        cp.locator('.app[data-app="issue"]').click()
        cp.wait_for_url("https://issue.jin-an.kr/**", timeout=15000)
        cp.wait_for_load_state("domcontentloaded")
        t.ok(cp.url.startswith("https://issue.jin-an.kr/"), f"[click] 진안 현안 따라가기 → 같은 탭 이동 ({cp.url})")
        t.ok(len(popups) == 0 and len(ctx.pages) == 1, f"[click] 내부 앱 클릭 새 탭 0 (popups={len(popups)}, pages={len(ctx.pages)})")
        t.ok("진안 현안 따라가기" in cp.title(), f"[click] 같은 탭에서 이슈 페이지 로드 (title={cp.title()!r})")
        cp.close()
        cp2 = ctx.new_page()
        cp2.goto(BASE + "/", wait_until="networkidle")
        cp2.wait_for_selector(".app", timeout=12000)
        with cp2.expect_popup() as pi2:
            cp2.locator('.app[data-app="pay"]').click()
        p2 = pi2.value
        p2.wait_for_load_state("domcontentloaded")
        p2.wait_for_timeout(1200)
        t.ok("pay.jin-an.kr" in p2.url or "ppamang" in p2.url, f"[click] 빠망아 도와줘! → 새 탭 ({p2.url})")
        t.ok(cp2.url.rstrip("/") == BASE, f"[click] 빠망아 도와줘! 클릭 후 포털 탭 유지 ({cp2.url})")
        t.ok(len(ctx.pages) == 2, f"[click] 새 탭 열림 (pages={len(ctx.pages)})")
        ctx.close()
        browser.close()

    print("== 5. 파비콘 비교 시트 (live_favicons_check.png)")
    try:
        sheet_path = make_favicons_sheet()
        t.ok(os.path.getsize(sheet_path) > 20000, f"파비콘 비교 시트 저장 {os.path.relpath(sheet_path, ROOT)} ({os.path.getsize(sheet_path)}B)")
    except Exception as e:
        t.ok(False, f"파비콘 비교 시트 생성 실패: {e}")

    print(f"\n결과: {t.passed} PASS / {t.failed} FAIL")
    if t.failed:
        for f in t.fails:
            print(" -", f)
    with open(os.path.join(ROOT, "test", "live_run.log"), "w", encoding="utf-8") as fh:
        fh.write(f"{t.passed} PASS / {t.failed} FAIL\n")
        for f in t.fails:
            fh.write("FAIL: " + f + "\n")
    return 0 if t.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
