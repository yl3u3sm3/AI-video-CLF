"""效果 46–57：口播質感類。需要人物去背（matte.py）。"""
import math

from PIL import ImageChops

import matte as matting
from fxcore import *
from layout import caption, rich

ORANGE = "#DE7757"
CREAM = "#F6F1E8"
DARK = "#1B1512"


def params(caption_text="", **kw):
    return {**kw, "字幕": caption_text, "重點色": ORANGE, "開場閃白": "是", "起點": "0"}


def star(s):
    """Noto Sans TC 沒有 ✦ 這類符號，換成有的菱形，避免出現缺字方框。"""
    return s.replace("✦", "◆").replace("✧", "◇")


def reg(no, name, need, p, dur):
    return effect(no, name, need, p, dur, side=1920)


NEED = "必要：人物影片或照片（口播畫面即可）"


def finish(im, c, t, cap_start=0.15):
    """字幕與開場閃白。"""
    if c["字幕"].strip():
        caption(im, c["字幕"], seg(t, cap_start, cap_start + 0.3), c["重點色"])
    if c["開場閃白"] == "是" and t < 0.2:
        im.alpha_composite(new(color=(255, 250, 244, int(150 * (1 - t / 0.2)))))
    return im


class Person:
    """回傳整張畫面與人物圖層，遮罩有快取並和前後格平滑。"""

    def __init__(self, c, fill_bg=ORANGE):
        self.src = c.src(0)
        self.bg = fill_bg
        self.masks = {}
        self.frames = {}

    def index(self, t):
        return int(max(t, 0) * FPS) % len(self.src.frames)

    def base(self, i):
        """整張 1080x1920 的原畫面。"""
        if i not in self.frames:
            f = self.src.frames[i]
            if self.src.keyed or is_cutout(f):
                s = min(1080 / f.width, 1400 / f.height)
                full = new(color=mix(self.bg, "#000000", 0.35))
                put(full, f, 540, H, s, anchor="mb")
            else:
                full = cover(f, W, H)
            if len(self.frames) > 8:
                self.frames.clear()
            self.frames[i] = full
        return self.frames[i]

    def raw(self, i):
        if i not in self.masks:
            f = self.src.frames[i]
            if self.src.keyed or is_cutout(f):
                s = min(1080 / f.width, 1400 / f.height)
                layer = new()
                put(layer, f, 540, H, s, anchor="mb")
                self.masks[i] = layer.getchannel("A")
            else:
                self.masks[i] = matting.matte(self.base(i))
        return self.masks[i]

    def mask(self, t):
        i = self.index(t)
        n = len(self.src.frames)
        if n == 1:
            return self.raw(0)
        prev, cur, nxt = (np.asarray(self.raw(k), np.uint16) for k in (max(i - 1, 0), i, min(i + 1, n - 1)))
        return Image.fromarray(((prev + cur * 2 + nxt) // 4).astype(np.uint8))

    def at(self, t):
        """（原畫面, 去背後的人物圖層）。"""
        full = self.base(self.index(t))
        who = full.copy()
        who.putalpha(self.mask(t))
        return full, who


def head_of(mask):
    """估計頭部：回傳（中心 x, 頭頂 y）。只看身體中線附近，避免舉手干擾。"""
    a = np.asarray(mask.resize((270, 480), BILINEAR)) > 128
    if a.sum() < 200:
        return 540.0, 520.0
    cx = float(np.median(np.nonzero(a[240:])[1])) if a[240:].any() else 135.0
    lo, hi = int(max(cx - 48, 0)), int(min(cx + 48, 270))
    rows = np.nonzero(a[:, lo:hi].sum(1) > 10)[0]
    if not len(rows):
        return cx * 4, 520.0
    top = int(rows[0])
    near = a[top: top + 45, lo:hi]
    xs = np.nonzero(near)[1]
    return float((xs.mean() + lo if len(xs) else cx) * 4), float(top * 4)


def frost(canvas, x0, y0, x1, y1, radius=40, alpha=1.0, tint_color="#FFFFFF30"):
    """淺色毛玻璃卡。"""
    w, h = int(x1 - x0), int(y1 - y0)
    layer = new(w, h)
    region = canvas.crop((int(x0), int(y0), int(x0) + w, int(y0) + h)).convert("RGB")
    layer.paste(region.filter(ImageFilter.GaussianBlur(24)))
    layer.putalpha(255)
    layer.alpha_composite(new(w, h, tint_color))
    layer.alpha_composite(gradient(w, h, [(0, "#FFFFFF38"), (0.5, "#FFFFFF08"), (1, "#FFFFFF1C")]))
    layer = mask_with(layer, box(w, h, radius))
    layer.alpha_composite(box(w, h, radius, None, "#FFFFFF9C", 3))
    shadow(canvas, box(w, h, radius), x0 + w / 2, y0 + h / 2, 26, 0.28 * alpha, 0, 16)
    put(canvas, layer, x0, y0, alpha=alpha, anchor="lt")


def barcode(w, h, color="#111111", seed=5):
    im = new(w, h)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    x = 0
    while x < w - 3:
        bw = int(rng.integers(2, 7))
        d.rectangle([x, 0, min(x + bw, w) - 1, h], rgb(color))
        x += bw + int(rng.integers(2, 6))
    return im


# ---------------------------------------------------------------- 46
@reg(46, "標題牆", NEED, params("這集[十二個]重點", 大字="12", 牆字="本期主題 ◆ 特輯 ◆ ", 小標="EP.2", 大字高度="520"), 3.0)
def e46(c):
    p = Person(c)
    acc = c["重點色"]
    unit_line = text(star(c["牆字"]), 118, "#00000000", wght=900, stroke=3, stroke_fill="#FFFFFF8C")
    unit_solid = text(star(c["小標"]) + "  ◆  ", 100, acc, wght=900)
    rows = []
    for r in range(9):
        unit = unit_solid if r in (2, 6) else unit_line
        period = unit.width + 20
        strip = new(period * (W // period + 3), unit.height)
        for k in range(W // period + 3):
            strip.alpha_composite(unit, (k * period, 0))
        rows.append((strip, period))
    big = text(c["大字"], 800, acc, wght=900, stroke=10, stroke_fill=CREAM, max_w=1020)

    def frame(t):
        full, who = p.at(t)
        im = full.copy()
        im.alpha_composite(new(color=(20, 12, 8, int(120 * seg(t, 0.1, 0.4)))))
        for r, (strip, period) in enumerate(rows):
            a = out3(seg(t, 0.15 + r * 0.035, 0.45 + r * 0.035))
            direction = 1 if r % 2 else -1
            shift = (t * (70 + r * 6) * direction) % period
            put(im, strip, -period + shift + direction * (1 - a) * 260, 250 + r * 150, alpha=a * 0.9, anchor="lm")
        q = seg(t, 0.45, 0.85)
        if q > 0:
            sc = lerp(1.9, 1.0, out3(q)) + 0.04 * seg(t, 0.85, c.D)
            put(im, big, 540, c.num("大字高度"), sc, clamp(q * 2), soft=(1 - q) * 16)
        im.alpha_composite(who)
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 47
@reg(47, "破框而出", NEED, params("先來個[狠的]", 框下字="EP.2・破框", 傾斜="4"), 2.2)
def e47(c):
    p = Person(c)
    acc = c["重點色"]
    bg = new(color=acc)
    d = ImageDraw.Draw(bg)
    for y in range(30, H, 56):
        for x in range(30, W, 56):
            d.ellipse([x - 4, y - 4, x + 4, y + 4], rgb(mix(acc, "#FFFFFF", 0.28)))
    wx0, wy0, wx1, wy1 = 190, 590, 890, 1105
    hx, ht = head_of(p.raw(p.index(0)))
    s = 0.8
    dx = int(540 - hx * s)
    dy = int(clamp(wy0 - 170 - ht * s, wy1 - H * s, wy0))
    label = text(c["框下字"], 50, DARK, "serif", 700, spacing=2, max_w=660)

    def frame(t):
        full, who = p.at(t)
        q = out3(seg(t, 0, 0.32))
        layer = new()
        shadow(layer, box(wx1 - wx0 + 60, wy1 - wy0 + 150, 8), 540, (wy0 - 30 + wy1 + 120) / 2, 30, 0.4)
        put(layer, box(wx1 - wx0 + 60, wy1 - wy0 + 150, 8, CREAM), wx0 - 30, wy0 - 30, anchor="lt")
        size = (int(W * s), int(H * s))
        photo = new()
        photo.paste(full.resize(size, BILINEAR), (dx, dy))
        layer.alpha_composite(photo.crop((wx0, wy0, wx1, wy1)), (wx0, wy0))
        pop = new()
        pop.paste(who.resize(size, BILINEAR), (dx, dy))
        pop.paste((0, 0, 0, 0), (0, wy1, W, H))  # 框下緣以下不露出
        layer.alpha_composite(pop)
        put(layer, label, 540, wy1 + 58)
        angle = c.num("傾斜") * q
        layer = layer.rotate(angle, BICUBIC, center=(540, (wy0 + wy1) / 2))
        im = full.copy()
        put(im, bg, 0, 0, alpha=q, anchor="lt")
        put(im, layer, 540, 960, lerp(1.35, 1.0, q) + 0.04 * seg(t, 0.32, c.D))
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 48
@reg(48, "雜誌封面", NEED,
     params("一秒變[雜誌封面]", 刊名="品牌名", 刊號="NO.02 · 2026.11 · 本期特輯", 左標="12 個重點\n一次看完",
            右標="本期主打\n本期主題", 刊名高度="440", 刊號高度="930", 取景線=""), 2.2)
def e48(c):
    p = Person(c)
    acc = c["重點色"]
    name = text(c["刊名"], 380, CREAM, "serif", 900, spacing=10, max_w=960)
    issue = text(c["刊號"], 36, "#FFFFFF", wght=800, spacing=3, stroke=5, stroke_fill="#1B1512D0", max_w=880)

    def side(s, align):
        lines = s.split("\n")
        parts = [text(l, 54 if k == 0 else 50, "#FFFFFF" if k == 0 else acc, wght=900, stroke=7,
                      stroke_fill="#1B1512E6", max_w=380) for k, l in enumerate(lines) if l]
        if not parts:
            return new(1, 1)
        w = max(x.width for x in parts)
        im = new(w, sum(x.height + 6 for x in parts))
        y = 0
        for x in parts:
            im.alpha_composite(x, (0 if align == "l" else w - x.width, y))
            y += x.height + 6
        return im

    left, right = side(c["左標"], "l"), side(c["右標"], "r")
    code = new(200, 92, "#FFFFFF")
    put(code, barcode(176, 62), 12, 10, anchor="lt")
    put(code, text("4 710000 202611", 18, DARK, "mono"), 100, 81)
    lines = [float(v) for v in c["取景線"].replace("，", ",").split(",") if v.strip()]

    def frame(t):
        full, who = p.at(t)
        im = full.copy()
        y = c.num("刊名高度")
        q = out3(seg(t, 0.02, 0.35))
        put(im, glow(name, "#000000", 20, 0.8), 540, y - (1 - q) * 90, alpha=q * 0.45)
        put(im, name, 540, y - (1 - q) * 90, lerp(1.12, 1, q), q)
        im.alpha_composite(who)
        put(im, issue, 540, c.num("刊號高度"), alpha=seg(t, 0.25, 0.5))
        for k, v in enumerate(lines):
            r = out3(seg(t, 0.4 + k * 0.08, 0.7 + k * 0.08))
            if r > 0:
                put(im, box(max(int(620 * r), 4), 9, 4, "#FFFFFF"), 540, v * H)
        a = out3(seg(t, 0.35, 0.65))
        put(im, left, 100 - (1 - a) * 80, 1150, alpha=a, anchor="lb")
        b = out3(seg(t, 0.45, 0.75))
        put(im, right, 980 + (1 - b) * 80, 1230, alpha=b, anchor="rb")
        put(im, code, 100, 1180, alpha=seg(t, 0.55, 0.8), anchor="lt")
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 49
@reg(49, "環繞字", NEED, params("字繞著我[轉]", 環字="本期主題◆本期特輯◆", 高度="1040", 半徑="440", 轉速="0.13"), 2.6)
def e49(c):
    p = Person(c)
    acc = c["重點色"]
    base_chars = star(c["環字"]) or "◆"
    chars = base_chars * max(1, math.ceil(26 / len(base_chars)))
    glyphs = []
    for ch in chars:
        if ch.strip() == "":
            glyphs.append(None)
            continue
        g = text(ch, 82, acc if ch in "★◆◇•・" else "#FFFFFF", wght=900, stroke=5, stroke_fill="#1B1512D0")
        glyphs.append(g)

    def frame(t):
        full, who = p.at(t)
        im = full.copy()
        q = out3(seg(t, 0.02, 0.45))
        radius = c.num("半徑") * lerp(1.7, 1.0, q)
        cy = c.num("高度")
        items = []
        for i, g in enumerate(glyphs):
            if g is None:
                continue
            th = 2 * math.pi * (i / len(glyphs) - c.num("轉速") * t)
            depth = math.cos(th)
            items.append((depth, 540 + radius * math.sin(th), cy + 95 * depth, g))
        items.sort(key=lambda v: v[0])

        def draw(front):
            for depth, x, y, g in items:
                if (depth >= 0) != front:
                    continue
                k = (depth + 1) / 2
                sc = lerp(0.62, 1.08, k)
                squash = 0.28 + 0.72 * abs(depth)
                gg = g.resize((max(1, int(g.width * squash * sc)), max(1, int(g.height * sc))), BILINEAR)
                put(im, gg, x, y, alpha=q * lerp(0.6, 1.0, k))

        draw(False)
        im.alpha_composite(who)
        draw(True)
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 50
def dusk():
    """沒給背景圖時用的程式黃昏水面。"""
    im = gradient(W, H, [(0, "#C98BA6"), (0.3, "#EFA7A8"), (0.46, "#F7C9A8"), (0.47, "#56708A"), (0.75, "#2E4560"),
                         (1, "#172437")])
    put(im, glow(disc(150, "#FFE3C0"), "#FFD7B0", 90, 0.9), 770, 760)
    put(im, disc(150, "#FFE8CC"), 770, 760)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(8)
    for _ in range(150):
        y = int(rng.integers(915, 1500))
        x = int(rng.normal(770, 70 + (y - 900) * 0.7))
        w = int(rng.integers(20, 110))
        d.line([x, y, x + w, y], rgb("#F9D3B6", int(rng.integers(35, 130))), 3)
    return im


@reg(50, "綠幕換景", NEED + "；第 2 個可放新背景", params("背景[換掉]", 換景秒="0.7", 標籤="BG　新背景"), 2.6)
def e50(c):
    p = Person(c)
    acc = c["重點色"]
    plate = dusk() if len(c.srcs) < 2 else None
    chip = None
    if c["標籤"].strip():
        tx = text(c["標籤"], 36, DARK, wght=800, max_w=520)
        chip = box(tx.width + 56, 76, 38, "#FFFFFFF0")
        put(chip, tx, chip.width / 2, 38)
    glow_bar = gradient(150, H, [(0, "#FFFFFF00"), (0.45, "#FFF4E8A0"), (0.5, "#FFFFFFFF"), (0.55, "#FFF4E8A0"),
                                 (1, "#FFFFFF00")], True)

    def frame(t):
        full, who = p.at(t)
        start = c.num("換景秒")
        q = inout(seg(t, start, start + 0.55))
        im = full.copy()
        if q > 0:
            back_img = plate if plate is not None else cover(c.srcs[1].at(t), W, H)
            z = 1 + 0.07 * seg(t, start, c.D)
            zw, zh = int(W * z), int(H * z)
            shown = back_img.resize((zw, zh), BILINEAR).crop(
                ((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H))
            shown.alpha_composite(who)
            x = int(lerp(-80, W + 80, q))
            if x > 0:
                im.paste(shown.crop((0, 0, min(x, W), H)), (0, 0))
            if q < 1:
                put(im, glow_bar, x, 960, alpha=0.95)
        if chip is not None:
            r = seg(t, start + 0.6, start + 0.9)
            if r > 0:
                put(im, chip, 100 - (1 - out3(r)) * 90, 400, alpha=r, anchor="lm")
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 51
def torn(w, h, color, seed, rough=9):
    """撕紙色塊。"""
    rng = np.random.default_rng(seed)
    step = 26
    pts = []
    for x in range(0, w + 1, step):
        pts.append((x, rough + rng.uniform(-rough, rough)))
    for y in range(step, h + 1, step):
        pts.append((w - rough + rng.uniform(-rough, rough), y))
    for x in range(w - step, -1, -step):
        pts.append((x, h - rough + rng.uniform(-rough, rough)))
    for y in range(h - step, 0, -step):
        pts.append((rough + rng.uniform(-rough, rough), y))
    mask = aa(w, h, lambda d, s: d.polygon([(x * s, y * s) for x, y in pts], fill=(255, 255, 255, 255)))
    return mask_with(paper(color, w, h, 9, seed), mask)


@reg(51, "剪紙拼貼", NEED, params("剪下來[變拼貼]", 刊頭="生活日報", 小字="剪紙拼貼・NO.06"), 2.0)
def e51(c):
    p = Person(c)
    acc = c["重點色"]
    ground = paper("#C9AC83", W, H, 12, 4)
    news = torn(620, 520, "#EFE7D6", 21)
    put(news, text(c["刊頭"], 110, DARK, "serif", 900, max_w=540), 310, 95)
    put(news, text(c["小字"], 30, "#5A4E44", wght=600, max_w=540), 310, 180)
    rng = np.random.default_rng(3)
    nd = ImageDraw.Draw(news)
    for y in range(225, 480, 24):
        for x0 in (45, 325):
            nd.rectangle([x0, y, x0 + int(rng.integers(170, 250)), y + 6], rgb("#9C9084"))
    pieces = [(torn(620, 560, acc, 5), 210, 560, -5), (news, 720, 470, 3), (disc(300, "#F4C534"), 900, 920, 0),
              (torn(520, 600, "#2C241F", 9), 900, 1500, 6), (torn(560, 460, "#EEE3CE", 13), 170, 1600, -4)]
    tape = new(220, 62, "#EFE0B4C8")
    ImageDraw.Draw(tape).line([8, 31, 212, 31], rgb("#FFF6D8", 90), 20)

    def sticker(who):
        small = who.getchannel("A").resize((W // 2, H // 2), BILINEAR).point(lambda v: 255 if v > 120 else 0)
        grown = Image.fromarray(ndimage.maximum_filter(np.asarray(small), 17)).filter(ImageFilter.GaussianBlur(1.2))
        edge = new(color="#FBF8F1")
        edge.putalpha(grown.resize((W, H), BILINEAR))
        edge.alpha_composite(who)
        return edge

    def frame(t):
        _, who = p.at(t)
        im = ground.copy()
        step = int(t * 8)  # 定格動畫感：每 1/8 秒晃一次
        jit = np.random.default_rng(step + 40).uniform(-1, 1, 12)
        for i, (piece, x, y, ang) in enumerate(pieces):
            q = seg(t, i * 0.05, 0.3 + i * 0.05)
            if q <= 0:
                continue
            sc = lerp(0.5, 1.0, back(q, 1.8))
            shadow(im, piece, x, y, 14, 0.3 * q, 4, 10, sc, ang)
            put(im, piece, x + jit[i] * 3, y + jit[i + 5] * 3, sc, q, ang + jit[i] * 0.6)
        cut = sticker(who)
        q = out3(seg(t, 0.05, 0.35))
        x, y = 540 + jit[10] * 6, 960 + (1 - q) * 140 + jit[11] * 4
        shadow(im, cut, x, y, 26, 0.45, 14, 18)
        put(im, cut, x, y, angle=jit[9] * 0.7)
        for k, (tx, ty, ang) in enumerate(((235, 1120, 34), (860, 1010, -30))):
            r = seg(t, 0.4 + k * 0.18, 0.55 + k * 0.18)
            if r > 0:
                put(im, tape, tx, ty, lerp(1.6, 1.0, out3(r)), r, ang)
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 52
@reg(52, "鏤空字", NEED, params("畫面從字裡[透出來]", 字="好運", 底色=DARK, 字高度="860"), 2.6)
def e52(c):
    p = Person(c)
    word = "\n".join(c["字"].replace("\n", "")) or "開"
    glyph = text(word, 640, "#FFFFFF", wght=900, gap=-0.04)
    fit = min(900 / glyph.width, 1180 / glyph.height)
    glyph = glyph.resize((int(glyph.width * fit), int(glyph.height * fit)), LANCZOS)
    cy = c.num("字高度")
    mask = Image.new("L", (W, H), 0)
    mask.paste(glyph.getchannel("A"), (int(540 - glyph.width / 2), int(cy - glyph.height / 2)))

    def frame(t):
        full = p.base(p.index(t))
        enter = out3(seg(t, 0, 0.4))
        leave = inout(seg(t, c.D - 0.45, c.D - 0.02))
        k = lerp(2.6, 1.0, enter) * (1 + 0.07 * seg(t, 0.4, c.D - 0.45)) * lerp(1.0, 5.5, leave)
        dim = min(enter * 1.2, 1.0) * (1 - leave)
        zoomed = mask.transform((W, H), Image.Transform.AFFINE,
                                (1 / k, 0, 540 - 540 / k, 0, 1 / k, cy - cy / k), BILINEAR)
        cover_a = ImageChops.invert(zoomed).point(lambda v: int(v * dim))
        im = full.copy()
        shade = new(color=c["底色"])
        shade.putalpha(cover_a)
        im.alpha_composite(shade)
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 53
def burst(d_, color, points=14):
    r = d_ / 2

    def fn(d, s):
        pts = []
        for k in range(points * 2):
            rr = r if k % 2 == 0 else r * 0.74
            a = math.pi * k / points
            pts.append(((r + rr * math.cos(a)) * s, (r + rr * math.sin(a)) * s))
        d.polygon(pts, fill=rgb(color))

    return aa(d_, d_, fn)


def make_sticker(kind, label, acc):
    if kind == 0:
        im = burst(270, "#FFD43A")
        put(im, text(label, 62, DARK, wght=900, max_w=180), 135, 135, angle=6)
        return im
    if kind == 1:
        im = disc(200, acc, "#FFFFFF", 10)
        put(im, text(label, 70, "#FFFFFF", wght=900, max_w=150), 100, 100)
        return im
    fill, ink, edge = (("#FFFFFF", mix(acc, "#000000", 0.2), acc), ("#FF87AE", "#FFFFFF", "#FFFFFF"),
                       (DARK, "#FFFFFF", "#FFFFFF"))[(kind - 2) % 3]
    tx = text(label, 56, ink, wght=900, max_w=420)
    im = box(tx.width + 70, 114, 57 if kind == 4 else 24, fill, edge, 7)
    put(im, tx, im.width / 2, 57)
    return im


@reg(53, "貼紙輪播", NEED, params("貼紙[自己跳]", 貼紙="NEW!,必看,真的嗎?,超讚,◆ 本期特輯", 間隔="0.34"), 2.2)
def e53(c):
    p = Person(c)
    acc = c["重點色"]
    stickers = [make_sticker(i, star(s), acc) for i, s in enumerate(c.items("貼紙")[:5])]
    spots = [(210, 560, -8), (880, 520, 7), (240, 1010, -5), (850, 1070, 9), (600, 1190, -4)]

    def frame(t):
        im = p.base(p.index(t)).copy()
        for i, s in enumerate(stickers):
            start = 0.08 + i * c.num("間隔")
            q = seg(t, start, start + 0.28)
            if q <= 0:
                continue
            x, y, ang = spots[i]
            x = clamp(x, s.width / 2 + 40, W - s.width / 2 - 40)
            sc = lerp(0.2, 1.0, back(q, 2.6))
            y -= abs(math.sin((t - start) * 4.6)) * 14
            ang += math.sin(t * 6 + i * 1.7) * 4
            shadow(im, s, x, y, 14, 0.35 * q, 3, 10, sc, ang)
            put(im, s, x, y, sc, clamp(q * 2), ang)
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 54
def bezier(p0, p1, p2, n=30):
    u = np.linspace(0, 1, n)[:, None]
    return list(map(tuple, (1 - u) ** 2 * np.array(p0) + 2 * (1 - u) * u * np.array(p1) + u ** 2 * np.array(p2)))


def heart(cx, cy, r, n=40):
    a = np.linspace(0, 2 * math.pi, n)
    x = 16 * np.sin(a) ** 3
    y = -(13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a))
    return list(zip(cx + x * r / 16, cy + y * r / 16))


def densify(pts, step=18):
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(lerp(x0, x1, k / n), lerp(y0, y1, k / n)) for k in range(1, n + 1)]
    return out


def scribble(canvas, pts, p, color="#FFFFFF", width=10, seed=0, fill=None):
    """畫到進度 p 的手繪線條，帶輕微抖動。"""
    if p <= 0:
        return
    pts = densify(pts)
    jit = np.random.default_rng(seed).uniform(-2.6, 2.6, (len(pts), 2))
    pts = [(x + jx, y + jy) for (x, y), (jx, jy) in zip(pts, jit)]
    pts = pts[: max(2, int(len(pts) * clamp(p)))]
    pad = width * 2 + 8
    x0, y0 = int(min(v[0] for v in pts)) - pad, int(min(v[1] for v in pts)) - pad
    w, h = int(max(v[0] for v in pts)) - x0 + pad, int(max(v[1] for v in pts)) - y0 + pad

    def fn(d, s):
        q = [((x - x0) * s, (y - y0) * s) for x, y in pts]
        if fill and p >= 1:
            d.polygon(q, fill=rgb(fill))
        d.line(q, fill=rgb(color), width=width * s, joint="curve")
        for x, y in (q[0], q[-1]):
            d.ellipse([x - width * s / 2, y - width * s / 2, x + width * s / 2, y + width * s / 2], fill=rgb(color))

    layer = aa(w, h, fn)
    edge = Image.fromarray(ndimage.maximum_filter(np.asarray(layer.getchannel("A")), 7))
    dark = new(w, h, "#2A1810")
    dark.putalpha(edge.point(lambda v: int(v * 0.6)))  # 深色細邊，亮背景上也看得清楚
    put(canvas, dark, x0 + 1, y0 + 3, anchor="lt")
    put(canvas, layer, x0, y0, anchor="lt")


@reg(54, "手繪塗鴉", NEED, params("幫我畫[塗鴉]", 標註="本人!", 頭位置=""), 2.0)
def e54(c):
    p = Person(c)
    manual = [float(v) for v in c["頭位置"].replace("，", ",").split(",") if v.strip()]
    state = {}
    note = text(c["標註"], 78, "#FFFFFF", "kai", stroke=7, stroke_fill="#2A1810E0", max_w=320)

    def frame(t):
        im = p.base(p.index(t)).copy()
        if len(manual) >= 2:
            hx, ht = manual[0] * W, manual[1] * H
        else:
            hx, ht = head_of(p.mask(t))
            if "head" in state:
                hx, ht = lerp(state["head"][0], hx, 0.35), lerp(state["head"][1], ht, 0.35)
            state["head"] = (hx, ht)
        ht = max(ht, 440)
        boil = int(t * 8)

        def at(dx, dy):
            return clamp(hx + dx, 100, W - 100), clamp(ht + dy, 300, 1250)

        crown = [at(-125, -20), at(-140, -150), at(-62, -85), at(0, -175), at(62, -85), at(140, -150),
                 at(125, -20), at(-125, -20)]
        scribble(im, crown, seg(t, 0.05, 0.45), width=11, seed=boil)
        for k, (dx, dy) in enumerate(((-290, 40), (300, 75))):
            cx, cy = at(dx, dy)
            r = seg(t, 0.35 + k * 0.12, 0.55 + k * 0.12)
            scribble(im, [(cx - 34, cy), (cx + 34, cy)], r * 2, width=9, seed=boil + k)
            scribble(im, [(cx, cy - 34), (cx, cy + 34)], r * 2 - 1, width=9, seed=boil + k + 5)
        scribble(im, heart(*at(-300, 175), 36), seg(t, 0.5, 0.75), "#FFB6C8", 7, boil + 11, "#FFB6C8")
        scribble(im, heart(*at(315, 460), 54), seg(t, 0.65, 1.0), width=9, seed=boil + 13)
        a, mid, b = at(-355, 550), at(-390, 330), at(-215, 270)
        scribble(im, bezier(a, mid, b), seg(t, 0.8, 1.1), width=8, seed=boil + 17)
        scribble(im, [(b[0] - 48, b[1] - 2), b, (b[0] - 12, b[1] + 46)], seg(t, 1.08, 1.2), width=8, seed=boil + 19)
        r = seg(t, 1.15, 1.4)
        if r > 0 and c["標註"].strip():
            put(im, note, clamp(a[0], note.width / 2 + 60, W), a[1] + 58, lerp(0.6, 1, back(r)), r, 8)
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 55
@reg(55, "玻璃字", NEED, params("質感直接[拉滿]", 大字="質感拉滿", 小標="GLASS ✦ 毛玻璃", 卡高度="1080"), 2.5)
def e55(c):
    p = Person(c)
    big = text(c["大字"], 180, "#FFFFFF", wght=900, spacing=6, max_w=800)
    small = text(star(c["小標"]), 36, "#FFFFFF", wght=800, spacing=2, max_w=500) if c["小標"].strip() else None

    def frame(t):
        im = p.base(p.index(t)).copy()
        q = out3(seg(t, 0.02, 0.42))
        fade_out = 1 - seg(t, c.D - 0.25, c.D)
        y = c.num("卡高度") + (1 - q) * 110
        alpha = q * fade_out
        if alpha > 0.01:
            frost(im, 90, y - 135, 990, y + 135, 48, alpha, "#5A342438")
            put(im, glow(big, "#3A1E12", 16, 1.3), 540, y + 4, alpha=alpha * 0.7)
            r = seg(t, 0.15, 0.55)
            put(im, big, 540, y, lerp(0.9, 1.0, out3(r)), r * fade_out, soft=(1 - r) * 12)
        if small is not None:
            r = out3(seg(t, 0.35, 0.65))
            if r > 0:
                x = 100 - (1 - r) * 80
                frost(im, x, 355, x + small.width + 60, 437, 40, r * fade_out, "#3A24187A")
                put(im, small, x + 30, 396, alpha=r * fade_out, anchor="lm")
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 56
@reg(56, "收據列印", NEED,
     params("全部[列給你]", 店名="品牌小舖", 副標="EP.02　2026.11", 項目="項目一,項目二,項目三,項目四,項目五,項目六",
            合計字="TOTAL", 合計="6 項", 左右="810"), 2.6)
def e56(c):
    p = Person(c)
    acc = c["重點色"]
    items = c.items("項目")[:14]
    rw = 430
    rh = 190 + 50 * len(items) + 220
    rec = new(rw, rh, "#FBFAF6")
    d = ImageDraw.Draw(rec)

    def dashed(y):
        for x in range(28, rw - 28, 18):
            d.line([x, y, x + 9, y], rgb("#8A847C"), 2)

    put(rec, text(c["店名"], 46, DARK, wght=900, max_w=370), rw / 2, 56)
    put(rec, text(c["副標"], 24, "#5A544D", wght=600, max_w=370), rw / 2, 112)
    dashed(150)
    for i, name in enumerate(items):
        y = 190 + i * 50
        put(rec, text(f"{i + 1:02d}  {name}", 30, DARK, wght=700, max_w=300), 32, y, anchor="lm")
        d.line([(rw - 66, y), (rw - 54, y + 12), (rw - 32, y - 14)], rgb(acc), 6, joint="curve")
    y = 190 + len(items) * 50
    dashed(y)
    put(rec, text(c["合計字"], 38, DARK, wght=900, max_w=200), 32, y + 48, anchor="lm")
    put(rec, text(c["合計"], 38, DARK, wght=900, max_w=170), rw - 32, y + 48, anchor="rm")
    put(rec, barcode(rw - 70, 74), 35, y + 98, anchor="lt")
    for x in range(0, rw, 24):  # 撕口鋸齒
        d.polygon([(x, rh), (x + 12, rh - 14), (x + 24, rh)], fill=(0, 0, 0, 0))
    scale = min(340 / rw, 900 / rh)  # 窄一點，放在臉旁邊
    rec = rec.resize((int(rw * scale), int(rh * scale)), LANCZOS)
    slot = box(rec.width + 56, 40, 20, "#211C19", "#5A514B", 3)

    def frame(t):
        im = p.base(p.index(t)).copy()
        x = c.num("左右")
        top = 350
        appear = out3(seg(t, 0, 0.25))
        q = seg(t, 0.2, 1.5)
        steps = 11
        k = q * steps
        printed = (math.floor(k) + out3(clamp((k - math.floor(k)) * 1.8))) / steps if q < 1 else 1.0
        visible = int(rec.height * printed)
        if visible > 2:
            part = rec.crop((0, rec.height - visible, rec.width, rec.height))
            sway = math.sin((t - 1.5) * 7) * 1.2 * (1 - seg(t, 1.5, 2.3)) if t > 1.5 else 0
            shadow(im, part, x, top, 22, 0.4, 6, 14, anchor="mt")
            put(im, part, x, top, angle=sway, anchor="mt")
        shadow(im, slot, x, top, 14, 0.4 * appear)
        put(im, slot, x, top, lerp(0.6, 1, appear), appear)
        return finish(im, c, t)

    return frame


# ---------------------------------------------------------------- 57
@reg(57, "拉遠揭曉", NEED + "；其餘圖片會放進縮圖格",
     params("鏡頭[一拉]…", 視窗名="剪輯工作台", 對話="幫這支片加特效，\n一段一種不重複。", 回覆="完成 12 / 12",
            總數="12", 結語="個特效・一次完成",
            格名="標題牆,破框而出,雜誌封面,環繞字,綠幕換景,剪紙拼貼,鏤空字,貼紙輪播,手繪塗鴉,玻璃字,收據列印,拉遠揭曉"), 3.6)
def e57(c):
    p = Person(c)
    acc = c["重點色"]
    ground = new(color="#F3EFE7")
    gd = ImageDraw.Draw(ground)
    for x in range(0, W, 60):
        gd.line([x, 0, x, H], rgb("#E2DCD0"), 2)
    for y in range(0, H, 60):
        gd.line([0, y, W, y], rgb("#E2DCD0"), 2)

    win = box(940, 780, 30, "#FFFFFF", "#DDD6CA", 2)
    wd = ImageDraw.Draw(win)
    for k, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        wd.ellipse([30 + k * 34, 24, 52 + k * 34, 46], rgb(col))
    put(win, text(c["視窗名"], 30, "#4A443E", wght=700, max_w=400), 150, 36, anchor="lm")
    wd.line([0, 70, 940, 70], rgb("#E8E2D8"), 2)
    bubble_text = text(c["對話"], 34, DARK, wght=600, align="left", max_w=440)
    bubble = box(bubble_text.width + 52, bubble_text.height + 40, 24, "#F2ECE2")
    put(bubble, bubble_text, 26, 20, anchor="lt")
    reply_text = rich("[✓] " + c["回覆"], 36, acc, 800, DARK)
    reply = box(min(reply_text.width + 56, 490), 100, 24, "#FFFFFF", "#E2DACD", 3)
    put(reply, reply_text, 28, 50, anchor="lm")

    names = c.items("格名")[:12]
    total = int(c.num("總數"))
    cells = []
    for i, name in enumerate(names):
        if len(c.srcs) > 1:
            pic = c.srcs[1 + i % (len(c.srcs) - 1)].frames[0]
        else:
            pic = p.src.frames[int(i / max(len(names), 1) * (len(p.src.frames) - 1))]
        card = box(272, 204, 20, "#FFFFFF", "#DDD6CA", 2)
        if is_cutout(pic):
            thumb = new(256, 140, mix(acc, "#FFFFFF", 0.55))
            put(thumb, contain(pic, 240, 136), 128, 70)
        else:
            thumb = cover(pic, 256, 140, 0.5, 0.28)
        put(card, rounded(thumb, 14), 136, 8, anchor="mt")
        put(card, text(name, 30, DARK, wght=800, max_w=240), 136, 176)
        badge = disc(46, acc, "#FFFFFF", 3)
        put(badge, text(f"{i + 1:02d}", 20, "#FFFFFF", wght=900), 23, 23)
        put(card, badge, 4, 4, anchor="lt")
        tick = disc(46, "#2FB46A", "#FFFFFF", 3)
        ImageDraw.Draw(tick).line([(12, 24), (20, 32), (34, 15)], rgb("#FFFFFF"), 5, joint="curve")
        cells.append((card, tick))

    def window_scene(t, full):
        q = inout(seg(t, 0.12, 0.8))
        im = ground.copy()
        a = seg(t, 0.35, 0.8)
        shadow(im, win, 540, 860, 36, 0.25 * a)
        put(im, win, 540, 860, lerp(1.25, 1.0, out3(a)), a)
        r = out3(seg(t, 0.7, 1.0))
        put(im, bubble, 100 - (1 - r) * 60, 560, alpha=r, anchor="lt")
        r2 = out3(seg(t, 1.1, 1.4))
        put(im, reply, 100, 590 + bubble.height + (1 - r2) * 50, alpha=r2, anchor="lt")
        tl = box(900, 84, 18, DARK)
        for k in range(12):
            if seg(t, 0.75 + k * 0.05, 0.9 + k * 0.05) > 0:
                put(tl, box(62, 44, 8, acc if k % 2 == 0 else mix(acc, "#FFFFFF", 0.4)), 24 + k * 72, 42, anchor="lm")
        head = 24 + 850 * seg(t, 0.8, c.D * 0.62)
        ImageDraw.Draw(tl).rectangle([head, 8, head + 4, 76], rgb("#FF4A3D"))
        put(im, tl, 540, 1185, alpha=a)
        x0, y0 = lerp(0, 636, q), lerp(0, 550, q)
        w, h = lerp(W, 324, q), lerp(H, 576, q)
        shot = full.resize((int(w), int(h)), BILINEAR)
        put(im, rounded(shot, int(18 * q)) if q > 0.02 else shot, x0, y0, anchor="lt")
        return im

    def grid_scene(t, start):
        im = ground.copy()
        shown = 0
        for i, (card, tick) in enumerate(cells):
            q = seg(t, start + i * 0.07, start + 0.25 + i * 0.07)
            if q <= 0:
                continue
            shown += 1
            x, y = 250 + (i % 3) * 290, 505 + (i // 3) * 214
            sc = lerp(0.5, 1.0, back(q, 1.8))
            shadow(im, card, x, y, 14, 0.18 * q, 0, 8, sc)
            put(im, card, x, y, sc, clamp(q * 1.6))
            k = seg(t, start + 0.22 + i * 0.07, start + 0.4 + i * 0.07)
            if k > 0:
                put(im, tick, x + 112, y - 80, lerp(0.3, 1, back(k, 3)), k)
        count = int(round(total * shown / max(len(cells), 1)))
        line = rich(f"[{count}] / {total} {c['結語']}", 62, acc, 900, DARK)
        if line.width > 880:
            line = contain(line, 880, 120)
        put(im, line, 540, 336)
        return im

    def frame(t):
        switch = c.D * 0.5 if total > 0 and cells else c.D + 1
        if t < switch:
            im = window_scene(t, p.base(p.index(t)))
        else:
            im = grid_scene(t, switch)
            mixp = seg(t, switch, switch + 0.2)
            if mixp < 1:
                prev = window_scene(switch, p.base(p.index(switch)))
                im = Image.blend(prev, im, mixp)
        return finish(im, c, t, 0.3)

    return frame
