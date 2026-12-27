#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""진안군 생활 포털 PWA 아이콘 5종 + OG 이미지를 Pillow로 직접 렌더링 (외부 이미지 API 사용 안 함).

디자인: 다크(#1C232D → #0F141B) 바탕 위에 5개 앱을 뜻하는 주사위 5눈(네 귀퉁이 + 가운데)
타일 — 가운데 타일만 포인트 코랄(#FF8A5C).
OG 이미지(og-image.png)는 버터 크림 클레이 리뉴얼부터 scripts/make_clay_assets.py 가 만든다.
"""
import os

from PIL import Image, ImageDraw, ImageFont

BG_TOP = (28, 35, 45)    # #1C232D
BG_BOT = (15, 20, 27)    # #0F141B
TILE = (247, 248, 250)   # #F7F8FA
DOT = (255, 138, 92)     # #FF8A5C

# 앱 5개의 포인트 컬러 (apps.json 과 같은 값)
APP_LIGHT = "#F7F8FA"
APP_COLORS = [
    ("#B45309", "#FBF1E1"),  # 진안 버스
    ("#15803D", "#E6F5EB"),  # 빠망아 도와줘!
    ("#E0491B", "#FFF0E9"),  # 진안 달력
    ("#2563EB", "#ECF3FF"),  # 진안 구인·지원사업
    ("#4F46E5", "#EEF0FE"),  # 진안 현안 따라가기
]
INK = (25, 31, 40)       # #191F28
MUTED = (107, 118, 132)  # #6B7684
FONT_KR = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def render(size, maskable=False, apple=False):
    S = size * 4
    k = 0.76 if maskable else (0.84 if apple else 0.88)
    radius = 0 if (maskable or apple) else int(S * 0.225)

    grad = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / (S - 1)
        c = tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        gd.line([(0, y), (S, y)], fill=c + (255,))

    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, S - 1, S - 1], radius=radius, fill=255)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)

    def P(v):  # v ∈ [-1, 1] (1024 기준 정규화) → S 좌표
        return S / 2 + v * (S / 2) * k

    half = 0.234
    centers = [(-0.517, -0.517), (0.517, -0.517), (-0.517, 0.517), (0.517, 0.517), (0, 0)]
    for i, (cx, cy) in enumerate(centers):
        x0, y0 = P(cx - half), P(cy - half)
        x1, y1 = P(cx + half), P(cy + half)
        r = (x1 - x0) * 0.30
        col = DOT if i == 4 else TILE
        d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=col)

    return img.resize((size, size), Image.LANCZOS)


def render_og(W=1200, H=630):
    """OG 이미지 1200×630 — 화이트 미니멀(#F7F8FA) + 앱 5개 색 타일."""
    img = Image.new("RGB", (W, H), (247, 248, 250))
    d = ImageDraw.Draw(img)

    def font(sz):
        return ImageFont.truetype(FONT_KR, sz)

    def bold_text(xy, s, sz, fill, stroke=2, anchor="la"):
        f = font(sz)
        d.text(xy, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=fill, anchor=anchor)

    # 왼쪽 위 로고 타일 (다크 라운드 + 5눈)
    lx, ly, ls = 88, 78, 92
    d.rounded_rectangle([lx, ly, lx + ls, ly + ls], radius=int(ls * 0.28), fill=BG_BOT)
    inner = ls * 0.62
    ox = lx + (ls - inner) / 2
    oy = ly + (ls - inner) / 2
    t = inner * 0.29
    pos = [
        (ox, oy), (ox + inner - t, oy),
        (ox, oy + inner - t), (ox + inner - t, oy + inner - t),
        (ox + inner / 2 - t / 2, oy + inner / 2 - t / 2),
    ]
    for i, (x, y) in enumerate(pos):
        d.rounded_rectangle([x, y, x + t, y + t], radius=t * 0.3, fill=DOT if i == 4 else TILE)

    def fit(s, maxw, start):
        sz = start
        while sz > 14:
            f = font(sz)
            if d.textbbox((0, 0), s, font=f)[2] <= maxw:
                return f
            sz -= 1
        return font(sz)

    # 제목·부제
    maxw = 660
    bold_text((84, 212), "진안군 생활 포털", 78, INK, stroke=2)
    d.text((88, 330), "진안 생활에 필요한 것들을 한곳에 모았어요", font=fit("진안 생활에 필요한 것들을 한곳에 모았어요", maxw, 32), fill=MUTED)
    d.text((88, 388), "진안 버스 · 빠망아 도와줘! · 진안 달력 · 진안 구인·지원사업 · 진안 현안 따라가기",
           font=fit("진안 버스 · 빠망아 도와줘! · 진안 달력 · 진안 구인·지원사업 · 진안 현안 따라가기", maxw, 27), fill=INK)
    d.line([(88, 500), (640, 500)], fill=(213, 218, 225), width=2)
    bold_text((88, 524), "jin-an.kr", 34, INK, stroke=1)

    # 오른쪽: 화이트 카드에 앱 5개 색 타일 (2×2 + 가운데, 서로 겹치지 않게)
    cx0, cy0, cw, ch = 790, 96, 326, 438
    d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=36, fill=(255, 255, 255),
                        outline=(233, 236, 240), width=2)
    ts, gap = 80, 116
    inner_w = ts * 2 + gap
    gx = (cw - inner_w) / 2
    gy = (ch - inner_w) / 2
    tiles = [
        (cx0 + gx, cy0 + gy), (cx0 + cw - gx - ts, cy0 + gy),
        (cx0 + gx, cy0 + ch - gy - ts), (cx0 + cw - gx - ts, cy0 + ch - gy - ts),
        (cx0 + cw / 2 - ts / 2, cy0 + ch / 2 - ts / 2),
    ]
    for i, (x, y) in enumerate(tiles):
        col, tint = _hex(APP_COLORS[i][0]), _hex(APP_COLORS[i][1])
        d.rounded_rectangle([x, y, x + ts, y + ts], radius=24, fill=tint)
        r = ts * 0.27
        mx, my = x + ts / 2, y + ts / 2
        d.rounded_rectangle([mx - r, my - r, mx + r, my + r], radius=r * 0.42, fill=col)

    return img


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    render(192).save(os.path.join(root, "icon-192.png"))
    render(512).save(os.path.join(root, "icon-512.png"))
    render(512, maskable=True).save(os.path.join(root, "icon-maskable-512.png"))
    render(180, apple=True).convert("RGB").save(os.path.join(root, "apple-touch-icon.png"))
    render(32).save(os.path.join(root, "favicon-32.png"))
    print("icons done (og-image.png 는 scripts/make_clay_assets.py)")
