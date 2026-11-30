"""效果 71–83：照片版面、卡點與換場，接 fx_58_70.py。"""
import math

from fxcore import *
from fx_58_70 import (GOLD, MANY, ONE, RED, TWO, Pics, flash, params, reg, say, solid, zoom)


def photo_card(shot, w, h, border=14, color="#FFFFFF"):
    card = new(w + border * 2, h + border * 2, color)
    card.alpha_composite(cover(shot, w, h, 0.5, 0.35), (border, border))
    return card


def smear(im, dx, dy, steps=7):
    """方向模糊：縮小後把位移的幾張疊平均。"""
    if abs(dx) + abs(dy) < 3:
        return im
    small = np.asarray(im.convert("RGB").resize((360, 640), BILINEAR), np.float32)
    acc = np.zeros_like(small)
    for k in range(steps):
        f = k / (steps - 1) - 0.5
        acc += np.roll(small, (int(round(dy * f / 3)), int(round(dx * f / 3))), (0, 1))
    return Image.fromarray((acc / steps).astype(np.uint8)).resize((W, H), BILINEAR).convert("RGBA")


# ---------------------------------------------------------------- 71
@reg(71, "左右搖晃卡點", MANY, params("", 節拍="0.5", 剪影秒="1.0", 幅度="14"), 4.0)
def e71(c):
    pics = Pics(c)
    beat, intro, swing = c.num("節拍"), c.num("剪影秒"), c.num("幅度")
    cache = {}

    def posed(shot, side, left):
        big = zoom(shot, 1.0).resize((1350, 2400), BILINEAR)
        out = new()
        put(out, big, 540 + side * 230 * left, 960, 1.0, angle=side * swing * left)
        return out

    def frame(t):
        if t < intro:
            if "sil" not in cache:
                gray = np.asarray(pics.get(0).convert("L"), np.float32) / 255
                halo = np.asarray(radial(W, H, 540, 760, 900, "#FFFFFF", "#000000", 1.4).convert("L"), np.float32) / 255
                dark = np.clip((gray - 0.62) * 1.6, 0, 1) * 0.5 + halo * np.clip(1.25 - gray * 1.1, 0, 1) * 0.12
                lit = np.clip(halo * (gray ** 1.8) * 1.35 + dark * 0.6, 0, 1)
                cache["sil"] = Image.fromarray((lit * 255).astype(np.uint8)).convert("RGBA")
            q = seg(t, 0, intro)
            im = zoom(cache["sil"], 1.0 + 0.1 * q)
            flash(im, 1 - seg(t, 0, 0.35), "#000000")
            return say(im, c, t)
        k = int((t - intro) / beat)
        q = clamp((t - intro - k * beat) / beat)
        side = 1 if k % 2 == 0 else -1
        left = (1 - out3(clamp(q * 1.6))) + 0.05
        shot = pics.get(k + 1 if pics.n > 1 else 0, t)
        im = new(color="#000000")
        speed = max(0.0, 1 - q * 2.2)
        im.alpha_composite(smear(posed(shot, side, left), side * 150 * speed, 0))
        flash(im, 0.55 * max(0.0, 1 - q * 5))
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 72
@reg(72, "黑白閃卡點", MANY, params("", 節拍="0.6", 載入字="LOADING"), 3.6)
def e72(c):
    pics = Pics(c)
    beat = c.num("節拍")
    word = text(c["載入字"], 42, "#FFFFFF", wght=700, spacing=10)

    def frame(t):
        k = int(t / beat)
        q = t / beat - k
        dark = k % 2 == 1
        im = zoom(pics.get(k // 1, t), 1.02 + 0.08 * q)
        gap = 0.42 if dark else 0.28
        if q < gap:
            im = new(color="#000000" if dark else "#FFFFFF")
            if dark:
                for n in range(12):
                    ang = n / 12 * math.tau
                    a = int(60 + 195 * ((n - int(t * 16)) % 12) / 11)
                    put(im, disc(20, (255, 255, 255, a)), 540 + 76 * math.cos(ang), 880 + 76 * math.sin(ang))
                put(im, word, 540, 1030)
        else:
            fade_out = 1 - seg(q, gap, gap + 0.28)
            flash(im, fade_out, "#000000" if dark else "#FFFFFF")
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 73
@reg(73, "黑底回顧快閃", MANY, params("", 金句="大家都只看結果,不看一路走來的過程", 換圖秒="0.24"), 3.8)
def e73(c):
    pics = Pics(c)
    each = c.num("換圖秒")
    lines = c.items("金句")
    quote = "「" + "\n".join(lines) + "」"
    total = len(quote)
    cards = [cover(pics.get(i), 700, 880, 0.5, 0.35) for i in range(pics.n)]

    def frame(t):
        im = new(color="#000000")
        k = int(t / each)
        q = t / each - k
        shot = cards[k % len(cards)]
        put(im, shot, 540, 800, 1.06 - 0.06 * out3(clamp(q * 2)))
        put(im, box(760, 940, 4, None, RED, 7), 540, 800)
        shown = int(seg(t, 0.35, c.D - 0.8) * total)
        if shown:
            part = quote[:shown]
            line = text(part, 72, "#FFFFFF", "serif", 700, spacing=3, align="left")
            full = text(quote, 72, "#FFFFFF", "serif", 700, spacing=3, align="left")
            scale = min(1.0, 940 / full.width)
            put(im, line, 540 - full.width * scale / 2, 1390, scale, anchor="lt")
        flash(im, 0.35 * max(0.0, 1 - q * 4))
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 74
@reg(74, "四角分屏卡點", "必要：1–5 張照片或影片（第 1 張當主畫面）", params("", 節拍="0.45"), 3.6)
def e74(c):
    pics = Pics(c)
    beat = c.num("節拍")
    spots = [(285, 520, -3), (795, 520, 3), (285, 1360, 3), (795, 1360, -3)]
    cache = {}

    def frame(t):
        im = zoom(pics.get(0, t), 1.02 + 0.06 * seg(t, 0, c.D))
        gone = seg(t, c.D - 0.75, c.D - 0.4)
        for n, (x, y, angle) in enumerate(spots):
            when = 0.5 + n * beat
            q = seg(t, when, when + 0.28)
            if q <= 0 or gone >= 1:
                continue
            index = n + 1 if pics.n > 1 else 0
            if pics.n > 1 and index >= pics.n:
                index = 1 + n % (pics.n - 1)
            if index not in cache or c.src(index).is_video:
                cache[index] = photo_card(zoom(pics.get(index, t), 1.0 if pics.n > 1 else 1.3 + 0.2 * n), 440, 590)
            card = cache[index]
            k = back(q, 2.0)
            out = inout(gone)
            px, py = lerp(x, 540, out), lerp(y, 940, out)
            sc = lerp(1.4, 1.0, k) * (1 - out)
            shadow(im, card, px, py, 22, 0.45 * q, scale=max(sc, 0.05), angle=angle)
            put(im, card, px, py, sc, q, angle)
            flash(im, 0.28 * max(0.0, 1 - (t - when) / 0.14) if t >= when else 0)
        flash(im, 0.7 * (1 - seg(t, c.D - 0.42, c.D - 0.2)) if t >= c.D - 0.42 else 0)
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 75
@reg(75, "小說封面字卡", "必要：1–2 張風景或場景照",
     params("", 開場句="有些路 走過才懂得珍惜", 標題="燈火長明,歲歲平安"), 4.5)
def e75(c):
    pics = Pics(c)
    titles = c.items("標題")
    opening = c["開場句"]
    sky = paper("#55575C", amp=9, seed=4)
    rng = np.random.default_rng(9)
    pen = ImageDraw.Draw(sky)
    for _ in range(260):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3.4)
        pen.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 255) if r > 2.6 else (205, 208, 214, 255))
    sky.alpha_composite(radial(W, H, 540, 960, 1150, "#00000000", "#000000B0", 1.6))
    heads = [text("\n".join(s), 250, "#FFFFFF", "kai", gap=0.0, stroke=3, stroke_fill="#FFFFFF") for s in titles]
    first = 1.8
    each = (c.D - first) / max(len(titles), 1)

    def frame(t):
        if t < first:
            im = zoom(sky, 1.0 + 0.06 * seg(t, 0, first))
            q = out3(seg(t, 0.1, 0.45))
            put(im, new(int(W * q) + 1, 108, "#FFFFFFE6"), 540, 960)
            shown = int(seg(t, 0.35, first - 0.35) * len(opening))
            if shown:
                whole = text(opening, 76, "#26272B", "kai", spacing=6)
                scale = min(1.0, 960 / whole.width)
                part = text(opening[:shown], 76, "#26272B", "kai", spacing=6)
                put(im, part, 540 - whole.width * scale / 2, 960, scale, anchor="lm")
        else:
            k = min(int((t - first) / each), len(titles) - 1)
            local = t - first - k * each
            im = zoom(pics.get(k, t), 1.14 - 0.1 * out3(seg(local, 0, each)))
            a = out3(seg(local, 0.05, 0.55))
            head = heads[k]
            scale = min(1.0, 1150 / head.height)
            put(im, glow(head, "#000000", 34, 1.5), 540, 860, scale * lerp(1.18, 1, a), a * 0.65)
            put(im, reveal(head, seg(local, 0.05, 0.75), 0.1, "y"), 540, 860, scale * lerp(1.18, 1, a), soft=(1 - a) * 10)
            flash(im, 0.8 * max(0.0, 1 - local / 0.22))
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 76
@reg(76, "斜線切割分屏", "必要：4–5 張照片（第 5 張放中央圓窗）", params("", 節拍="0.5", 圓窗="是"), 4.0)
def e76(c):
    pics = Pics(c)
    beat = c.num("節拍")
    centre = (540, 960)
    corners = [(0, 0), (W, 0), (W, H), (0, H)]
    parts = [([corners[0], corners[1], centre], (0, -1)), ([corners[1], corners[2], centre], (1, 0)),
             ([corners[2], corners[3], centre], (0, 1)), ([corners[3], corners[0], centre], (-1, 0))]
    masks, focus = [], []
    for poly, _ in parts:
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        masks.append(m)
    # 每塊的主體要落在三角形中間，不然只看到照片邊角
    focus = [(0, -520), (270, 0), (0, 520), (-270, 0)]

    def frame(t):
        im = new(color="#0A0807")
        for n, (_, (dx, dy)) in enumerate(parts):
            when = 0.15 + n * beat
            q = out3(seg(t, when, when + 0.36))
            if q <= 0:
                continue
            shot = zoom(pics.get(n, t), 1.04 + 0.05 * seg(t, when, c.D))
            moved = new()
            fx_, fy_ = focus[n]
            put(moved, shot, 540 + fx_, 960 + fy_ * 0.75, 1.0)
            piece = moved
            piece.putalpha(masks[n])
            far = 1 - q
            put(im, piece, 540 + dx * far * W, 960 + dy * far * H)
        draw = ImageDraw.Draw(im)
        for n, (a, b) in enumerate(((corners[0], corners[2]), (corners[1], corners[3]))):
            p = out3(seg(t, 0.15 + (1 + n * 2) * beat, 0.45 + (1 + n * 2) * beat))
            if p > 0:
                end = (lerp(a[0], b[0], p), lerp(a[1], b[1], p))
                draw.line([a, end], fill=rgb("#FFFFFF"), width=14)
        if c["圓窗"] == "是":
            when = 0.15 + 4 * beat + 0.2
            q = seg(t, when, when + 0.45)
            if q > 0:
                d_ = 520
                window = circle(zoom(pics.get(4, t), 1.0 + 0.1 * seg(t, when, c.D)), d_)
                ring = disc(d_ + 28, "#FFFFFF")
                k = back(q, 1.4)
                shadow(im, ring, 540, 960, 30, 0.55 * q, scale=max(k, 0.05))
                put(im, ring, 540, 960, k, q)
                put(im, window, 540, 960, k, q)
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 77
@reg(77, "閃白斜甩換場", TWO, params("", 方向="1", 光色="#FFF3D6"), 1.5)
def e77(c):
    pics = Pics(c)
    side = 1 if c.num("方向") >= 0 else -1

    def frame(t):
        p = t / c.D
        if p < 0.5:
            q = seg(p, 0.15, 0.5) ** 2
            im = zoom(pics.get(0, t), 1 + 0.35 * q)
        else:
            q = (1 - seg(p, 0.5, 0.88)) ** 2
            im = zoom(pics.get(1, t), 1 + 0.35 * q)
        im = smear(im, side * 620 * q, 620 * q, 11)
        if q > 0.02:
            soft = blur(im.resize((270, 480), BILINEAR), 12).crop((26, 26, 296, 506)).resize((W, H), BILINEAR)
            light(im, soft, 0.85 * q)
        flash(im, 0.92 * max(0.0, 1 - abs(p - 0.5) / 0.12), c["光色"])
        return say(im, c, t, c.D * 0.7)

    return frame


