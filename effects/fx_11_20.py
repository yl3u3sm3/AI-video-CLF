"""效果 11–20。"""
from fxcore import *


def grid_bg(color, line, step=60):
    im = new(color=color)
    d = ImageDraw.Draw(im)
    for x in range(0, W, step):
        d.line([x, 0, x, H], rgb(line), 1)
    for y in range(0, H, step):
        d.line([0, y, W, y], rgb(line), 1)
    return im


def sphere(d_, color, light_dir=(-0.45, -0.6, 0.66), spec=0.7):
    n = int(d_) * 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (xx - n / 2 + 0.5) / (n / 2), (yy - n / 2 + 0.5) / (n / 2)
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    l = np.array(light_dir) / np.linalg.norm(light_dir)
    dot = np.clip(x * l[0] + y * l[1] + z * l[2], 0, 1)
    base = np.array(rgb(color)[:3], np.float32)
    col = base[None, None] * (0.22 + 0.9 * dot[..., None]) + 255 * spec * (dot ** 24)[..., None]
    a = np.clip((1 - np.sqrt(r2)) * n / 2, 0, 1) * 255
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), a]).astype(np.uint8), "RGBA").reduce(2)


def bowl(d_, color):
    h = int(d_ * 0.62)
    outer = sphere(d_, color).crop((0, int(d_ / 2), int(d_), int(d_)))
    im = new(d_, h)
    put(im, outer, d_ / 2, h, anchor="mb")
    top = h - outer.height

    def fn(d, s):
        d.ellipse([0, (top - d_ * 0.12) * s, (d_ - 1) * s, (top + d_ * 0.12) * s], rgb(mix(color, "#000000", 0.45)),
                  rgb(mix(color, "#FFFFFF", 0.35)), 5 * s)

    im.alpha_composite(aa(d_, h, fn))
    return im


@effect(11, "機密檔案", "選用：1 張圖（放在檔案框內淡淡顯示）",
        {"檔名": "policy.pdf", "大字": "保單", "標籤": "20 年期・年繳", "註": "白紙黑字 都在這裡"}, 4.0)
def e11(c):
    bg = grid_bg("#0A0908", "#2A1A14", 54)
    big = text(c["大字"], 250, "#FFF9F2", wght=900, max_w=620)
    head = text("FILE / 檔案", 34, "#E8E2DA", "sans", 700, spacing=4)
    no = text("// 05 拆開來看", 30, "#9C938A", spacing=2)
    fname = text(c["檔名"], 38, "#FFFFFF", "mono")
    tag = text(c["標籤"], 36, "#FFFFFF", wght=700, max_w=430)
    note = text("// " + c["註"], 36, "#D7CFC6", wght=600, max_w=900)
    wave = np.random.default_rng(2).random(190)

    def frame(t):
        im = bg.copy()
        put(im, radial(1100, 1100, 550, 550, 550, "#FF5A1E33", "#00000000"), 430, 920, alpha=seg(t, 0.5, 1.2))
        put(im, head, 90, 360, anchor="lm", alpha=seg(t, 0, 0.3))
        put(im, no, 90, 425, anchor="lm", alpha=seg(t, 0.15, 0.45))
        if int(t * 2.5) % 2 == 0:
            ImageDraw.Draw(im).ellipse([650, 348, 672, 370], rgb("#FF4433"))
        tc = f"REC 00:00:{int(t) + 18:02d}:{int(t * 30) % 30:02d}"
        put(im, text(tc, 32, "#FF6A55", "mono"), 990, 360, anchor="rm")
        p = inout(seg(t, 0.2, 0.9))

        def fn(d, s):
            x0, y0, x1, y1 = 80, 600, 1000, 1240
            col = rgb("#E9E2D8")
            for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
                d.line([ax * s, ay * s, lerp(ax, bx, p) * s, lerp(ay, by, p) * s], col, 4 * s)
            d.line([x0 * s, 700 * s, lerp(x0, x1, p) * s, 700 * s], col, 2 * s)

        im.alpha_composite(aa(W, H, fn))
        if c.src():
            pic = cover(c.src().at(t), 912, 530)
            put(im, ImageOps.grayscale(pic).convert("RGBA"), 540, 970, alpha=0.2 * p)
        put(im, fname, 115, 650, anchor="lm", alpha=seg(t, 0.6, 0.9))
        put(im, tag, 970, 650, anchor="rm", alpha=seg(t, 0.75, 1.05))
        rng = np.random.default_rng(int(t * 9))
        hexs = "\n".join(" ".join(f"{v:02X}" for v in rng.integers(0, 256, 3)) for _ in range(9))
        put(im, text(hexs, 32, "#B9AFA5", "mono", gap=0.3), 970, 740, anchor="rt", alpha=seg(t, 0.7, 1.0) * 0.8)
        q = out3(seg(t, 0.75, 1.15))
        x, y = 115, 960
        glitch = 1 - seg(t, 0.75, 1.35)
        g = glow(big, "#FF8A4A", 34, 0.9)
        put(im, g, x + big.width / 2, y, alpha=q * 0.75)
        if glitch > 0 and q > 0:
            slice_h = big.height // 7 + 1
            for k in range(7):
                part = big.crop((0, k * slice_h, big.width, min(big.height, (k + 1) * slice_h)))
                off = float(np.sin(k * 12.9 + int(t * 24) * 7.3)) * 70 * glitch
                put(im, tint(part, "#FF3B1F"), x + off + 14 * glitch, y - big.height / 2 + k * slice_h, alpha=0.5 * q, anchor="lt")
                put(im, part, x + off, y - big.height / 2 + k * slice_h, alpha=q, anchor="lt")
        else:
            put(im, big, x, y, anchor="lm", alpha=q)
        put(im, reveal(note, seg(t, 1.4, 2.2), 0.03), 90, 1320, anchor="lm")

        def wf(d, s):
            for k, v in enumerate(wave):
                a = 4 + 34 * v * (0.5 + 0.5 * math.sin(t * 7 + k * 0.4))
                d.line([(90 + k * 4.75) * s, (1560 - a) * s, (90 + k * 4.75) * s, (1560 + a) * s], rgb("#8F6A55"), 2 * s)

        put(im, aa(W, H, wf), 540, 960, alpha=seg(t, 0.4, 1.0))
        y = int((t * 520) % H)
        put(im, new(W, 4, "#FFFFFF16"), 540, y)
        return im

    return frame


