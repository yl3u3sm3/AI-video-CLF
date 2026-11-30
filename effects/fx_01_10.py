"""效果 01–10。每個函式收 Ctx，回傳 frame(t) -> 1080x1920 RGBA。"""
from fxcore import *

CYAN = [(0, "#E8FFFF"), (0.45, "#6FF2F2"), (1, "#12A9C4")]
SILVER = [(0, "#FDFDFD"), (0.38, "#9AA0A6"), (0.55, "#F2F4F6"), (0.78, "#6C737B"), (1, "#D9DDE1")]


def flare(w, h, core="#FFFFFF", halo="#8FB8FF"):
    """水平光刃。"""
    xx = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    yy = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    line = np.exp(-(yy / 0.035) ** 2) * np.exp(-(np.abs(xx) / 0.7) ** 4)
    halo_a = np.exp(-(yy / 0.3) ** 2) * np.exp(-(xx / 0.45) ** 2) * 0.55
    a = np.clip(line + halo_a, 0, 1)
    k = np.clip(line, 0, 1)[..., None]
    col = np.array(rgb(halo)[:3], np.float32) * (1 - k) + np.array(rgb(core)[:3], np.float32) * k
    return Image.fromarray(np.dstack([col, a * 255]).astype(np.uint8), "RGBA")


@effect(1, "光刃片頭", "必要：1 張標誌（去背 PNG、綠幕或方形圖）",
        {"標題": "本週", "重點": "全新開幕", "英文": "NOW OPEN"}, 3.5)
def e01(c):
    logo = fit_subject(c.still(), 520, 520)
    metal = recolor(logo, SILVER)
    if not is_cutout(logo):
        metal = ImageOps.grayscale(logo).convert("RGBA")
        metal.putalpha(logo.getchannel("A"))
    blade = flare(1700, 220)
    t1 = text(c["標題"], 78, wght=900)
    t2 = recolor(text(c["重點"], 78, wght=900), CYAN)
    en = text(c["英文"], 30, "#D8D8D8", wght=600, spacing=14)

    def frame(t):
        im = new(color="#050506")
        put(im, radial(1080, 1080, 540, 540, 540, "#2A303A66", "#00000000"), 540, 1000, alpha=seg(t, 0.2, 1.2))
        s = lerp(1.1, 1.0, out3(seg(t, 0, 1.4))) * (1 + 0.025 * seg(t, 1.4, c.D))
        p = seg(t, 0.12, 0.85)
        m = reveal(metal, inout(p), 0.18)
        m = band(m, lerp(-0.3, 1.3, seg(t, 0.5, 1.35)), 0.1)
        put(im, glow(m, "#BFD4FF", 40, 0.8), 540, 1000, s, 0.75 * p * (1 - 0.6 * seg(t, 1.2, 2)))
        k = inout(seg(t, 1.0, 1.55))
        put(im, m, 540, 1000, s, 1 - k)
        if k > 0:
            real = band(logo, lerp(-0.3, 1.3, seg(t, 2.1, 2.9)), 0.07, strength=0.65)
            put(im, real, 540, 1000, s, k)
        bx = lerp(-700, 1500, inout(seg(t, 0.05, 1.0)))
        put(im, blade, bx, 1000, 1.0, 1 - seg(t, 0.85, 1.15))
        put(im, blade, 540, 1000, lerp(1.0, 0.55, seg(t, 1.0, c.D)), 0.35 * seg(t, 0.9, 1.1) * (1 - seg(t, 1.5, 2.4)))
        a = out3(seg(t, 0.35, 0.9))
        y = lerp(430, 480, a)
        total = t1.width + t2.width + 6
        put(im, t1, 540 - total / 2, y, alpha=a, anchor="lm")
        gx = 540 - total / 2 + t1.width + 6
        put(im, glow(t2, "#35E6F0", 22, 0.9), gx + t2.width / 2, y, alpha=a * 0.8)
        put(im, t2, gx, y, alpha=a, anchor="lm")
        put(im, en, 540, y + 100, alpha=seg(t, 0.7, 1.2))
        return im

    return frame


@effect(2, "金屬徽章", "選用：1 張標誌；沒給就用文字",
        {"徽章字": "品牌名", "下方字": ""}, 3.5)
