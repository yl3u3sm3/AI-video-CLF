"""綠幕效果庫：列清單、估積分、把特效疊到影片上、做總覽圖。只用本機 FFmpeg，不會呼叫小雲雀。

  python 綠幕庫.py list
  python 綠幕庫.py cost G01 G07            估生成積分（--per 每秒積分，預設 3＝SD2.0F 480P，2026-11-29 價）
  python 綠幕庫.py prompt G01              印出完整提示詞
  python 綠幕庫.py apply 底片.mp4 G01 -o 成品.mp4 --at 2 [--scale 1 --x 0.5 --y 0.5 --opacity 1 --loop]
  python 綠幕庫.py sheet                   已生成素材的總覽圖
"""
import argparse
import glob
import io
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import fxcore as core  # noqa: E402

CLIPS = os.path.join(HERE, "素材")
BASES = {"黑底": "screen", "綠幕": "key", "白底": "multiply"}


def catalog():
    with open(os.path.join(HERE, "效果清單.json"), encoding="utf-8") as f:
        return json.load(f)


def entry(data, code):
    for e in data["效果"]:
        if e["編號"].lower() == code.lower():
            return e
    raise SystemExit(f"清單裡沒有 {code}")


def clip_of(e):
    """同一效果取版本號最大的素材。"""
    found = glob.glob(os.path.join(CLIPS, f"{e['編號']}_*.mp4"))
    if not found:
        return None
    return max(found, key=lambda p: int((re.search(r"_v(\d+)\.mp4$", p) or [0, 1])[1]))


def full_prompt(data, e):
    return e["提示詞"] + data["共用提示詞"][e["底色"]]


def probe(path):
    """回傳（寬, 高, fps, 秒數）。寬高已含旋轉。"""
    out = subprocess.run([core.tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_streams",
                          "-show_format", "-of", "json", path], capture_output=True, check=True).stdout
    info = json.loads(out)
    s = info["streams"][0]
    w, h = s["width"], s["height"]
    rot = next((d.get("rotation", 0) for d in s.get("side_data_list", []) if "rotation" in d), 0)
    if abs(int(rot)) % 180 == 90:
        w, h = h, w
    num, den = s["avg_frame_rate"].split("/")
    fps = float(num) / float(den) if float(den) else 30.0
    return w, h, round(fps, 3), float(info["format"]["duration"])