@effect(12, "瓷白錶盤", "選用：最多 3 張頭像或小圖（繞著錶盤轉）",
        {"標題": "十年來的客人", "小字": "回診人次", "數字": "17,450"}, 4.0)
def e12(c):
    bg = paper("#EFEEE9", amp=3)
    title = text(c["標題"], 48, "#4B4641", "serif", 600, spacing=14, max_w=940)
    small = text(c["小字"], 46, "#77706A", wght=600)
    dial = radial(660, 660, 250, 200, 620, "#FFFFFF", "#E6E3DD")
    dial = mask_with(dial, disc(660))
    avatars = []
    for i in range(min(3, len(c.srcs))):
        a = disc(166, "#FFFFFF")
        put(a, circle(c.still(i), 150), 83, 83)
        avatars.append(a)

    def frame(t):
        im = bg.copy()
        cx, cy = 540, 980
        a = out3(seg(t, 0, 0.8))

        def rings(d, s):
            for k, r in enumerate((395, 475)):
                d.arc([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], -90 + k * 60,
                      -90 + k * 60 + 360 * inout(seg(t, 0.2 + k * 0.2, 1.4 + k * 0.2)), rgb("#CFC9C0"), 2 * s)

        im.alpha_composite(aa(W, H, rings))
        warm = glow(dial, "#F2793A", 60, 1.0)
        put(im, warm, cx + 40 * math.cos(t * 1.3 + 2.6), cy + 34 * math.sin(t * 1.3 + 2.6), alpha=0.75 * a)
        shadow(im, dial, cx, cy, 40, 0.22 * a, 18, 36, scale=lerp(0.86, 1, a))
        put(im, dial, cx, cy, lerp(0.86, 1, back(seg(t, 0, 0.9))), seg(t, 0, 0.3))
        put(im, small, cx, cy - 120, alpha=seg(t, 0.5, 0.9))
        num = odometer(c["數字"], seg(t, 0.5, 2.4), 170, "#1B1917", "num", 700)
        if num.width > 580:
            num = contain(num, 580, 400)
        put(im, num, cx, cy + 40, alpha=seg(t, 0.4, 0.7))
        for i in range(3):
            dot = seg(t, 1.0 + i * 0.15, 1.4 + i * 0.15)
            ImageDraw.Draw(im).ellipse([cx - 36 + i * 36 - 7, cy + 190 - 7, cx - 36 + i * 36 + 7, cy + 197],
                                       rgb(mix("#EFEEE9", "#F2793A", dot)))
        for i, av in enumerate(avatars):
            q = seg(t, 0.7 + i * 0.3, 1.2 + i * 0.3)
            ang = math.radians(-135 + i * 125) + t * 0.35
            r = lerp(640, 400, out3(q))
            x, y = cx + r * math.cos(ang), cy + r * math.sin(ang)
            shadow(im, av, x, y, 18, 0.28 * q, 0, 14)
            put(im, av, x, y, lerp(0.6, 1.0, q) * (1 + 0.1 * math.sin(ang)), seg(q, 0, 0.5))
        put(im, title, 540, 340, alpha=seg(t, 0.2, 0.8))
        return im

    return frame


@effect(13, "秤重讀數", "選用：1 個商品（放在秤盤上）",
        {"小標": "這次量到", "數值": "62.4", "單位": "kg", "目標": "60.0", "差距字": "還差"}, 4.0)
