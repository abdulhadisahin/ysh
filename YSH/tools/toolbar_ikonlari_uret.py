"""Araç çubuğu ikonlarını üretir: dokuz ikon aynı ölçüde, aynı hizada, okunur etiketle.

Plakalar (lacivert zemin, altın çerçeve, simge) mevcut onaylı ana dosyalardan alınır;
etiket hapları yeniden çizilir. Çıktı: ``resources/icons/toolbar/``.
Çalıştırma:  python tools/toolbar_ikonlari_uret.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "resources" / "icons"
OUT = ICONS / "toolbar"

# (kaynak, plakanın üst satırı, plakanın alt satırı, çıktı adı, etiket)
SOURCES = (
    ("actions/btn_yeni.png", 72, 375, "btn_yeni", "Yeni"),
    ("actions/btn_ac.png", 61, 373, "btn_ac", "Aç"),
    ("actions/btn_kaydet.png", 55, 365, "btn_kaydet", "Kaydet"),
    ("actions/btn_farkli_kaydet.png", 58, 366, "btn_farkli_kaydet", "Farklı Kaydet"),
    ("actions/btn_sil.png", 64, 379, "btn_sil", "Sil"),
    ("library/boru_malzemeleri.png", 63, 505, "btn_malzemeler", "Malzemeler"),
    ("library/akiskanlar.png", 64, 504, "btn_akiskanlar", "Akışkanlar"),
    ("library/muhendislik_sabitleri.png", 64, 504, "btn_sabitler", "Sabitler"),
    ("library/standartlar.png", 63, 505, "btn_standartlar", "Standartlar"),
)

PLATE_W, PLATE_H = 360, 338
PILL_W, PILL_H = 452, 92
PAD, GAP = 6, 2
CANVAS_W = PILL_W + 2 * PAD
CANVAS_H = PAD + PLATE_H + GAP + PILL_H + PAD
NAVY_TOP, NAVY_BOTTOM = (6, 46, 88), (0, 22, 46)
GOLD_TOP, GOLD_BOTTOM = (255, 216, 72), (186, 108, 0)
FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
)
SS = 4  # çizim için aşırı örnekleme


def _plate(path: Path, top: int, bottom: int, name: str) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    bbox = image.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    plate = image.crop((bbox[0], top, bbox[2], bottom + 1))
    plate = plate.crop(plate.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
    if name == "btn_malzemeler":
        plate = _soften_right_edge(plate)
    return plate.resize((PLATE_W, PLATE_H), Image.LANCZOS)


def _soften_right_edge(plate: Image.Image) -> Image.Image:
    """Borular çerçeveye çarpıyor; son ~%7'lik şeritte zemine doğru eriterek bırak."""
    data = np.array(plate).astype(float)
    height, width = data.shape[:2]
    fade = int(width * 0.075)
    border = int(width * 0.045)
    navy = np.array([0, 24, 49], dtype=float)
    for x in range(width - border - fade, width - border):
        t = (x - (width - border - fade)) / fade
        weight = t * t * (3 - 2 * t)
        column = data[:, x, :3]
        gold = (column[:, 0] > 140) & (column[:, 2] < 110)
        inside = (data[:, x, 3] > 200) & ~gold
        inside[: int(height * 0.18)] = False
        inside[int(height * 0.92):] = False
        data[inside, x, :3] = column[inside] * (1 - weight) + navy * weight
    return Image.fromarray(data.clip(0, 255).astype(np.uint8), "RGBA")


def _gradient(size: tuple[int, int], top: tuple, bottom: tuple) -> Image.Image:
    width, height = size
    ramp = np.linspace(0, 1, height)[:, None, None]
    rows = (np.array(top) * (1 - ramp) + np.array(bottom) * ramp).astype(np.uint8)
    return Image.fromarray(np.repeat(rows, width, axis=1), "RGB").convert("RGBA")


def _font(size: int) -> ImageFont.FreeTypeFont:
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    raise SystemExit("Carlito Bold / Calibri Bold bulunamadı")


def _pill(label: str, font_px: int) -> Image.Image:
    width, height = PILL_W * SS, PILL_H * SS
    border = 9 * SS
    radius = int(height * 0.40)
    pill = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius, fill=255)
    pill.paste(_gradient((width, height), GOLD_TOP, GOLD_BOTTOM), (0, 0), mask)
    inner = Image.new("L", (width, height), 0)
    ImageDraw.Draw(inner).rounded_rectangle(
        (border, border, width - 1 - border, height - 1 - border), radius - border, fill=255)
    pill.paste(_gradient((width, height), NAVY_TOP, NAVY_BOTTOM), (0, 0), inner)
    draw = ImageDraw.Draw(pill)
    font = _font(font_px * SS)
    left, _top, right, _bottom = draw.textbbox((0, 0), label, font=font)
    x = (width - (right - left)) / 2 - left
    # Ortak taban çizgisi: büyük harf yüksekliğine göre ortalanır, çengel/noktalar hizayı bozmaz.
    cap_top, cap_bottom = draw.textbbox((0, 0), "H", font=font, anchor="ls")[1::2]
    baseline = height / 2 + (cap_bottom - cap_top) / 2 - cap_bottom - 1 * SS + (-cap_bottom * 0)
    baseline = height / 2 + (-cap_top) / 2 - 1 * SS
    draw.text((x, baseline + 2 * SS), label, font=font, fill=(0, 10, 24, 150), anchor="ls")
    draw.text((x, baseline), label, font=font, fill=(247, 250, 253, 255), anchor="ls")
    return pill.resize((PILL_W, PILL_H), Image.LANCZOS)


def _fit_font_px() -> int:
    """Tüm etiketler aynı punto: en uzun etiket haplın iç genişliğinin ~%86'sını doldurur."""
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    longest = max((row[4] for row in SOURCES), key=len)
    inner = PILL_W - 2 * 9 - 2 * 20
    size = 40
    while True:
        font = _font(size + 1)
        left, _t, right, _b = probe.textbbox((0, 0), longest, font=font)
        if right - left > inner * 0.97:
            return size
        size += 1


def build() -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    font_px = _fit_font_px()
    written = []
    for source, top, bottom, name, label in SOURCES:
        canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        shadow = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        pill = _pill(label, font_px)
        plate = _plate(ICONS / source, top, bottom, name)
        pill_xy = (PAD, PAD + PLATE_H + GAP)
        shadow_alpha = Image.new("L", (CANVAS_W, CANVAS_H), 0)
        ImageDraw.Draw(shadow_alpha).rounded_rectangle(
            (pill_xy[0] + 4, pill_xy[1] + 6, pill_xy[0] + PILL_W - 4, pill_xy[1] + PILL_H), 34, fill=70)
        shadow.putalpha(shadow_alpha.filter(ImageFilter.GaussianBlur(3)))
        canvas.alpha_composite(shadow)
        canvas.alpha_composite(plate, ((CANVAS_W - PLATE_W) // 2, PAD))
        canvas.alpha_composite(pill, pill_xy)
        target = OUT / f"{name}.png"
        canvas.save(target, optimize=True)
        written.append(target)
    return written


if __name__ == "__main__":
    for path in build():
        print(path.relative_to(ROOT))
    sys.exit(0)
