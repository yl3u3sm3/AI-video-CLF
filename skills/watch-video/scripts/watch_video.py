"""看影片：本機抽畫面拼圖、偵測切點、中文轉寫，輸出 report.md 給 Claude 對照著看。

用法（python 加 -X utf8）：
轉寫模型：環境變數 WHISPER_MODEL 指到本機 faster-whisper 模型資料夾。
  python -X utf8 watch_video.py <影片> [--out 資料夾] [--start 秒|分:秒] [--end 秒|分:秒]
      [--fps 每秒張數] [--max-frames 張數] [--cell 格寬] [--no-audio] [--no-cuts]
      [--lang zh|auto] [--prompt 專有名詞提示]

只處理本機檔案，不連網、不改原片。
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tempfile
import time
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MODEL_DIR = Path(os.environ.get("WHISPER_MODEL") or HERE / "models" / "faster-whisper-large-v3")
CUDA_DLLS = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
FONT = "msjhbd.ttc"  # Pillow 會自己找系統字型
HARD_MAX_FRAMES = 300


def parse_time(value: str | None) -> float | None:
    if value is None:
        return None
    seconds = 0.0
    for part in value.split(":"):
        seconds = seconds * 60 + float(part)
    return seconds


def fmt(seconds: float) -> str:
    minutes, sec = divmod(seconds, 60)
    return f"{int(minutes):02d}:{sec:05.2f}"


def budget(duration: float, focused: bool) -> int:
    if focused:
        return min(100, max(10, round(duration * 4)))
    if duration <= 30:
        return max(12, round(duration))
    if duration <= 60:
        return 40
    if duration <= 180:
        return 60
    if duration <= 600:
        return 80
    return 100


def probe(path: Path) -> dict:
    with av.open(str(path)) as box:
        if not box.streams.video:
            raise SystemExit("這個檔案沒有影像軌")
        video = box.streams.video[0]
        if box.duration:
            duration = box.duration / av.time_base
        else:
            duration = float(video.duration * video.time_base)
        first = next(box.decode(video))
        return {
            "duration": duration,
            "width": first.width,
            "height": first.height,
            "rotation": int(getattr(first, "rotation", 0) or 0),
            "fps": float(video.average_rate or 0),
            "has_audio": bool(box.streams.audio),
        }


def upright(frame: av.VideoFrame, width: int) -> Image.Image:
    """縮到指定寬度並依手機的旋轉標記轉正。"""
    rotation = int(getattr(frame, "rotation", 0) or 0) % 360
    sideways = rotation in (90, 270)
    shown_w, shown_h = (frame.height, frame.width) if sideways else (frame.width, frame.height)
    height = max(2, round(width * shown_h / shown_w))
    raw_w, raw_h = (height, width) if sideways else (width, height)
    image = frame.reformat(width=raw_w, height=raw_h, format="rgb24").to_image()
    # rotation 是畫面要逆時針轉回來的角度，與 PIL rotate 同向
    return image.rotate(rotation, expand=True) if rotation else image


def scan(path: Path, start: float, end: float, times: list[float], cell: int, want_cuts: bool):
    """走一遍影像：到時間點就留一張，順便比對相鄰畫格找切點。"""
    shots: list[tuple[float, Image.Image]] = []
    diffs: list[tuple[float, float]] = []
    with av.open(str(path)) as box:
        video = box.streams.video[0]
        video.thread_type = "AUTO"
        origin = float(video.start_time * video.time_base) if video.start_time else 0.0
        if start > 0:
            box.seek(int((start + origin) / video.time_base), stream=video, backward=True)
        previous = None
        index = 0
        for frame in box.decode(video):
            if frame.time is None:
                continue
            now = frame.time - origin
            if now < start - 1e-3:
                continue
            if now > end + 1e-3:
                break
            if want_cuts:
                small = frame.reformat(width=64, height=64, format="gray").to_ndarray().astype(np.int16)
                if previous is not None:
                    diffs.append((now, float(np.abs(small - previous).mean())))
                previous = small
            if index < len(times) and now >= times[index] - 1e-3:
                shots.append((now, upright(frame, cell)))
                while index < len(times) and now >= times[index] - 1e-3:
                    index += 1
            if not want_cuts and index >= len(times):
                break
    return shots, find_cuts(diffs)


def find_cuts(diffs: list[tuple[float, float]]) -> list[float]:
    """畫面差異明顯高過前後鄰近畫格才算硬切；疊化、慢轉場抓不到。"""
    cuts: list[float] = []
    values = np.array([d for _, d in diffs])
    for i, (when, value) in enumerate(diffs):
        if value < 22:
            continue
        around = np.concatenate([values[max(0, i - 8):i], values[i + 1:i + 9]])
        if around.size and value < 3 * max(float(np.median(around)), 3.0):
            continue
        if cuts and when - cuts[-1] < 0.25:
            continue
        cuts.append(when)
    return cuts


def sheets(shots, out: Path) -> list[tuple[Path, float, float]]:
    if not shots:
        return []
    cell_w, cell_h = shots[0][1].size
    bar = 30
    columns = max(1, min(6, 1600 // cell_w))
    rows = max(1, 1300 // (cell_h + bar))
    per_sheet = columns * rows
    font = ImageFont.truetype(FONT, 22)
    made = []
    for number in range(math.ceil(len(shots) / per_sheet)):
        group = shots[number * per_sheet:(number + 1) * per_sheet]
        used_rows = math.ceil(len(group) / columns)
        sheet = Image.new("RGB", (columns * (cell_w + 6) - 6, used_rows * (cell_h + bar + 6) - 6), (25, 25, 25))
        draw = ImageDraw.Draw(sheet)
        for i, (when, image) in enumerate(group):
            x = (i % columns) * (cell_w + 6)
            y = (i // columns) * (cell_h + bar + 6)
            draw.text((x + 6, y + 1), fmt(when), font=font, fill=(255, 230, 0))
            sheet.paste(image, (x, y + bar))
        file = out / f"sheet_{number + 1:02d}.jpg"
        sheet.save(file, quality=88)
        made.append((file, group[0][0], group[-1][0]))
    return made


def read_audio(path: Path, start: float, end: float) -> np.ndarray:
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    first_time = None
    with av.open(str(path)) as box:
        audio = box.streams.audio[0]
        origin = float(audio.start_time * audio.time_base) if audio.start_time else 0.0
        if start > 0:
            box.seek(int((start + origin) / audio.time_base), stream=audio, backward=True)
        for frame in box.decode(audio):
            now = (frame.time - origin) if frame.time is not None else 0.0
            if now > end:
                break
            if first_time is None:
                first_time = now
            for piece in resampler.resample(frame):
                chunks.append(piece.to_ndarray().reshape(-1))
        for piece in resampler.resample(None):
            chunks.append(piece.to_ndarray().reshape(-1))
    if not chunks:
        return np.zeros(0, np.float32)
    samples = np.concatenate(chunks).astype(np.float32) / 32768
    skip = max(0, round((start - (first_time or 0.0)) * 16000))
    return samples[skip:skip + round((end - start) * 16000)]


def split_lines(segments, offset: float) -> list[tuple[float, float, str]]:
    """把逐詞時間重新分行（標點、停頓或過長就換行），免得好幾句黏成一段。"""
    rows: list[tuple[float, float, str]] = []
    for segment in segments:
        words = list(segment.words or [])
        if not words:
            rows.append((segment.start + offset, segment.end + offset, segment.text.strip()))
            continue
        line = []
        for i, word in enumerate(words):
            line.append(word)
            text = "".join(w.word for w in line).strip()
            pause = i + 1 < len(words) and words[i + 1].start - word.end > 0.4
            if i + 1 == len(words) or pause or len(text) >= 22 or text.endswith(tuple("。！？，!?,")):
                rows.append((line[0].start + offset, word.end + offset, text.rstrip("。，,")))
                line = []
    return [row for row in rows if row[2]]


def transcribe(samples: np.ndarray, offset: float, lang: str, prompt: str) -> tuple[list[tuple[float, float, str]], str]:
    for bin_dir in CUDA_DLLS.glob("*/bin"):
        os.add_dll_directory(str(bin_dir))
        os.environ["PATH"] = f"{bin_dir};{os.environ['PATH']}"
    from faster_whisper import WhisperModel
    from opencc import OpenCC

    to_trad = OpenCC("s2tw")

    def run(device: str, compute: str):
        model = WhisperModel(str(MODEL_DIR), device=device, compute_type=compute, local_files_only=True)
        segments, info = model.transcribe(
            samples,
            language=None if lang == "auto" else lang,
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 400},
            condition_on_previous_text=False,
            initial_prompt=prompt or None,
            word_timestamps=True,
        )
        # segments 是產生器，在這裡跑完才抓得到顯卡錯誤
        rows = split_lines(segments, offset)
        if info.language == "zh":
            rows = [(a, b, to_trad.convert(t)) for a, b, t in rows]
        return rows, f"{info.language}，本機 large-v3（{device}）"

    try:
        return run("cuda", "int8_float16")
    except Exception as exc:  # 顯卡被占用或缺函式庫時改用 CPU
        print(f"顯卡轉寫失敗，改用 CPU（較慢）：{exc}", file=sys.stderr)
        return run("cpu", "int8")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="本機看影片：抽畫面、找切點、轉逐字稿")
    ap.add_argument("video")
    ap.add_argument("--out", help="輸出資料夾（要是空的或不存在；預設系統暫存）")
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--fps", type=float, help="每秒抽幾張，拆特效用 6–12")
    ap.add_argument("--max-frames", type=int, help=f"張數上限，最高 {HARD_MAX_FRAMES}")
    ap.add_argument("--cell", type=int, help="拼圖每格寬度（字看不清楚時加大）")
    ap.add_argument("--no-audio", action="store_true", help="不轉寫")
    ap.add_argument("--no-cuts", action="store_true", help="不找切點")
    ap.add_argument("--lang", default="zh", help="語言代碼或 auto")
    ap.add_argument("--prompt", default="以下是繁體中文的影片內容。", help="人名、專有名詞提示")
    args = ap.parse_args()

    source = Path(args.video)
    if not source.is_file():
        raise SystemExit(f"找不到影片：{source}")
    began = time.time()
    meta = probe(source)
    start = parse_time(args.start) or 0.0
    end = parse_time(args.end)
    end = meta["duration"] if end is None else min(end, meta["duration"])
    if start < 0 or end <= start:
        raise SystemExit(f"時間範圍不對：{start}–{end}（影片長 {meta['duration']:.2f} 秒）")
    span = end - start
    focused = args.start is not None or args.end is not None

    if args.out:
        out = Path(args.out)
        if out.exists() and any(out.iterdir()):
            raise SystemExit(f"輸出資料夾不是空的，換一個：{out}")
        out.mkdir(parents=True, exist_ok=True)
    else:
        out = Path(tempfile.mkdtemp(prefix="watch-"))

    cap = min(args.max_frames or (HARD_MAX_FRAMES if args.fps else 100), HARD_MAX_FRAMES)
    wanted = round(span * args.fps) if args.fps else budget(span, focused)
    count = max(1, min(wanted, cap))
    step = span / count
    # 指定 fps 時從起點開始排；自動模式取每段中間
    lead = 0.0 if args.fps else step / 2
    times = [start + lead + i * step for i in range(count)]

    rotation = meta["rotation"] % 360
    shown_w, shown_h = meta["width"], meta["height"]
    if rotation in (90, 270):
        shown_w, shown_h = shown_h, shown_w
    cell = args.cell or (310 if shown_h > shown_w else 520)

    shots, cuts = scan(source, start, end, times, cell, not args.no_cuts)
    made = sheets(shots, out)

    lines: list[tuple[float, float, str]] = []
    heard = "未轉寫"
    if not args.no_audio:
        if not meta["has_audio"]:
            heard = "影片沒有聲音軌"
        elif not MODEL_DIR.is_dir():
            heard = f"找不到本機模型：{MODEL_DIR}"
        else:
            try:
                lines, heard = transcribe(read_audio(source, start, end), start, args.lang, args.prompt)
            except Exception as exc:
                heard = f"轉寫失敗：{exc}"

    report = [
        f"# 看片報告：{source.name}",
        "",
        f"- 來源：`{source}`",
        f"- 長度：{fmt(meta['duration'])}（{meta['duration']:.2f} 秒）",
        f"- 畫面：{shown_w}×{shown_h}，{meta['fps']:.2f} fps",
        f"- 本次範圍：{fmt(start)}–{fmt(end)}",
        f"- 抽出畫面：{len(shots)} 張，約每 {step:.2f} 秒一張，拼成 {len(made)} 張圖",
        f"- 逐字稿：{heard}",
    ]
    if count < wanted:
        report.append(f"- **注意：** 原本要 {wanted} 張，受上限只抽 {count} 張；縮小範圍可看得更密。")
    report += ["", "## 畫面拼圖（依時間順序，用 Read 逐張看）", ""]
    report += [f"- `{file}`（{fmt(a)}–{fmt(b)}）" for file, a, b in made]
    if not args.no_cuts:
        edges = [start, *cuts, end]
        report += [
            "",
            "## 切點（只抓硬切，疊化與慢轉場抓不到，閃光可能誤判）",
            "",
            f"- 共 {len(cuts)} 處，平均每鏡 {span / (len(edges) - 1):.2f} 秒",
            "- " + ("、".join(fmt(c) for c in cuts) if cuts else "沒有偵測到"),
        ]
    report += ["", "## 逐字稿（機器轉寫，人名與專有名詞要核對）", ""]
    report += [f"[{fmt(a)}–{fmt(b)}] {t}" for a, b, t in lines] or ["（無）"]
    report += ["", "---", f"處理 {time.time() - began:.0f} 秒。暫存資料夾：`{out}`"]
    text = "\n".join(report) + "\n"
    (out / "report.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
