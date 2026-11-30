"""移除燒進畫面的小範圍字幕：用同一鏡頭沒有字的畫格對齊後貼補。聲音原樣保留。

需要 OpenCV。用法：
  desub.py 輸入.mp4 輸出.mp4 --box X0,Y0,X1,Y1 --until 秒
--box  字幕可能出現的矩形（原片像素）；--until  字幕只出現在這個秒數之前（同一鏡頭內）。
限制：字幕底下要是移動很小的畫面（衣服、牆）；鏡頭大幅移動或蓋到臉時改用重生成。
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np
import cv2


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--box", required=True)
    ap.add_argument("--until", type=float, required=True)
    ap.add_argument("--min-pixels", type=int, default=250)
    a = ap.parse_args()
    if os.path.exists(a.dst):
        raise SystemExit("輸出檔已存在，換檔名（不覆蓋舊版）")
    X0, Y0, X1, Y1 = map(int, a.box.split(","))
    rate = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", a.src], capture_output=True, text=True).stdout.strip()
    num, den = map(int, rate.split("/"))
    fps = num / den
    d = tempfile.mkdtemp(prefix="desub_")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, os.path.join(d, "%04d.png")], check=True)
    names = sorted(os.listdir(d))

    def load(i):
        return cv2.imdecode(np.fromfile(os.path.join(d, names[i]), np.uint8), cv2.IMREAD_COLOR)

    H, W = load(0).shape[:2]
    boxes = {}
    for i in range(len(names)):
        if i / fps >= a.until:
            break
        hsv = cv2.cvtColor(load(i)[Y0:Y1, X0:X1], cv2.COLOR_BGR2HSV)
        core = ((hsv[:, :, 2] > 160) & (hsv[:, :, 1] < 60)).astype(np.uint8)  # 白色字
        if int(core.sum()) > a.min_pixels:
            ys = np.where(core.sum(axis=1) > 5)[0]
            xs = np.where(core.sum(axis=0) > 2)[0]
            if len(ys) and len(xs):
                boxes[i] = (X0 + xs.min(), Y0 + ys.min(), X0 + xs.max(), Y0 + ys.max())
    if not boxes:
        raise SystemExit("指定範圍沒有找到字幕")
    frames = sorted(boxes)
    for i in list(boxes):  # 淡入淡出邊緣多納兩格
        for j in (i - 2, i - 1, i + 1, i + 2):
            if 0 <= j < len(names) and j not in boxes:
                boxes[j] = boxes[min(frames, key=lambda k: abs(k - j))]
    clean = [i for i in range(0, min(len(names), int(a.until * fps))) if i not in boxes]
    if not clean:
        raise SystemExit("沒有乾淨畫格可用")
    RX0, RX1, RY0, RY1 = max(X0 - 45, 0), min(X1 + 45, W), max(Y0 - 85, 0), min(Y1 + 70, H)
    gray = lambda im: cv2.cvtColor(im[RY0:RY1, RX0:RX1], cv2.COLOR_BGR2GRAY).astype(np.float32)
    done = {}
    for i in sorted(boxes):
        im = load(i)
        bx0, by0, bx1, by1 = boxes[i]
        hole = np.zeros((RY1 - RY0, RX1 - RX0), np.uint8)
        hole[max(by0 - 9 - RY0, 0):by1 + 11 - RY0, max(bx0 - 9 - RX0, 0):bx1 + 11 - RX0] = 1
        valid = (1 - hole).astype(np.uint8)
        cur = gray(im)
        cands = sorted(clean, key=lambda k: abs(k - i))[:3] + [clean[0], clean[-1]]
        best = None
        for k in dict.fromkeys(cands):
            ref = load(k)
            warp = np.eye(2, 3, dtype=np.float32)
            try:
                _, warp = cv2.findTransformECC(cur, gray(ref), warp, cv2.MOTION_AFFINE,
                                               (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), valid, 5)
            except cv2.error:
                continue
            w = cv2.warpAffine(ref[RY0:RY1, RX0:RX1], warp, (RX1 - RX0, RY1 - RY0), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
            ring = (cv2.dilate(hole, np.ones((31, 31), np.uint8)) - hole).astype(bool)
            err = float(np.abs(w.astype(np.float32) - im[RY0:RY1, RX0:RX1].astype(np.float32))[ring].mean())
            if best is None or err < best[0]:
                best = (err, w)
        if best is None:
            raise SystemExit(f"第 {i} 格對齊失敗")
        w = best[1].astype(np.float32)
        roi = im[RY0:RY1, RX0:RX1].astype(np.float32)
        diff = roi - w
        weight = cv2.GaussianBlur(valid.astype(np.float32), (0, 0), 12)
        comp = np.stack([cv2.GaussianBlur(diff[:, :, c] * valid, (0, 0), 12) / np.maximum(weight, 1e-3) for c in range(3)], axis=2)
        patch = np.clip(w + comp, 0, 255)
        alpha = cv2.GaussianBlur(cv2.dilate(hole, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2.5)[:, :, None]
        alpha[hole.astype(bool)] = 1
        out = im.copy()
        out[RY0:RY1, RX0:RX1] = (patch * alpha + roi * (1 - alpha)).astype(np.uint8)
        done[i] = out
    for i, im in done.items():
        cv2.imencode(".png", im)[1].tofile(os.path.join(d, names[i]))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", rate, "-i", os.path.join(d, "%04d.png"), "-i", a.src,
                    "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "copy", a.dst], check=True)
    print(f"修補 {len(done)} 格（{min(done) / fps:.2f}–{max(done) / fps:.2f} 秒） -> {a.dst}")
    print("務必抽格放大看修補區域，再用在成片上")


if __name__ == "__main__":
    main()