def e13(c):
    bg = new(color="#17171A")
    d = ImageDraw.Draw(bg)
    d.polygon([(620, 0), (1080, 0), (1080, 360)], rgb("#C8103F"))
    panel = box(990, 460, 6, "#F2F1EE")
    small = text(c["小標"], 40, "#222222", wght=700)
    unit = text(c["單位"], 96, "#17171A", "num", 700)
    dec = len(c["數值"].split(".")[1]) if "." in c["數值"] else 0
    diff = abs(c.num("數值") - c.num("目標"))
    tag = box(420, 110, 4, "#C8103F")
    put(tag, text(f"{c['差距字']} {diff:.{dec}f}", 60, wght=900, max_w=390), 210, 55)
    goal = text(f"目標 {c['目標']}", 40, "#222222", wght=700)
    cup = bowl(520, "#BDBBB6")
    ball = sphere(280, "#C8103F")
    side = bowl(360, "#D9D7D2").rotate(90, BICUBIC, expand=True)

    def frame(t):
        im = bg.copy()
        a = out3(seg(t, 0, 0.6))
        arcs = aa(W, H, lambda d, s: (d.arc([-180 * s, 640 * s, 760 * s, 1580 * s], 110 + t * 25, 250 + t * 25, rgb("#C8103F"), 70 * s),
                                       d.ellipse([220 * s, 660 * s, 860 * s, 1300 * s], outline=rgb("#050506"), width=22 * s),
                                       d.pieslice([-420 * s, 1430 * s, 480 * s, 2330 * s], 270, 360, rgb("#C8103F")),
                                       d.arc([620 * s, 1520 * s, 1360 * s, 2260 * s], 160, 300 + 40 * a, rgb("#EDEBE6"), 60 * s)))
        im.alpha_composite(arcs)
        put(im, side, -20 + a * 30, 980, alpha=a)
        put(im, cup, 540, 1440 - (1 - a) * -200, anchor="mb", alpha=a)
        for k, (wd, y) in enumerate(((260, 1450), (340, 1488))):
            put(im, box(wd, 34, 10, "#A9A7A2"), 540, y + (1 - a) * 200, alpha=a)
        drop = seg(t, 0.25, 0.95)
        bounce = abs(math.sin(drop * math.pi * 2.5)) * (1 - drop) * 110
        obj = fit_subject(c.src().at(t), 340, 360) if c.src() else ball
        y = lerp(500, 1175, min(1, drop * 2.2)) - (bounce if drop > 0.4 else 0)
        put(im, obj, 540, y, anchor="mb", alpha=seg(t, 0.25, 0.45))
        py = 260 - (1 - a) * 520
        shadow(im, panel, 540, py + 230, 30, 0.45, 0, 24)
        put(im, panel, 540, py, anchor="mt")
        put(im, small, 90, py + 60, anchor="lm")
        num = odometer(c["數值"], seg(t, 0.4, 2.2), 300, "#17171A", "num", 700)
        if num.width > 720:
            num = contain(num, 720, 400)
        put(im, num, 90, py + 260, anchor="lm")
        put(im, unit, 100 + num.width + 20, py + 330, anchor="lm")
        r = box(990, 150, 4, "#F2F1EE")
        dr = ImageDraw.Draw(r)
        for k in range(40):
            x = 250 + k * 18
            dr.line([x, 20, x, 70 if k % 5 == 0 else 48], rgb("#55524D"), 2)
        mx = 250 + 18 * lerp(2, 30, inout(seg(t, 0.5, 2.2)))
        dr.polygon([(mx - 16, 110), (mx + 16, 110), (mx, 76)], rgb("#C8103F"))
        put(r, goal, 40, 75, anchor="lm")
        put(im, r, 540, 1640, alpha=seg(t, 0.4, 0.8))
        q = seg(t, 2.25, 2.7)
        if q > 0:
            put(im, tag, lerp(1400, 790, back(q)), 1640)
        return im

    return frame


@effect(14, "長卷下降", "必要：1 張以上長圖或風景圖（由上到下接起來）",
        {"標題": "第一次看屋", "章": "一", "字卡": "你真正需要的是,花六百元台幣,先看這三件事"}, 5.0)
