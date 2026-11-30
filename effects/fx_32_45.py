"""效果 32–45：段落型特效，一段一個。

字幕欄位用方括號標重點字，例如「超過[500萬]個」；留空就不放字幕。
"""
import re

from fxcore import *
from layout import ACCENT, CAPTION_Y, backdrop, caption, cover_title, glass, pill, rich, stamp, tile


def cap(im, c, t, start=0.15):
    if c["字幕"].strip():
        caption(im, c["字幕"], seg(t, start, start + 0.3), c["重點色"])


def params(**kw):
    return {**kw, "重點色": ACCENT}


def stage(c, t):
    """真人段落的底與主角：回傳（背景, 主角圖層或 None）。

    綠幕或去背素材：主角靠下置中，第 2 個素材當背景。一般照片或影片：整張鋪滿當背景。
    """
    src = c.src(0)
    if src is None:
        return backdrop(t, c["重點色"]), None
    f = src.at(t)
    if not (src.keyed or is_cutout(f)):
        return cover(f, W, H), None
    bg = cover(c.srcs[1].at(t), W, H) if len(c.srcs) > 1 else backdrop(t, c["重點色"])
    s = min(1120 / f.width, 1290 / f.height)
    return bg, f.resize((max(1, int(f.width * s)), max(1, int(f.height * s))), BILINEAR)


def front(im, who, t):
    if who is not None:
        put(im, who, 540, H + 4, 1 + 0.025 * min(t / 4, 1), anchor="mb")


def magnifier(color="#FFFFFF", d_=46):
    def fn(d, s):
        d.ellipse([3 * s, 3 * s, 31 * s, 31 * s], outline=rgb(color), width=4 * s)
        d.line([28 * s, 28 * s, 43 * s, 43 * s], rgb(color), 5 * s)

    return aa(d_, d_, fn)


def link_icon(color="#FFFFFF"):
    ring = box(34, 18, 9, None, color, 4)
    im = new(60, 40)
    put(im, ring, 21, 20)
    put(im, ring, 39, 20)
    return im.rotate(38, BICUBIC, expand=True)


def check_icon(done, accent):
    im = disc(56, accent) if done else disc(56, "#00000000", "#E6E9EC", 3)

    def fn(d, s):
        if done:
            d.line([(15 * s, 29 * s), (24 * s, 39 * s), (42 * s, 18 * s)], rgb("#07140C"), 6 * s, joint="curve")
        else:
            d.line([28 * s, 14 * s, 28 * s, 38 * s], rgb("#E6E9EC"), 4 * s)
            d.line([(18 * s, 29 * s), (28 * s, 40 * s), (38 * s, 29 * s)], rgb("#E6E9EC"), 4 * s, joint="curve")

    im.alpha_composite(aa(56, 56, fn))
    return im


def bars(w, h, seed, color="#E8ECEF", gap=12, phase=0.0, p=1.0):
    """聲波長條。"""
    vals = np.random.default_rng(seed).random(max(int(w / gap), 1))

    def fn(d, s):
        n = len(vals)
        for k, v in enumerate(vals):
            if k / n > p:
                break
            env = 0.35 + 0.65 * abs(math.sin(k * 0.23 + seed))
            hh = max(3, h * v * env * (0.82 + 0.18 * math.sin(phase * 7 + k)))
            d.rounded_rectangle([k * gap * s, (h - hh) / 2 * s, (k * gap + gap * 0.5) * s, (h + hh) / 2 * s], 3 * s, rgb(color))

    return aa(w, h, fn)


@effect(32, "封面框開場", "必要：主角（綠幕影片或去背圖；一般照片會整張鋪底），第 2 個可放背景",
        params(引言="用AI來剪片", 主標="必裝這3個", 牌數="3", 字幕="這[三樣]一定要裝起來", 方塊閃入="是"), 3.2)
