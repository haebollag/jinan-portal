#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「버터 크림 클레이」 리뉴얼 에셋 생성 (Python Pillow, 외부 API 없음).

입력: attachments/2026-12-26/photo-b5fe01386cb04a92bfa1a3ea94f16767.jpg (2048×410, 5:1)
출력:
  assets/hero-jinan-clay.webp      2048×410 (원본 해상도 유지, WebP q=88)
  assets/icon-{bus,pay,calendar,apply,issue}.webp  256×256 정사각 크롭 아이콘
  og-image.png                     1200×630 OG 이미지 (버터 크림 + 파노라마 + 타이틀)
  preview/crop_check.png           5개 아이콘 나란히 비교 이미지
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(ROOT)
SRC = os.path.join(WS, "attachments", "2026-12-26", "photo-b5fe01386cb04a92bfa1a3ea94f16767.jpg")
ASSETS = os.path.join(ROOT, "assets")
PREVIEW = os.path.join(ROOT, "preview")
FONT_KR = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

# 파노라마 상단 배경에서 실제 픽셀 샘플링한 버터 크림 (#F6F2E6)
BUTTER = (246, 242, 230)
INK = (46, 41, 35)        # #2E2923
MUTED = (117, 108, 96)    # #756C60

# (id, 정사각 한 변, 좌상단 x, 좌상단 y) — 원본 2048×410 안에서 잘리지 않도록 배치
CROPS = [
    ("bus",      340,   33,  66),
    ("pay",      292,  477, 100),
    ("calendar", 400,  824,   5),
    ("apply",    328, 1283,  72),
    ("issue",    318, 1697,  88),
]

# 파노라마 5개 오브젝트 위 라벨 (crop_check 용)
LABELS = {
    "bus": "진안 버스",
    "pay": "빠망아 도와줘!",
    "calendar": "진안 달력",
    "apply": "진안 구인·지원사업",
    "issue": "진안 현안 따라가기",
}


def hexs(rgb):
    return "#%02X%02X%02X" % rgb


def make_hero(src):
    w, h = src.size
    out = os.path.join(ASSETS, "hero-jinan-clay.webp")
    src.save(out, "WEBP", quality=88, method=6)
    return out, (w, h)


def make_icons(src):
    out = []
    for aid, side, x0, y0 in CROPS:
        assert x0 >= 0 and y0 >= 0 and x0 + side <= src.width and y0 + side <= src.height, (aid, x0, y0, side)
        crop = src.crop((x0, y0, x0 + side, y0 + side)).resize((256, 256), Image.LANCZOS)
        p = os.path.join(ASSETS, f"icon-{aid}.webp")
        crop.save(p, "WEBP", quality=90, method=6)
        out.append((aid, side, x0, y0, p, crop))
    return out


def rounded(img, radius):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.size[0] - 1, img.size[1] - 1], radius=radius, fill=255)
    rgba = img.convert("RGBA")
    rgba.putalpha(mask)
    return rgba


def make_crop_check(icons):
    """5개 크롭 아이콘을 큰 타일(256) + 실제 카드 크기(56)로 나란히 비교."""
    from PIL import ImageFilter
    W = 20 + 5 * 256 + 4 * 18 + 20
    H = 20 + 40 + 256 + 22 + 60 + 26
    base = Image.new("RGB", (W, H), BUTTER).convert("RGBA")
    # 부드러운 웜 더블 섀도우 (타일 뒤)
    for i in range(5):
        x = 20 + i * (256 + 18)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x, 72, x + 255, 72 + 255], radius=36, fill=(72, 60, 42, 42))
        base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(10)))
    sheet = base.convert("RGB")
    d = ImageDraw.Draw(sheet)
    f_small = ImageFont.truetype(FONT_KR, 20)
    f_big = ImageFont.truetype(FONT_KR, 26)
    for i, (aid, side, x0, y0, p, crop) in enumerate(icons):
        x = 20 + i * (256 + 18)
        d.text((x + 2, 18), f"{aid}  x{x0} y{y0} s{side}", font=f_small, fill=MUTED)
        # 큰 타일 (CSS border-radius 26px @ 96px → 256에서 약 70px)
        tile = rounded(crop, 64)
        sheet.paste(tile, (x, 60), tile)
        # 실제 카드 크기 56px + 라벨
        small = rounded(crop.resize((56, 56), Image.LANCZOS), 16)
        sheet.paste(small, (x + 4, 60 + 256 + 20), small)
        d.text((x + 70, 60 + 256 + 20 + 13), f"{LABELS[aid]}", font=f_big, fill=INK)
    out = os.path.join(PREVIEW, "crop_check.png")
    sheet.save(out, "PNG", optimize=True)
    return out