def frame(path, t):
    out = subprocess.run([core.tool("ffmpeg"), "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1",
                          "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(out)).convert("RGB")


def corners(im):
    a = np.asarray(im)
    h, w = a.shape[:2]
    ph, pw = max(4, h // 14), max(4, w // 14)
    return np.concatenate([a[y:y + ph, x:x + pw].reshape(-1, 3)
                           for y, x in ((0, 0), (0, w - pw), (h - ph, 0), (h - ph, w - pw))])


def graph(mode, args, base, fx_info, color):
    """組 FFmpeg 濾鏡：0＝底片，1＝特效。"""
    bw, bh, fps, bdur = base
    fw, fh, _, fdur = fx_info
    s = max(bw / fw, bh / fh) * args.scale
    w, h = max(2, round(fw * s / 2) * 2), max(2, round(fh * s / 2) * 2)
    x, y = round(bw * args.x - w / 2), round(bh * args.y - h / 2)
    length = (bdur - args.at) if args.loop else min(fdur, bdur - args.at)
    if args.length:
        length = min(length, args.length)
    end = args.at + length
    fade = max(0.0, min(args.fade, length / 2))
    on = f"enable='between(t,{args.at:.3f},{end:.3f})'"
    chain = [f"fps={fps}", f"scale={w}:{h}:flags=lanczos", "setsar=1"]

    def fades(extra):
        if not fade:
            return []
        return [f"fade=t=in:st=0:d={fade}{extra}", f"fade=t=out:st={length - fade:.3f}:d={fade}{extra}"]

    shift = f"setpts=PTS-STARTPTS+{args.at}/TB"
    if mode == "key":
        r, g, b = color
        chain += [f"chromakey=0x{r:02X}{g:02X}{b:02X}:{args.similarity}:{args.blend}", "format=gbrap",
                  "extractplanes=r+g+b+a"]
        after = ([f"colorchannelmixer=aa={args.opacity}", "trim=duration=%.3f" % length, "setpts=PTS-STARTPTS"]
                 + fades(":alpha=1") + [shift])
        # 去綠邊只把綠色壓到不超過 max(紅, 藍)，金色、黃色不會變橘（內建 despill 會）
        return (f"[1:v]{','.join(chain)}[r][g][b][a];[b]split[b1][b2];[r]split[r1][r2];"
                f"[r1][b1]blend=all_mode=lighten[m];[g][m]blend=all_mode=darken[g2];"
                f"[g2][b2][r2][a]mergeplanes=format=gbrap:map0s=0:map1s=1:map2s=2:map3s=3,format=rgba,"
                f"{','.join(after)}[e];"
                f"[0:v][e]overlay={x}:{y}:eof_action=pass:{on},format=yuv420p[v]")
    if mode == "screen":
        k = args.crush
        chain += ["format=gbrp", f"colorlevels=rimin={k}:gimin={k}:bimin={k}",
                  f"colorchannelmixer=rr={args.opacity}:gg={args.opacity}:bb={args.opacity}"]
        back, opacity = "black", 1.0
        fade_color = ""
    else:
        k = 1 - args.crush
        chain += ["format=gbrp", f"colorlevels=rimax={k}:gimax={k}:bimax={k}"]
        back, opacity = "white", args.opacity
        fade_color = ":color=white"
    chain += ["trim=duration=%.3f" % length, "setpts=PTS-STARTPTS"] + fades(fade_color) + [shift]
    return (f"[1:v]{','.join(chain)}[e];"
            f"color={back}:s={bw}x{bh}:r={fps}:d={bdur:.3f},format=gbrp[c];"
            f"[c][e]overlay={x}:{y}:eof_action=pass:format=gbrp:{on},format=gbrp10le[l];"
            f"[0:v]fps={fps},setsar=1,format=gbrp10le[b];"
            f"[b][l]blend=all_mode={mode}:all_opacity={opacity}:shortest=1:{on},format=yuv420p[v]")


def apply(args):
    data = catalog()
    if os.path.isfile(args.effect):
        path, mode = args.effect, None
    else:
        e = entry(data, args.effect)
        path = clip_of(e)
        if not path:
            raise SystemExit(f"{e['編號']} {e['名稱']} 還沒有生成素材")
        mode = BASES[e["底色"]]
    mode = args.mode or mode
    base, info = probe(args.base), probe(path)
    sample = np.median(corners(frame(path, info[3] / 2)), axis=0).astype(int)
    if not mode:
        r, g, b = sample
        mode = "key" if g - max(r, b) > 60 else "screen" if sample.max() < 60 else "multiply" if sample.min() > 195 else None
        if not mode:
            raise SystemExit(f"看不出底色（四角 {sample.tolist()}），請加 --mode screen|key|multiply")
    if mode == "key" and not sample[1] - max(sample[0], sample[2]) > 60:
        sample = np.array([0, 255, 0])
    if os.path.exists(args.output):
        raise SystemExit(f"檔案已存在，換個檔名（不覆蓋舊版）：{args.output}")
    if args.at >= base[3]:
        raise SystemExit("--at 超過底片長度")
    loop = ["-stream_loop", "-1"] if args.loop else []
    cmd = [core.tool("ffmpeg"), "-v", "error", "-n", "-i", args.base, *loop, "-i", path,
           "-filter_complex", graph(mode, args, base, info, [int(v) for v in sample]),
           "-map", "[v]", "-map", "0:a?", "-t", f"{base[3]:.3f}", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", args.output]
    subprocess.run(cmd, check=True)
    print(f"完成：{args.output}（{mode}，特效從 {args.at} 秒開始）")


def sheet(_):
    data = catalog()
    tiles = []
    for e in data["效果"]:
        path = clip_of(e)
        if not path:
            continue
        dur = probe(path)[3]
        card = core.new(1080, 560, "#17191C")
        core.put(card, core.text(f"{e['編號']}　{e['名稱']}（{e['底色']}）", 40, wght=900, max_w=1040), 20, 36, anchor="lm")
        for i, p in enumerate((0.2, 0.4, 0.6, 0.8)):
            shot = core.contain(frame(path, dur * p).convert("RGBA"), 262, 466)
            core.put(card, shot, 135 + i * 270, 318)
        tiles.append(card)
    if not tiles:
        raise SystemExit("素材資料夾還沒有任何生成好的特效")
    rows = (len(tiles) + 1) // 2
    page = core.new(2 * 1080 + 60, rows * 580 + 20, "#070809")
    for i, t in enumerate(tiles):
        core.put(page, t, 20 + (i % 2) * 1100, 20 + (i // 2) * 580, anchor="lt")
    target = os.path.join(HERE, "總覽.jpg")
    page.convert("RGB").save(target, quality=90)
    print(target)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    c = sub.add_parser("cost")
    c.add_argument("codes", nargs="*")
    c.add_argument("--per", type=float, default=3.0)
    p = sub.add_parser("prompt")
    p.add_argument("code")
    a = sub.add_parser("apply")
    a.add_argument("base")
    a.add_argument("effect", help="清單編號，或特效影片路徑")
    a.add_argument("-o", "--output", required=True)
    a.add_argument("--at", type=float, default=0.0)
    a.add_argument("--length", type=float, default=0.0)
    a.add_argument("--scale", type=float, default=1.0, help="1＝鋪滿底片")
    a.add_argument("--x", type=float, default=0.5)
    a.add_argument("--y", type=float, default=0.5)
    a.add_argument("--opacity", type=float, default=1.0)
    a.add_argument("--fade", type=float, default=0.25)
    a.add_argument("--loop", action="store_true")
    a.add_argument("--mode", choices=("screen", "key", "multiply"))
    a.add_argument("--crush", type=float, default=0.05, help="黑底壓黑、白底提白的幅度")
    # 小雲雀生成的綠偏暗（約 22,135,65），容許值放太大會把金色吃成半透明
    a.add_argument("--similarity", type=float, default=0.10)
    a.add_argument("--blend", type=float, default=0.04)
    sub.add_parser("sheet")
    args = ap.parse_args()
    data = catalog()
    if args.cmd == "list":
        for e in data["效果"]:
            state = "已生成" if clip_of(e) else "未生成"
            print(f"{e['編號']}  {e['名稱']}｜{e['分類']}｜{e['底色']}｜{e['秒數']} 秒｜{state}｜{e['用在']}")
    elif args.cmd == "cost":
        items = [entry(data, c) for c in args.codes] or [e for e in data["效果"] if not clip_of(e)]
        secs = sum(e["秒數"] for e in items)
        print(f"{len(items)} 個、{secs} 秒、約 {secs * args.per:g} 積分（每秒 {args.per:g}，價格會變，不含重生）")
    elif args.cmd == "prompt":
        print(full_prompt(data, entry(data, args.code)))
    elif args.cmd == "apply":
        apply(args)
    else:
        sheet(args)


if __name__ == "__main__":
    main()