def e02(c):
    if c.src():
        core = recolor(fit_subject(c.still(), 440, 440), SILVER) if is_cutout(c.still()) else circle(c.still(), 430)
    else:
        core = recolor(text(c["徽章字"], 250, kind="serif", wght=600, max_w=520), SILVER)
    sub = recolor(text(c["下方字"] or " ", 52, kind="serif", wght=500, spacing=16, max_w=900), SILVER)
    blade = flare(1400, 160, halo="#9FB4D0")

    def ring(p, rot):
        def fn(d, s):
            cx = cy = 400 * s
            for r, w, col in ((330, 5, "#E8EBEF"), (312, 2, "#7C838B"), (362, 1.5, "#565C63")):
                a0 = -90 + rot * (1 if r != 312 else -1)
                d.arc([cx - r * s, cy - r * s, cx + r * s, cy + r * s], a0, a0 + 360 * p, rgb(col), int(w * s))
            for i in range(int(72 * p)):
                a = math.radians(i * 5 + rot * 0.6 - 90)
                r1, r2 = 372, 392 if i % 6 == 0 else 382
                d.line([cx + r1 * s * math.cos(a), cy + r1 * s * math.sin(a),
                        cx + r2 * s * math.cos(a), cy + r2 * s * math.sin(a)], rgb("#9BA2AA"), 2 * s)

        return aa(800, 800, fn)

    def frame(t):
        im = new(color="#070708")
        put(im, radial(1080, 1080, 540, 540, 520, "#30333877", "#00000000"), 540, 940, alpha=seg(t, 0, 1))
        s = lerp(1.18, 1.0, out3(seg(t, 0, 1.5))) + 0.02 * seg(t, 1.5, c.D)
        put(im, ring(inout(seg(t, 0, 1.2)), t * 14), 540, 940, s)
        a = out3(seg(t, 0.35, 1.0))
        k = band(core, lerp(-0.4, 1.4, (seg(t, 0.8, 1.9) if t < 2.2 else seg(t, 2.3, 3.3))), 0.09)
        put(im, k, 540, 940, s * lerp(0.9, 1, a), a, soft=(1 - a) * 10)
        put(im, blade, lerp(-500, 1580, seg(t, 0.1, 1.1)), 940, alpha=0.8 * (1 - seg(t, 0.9, 1.15)))
        put(im, sub, 540, 1450, alpha=seg(t, 1.0, 1.7))
        return im

    return frame


@effect(3, "鏡面主視覺", "必要：1 個商品（去背 PNG、綠幕影片或圖片）",
        {"標題": "招牌之作", "副標": "", "光色": "#B4331C"}, 4.0)