def e32(c):
    n = max(0, min(3, int(c.num("牌數"))))
    tiles = [tile(f"{i + 1:02d}", c["重點色"], i + 2) for i in range(n)]
    spots = [(905, 760, 5), (910, 1010, -3), (170, 860, -6)]
    flash = flash_blocks(c["重點色"])

    def frame(t):
        im, who = stage(c, t)
        cover_title(im, c["引言"], c["主標"], seg(t, 0, 0.35) + 0.6)
        front(im, who, t)
        for i, tl in enumerate(tiles):
            q = seg(t, 1.1 + i * 0.28, 1.45 + i * 0.28)
            if q <= 0:
                continue
            x, y, ang = spots[i]
            y += math.sin(t * 2.4 + i * 2) * 9
            sc = lerp(0.4, 1.0, back(q, 2.0))
            shadow(im, tl, x, y, 20, 0.5 * q, scale=sc, angle=ang)
            put(im, tl, x, y, sc, q, ang, soft=(1 - q) * 8)
        cap(im, c, t)
        if c["方塊閃入"] == "是" and t < 0.22:
            flash(im, t / 0.22)
        return im

    return frame


@effect(33, "大序號段落卡", "選用：1 張圖（放進網頁視窗）",
        params(序號字="第一個", 名稱="商品名", 大序號="01", 網址="example.com", 字幕="第一個 [商品名]"), 2.5)
def e33(c):
    acc = c["重點色"]
    big = text(c["大序號"], 470, "#00000000", "num", 700, stroke=3, stroke_fill=rgb(acc, 90))
    win = box(830, 590, 34, "#F3F4F5")
    d = ImageDraw.Draw(win)
    d.rectangle([0, 78, 830, 80], rgb("#D5D8DC"))
    for k in range(3):
        d.ellipse([30 + k * 34, 30, 50 + k * 34, 50], rgb("#9AA0A6"))
    put(win, box(560, 46, 23, "#E2E5E8"), 450, 40)
    put(win, text(c["網址"], 26, "#33383D", wght=500, max_w=520), 450, 40)
    if not c.src():
        for k, w_ in enumerate((620, 700, 520, 660, 430)):
            put(win, box(w_, 30 if k == 0 else 20, 10, "#B9BEC4" if k == 0 else "#D3D7DB"), 60, 150 + k * 82, anchor="lm")

    def frame(t):
        im = backdrop(t, acc)
        a = out3(seg(t, 0, 0.5))
        put(im, big, 1050 + (1 - a) * 160, 400, alpha=a, anchor="rm")
        stamp(im, text(c["序號字"], 62, wght=300), 540, 365, seg(t, 0.02, 0.35))
        stamp(im, text(c["名稱"], 160, wght=900, max_w=880), 540, 505, seg(t, 0.12, 0.5), 22)
        w_ = win.copy()
        if c.src():
            pic = c.src().at(t)
            put(w_, contain(pic, 760, 470) if is_cutout(pic) else cover(pic, 794, 484), 415, 335)
        q = out3(seg(t, 0.2, 0.7))
        sc = lerp(0.9, 1.0, q) + 0.035 * seg(t, 0.7, c.D)
        shadow(im, w_, 540, 945 + (1 - q) * 90, 34, 0.5 * q, scale=sc)
        put(im, w_, 540, 945 + (1 - q) * 90, sc, q, soft=(1 - q) * 14)
        cap(im, c, t)
        return im

    return frame


@effect(34, "累加數字卡", "不需素材",
        params(上字="超過", 數字="500", 單位="萬+", 下字="開放授權的音頻", 來源="", 起始="468", 字幕="超過[500萬]個"), 2.5)
