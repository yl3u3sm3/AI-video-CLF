"""特效庫共用工具：素材讀取、綠幕去背、文字、合成、輸出。只用本機已裝的 numpy、Pillow、scipy、FFmpeg。"""
import functools
import io
import math
import os
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy import ndimage

W, H, FPS = 1080, 1920, 30
LANCZOS = Image.Resampling.LANCZOS
BILINEAR = Image.Resampling.BILINEAR
BICUBIC = Image.Resampling.BICUBIC


# ---------------- 時間與緩動 ----------------
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def seg(t, a, b):
    """t 落在 a~b 之間時回傳 0~1。"""
    return clamp((t - a) / max(b - a, 1e-6))


def out3(p):
    return 1 - (1 - p) ** 3


def inout(p):
    return p * p * (3 - 2 * p)


def back(p, s=1.7):
    p -= 1
    return p * p * ((s + 1) * p + s) + 1


def lerp(a, b, p):
    return a + (b - a) * p


def rgb(c, a=255):
    if isinstance(c, str):
        c = c.strip().lstrip("#")
        if len(c) == 8:
            a = int(c[6:8], 16)
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)
    return (c[0], c[1], c[2], a if len(c) < 4 else c[3])


def mix(c1, c2, p):
    a, b = rgb(c1), rgb(c2)
    return tuple(int(lerp(a[i], b[i], p)) for i in range(4))


# ---------------- 工具程式位置 ----------------
@functools.lru_cache(None)
def tool(name):
    found = shutil.which(name)
    if found:
        return found
    # 新開的程序可能還沒吃到 PATH，直接讀登錄檔
    try:
        import winreg

        paths = []
        for root, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                          (winreg.HKEY_CURRENT_USER, "Environment")):
            with winreg.OpenKey(root, key) as k:
                paths.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
        found = shutil.which(name, path=os.pathsep.join(paths))
    except OSError:
        found = None
    if not found:
        raise SystemExit(f"找不到 {name}")
    return found


# ---------------- 字型與文字 ----------------
FONTS = {
    "sans": "NotoSansTC-VF.ttf",
    "serif": "NotoSerifTC-VF.ttf",
    "kai": "kaiu.ttf",
    "italic": "georgiai.ttf",
    "georgia": "georgia.ttf",
    "mono": "consola.ttf",
    "num": "bahnschrift.ttf",
}


@functools.lru_cache(512)
def font(size, kind="sans", wght=700):
    base = os.environ.get("FONT_DIR", "")  # 空白＝讓 Pillow 找系統字型
    try:
        f = ImageFont.truetype(os.path.join(base, FONTS[kind]), max(int(size), 4))
    except OSError:
        f = ImageFont.truetype(os.path.join(base, "msjhbd.ttc"), max(int(size), 4))
    if kind in ("sans", "serif"):
        try:
            f.set_variation_by_axes([wght])
        except (OSError, AttributeError):
            pass
    return f