def e03(c):
    col = rgb(c["光色"])
    smoke = []
    for i in range(2):
        n = smooth_noise(1500, 900, 170 - i * 60, 11 + i)
        n2 = smooth_noise(1500, 900, 60, 31 + i)
        yy = np.linspace(-1, 1, 900, dtype=np.float32)[:, None]
        xx = np.linspace(-1, 1, 1500, dtype=np.float32)[None, :]
        window = np.clip(1 - yy ** 2, 0, 1) ** 1.5 * np.clip(1 - xx ** 2, 0, 1)
        a = np.clip((n * 0.8 + n2 * 0.35 - 0.38) * 2.2, 0, 1) * window
        layer = Image.new("RGBA", (1500, 900), col)
        layer.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
        smoke.append(layer)
    chars = [text(ch, 150, "#F4E3C8", "serif", 800) for ch in c["標題"]]
    scale_t = min(1.0, 960 / max(sum(ch.width for ch in chars), 1))
    sub = text(c["副標"] or " ", 46, "#CDB79A", "serif", 500, spacing=8, max_w=900)
    fadeg = gradient(1080, 520, [(0, "#FFFFFF60"), (0.75, "#FFFFFF08"), (1, "#FFFFFF00")])

    def frame(t):
        im = new(color="#0A0403")
        put(im, radial(1080, 1500, 540, 700, 700, (col[0], col[1], col[2], 150), "#00000000"), 540, 860,
            alpha=seg(t, 0, 0.9))
        for i, s in enumerate(smoke):
            put(im, s, 540 + math.sin(t * 0.5 + i * 2.4) * 150, 880 + i * 90 - t * 18,
                1 + 0.04 * t, 0.65 * seg(t, 0, 1.2))
        src = c.src().at(t)
        obj = fit_subject(src, 640, 820)
        z = lerp(0.9, 1.0, out3(seg(t, 0, 1.6))) + 0.045 * seg(t, 1.2, c.D)
        obj = obj.resize((int(obj.width * z), int(obj.height * z)), BILINEAR)
        a = seg(t, 0, 0.7)
        base = 1420
        refl = ImageOps.flip(obj)
        refl = refl.crop((0, 0, refl.width, min(refl.height, 520)))
        refl = mask_with(refl, fadeg.resize((refl.width, 520)).crop((0, 0, refl.width, refl.height)))
        put(im, blur(refl, 3), 540, base + 6, alpha=a * 0.85, anchor="mt")
        put(im, glow(obj, (255, 130, 80, 255), 26, 1.0), 540, base - obj.height / 2, alpha=a * 0.5)
        shown = band(obj, lerp(-0.4, 1.4, seg(t, 1.1, 2.3)), 0.07, "#FFD9B0", 0.4) if 1.1 < t < 2.3 else obj
        put(im, shown, 540, base, alpha=a, anchor="mb")
        x = 540 - sum(ch.width for ch in chars) * scale_t / 2
        for i, ch in enumerate(chars):
            p = out3(seg(t, 0.9 + i * 0.13, 1.45 + i * 0.13))
            w = ch.width * scale_t
            put(im, ch, x + w / 2, 430 + (1 - p) * 40, scale_t * lerp(1.25, 1, p), p, soft=(1 - p) * 14)
            x += w
        put(im, sub, 540, 570, alpha=seg(t, 1.8, 2.4))
        return im

    return frame


@effect(4, "霧面方塊", "必要：1–8 張圖示或照片",
        {"標籤": "洗髮,剪髮,燙髮,染髮,護髮,頭皮,接髮,造型", "標題": "八種服務\n都能拍成短片", "亮第幾個": "7",
         "亮色": "#D4553F"}, 4.0)
