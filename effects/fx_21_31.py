"""效果 21–31。"""
from fxcore import *


def semi(c):
    return [x.strip() for x in c.replace("，", ",").split(",") if x.strip()]


@effect(21, "霓虹章節", "選用：1 張背景圖或影片",
        {"章節": "預算,看車,試乘", "目前第幾章": "1", "大字": "先算預算", "小字": "每個月能付多少"}, 4.0)
def e21(c):
    chaps = c.items("章節")[:5]
    cur = int(c.num("目前第幾章")) - 1
    red = "#FF3048"
    bg = radial(W, H, 540, 800, 1300, "#4A0B14", "#0C0204")
    bw = min(300, (940 - 50 * (len(chaps) - 1)) // max(len(chaps), 1))
    boxes = []
    for i, name in enumerate(chaps):
        lit = i == cur
        b = box(bw, 150, 16, red if lit else "#120608", None if lit else "#4FD0A0", 0 if lit else 3)
        put(b, text(name, 56, wght=900, max_w=bw - 24), bw / 2, 62)
        put(b, text(f"第{'一二三四五'[i]}章", 28, "#FFFFFF" if lit else "#4FD0A0", wght=700), bw / 2, 118)
        boxes.append(b)
    big = text(c["大字"], 200, red, wght=900, max_w=940)
    frame_box = box(max(big.width + 70, 600), big.height + 70, 14, None, red, 7)
    sub = text(c["小字"], 64, wght=800, max_w=860)
    foot = text(chaps[cur] if 0 <= cur < len(chaps) else " ", 76, red, wght=900)
    ghost = text(chaps[cur] if 0 <= cur < len(chaps) else " ", 420, "#FFFFFF", wght=900)

    def frame(t):
        im = bg.copy()
        if c.src():
            put(im, cover(c.src().at(t), W, H), 540, 960, alpha=0.22)
        put(im, ghost, 1150 - t * 70, 420, alpha=0.07)
        d = ImageDraw.Draw(im)
        for k in range(3):
            y = int((300 + k * 520 + t * 90) % H)
            d.line([0, y, W, y], rgb("#3A0C14"), 3)
        total = bw * len(chaps) + 50 * (len(chaps) - 1)
        x = 540 - total / 2
        for i, b in enumerate(boxes):
            q = out3(seg(t, 0.15 * i, 0.5 + 0.15 * i))
            cx = x + bw / 2
            if i == cur:
                pulse = 0.65 + 0.35 * math.sin(t * 5)
                put(im, glow(b, red, 36, 1.0), cx, 610, alpha=q * pulse)
            put(im, b, cx, 610 + (1 - q) * 50, alpha=q)
            if i < len(boxes) - 1:
                a = text("→", 44, "#B9B9B9", wght=700)
                put(im, a, x + bw + 25, 610, alpha=seg(t, 0.3 + 0.15 * i, 0.6 + 0.15 * i))
            ImageDraw.Draw(im).ellipse([cx - 6, 718, cx + 6, 730], rgb(red if i == cur else "#6A3038", int(255 * q)))
            x += bw + 50
        on = seg(t, 0.7, 1.25)
        flick = 1.0 if on >= 1 else (1.0 if int(on * 11) in (2, 5, 6, 9, 10) else 0.12)
        if on > 0:
            put(im, glow(frame_box, red, 32, 1.6), 540, 920, alpha=flick * on ** 0.3)
            put(im, frame_box, 540, 920, alpha=flick)
            put(im, glow(big, red, 40, 1.4), 540, 920, alpha=flick * (0.85 + 0.15 * math.sin(t * 9)))
            put(im, big, 540, 920, alpha=flick)
        q = out3(seg(t, 1.3, 1.8))
        strip = box(sub.width + 70, sub.height + 30, 6, "#0A0304")
        ImageDraw.Draw(strip).rectangle([0, 0, 9, strip.height], rgb(red))
        put(strip, sub, strip.width / 2 + 5, strip.height / 2)
        put(im, strip, 90 - (1 - q) * 500, 1160, anchor="lm", alpha=q)
        r = seg(t, 1.7, 2.2)
        put(im, foot, 540, 1420, alpha=r)
        d = ImageDraw.Draw(im)
        d.line([540 - 430 * r, 1510, 540 + 430 * r, 1510], rgb("#7A2A34"), 2)
        return im

    return frame


@effect(22, "撕紙地層", "選用：依層數給紋理圖（最上面的層先）",
        {"標題": "一杯飲料的定價", "章": "三", "層": "租金,人事,原料", "字幕": ""}, 4.5)
def e22(c):
    names = c.items("層")[:5]
    palette = ["#7B5E8C", "#5FA79A", "#D2943A", "#B65645", "#4E6FA3"]
    sky = paper("#C9D3D2", amp=10)
    n = len(names)
    top0, span = 640, 1100
    layers = []
    rng = np.random.default_rng(12)
    for i, name in enumerate(names):
        y0 = top0 + i * span // max(n, 1)
        hh = H - y0 + 140
        xs = np.linspace(0, W, 37)
        amp = 110 if i == 0 else 55
        base = np.interp(xs, np.linspace(0, W, 7), rng.random(7)) * amp
        edge = base + rng.random(37) * 24 + 20
        pts = [(float(x), float(y)) for x, y in zip(xs, edge)]
        if len(c.srcs) > i:
            tex = cover(c.still(i), W, hh)
        else:
            tex = paper(palette[i % len(palette)], W, hh, 14, 20 + i)
            d = ImageDraw.Draw(tex)
            if i % 3 == 0:
                for yy in range(0, hh, 20):
                    for xx in range((yy // 20 % 2) * 10, W, 20):
                        d.ellipse([xx, yy, xx + 3, yy + 3], rgb("#00000040"))
            elif i % 3 == 2:
                for xx in range(-hh, W, 34):
                    d.line([xx, 0, xx + hh // 3, hh], rgb("#8A5A1C80"), 3)
        poly = pts + [(W, hh), (0, hh)]
        m = aa(W, hh, lambda d, s: d.polygon([(x * s, y * s) for x, y in poly], rgb("#FFFFFF")))
        rim = aa(W, hh, lambda d, s: d.polygon([(x * s, (y - 14 - (k % 3) * 3) * s) for k, (x, y) in enumerate(pts)]
                                               + [(W * s, hh * s), (0, hh * s)], rgb("#F3EEE0")))
        rim.alpha_composite(mask_with(tex, m))
        lab = box(220, 76, 4, "#EFE9D6", "#5B5240", 2)
        put(lab, text(name, 46, "#2C261C", "serif", 800, max_w=200), 110, 38)
        layers.append((rim, y0, lab))
    banner = box(860, 120, 4, "#EDE6D1", "#5B5240", 3)
    stamp = box(80, 80, 8, "#B8402F")
    put(stamp, text(c["章"], 46, "#FFF4E2", "kai"), 40, 40)
    put(banner, stamp, 70, 60)
    put(banner, text(c["標題"], 60, "#2C261C", "serif", 800, max_w=660), 480, 60)
    sub = None
    if c["字幕"]:
        tx = text(c["字幕"], 42, "#2C261C", "serif", 800, max_w=880)
        sub = box(tx.width + 70, tx.height + 34, 4, "#EDE6D1")
        put(sub, tx, sub.width / 2, sub.height / 2)

    def frame(t):
        im = sky.copy()
        for i, (layer, y0, lab) in enumerate(layers):
            p = seg(t, 0.35 + i * 0.6, 1.05 + i * 0.6)
            if p <= 0:
                continue
            y = y0 + (1 - back(p, 0.8)) * (H - y0 + 80)
            x = (1 - out3(p)) * (90 if i % 2 else -90)
            shadow(im, layer, x, y, 22, 0.35, 0, -10, anchor="lt")
            put(im, layer, x, y, anchor="lt")
            q = seg(t, 0.9 + i * 0.6, 1.3 + i * 0.6)
            if q > 0:
                lx = 220 if i % 2 == 0 else 860
                put(im, lab, lx, y + 170, lerp(1.4, 1, out3(q)), q, -3 if i % 2 == 0 else 3)
        a = out3(seg(t, 0, 0.5))
        shadow(im, banner, 540, 340, 18, 0.3 * a)
        put(im, banner, 540, 340 - (1 - a) * 240, alpha=a)
        if sub is not None:
            put(im, sub, 540, 1700, alpha=seg(t, 1.8, 2.3))
        return im

    return frame


@effect(23, "線稿咬合", "必要：2 張零件圖（去背最好；只給 1 張時左右同一物件）",
        {"標題": "咬合", "標籤": "你的產品,客人的需求"}, 4.5)
def e23(c):
    bg = gradient(W, H, [(0, "#F2B75A"), (0.55, "#F0902E"), (1, "#E45C1C")])
    a_img = fit_subject(c.still(0), 520, 620)
    b_img = fit_subject(c.still(1), 440, 540)
    g = ImageOps.grayscale(b_img)
    edges = g.filter(ImageFilter.FIND_EDGES).point(lambda v: min(255, v * 4))
    outline = b_img.getchannel("A").filter(ImageFilter.MaxFilter(5))
    outline = ImageChops.subtract(outline, b_img.getchannel("A").filter(ImageFilter.MinFilter(5)))
    wire = Image.new("RGBA", b_img.size, rgb("#2A1B10"))
    wire.putalpha(ImageChops.lighter(ImageChops.multiply(edges, b_img.getchannel("A")), outline))
    title = text(c["標題"], 250, "#FFF3D6", wght=900, align="left", max_w=940)
    labs = []
    for name in c.items("標籤")[:2]:
        tx = text(name, 52, wght=900, max_w=380)
        b = box(tx.width + 60, 100, 14, "#1B140F")
        put(b, tx, b.width / 2, 50)
        labs.append(b)

    def frame(t):
        im = bg.copy()
        join = inout(seg(t, 1.5, 2.7))
        click = seg(t, 2.7, 3.0)
        kick = math.sin(click * math.pi) * 26 * (1 if click < 1 else 0)
        ax = lerp(-420, 240, out3(seg(t, 0.1, 1.0))) + join * 55 - kick
        bx = lerp(1500, 855, out3(seg(t, 0.4, 1.3))) - join * 55 + kick
        ay, by = 1000, 1000
        left, right = ax + a_img.width * 0.35, bx - b_img.width * 0.35

        def coil(d, s):
            if right - left < 8:
                return
            turns = 9
            pts = []
            for j in range(turns * 24 + 1):
                u = j / (turns * 24)
                ang = u * turns * math.tau + t * 4
                pts.append(((lerp(left, right, u) + 26 * math.cos(ang)) * s, (1000 + 150 * math.sin(ang)) * s))
            d.line(pts, rgb("#5A3A1C"), 4 * s, joint="curve")

        put(im, aa(W, H, coil), 540, 960, alpha=seg(t, 0.8, 1.3))
        solid = seg(t, 2.2, 3.0)
        shadow(im, a_img, ax, ay, 34, 0.3, 14, 40)
        put(im, a_img, ax, ay + math.sin(t * 2) * 8)
        put(im, wire, bx, by - math.sin(t * 2) * 8, alpha=1 - solid * 0.85)
        if solid > 0:
            put(im, b_img, bx, by - math.sin(t * 2) * 8, alpha=solid)
        if 0 < click < 1:
            flash = radial(700, 700, 350, 350, 350, "#FFFFFFFF", "#FFFFFF00", 0.6)
            light(im, full(flash, (left + right) / 2, 1000), 1 - click)
        b = out3(seg(t, 0, 0.7))
        put(im, title, 70 - (1 - b) * 400, 330, anchor="lt", alpha=b)
        for k, (lab, anchor_pt, pos) in enumerate(zip(labs, ((ax, ay + 120), (bx, by + 90)), ((310, 1480), (770, 1640)))):
            q = seg(t, 1.0 + k * 0.35, 1.45 + k * 0.35)
            if q <= 0:
                continue
            d = ImageDraw.Draw(im)
            d.line([anchor_pt, (anchor_pt[0], lerp(anchor_pt[1], pos[1], out3(q)))], rgb("#2A1B10"), 3)
            d.ellipse([anchor_pt[0] - 10, anchor_pt[1] - 10, anchor_pt[0] + 10, anchor_pt[1] + 10], outline=rgb("#2A1B10"), width=4)
            put(im, lab, anchor_pt[0] if 200 < anchor_pt[0] < 880 else pos[0], pos[1], lerp(0.7, 1, back(q)), q)
        return im

    return frame


def full(im, x, y):
    layer = new()
    put(layer, im, x, y)
    return layer


@effect(24, "簽名落款", "選用：第 1 張＝簽名圖（白底或去背），第 2 張＝背景圖",
        {"簽名字": "約定", "直書": "約定", "印章色": "#C3261D"}, 4.5)
def e24(c):
    if len(c.srcs) > 1:
        bg = cover(c.still(1), W, H)
    else:
        bg = paper("#E9E4D4", amp=8)
        for i, (y, col, al) in enumerate(((820, "#8C9090", 140), (960, "#5E6462", 165), (1100, "#3A3F3E", 190))):
            ridge = y - (smooth_noise(W, 1, 150, 40 + i)[0] * 330 + smooth_noise(W, 1, 40, 50 + i)[0] * 80)
            xx_y = np.arange(H, dtype=np.float32)[:, None]
            a = np.clip((xx_y - ridge[None, :]) / 3, 0, 1) * np.clip(1 - (xx_y - ridge[None, :]) / 300, 0, 1)
            a *= 0.75 + 0.5 * smooth_noise(W, H, 26, 60 + i)
            layer = Image.new("RGBA", (W, H), rgb(col))
            layer.putalpha(Image.fromarray((np.clip(a, 0, 1) * al).astype(np.uint8)))
            bg.alpha_composite(layer)
    if c.srcs:
        sig = c.still(0)
        if not is_cutout(sig):
            g = ImageOps.grayscale(sig)
            a = g.point(lambda v: 0 if v > 205 else min(255, int((205 - v) * 2.2)))
            sig = Image.new("RGBA", sig.size, rgb("#14110E"))
            sig.putalpha(a)
            sig = sig.crop(a.getbbox() or (0, 0, sig.width, sig.height))
        sig = contain(sig, 860, 560)
    else:
        sig = text(c["簽名字"], 360, "#14110E", "kai", max_w=860)
    vert = text("\n".join(c["直書"]), 80, "#23201A", "kai", gap=0.02)
    sun = disc(300, c["印章色"])
    arr = np.array(sun, np.float32)
    arr[..., 3] *= np.clip(0.75 + 0.55 * smooth_noise(300, 300, 8, 9), 0, 1)
    sun = Image.fromarray(arr.astype(np.uint8), "RGBA")
    seal = box(130, 130, 14, c["印章色"])
    put(seal, text("\n".join((c["直書"] + "印")[:2]), 52, "#FBEFE0", "kai", gap=-0.1, max_w=110), 65, 65)
    rng = np.random.default_rng(21)
    grass = [(rng.random(), rng.random(), rng.random()) for _ in range(60)]

    def frame(t):
        z = 1.06 - 0.06 * inout(seg(t, 0, c.D))
        im = bg.resize((W, H), BILINEAR, box=((W - W / z) / 2, (H - H / z) / 2, (W + W / z) / 2, (H + H / z) / 2))
        a = out3(seg(t, 0.2, 1.4))
        put(im, sun, 760, 640 + (1 - a) * 200, alpha=a * 0.93)
        d = ImageDraw.Draw(im)
        for k in range(7):
            x = 300 + k * 55 + t * 40 + (k % 3) * 20
            y = 900 + math.sin(k * 2.1) * 60 - t * 8
            d.arc([x - 14, y - 6, x, y + 10], 200, 340, rgb("#1C1A16"), 4)
            d.arc([x, y - 6, x + 14, y + 10], 200, 340, rgb("#1C1A16"), 4)
        put(im, reveal(vert, seg(t, 0.4, 1.4), 0.15, "y"), 160, 300, anchor="mt")
        p = seg(t, 1.0, 2.9)
        if p > 0:
            put(im, reveal(sig, inout(p), 0.05, "x", 0.12), 540, 1240)
            line_p = inout(seg(t, 2.5, 3.1))
            if line_p > 0:
                pts = [(180 + 720 * j / 40, 1240 + sig.height / 2 + 50 - 26 * math.sin(j / 40 * 2.6)) for j in range(int(40 * line_p) + 1)]
                if len(pts) > 1:
                    d = ImageDraw.Draw(im)
                    d.line(pts, rgb("#14110E"), 12, joint="curve")

        def blades(dr, s):
            for u, v, w_ in grass:
                x = -40 + u * 520
                sway = math.sin(t * 1.5 + u * 8) * 18
                tip = (x + (u - 0.4) * 300 + sway, 1920 - 90 - v * 260)
                dr.polygon([((x - 5 - 7 * w_) * s, 1930 * s), ((x + 5 + 7 * w_) * s, 1930 * s), (tip[0] * s, tip[1] * s)],
                           rgb("#171512", 235))

        im.alpha_composite(aa(W, H, blades))
        q = seg(t, 3.0, 3.35)
        if q > 0:
            put(im, seal, 900, 1560, lerp(2.2, 1, out3(q)), q, -4)
        return im

    return frame


@effect(25, "版畫圓窗", "必要：1 張圖或影片",
        {"標籤": "春天第一批嫩芽,一朵白茶", "字幕": ""}, 4.5)
def e25(c):
    R = 450

    def ring():
        def fn(d, s):
            cx = cy = 700 * s
            rng = np.random.default_rng(6)
            for k in range(900):
                a0 = rng.random() * 360
                r = (R + 12 + rng.random() ** 1.3 * 220) * s
                g = int(18 + rng.random() * 62)
                d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + 8 + rng.random() * 40, (g, g, g - 3, 255), int((2 + rng.random() * 6) * s))
            d.ellipse([cx - (R + 6) * s, cy - (R + 6) * s, cx + (R + 6) * s, cy + (R + 6) * s], outline=rgb("#B9B29A"), width=5 * s)

        return aa(1400, 1400, fn)

    rg = ring()
    labs = [text(x, 50, "#1F1B12", "serif", 800, max_w=520) for x in c.items("標籤")[:3]]
    sub = text(c["字幕"] or " ", 44, "#EFEADB", "serif", 700, max_w=960)
    vig = radial(R * 2, R * 2, R, R, R, "#00000000", "#000000B0", 3.0)
    spots = [(500, 640, 380, 780), (640, 1250, 560, 1100), (380, 1090, 460, 960)]

    def frame(t):
        im = new(color="#060605")
        a = out3(seg(t, 0, 1.0))
        r = int(R * lerp(0.15, 1.0, a))
        src = c.src().at(t)
        pic = new(R * 2, R * 2, "#D9D8C4")
        z = lerp(1.35, 1.05, a) + 0.07 * seg(t, 1.0, c.D)
        art = contain(src, int(780 * z), int(780 * z)) if is_cutout(src) else cover(src, int(R * 2 * z), int(R * 2 * z))
        put(pic, art, R, R)
        pic.alpha_composite(vig)
        pic = circle(pic, R * 2)
        put(im, pic, 540, 940, r / R)
        put(im, rg, 540, 940, r / R, 1, t * 7)
        for i, lab in enumerate(labs):
            p = seg(t, 1.2 + i * 0.8, 2.0 + i * 0.8)
            if p <= 0:
                continue
            x, y, px, py = spots[i]
            q = out3(seg(p, 0, 0.35))
            ImageDraw.Draw(im).line([(px, py), (lerp(px, x, q), lerp(py, y + 36, q))], rgb("#FBF8EA"), 4)
            ImageDraw.Draw(im).ellipse([px - 9, py - 9, px + 9, py + 9], rgb("#FBF8EA"))
            tag = box(lab.width + 36, lab.height + 14, 4, "#F1ECDAE6")
            put(tag, lab, tag.width / 2, tag.height / 2)
            put(im, reveal(tag, seg(p, 0.2, 1.0), 0.02), x, y, alpha=q)
        put(im, sub, 540, 1650, alpha=seg(t, 1.0, 1.5))
        return im

    return frame


@effect(26, "黃昏剖面", "必要：1 張橫幅長圖（剖面、全景）",
        {"標題": "引擎裡面\n在發生什麼", "標籤": "進氣|空氣從這裡進來,壓縮|一層一層壓緊,點火|力量從這裡來",
         "字幕": "從頭走到尾"}, 5.0)
def e26(c):
    bg = gradient(W, H, [(0, "#F3B27C"), (0.35, "#D9A0A6"), (0.68, "#9A86B8"), (1, "#5B4C80")])
    raw = c.still()
    hh = 900
    wide = raw.resize((int(raw.width * hh / raw.height), hh), LANCZOS)
    if wide.width < int(W * 1.8):
        z = W * 1.8 / wide.width
        wide = wide.resize((int(wide.width * z), int(wide.height * z)), LANCZOS)
    if wide.height > 1200:
        wide = wide.crop((0, (wide.height - 1200) // 2, wide.width, (wide.height + 1200) // 2))
    title = text(c["標題"], 100, "#3A2740", "serif", 800, align="left", gap=0.15, max_w=940)
    labels = []
    for it in c.items("標籤"):
        p = (it.split("|") + [""])[:2]
        a = text(p[0], 48, wght=900, align="left")
        b = text(p[1] or " ", 32, "#E6DDF0", wght=600, align="left", max_w=420)
        tag = box(max(a.width, b.width) + 44, 134, 10, "#2D2038E6")
        put(tag, a, 22, 42, anchor="lm")
        put(tag, b, 22, 96, anchor="lm")
        labels.append(tag)
    stx = text(c["字幕"] or " ", 48, wght=800, max_w=900)
    sub = box(stx.width + 60, stx.height + 28, 8, "#2D2038E6")
    put(sub, stx, sub.width / 2, sub.height / 2)
    beam = radial(520, 520, 260, 260, 260, "#E8FFFFFF", "#6FE8FF00", 0.5)

    def frame(t):
        im = bg.copy()
        k = inout(seg(t, 0.5, c.D - 0.3))
        off = (wide.width - W) * k
        y = 1010 - wide.height // 2
        a = out3(seg(t, 0, 0.8))
        shadow(im, wide, -off + (1 - a) * 300, y, 46, 0.35, 0, 50, anchor="lt")
        put(im, wide, -off + (1 - a) * 300, y, anchor="lt", alpha=a)
        bx = lerp(-100, 1180, (t * 0.55) % 1)
        light(im, full(beam.resize((520, 180)), bx, 1010), 0.75 * seg(t, 0.6, 1.0))
        n = len(labels)
        for i, tag in enumerate(labels):
            wx = wide.width * (i + 0.7) / (n + 0.4)
            sx = wx - off
            if -200 < sx < W + 200:
                q = seg(sx, W + 60, W - 260) * seg(t, 0.8, 1.2)
                up = i % 2 == 0
                ty = y + 90 if up else y + wide.height - 90
                if q > 0:
                    d = ImageDraw.Draw(im)
                    d.line([(sx, ty), (sx, lerp(ty, 1010, out3(q)))], rgb("#FFFFFF"), 3)
                    d.ellipse([sx - 9, lerp(ty, 1010, q) - 9, sx + 9, lerp(ty, 1010, q) + 9], rgb("#FFFFFF"))
                    px = clamp(sx, tag.width / 2 + 20, W - tag.width / 2 - 20)
                    put(im, tag, px, ty, lerp(0.7, 1, back(q)), q)
        put(im, title, 80, 270, anchor="lt", alpha=a)
        put(im, sub, 540, 1690, alpha=seg(t, 0.6, 1.1))
        return im

    return frame


@effect(27, "郵票蓋章", "選用：每一步一張圖（沒給就用大數字）",
        {"標題": "買房就這五步", "紅字": "做完就蓋章", "步驟": "看屋,出價,簽約,貸款,交屋", "字幕": ""}, 5.0)
def e27(c):
    steps = c.items("步驟")[:6]
    bg = paper("#EAE8DC", amp=6)
    d = ImageDraw.Draw(bg)
    for y in range(60, 1100, 24):
        for x in range(560 + (y // 24 % 2) * 12, W, 24):
            k = clamp((x - 600) / 480 - abs(y - 400) / 1400)
            if k > 0.05:
                r = 7 * k
                d.ellipse([x - r, y - r, x + r, y + r], rgb("#3B3A33"))
    stamps = []
    for i in range(len(steps)):
        s = new(600, 720)
        d = ImageDraw.Draw(s)
        d.rectangle([20, 20, 580, 700], rgb("#1D1D1B"))
        d.rectangle([52, 52, 548, 668], outline=rgb("#F2F0E6"), width=4)
        if len(c.srcs):
            pic = c.still(i)
            art = contain(pic, 460, 520) if is_cutout(pic) else cover(pic, 470, 540)
            put(s, art, 300, 335)
            put(s, text(str(i + 1), 90, "#FFFFFF", "num", 700, stroke=4), 110, 120)
        else:
            put(s, text(str(i + 1), 460, "#FFFFFF", "serif", 900), 300, 340)
        for k in range(len(steps)):
            x = 300 + (k - (len(steps) - 1) / 2) * 34
            ImageDraw.Draw(s).ellipse([x - 8, 626, x + 8, 642], rgb("#C42F2F" if k <= i else "#6A6A64"))
        a = np.array(s)
        yy, xx = np.mgrid[0:720, 0:600]
        hole = np.zeros((720, 600), bool)
        for x in range(20, 601, 40):
            for y in (20, 700):
                hole |= (xx - x) ** 2 + (yy - y) ** 2 < 15 ** 2
        for y in range(20, 701, 40):
            for x in (20, 580):
                hole |= (xx - x) ** 2 + (yy - y) ** 2 < 15 ** 2
        a[hole, 3] = 0
        stamps.append(Image.fromarray(a, "RGBA"))

    def postmark(d, s):
        col = rgb("#C42F2F", 215)
        for r, w in ((190, 8), (150, 4)):
            d.ellipse([(230 - r) * s, (230 - r) * s, (230 + r) * s, (230 + r) * s], outline=col, width=w * s)
        for k in range(5):
            pts = [((300 + j * 8) * s, (150 + k * 40 + 13 * math.sin(j * 0.55)) * s) for j in range(48)]
            d.line(pts, col, 5 * s)

    mark = aa(700, 460, postmark)
    arr = np.array(mark, np.float32)
    arr[..., 3] *= np.clip(0.65 + 0.7 * smooth_noise(700, 460, 7, 17), 0, 1)
    mark = Image.fromarray(arr.astype(np.uint8), "RGBA")
    head = text(c["標題"], 86, "#201F1B", wght=900, align="left", max_w=900)
    red = text(c["紅字"], 86, "#C42F2F", "serif", 900, align="left", max_w=900)
    names = [text(s_, 100, "#201F1B", wght=900, max_w=700) for s_ in steps]
    sub = text(c["字幕"] or " ", 46, "#201F1B", wght=800, max_w=960)
    each = c.D / len(steps)

    def frame(t):
        im = bg.copy()
        i = min(int(t / each), len(steps) - 1)
        u = t - i * each
        put(im, head, 90, 330, anchor="lm", alpha=seg(t, 0, 0.35))
        put(im, red, 90, 440, anchor="lm", alpha=seg(t, 0.15, 0.5))
        for j in range(i):
            moving = seg(u, 0, 0.35) if j == i - 1 else 1
            tx, ty = 130 + j * 165, 1640
            x, y = lerp(540, tx, out3(moving)), lerp(940, ty, out3(moving))
            sc = lerp(1.0, 0.22, out3(moving))
            put(im, stamps[j], x, y, sc, 1, (j % 3 - 1) * 5)
            put(im, mark, x + 40 * sc, y - 60 * sc, sc * 0.9, 0.9)
        q = seg(u, 0.02, 0.35)
        if q > 0:
            shake = math.sin(u * 90) * 9 * (1 - seg(u, 0.5, 0.7)) if u > 0.5 else 0
            sc = lerp(1.25, 1.0, out3(q))
            y = 940 - (1 - out3(q)) * 320 + shake
            shadow(im, stamps[i], 540, y, 26, 0.35 * q, 10, 24 + 60 * (1 - q), scale=sc, angle=-3)
            put(im, stamps[i], 540, y, sc, q, -3)
            m = seg(u, 0.4, 0.52)
            if m > 0:
                put(im, mark, 660, 790 + shake, lerp(2.0, 1.0, out3(m)), m, 12)
            put(im, names[i], 540, 1400 + (1 - out3(q)) * 40, alpha=q)
        put(im, sub, 540, 1810, alpha=seg(t, 0.5, 1.0))
        return im

    return frame


@effect(28, "名額倒數", "不需素材",
        {"小字": "本月名額還剩", "起始": "36", "結束": "22", "下方字": "", "霓虹色": "#FF1E64", "亮色": "#35F0E4"}, 4.0)
def e28(c):
    a0, a1 = int(c.num("起始")), int(c.num("結束"))
    pink, cyan = c["霓虹色"], c["亮色"]
    cols, rows = 8, 8
    total = cols * rows

    def tile(symbol, fg, bgc):
        b = box(150, 150, 14, bgc)
        d = ImageDraw.Draw(b)
        if symbol == "+":
            d.rectangle([63, 30, 87, 120], rgb(fg))
            d.rectangle([30, 63, 120, 87], rgb(fg))
        else:
            d.line([38, 38, 112, 112], rgb(fg), 24)
            d.line([112, 38, 38, 112], rgb(fg), 24)
        return b

    on = tile("+", "#0B0B0C", cyan)
    off = tile("x", pink, "#140609")
    order = np.random.default_rng(3).permutation(total)
    small = text(c["小字"], 60, wght=900, align="left", max_w=940)
    sub = text(c["下方字"] or " ", 44, wght=700, max_w=960)
    start_x = max(a0, 1)

    def frame(t):
        im = new(color="#070507")
        im.alpha_composite(gradient(W, H, [(0, pink), (0.38, "#B80F46"), (0.62, "#07050700"), (1, "#07050700")]))
        p = inout(seg(t, 0.7, c.D - 0.7))
        val = int(round(lerp(a0, a1, p)))
        gone = int(total * (1 - val / start_x))
        board = new(1360, 1360)
        for k in range(total):
            cx, cy = k % cols, k // cols
            q = seg(t, (cx + cy) * 0.03, (cx + cy) * 0.03 + 0.35)
            used = k in order[:gone]
            put(board, off if used else on, 95 + cx * 168, 95 + cy * 168, back(q), q)
        board = board.rotate(-24 + t * 1.5, BICUBIC, expand=True)
        w_, h_ = board.size
        plane = warp(board, [(190, 40 - t * 14), (1330, -30 - t * 14), (1650, 1500), (-480, 1260)])
        mask = gradient(W, H, [(0, "#FFFFFFFF"), (0.5, "#FFFFFFFF"), (0.66, "#FFFFFF00"), (1, "#FFFFFF00")])
        plane = mask_with(plane, mask)
        far = plane.crop((0, 0, W, 360)).filter(ImageFilter.GaussianBlur(7))
        plane.paste(far, (0, 0))
        im.alpha_composite(plane)
        num = odometer(f"{val:0{len(str(a0))}d}", 1.0, 520, "#F7F4EC", "num", 700)
        if num.width > 960:
            num = contain(num, 960, 700)
        a = out3(seg(t, 0.25, 0.8))
        tick = 1 - seg((p * (a0 - a1)) % 1, 0, 0.5) if 0 < p < 1 else 0
        put(im, small, 90, 1160, anchor="lm", alpha=a)
        put(im, num, 80, 1450, 1 + 0.03 * tick, a, anchor="lm")
        if p >= 1:
            put(im, glow(num, pink, 40, 1.0), 80 + num.width / 2, 1450, alpha=0.5 + 0.4 * math.sin(t * 9))
            put(im, num, 80, 1450, anchor="lm")
        put(im, sub, 540, 1770, alpha=seg(t, 0.8, 1.3))
        return im

    return frame


@effect(29, "等距篩選", "選用：1 張圖（當作合格物件）",
        {"標題": "不是每個都收\n只留合格的", "篩孔": "篩孔 6 mm", "落下字": "落下", "合格字": "合格"}, 5.0)
def e29(c):
    bg = paper("#EEEBDA", amp=4)
    CX, CY = 540, 880
    S = 360

    def iso(x, y, z):
        return (CX + (x - y) * S * 0.866, CY + (x + y) * S * 0.5 - z * S)

    def cube(color, size=70):
        h = size
        w = int(size * 1.732)

        def fn(d, s):
            top = [(w / 2, 0), (w, h / 2), (w / 2, h), (0, h / 2)]
            left = [(0, h / 2), (w / 2, h), (w / 2, h * 2), (0, h * 1.5)]
            right = [(w, h / 2), (w / 2, h), (w / 2, h * 2), (w, h * 1.5)]
            for poly, col in ((top, mix(color, "#FFFFFF", 0.35)), (left, rgb(color)), (right, mix(color, "#000000", 0.3))):
                d.polygon([(x * s, y * s) for x, y in poly], col, rgb("#2B2924"))

        return aa(w + 1, h * 2 + 1, fn)

    good = contain(c.still(), 130, 130) if c.src() else cube("#E39A34", 52)
    bad = cube("#9B9A93", 40)
    drawer = cube("#8A5426", 150)
    title = text(c["標題"], 82, "#23211C", wght=900, align="left", gap=0.2, max_w=940)
    rng = np.random.default_rng(14)
    parts = []
    for i in range(34):
        parts.append((0.5 + i * 0.1, rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), i % 3 == 0))
    dust = rng.random((130, 3))

    def frame(t):
        im = bg.copy()
        a = out3(seg(t, 0, 0.8))

        def structure(d, s, front):
            def P(pts):
                return [(x * s, (y - (1 - a) * 200) * s) for x, y in pts]

            posts = [(-0.7, -0.7), (0.7, -0.7), (-0.7, 0.7), (0.7, 0.7)]
            if not front:
                d.polygon(P([iso(-0.85, -0.85, -1.15), iso(0.85, -0.85, -1.15), iso(0.85, 0.85, -1.15), iso(-0.85, 0.85, -1.15)]), rgb("#B8BCC4"), rgb("#2B2924"))
                for x, y in posts[:3]:
                    d.line(P([iso(x, y, 0.2), iso(x, y, -1.15)]), rgb("#4A4D55"), 16 * s)
                for k in range(15):
                    u = -0.7 + k * 0.1
                    d.line(P([iso(u, -0.7, 0), iso(u, 0.7, 0)]), rgb("#6A6C70", 190), int(1.5 * s))
                    d.line(P([iso(-0.7, u, 0), iso(0.7, u, 0)]), rgb("#6A6C70", 190), int(1.5 * s))
            else:
                d.line(P([iso(0.7, 0.7, 0.2), iso(0.7, 0.7, -1.15)]), rgb("#5C606A"), 18 * s)
                ring = [iso(-0.75, -0.75, 0), iso(0.75, -0.75, 0), iso(0.75, 0.75, 0), iso(-0.75, 0.75, 0), iso(-0.75, -0.75, 0)]
                d.line(P(ring), rgb("#D9A441"), 22 * s, joint="curve")

        im.alpha_composite(aa(W, H, lambda d, s: structure(d, s, False)))
        dx, dy = iso(0, 0, -1.1)
        put(im, drawer, dx, dy - 40 - (1 - a) * 200, 1.25, a)
        fallen = passed = 0
        d = ImageDraw.Draw(im)
        for u, v, ph in dust:
            y = (v + t * (0.12 + ph * 0.14)) % 1
            x, yy = 180 + u * 720, 520 + y * 460
            if yy < iso(0, 0, 0)[1]:
                d.ellipse([x - 3 - ph * 3, yy - 3 - ph * 3, x + 3 + ph * 3, yy + 3 + ph * 3], rgb("#6E695C"))
        for t0, x, y, ok in parts:
            u = t - t0
            if u <= 0:
                continue
            sx, sy = iso(x * 1.1, y * 1.1, 0)
            if u < 0.55:
                py = lerp(sy - 330, sy, (u / 0.55) ** 2)
                put(im, good if ok else bad, sx, py, alpha=seg(u, 0, 0.2))
            elif ok:
                fallen += 1
                q = seg(u, 0.55, 1.35)
                tx, ty = iso(x * 0.5, y * 0.5, -0.82)
                passed += q >= 1
                put(im, good, lerp(sx, tx, q), lerp(sy, ty, q * q), lerp(1, 0.75, q))
            else:
                q = seg(u, 0.55, 1.25)
                side = 1 if x - y > 0 else -1
                put(im, bad, sx + side * 520 * q, sy - math.sin(q * math.pi) * 90 + q * q * 180, 1, 1 - q, q * 220 * side)
        im.alpha_composite(aa(W, H, lambda dr, s: structure(dr, s, True)))
        chips = (c["篩孔"], f"{c['落下字']} {fallen}", f"{c['合格字']} {passed}")
        for k, s_ in enumerate(chips):
            hot = k == 1
            b = box(300, 96, 12, "#E8AE34" if hot else "#FBF9EF", "#C9B987", 3)
            put(b, text(s_, 44, "#23211C", wght=900, max_w=270), 150, 48)
            q = out3(seg(t, 0.4 + k * 0.15, 0.9 + k * 0.15))
            put(im, b, 220 + k * 320, 1700 + (1 - q) * 120, alpha=q)
        put(im, title, 80, 270, anchor="lt", alpha=a)
        return im

    return frame


@effect(30, "機械圖鑑", "必要：1 張物件圖或影片",
        {"標題": "檢查報告", "型號": "MODEL 04", "項目": "外層結構,核心單元,連接管線", "大字": "逐項檢查", "狀態": "進行中"}, 4.5)
def e30(c):
    bg = paper("#D9DDCD", amp=4)
    ink, red = "#23261F", "#C0291F"
    title = text(c["標題"], 78, red, wght=900, align="left")
    log = text("INSPECTION LOG", 26, ink, "mono")
    model = text(c["型號"], 34, ink, "mono")
    items = c.items("項目")[:4]
    big = text(c["大字"], 150, red, wght=900, align="left", max_w=940)
    status_a = text("STATUS", 28, ink, "mono")
    status_b = text(c["狀態"], 44, ink, wght=900)
    CX, CY, R = 660, 820, 360
    each = (c.D - 0.8) / max(len(items), 1)

    def frame(t):
        im = bg.copy()
        a = out3(seg(t, 0, 0.8))
        d = ImageDraw.Draw(im)
        put(im, title, 80, 300, anchor="lm", alpha=a)
        put(im, log, 80 + title.width + 30, 270, anchor="lm", alpha=a)
        prog = seg(t, 0.3, c.D - 0.3)
        for k in range(22):
            x = 80 + title.width + 30 + k * 22
            d.rectangle([x, 300, x + 15, 330], rgb(red if k / 22 < prog else "#9A9E8E"))
        d.line([60, 380, 60 + 960 * a, 380], rgb(ink), 4)
        put(im, model, 80, 440, anchor="lm", alpha=a)
        for x in range(380, 1010, 24):
            d.line([x, 420, x, 436 if (x - 380) % 120 == 0 else 428], rgb(ink), 2)
        d.polygon([(380 + 620 * prog - 12, 405), (380 + 620 * prog + 12, 405), (380 + 620 * prog, 420)], rgb(ink))
        obj = fit_subject(c.src().at(t), int(R * 1.65), int(R * 1.65))
        z = lerp(0.6, 1, back(seg(t, 0.15, 1.0), 1.1))
        shadow(im, obj, CX, CY, 34, 0.25 * a, 20, 40, scale=z)
        put(im, obj, CX, CY, z, seg(t, 0.15, 0.5), math.sin(t * 0.9) * 6)
        i = min(int(max(t - 0.8, 0) / each), len(items) - 1)

        def wire(dr, s):
            col = rgb(ink, 120)
            r = R * z
            dr.ellipse([(CX - r) * s, (CY - r) * s, (CX + r) * s, (CY + r) * s], outline=rgb(ink, 220), width=4 * s)
            for k in range(6):
                w = abs(math.cos(k / 6 * math.pi + t * 0.5)) * r
                dr.ellipse([(CX - w) * s, (CY - r) * s, (CX + w) * s, (CY + r) * s], outline=col, width=int(1.5 * s))
            for k in (-0.66, -0.33, 0, 0.33, 0.66):
                half = math.sqrt(1 - k * k) * r
                dr.ellipse([(CX - half) * s, (CY + k * r - half * 0.16) * s, (CX + half) * s, (CY + k * r + half * 0.16) * s], outline=col, width=int(1.5 * s))
            start = 110 + i * 55 + 40 * inout(seg((t - 0.8) % each, 0, each))
            dr.arc([(CX - r - 22) * s, (CY - r - 22) * s, (CX + r + 22) * s, (CY + r + 22) * s], start, start + 80, rgb(red), 24 * s)

        put(im, aa(W, H, wire), 540, 960, alpha=a)
        for k, name in enumerate(items):
            q = out3(seg(t, 0.5 + k * 0.12, 0.9 + k * 0.12))
            lit = k == i and t >= 0.8
            y = 1160 + k * 80
            tx = text(name, 46 if lit else 40, ink if lit else "#7D8172", wght=900 if lit else 600)
            put(im, tx, 80 - (1 - q) * 150, y, anchor="lm", alpha=q)
            if lit:
                d = ImageDraw.Draw(im)
                d.rectangle([62, y - 22, 70, y + 22], rgb(red))
                ang = math.radians(150 - k * 12)
                end = (CX + R * 0.55 * math.cos(ang), CY + R * 0.55 * math.sin(ang) + k * 40)
                d.line([(100 + tx.width, y), (360, y), end], rgb(ink), 3)
                d.ellipse([end[0] - 10, end[1] - 10, end[0] + 10, end[1] + 10], rgb(red))
        put(im, status_a, 80, 1500, anchor="lm", alpha=a)
        put(im, status_b, 80, 1550, anchor="lm", alpha=a)
        q = seg(t, 0.9, 1.35)
        put(im, big, 80, 1680, lerp(1.25, 1, out3(q)), q, anchor="lm")
        ImageDraw.Draw(im).line([60, 1810, 60 + 960 * seg(t, 1.2, 2.0), 1810], rgb(ink), 3)
        flash = seg(t, 0, 0.12) - seg(t, 0.12, 0.45)
        if flash > 0:
            put(im, new(color="#FFFFFF"), 540, 960, alpha=flash)
        return im

    return frame


@effect(31, "留言引導", "選用：1 張頭像（作者回覆卡）",
        {"關鍵字": "動畫", "提示": "留言下面兩個字", "回覆": "連結傳給你了", "回覆人": "作者"}, 4.0)
def e31(c):
    word = c["關鍵字"]
    hint = text(c["提示"], 52, "#C9CEC9", wght=700, max_w=900)
    heart = text("♥", 76, "#FF3B63", wght=900)
    av = circle(c.still(), 110) if c.src() else disc(110, "#9BD33B")

    def frame(t):
        im = new(color="#0E110D")
        put(im, radial(1300, 900, 650, 450, 600, "#35501C88", "#00000000"), 540, 1100)
        a = out3(seg(t, 0, 0.5))
        put(im, hint, 540, 420, alpha=a)
        card = box(940, 190, 28, "#1B1F1D")
        n = int(clamp((t - 0.5) / 0.28, 0, len(word)))
        if n:
            tx = text(word[:n], 84, wght=900, max_w=700)
            put(card, tx, 50, 95, anchor="lm")
            done = seg(t, 0.5 + 0.28 * len(word) + 0.1, 0.5 + 0.28 * len(word) + 0.5)
            put(card, heart, 100 + tx.width, 98, back(done, 3), seg(done, 0, 0.3), anchor="lm")
        put(im, card, 540, 640 + (1 - a) * 60, alpha=a)
        q = seg(t, 1.8, 2.3)
        if q > 0:
            rep = box(850, 240, 28, "#232826")
            put(rep, av, 90, 120)
            put(rep, text(f"{c['回覆人']} · 回覆", 36, "#9AA29C", wght=600), 180, 66, anchor="lm")
            put(rep, text(c["回覆"], 58, wght=900, max_w=620), 180, 150, anchor="lm")
            put(im, rep, 585, 900 + (1 - out3(q)) * 120, alpha=q)
        bar = box(940, 150, 75, "#1B1F1D")
        put(bar, text("新增留言…", 44, "#6F7771", wght=600), 70, 75, anchor="lm")
        if int(t * 2) % 2 == 0:
            ImageDraw.Draw(bar).rectangle([52, 48, 57, 102], rgb("#C7F23F"))
        send = disc(100, "#C7F23F")
        ImageDraw.Draw(send).polygon([(38, 28), (74, 50), (38, 72)], rgb("#14180F"))
        press = math.sin(seg(t, 1.35, 1.65) * math.pi)
        put(bar, send, 870, 75, 1 - 0.18 * press)
        put(im, bar, 540, 1420, alpha=seg(t, 0.2, 0.7))
        return im

    return frame
