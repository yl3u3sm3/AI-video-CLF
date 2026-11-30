"""剪映匯出檔和自己算的預覽逐格比結構（忽略整體色差），找位置、大小、漏層、錯素材。

用法：python -X utf8 -B compare_preview.py <匯出影片> <預覽影片> [--out 資料夾]
需要 numpy、opencv、Pillow、ffmpeg。比的是邊緣圖的相關係數（1 = 完全一致）。
輸出：低於門檻的時段、每個時段最差那格的並排圖、每 2 秒一組的並排總覽（要看圖確認）。
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

W, H, LOW = 270, 480, 0.6


def load(video):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt",
                          "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def edges(frame):
    gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.2)
    e = cv2.magnitude(cv2.Sobel(gray, cv2.CV_32F, 1, 0), cv2.Sobel(gray, cv2.CV_32F, 0, 1))
    e -= e.mean()
    return e / (np.linalg.norm(e) + 1e-6)


def pairs(frames, a, b, path, cols=6):
    out = Image.new("RGB", (cols * (2 * W + 10), -(-len(frames) // cols) * (H + 6)), (255, 0, 255))
    for k, (i, score) in enumerate(frames):
        tile = Image.new("RGB", (2 * W + 2, H), (0, 255, 255))
        tile.paste(Image.fromarray(a[i].copy()), (0, 0))
        tile.paste(Image.fromarray(b[i].copy()), (W + 2, 0))
        draw = ImageDraw.Draw(tile)
        draw.rectangle((0, 0, 230, 15), fill=(0, 0, 0))
        draw.text((3, 2), f"export | preview  {i / 30:.2f}s f{i}  r={score:.2f}", fill=(255, 255, 0))
        out.paste(tile, ((k % cols) * (2 * W + 10), (k // cols) * (H + 6)))
    out.save(path, quality=86)


def main(argv):
    export, preview = Path(argv[0]), Path(argv[1])
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else export.parent
    a, b = load(export), load(preview)
    n = min(len(a), len(b))
    print(f"格數：匯出 {len(a)}、預覽 {len(b)}")
    score = np.array([float((edges(a[i]) * edges(b[i])).sum()) for i in range(n)])
    print(f"結構相關：中位數 {np.median(score):.3f}、最低 {score.min():.3f}、低於 {LOW} 有 {(score < LOW).sum()} 格")
    runs = []
    for i in np.flatnonzero(score < LOW):
        if runs and i - runs[-1][1] <= 3:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    worst = []
    for s, e in runs:
        i = int(s + np.argmin(score[s : e + 1]))
        worst.append((i, score[i]))
        print(f"  {s / 30:7.2f}–{e / 30:.2f} 秒（{e - s + 1} 格）最低 {score[i]:.2f}")
    if worst:
        pairs(sorted(worst, key=lambda x: x[1])[:36], a, b, out / f"{export.stem}_差異最大.jpg")
    pairs([(i, score[i]) for i in range(15, n, 60)], a, b, out / f"{export.stem}_每2秒對照.jpg")
    np.save(out / f"{export.stem}_score.npy", score)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1:])
