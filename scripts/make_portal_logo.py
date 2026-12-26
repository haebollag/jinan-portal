#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""진안군 생활 포털(jin-an.kr) — 포털 로고·PWA 아이콘 생성 (Python Pillow, 외부 API 없음).

입력: attachments/2026-12-26/photo-ff73d87b5ebc43838bbaf4dfa4ac5e62.jpg (1408×704, 2:1)
  · 왼쪽 절반  = 해볼락 업무포털 (테라코타+크림 종이 정리함)  → work.haebollag.com 로고·아이콘
  · 오른쪽 절반 = 진안군 생활 포털 (마이산 쌍봉 + 마을집 + 오솔길) → jin-an.kr 로고·아이콘, work 진안 포털 카드

이 스크립트(jin-an.kr 저장소)는 오른쪽 절반을 뽑아:
  assets/logo-portal.webp        256×256 WebP q90 — 상단 헤더 로고 (라운드 쿠션 타일 CSS)
  icon-192.png / icon-512.png    라운드(RGBA, 반지름 22.5%) PWA 'any' 아이콘
  icon-maskable-512.png          버터 크림(#F6F2E6) 배경 + 내용 76% (사방 12% 세이프 존)
  apple-touch-icon.png           180×180 불투명 풀블리드
  favicon-32.png                 32×32 라운드
  favicon-16.png                 16×16 라운드 (탭 파비콘)
  favicon.ico                    16/32/48 멀티사이즈 ICO (루트 기본 파비콘)
  preview/portal_logos_crop_check.png  두 아이콘 크롭 비교 시트 (왼쪽=업무포털 · 오른쪽=진안 포털)
를 만든다.

워터마크: 오른쪽 절반 오른쪽 아래의 제미나이 별(원본 x 1264~1308 · y 561~608)을
같은 y 줄 왼쪽의 깨끗한 종이 텍스처(110px 왼쪽)로 페더 블렌드해 지우고, 크롭 전
잔여 픽셀(주변 고리 중앙값 대비 편차 > 7)이 0인지 확인한다.
배경은 2차 곡면으로 평탄화해 테마 크림(#F6F2E6)에 맞춘다(마스커블 여백과 이음새 없음).
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(ROOT)
SRC = os.path.join(WS, "attachments", "2026-12-26", "photo-ff73d87b5ebc43838bbaf4dfa4ac5e62.jpg")
ASSETS = os.path.join(ROOT, "assets")
PREVIEW = os.path.join(ROOT, "preview")
FONT_KR = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

BUTTER = (246, 242, 230)       # #F6F2E6 — 진안 포털 테마 버터 크림
WORK_CREAM = (246, 239, 226)   # #f6efe2 — 해볼락 업무 포털 배경
INK = (46, 41, 35)
MUTED = (117, 108, 96)

# 정사각 크롭 (원본 1408×704 좌표) — 오브젝트 무게중심에 맞춘 500×500
PORTAL_CROP = (808, 111, 1308, 611)   # 오른쪽 절반: 마이산 쌍봉 + 마을집
WORK_CROP = (103, 110, 603, 610)      # 왼쪽 절반: 종이 정리함 (비교 시트 전용)

# 제미나이 별 워터마크 (원본 좌표)
WM_CORE = (1264, 561, 1308, 608)      # 별 본체 (편차 > 7 이 625픽셀)
WM_BOX = (1252, 551, 1322, 619)       # 지울 영역 (본체 + 12px 여유), 페더 10px
WM_DX = -110                          # 같은 y 줄 왼쪽 깨끗한 종이 텍스처에서 복제
WM_FEATHER = 10

SIZE = 256


def ring_median(a, box, pad=12):
    x0, y0, x1, y1 = box
    ring = a[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    m = np.ones(ring.shape[:2], bool)
    m[pad:pad + (y1 - y0), pad:pad + (x1 - x0)] = False
    return np.median(ring[m], axis=0)


def residual(a, box=WM_CORE, thr=7):
    """주변 고리 중앙값 대비 편차 > thr 인 픽셀 수 (워터마크 잔여)."""
    med = ring_median(a, box)
    sub = a[box[1]:box[3], box[0]:box[2]]
    dev = np.abs(sub - med).max(axis=2)
    return int((dev > thr).sum()), float(dev.max())


def clean_watermark(arr):
    """제미나이 별을 같은 y 줄 왼쪽 종이 텍스처로 페더 블렌드해 지운다 (in-place)."""
    x0, y0, x1, y1 = WM_BOX
    w, h = x1 - x0, y1 - y0
    sx = x0 + WM_DX
    patch = arr[y0:y1, sx:sx + w].copy()
    target = arr[y0:y1, x0:x1].copy()
    # 주변 고리와 패치 밝기 맞춤
    patch += ring_median(arr, WM_BOX, 10) - np.median(patch.reshape(-1, 3), axis=0)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    dist = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy])
    alpha = np.clip(dist / WM_FEATHER, 0, 1)[..., None]
    arr[y0:y1, x0:x1] = np.clip(patch * alpha + target * (1 - alpha), 0, 255)
    return arr


def flatten_bg(sub, target):
    """배경을 2차 곡면으로 평탄화해 target 크림색으로 맞춘다 (또렷한 오브젝트 색은 유지)."""
    H, W, _ = sub.shape
    cs = 24
    corners = np.concatenate([
        sub[:cs, :cs].reshape(-1, 3), sub[:cs, -cs:].reshape(-1, 3),
        sub[-cs:, :cs].reshape(-1, 3), sub[-cs:, -cs:].reshape(-1, 3)])
    B = np.median(corners, axis=0)
    yy, xx = np.mgrid[0:H, 0:W]
    xn = (xx - W / 2) / (W / 2)
    yn = (yy - H / 2) / (H / 2)
    F = np.stack([np.ones_like(xn), xn, yn, xn * xn, xn * yn, yn * yn], axis=-1).reshape(-1, 6)
    P = sub.reshape(-1, 3)
    mask = np.abs(P - B).max(axis=1) < 14          # 첫 배경 후보: 모서리 기준
    for _ in range(5):
        coef, *_ = np.linalg.lstsq(F[mask], P[mask], rcond=None)
        surf = F @ coef
        mask = np.abs(P - surf).max(axis=1) < 5    # 다시: 곡면과 5 이내 픽셀만 배경
    S = surf.reshape(H, W, 3)
    out = np.clip(sub + (np.asarray(target, float) - S), 0, 255)
    return out.round().astype("uint8")


def make_master(arr, box, target):
    """크롭 → 배경 평탄화 → 512×512 마스터."""
    sub = arr[box[1]:box[3], box[0]:box[2]].astype(float).copy()
    flat = flatten_bg(sub, target)
    return Image.fromarray(flat).resize((512, 512), Image.LANCZOS)


def rounded_rgba(master, size, radius_ratio=0.225):
    """라운드 모서리(투명) RGBA 아이콘 — 안티에일리어싱용 4× 마스크."""
    im = master.resize((size, size), Image.LANCZOS).convert("RGBA")
    S = size * 4
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * radius_ratio), fill=255)
    im.putalpha(mask.resize((size, size), Image.LANCZOS))
    return im


