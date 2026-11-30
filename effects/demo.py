"""用本機既有素材試做全部效果。

  python demo.py stills [編號...]   每個效果抽 3 個時間點，拼成檢查圖
  python demo.py video  [編號...]   算出影片；全部都算時另接成一支總覽
  python demo.py reel               只重接總覽
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fx  # noqa: E402
import fxcore as core  # noqa: E402

CUT = os.path.join(HERE, "assets", "cutouts")  # 自備 10 張以上去背 PNG
LOGO = os.path.join(HERE, "assets", "logo.png")  # 自備標誌
OUT = os.path.join(HERE, "示範")
ASSET = os.path.join(OUT, "測試素材")


def cut(index):
    names = sorted(n for n in os.listdir(CUT) if n.lower().endswith(".png"))
    return os.path.join(CUT, names[index])


def test_assets():
    os.makedirs(ASSET, exist_ok=True)
    green = os.path.join(ASSET, "測試_綠幕移動.mp4")
    if not os.path.exists(green):
        obj = core.contain(Image.open(cut(9)).convert("RGBA"), 640, 640)
        proc = subprocess.Popen([core.tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", "720x1280", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "16",
                                 "-pix_fmt", "yuv420p", green], stdin=subprocess.PIPE)
        import math

        for i in range(150):
            f = Image.new("RGBA", (720, 1280), (0, 200, 60, 255))
            o = obj.rotate(math.sin(i / 12) * 18, Image.Resampling.BICUBIC, expand=True)
            y = 640 - abs(math.sin(i / 14)) * 300
            core.put(f, o, 360 + math.sin(i / 25) * 40, y)
            proc.stdin.write(f.convert("RGB").tobytes())
        proc.stdin.close()
        proc.wait()
    wide = os.path.join(ASSET, "測試_橫幅.png")
    if not os.path.exists(wide):
        bg = core.gradient(2600, 900, [(0, "#4B3A5E"), (0.5, "#B9772F"), (1, "#2E5E6E")], True)
        for k, idx in enumerate((9, 13, 3, 6)):
            core.put(bg, core.contain(Image.open(cut(idx)).convert("RGBA"), 620, 700), 340 + k * 640, 450)
        bg.save(wide)
    return green, wide


def talking():
    """46–57 的測試口播：本機專案粗剪裡一段沒有燒字幕的畫面。"""
    path = os.path.join(ASSET, "測試_口播.mp4")
    if not os.path.exists(path):
        source = os.path.join(HERE, "assets", "sample.mp4")
        subprocess.run([core.tool("ffmpeg"), "-v", "error", "-y", "-ss", "11", "-i", source, "-t", "6", "-an",
                        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", path], check=True)
    return path


def photos():
    """58 之後的測試照片：從自備的範例影片抽幾格（用沒有個資的畫面）。"""
    source = os.path.join(HERE, "assets", "sample.mp4")
    made = []
    for n, second in enumerate((20.2, 23.8, 34.8, 64.1, 45.8, 42.1), 1):
        path = os.path.join(ASSET, f"測試_照片{n}.png")
        if not os.path.exists(path):
            subprocess.run([core.tool("ffmpeg"), "-v", "error", "-y", "-ss", str(second), "-i", source,
                            "-frames:v", "1", path], check=True)
        made.append(path)
    return made


def cases():
    green, wide = test_assets()
    talk = talking()
    altar, dragon, lamp, writing, dragon2, lamp2 = shots = photos()
    turtle, card, wallet, keys, charm, scene = cut(9), cut(13), cut(0), cut(8), cut(4), cut(18)
    tiles = [cut(i) for i in (9, 13, 0, 6, 4, 11, 3, 7)]
    return {
        1: [LOGO], 2: [], 3: [turtle], 4: tiles, 5: [], 6: [turtle, card, wallet, keys], 7: [], 8: [],
        9: [scene], 10: [green], 11: [], 12: [turtle, card, wallet], 13: [turtle], 14: [scene, cut(16)],
        15: [LOGO, turtle], 16: [], 17: [], 18: [wallet, cut(3), cut(5)], 19: [card], 20: [turtle], 21: [],
        22: [], 23: [wallet, card], 24: [], 25: [scene], 26: [wide], 27: [], 28: [], 29: [], 30: [turtle], 31: [],
        32: [green, scene], 33: [wallet], 34: [], 35: [turtle, wallet, card, keys], 36: [], 37: [], 38: [], 39: [],
        40: [], 41: [], 42: [turtle, scene], 43: [turtle, scene], 44: [scene, cut(16)], 45: [scene, cut(16)],
        **{no: [talk] for no in range(46, 58)},
        58: [talk], 59: [talk], 60: [talk], 61: [altar, lamp], 62: [altar, dragon], 63: [altar], 64: shots,
        65: [altar], 66: [talk], 67: [talk, dragon], 68: shots, 69: shots, 70: [altar], 71: shots, 72: shots,
        73: shots, 74: [altar, dragon, lamp, writing, dragon2], 75: [altar, dragon],
        76: [dragon, lamp, altar, writing, lamp2], 77: [altar, lamp], 78: shots, 79: [talk], 80: shots, 81: shots,
        82: [lamp2, lamp], 83: [turtle],
    }


def label(no, im):
    d = ImageDraw.Draw(im)
    name = f"{no:02d} {core.EFFECTS[no]['name']}"
    t = core.text(name, 22, "#FFE600", stroke=3)
    im.paste(t, (4, 4), t)


def stills(nums):
    inputs = cases()
    rows, failed = [], []
    for no in nums:
        spec = core.EFFECTS[no]
        try:
            frame = spec["fn"](core.Ctx(spec, inputs[no], {}, spec["dur"]))
            thumbs = [frame(spec["dur"] * p).convert("RGB").resize((270, 480), Image.Resampling.LANCZOS)
                      for p in (0.2, 0.55, 0.93)]
        except Exception as e:
            import traceback

            traceback.print_exc()
            failed.append((no, repr(e)))
            continue
        row = Image.new("RGB", (270 * 3 + 8, 480), (255, 0, 255))
        for k, th in enumerate(thumbs):
            row.paste(th, (k * 274, 0))
        label(no, row)
        rows.append(row)
        print("完成", no, flush=True)
    os.makedirs(OUT, exist_ok=True)
    per = 6  # 每張檢查圖 2 欄 x 3 列
    for page in range(0, len(rows), per):
        sheet = Image.new("RGB", (818 * 2 + 14, 488 * 3), (40, 40, 40))
        for k, r in enumerate(rows[page:page + per]):
            sheet.paste(r, ((k % 2) * 832, (k // 2) * 488))
        path = os.path.join(OUT, f"檢查_{nums[0]:02d}_{page // per + 1}.jpg")
        sheet.save(path, quality=88)
        print(path)
    print("失敗：", failed or "無")


def video(nums):
    import time

    inputs = cases()
    made, failed = [], []
    for no in nums:
        t0 = time.time()
        try:
            target = os.path.join(OUT, f"{no:02d}_{core.EFFECTS[no]['name']}.mp4")
            made.append((no, fx.render(no, inputs[no], {}, out=target)))
            print(f"完成 {no:02d}（{time.time() - t0:.0f} 秒）", flush=True)
        except Exception as e:
            import traceback

            traceback.print_exc()
            failed.append((no, repr(e)))
    if len(nums) == len(core.EFFECTS):
        reel()
    print("失敗：", failed or "無")


def reel():
    """把示範資料夾裡的各支影片加上編號，接成一支總覽。"""
    os.makedirs(ASSET, exist_ok=True)
    parts = []
    for no, spec in sorted(core.EFFECTS.items()):
        path = os.path.join(OUT, f"{no:02d}_{spec['name']}.mp4")
        if not os.path.exists(path):
            print("缺", path)
            continue
        tag = os.path.join(ASSET, f"tag_{no:02d}.png")
        t = core.text(f"{no:02d} {spec['name']}", 48, "#FFFFFF")
        b = core.box(t.width + 44, t.height + 20, 14, "#000000B4")
        core.put(b, t, b.width / 2, b.height / 2)
        b.save(tag)
        part = os.path.join(ASSET, f"part_{no:02d}.mp4")
        subprocess.run([core.tool("ffmpeg"), "-v", "error", "-y", "-i", path, "-i", tag, "-filter_complex",
                        "[0:v][1:v]overlay=30:60,format=yuv420p", "-c:v", "h264_nvenc", "-cq", "22", "-c:a", "copy", part],
                       check=True)
        parts.append(part)
    listing = os.path.join(ASSET, "list.txt")
    with open(listing, "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.basename(p)}'\n" for p in parts)
    target = fx.free_path(os.path.join(OUT, "特效總覽.mp4"))
    subprocess.run([core.tool("ffmpeg"), "-v", "error", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", target],
                   check=True)
    for p in parts:
        os.remove(p)
    print(target)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    numbers = [int(v) for v in sys.argv[2:]] or sorted(core.EFFECTS)
    if mode == "reel":
        reel()
    else:
        (stills if mode == "stills" else video)(numbers)