# ---------------------------------------------------------------- 78
@reg(78, "立體相片牆飛入", MANY, params("", 中央字="About my 2026", 結尾秒="1.9"), 3.8)
def e78(c):
    pics = Pics(c)
    count = 14
    rng = np.random.default_rng(21)
    cards = [photo_card(pics.get(i % pics.n), 360, 480, 6) for i in range(count)]
    places = [(rng.uniform(-720, 720), rng.uniform(-900, 900), rng.uniform(0, 1500), rng.uniform(-1.1, 1.1))
              for _ in range(count)]
    places[0] = (0, 0, 0, 0.9)
    word = text(c["中央字"], 74, "#FFFFFF", "italic" if c["中央字"].isascii() else "kai", max_w=900)
    merge = c.num("結尾秒")

    def frame(t):
        im = new(color="#0B0A0C")
        fly = out3(seg(t, 0, merge))
        gather = inout(seg(t, merge, merge + 0.5))
        order = sorted(range(count), key=lambda n: -places[n][2])
        if gather > 0:
            order = [n for n in order if n != 0] + [0]
        for n in order:
            x, y, z, turn = places[n]
            depth = z * (1 - 0.55 * fly) + (1 - fly) * 900
            focus = 900 / (900 + depth)
            angle = turn * (1 - 0.7 * fly) + math.sin(t * 1.6 + n) * 0.18
            if n == 0:
                x, y, depth = x * (1 - gather), y * (1 - gather), depth * (1 - gather)
                focus = lerp(focus, W / 360 * 1.05, gather)
                angle *= 1 - gather
            card = cards[n]
            w = card.width * focus * max(math.cos(angle), 0.12)
            h = card.height * focus
            lean = math.sin(angle) * h * 0.09
            cx, cy = 540 + x * focus * (1 + 0.3 * (1 - fly)), 960 + y * focus
            quad = [(cx - w / 2, cy - h / 2 + lean), (cx + w / 2, cy - h / 2 - lean),
                    (cx + w / 2, cy + h / 2 + lean), (cx - w / 2, cy + h / 2 - lean)]
            alpha = clamp(t / 0.3) * (1 if n == 0 else 1 - gather)
            if alpha > 0.01:
                layer = warp(card, quad)
                shade = clamp(1.15 - depth / 2600, 0.45, 1)
                dim = Image.new("RGBA", layer.size, (0, 0, 0, 0))
                dim.putalpha(layer.getchannel("A").point(lambda v, s=shade: int(v * (1 - s))))
                layer.alpha_composite(dim)
                put(im, layer, 0, 0, alpha=alpha, anchor="lt")
        a = out3(seg(t, 0.5, 1.0))
        put(im, glow(word, "#000000", 20, 1.5), 540, 960, alpha=a * 0.8)
        put(im, word, 540, 960, alpha=a)
        return say(im, c, t, merge + 0.4)

    return frame