def e14(c):
    parts = []
    for i in range(len(c.srcs)):
        pic = c.still(i)
        p = pic.resize((W, int(pic.height * W / pic.width)), LANCZOS)
        flat = new(W, p.height, "#6B7F58")
        flat.alpha_composite(p)
        parts.append(flat)
    total = sum(p.height for p in parts)
    if total < H * 1.5:
        z = H * 1.5 / total
        parts = [cover(p, int(W * z), int(p.height * z)) for p in parts]
        parts = [p.crop(((p.width - W) // 2, 0, (p.width - W) // 2 + W, p.height)) for p in parts]
        total = sum(p.height for p in parts)
    scroll = new(W, total)
    y = 0
    for p in parts:
        scroll.paste(p, (0, y))
        y += p.height

    def banner(s_, seal, w=860):
        b = box(w, 120, 4, "#EDE6D1", "#5B5240", 3)
        stamp = box(80, 80, 8, "#B8402F")
        put(stamp, text(seal, 46, "#FFF4E2", "kai"), 40, 40)
        put(b, stamp, 70, 60)
        put(b, text(s_, 58, "#2C261C", "serif", 800, max_w=w - 190), w / 2 + 50, 60)
        return b

    title = banner(c["標題"], c["章"], 760)
    cards = [banner(s_, "行", 880) for s_ in c.items("字卡")]
    each = (c.D - 0.4) / max(len(cards), 1)

    def frame(t):
        k = inout(seg(t, 0.2, c.D - 0.2))
        off = (scroll.height - H) * (0.12 * seg(t, 0, c.D) + 0.88 * k)
        im = scroll.crop((0, int(off), W, int(off) + H))
        d = ImageDraw.Draw(im, "RGBA")
        d.rectangle([14, 14, W - 15, H - 15], outline=(237, 230, 209, 230), width=10)
        for j in range(5):
            yy = int((j * 430 - off * 0.45) % (H + 200)) - 100
            x = -80 if j % 2 else 700
            cloud = box(460, 18, 9, "#EDE6D150")
            put(im, cloud, x + math.sin(t + j) * 40, yy, anchor="lm")
        a = out3(seg(t, 0.1, 0.6))
        shadow(im, title, 540, 330, 18, 0.35 * a)
        put(im, title, 540, 330 - (1 - a) * 220, alpha=a)
        if cards:
            i = min(int(max(t - 0.4, 0) / each), len(cards) - 1)
            u = t - 0.4 - i * each
            q = out3(seg(u, 0, 0.35))
            shadow(im, cards[i], 540, 1520, 18, 0.35 * q)
            put(im, cards[i], 540 + (1 - q) * (-500 if i % 2 else 500), 1520, alpha=q)
        return im

    return frame


@effect(15, "金線片尾", "選用：第 1 張＝中央徽記，第 2 張＝底部裝飾圖",
        {"店名": "老巷小館", "按鈕": "追蹤老巷小館"}, 4.0)
def e15(c):
    emblem = fit_subject(c.still(0), 250, 250) if c.src() else sphere(120, "#E7A64A")
    deco = fit_subject(c.still(1), 900, 460) if len(c.srcs) > 1 else None
    letters = [text(ch, 84, "#F5E6C8", "serif", 700) for ch in c["店名"]]
    sp = 34
    total = sum(l.width for l in letters) + sp * max(len(letters) - 1, 0)
    sc = min(1.0, 960 / max(total, 1))
    btn = box(600, 124, 62, "#F4F1EA")
    put(btn, text(c["按鈕"], 52, "#14110D", wght=900, max_w=530), 300, 62)

    def frame(t):
        im = new(color="#080604")
        cx, cy = 540, 760
        put(im, radial(1200, 1200, 600, 600, 560, "#B9801F66", "#00000000"), cx, cy, alpha=seg(t, 0, 1.2))

        def orbit(d, s):
            for k, ang in enumerate((0, 60, 120)):
                p = inout(seg(t, 0.1 + k * 0.18, 1.2 + k * 0.18))
                a = math.radians(ang + t * 9)
                pts = []
                for j in range(int(120 * p) + 1):
                    u = j / 120 * math.tau
                    ex, ey = 360 * math.cos(u), 135 * math.sin(u)
                    pts.append(((cx + ex * math.cos(a) - ey * math.sin(a)) * s, (cy + ex * math.sin(a) + ey * math.cos(a)) * s))
                if len(pts) > 1:
                    d.line(pts, rgb("#E9B75A"), 3 * s, joint="curve")
                u = t * (1.7 + k * 0.35) + k * 2
                ex, ey = 360 * math.cos(u), 135 * math.sin(u)
                x, y = cx + ex * math.cos(a) - ey * math.sin(a), cy + ex * math.sin(a) + ey * math.cos(a)
                if p > 0.9:
                    d.ellipse([(x - 9) * s, (y - 9) * s, (x + 9) * s, (y + 9) * s], rgb("#FFF2CE"))

        lines = aa(W, H, orbit)
        light(im, glow_full(lines), 0.9)
        im.alpha_composite(lines)
        a = seg(t, 0.4, 1.1)
        put(im, glow(emblem, "#FFB347", 50, 1.0), cx, cy, alpha=a * (0.75 + 0.25 * math.sin(t * 3)))
        put(im, emblem, cx, cy, lerp(0.5, 1, back(a)), a)
        x = 540 - total * sc / 2
        for i, l in enumerate(letters):
            p = out3(seg(t, 1.0 + i * 0.12, 1.5 + i * 0.12))
            w = l.width * sc
            put(im, l, x + w / 2, 1130 + (1 - p) * 36, sc, p, soft=(1 - p) * 8)
            x += w + sp * sc
        q = seg(t, 1.9, 2.35)
        if q > 0:
            s = back(q) * (1 + 0.025 * math.sin((t - 2.35) * 7) * seg(t, 2.35, 2.6))
            put(im, glow(btn, "#FFD27A", 34, 0.8), 540, 1290, s, q * 0.6)
            put(im, btn, 540, 1290, s, seg(q, 0, 0.5))
        if deco is not None:
            d_ = out3(seg(t, 0.6, 1.5))
            put(im, deco, 540, 1840 + (1 - d_) * 140, anchor="mb", alpha=d_)
        return im

    return frame


def glow_full(layer):
    small = layer.resize((W // 6, H // 6), BILINEAR)
    base = Image.new("RGBA", small.size, (0, 0, 0, 255))
    base.alpha_composite(small)
    out = base.filter(ImageFilter.GaussianBlur(5)).resize((W, H), BILINEAR)
    return out


def gear(r, teeth, color, hole=0.28):
    d_ = int(r * 2 + 20)

    def fn(d, s):
        c = d_ / 2 * s
        pts = []
        for i in range(teeth * 4):
            a = i / (teeth * 4) * math.tau
            rr = (r if i % 4 in (1, 2) else r * (1 - 1.7 / teeth)) * s
            pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
        d.polygon(pts, rgb(color))
        for k in range(5):
            a = k / 5 * math.tau
            x, y = c + r * 0.52 * s * math.cos(a), c + r * 0.52 * s * math.sin(a)
            h = r * 0.17 * s
            d.ellipse([x - h, y - h, x + h, y + h], (0, 0, 0, 0))
        d.ellipse([c - r * hole * s, c - r * hole * s, c + r * hole * s, c + r * hole * s],
                  rgb(mix(color, "#000000", 0.2)))

    return aa(d_, d_, fn)


def solid3d(im, depth=26):
    """把平面圖形加上厚度與柔和打光。"""
    out = new(im.width + depth, im.height + depth)
    side = tint(im, mix(dominant(im), "#2A1650", 0.45))
    for k in range(depth, 0, -2):
        out.alpha_composite(side, (k, k))
    arr = np.array(im, np.float32)
    yy = np.linspace(1.18, 0.86, im.height, dtype=np.float32)[:, None, None]
    arr[..., :3] = np.clip(arr[..., :3] * yy, 0, 255)
    out.alpha_composite(Image.fromarray(arr.astype(np.uint8), "RGBA"))
    return out


def dominant(im):
    a = np.asarray(im)
    m = a[..., 3] > 200
    return tuple(int(v) for v in a[m][:, :3].mean(0)) if m.any() else (128, 128, 128)


@effect(16, "黏土比例", "選用：1 張圖（放在大齒輪中央）",
        {"標題": "小小\n一步", "小輪": "小輪", "大輪": "大輪", "齒比": "3", "單位": "圈"}, 4.5)
def e16(c):
    bg = gradient(W, H, [(0, "#F2B75A"), (0.6, "#F2922F"), (1, "#E75F1B")])
    ratio = max(c.num("齒比"), 1.0)
    big = gear(330, 30, "#B9A5E8")
    small = gear(135, 12, "#F6CF4E")
    title = text(c["標題"], 230, "#FFF3D6", wght=900, align="left", gap=0.02, max_w=960)
    hub = circle(c.still(), 190) if c.src() else None

    def frame(t):
        im = bg.copy()
        a = out3(seg(t, 0, 0.8))
        turn = max(t - 0.8, 0) * 1.35
        big_c, small_c = (690, 1300), (800, 795)
        g1 = solid3d(big.rotate(-turn * 360 / ratio, BICUBIC), 34)
        g2 = solid3d(small.rotate(turn * 360, BICUBIC), 24)
        for g, (x, y), q in ((g1, big_c, a), (g2, small_c, out3(seg(t, 0.25, 1.0)))):
            y2 = y + (1 - q) * 700
            shadow(im, g, x, y2, 40, 0.3, 24, 44)
            put(im, g, x, y2)
        if hub is not None:
            put(im, hub, big_c[0], big_c[1] + (1 - a) * 700)
        b = out3(seg(t, 0.2, 0.9))
        put(im, title, 80 - (1 - b) * 300, 330, anchor="lt", alpha=b)
        for k, (name, val, pos, anchor_pt) in enumerate((
                (c["小輪"], turn, (420, 930), small_c), (c["大輪"], turn / ratio, (420, 1600), (big_c[0], big_c[1] + 150)))):
            q = out3(seg(t, 0.9 + k * 0.3, 1.35 + k * 0.3))
            if q <= 0:
                continue
            ImageDraw.Draw(im).line([anchor_pt, (anchor_pt[0], pos[1]), pos], rgb("#2A2016"), 3)
            ImageDraw.Draw(im).ellipse([anchor_pt[0] - 10, anchor_pt[1] - 10, anchor_pt[0] + 10, anchor_pt[1] + 10], rgb("#2A2016"))
            lab = box(430, 108, 18, "#1B140F")
            put(lab, text(f"{name}：{int(val)} {c['單位']}", 56, wght=900, max_w=390), 215, 54)
            put(im, lab, pos[0], pos[1], lerp(0.7, 1, back(seg(t, 0.9 + k * 0.3, 1.35 + k * 0.3))), q)
        return im

    return frame


@effect(17, "重力網格", "選用：1 張圖（做成滾動的球）",
        {"編號": "02", "標題": "為什麼整間店都被它拖垮", "清單": "食材,利潤,人事,水電,行銷,休假", "亮第幾個": "2",
         "大字": "房租", "金額": "每月 18 萬"}, 4.5)
def e17(c):
    bg = paper("#CBD8CC", amp=5)
    ink = "#17211A"
    items = c.items("清單")[:7]
    hot = int(c.num("亮第幾個")) - 1
    no = text(c["編號"], 70, ink, "num", 700)
    title = text(c["標題"], 62, ink, wght=900, max_w=780, align="left")
    big = text(c["大字"], 180, "#D6281E", wght=900, max_w=640)
    import re

    m = re.search(r"[\d.]+", c["金額"])
    ball = circle(c.still(), 200) if c.src() else sphere(200, "#6F7A72")
    if c.src():
        sh = sphere(200, "#FFFFFF", spec=0.4)
        arr = np.array(ball, np.float32)
        arr[..., :3] *= np.clip(np.asarray(sh, np.float32)[..., :1] / 215, 0.25, 1.15)
        ball = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    def frame(t):
        im = bg.copy()
        d = ImageDraw.Draw(im)
        balls = [(lerp(1250, 700, out3(seg(t, 0, 2.2))), 1260 + 30 * math.sin(t * 1.4), 1.0),
                 (lerp(-200, 360, out3(seg(t, 0.6, 2.8))), 1580 + 25 * math.sin(t * 1.1 + 2), 0.65)]

        def project(u, v):
            persp = 0.3 + 0.7 * v ** 1.5
            x = 540 + (u - 0.5) * 2300 * persp
            y = 1000 + 920 * v ** 1.35
            for bx, by, size in balls:
                dist = math.hypot(x - bx, (y - by - 80) * 1.4)
                y += 120 * size * math.exp(-(dist / 190) ** 2)
            return x, y

        def grid(dr, s):
            col = rgb("#41584A", 190)
            for i in range(25):
                dr.line([tuple(q * s for q in project(i / 24, j / 40)) for j in range(41)], col, int(1.6 * s))
            for j in range(19):
                dr.line([tuple(q * s for q in project(i / 60, j / 18)) for i in range(61)], col, int(1.6 * s))

        put(im, aa(W, H, grid), 540, 960, alpha=seg(t, 0, 0.7))
        for bx, by, size in balls:
            spin = ball.rotate(-bx * 0.5, BICUBIC) if c.src() else ball
            put(im, spin, bx, by + 60, size)
        d = ImageDraw.Draw(im)
        a = out3(seg(t, 0, 0.5))
        d.rectangle([60, 250, 60 + 960 * a, 258], rgb(ink))
        put(im, no, 70, 335, anchor="lm", alpha=a)
        x = 70
        rng = np.random.default_rng(4)
        while x < 200:
            w = int(rng.integers(2, 8))
            d.rectangle([x, 390, x + w, 430], rgb(ink, int(255 * a)))
            x += w + 4
        put(im, title, 225, 345, anchor="lm", alpha=a)
        d.rectangle([60, 450, 60 + 960 * a, 453], rgb(ink))
        for i, name in enumerate(items):
            q = out3(seg(t, 0.2 + i * 0.1, 0.6 + i * 0.1))
            if q <= 0:
                continue
            y = 490 + i * 116
            lit = i == hot and t > 1.3
            row = box(250, 100, 4, ink if lit else "#00000000")
            put(row, text(name, 46, "#F2F5F0" if lit else ink, wght=900, max_w=220), 16, 38, anchor="lm")
            ImageDraw.Draw(row).rectangle([16, 76, 16 + int(210 * q * (0.3 + 0.7 * abs(math.sin(i * 2.7)))), 84],
                                          rgb("#D6281E" if lit else "#51635A"))
            put(im, row, 60 - (1 - q) * 120, y, anchor="lt", alpha=q)
        b = seg(t, 1.35, 1.8)
        if b > 0:
            put(im, big, 360, 620, lerp(1.5, 1, out3(b)), b, anchor="lm", soft=(1 - b) * 10)
            money = c["金額"]
            if m:
                final = float(m.group())
                val = final * out3(seg(t, 1.6, 2.8))
                dec = len(m.group().split(".")[1]) if "." in m.group() else 0
                money = money[: m.start()] + f"{val:.{dec}f}" + money[m.end():]
            put(im, text(money, 80, ink, wght=900, max_w=640), 366, 780, anchor="lm", alpha=seg(t, 1.6, 2.0))
        return im

    return frame


@effect(18, "立體剖面", "必要：1–3 張物件圖（去背最好）",
        {"標題": "髮絲的斷面", "副標": "健康的頭髮", "便條": "毛鱗片\n一片片疊著\n像屋瓦", "縮圖字": "健康,受損後,修護後"}, 4.5)
def e18(c):
    bg = paper("#EAE4CE", amp=5)
    ink = "#2B261C"
    title = text(c["標題"], 100, ink, "serif", 800, max_w=940, align="left")
    sub = text(c["副標"], 44, "#6B6350", wght=600, align="left")
    n = len(c.srcs[:3])
    mains = [fit_subject(c.still(i), 940, 760) for i in range(n)]
    names = c.items("縮圖字")
    thumbs = []
    for i in range(n):
        b = box(290, 300, 20, "#F6F2E2", "#8A8164", 3)
        put(b, fit_subject(c.still(i), 250, 190), 145, 118)
        put(b, text(names[i] if i < len(names) else " ", 38, ink, wght=800, max_w=260), 145, 256)
        thumbs.append(b)
    lines = c["便條"].split("\n")
    note = box(440, 90 + 64 * len(lines), 6, "#F5D96B")
    for k, l in enumerate(lines):
        put(note, text(l, 54 if k == 0 else 44, ink, wght=900 if k == 0 else 600, max_w=390), 30, 62 + k * 66, anchor="lm")
    each = c.D / n

    def frame(t):
        im = bg.copy()
        i = min(int(t / each), n - 1)
        u = t - i * each
        a = out3(seg(t, 0, 0.7))
        put(im, title, 80, 310 - (1 - a) * 40, anchor="lm", alpha=a)
        put(im, sub, 84, 405, anchor="lm", alpha=seg(t, 0.25, 0.75))
        k = out3(seg(u, 0, 0.5))
        bob = math.sin(t * 2) * 14
        ang = math.sin(t * 0.9) * 4
        if i > 0 and k < 1:
            put(im, mains[i - 1], 540 - 600 * k, 960 + bob, 1, 1 - k, ang)
        x = 540 + (600 * (1 - k) if i else 0)
        sc = (lerp(0.7, 1.0, back(seg(u, 0, 0.8), 1.2)) if i == 0 else 1.0) * (1 + 0.04 * seg(u, 0, each))
        shadow(im, mains[i], x, 960 + bob, 50, 0.28 * k, 10, 70, scale=sc, angle=ang)
        put(im, mains[i], x, 960 + bob, sc, k, ang)
        q = seg(t, 1.0, 1.45)
        if q > 0:
            nx, ny = 300, 640
            p = out3(seg(t, 1.3, 1.7))

            def fn(d, s):
                ex, ey = lerp(nx, 540, p), lerp(ny + 100, 900 + bob, p)
                d.line([nx * s, (ny + 100) * s, ex * s, ey * s], rgb(ink), 4 * s)
                d.ellipse([(ex - 12) * s, (ey - 12) * s, (ex + 12) * s, (ey + 12) * s], rgb(ink))

            im.alpha_composite(aa(W, H, fn))
            shadow(im, note, nx, ny, 22, 0.3 * q, 6, 18, angle=-3)
            put(im, note, nx, ny - (1 - out3(q)) * 120, lerp(1.2, 1, out3(q)), q, -3)
        xs = [540 + (j - (n - 1) / 2) * 320 for j in range(n)]
        for j, th in enumerate(thumbs):
            r = out3(seg(t, 0.5 + j * 0.12, 1.0 + j * 0.12))
            y = 1560 + (1 - r) * 300 - (16 if j == i else 0)
            put(im, th, xs[j], y, 1.04 if j == i else 0.94, r * (1 if j == i else 0.7))
            if j == i and r > 0.9:
                ImageDraw.Draw(im).rounded_rectangle([xs[j] - 156, y - 162, xs[j] + 156, y + 162], 24, outline=rgb("#6C7A2E"), width=7)
        return im

    return frame


@effect(19, "車削幾何", "選用：幾張圖（切成圓片混在幾何物件裡）",
        {"中央字": "每一步\n都講究", "主色": "#C8103F", "副色": "#17998A"}, 4.0)
def e19(c):
    red, teal = c["主色"], c["副色"]
    objs = [sphere(290, teal), sphere(250, red), bowl(380, "#E4E2DE"), bowl(300, "#CFCDC8").rotate(90, BICUBIC, expand=True),
            sphere(150, "#E8E6E2"), bowl(340, red).rotate(180, BICUBIC)]
    for i in range(len(c.srcs)):
        coin = disc(300, "#F2F1EE")
        put(coin, circle(c.still(i), 262), 150, 150)
        objs.insert(i * 2 + 1, coin)
    bg = new(color="#151518")
    d = ImageDraw.Draw(bg)
    for x, y, w, h, col in ((0, 0, 270, 330, "#E9E7E2"), (680, 0, 400, 300, red), (0, 1580, 560, 340, red),
                            (830, 1380, 250, 540, "#E9E7E2"), (0, 700, 140, 480, "#E9E7E2")):
        d.rectangle([x, y, x + w, y + h], rgb(col))
    badge = disc(600, "#EDEBE7")
    put(badge, disc(520, "#A50D33"), 300, 300)
    inner = mask_with(radial(480, 480, 170, 130, 440, mix(red, "#FFFFFF", 0.15), mix(red, "#000000", 0.4)), disc(480))
    put(badge, inner, 300, 300)
    word = text(c["中央字"], 112, "#FFFFFF", wght=900, max_w=430, gap=0.1)
    put(badge, word, 300, 300)
    slots = [(140, 300), (540, 330), (930, 520), (120, 1000), (960, 1100), (190, 1500), (580, 1560), (930, 1650)]

    def frame(t):
        im = bg.copy()
        d = ImageDraw.Draw(im)
        for cx, cy in ((120, 1720), (980, 140)):
            d.rectangle([cx - 40, cy - 40, cx + 40, cy + 40], rgb(red))
            d.line([cx - 22, cy, cx + 22, cy], rgb("#EDEBE7"), 8)
            d.line([cx, cy - 22, cx, cy + 22], rgb("#EDEBE7"), 8)
        for i, (x, y) in enumerate(slots):
            o = objs[(i + int(t / 1.4)) % len(objs)]
            q = back(seg(t, i * 0.07, 0.6 + i * 0.07))
            swap = seg((t % 1.4), 0, 0.35) if t >= 1.4 else 1
            ox = math.sin(t * 1.6 + i * 1.7) * 55
            oy = math.cos(t * 1.2 + i * 2.3) * 55
            ang = math.sin(t * 0.8 + i) * 25
            sc = q * lerp(0.6, 1, back(swap))
            shadow(im, o, x + ox, y + oy, 28, 0.45 * clamp(sc), 18, 30, scale=max(sc, 0.05), angle=ang)
            put(im, o, x + ox, y + oy, sc, 1, ang)
        b = seg(t, 0.35, 0.95)
        shadow(im, badge, 540, 960, 40, 0.6 * b, 0, 30)
        put(im, badge, 540, 960, back(b) * (1 + 0.02 * math.sin(t * 4)), seg(b, 0, 0.4))
        p = seg(t, 1.2, 3.6)
        ax, ay = lerp(80, 760, p), lerp(1650, 1150, p)

        def arrow(dr, s):
            pts = [(0, -130), (90, -30), (40, -30), (40, 110), (-40, 110), (-40, -30), (-90, -30), (0, -130)]
            dr.line([((ax + x) * s, (ay + y) * s) for x, y in pts], rgb("#FFFFFF", 200), 5 * s)

        put(im, aa(W, H, arrow), 540, 960, alpha=math.sin(p * math.pi))
        return im

    return frame


def smooth_path(pts, steps=24):
    out = []
    p = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = (np.array(v, float) for v in p[i - 1:i + 3])
        for j in range(steps):
            u = j / steps
            v = 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
            out.append((float(v[0]), float(v[1])))
    out.append(tuple(map(float, pts[-1])))
    return out


@effect(20, "版畫線路", "必要：1 張主體圖（去背最好）",
        {"字幕": "每一條線路都有它的工作", "路徑點": ""}, 4.5)
def e20(c):
    bg = paper("#EDE5CF", amp=9)
    obj = fit_subject(c.still(), 960, 1150)
    ox, oy = 540 - obj.width // 2, 880 - obj.height // 2
    if c["路徑點"]:
        pts = [(ox + float(a) * obj.width, oy + float(b) * obj.height)
               for a, b in (p.split(",") for p in c["路徑點"].replace("；", ";").split(";"))]
        paths = [smooth_path(pts)]
    else:
        # 在主體內縮的範圍取彼此遠離的點，連成三條線
        mask = np.asarray(obj.getchannel("A")) > 128
        inside = ndimage.binary_erosion(mask, iterations=max(4, min(obj.size) // 18))
        ys, xs = np.nonzero(inside if inside.any() else mask)
        rng = np.random.default_rng(8)
        idx = rng.choice(len(xs), min(600, len(xs)), replace=False)
        cand = np.stack([xs[idx], ys[idx]], 1).astype(float)
        hub = cand[np.argmin(((cand - cand.mean(0)) ** 2).sum(1))]
        chosen = [hub]
        for _ in range(6):
            dist = np.min([((cand - q) ** 2).sum(1) for q in chosen], axis=0)
            chosen.append(cand[np.argmax(dist)])
        paths = []
        for end, mid in ((1, 4), (2, 5), (3, 6)):
            m = (hub + chosen[mid]) / 2
            paths.append(smooth_path([tuple(hub + (ox, oy)), tuple(m + (ox, oy)), tuple(chosen[end] + (ox, oy))]))
    sub = text(c["字幕"], 48, "#3A3022", "serif", 800, max_w=960)

    def frame(t):
        im = bg.copy()
        a = out3(seg(t, 0, 0.8))
        z = lerp(1.08, 1.0, a) + 0.03 * seg(t, 0.8, c.D)
        shadow(im, obj, 540, 880, 30, 0.2 * a, 0, 24, scale=z)
        put(im, obj, 540, 880, z, a)
        tf = lambda q: (540 + (q[0] - 540) * z, 880 + (q[1] - 880) * z)
        shown = []
        for k, path in enumerate(paths):
            p = inout(seg(t, 0.8 + k * 0.45, 2.4 + k * 0.45))
            n = int(len(path) * p)
            if n > 1:
                shown.append([tf(q) for q in path[:n]])

        def lines(d, s, w):
            for pl in shown:
                d.line([(x * s, y * s) for x, y in pl], rgb("#FFFFFF"), int(w * s), joint="curve")
                for j in list(range(0, len(pl), 24)) + [len(pl) - 1]:
                    x, y = pl[j]
                    r = 7 + 3 * math.sin(t * 6 + j)
                    d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], rgb("#FFFFFF"))

        if shown:
            core = aa(W, H, lambda d, s: lines(d, s, 6))
            put(im, glow(core, "#3A1D00", 10, 3.0), 540, 960, alpha=0.75)
            put(im, glow(core, "#FFE9B0", 22, 1.6), 540, 960, alpha=0.65)
            im.alpha_composite(core)
            d = ImageDraw.Draw(im)
            for pl in shown:
                x, y = pl[-1]
                L = 26 + 10 * math.sin(t * 14)
                d.line([x - L, y, x + L, y], rgb("#FFFFFF"), 3)
                d.line([x, y - L, x, y + L], rgb("#FFFFFF"), 3)
        put(im, sub, 540, 1620, alpha=seg(t, 1.0, 1.6))
        return im

    return frame