def e34(c):
    end, start = c.num("數字"), c.num("起始")
    dec = len(str(c["數字"]).split(".")[1]) if "." in str(c["數字"]) else 0
    strip = bars(1300, 90, 5, "#9AA3A0", 14)

    def frame(t):
        im = backdrop(t, c["重點色"])
        for y, sp, al in ((480, -70, 0.35), (1160, 60, 0.28)):
            put(im, strip, 540 + sp * (t - c.D / 2), y, alpha=al * seg(t, 0, 0.5))
        q = out3(seg(t, 0, 0.45))
        glass(im, 150 + 30 * (1 - q), 560 + 60 * (1 - q), 930 - 30 * (1 - q), 1100 + 30 * (1 - q))
        stamp(im, text(c["上字"], 66, wght=400, max_w=680), 540, 650, seg(t, 0.05, 0.4))
        val = lerp(start, end, out3(seg(t, 0.15, 1.2)))
        num = recolor(text(f"{val:.{dec}f}{c['單位']}", 190, wght=900, max_w=700),
                      [(0, "#FFFFFF"), (0.55, "#FFFFFF"), (1, "#B9BEC4")])
        stamp(im, num, 540, 800, seg(t, 0.1, 0.5), 24)
        stamp(im, text(c["下字"], 74, wght=500, max_w=690), 540, 950, seg(t, 0.8, 1.15))
        if c["來源"]:
            stamp(im, text(c["來源"], 30, "#B6BCC2", wght=500, max_w=690), 540, 1045, seg(t, 1.1, 1.4), 6)
        cap(im, c, t)
        return im

    return frame


@effect(35, "搜尋清單勾選", "選用：每列縮圖（最多 4 張）",
        params(搜尋字="商品", 分類="可商用", 項目="商品一,商品二,商品三,商品四", 標籤="新,熱,新,熱", 勾幾個="2",
               字幕="可以自己[下載]"), 2.8)
def e35(c):
    acc = c["重點色"]
    items, tags = c.items("項目")[:4], c.items("標籤")
    done_n = int(c.num("勾幾個"))
    thumbs = []
    for i in range(len(items)):
        base = gradient(104, 104, [(0, "#F4F6F7"), (1, "#7E858C")])
        if c.srcs:
            base = new(104, 104, "#2B2F33")
            pic = c.still(i)
            put(base, contain(pic, 100, 100) if is_cutout(pic) else cover(pic, 104, 104), 52, 52)
        thumbs.append(rounded(base, 18))

    def frame(t):
        im = backdrop(t, acc)
        q = out3(seg(t, 0, 0.4))
        glass(im, 125, 330 + 60 * (1 - q), 955, 1215)
        bar = box(750, 92, 46, "#0F1113D8", "#FFFFFF66", 2)
        put(bar, magnifier(), 56, 46)
        n = int(len(c["搜尋字"]) * seg(t, 0.15, 0.7) + 0.001)
        x = 100
        if n:
            typed = text(c["搜尋字"][:n], 46, wght=700, max_w=580)
            put(bar, typed, x, 46, anchor="lm")
            x += typed.width
        if int(t * 3) % 2 == 0:
            ImageDraw.Draw(bar).rectangle([x + 4, 22, x + 9, 70], rgb(acc))
        put(im, bar, 540, 420, alpha=q)
        if c["分類"]:
            tx = text(c["分類"], 30, "#07140C", wght=800)
            chip = box(tx.width + 36, 50, 25, acc)
            put(chip, tx, chip.width / 2, 25)
            put(im, chip, 168, 520, alpha=seg(t, 0.5, 0.75), anchor="lm")
        for i, name in enumerate(items):
            r = out3(seg(t, 0.6 + i * 0.13, 0.95 + i * 0.13))
            if r <= 0:
                continue
            lit = i < done_n and t > 1.6 + i * 0.3
            row = box(750, 136, 26, "#2A3A30E0" if lit else "#1A1D20D8", acc if lit else "#FFFFFF2A", 2)
            put(row, thumbs[i], 68, 68)
            put(row, text(name, 42, wght=800, max_w=370), 145, 46, anchor="lm")
            put(row, bars(330, 34, i + 9, "#AEB5BB", 9), 145, 100, anchor="lm")
            if i < len(tags):
                tg = text(tags[i], 24, wght=700)
                b = box(tg.width + 28, 40, 20, "#00000000", "#FFFFFFAA", 2)
                put(b, tg, b.width / 2, 20)
                put(row, b, 590, 68)
            pop = back(seg(t, 1.6 + i * 0.3, 1.9 + i * 0.3), 3) if lit else 1
            put(row, check_icon(lit, acc), 690, 68, pop if lit else 1)
            put(im, row, 540, 640 + i * 150 + (1 - r) * 60, alpha=r, soft=(1 - r) * 8)
        cap(im, c, t, 0.3)
        return im

    return frame