# ---------------------------------------------------------------- 79
@reg(79, "呼吸推鏡", ONE, params("", 週期="1.2", 幅度="0.14", 中心="540,820", 起點="0"), 4.8)
def e79(c):
    pics = Pics(c)
    period, amount = c.num("週期"), c.num("幅度")
    cx, cy = (float(v) for v in c["中心"].replace("，", ",").split(","))

    def frame(t):
        wave = (t % period) / period
        push = out3(clamp(wave / 0.3)) if wave < 0.3 else 1 - inout((wave - 0.3) / 0.7)
        sway = math.sin(t * math.tau / period / 2) * 14 * push
        im = zoom(pics.get(0, t), 1 + amount * push, cx + sway, cy)
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 80
@reg(80, "疊影閃回", MANY, params("", 節拍="0.55"), 3.3)
def e80(c):
    pics = Pics(c)
    beat = c.num("節拍")

    def frame(t):
        k = int(t / beat)
        q = t / beat - k
        im = zoom(pics.get(k, t), 1.18 - 0.14 * out3(q))
        if k > 0 and q < 0.75:
            left = 1 - q / 0.75
            old = zoom(pics.get(k - 1, t), 1.04 + 0.3 * q)
            put(im, old, 0, 0, alpha=0.65 * left, anchor="lt")
            light(im, zoom(old, 1.12), 0.4 * left)
        if q < 0.3:
            echo = zoom(pics.get(k, t), 1.45)
            put(im, echo, 0, 0, alpha=0.4 * (1 - q / 0.3), anchor="lt")
        flash(im, 0.5 * max(0.0, 1 - q * 5), "#FFF1E0")
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 81
@reg(81, "聚光海報旋轉", MANY,
     params("", 刊名="品牌名", 節拍="0.6", 光色="#2563FF,#E0527A,#F2B33D,#7B3FD1,#0E8F8A"), 3.6)
