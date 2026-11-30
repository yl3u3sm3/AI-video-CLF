"""剪映匯出影片逐格找閃爍（畫面在兩個樣子之間來回跳）。

用法：python -X utf8 -B check_export.py <影片> [--out 資料夾]
需要 numpy、Pillow、ffmpeg。結束碼：0 沒有持續閃爍、1 有。
判定：某一小區塊和前一格、後一格都不同，但前後兩格彼此相近；7 格內至少 4 格如此、且連續 12 格以上
才算「持續閃爍」。較短的跳動另外列出，要看圖確認（快速動作、閃光特效也會被列到）。
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W, H, COLS, ROWS = 180, 320, 12, 16
DIFF, BACK = 10.0, 0.4  # 區塊差異門檻；前後格差異要小於跳幅的幾倍
MIN_RUN = 12  # 持續閃爍至少這麼多格


def frames_of(video, vf, pix, shape):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", vf, "-fps_mode", "vfr", "-f", "rawvideo",
                          "-pix_fmt", pix, "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, *shape)


def merge(frames, gap):
    out = []
    for i in frames:
        if out and i - out[-1][1] <= gap:
            out[-1][1] = i
        else:
            out.append([i, i])
    return out


def scan(video):
    fps_text = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "stream=r_frame_rate", "-of", "csv=p=0", str(video)], capture_output=True, text=True,
                              check=True).stdout.strip().strip(",")
    num, den = map(int, fps_text.split("/"))
    gray = frames_of(video, f"scale={W}:{H}", "gray", (H, W)).astype(np.float32)
    blocks = gray.reshape(len(gray), ROWS, H // ROWS, COLS, W // COLS)
    flag = np.zeros(len(gray), bool)
    for i in range(1, len(gray) - 1):
        before = np.abs(blocks[i] - blocks[i - 1]).mean((1, 3))
        after = np.abs(blocks[i] - blocks[i + 1]).mean((1, 3))
        around = np.abs(blocks[i + 1] - blocks[i - 1]).mean((1, 3))
        jump = np.minimum(before, after)
        flag[i] = bool(((jump > DIFF) & (around < jump * BACK)).any())
    steady = [i for i in range(len(gray)) if flag[i] and flag[max(i - 3, 0):i + 4].sum() >= 4]
    runs = [r for r in merge(steady, 6) if r[1] - r[0] + 1 >= MIN_RUN]  # 快速動作只會連續幾格
    brief = merge([i for i in np.flatnonzero(flag) if not any(a - 3 <= i <= b + 3 for a, b in runs)], 6)
    return num / den, len(gray), len(steady), runs, brief


def sheet(video, starts, path):
    """每個時段取連續 6 格排一列。"""
    rows = []
    for a in starts:
        picked = frames_of(video, f"select='between(n,{a},{a + 5})',scale=270:480", "rgb24", (480, 270, 3))
        rows.append((a, picked))
    out = Image.new("RGB", (6 * 274, len(rows) * 486), (255, 0, 255))
    for r, (a, picked) in enumerate(rows):
        for c, frame in enumerate(picked):
            image = Image.fromarray(frame.copy())
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 0, 90, 14), fill=(0, 0, 0))
            draw.text((3, 2), f"f{a + c}", fill=(255, 255, 0))
            out.paste(image, (c * 274, r * 486))
    out.save(path, quality=88)


def main(argv):
    video = Path(argv[0])
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else video.parent
    fps, total, count, runs, brief = scan(video)

    def span(a, b):
        return f"{a / fps:.2f}–{b / fps:.2f} 秒（f{a}–f{b}）"

    print(f"{video.name}：{total} 格，持續閃爍 {count} 格")
    for a, b in runs:
        print("  持續閃爍", span(a, b))
    for a, b in brief:
        print("  短暫跳動（看圖確認）", span(a, b))
    for label, group in (("持續閃爍", runs), ("短暫跳動", brief)):
        if group:
            path = out / f"{video.stem}_{label}.jpg"
            sheet(video, [max((a + b) // 2 - 3, 0) for a, b in group[:10]], path)
            print("  圖：", path)
    return 1 if runs else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