@effect(36, "視窗聚攏", "選用：幾張圖（變成各個小視窗的畫面）",
        params(視窗數="5", 字幕="不用[一個一個]去找"), 2.2)
def e36(c):
    n = max(2, min(8, int(c.num("視窗數"))))
    spots = [(260, 600, -9), (790, 520, 6), (560, 780, -2), (300, 1000, 7), (800, 930, -7), (520, 470, 4),
             (200, 790, -4), (760, 1140, 5)]
    wins = []
    for i in range(n):
        w_ = box(330, 240, 22, "#1B1E21F0", "#FFFFFF66", 2)
        d = ImageDraw.Draw(w_)
        for k in range(3):
            d.ellipse([20 + k * 24, 18, 34 + k * 24, 32], rgb("#C9CED3"))
        put(w_, box(190, 22, 11, "#3A3F44"), 105, 25, anchor="lm")
        if c.srcs:
            pic = c.still(i)
            put(w_, contain(pic, 290, 170) if is_cutout(pic) else cover(pic, 298, 170), 165, 140)
        else:
            for k, wd in enumerate((270, 210, 250, 160)):
                put(w_, box(wd, 18, 9, "#C9CED3" if k == 0 else "#5C636A"), 28, 78 + k * 40, anchor="lm")
        wins.append(w_)

    def frame(t):
        im = backdrop(t, c["重點色"])
        for i, w_ in enumerate(wins):
            x, y, ang = spots[i]
            a = out3(seg(t, i * 0.07, 0.4 + i * 0.07))
            g = inout(seg(t, c.D * 0.5 + i * 0.05, c.D * 0.85 + i * 0.05))
            fx_ = lerp(x, 540, g) + math.sin(t * 2 + i) * 12 * (1 - g)
            fy_ = lerp(y, 820, g) + math.cos(t * 1.7 + i) * 10 * (1 - g)
            sc = lerp(1.35, 1.0, a) * lerp(1.0, 0.55 if i else 1.12, g)
            al = a * (1 - seg(g, 0.75, 1.0) if i else 1)
            shadow(im, w_, fx_, fy_, 22, 0.5 * al, scale=sc, angle=ang * (1 - g))
            put(im, w_, fx_, fy_, sc, al, ang * (1 - g), soft=(1 - a) * 12)
        first = wins[0]
        g = inout(seg(t, c.D * 0.5, c.D * 0.85))
        if g > 0.8:
            put(im, first, 540, 820, lerp(0.9, 1.25, seg(g, 0.8, 1)), seg(g, 0.8, 0.95))
        cap(im, c, t)
        return im

    return frame


def timeline_base(c, t, glass_to):
    q = out3(seg(t, 0, 0.45))
    glass(glass_to, 90, 520 + 60 * (1 - q), 990, 1080)
    return q


def timeline_tracks(c):
    tracks = new(900, 560)
    for i, name in enumerate(c.items("軌道")[:3]):
        y = 130 + i * 150
        put(tracks, text(name, 34, "#E8ECEF", wght=700, max_w=70), 55, y)
        put(tracks, box(770, 104, 16, "#00000055"), 105, y, anchor="lm")
    widths = (125, 160, 105, 130, 170)
    x = 112
    for i, w_ in enumerate(widths):
        if c.srcs:
            clip = rounded(cover(c.still(i), w_, 92), 14)
        else:
            shade = ("#ECEEF0", "#9BA1A7", "#5A6066", "#ECEEF0", "#8E949A")[i]
            clip = rounded(gradient(w_, 92, [(0, shade), (1, mix(shade, "#000000", 0.25))]), 14)
        put(tracks, clip, x, 130, anchor="lm")
        x += w_ + 12
    put(tracks, bars(750, 76, 31, "#AEB5BB", 8), 115, 280, anchor="lm")
    return tracks


@effect(37, "時間軸掃描標記", "選用：幾張圖或影片（當第一軌的畫面）",
        params(軌道="V1,A1,SFX", 標記數="4", 字幕="找到最[需要聲音]的地方"), 2.8)