def e81(c):
    pics = Pics(c)
    beat = c.num("節拍")
    colors = c.items("光色")
    mast = text(c["刊名"], 190, "#FFFFFF", "serif", 900, spacing=8, stroke=5, stroke_fill="#C8102E", max_w=580)
    posters, lights = {}, {}

    def poster(i):
        if i not in posters:
            card = photo_card(pics.get(i), 620, 870, 10)
            put(card, mast, card.width / 2, 150)
            for n, w in enumerate((300, 220, 260)):
                put(card, box(w, 20, 4, "#FFFFFFD8"), 36, 700 + n * 48, anchor="lm")
            posters[i] = card
        return posters[i]

    def frame(t):
        k = int(t / beat)
        q = t / beat - k
        color = colors[k % len(colors)]
        if color not in lights:
            lights[color] = radial(W, H, 540, 940, 820, color, "#050505", 0.9)
        im = lights[color].copy()
        turn = (1 - out3(clamp(q / 0.55))) * 1.45 - q * 0.22
        card = poster(k % pics.n)
        sc = 1.0 + 0.1 * q
        w = card.width * sc * max(math.cos(turn), 0.06)
        h = card.height * sc
        lean = math.sin(turn) * 150
        tilt = math.sin(k * 2.2) * 26
        quad = [(540 - w / 2 + tilt, 940 - h / 2 + lean), (540 + w / 2 + tilt, 940 - h / 2 - lean),
                (540 + w / 2 - tilt, 940 + h / 2 + lean), (540 - w / 2 - tilt, 940 + h / 2 - lean)]
        layer = warp(card, quad)
        shadow(im, layer.reduce(1), 540, 960, 40, 0.5)
        im.alpha_composite(layer)
        burst = seg(t, c.D - 0.5, c.D)
        if burst > 0:
            light(im, radial(W, H, 540, 940, 300 + 1900 * burst, "#FFFFFF", "#000000", 0.8), min(1.0, burst * 1.6))
        flash(im, 0.45 * max(0.0, 1 - q * 6))
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 82
@reg(82, "掃線對比換場", "必要：2 張同角度的畫面（換裝、前後對比最適合）",
     params("", 前標="BEFORE", 後標="AFTER", 光色="#FFE9A8", 來回="是"), 3.0)