def maskable(master, size, target, margin=0.12):
    """maskable 아이콘 — target 크림 배경에 내용을 (1 - 2×margin) 로 줄여 가운데 배치."""
    canvas = Image.new("RGB", (size, size), target)
    side = int(round(size * (1 - 2 * margin)))
    off = (size - side) // 2
    canvas.paste(master.resize((side, side), Image.LANCZOS), (off, off))
    return canvas


def make_icons(master, target):
    rounded_rgba(master, 512).save(os.path.join(ROOT, "icon-512.png"))
    rounded_rgba(master, 192).save(os.path.join(ROOT, "icon-192.png"))
    maskable(master, 512, target).save(os.path.join(ROOT, "icon-maskable-512.png"))
    master.resize((180, 180), Image.LANCZOS).convert("RGB").save(os.path.join(ROOT, "apple-touch-icon.png"))
    rounded_rgba(master, 32).save(os.path.join(ROOT, "favicon-32.png"))
    rounded_rgba(master, 16).save(os.path.join(ROOT, "favicon-16.png"))
    rounded_rgba(master, 48).save(os.path.join(ROOT, "favicon.ico"), format="ICO",
                                  sizes=[(16, 16), (32, 32), (48, 48)])


def make_sheet(portal_master, work_master, wm_before, wm_after):
    """두 아이콘 크롭 비교 시트 (preview/portal_logos_crop_check.png)."""
    W, H = 1040, 560
    sheet = Image.new("RGB", (W, H), BUTTER)
    d = ImageDraw.Draw(sheet)
    f_title = ImageFont.truetype(FONT_KR, 22)
    f_sub = ImageFont.truetype(FONT_KR, 15)
    f_small = ImageFont.truetype(FONT_KR, 13)
    f_head = ImageFont.truetype(FONT_KR, 17)

    d.text((28, 16), "포털 로고·앱 아이콘 크롭 비교 — 2:1 원본(1408×704)을 반으로 정확히 잘라 256×256",
           font=f_title, fill=INK, stroke_width=1, stroke_fill=INK)

    tiles = [
        (40, work_master, "해볼락 업무포털",
         "work.haebollag.com · 왼쪽 절반(종이 정리함)",
         "crop x=103 y=110 · side 500 · 배경 #F6EFE2"),
        (340, portal_master, "진안군 생활 포털",
         "jin-an.kr · 오른쪽 절반(마이산 마을집)",
         "crop x=808 y=111 · side 500 · 배경 #F6F2E6"),
    ]
    # 타일 뒤 부드러운 그림자
    for i, (x, master, *_rest) in enumerate(tiles):
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x + 2, 72, x + 2 + 255, 72 + 255], radius=56, fill=(72, 60, 42, 46))
        sheet = Image.alpha_composite(sheet.convert("RGBA"), sh).convert("RGB")
    d = ImageDraw.Draw(sheet)
    for x, master, title, line2, line3 in tiles:
        tile = rounded_rgba(master, 256, radius_ratio=0.225)
        sheet.paste(tile, (x, 70), tile)
        d.text((x + 2, 338), title, font=f_head, fill=INK, stroke_width=1, stroke_fill=INK)
        d.text((x + 2, 363), line2, font=f_sub, fill=INK)
        d.text((x + 2, 386), line3, font=f_small, fill=MUTED)

    # 헤더에서 보이는 실제 크기 미리보기 (라운드 쿠션 타일 44·46px + 제목)
    d.text((160, 426), "헤더 미리보기", font=f_small, fill=MUTED)
    previews = [
        (40, work_master, 46, 15, "해볼락 업무 포털", "헤더 로고 46px · radius 15px"),
        (340, portal_master, 44, 15, "진안군 생활 포털", "헤더 로고 44px · radius 15px"),
    ]
    for x, master, px, rad, label, note in previews:
        t = rounded_rgba(master, px, radius_ratio=rad / px)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x + 1, 458, x + px, 458 + px], radius=rad, fill=(72, 60, 42, 50))
        sheet = Image.alpha_composite(sheet.convert("RGBA"), sh).convert("RGB")
        sheet.paste(t, (x, 450), t)
        d = ImageDraw.Draw(sheet)
        d.text((x + px + 12, 462), label, font=f_head, fill=INK, stroke_width=1, stroke_fill=INK)
        d.text((x + px + 12, 486), note, font=f_small, fill=MUTED)

    # 워터마크 클린업 전/후 (원본 해상도 2배)
    wx = 680
    d.text((wx, 76), "제미나이 별 워터마크 클린업 (오른쪽 아래, 원본 ×2)", font=f_small, fill=MUTED)
    before = Image.fromarray(wm_before).resize((140, 136), Image.LANCZOS)
    after = Image.fromarray(wm_after).resize((140, 136), Image.LANCZOS)
    sheet.paste(before, (wx, 100))
    sheet.paste(after, (wx + 160, 100))
    d.rectangle([wx - 1, 99, wx + 140, 236], outline=(185, 173, 153))
    d.rectangle([wx + 159, 99, wx + 300, 236], outline=(185, 173, 153))
    d.text((wx + 20, 242), "원본 (별)", font=f_small, fill=INK)
    d.text((wx + 178, 242), "클린업 후", font=f_small, fill=INK)
    d.text((wx, 276), "잔여 픽셀 0 (편차 > 7: 625 → 0)", font=f_sub, fill=INK)
    d.text((wx, 302), "같은 y 줄 왼쪽 110px 종이 텍스처로", font=f_small, fill=MUTED)
    d.text((wx, 320), "페더 10px 블렌드 (별 자리 그대로 복원)", font=f_small, fill=MUTED)

    out = os.path.join(PREVIEW, "portal_logos_crop_check.png")
    sheet.save(out, "PNG", optimize=True)
    return out