def e37(c):
    tracks = timeline_tracks(c)
    n = max(1, min(6, int(c.num("標記數"))))
    xs = [lerp(260, 790, (i + 0.5) / n) for i in range(n)]
    acc = c["重點色"]

    def frame(t):
        im = backdrop(t, acc)
        q = timeline_base(c, t, im)
        put(im, tracks, 90, 520 + 60 * (1 - q), alpha=q, anchor="lt")
        head = lerp(205, 960, inout(seg(t, 0.35, c.D * 0.78)))
        d = ImageDraw.Draw(im)
        for i, x in enumerate(xs):
            sx = x + 90
            if head >= sx:
                t0 = 0.35 + (c.D * 0.78 - 0.35) * (sx - 205) / 755
                r = out3(seg(t, t0, t0 + 0.3))
                d.line([sx, 578, sx, lerp(578, 1040, r)], rgb(acc), 5)
                size = lerp(70, 28, r)
                mark = box(int(size), int(size), 6, acc).rotate(45, BICUBIC, expand=True)
                put(im, glow(mark, acc, 20, 1.2), sx, 565, alpha=0.9)
                put(im, mark, sx, 565)
        if head < 958:
            d = ImageDraw.Draw(im)
            d.rectangle([head - 3, 548, head + 3, 1048], rgb("#FFFFFF"))
            d.ellipse([head - 15, 535, head + 15, 565], rgb("#FFFFFF"))
        cap(im, c, t, 0.3)
        return im

    return frame


@effect(38, "素材飛上時間軸", "選用：幾張圖或影片（當第一軌的畫面）",
        params(軌道="V1,A1,SFX", 方塊字="咻,啵,咚,喀", 字幕="幫你完美地[加上去]"), 2.8)
def e38(c):
    tracks = timeline_tracks(c)
    acc = c["重點色"]
    names = c.items("方塊字")[:5]
    chips = []
    step = 720 / max(len(names), 1)
    for i, name in enumerate(names):
        w_ = int(min(150, step - 14))
        chip = box(w_, 94, 18, "#F1F3F4")
        put(chip, bars(w_ - 36, 36, i + 40, "#25292D", 10), w_ / 2, 32)
        put(chip, text(name, 30, "#16191C", wght=800, max_w=w_ - 16), w_ / 2, 70)
        chips.append(chip)

    def frame(t):
        im = backdrop(t, acc)
        q = timeline_base(c, t, im)
        put(im, tracks, 90, 520 + 60 * (1 - q), alpha=q, anchor="lt")
        d = ImageDraw.Draw(im)
        for i, chip in enumerate(chips):
            x = 205 + step * (i + 0.5)
            d.line([x, 578, x, 1040], rgb(acc), 4)
            d.polygon([(x, 548), (x + 16, 565), (x, 582), (x - 16, 565)], rgb(acc))
        for i, chip in enumerate(chips):
            p = seg(t, 0.4 + i * 0.35, 0.95 + i * 0.35)
            if p <= 0:
                continue
            x = 205 + step * (i + 0.5)
            sx, sy = x + (i - 1.5) * 90, 360
            k = inout(p)
            cx, cy = lerp(sx, x, k), lerp(sy, 950, k) - math.sin(k * math.pi) * 70
            sc = lerp(1.35, 1.0, k)
            land = seg(t, 0.95 + i * 0.35, 1.2 + i * 0.35)
            if 0 < land < 1:
                put(im, glow(chip, acc, 30, 1.4), cx, cy, sc, 1 - land)
            shadow(im, chip, cx, cy, 18, 0.5, scale=sc, angle=(1 - k) * 10)
            put(im, chip, cx, cy, sc, seg(p, 0, 0.25), (1 - k) * 10)
        cap(im, c, t, 0.3)
        return im

    return frame


@effect(39, "查無結果", "不需素材",
        params(搜尋字="對的聲音", 數字="0", 結果字="個結果", 字幕="它[找不到]對的聲音的時候"), 2.2)