def e82(c):
    pics = Pics(c)
    tags = [text(c[k], 58, "#FFFFFF", wght=900, spacing=4, stroke=6, stroke_fill="#1B1512") if c[k].strip() else None
            for k in ("前標", "後標")]
    beam = gradient(150, H, [(0, "#00000000"), (0.5, "#FFFFFFCC"), (1, "#00000000")], True)
    beam = recolor(beam, [(0, c["光色"]), (1, c["光色"])])

    def position(t):
        if c["來回"] == "是":
            first = inout(seg(t, 0.3, 1.2))
            again = inout(seg(t, 1.35, 1.85))
            last = inout(seg(t, 2.0, 2.65))
            return W * (first - 0.65 * again + 0.65 * last)
        return W * inout(seg(t, 0.4, c.D - 0.5))

    def frame(t):
        size = 1.02 + 0.04 * seg(t, 0, c.D)
        before = zoom(pics.get(0, t), size)
        after = zoom(pics.get(1, t), size)
        x = int(round(position(t)))
        im = before
        if x > 0:
            im.paste(after.crop((0, 0, min(x, W), H)), (0, 0))
        if 0 < x < W:
            put(im, beam, x, 960)
            ImageDraw.Draw(im).rectangle([x - 4, 0, x + 4, H], fill=rgb("#FFFFFF"))
        if tags[1] is not None and x > 40:
            put(im, tags[1], 70, 380, alpha=clamp((x - 40) / 300), anchor="lm")
        if tags[0] is not None and x < W - 40:
            put(im, tags[0], W - 70, 380, alpha=clamp((W - 40 - x) / 300), anchor="rm")
        return say(im, c, t)

    return frame