def fit_font(draw, text, maxw, start, path=FONT_KR, stroke=0):
    sz = start
    while sz > 12:
        f = ImageFont.truetype(path, sz)
        bb = draw.textbbox((0, 0), text, font=f, stroke_width=stroke)
        if bb[2] - bb[0] <= maxw:
            return f
        sz -= 1
    return ImageFont.truetype(path, sz)


def make_og(src, W=1200, H=630):
    """버터 크림 배경 + 5:1 클레이 파노라마 + '진안군 생활 포털' 타이틀."""
    img = Image.new("RGB", (W, H), BUTTER)
    d = ImageDraw.Draw(img)

    # 파노라마 카드: 좌우 60 여백 → 1080×216, 상단 y=64, 라운드 28
    pw, ph = 1080, 216
    px, py = (W - pw) // 2, 70
    pano = src.resize((pw, ph), Image.LANCZOS)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([px, py + 10, px + pw, py + ph + 10], radius=30, fill=(72, 60, 42, 46))
    from PIL import ImageFilter
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    img.paste(Image.alpha_composite(img.convert("RGBA"), sh).convert("RGB"), (0, 0))
    ptile = rounded(pano, 30)
    img.paste(ptile, (px, py), ptile)
    # 카드 상단 하이라이트 선
    d.line([(px + 30, py + 1), (px + pw - 30, py + 1)], fill=(255, 255, 255), width=2)

    # 타이틀 「진안군 생활 포털」
    title = "진안군 생활 포털"
    ft = fit_font(d, title, 820, 86, stroke=3)
    tw = d.textbbox((0, 0), title, font=ft, stroke_width=3)
    tx = (W - (tw[2] - tw[0])) // 2
    d.text((tx, 328), title, font=ft, fill=INK, stroke_width=3, stroke_fill=INK)

    sub = "진안 생활 도구를 한곳에 모았어요"
    fs = fit_font(d, sub, 760, 36)
    sw = d.textbbox((0, 0), sub, font=fs)
    d.text(((W - (sw[2] - sw[0])) // 2, 446), sub, font=fs, fill=MUTED)

    # 5개 칩
    chips = ["진안 버스", "빠망아 도와줘!", "진안 달력", "진안 구인·지원사업", "진안 현안 따라가기"]
    fc = ImageFont.truetype(FONT_KR, 24)
    pad_x, gap, ch_h = 20, 12, 46
    widths = []
    for c in chips:
        bb = d.textbbox((0, 0), c, font=fc)
        widths.append(bb[2] - bb[0] + pad_x * 2)
    total = sum(widths) + gap * (len(chips) - 1)
    x = (W - total) // 2
    cy = 512
    for c, cw in zip(chips, widths):
        d.rounded_rectangle([x, cy, x + cw, cy + ch_h], radius=ch_h // 2, fill=(255, 253, 248),
                            outline=(232, 224, 208), width=2)
        bb = d.textbbox((0, 0), c, font=fc)
        d.text((x + (cw - (bb[2] - bb[0])) // 2, cy + (ch_h - (bb[3] - bb[1])) // 2 - bb[1]), c, font=fc, fill=INK)
        x += cw + gap

    out = os.path.join(ROOT, "og-image.png")
    img.save(out, "PNG", optimize=True)
    return out


def main():
    os.makedirs(ASSETS, exist_ok=True)
    os.makedirs(PREVIEW, exist_ok=True)
    src = Image.open(SRC).convert("RGB")
    assert src.size == (2048, 410), src.size
    hero_path, dims = make_hero(src)
    icons = make_icons(src)
    crop_check = make_crop_check(icons)
    og = make_og(src)
    print("hero:", hero_path, dims, os.path.getsize(hero_path), "B")
    for aid, side, x0, y0, p, _ in icons:
        print(f"icon-{aid}: crop x={x0} y={y0} side={side} → {p} {os.path.getsize(p)}B")
    print("crop_check:", crop_check)
    print("og:", og, os.path.getsize(og), "B")
    print("sampled butter cream:", hexs(BUTTER))


if __name__ == "__main__":
    main()
