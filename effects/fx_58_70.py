"""效果 58–70：照片版面、卡點與換場。"""
import math

from PIL import ImageChops

import matte as matting
from fxcore import *
from layout import caption

GOLD = "#F2B33D"
RED = "#C8102E"
CREAM = "#F6F1E8"


def reg(no, name, need, p, dur):
    return effect(no, name, need, p, dur, side=1920)


def full_of(im, bg="#1B1512"):
    """任何素材變成 1080x1920：照片滿版裁切，去背物件放在深色底中央。"""
    if is_cutout(im):
        out = radial(W, H, 540, 860, 1200, mix(bg, "#FFFFFF", 0.22), bg)
        s = min(980 / im.width, 1400 / im.height)
        put(out, im, 540, 960, s)
        return out
    return cover(im, W, H)


class Pics:
    """依序取素材的整張畫面；圖片只算一次。"""

    def __init__(self, c):
        self.c = c
        self.n = max(len(c.srcs), 1)
        self.cache = {}

    def get(self, i, t=0.0):
        s = self.c.src(i)
        if s is None:
            return radial(W, H, 540, 800, 1300, "#5A3A22", "#120B07")
        if s.is_video:
            return full_of(s.at(t))
        k = i % self.n
        if k not in self.cache:
            self.cache[k] = full_of(s.frames[0])
        return self.cache[k]


def zoom(im, s, cx=540, cy=960):
    """以 (cx, cy) 為中心放大 s 倍（s>=1），仍回傳 1080x1920。"""
    if s <= 1.001:
        return im.copy()
    w, h = W / s, H / s
    x = clamp(cx - w / 2, 0, W - w)
    y = clamp(cy - h / 2, 0, H - h)
    return im.resize((W, H), BILINEAR, box=(x, y, x + w, y + h))


def flash(im, a, color="#FFFFFF"):
    if a > 0.01:
        im.alpha_composite(new(color=rgb(color)[:3] + (int(255 * clamp(a)),)))
    return im


def say(im, c, t, start=0.2):
    if c["字幕"].strip():
        caption(im, c["字幕"], seg(t, start, start + 0.3), c["重點色"])
    return im


def params(caption_text="", **kw):
    return {**kw, "字幕": caption_text, "重點色": GOLD}


ONE = "必要：1 張照片或 1 段影片"
TWO = "必要：前後兩段畫面（圖或影片）"
MANY = "必要：2 張以上照片或影片（越多越豐富）"


def face(s, latin, cjk):
    """英文字型沒有中文字；有中文就換字型，避免出現缺字方框。"""
    return latin if s.isascii() else cjk