def main():
    os.makedirs(ASSETS, exist_ok=True)
    os.makedirs(PREVIEW, exist_ok=True)
    src = Image.open(SRC).convert("RGB")
    assert src.size == (1408, 704), src.size
    arr = np.asarray(src).astype(float).copy()

    # 워터마크: 원본(전) 기록 → 클린업 → 잔여 확인
    wm_before = arr[WM_BOX[1]:WM_BOX[3], WM_BOX[0]:WM_BOX[2]].round().astype("uint8").copy()
    before_n, before_max = residual(arr)
    clean_watermark(arr)
    after_n, after_max = residual(arr)
    wm_after = arr[WM_BOX[1]:WM_BOX[3], WM_BOX[0]:WM_BOX[2]].round().astype("uint8").copy()
    print(f"watermark residual: before {before_n} px (max dev {before_max:.1f}) → after {after_n} px (max dev {after_max:.1f})")
    assert after_n == 0, f"워터마크 잔여 픽셀 {after_n}"

    portal = make_master(arr, PORTAL_CROP, BUTTER)
    work = make_master(arr, WORK_CROP, WORK_CREAM)

    lp = os.path.join(ASSETS, "logo-portal.webp")
    portal.resize((SIZE, SIZE), Image.LANCZOS).save(lp, "WEBP", quality=90, method=6)
    make_icons(portal, BUTTER)
    sheet = make_sheet(portal, work, wm_before, wm_after)

    # maskable 세이프 존: 내용(비크림) 픽셀의 최대 반지름 < 0.40 × 512
    m = np.asarray(Image.open(os.path.join(ROOT, "icon-maskable-512.png")).convert("RGB")).astype(int)
    yy, xx = np.mgrid[0:512, 0:512]
    dev = np.abs(m - np.array(BUTTER)).max(axis=2)
    rr = np.sqrt((xx - 255.5) ** 2 + (yy - 255.5) ** 2)
    print(f"maskable safe zone: solid(max dev>40) radius {rr[dev > 40].max():.1f}px · "
          f"soft(>22) {rr[dev > 22].max():.1f}px of 512 (safe 204.8) · bg margin 12%")
    # 크롭 가장자리 배경 평탄도
    p256 = np.asarray(portal.resize((256, 256), Image.LANCZOS)).astype(int)
    edge = np.concatenate([p256[:4].reshape(-1, 3), p256[-4:].reshape(-1, 3),
                           p256[:, :4].reshape(-1, 3), p256[:, -4:].reshape(-1, 3)])
    print("edge median", np.median(edge, axis=0).round(1), "target", BUTTER)
    print("made", os.path.relpath(lp, ROOT), os.path.getsize(lp), "B ·", portal.size, "master")
    print("made icons: icon-192.png, icon-512.png, icon-maskable-512.png, apple-touch-icon.png, favicon-32.png, favicon-16.png, favicon.ico")
    print("made sheet:", os.path.relpath(sheet, ROOT))


if __name__ == "__main__":
    main()