@functools.lru_cache(1024)
def _text(s, size, fill, kind, wght, spacing, stroke, stroke_fill, align, gap):
    f = font(size, kind, wght)
    lines = s.split("\n")
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * (1 + gap) * (0.86 if kind in ("sans", "serif") else 1))
    widths = [f.getlength(l) + spacing * max(len(l) - 1, 0) for l in lines]
    pad = int(stroke + size * 0.25) + 2
    w = int(max(widths + [1])) + pad * 2
    h = lh * (len(lines) - 1) + asc + desc + pad * 2
    im = Image.new("RGBA", (w, h), (fill[0], fill[1], fill[2], 0))
    d = ImageDraw.Draw(im)
    for i, line in enumerate(lines):
        x = pad if align == "left" else pad + (w - 2 * pad - widths[i]) / (1 if align == "right" else 2)
        y = pad + i * lh
        kw = dict(font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        if spacing:
            for ch in line:
                d.text((x, y), ch, **kw)
                x += f.getlength(ch) + spacing
        else:
            d.text((x, y), line, **kw)
    box = im.getbbox()
    if box:
        m = 4
        im = im.crop((max(box[0] - m, 0), max(box[1] - m, 0), min(box[2] + m, w), min(box[3] + m, h)))
    return im


def text(s, size, fill="#FFFFFF", kind="sans", wght=700, spacing=0, stroke=0, stroke_fill="#000000",
         align="center", gap=0.12, max_w=None):
    """回傳剛好包住文字的 RGBA 圖；超過 max_w 會等比縮小。"""
    s = str(s).replace("\\n", "\n")
    im = _text(s, int(size), rgb(fill), kind, wght, spacing, stroke, rgb(stroke_fill), align, gap)
    if max_w and im.width > max_w:
        im = im.resize((int(max_w), max(1, int(im.height * max_w / im.width))), LANCZOS)
    return im


# ---------------- 基本圖形 ----------------
def new(w=W, h=H, color=(0, 0, 0, 0)):
    return Image.new("RGBA", (int(w), int(h)), rgb(color))


def gradient(w, h, stops, horizontal=False):
    n = int(w if horizontal else h)
    pos = [s[0] for s in stops]
    cols = np.array([rgb(s[1]) for s in stops], np.float32)
    x = np.linspace(0, 1, n)
    line = np.stack([np.interp(x, pos, cols[:, i]) for i in range(4)], -1).astype(np.uint8)
    arr = np.tile(line[None], (int(h), 1, 1)) if horizontal else np.tile(line[:, None], (1, int(w), 1))
    return Image.fromarray(arr, "RGBA")


def radial(w, h, cx, cy, r, inner, outer, power=1.0):
    s = 4
    yy, xx = np.mgrid[0:int(h) // s + 1, 0:int(w) // s + 1].astype(np.float32)
    d = np.clip(np.hypot(xx * s - cx, yy * s - cy) / r, 0, 1) ** power
    a, b = np.array(rgb(inner), np.float32), np.array(rgb(outer), np.float32)
    arr = (a + (b - a) * d[..., None]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA").resize((int(w), int(h)), BILINEAR)


def smooth_noise(w, h, cell, seed=0):
    rng = np.random.default_rng(seed)
    small = rng.random((int(h / cell) + 3, int(w / cell) + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((int(w + cell * 2), int(h + cell * 2)), BICUBIC)
    return np.asarray(im, np.float32)[: int(h), : int(w)] / 255


def paper(color, w=W, h=H, amp=7, seed=1):
    base = np.array(rgb(color)[:3], np.float32)
    n = (smooth_noise(w, h, 2, seed) - 0.5) * amp * 2 + (smooth_noise(w, h, 260, seed + 1) - 0.5) * amp * 0.8
    arr = np.clip(base + n[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def aa(w, h, fn, s=2):
    """以 s 倍大小畫向量圖形再縮小，得到平滑邊緣。fn(draw, s)。"""
    im = Image.new("RGBA", (int(w) * s, int(h) * s), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), s)
    return im.reduce(s)


def box(w, h, r=0, fill="#FFFFFF", outline=None, width=0):
    def fn(d, s):
        d.rounded_rectangle([0, 0, int(w) * s - 1, int(h) * s - 1], r * s,
                            fill=None if fill is None else rgb(fill),
                            outline=None if outline is None else rgb(outline), width=int(width * s))

    return aa(w, h, fn)


def disc(d_, fill="#FFFFFF", outline=None, width=0):
    return box(d_, d_, d_ / 2 - 0.5, fill, outline, width)


# ---------------- 合成 ----------------
def fade(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(a, 0))))
    return im


def blur(im, r):
    if r < 0.4:
        return im
    pad = int(r * 2) + 2
    big = new(im.width + pad * 2, im.height + pad * 2)
    big.paste(im, (pad, pad))
    # 先做預乘，避免透明區的黑色滲進邊緣
    return big.convert("RGBa").filter(ImageFilter.GaussianBlur(r)).convert("RGBA")


ANCH = {"l": 0, "m": 0.5, "r": 1, "t": 0, "b": 1}


def put(canvas, im, x, y, scale=1.0, alpha=1.0, angle=0.0, anchor="mm", soft=0.0):
    if alpha <= 0.003 or scale <= 0.01:
        return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), BILINEAR if scale > 0.6 else LANCZOS)
    if abs(angle) > 0.01:
        im = im.rotate(angle, BICUBIC, expand=True)
    if soft >= 0.4:
        before = im.size
        im = blur(im, soft)
        dx = (im.width - before[0]) / 2 * (1 - 2 * ANCH[anchor[0]])
        dy = (im.height - before[1]) / 2 * (1 - 2 * ANCH[anchor[1]])
        x, y = x - dx, y - dy
    im = fade(im, alpha)
    x0 = int(round(x - ANCH[anchor[0]] * im.width))
    y0 = int(round(y - ANCH[anchor[1]] * im.height))
    sx, sy = max(0, -x0), max(0, -y0)
    if sx >= im.width or sy >= im.height or x0 >= canvas.width or y0 >= canvas.height:
        return
    canvas.alpha_composite(im, (max(x0, 0), max(y0, 0)), (sx, sy))


def tint(im, color, strength=1.0):
    """用 im 的透明度做單色剪影。"""
    c = rgb(color)
    out = Image.new("RGBA", im.size, c)
    out.putalpha(im.getchannel("A").point(lambda v: int(v * c[3] / 255 * strength)))
    return out


def glow(im, color, radius, strength=1.0):
    """回傳比原圖大一圈的光暈圖，中心對齊原圖。"""
    pad = int(radius * 2.5) + 4
    a = Image.new("L", (im.width + pad * 2, im.height + pad * 2), 0)
    a.paste(im.getchannel("A"), (pad, pad))
    f = 4
    small = a.resize((max(1, a.width // f), max(1, a.height // f)), BILINEAR).filter(ImageFilter.GaussianBlur(radius / f))
    a = small.resize(a.size, BILINEAR).point(lambda v: int(min(255, v * strength)))
    out = Image.new("RGBA", a.size, rgb(color))
    out.putalpha(a)
    return out


def shadow(canvas, im, x, y, radius=24, alpha=0.4, dx=0, dy=18, scale=1.0, angle=0.0, anchor="mm"):
    s = im
    if scale != 1:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), BILINEAR)
    if angle:
        s = s.rotate(angle, BICUBIC, expand=True)
    g = glow(s, "#000000", radius, 1.0)
    cx = x + (0.5 - ANCH[anchor[0]]) * s.width
    cy = y + (0.5 - ANCH[anchor[1]]) * s.height
    put(canvas, g, cx + dx, cy + dy, alpha=alpha)


def light(canvas, layer, alpha=1.0):
    """濾色混合（加光）。layer 為整張大小的 RGBA。"""
    base = canvas.convert("RGB")
    top = Image.new("RGB", canvas.size, (0, 0, 0))
    top.paste(layer.convert("RGB"), (0, 0), fade(layer, alpha).getchannel("A"))
    canvas.paste(ImageChops.screen(base, top).convert("RGBA"))


def recolor(im, stops, horizontal=False):
    """保留透明度，顏色換成漸層。"""
    g = gradient(im.width, im.height, stops, horizontal)
    g.putalpha(im.getchannel("A"))
    return g


def band(im, pos, width=0.12, color="#FFFFFF", strength=0.9, slant=0.35):
    """在圖形上掃過一道高光。pos 約 -0.3~1.3。"""
    w, h = im.size
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    k = np.exp(-(((xx + (yy - 0.5) * slant) - pos) / width) ** 2) * strength
    arr = np.array(im, np.float32)
    c = np.array(rgb(color)[:3], np.float32)
    arr[..., :3] += (c - arr[..., :3]) * k[..., None]
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def reveal(im, p, soft=0.08, direction="x", noise=0.0, seed=3):
    """由左到右（x）或由上到下（y）擦入。"""
    if p >= 1 and noise == 0:
        return im
    w, h = im.size
    if direction == "x":
        g = np.tile(np.linspace(0, 1, w, dtype=np.float32)[None, :], (h, 1))
    else:
        g = np.tile(np.linspace(0, 1, h, dtype=np.float32)[:, None], (1, w))
    if noise:
        g = g + (smooth_noise(w, h, 14, seed) - 0.5) * noise
    span = 1 + soft + noise
    m = np.clip((p * span - noise / 2 - g) / max(soft, 1e-3), 0, 1)
    out = im.copy()
    out.putalpha(Image.fromarray((np.asarray(im.getchannel("A"), np.float32) * m).astype(np.uint8)))
    return out


def contain(im, w, h):
    s = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), LANCZOS)


def cover(im, w, h, fx=0.5, fy=0.5):
    s = max(w / im.width, h / im.height)
    r = im.resize((max(int(w), math.ceil(im.width * s)), max(int(h), math.ceil(im.height * s))), LANCZOS)
    x, y = int((r.width - w) * fx), int((r.height - h) * fy)
    return r.crop((x, y, x + int(w), y + int(h)))


def mask_with(im, mask_rgba):
    out = im.copy()
    out.putalpha(ImageChops.multiply(im.getchannel("A"), mask_rgba.getchannel("A")))
    return out


def rounded(im, r):
    return mask_with(im, box(im.width, im.height, r))


def circle(im, d):
    return mask_with(cover(im, d, d), disc(d))


def is_cutout(im):
    """是否為去背圖（有明顯透明區）。"""
    a = np.asarray(im.getchannel("A"))
    return float((a < 20).mean()) > 0.03


def fit_subject(im, w, h):
    """去背圖等比放進框內；一般照片裁成圓角滿版。"""
    if is_cutout(im):
        return contain(im, w, h)
    r = contain(im, w, h)
    return rounded(r, int(min(r.size) * 0.05))


def persp_coeffs(dst, src):
    m = []
    for (x, y), (u, v) in zip(dst, src):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    return np.linalg.solve(np.array(m, float), np.array(src, float).reshape(8))


def warp(im, quad, size=(W, H)):
    """把 im 的四角（左上、右上、右下、左下）貼到 quad。"""
    src = [(0, 0), (im.width, 0), (im.width, im.height), (0, im.height)]
    return im.transform(size, Image.Transform.PERSPECTIVE, tuple(persp_coeffs(quad, src)), BICUBIC)


def odometer(s, p, size, color="#111111", kind="sans", wght=800):
    """數字滾輪：p=1 時停在 s。"""
    f = font(size, kind, wght)
    asc, desc = f.getmetrics()
    ch_h = int(size * 1.08)
    cell = int(max(f.getlength(str(i)) for i in range(10))) + 2
    widths = [cell if c.isdigit() else int(f.getlength(c)) + 2 for c in s]
    im = new(sum(widths) + 4, ch_h)
    x = 2
    nd = sum(c.isdigit() for c in s)
    k = 0
    for c, cw in zip(s, widths):
        col = new(cw, ch_h)
        d = ImageDraw.Draw(col)
        if c.isdigit():
            q = out3(clamp(p * 1.35 - 0.35 * k / max(nd - 1, 1)))
            v = int(c) - (1 - q) * (12 + k * 4)
            base = math.floor(v)
            frac = v - base
            d.text((cw / 2, ch_h / 2 - frac * ch_h), str(base % 10), font=f, fill=rgb(color), anchor="mm")
            d.text((cw / 2, ch_h / 2 + (1 - frac) * ch_h), str((base + 1) % 10), font=f, fill=rgb(color), anchor="mm")
            k += 1
        else:
            d.text((cw / 2, ch_h / 2), c, font=f, fill=rgb(color), anchor="mm")
        im.alpha_composite(col, (x, 0))
        x += cw
    return im


# ---------------- 素材 ----------------
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".gif"}