# ---------------------------------------------------------------- 83
@reg(83, "手書動態背景", "選用：1 個主角（去背圖或綠幕影片）放在背景前",
     params("", 標題="好運來了", 節拍="1.0", 色一="#F7B9C8", 色二="#FFF7F4"), 4.0)
def e83(c):
    beat = c.num("節拍")
    one, two = rgb(c["色一"]), rgb(c["色二"])
    yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32) * 2
    angle = np.arctan2(yy - 900, xx - 540)
    title = text(c["標題"], 180, "#FFFFFF", wght=900, stroke=14, stroke_fill="#E2557A", max_w=960) if c["標題"].strip() else None

    def two_tone(mask):
        arr = np.where(mask[..., None], np.array(one, np.uint8), np.array(two, np.uint8))
        return Image.fromarray(arr, "RGBA").resize((W, H), BILINEAR)

    def star_points(cx, cy, r, rot):
        pts = []
        for n in range(10):
            a = rot + n * math.pi / 5 - math.pi / 2
            rr = r if n % 2 == 0 else r * 0.46
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        return pts

    def frame(t):
        k = int(t / beat)
        q = t / beat - k
        style = k % 4
        if style == 0:
            im = two_tone(((angle + t * 0.5) / math.tau * 24).astype(np.int32) % 2 == 0)
        elif style == 1:
            move = t * 150
            im = two_tone((((xx + move) // 135).astype(np.int32) + ((yy + move * 0.6) // 135).astype(np.int32)) % 2 == 0)
        elif style == 2:
            im = new(color=two)
            pen = ImageDraw.Draw(im)
            for n, r in enumerate(range(1500, 60, -190)):
                pen.polygon(star_points(540, 900, r * (1 + 0.1 * q), t * 0.35), fill=one if n % 2 == 0 else two)
        else:
            im = two_tone(((xx + yy + t * 320) // 120).astype(np.int32) % 2 == 0)
        sweep = seg(q, 0, 0.3)
        if k > 0 and sweep < 1:
            put(im, new(W, 620, "#FFFFFF"), lerp(0, W * 1.1, out3(sweep)), 960, anchor="lm")
        if c.srcs:
            hero = c.src(0).at(t)
            s = min(900 / hero.width, 1200 / hero.height) * (1 + 0.05 * max(0.0, 1 - q * 4))
            shadow(im, hero, 540, 1000, 30, 0.3, 14, 20, s)
            put(im, hero, 540, 1000, s)
        if title is not None:
            a = out3(seg(t, 0.15, 0.55))
            put(im, title, 540, 460, lerp(1.6, 1, a) + 0.04 * max(0.0, 1 - q * 4), a, math.sin(t * 3) * 2.5)
        return say(im, c, t)

    return frame