def e39(c):
    acc = c["重點色"]

    def frame(t):
        im = backdrop(t, acc)
        q = out3(seg(t, 0, 0.4))
        glass(im, 170, 480 + 60 * (1 - q), 910, 1070)
        bar = box(640, 96, 48, "#0F1113D8", "#FFFFFF66", 2)
        put(bar, magnifier(), 58, 48)
        n = int(len(c["搜尋字"]) * seg(t, 0.1, 0.65) + 0.001)
        if n:
            put(bar, text(c["搜尋字"][:n], 46, wght=700, max_w=500), 105, 48, anchor="lm")
        put(im, bar, 540, 580, alpha=q)
        p = seg(t, 0.8, 1.15)
        if p > 0:
            shake = math.sin(t * 60) * 18 * (1 - seg(t, 1.0, 1.35))
            num = text(c["數字"], 190, acc, wght=900)
            rest = text(c["結果字"], 120, wght=900, max_w=480)
            line = new(num.width + rest.width + 8, max(num.height, rest.height))
            put(line, num, 0, line.height / 2, anchor="lm")
            put(line, rest, num.width + 8, line.height / 2 + 12, anchor="lm")
            put(im, glow(line, "#000000", 18, 1.2), 540 + shake, 810, lerp(1.35, 1, out3(p)), p * 0.7)
            put(im, line, 540 + shake, 810, lerp(1.35, 1, out3(p)), p, soft=(1 - p) * 12)
        d = ImageDraw.Draw(im)
        for k in range(int(28 * seg(t, 1.0, 1.5))):
            d.rectangle([250 + k * 21, 975, 262 + k * 21, 979], rgb("#C9CED3"))
        cap(im, c, t)
        return im

    return frame


@effect(40, "程式碼打字", "不需素材",
        params(檔名="sound.js", 程式="const whoosh = noise()\\n  .sweep(8000, 200)\\n  .fade(0.35)\\nconst pop = sine(880)\\n  .decay(0.08)\\nrender(whoosh, pop)",
               字幕="它可以自己用[code]"), 2.8)
def e40(c):
    acc = c["重點色"]
    lines = c["程式"].split("\n")[:9]
    total = sum(len(l) for l in lines)
    mono = font(38, "mono")
    h = 150 + 62 * len(lines)

    def frame(t):
        im = backdrop(t, acc)
        q = out3(seg(t, 0, 0.4))
        y0 = 820 - h / 2
        glass(im, 110, y0 + 60 * (1 - q), 970, y0 + h)
        d = ImageDraw.Draw(im)
        for k in range(3):
            d.ellipse([150 + k * 36, y0 + 32, 172 + k * 36, y0 + 54], rgb("#C9CED3"))
        put(im, text(c["檔名"], 32, "#C9CED3", wght=500), 290, y0 + 43, anchor="lm", alpha=q)
        left = int(total * seg(t, 0.25, c.D * 0.85))
        d = ImageDraw.Draw(im)
        for i, l in enumerate(lines):
            y = y0 + 120 + i * 62
            d.text((165, y), str(i + 1), font=mono, fill=rgb("#70777E"), anchor="mm")
            part = l[:max(left, 0)]
            x = 215
            for tok in re.split(r"(\.\w+)", part):
                if not tok:
                    continue
                f = mono if tok.isascii() else font(36, "sans", 600)
                d.text((x, y), tok, font=f, fill=rgb(acc if tok.startswith(".") else "#EDF0F2"), anchor="lm")
                x += f.getlength(tok)
            if 0 <= left <= len(l):
                d.rectangle([x + 3, y - 22, x + 9, y + 22], rgb(acc))
            left -= len(l)
        cap(im, c, t)
        return im

    return frame


@effect(41, "聲波生成方格", "不需素材",
        params(方塊字="咻,啵,咚,喀,滴,鈴", 字幕="適合的[音效]"), 2.8)