def e04(c):
    labels = c.items("標籤")
    n = min(8, max(len(c.srcs), len(labels)))
    hot = int(c.num("亮第幾個")) - 1
    sw = 1600
    per_row = min(n, 4)
    pos = [(sw / 2 + (i % 4 - (per_row - 1) / 2) * 240, (i // 4) * 320 + (880 if n > 4 else 1040)) for i in range(n)]
    tiles = []
    for i in range(n):
        pic = c.still(i)
        pair = []
        for bg in ("#1E1B19", c["亮色"]):
            tile = gradient(190, 190, [(0, mix(bg, "#FFFFFF", 0.16)), (0.5, bg), (1, mix(bg, "#000000", 0.25))])
            tile = rounded(tile, 42)
            if is_cutout(pic):
                art = contain(pic, 136, 136)
                put(tile, art, 95, 95)
            else:
                put(tile, rounded(cover(pic, 160, 160), 30), 95, 95)
            pair.append(tile)
        tiles.append(pair)
    names = [text(labels[i] if i < len(labels) else " ", 34, "#3A332C", wght=700, max_w=200) for i in range(n)]
    hot_name = text(labels[hot], 34, c["亮色"], wght=900, max_w=200) if 0 <= hot < min(n, len(labels)) else None
    head = text(c["標題"], 92, "#241C15", wght=900, max_w=940, gap=0.18)
    bg = paper("#E9E3D5", sw, 1920, 5)

    def frame(t):
        stage = bg.copy()
        d = ImageDraw.Draw(stage)
        for y in sorted({p[1] for p in pos}):
            d.rectangle([0, y + 158, sw, y + 174], rgb("#F6F2E8"))
            d.rectangle([0, y + 174, sw, y + 188], rgb("#CFC6B3"))
        for i in range(n):
            x, y = pos[i]
            drop = out3(seg(t, 0.05 * i, 0.5 + 0.05 * i))
            lit = seg(t, 1.9, 2.3) if i == hot else 0
            lift = lit * 24
            tl = tiles[i][0]
            ty = y + (1 - drop) * -60 - lift
            shadow(stage, tl, x, ty, 22, 0.35 * drop, 0, 22 + lift)
            put(stage, tl, x, ty, 1 + 0.08 * lit, drop)
            if lit:
                put(stage, tiles[i][1], x, ty, 1 + 0.08 * lit, lit)
            put(stage, names[i], x, y + 130, alpha=drop * (1 - lit))
            if lit and hot_name:
                put(stage, hot_name, x, y + 130, alpha=lit)
        # 鏡頭由特寫拉遠
        k = inout(seg(t, 0.15, 1.5))
        z = lerp(2.15, 1.0, k) * (1 + 0.025 * seg(t, 1.5, c.D))
        cw, ch = W / z, H / z
        cx = lerp(sw / 2 - 120, sw / 2, k)
        cy = lerp(pos[0][1] + 120, H / 2, k)
        view = stage.resize((W, H), BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
        r = (1 - seg(t, 0.2, 1.2)) * 7
        if r > 0.4:
            view = view.filter(ImageFilter.GaussianBlur(r))
        a = out3(seg(t, 1.35, 2.0))
        put(view, reveal(head, seg(t, 1.35, 2.3), 0.2), 540, 470 + (1 - a) * 30, alpha=a)
        return view

    return frame


@effect(5, "殘影數字", "選用：1 張背景圖或影片",
        {"項目": "車齡|2.5|原廠保養|FULL SERVICE;里程|3.2|萬公里內|LOW MILEAGE", "下方字": "現在看到的就是實際車況"}, 4.0)
def e05(c):
    groups = []
    for g in c["項目"].replace("；", ";").split(";"):
        p = (g.split("|") + ["", "", "", ""])[:4]
        num = recolor(text(p[1], 380, kind="num", wght=700), CYAN) if p[1] else new(2, 2)
        num = num.transform((num.width + 90, num.height), Image.Transform.AFFINE,
                            (1, 0.18, -80, 0, 1, 0), BICUBIC)
        pre = text(p[0] or " ", 96, wght=900)
        post = recolor(text(p[2] or " ", 128, wght=900, max_w=820), [(0, "#FFFFFF"), (0.5, "#DDF8FB"), (1, "#4FD6E6")])
        en = text(p[3] or " ", 34, "#BFC7CC", wght=700, spacing=4)
        if pre.width + num.width > 1020:
            num = contain(num, 1020 - pre.width, num.height)
        groups.append((pre, num, post, en))
    sub = text(c["下方字"], 46, wght=700, max_w=980)
    each = c.D / len(groups)

    def frame(t):
        im = new(color="#040405")
        if c.src():
            put(im, cover(c.src().at(t), W, H), 540, 960, 1.0, 0.28)
        i = min(int(t / each), len(groups) - 1)
        u = t - i * each
        pre, num, post, en = groups[i]
        a = out3(seg(u, 0, 0.45))
        total = pre.width + num.width
        x0 = 540 - total / 2
        nx = x0 + pre.width + (1 - a) * 520
        trail = (1 - seg(u, 0.1, 0.9))
        for k in range(7, 0, -1):
            put(im, num, nx + k * (14 + 90 * trail), 880, alpha=a * (0.05 + 0.4 * trail) * (1 - k / 8), anchor="lm",
                soft=1.5 + k * trail)
        put(im, glow(num, "#22D8EE", 34, 0.8), nx + num.width / 2, 880, alpha=a * 0.55)
        put(im, num, nx, 880, 1 + 0.03 * seg(u, 0.4, each), a, anchor="lm")
        put(im, pre, x0 - (1 - a) * 300, 930, alpha=a, anchor="lm")
        b = out3(seg(u, 0.2, 0.65))
        put(im, post, x0 - (1 - b) * 420, 1130, alpha=b, anchor="lm")
        put(im, en, x0 + post.width + 24, 1160, alpha=seg(u, 0.55, 0.9) * (1 if x0 + post.width + 24 + en.width < 1070 else 0),
            anchor="lm")
        put(im, sub, 540, 1500, alpha=seg(t, 0.4, 0.8))
        return im

    return frame


@effect(6, "標本拼盤", "必要：主圖 1 張，另可給 1–3 張小圖",
        {"版號": "圖版 七", "學名": "Lamen bubulum", "標題": "一碗麵的四件事", "標籤": "湯頭,麵條,叉燒"}, 4.5)
def e06(c):
    bg = paper("#E6E0CC", amp=9)
    main = c.still()
    main = contain(main, 900, 900) if is_cutout(main) else circle(main, 860)
    smalls = []
    labels = c.items("標籤")
    count = min(3, max(len(c.srcs) - 1, len(labels)))
    for i in range(count):
        pic = c.still(i + 1) if len(c.srcs) > 1 else c.still()
        card = box(290, 330, 6, "#1F356B" if i % 2 == 0 else "#7D7664")
        inner = contain(pic, 260, 250) if is_cutout(pic) else cover(pic, 262, 262)
        put(card, inner, 145, 143)
        name = text(f"{'abc'[i]}  {labels[i] if i < len(labels) else ''}", 32, "#FFFFFF", "serif", 700, max_w=270)
        put(card, name, 14, 303, anchor="lm")
        smalls.append(card)
    ver = text(c["版號"], 40, "#4A4436", "serif", 600, spacing=10)
    sci = text(c["學名"], 38, "#4A4436", "italic")
    title = text(c["標題"], 100, "#2E2A22", "serif", 900, max_w=940)
    spots = [(215, 590, -3), (870, 640, 4), (225, 1330, 3)]

    def deco(p):
        def fn(d, s):
            col = rgb("#8D8368", 200)
            d.rectangle([60 * s, 240 * s, 1020 * s, 1680 * s], outline=col, width=2 * s)
            for r in (500, 380):
                d.arc([(540 - r) * s, (980 - r) * s, (540 + r) * s, (980 + r) * s], -90, -90 + 360 * p, col, 2 * s)
            d.line([540 * s, (980 - 560 * p) * s, 540 * s, (980 + 560 * p) * s], rgb("#8D8368", 110), s)
            d.line([(540 - 480 * p) * s, 980 * s, (540 + 480 * p) * s, 980 * s], rgb("#8D8368", 110), s)
            d.line([100 * s, 200 * s, (100 + 200 * p) * s, 200 * s], rgb("#B5432F"), 3 * s)
            d.ellipse([(305 + 200 * p - 200) * s, 192 * s, (321 + 200 * p - 200) * s, 208 * s], rgb("#B5432F"))

        return aa(W, H, fn)

    def frame(t):
        im = bg.copy()
        im.alpha_composite(deco(inout(seg(t, 0, 1.2))))
        put(im, ver, 540, 310, alpha=seg(t, 0.2, 0.7))
        put(im, sci, 540, 372, alpha=seg(t, 0.35, 0.85))
        p = seg(t, 0.15, 0.9)
        if p > 0:
            shadow(im, main, 540, 980, 34, 0.35 * p, 0, 28, scale=lerp(0.8, 1, out3(p)))
            put(im, main, 540, 980, lerp(0.8, 1.0, back(p, 1.2)) + 0.03 * seg(t, 0.9, c.D), seg(p, 0, 0.5),
                angle=lerp(-8, 0, out3(p)) + t * 0.8)
        for i, card in enumerate(smalls):
            q = seg(t, 1.1 + i * 0.45, 1.6 + i * 0.45)
            if q > 0:
                x, y, ang = spots[i]
                sx = x + (-420 if x < 540 else 420) * (1 - out3(q))
                shadow(im, card, sx, y, 18, 0.35, 0, 14, angle=ang)
                put(im, card, sx, y, 1.0, seg(q, 0, 0.4), angle=ang)
        b = out3(seg(t, 2.3, 2.9))
        put(im, reveal(title, seg(t, 2.3, 3.1), 0.25), 540, 1560 + (1 - b) * 30, alpha=b)
        return im

    return frame


@effect(7, "幻燈機換片", "選用：每張圖就是一張幻燈片；沒給圖就用文字",
        {"文字": "先盤點,再比較,後決定"}, 4.5)
def e07(c):
    def halftone(im):
        yy, xx = np.mgrid[0:im.height, 0:im.width]
        dots = ((np.hypot(xx % 11 - 5, yy % 11 - 5) < 5.0) * 0.45 + 0.55).astype(np.float32)
        arr = np.array(im, np.float32)
        arr[..., :3] *= dots[..., None]
        return Image.fromarray(arr.astype(np.uint8), "RGBA")

    slides = []
    if c.srcs:
        for i in range(len(c.srcs)):
            s = box(760, 560, 0, "#3A3128")
            pic = c.still(i)
            put(s, contain(pic, 740, 540) if is_cutout(pic) else cover(pic, 740, 540), 380, 280)
            slides.append(halftone(s))
    else:
        for w_ in c.items("文字"):
            s = box(760, 560, 0, "#4A3E30")
            put(s, text(w_, 230, "#FFF3DC", wght=900, max_w=710), 380, 280)
            slides.append(halftone(s))
    quad = [(430, 640), (1050, 560), (1050, 1270), (430, 1150)]
    base = new(color="#0B0A09")
    d = ImageDraw.Draw(base)
    for x in range(0, 1080, 90):
        d.polygon([(x, 0), (x + 34, 0), (x + 17, 330 + (x * 7) % 120)], rgb("#000000"))
    for row in range(6):
        y = 1330 + row * 105
        size = 62 + row * 14
        for x in range(-40 + (row % 2) * size // 2, 1120, size + 14):
            d.rounded_rectangle([x, y, x + size, y + size], 14, rgb("#1D1B19", 255), rgb("#2C2925"), 2)
    cone_src = new()

    def cone(d, s):
        d.polygon([(70 * s, 905 * s), (1050 * s, 560 * s), (1050 * s, 1270 * s), (70 * s, 935 * s)], rgb("#FFB060", 90))

    cone_src = aa(W, H, cone).filter(ImageFilter.GaussianBlur(7))
    rng = np.random.default_rng(5)
    dust = rng.random((170, 3))
    lamp = radial(520, 520, 260, 260, 260, "#FFE2B0FF", "#FF7A0000", 0.45)
    each = c.D / max(len(slides), 1)

    def frame(t):
        im = base.copy()
        i = min(int(t / each), len(slides) - 1)
        u = t - i * each
        on = seg(t, 0.1, 0.35)
        flick = 0.9 + 0.1 * math.sin(t * 47) * math.sin(t * 13)
        change = 1 - seg(u, 0, 0.22)
        light(im, cone_src, on * flick * 0.85)
        sl = slides[i]
        if change > 0 and i > 0:
            moved = new(sl.width, sl.height, "#150F0A")
            off = int(change * sl.width)
            moved.paste(sl, (off, 0))
            moved.paste(slides[i - 1], (off - sl.width, 0))
            sl = moved
        screen = warp(sl, quad)
        put(im, screen, 540, 960, alpha=on * flick)
        light(im, glow_layer(screen), on * 0.35)
        motes = new()
        d = ImageDraw.Draw(motes)
        for x, y, ph in dust:
            px = 70 + ((x + t * 0.02) % 1) * 960
            k = (px - 70) / 960
            py = lerp(920, lerp(580, 1250, (y + t * 0.015 * (ph - 0.5)) % 1), k)
            r = 1 + ph * 2.2
            d.ellipse([px - r, py - r, px + r, py + r], rgb("#FFD9A0", int(150 * on * ph)))
        im.alpha_composite(motes)
        light(im, full_at(lamp, 75, 920), on * flick)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([30, 892, 92, 948], 8, rgb("#FFF6E4"))
        page = text(f"{i + 1}/{len(slides)}", 36, "#C9A878", "mono")
        put(im, page, 1030, 1315, anchor="rm", alpha=on)
        return im

    return frame


def full_at(im, x, y):
    layer = new()
    put(layer, im, x, y)
    return layer


def glow_layer(layer):
    s = layer.resize((W // 8, H // 8), BILINEAR).filter(ImageFilter.GaussianBlur(5))
    return s.resize((W, H), BILINEAR)


@effect(8, "巨型數字", "不需素材",
        {"標題": "食材成本佔比", "數值": "48,41,36", "節點": "一月,二月,三月", "底色": "#4FD24A", "下方字": ""}, 4.5)
def e08(c):
    vals, pts = c.items("數值"), c.items("節點")
    bg = paper(c["底色"], amp=3)
    ink = "#14301A"
    nums = [text(v, 820, ink, "italic", max_w=1000) for v in vals]
    title = text(c["標題"], 46, ink, "serif", 700, spacing=10, max_w=960)
    names = [text(p, 40, ink, "serif", 700) for p in pts]
    sub = text(c["下方字"] or " ", 52, ink, "serif", 800, max_w=960)
    n = len(vals)
    each = c.D / n
    xs = np.linspace(150, 930, max(len(pts), 2))

    def frame(t):
        im = bg.copy()
        i = min(int(t / each), n - 1)
        u = t - i * each
        k = inout(seg(u, 0, 0.4))
        a0 = out3(seg(t, 0, 0.5))
        if i > 0 and k < 1:
            put(im, nums[i - 1], 540, 880 - k * 330, alpha=1 - k, soft=k * 12)
        put(im, nums[i], 540, 880 + (1 - k) * 330 if i else 880, lerp(0.86, 1, a0) if i == 0 else 1,
            a0 if i == 0 else k, soft=(1 - k) * 12 if i else (1 - a0) * 16)
        put(im, title, 540, 330 - (1 - a0) * 30, alpha=a0)
        cur = xs[0] if i == 0 else lerp(xs[min(i - 1, len(xs) - 1)], xs[min(i, len(xs) - 1)], k)
        p = inout(seg(t, 0.2, 1.0))

        def fn(d, s):
            col = rgb(ink)
            d.line([110 * s, 1390 * s, (110 + 860 * p) * s, 1390 * s], col, 3 * s)
            for x in range(int(xs[0]), int(cur) + 1, 18):
                d.line([x * s, 1370 * s, x * s, 1384 * s], col, 2 * s)
            d.ellipse([(cur - 17) * s, 1373 * s, (cur + 17) * s, 1407 * s], outline=col, width=4 * s)
            d.ellipse([(cur - 6) * s, 1384 * s, (cur + 6) * s, 1396 * s], col)

        put(im, aa(W, 100, lambda d, s: fn(Shift(d, -1340 * s), s)), 540, 1390, alpha=p)
        for j, name in enumerate(names):
            put(im, name, xs[j], 1450, alpha=seg(t, 0.5, 0.9) * (1 if j == i else 0.45))
        put(im, sub, 540, 1620, alpha=seg(t, 0.8, 1.3))
        return im

    return frame


class Shift:
    """把整張座標的繪圖指令平移到局部圖層上。"""

    def __init__(self, d, dy):
        self.d, self.dy = d, dy

    def _m(self, xy):
        return [v + self.dy if i % 2 else v for i, v in enumerate(xy)]

    def line(self, xy, *a, **k):
        self.d.line(self._m(xy), *a, **k)

    def ellipse(self, xy, *a, **k):
        self.d.ellipse(self._m(xy), *a, **k)


@effect(9, "微距殘影", "必要：1 張圖或影片",
        {"字詞": "整套流程,專業規格,完整版本", "下方字": ""}, 4.5)
def e09(c):
    words = c.items("字詞")
    ims = [text(w_, 190, "#FFFFFF", "serif", 800, max_w=1000) for w_ in words]
    sub = text(c["下方字"] or " ", 46, wght=700, max_w=1000)
    each = c.D / len(words)
    shade = gradient(W, H, [(0, "#000000C0"), (0.3, "#00000030"), (0.55, "#00000010"), (0.75, "#000000B0"), (1, "#000000F0")])

    def frame(t):
        src = c.src().at(t)
        i = min(int(t / each), len(words) - 1)
        u = t - i * each
        macro = cover(src, W // 6, H // 6, 0.2 + 0.6 * i / max(len(words) - 1, 1), 0.5)
        z = 1.5 + 0.25 * t / c.D
        mw, mh = macro.size
        cw, ch = mw / z, mh / z
        ox = (mw - cw) * (0.2 + 0.6 * t / c.D)
        macro = macro.resize((W, H), BICUBIC, box=(ox, (mh - ch) / 2, ox + cw, (mh + ch) / 2))
        im = macro.filter(ImageFilter.GaussianBlur(10))
        im = Image.fromarray(np.clip(np.asarray(im.convert("RGB"), np.float32) * 1.15, 0, 255).astype(np.uint8)).convert("RGBA")
        im.alpha_composite(shade)
        a = out3(seg(t, 0, 0.6))
        win = box(1000, 600, 22, "#101216", "#3A3F48", 3)
        inner = contain(src, 960, 520)
        put(win, inner, 500, 325)
        d = ImageDraw.Draw(win)
        for k, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
            d.ellipse([22 + k * 30, 18, 38 + k * 30, 34], rgb(col))
        shadow(im, win, 540, 520, 40, 0.6 * a, 0, 26)
        put(im, win, 540, 520 - (1 - a) * 80, 1 + 0.03 * t / c.D, a)
        q = out3(seg(u, 0, 0.42))
        word = ims[i]
        if q < 1:
            for k in (3, 2, 1):
                put(im, word, 540 + k * 110 * (1 - q), 1150, alpha=0.22 * (1 - q) * (4 - k), soft=6 + k * 3)
        put(im, glow(word, "#000000", 24, 1.1), 540 + (1 - q) * 120, 1150, alpha=0.7 * q)
        put(im, word, 540 + (1 - q) * 120, 1150, 1 + 0.035 * u, q, soft=(1 - q) * 10)
        put(im, sub, 540, 1560, alpha=seg(t, 0.5, 1.0))
        return im

    return frame


@effect(10, "連拍殘影", "必要：1 支綠幕影片（也可用去背圖）",
        {"小標": "動作拆解", "標題": "每一步都看得到\n問題出在落地那一下", "殘影數": "6", "彩色": "否"}, 4.5)
def e10(c):
    n = int(c.num("殘影數"))
    src = c.src()
    kick = text(c["小標"], 36, "#9A9A9A", wght=600, spacing=8, align="left")
    title = text(c["標題"], 72, "#FFFFFF", "serif", 700, align="left", gap=0.25, max_w=940)
    cache = {}

    def figure(t, color):
        f = src.at(t)
        key = (id(f), color)
        if key not in cache:
            g = fit_subject(f, 620, 960)
            if not color:
                gray = ImageOps.autocontrast(ImageOps.grayscale(g)).convert("RGBA")
                gray.putalpha(g.getchannel("A"))
                g = gray
            cache[key] = g
        return cache[key]

    def frame(t):
        im = new(color="#070707")
        put(im, radial(1300, 700, 650, 350, 650, "#2C2C2C99", "#00000000"), 600, 1560)
        base = 1650
        travel = inout(seg(t, 0, c.D * 0.75))
        head_x = lerp(380, 780, travel)
        for k in range(n, -1, -1):
            appear = seg(t, (n - k) * 0.16, (n - k) * 0.16 + 0.3)
            if appear <= 0:
                continue
            ft = max(t - k * 0.16, 0)
            fig = figure(ft, c["彩色"] == "是" and k == 0)
            x = head_x - k * (head_x - 190) / max(n, 1)
            alpha = 1.0 if k == 0 else 0.12 + 0.55 * (1 - k / (n + 1))
            put(im, fig, x, base, 1.0, alpha * appear, anchor="mb")

        def fn(d, s):
            pts = []
            p = inout(seg(t, 1.0, c.D * 0.8))
            for j in range(int(46 * p)):
                u = j / 45
                x = 120 + 840 * u
                y = 1700 - abs(math.sin(u * math.pi * 3)) * 70
                d.ellipse([(x - 4) * s, (y - 4) * s, (x + 4) * s, (y + 4) * s], rgb("#E8E8E8"))

        im.alpha_composite(aa(W, H, fn))
        a = out3(seg(t, 0.2, 0.8))
        put(im, kick, 90 - (1 - a) * 40, 320, alpha=a, anchor="lm")
        b = out3(seg(t, 0.45, 1.1))
        put(im, reveal(title, seg(t, 0.45, 1.4), 0.2, "y"), 90, 390 + (1 - b) * 24, alpha=b, anchor="lt")
        return im

    return frame