def green_level(arr):
    """四角看起來是綠幕時回傳綠色強度，否則 None。"""
    h, w = arr.shape[:2]
    ph, pw = max(4, h // 14), max(4, w // 14)
    hits, vals = 0, []
    for y, x in ((0, 0), (0, w - pw), (h - ph, 0), (h - ph, w - pw)):
        c = arr[y:y + ph, x:x + pw].astype(np.int16)
        d = c[..., 1] - np.maximum(c[..., 0], c[..., 2])
        opaque = c[..., 3] > 200 if c.shape[-1] == 4 else np.ones(d.shape, bool)
        green = (d > 40) & (c[..., 1] > 80) & opaque
        if green.mean() > 0.6:
            hits += 1
            vals.append(float(np.median(d[green])))
    return float(np.median(vals)) if hits >= 2 else None


def key_green(im, level):
    arr = np.array(im.convert("RGBA"))
    r, g, b = (arr[..., i].astype(np.int16) for i in range(3))
    other = np.maximum(r, b)
    d = (g - other).astype(np.float32)
    a = np.clip((0.78 - d / level) / 0.5, 0, 1)
    # 邊緣內縮 1 像素再柔化，去掉壓縮造成的雜邊
    a = ndimage.gaussian_filter(ndimage.minimum_filter(a, 3), 0.7)
    # 邊緣去綠邊
    edge = ndimage.minimum_filter(a, 7) < 0.97
    spill = edge & (g > other)
    arr[..., 1] = np.where(spill, other, g).astype(np.uint8)
    # 紅色系邊緣混到綠幕會變黃綠邊
    fringe = edge & (r > b + 40) & (g > (r + b * 2) // 3)
    arr[..., 1] = np.where(fringe, np.minimum(arr[..., 1], ((r + b * 2) // 3).astype(np.uint8)), arr[..., 1])
    arr[..., 3] = (arr[..., 3] * a).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


class Src:
    """一個素材：圖片或影片。綠幕會自動去背，去背素材會裁掉空白邊。"""

    def __init__(self, path, key="auto", max_sec=12.0, max_side=1920, video_side=1280, start=0.0):
        self.path = path
        if not os.path.isfile(path):
            raise SystemExit(f"找不到素材：{path}")
        ext = os.path.splitext(path)[1].lower()
        if ext in VIDEO_EXT:
            frames = self._video(path, max_sec, video_side, start)
            if not frames:
                raise SystemExit(f"素材讀不到畫面（起點可能超過片長）：{path}")
        else:
            im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
            if max(im.size) > max_side:
                im = contain(im, max_side, max_side)
            frames = [im]
        self.is_video = len(frames) > 1
        level = None
        if key != "off":
            level = green_level(np.asarray(frames[0]))
            if level is None and key == "on":
                level = 90.0
        self.keyed = level is not None
        if level:
            frames = [key_green(f, level) for f in frames]
        if self.keyed or is_cutout(frames[0]):
            boxes = [f.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
                     for f in frames[:: max(1, len(frames) // 40)]]
            boxes = [b for b in boxes if b]
            if boxes:
                u = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                     max(b[2] for b in boxes), max(b[3] for b in boxes))
                frames = [f.crop(u) for f in frames]
        self.frames = frames

    @staticmethod
    def _video(path, max_sec, side, start=0.0):
        vf = f"fps={FPS},scale='if(gt(iw,ih),min({side},iw),-2)':'if(gt(iw,ih),-2,min({side},ih))'"
        seek = ["-ss", str(start)] if start > 0 else []
        first = subprocess.run([tool("ffmpeg"), "-v", "error", *seek, "-i", path, "-vf", vf, "-frames:v", "1",
                                "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, check=True).stdout
        if not first:
            return []
        w, h = Image.open(io.BytesIO(first)).size
        raw = subprocess.run([tool("ffmpeg"), "-v", "error", *seek, "-i", path, "-t", str(max_sec), "-vf", vf,
                              "-pix_fmt", "rgba", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        size = w * h * 4
        return [Image.frombuffer("RGBA", (w, h), raw[i:i + size], "raw", "RGBA", 0, 1).copy()
                for i in range(0, len(raw) - size + 1, size)]

    def at(self, t):
        return self.frames[int(max(t, 0) * FPS) % len(self.frames)]


# ---------------- 效果註冊 ----------------
EFFECTS = {}


def effect(no, name, need, params, dur=4.0, tip="", side=1280):
    def deco(fn):
        EFFECTS[no] = dict(no=no, name=name, need=need, params=params, dur=dur, tip=tip, fn=fn, side=side)
        return fn

    return deco


class Ctx:
    def __init__(self, spec, inputs, params, dur, key="auto"):
        unknown = [k for k in params if k not in spec["params"]]
        if unknown:
            raise SystemExit(f"效果 {spec['no']} 沒有這些欄位：{unknown}\n可用欄位：{list(spec['params'])}")
        self.spec, self.D = spec, dur
        self.params = {**spec["params"], **params}
        start = float(self.params.get("起點") or 0)  # 只套用在第 1 個素材
        self.srcs = [Src(p, key=key, max_sec=dur + 1, video_side=spec.get("side", 1280), start=start if i == 0 else 0)
                     for i, p in enumerate(inputs)]
        if spec["need"].startswith("必要") and not self.srcs:
            raise SystemExit(f"效果 {spec['no']} {spec['name']} 需要素材：{spec['need']}")

    def __getitem__(self, k):
        return str(self.params[k]).replace("\\n", "\n")

    def num(self, k):
        return float(str(self.params[k]).replace(",", ""))

    def items(self, k):
        return [x.strip() for x in self[k].replace("，", ",").split(",") if x.strip()]

    def src(self, i=0):
        """第 i 個素材（不夠時循環使用）；沒有素材回傳 None。"""
        return self.srcs[i % len(self.srcs)] if self.srcs else None

    def still(self, i=0):
        s = self.src(i)
        return s.frames[0] if s else None


# ---------------- 輸出 ----------------
def encode(path, frame_fn, dur):
    n = int(round(dur * FPS))
    head = [tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
            "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest"]
    tail = ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", path]
    probe = subprocess.run([tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.1",
                            "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
    codec = (["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0"] if probe.returncode == 0
             else ["-c:v", "libx264", "-preset", "medium", "-crf", "18"])
    proc = subprocess.Popen(head + codec + tail, stdin=subprocess.PIPE)
    try:
        for i in range(n):
            proc.stdin.write(frame_fn(i / FPS).convert("RGB").tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        raise SystemExit("FFmpeg 輸出失敗")