def outline_of(mask, px):
    """把遮罩往外長 px 像素（縮小算再放大，速度快）。"""
    f = 3
    small = mask.resize((mask.width // f, mask.height // f), BILINEAR)
    small = small.filter(ImageFilter.MaxFilter(max(3, int(px / f) * 2 + 1)))
    return small.resize(mask.size, BILINEAR)


def solid(mask, color):
    layer = Image.new("RGBA", mask.size, rgb(color))
    layer.putalpha(mask)
    return layer


# ---------------------------------------------------------------- 58
@reg(58, "傾斜歌詞板", ONE,
     params("", 歌詞="燈火一盞照前路,心中所願慢慢說,今年平安常相隨,貴人就在你身旁,福氣滿滿到你家,一路順遂好運來",
            節拍="0.7", 位置="左"), 4.0)
def e58(c):
    pics = Pics(c)
    acc = c["重點色"]
    lines = c.items("歌詞")
    beat = c.num("節拍")
    pw, ph = 560, 720
    normal = [text(s, 54, "#FFFFFFB0", wght=700, max_w=pw - 60) for s in lines]
    strong = [text(s, 66, acc, wght=900, max_w=pw - 50) for s in lines]
    left = c["位置"] != "右"

    def frame(t):
        im = zoom(pics.get(0, t), 1.03 + 0.03 * seg(t, 0, c.D))
        im.alpha_composite(new(color=(10, 12, 30, 70)))
        pos = max(t - 0.3, 0) / beat
        cur = min(int(pos), len(lines) - 1)
        smooth = cur - 1 + out3(clamp((pos - int(pos)) * 3)) if 0 < int(pos) < len(lines) else float(cur)
        panel = box(pw, ph, 36, "#0E1020B8", "#FFFFFF80", 3)
        for k in range(len(lines)):
            y = ph / 2 + (k - smooth) * 108
            if -60 < y < ph + 60:
                edge = clamp(min(y, ph - y) / 120)
                put(panel, strong[k] if k == cur else normal[k], pw / 2, y, alpha=edge)
        q = out3(seg(t, 0, 0.5))
        bob = math.sin(t * 2.1) * 12
        quad = [(24, 960), (440, 850), (456, 1500), (18, 1410)]
        if not left:
            quad = [(W - 440, 850), (W - 24, 960), (W - 18, 1410), (W - 456, 1500)]
        shift = (1 - q) * (-500 if left else 500)
        layer = warp(panel, [(x + shift, y + bob) for x, y in quad])
        light(im, glow(layer, acc, 30, 0.8).crop((86, 86, 86 + W, 86 + H)), 0.55 * q)
        put(im, layer, 0, 0, alpha=q, anchor="lt")
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 59
@reg(59, "定格變相框", ONE, params("", 相框字="這一刻 收藏起來", 定格秒="0.8", 傾斜="6"), 3.5)
def e59(c):
    pics = Pics(c)
    hold = c.num("定格秒")
    note = text(c["相框字"], 54, "#3A2E24", "kai", max_w=620) if c["相框字"].strip() else None
    cache = {}

    def frame(t):
        if t < hold:
            return say(zoom(pics.get(0, t), 1.0 + 0.04 * seg(t, 0, hold)), c, t)
        if not cache:
            shot = pics.get(0, hold)
            back_ = blur(shot, 30).crop((62, 62, 62 + W, 62 + H))
            back_.alpha_composite(new(color=(15, 10, 8, 90)))
            card = new(W + 60, H + (300 if note else 60), "#FFFFFF")
            card.alpha_composite(shot, (30, 30))
            if note:
                put(card, note.resize((int(note.width * 1.7), int(note.height * 1.7)), LANCZOS),
                    card.width / 2, H + 165)
            cache.update(shot=shot, back=back_, card=card)
        q = out3(seg(t, hold, hold + 0.55))
        im = cache["back"].copy()
        sc = lerp(1.06, 0.56, q) + 0.015 * seg(t, hold + 0.55, c.D)
        angle = -c.num("傾斜") * q
        y = lerp(960, 920, q)
        small = cache["card"].resize((int(cache["card"].width * sc), int(cache["card"].height * sc)), BILINEAR)
        sweep = seg(t, hold + 0.9, hold + 1.7)
        if 0 < sweep < 1:
            small = band(small, lerp(-0.4, 1.4, sweep), 0.09, "#FFFFFF", 0.75, 0.6)
        shadow(im, small, 540, y, 36, 0.55 * q, 0, 30, angle=angle)
        put(im, small, 540, y, angle=angle)
        flash(im, 0.95 * (1 - seg(t, hold, hold + 0.22)))
        return say(im, c, t, hold + 0.6)

    return frame


# ---------------------------------------------------------------- 60
@reg(60, "唱片播放器", ONE, params("", 英文標題="ALWAYS\nTOGETHER", 歌名="夜晚燈火", 小字="我的電台", 底色="#F4F1EC"), 4.0)
def e60(c):
    pics = Pics(c)
    base_color = c["底色"]
    title = text(c["英文標題"], 92, "#23201D", face(c["英文標題"], "georgia", "serif"), gap=0.0, align="left", max_w=520)
    song = text(c["歌名"], 66, "#23201D", wght=900, max_w=700)
    small = text(c["小字"], 36, "#6E675F", wght=600, spacing=4, max_w=700)
    d_ = 600
    vinyl = disc(d_, "#141416")
    draw = ImageDraw.Draw(vinyl)
    for r in range(175, 292, 9):
        draw.ellipse([d_ / 2 - r, d_ / 2 - r, d_ / 2 + r, d_ / 2 + r], outline=(70, 70, 76, 150), width=2)
    shine = new(d_, d_)
    ImageDraw.Draw(shine).pieslice([0, 0, d_, d_], 200, 235, fill=(255, 255, 255, 34))
    ImageDraw.Draw(shine).pieslice([0, 0, d_, d_], 20, 55, fill=(255, 255, 255, 26))
    shine = mask_with(shine, disc(d_))

    def frame(t):
        shot = pics.get(0, t)
        im = new(color=base_color)
        photo = zoom(shot, 1.04 + 0.05 * seg(t, 0, c.D)).crop((0, 160, W, 1460)).resize((900, 1083), BILINEAR)
        ramp = np.clip(np.linspace(0, 1, 900) / 0.38, 0, 1)
        photo.putalpha(Image.fromarray((np.tile(ramp, (1083, 1)) * 255).astype(np.uint8)))
        im.alpha_composite(photo, (180, 170))
        q = out3(seg(t, 0.15, 0.75))
        put(im, new(W, 330, "#8C8883B0"), -W * (1 - q), 930, anchor="lm")
        centre = circle(shot.crop((0, 200, W, 1280)), 330)
        record = vinyl.copy()
        put(record, centre.rotate(-t * 75, BICUBIC), d_ / 2, d_ / 2)
        put(record, disc(26, base_color), d_ / 2, d_ / 2)
        record.alpha_composite(shine)
        x = lerp(-360, 340, q)
        shadow(im, record, x, 930, 28, 0.45)
        put(im, record, x, 930)
        a = out3(seg(t, 0.5, 1.0))
        put(im, title, 70, 250 - 40 * (1 - a), alpha=a, anchor="lt")
        put(im, song, 540, 1420, alpha=a)
        put(im, small, 540, 1495, alpha=a)
        bar = new(W, 220)
        pen = ImageDraw.Draw(bar)
        p = seg(t, 0, c.D) * 0.5 + 0.2
        pen.rounded_rectangle([150, 20, 930, 30], 5, fill=(60, 55, 50, 80))
        pen.rounded_rectangle([150, 20, 150 + 780 * p, 30], 5, fill=rgb("#23201D"))
        pen.ellipse([150 + 780 * p - 14, 11, 150 + 780 * p + 14, 39], fill=rgb("#23201D"))
        ink = rgb("#23201D")
        for x0, sign in ((350, -1), (730, 1)):
            pen.polygon([(x0 - 24 * sign, 90), (x0 + 12 * sign, 112), (x0 - 24 * sign, 134)], fill=ink)
            pen.rectangle([x0 + 18 * sign - 5, 90, x0 + 18 * sign + 5, 134], fill=ink)
        pen.ellipse([482, 54, 598, 170], fill=ink)
        for bx in (518, 548):
            pen.rounded_rectangle([bx, 86, bx + 15, 138], 4, fill=rgb(base_color))
        put(im, bar, 0, 1560, alpha=a, anchor="lt")
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 61
@reg(61, "圓光匹配換場", TWO, params("", 圓心="540,900", 光色="#FFFDF6"), 1.8)
def e61(c):
    pics = Pics(c)
    cx, cy = (float(v) for v in c["圓心"].replace("，", ",").split(","))
    color = c["光色"]
    far = math.hypot(max(cx, W - cx), max(cy, H - cy)) + 120

    def disc_layer(r):
        s = 4
        yy, xx = np.mgrid[0:H // s, 0:W // s].astype(np.float32) * s
        a = np.clip((r - np.hypot(xx - cx, yy - cy)) / 90 + 0.5, 0, 1)
        return solid(Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), BILINEAR), color)

    def frame(t):
        p = t / c.D
        if p < 0.5:
            q = seg(p, 0.12, 0.5)
            im = zoom(pics.get(0, t), 1 + 0.35 * q * q, cx, cy)
            if q > 0:
                im.alpha_composite(disc_layer(30 + (far - 30) * q ** 2.2))
        else:
            q = seg(p, 0.52, 0.9)
            im = zoom(pics.get(1, t), 1.35 - 0.35 * out3(q), cx, cy)
            if q < 1:
                im.alpha_composite(disc_layer(far * (1 - out3(q))))
        return say(im, c, t, c.D * 0.75)

    return frame


# ---------------------------------------------------------------- 62
@reg(62, "大字鏤空掃場", TWO, params("", 大字="好運到", 斜角="28"), 3.0)
def e62(c):
    pics = Pics(c)
    word = text(c["大字"], 560, "#FFFFFF", wght=900)
    slope = math.tan(math.radians(c.num("斜角")))

    def frame(t):
        a = zoom(pics.get(0, t), 1.0 + 0.05 * seg(t, 0, c.D))
        b = zoom(pics.get(1, t), 1.12 - 0.12 * seg(t, 0.2, c.D))
        p = seg(t, 0.15, 2.1)
        mask = Image.new("L", (W, H), 0)
        x = int(lerp(W + 40, -word.width - 40, p))
        mask.paste(word.getchannel("A"), (x, 860 - word.height // 2), word.getchannel("A"))
        im = a.copy()
        if 0 < p < 1:
            im.alpha_composite(solid(outline_of(mask, 24).point(lambda v: int(v * 0.8)), "#000000"))
            im.alpha_composite(solid(outline_of(mask, 9), "#FFFFFF"))
        im.paste(b, (0, 0), mask)
        q = seg(t, 1.75, 2.55)
        if q > 0:
            edge = lerp(W + H * slope / 2 + 40, -H * slope / 2 - 40, inout(q))
            wipe = Image.new("L", (W, H), 0)
            top, bottom = edge + H * slope / 2, edge - H * slope / 2
            ImageDraw.Draw(wipe).polygon([(top, 0), (W + H, 0), (W + H, H), (bottom, H)], fill=255)
            im.paste(b, (0, 0), wipe)
            if q < 1:
                ImageDraw.Draw(im).line([(top, 0), (bottom, H)], fill=rgb("#FFFFFF"), width=14)
        return say(im, c, t, 2.5)

    return frame


# ---------------------------------------------------------------- 63
@reg(63, "撕紙分塊拼貼", ONE, params("", 標題="", 節拍="0.55", 底色="#15110E"), 3.5)
def e63(c):
    pics = Pics(c)
    beat = c.num("節拍")
    rng = np.random.default_rng(11)

    def edge(y0, lift):
        xs = np.linspace(-40, W + 40, 46)
        ys = y0 + lift * np.sin(xs / 260 + y0) + rng.uniform(-26, 26, xs.size)
        return list(zip(xs.tolist(), ys.tolist()))

    e1, e2 = edge(720, 70), edge(1270, 90)
    shapes = [[(-40, -40), (W + 40, -40)] + e1[::-1], e1 + e2[::-1], e2 + [(W + 40, H + 40), (-40, H + 40)]]
    masks = []
    for poly in shapes:
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        masks.append(m)
    rims = [outline_of(m, 15) for m in masks]
    moves = [(-W, 0), (0, -900), (0, 900)]
    title = text(c["標題"], 190, "#FFFFFF", "kai", stroke=10, stroke_fill="#1B1512", max_w=980) if c["標題"].strip() else None
    cache = {}

    def piece(i, shot):
        layer = solid(rims[i], CREAM)
        layer.paste(shot, (0, 0), masks[i])
        return layer

    def frame(t):
        shot = pics.get(0, t)
        im = new(color=c["底色"])
        still = not c.src(0).is_video
        for i, (dx, dy) in enumerate(moves):
            q = seg(t, 0.2 + i * beat, 0.2 + i * beat + 0.38)
            if q <= 0:
                continue
            if still:
                cache.setdefault(i, piece(i, shot))
                layer = cache[i]
            else:
                layer = piece(i, shot)
            k = 1 - back(q, 1.2)
            if q < 1:
                shadow(im, layer.reduce(1), 540 + dx * k, 960 + dy * k, 24, 0.35)
            put(im, layer, 540 + dx * k, 960 + dy * k)
        done = 0.2 + 2 * beat + 0.7
        q = seg(t, done, done + 0.3)
        if q > 0:
            put(im, zoom(shot, 1 + 0.06 * seg(t, done, c.D)), 0, 0, alpha=q, anchor="lt")
            flash(im, 0.6 * (1 - seg(t, done, done + 0.25)))
        if title is not None:
            a = out3(seg(t, done + 0.15, done + 0.55))
            put(im, title, 540, 1060, lerp(1.35, 1, a), a)
        return say(im, c, t, done)

    return frame


# ---------------------------------------------------------------- 64
@reg(64, "水波圓擴散卡點", MANY, params("", 節拍="1.0", 圓心="300,700;800,1250;540,960;820,560"), 4.0)
def e64(c):
    pics = Pics(c)
    beat = c.num("節拍")
    centres = [tuple(float(v) for v in p.split(",")) for p in c["圓心"].split(";") if p.strip()]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def frame(t):
        k = int(t / beat)
        p = clamp((t / beat - k) / 0.8)
        under = np.asarray(zoom(pics.get(k, t), 1.04).convert("RGB"))
        over = np.asarray(zoom(pics.get(k + 1, t), 1.04).convert("RGB"))
        cx, cy = centres[k % len(centres)]
        far = math.hypot(max(cx, W - cx), max(cy, H - cy)) + 160
        r = far * inout(p)
        dx, dy = xx - cx, yy - cy
        d = np.sqrt(dx * dx + dy * dy) + 1e-3
        out = np.where((d < r)[..., None], over, under)
        if 0.001 < p < 0.999:
            ring = np.clip(1 - np.abs(d - r) / 120, 0, 1)
            ys, xs = np.nonzero(ring)
            w_ = ring[ys, xs]
            push = np.sin((d[ys, xs] - r) / 26) * 55 * w_
            sx = np.clip(xs + dx[ys, xs] / d[ys, xs] * push, 0, W - 1).astype(np.intp)
            sy = np.clip(ys + dy[ys, xs] / d[ys, xs] * push, 0, H - 1).astype(np.intp)
            src = np.where((d[ys, xs] < r)[:, None], over[sy, sx], under[sy, sx]).astype(np.float32)
            rim = np.clip(1 - np.abs(d[ys, xs] - r) / 14, 0, 1) * 0.7
            soft = w_ * 0.16
            lit = src + (255 - src) * np.clip(rim + soft, 0, 1)[:, None]
            out = out.copy()
            out[ys, xs] = lit.astype(np.uint8)
        im = Image.fromarray(out.astype(np.uint8)).convert("RGBA")
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 65
@reg(65, "起霧玻璃擦出", ONE, params("", 標題="夏日之旅", 筆刷寬="230"), 3.8)
def e65(c):
    pics = Pics(c)
    rng = np.random.default_rng(7)
    drops = new()
    pen = ImageDraw.Draw(drops)
    for _ in range(520):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(3, 13) if rng.random() > 0.05 else rng.uniform(16, 30)
        pen.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 28), outline=(20, 30, 40, 70), width=2)
        pen.ellipse([x - r * 0.45, y - r * 0.55, x - r * 0.05, y - r * 0.15], fill=(255, 255, 255, 190))
    pts = [(80, 760), (1000, 640), (120, 1010), (990, 900), (100, 1250), (1000, 1150), (200, 1420)]
    path = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for k in range(24):
            path.append((lerp(x0, x1, k / 24), lerp(y0, y1, k / 24) + math.sin(k / 3.8) * 18))
    width = int(c.num("筆刷寬"))
    title = (text(c["標題"], 170, "#FFFFFF", face(c["標題"], "italic", "kai"), stroke=3, stroke_fill="#FFFFFF", max_w=960)
             if c["標題"].strip() else None)
    cache = {}

    def frame(t):
        shot = pics.get(0, t)
        if c.src(0).is_video or "fog" not in cache:
            fog = blur(shot.resize((270, 480), BILINEAR), 6).crop((14, 14, 284, 494)).resize((W, H), BILINEAR)
            fog.alpha_composite(new(color=(214, 225, 232, 105)))
            fog.alpha_composite(drops)
            cache["fog"] = fog
        p = inout(seg(t, 0.35, 2.7))
        small = Image.new("L", (W // 4, H // 4), 0)
        upto = int(p * len(path))
        draw = ImageDraw.Draw(small)
        for x, y in path[:upto]:
            r = width / 8
            draw.ellipse([x / 4 - r, y / 4 - r, x / 4 + r, y / 4 + r], fill=255)
        mask = small.filter(ImageFilter.GaussianBlur(3)).resize((W, H), BILINEAR)
        im = cache["fog"].copy()
        im.paste(shot, (0, 0), mask)
        q = seg(t, 2.75, 3.35)
        if q > 0:
            put(im, shot, 0, 0, alpha=inout(q), anchor="lt")
        if title is not None:
            a = seg(t, 0.8, 2.2)
            if a > 0:
                put(im, glow(title, "#000000", 18, 1.2), 540, 560, alpha=a * 0.6)
                put(im, reveal(title, a, 0.12), 540, 560)
        return say(im, c, t, 2.9)

    return frame


# ---------------------------------------------------------------- 66
@reg(66, "定格出場名牌", "必要：人物影片或照片",
     {"名字": "講者名", "介紹": "頭銜｜一句話介紹", "定格秒": "0.8", "字幕": "", "重點色": "#E8C27A", "起點": "0"}, 3.5)
def e66(c):
    pics = Pics(c)
    hold = c.num("定格秒")
    name = text(c["名字"], 150, "#2A1A10", "kai", max_w=640)
    intro = text(c["介紹"], 64, "#FFFFFF", wght=800, stroke=6, stroke_fill="#1B1512", max_w=860)
    rng = np.random.default_rng(5)
    bar = new(900, 300)
    pen = ImageDraw.Draw(bar)
    for _ in range(46):
        y = rng.uniform(55, 245)
        x0, x1 = rng.uniform(0, 110), rng.uniform(700, 900)
        h = rng.uniform(8, 30)
        pen.polygon([(x0, y), (x1, y - 26), (x1 - 30, y - 26 + h), (x0 + 20, y + h)], fill=rgb(c["重點色"], 215))
    pen.polygon([(70, 85), (790, 55), (760, 215), (95, 245)], fill=rgb(c["重點色"]))
    cache = {}

    def frame(t):
        if t < hold:
            return pics.get(0, t).copy()
        if not cache:
            shot = pics.get(0, hold)
            mask = matting.matte(shot)
            back_ = blur(shot, 22).crop((46, 46, 46 + W, 46 + H))
            back_.alpha_composite(new(color=(8, 10, 24, 105)))
            who = solid(outline_of(mask, 18), "#FFFFFF")
            person = shot.copy()
            person.putalpha(mask)
            who.alpha_composite(person)
            cache.update(back=back_, who=who)
        q = out3(seg(t, hold, hold + 0.4))
        im = cache["back"].copy()
        sc = lerp(1.0, 1.07, q) + 0.02 * seg(t, hold + 0.4, c.D)
        shadow(im, cache["who"].resize((540, 960), BILINEAR), 540, 960, 18, 0.35 * q, 18, 10, 2 * sc)
        put(im, cache["who"], 540, 960, sc)
        a = out3(seg(t, hold + 0.3, hold + 0.7))
        put(im, bar, lerp(-960, -30, a), 1260, anchor="lm")
        b = out3(seg(t, hold + 0.55, hold + 0.9))
        put(im, name, 400, 1245, lerp(1.25, 1, b), b)
        put(im, intro, lerp(-200, 70, b), 1440, alpha=b, anchor="lm")
        flash(im, 0.9 * (1 - seg(t, hold, hold + 0.2)))
        if c["字幕"].strip():
            caption(im, c["字幕"], seg(t, hold + 0.9, hold + 1.2), c["重點色"])
        return im

    return frame


# ---------------------------------------------------------------- 67
@reg(67, "雙畫面節拍閃切", TWO, params("", 節拍="0.4"), 3.0)
def e67(c):
    pics = Pics(c)
    beat = c.num("節拍")

    def frame(t):
        k = int(t / beat)
        q = t / beat - k
        start = c.D * 0.25
        if t < start:
            show = 0
        elif t < c.D * 0.75:
            show = int((t - start) / (beat / 2)) % 2
        else:
            show = 1
        punch = 1.12 - 0.12 * out3(clamp(q * 2.5))
        im = zoom(pics.get(show, t), punch)
        if start <= t < c.D * 0.75:
            half = ((t - start) / (beat / 2)) % 1
            if half < 0.35:
                ghost = zoom(pics.get(1 - show, t), punch + 0.08)
                put(im, ghost, 0, 0, alpha=0.45 * (1 - half / 0.35), anchor="lt")
        flash(im, 0.75 * max(0.0, 1 - q * 5) if t > beat * 0.5 else 0)
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 68
@reg(68, "球面拼貼開場", MANY, params("", 四角字="心想事成", 弧度="0.22"), 3.2)
def e68(c):
    pics = Pics(c)
    cols, rows, tw, th = 5, 6, 220, 262
    gw, gh = cols * tw, rows * th
    tiles = [cover(pics.get(i), tw - 12, th - 12, 0.5, 0.35) for i in range(max(pics.n, 1))]
    order = np.random.default_rng(3).permutation(cols * rows)
    k = c.num("弧度")
    # 反向對照表：輸出像素要從平面拼貼的哪裡取色
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    u, v = xx / gw * 2 - 1, yy / gh * 2 - 1
    su = u / np.clip(1 - k * v * v, 0.4, 1)
    sv = v / np.clip(1 - k * u * u, 0.4, 1)
    inside = (np.abs(su) < 1) & (np.abs(sv) < 1)
    mx = np.clip((su + 1) / 2 * gw, 0, gw - 1).astype(np.intp)
    my = np.clip((sv + 1) / 2 * gh, 0, gh - 1).astype(np.intp)
    chars = list(c["四角字"])[:4]
    glyphs = [text(ch, 150, "#E3242B", "kai", stroke=6, stroke_fill="#FFE9B0") for ch in chars]
    spots = [(130, 250), (950, 250), (130, 1640), (950, 1640)]

    def frame(t):
        wall = new(gw, gh)
        for n, idx in enumerate(order):
            q = out3(seg(t, 0.05 + n * 0.045, 0.3 + n * 0.045))
            if q > 0:
                x, y = idx % cols, idx // cols
                put(wall, tiles[idx % len(tiles)], x * tw + tw / 2, y * th + th / 2, lerp(0.6, 1, q), q)
        arr = np.asarray(wall)[my, mx]
        arr = arr.copy()
        arr[~inside] = 0
        shade = np.clip(1.08 - 0.45 * (u * u + v * v) / 1.6, 0.4, 1.08)
        arr[..., :3] = np.clip(arr[..., :3] * shade[..., None], 0, 255)
        ball = Image.fromarray(arr, "RGBA")
        im = new(color="#0B0807")
        grow = seg(t, 2.1, 2.65)
        put(im, ball, 540, 950, lerp(0.88, 0.98, seg(t, 0, 2.1)) * lerp(1, 2.4, grow ** 2))
        for n, (g, (x, y)) in enumerate(zip(glyphs, spots)):
            a = out3(seg(t, 0.4 + n * 0.28, 0.75 + n * 0.28)) * (1 - grow)
            put(im, g, x, y, lerp(1.8, 1, a), a)
        if t > 2.45:
            put(im, zoom(pics.get(0, t), 1.25 - 0.25 * out3(seg(t, 2.45, c.D))), 0, 0, alpha=seg(t, 2.45, 2.7), anchor="lt")
        flash(im, 0.8 * (1 - abs(seg(t, 2.35, 2.75) * 2 - 1)) if 2.35 < t < 2.75 else 0)
        return say(im, c, t, 2.7)

    return frame


# ---------------------------------------------------------------- 69
@reg(69, "弧形銀幕輪播", MANY, params("", 英文="ONE BEAUTIFUL YEAR", 速度="430", 弧度="0.2"), 4.0)
def e69(c):
    pics = Pics(c)
    sw, sh = 900, 1000
    shots = [cover(pics.get(i), sw - 14, sh, 0.5, 0.4) for i in range(pics.n)]
    k = c.num("弧度")
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx - 540) / 540
    scale = 1 - k * (1 - u * u)  # 中間矮、兩邊高
    cy = 920
    sy = (yy - cy) / (scale * 1.12) + sh / 2
    inside = (sy >= 0) & (sy < sh - 1)
    sy = np.clip(sy, 0, sh - 1).astype(np.intp)
    sx = xx.astype(np.intp)
    title = (text(c["英文"], 62, "#FFFFFF", face(c["英文"], "georgia", "serif"), spacing=6, max_w=960)
             if c["英文"].strip() else None)

    def frame(t):
        offset = t * c.num("速度")
        row = new(W, sh, "#000000")
        first = int((offset - 90) // sw)
        for n in range(first, first + 4):
            x = int(n * sw - offset + 90)
            if -sw < x < W:
                put(row, shots[n % len(shots)], x, 0, anchor="lt")
        arr = np.asarray(row)[sy, sx].copy()
        arr[~inside] = (0, 0, 0, 255)
        im = Image.fromarray(arr, "RGBA")
        if title is not None:
            a = out3(seg(t, 0.3, 0.9))
            put(im, title, 540, 1630 + 30 * (1 - a), alpha=a)
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 70
@reg(70, "雙層書法字", ONE, params("", 詞="春暖花開,平安順遂,心想事成", 節拍="1.2", 字高度="1080"), 3.8)
def e70(c):
    pics = Pics(c)
    words = c.items("詞")
    beat = c.num("節拍")
    big = [text(w, 460, c["重點色"], "kai", stroke=4, stroke_fill=c["重點色"], max_w=1060) for w in words]
    small = [text(w, 150, "#FFFFFF", "kai", spacing=10, stroke=7, stroke_fill="#1B1512", max_w=900) for w in words]
    y = c.num("字高度")

    def frame(t):
        im = zoom(pics.get(0, t), 1.02 + 0.05 * seg(t, 0, c.D))
        im.alpha_composite(new(color=(10, 6, 4, 55)))
        k = min(int(t / beat), len(words) - 1)
        local = t - k * beat
        a = out3(seg(local, 0.0, 0.4))
        out = 1 - seg(local, beat - 0.18, beat) if k < len(words) - 1 else 1
        put(im, big[k], 540, y - 40, lerp(1.3, 1.0, a) + 0.05 * seg(local, 0.4, beat), 0.46 * a * out)
        b = out3(seg(local, 0.12, 0.46))
        put(im, small[k], 540, y + 70 * (1 - b), alpha=b * out, soft=(1 - b) * 12)
        return say(im, c, t)

    return frame