def e41(c):
    acc = c["重點色"]
    names = c.items("方塊字")[:6]

    def frame(t):
        im = backdrop(t, acc)
        wave = bars(840, 260, 77, "#F1F3F4", 18, t, inout(seg(t, 0, 1.0)))
        put(im, glow(wave, acc, 24, 0.7), 540, 530, alpha=0.7)
        put(im, wave, 540, 530)
        active = int(max(t - 1.2, 0) / 0.25)
        for i, name in enumerate(names):
            r = seg(t, 0.55 + i * 0.1, 0.9 + i * 0.1)
            if r <= 0:
                continue
            x, y = 250 + (i % 3) * 290, 860 + (i // 3) * 230
            lit = t > 1.2 and i == active % max(len(names), 1)
            b = box(260, 200, 30, "#203A2CE8" if lit else "#1A1D20E0", acc if lit else "#FFFFFF3A", 3)
            put(b, bars(196, 70, i + 60, "#F1F3F4", 14, t if lit else 0), 130, 76)
            put(b, text(name, 40, acc if lit else "#FFFFFF", wght=800, max_w=220), 34, 156, anchor="lm")
            if lit:
                put(im, glow(b, acc, 26, 0.8), x, y, 1.05, 0.8)
            put(im, b, x, y + (1 - out3(r)) * 70, 1.05 if lit else lerp(0.85, 1, out3(r)), r, soft=(1 - r) * 10)
        cap(im, c, t)
        return im

    return frame


@effect(42, "回顧標籤彈出", "必要：主角（綠幕影片或去背圖；一般照片會整張鋪底），第 2 個可放背景",
        params(標籤="商品一,商品二,商品三", 字幕="我已經幫你[整理好]"), 2.5)
def e42(c):
    acc = c["重點色"]
    made = []
    for i, name in enumerate(c.items("標籤")[:3]):
        base = pill(f"{i + 1:02d}", name, acc)
        wide = box(base.width + 70, base.height, 48, "#121315F0", "#FFFFFF66", 2)
        put(wide, base, 0, 0, anchor="lt")
        put(wide, link_icon(), wide.width - 52, 48)
        made.append(wide)
    spots = [(540, 380), (300, 520), (780, 545)]

    def frame(t):
        im, who = stage(c, t)
        for i, p_ in enumerate(made):
            q = seg(t, 0.2 + i * 0.35, 0.55 + i * 0.35)
            if q <= 0:
                continue
            x, y = spots[i]
            x = clamp(x, p_.width / 2 + 30, W - p_.width / 2 - 30)
            y += math.sin(t * 2.2 + i * 2) * 8
            sc = lerp(0.5, 1.0, back(q, 2.2))
            shadow(im, p_, x, y, 20, 0.5 * q, scale=sc)
            put(im, p_, x, y, sc, q, soft=(1 - q) * 8)
        front(im, who, t)
        cap(im, c, t)
        return im

    return frame


@effect(43, "留言輸入引導", "必要：主角（綠幕影片或去背圖；一般照片會整張鋪底），第 2 個可放背景",
        params(上字="留言", 關鍵字="好物", 按鈕="發布", 後續="我把[連結]發給你"), 3.2)
def e43(c):
    acc = c["重點色"]
    word = c["關鍵字"]

    def frame(t):
        im, who = stage(c, t)
        q = out3(seg(t, 0, 0.45))
        glass(im, 130, 360 + 50 * (1 - q), 950, 720)
        stamp(im, text(c["上字"], 66, wght=400, max_w=740), 540, 440, seg(t, 0.05, 0.4))
        stamp(im, text(word, 190, wght=900, max_w=760), 540, 590, seg(t, 0.8, 1.15), 24)
        front(im, who, t)
        swap = seg(t, c.D * 0.66, c.D * 0.66 + 0.3)
        if swap < 1:
            bar = box(850, 118, 59, "#101214E8", "#FFFFFF80", 2)
            av = mask_with(radial(76, 76, 26, 24, 70, "#FFFFFF", "#6E757C"), disc(76))
            put(bar, av, 62, 59)
            n = int(len(word) * seg(t, 0.55, 1.15) + 0.001)
            x = 122
            if n:
                typed = text(word[:n], 54, wght=800, max_w=420)
                put(bar, typed, x, 59, anchor="lm")
                x += typed.width
            if int(t * 3) % 2 == 0:
                ImageDraw.Draw(bar).rectangle([x + 5, 32, x + 10, 86], rgb(acc))
            btn = box(170, 82, 41, acc)
            put(btn, text(c["按鈕"], 38, "#07140C", wght=900, max_w=140), 85, 41)
            press = math.sin(seg(t, 1.35, 1.65) * math.pi)
            put(bar, btn, 748, 59, 1 - 0.2 * press)
            a = out3(seg(t, 0.2, 0.55))
            put(im, bar, 540, CAPTION_Y + (1 - a) * 90, alpha=a * (1 - swap))
        if swap > 0:
            line = rich(c["後續"], 60, acc)
            if line.width > 740:
                line = contain(line, 740, 120)
            b = box(line.width + 150, 118, 59, "#101214E8", "#FFFFFF80", 2)
            put(b, link_icon(), 62, 59)
            put(b, line, 112, 59, anchor="lm")
            put(im, b, 540, CAPTION_Y, lerp(0.8, 1, back(swap)), swap, soft=(1 - swap) * 8)
        return im

    return frame


def flash_blocks(accent):
    """方塊閃現：回傳 fn(畫面, 進度 0~1)。"""
    rng = np.random.default_rng(19)
    cell = 180
    cells = [(x, y) for y in range(0, H, cell) for x in range(0, W, cell)]
    picks = [(cells[i], accent if rng.random() < 0.3 else "#F3F4F5", rng.random())
             for i in rng.permutation(len(cells))[:30]]

    def draw(im, p):
        d = ImageDraw.Draw(im)
        for (x, y), col, ph in picks:
            if ph > p - 0.15 and (int(p * 6 + ph * 9) % 3):
                d.rectangle([x, y, x + cell - 1, y + cell - 1], rgb(col))

    return draw


def full_frame(c, i, t):
    if i < len(c.srcs):
        f = c.srcs[i].at(t)
        if c.srcs[i].keyed or is_cutout(f):
            im = backdrop(t, c["重點色"])
            put(im, contain(f, 940, 1300), 540, 960)
            return im
        return cover(f, W, H)
    return backdrop(t + i * 3, c["重點色"] if i == 0 else "#4C7BFF")


@effect(44, "方塊閃入轉場", "必要：前後兩段畫面（圖或影片）", {"重點色": ACCENT}, 1.5)
def e44(c):
    rng = np.random.default_rng(23)
    cell = 180
    cells = [(x, y) for y in range(0, H, cell) for x in range(0, W, cell)]
    order = rng.random(len(cells))
    kinds = rng.random(len(cells))

    def frame(t):
        mid = c.D / 2
        im = full_frame(c, 0 if t < mid else 1, t).copy()
        cover_p = seg(t, mid - 0.28, mid) if t < mid else 1 - seg(t, mid, mid + 0.28)
        d = ImageDraw.Draw(im)
        for (x, y), o, k in zip(cells, order, kinds):
            if cover_p > o * 0.96:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], rgb(c["重點色"] if k < 0.28 else "#F3F4F5"))
        return im

    return frame


@effect(45, "模糊推近換場", "必要：前後兩段畫面（圖或影片）", {"重點色": ACCENT}, 1.5)
def e45(c):
    def frame(t):
        mid = c.D / 2
        k = inout(seg(t, mid - 0.3, mid + 0.3))

        def shot(i, strength):
            im = full_frame(c, i, t)
            if strength <= 0.01:
                return im
            z = 1 + 0.28 * strength
            cw, ch = W / z, H / z
            small = im.convert("RGB").resize((W // 4, H // 4), BILINEAR,
                                              box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
            soft = small.filter(ImageFilter.GaussianBlur(14 * strength)).resize((W, H), BILINEAR)
            sharp = im.convert("RGB").resize((W, H), BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
            return Image.blend(sharp, soft, clamp(strength * 2.5)).convert("RGBA")

        up = seg(t, mid - 0.3, mid)
        down = 1 - seg(t, mid, mid + 0.3)
        if k <= 0:
            return shot(0, up)
        if k >= 1:
            return shot(1, down)
        return Image.blend(shot(0, up).convert("RGB"), shot(1, down).convert("RGB"), k).convert("RGBA")

    return frame
