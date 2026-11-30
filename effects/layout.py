"""效果 32–45 共用的畫面元件。

  python layout.py guides 圖.png   疊上安全區輔助線
"""
import math
import os
import re
import sys

from fxcore import *

ACCENT = "#56E08E"
INK = "#090909"
SAFE_TOP, SAFE_BOTTOM, MARGIN = 300, 1380, 100
CAPTION_Y = 1325


def backdrop(t=0.0, accent=ACCENT):
    """近黑底＋上下兩條柔焦光帶，t 讓光帶緩慢移動。"""
    im = new(color=INK)
    s = 6
    xx = np.arange(0, W // s + 1, dtype=np.float32) * s
    yy = (np.arange(0, H // s + 1, dtype=np.float32) * s)[:, None]
    for color, y0, amp, width, strength, phase in ((accent, 420, 120, 85, 0.5, 0.0), ("#8C9096", 1540, 90, 70, 0.28, 2.4)):
        mid = y0 + amp * np.sin(xx / 330 + phase + t * 0.5) + (xx - 540) * 0.12
        a = np.exp(-((yy - mid[None, :]) / width) ** 2) * strength * 255
        layer = Image.new("RGBA", (W // s + 1, H // s + 1), rgb(color))
        layer.putalpha(Image.fromarray(a.astype(np.uint8)))
        im.alpha_composite(layer.resize((W, H), BICUBIC))
    return im


def glass(canvas, x0, y0, x1, y1, radius=45):
    """在 canvas 上畫一張毛玻璃卡。"""
    w, h = int(x1 - x0), int(y1 - y0)
    mask = box(w, h, radius)
    shadow(canvas, mask, x0 + w / 2, y0 + h / 2, 30, 0.45, 0, 20)
    body = blur(canvas.crop((int(x0), int(y0), int(x0) + w, int(y0) + h)), 18)
    body = body.crop(((body.width - w) // 2, (body.height - h) // 2, (body.width - w) // 2 + w, (body.height - h) // 2 + h))
    body.alpha_composite(new(w, h, "#202326A8"))
    body.alpha_composite(gradient(w, h, [(0, "#FFFFFF24"), (0.45, "#FFFFFF06"), (1, "#FFFFFF10")]))
    body = mask_with(body, mask)
    body.alpha_composite(box(w, h, radius, None, "#FFFFFF5A", 2))
    put(canvas, body, x0, y0, anchor="lt")


def rich(s, size, accent=ACCENT, wght=800, color="#FFFFFF"):
    """單行文字，[方括號] 內用重點色。"""
    parts = [p for p in re.split(r"(\[[^\]]*\])", s) if p]
    f = font(size, "sans", wght)
    widths = [f.getlength(p.strip("[]")) for p in parts]
    asc, desc = f.getmetrics()
    im = new(int(sum(widths)) + 12, asc + desc + 12)
    d = ImageDraw.Draw(im)
    x = 6
    for p, w_ in zip(parts, widths):
        d.text((x, 6), p.strip("[]"), font=f, fill=rgb(accent if p.startswith("[") else color))
        x += w_
    return im.crop(im.getbbox() or (0, 0, 1, 1))


def stamp(canvas, im, x, y, p=1.0, glow_r=14):
    """放文字並加柔陰影；p 為進場進度（模糊到清楚、微放大）。"""
    q = out3(clamp(p))
    if q <= 0:
        return
    put(canvas, glow(im, "#000000", glow_r, 1.3), x, y, lerp(0.92, 1, q), q * 0.75)
    put(canvas, im, x, y, lerp(0.92, 1, q), q, soft=(1 - q) * 14)


def caption(canvas, s, p=1.0, accent=ACCENT, size=64):
    im = rich(s, size, accent)
    if im.width > 880:
        im = contain(im, 880, 200)
    stamp(canvas, im, 540, CAPTION_Y, p, 10)


def cover_title(canvas, kicker, title, p=1.0):
    """開場封面框；之後再把人物疊上去就會變成字在人後。"""
    glass(canvas, 100, 360, 980, 700)
    stamp(canvas, text(kicker, 60, wght=400, max_w=800), 540, 425, p)
    stamp(canvas, text(title, 150, wght=900, max_w=820), 540, 565, p * 1.4 - 0.4)


def section_title(canvas, ordinal, name, number, p=1.0, accent=ACCENT):
    big = text(number, 460, "#00000000", "num", 700, stroke=3, stroke_fill=mix(accent, accent, 0)[:3] + (70,))
    put(canvas, big, 1040, 400, alpha=clamp(p), anchor="rm")
    stamp(canvas, text(ordinal, 62, wght=300), 540, 365, p)
    stamp(canvas, text(name, 160, wght=900, max_w=880), 540, 500, p * 1.4 - 0.4, 22)


def stat_card(canvas, label, value, desc, source="", p=1.0):
    glass(canvas, 150, 540, 930, 1090)
    stamp(canvas, text(label, 66, wght=400, max_w=680), 540, 630, p)
    num = recolor(text(value, 190, wght=900, max_w=690), [(0, "#FFFFFF"), (0.55, "#FFFFFF"), (1, "#B9BEC4")])
    stamp(canvas, num, 540, 780, p * 1.3 - 0.2, 24)
    stamp(canvas, text(desc, 74, wght=500, max_w=690), 540, 935, p * 1.4 - 0.4)
    if source:
        stamp(canvas, text(source, 30, "#B6BCC2", wght=500, max_w=690), 540, 1035, p * 1.5 - 0.5, 6)


def tile(number, accent=ACCENT, seed=1):
    """浮動編號牌。"""
    im = box(170, 200, 30, "#17191BF0", "#FFFFFFB0", 4)
    put(im, text(number, 76, accent, "num", 700), 24, 62, anchor="lm")
    d = ImageDraw.Draw(im)
    for k, v in enumerate(np.random.default_rng(seed).random(9)):
        d.rounded_rectangle([28 + k * 13, 150 - 34 * v, 35 + k * 13, 162], 3, rgb("#E8ECEF"))
    return im


def pill(number, label, accent=ACCENT):
    name = text(label, 46, wght=800, max_w=420)
    im = box(name.width + 140, 96, 48, "#121315F0", "#FFFFFF66", 2)
    dot = disc(64, accent)
    put(dot, text(number, 30, "#08130C", "num", 700), 32, 32)
    put(im, dot, 16, 48, anchor="lm")
    put(im, name, 96, 48, anchor="lm")
    return im


def guides(im):
    """疊上安全區、左右留白、字幕中線。"""
    out = im.convert("RGBA").resize((W, H), LANCZOS)
    for y0, y1 in ((0, SAFE_TOP), (SAFE_BOTTOM, H)):
        put(out, new(W, y1 - y0, "#FF2D5530"), 0, y0, anchor="lt")
    d = ImageDraw.Draw(out)
    for x in (MARGIN, W - MARGIN):
        d.line([x, SAFE_TOP, x, SAFE_BOTTOM], rgb("#00E5FF"), 3)
    d.line([0, CAPTION_Y, W, CAPTION_Y], rgb("#FFE600"), 3)
    return out


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "guides":
        src = sys.argv[2]
        target = os.path.splitext(src)[0] + "_輔助線.png"
        guides(Image.open(src)).convert("RGB").save(target)
        print(target)
    else:
        print(__doc__)
