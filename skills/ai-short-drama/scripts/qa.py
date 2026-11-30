"""生成後檢查。

  qa.py <專案> frames                    每段每秒一格的總覽圖
  qa.py <專案> subs                        畫面中下段每秒兩格，找燒進畫面的字幕
  qa.py <專案> analyze                  語音時間、逐字、鏡頭點、台詞對照 -> 分析.json（剪輯要用）
所有指令可加 --segments 14-18。結果放在 <專案>/生成/檢查/。
"""
import argparse, glob, io, json, os, re, subprocess, sys, wave

WHISPER = os.environ.get("WHISPER_MODEL", "large-v3")  # 模型名稱或本機模型資料夾
FONT = "msjhbd.ttc"  # Pillow 會自己找系統字型


def seg_numbers(spec, all_numbers):
    if not spec:
        return all_numbers
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def load(base):
    cfg = json.load(io.open(os.path.join(base, "短劇.json"), encoding="utf-8-sig"))
    out = os.path.join(base, cfg.get("out_dir", "生成"))
    text = io.open(os.path.join(base, cfg["prompts_file"]), encoding="utf-8-sig").read()
    prompts = {int(n): p for n, p in re.findall(r"### 段 (\d+)（.+?）\n\n```text\n(.*?)\n```", text, flags=re.S)}
    return cfg, out, prompts


def current(base, cfg, out, n):
    """目前採用的版本：設定檔 current 指定優先，否則 生成/段NN_SD*.mp4。"""
    if str(n) in cfg.get("current", {}):
        return os.path.join(base, cfg["current"][str(n)].replace("/", os.sep))
    c = glob.glob(os.path.join(out, f"段{n:02d}_SD*.mp4"))
    if len(c) != 1:
        raise SystemExit(f"段{n:02d} 有 {len(c)} 個候選檔，請在 短劇.json 的 current 指定")
    return c[0]


def duration(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)


def pages(strips, out_prefix):
    from PIL import Image
    page, h, k = [], 0, 1
    made = []

    def flush():
        nonlocal page, h, k
        if not page:
            return
        img = Image.new("RGB", (max(s.width for s in page), sum(s.height + 6 for s in page)), (200, 0, 0))
        y = 0
        for s in page:
            img.paste(s, (0, y))
            y += s.height + 6
        f = f"{out_prefix}{k:02d}.jpg"
        img.save(f, quality=88)
        made.append(f)
        page, h, k = [], 0, k + 1

    for s in strips:
        if h + s.height > 2000:
            flush()
        page.append(s)
        h += s.height + 6
    flush()
    print("\n".join(made))


def strips_for(base, cfg, out, numbers, chk, vf, per_row, label_rate):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(FONT, 24)
    res = []
    for n in numbers:
        d = os.path.join(chk, "frames", f"{n:02d}")
        os.makedirs(d, exist_ok=True)
        for old in glob.glob(os.path.join(d, "*.png")):
            os.remove(old)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", current(base, cfg, out, n), "-vf", vf, os.path.join(d, "%03d.png")], check=True)
        fr = [Image.open(p).convert("RGB") for p in sorted(glob.glob(os.path.join(d, "*.png")))]
        for r in range(0, len(fr), per_row):
            row = fr[r:r + per_row]
            s = Image.new("RGB", (70 + per_row * (row[0].width + 4), row[0].height), (200, 0, 0))
            dr = ImageDraw.Draw(s)
            dr.rectangle((0, 0, 69, row[0].height), fill=(20, 20, 20))
            dr.text((6, 8), f"{n:02d}", font=font, fill=(255, 220, 90))
            dr.text((6, 40), f"{r / label_rate:g}s", font=font, fill=(200, 200, 200))
            for i, im in enumerate(row):
                s.paste(im, (70 + i * (im.width + 4), 0))
            res.append(s)
    return res


def analyze(base, cfg, out, prompts, numbers, chk):
    import numpy as np
    from faster_whisper import WhisperModel
    from faster_whisper.vad import get_speech_timestamps, VadOptions
    m = WhisperModel(WHISPER, device="cpu", compute_type="int8", local_files_only=True)
    dst = os.path.join(chk, "分析.json")
    res = json.load(io.open(dst, encoding="utf-8")) if os.path.exists(dst) else {}
    norm = lambda s: re.sub(r"[^\w]", "", s)
    for n in numbers:
        f = current(base, cfg, out, n)
        wav = os.path.join(chk, f"a{n:02d}.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
        w = wave.open(wav)
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        b = a / (np.abs(a).max() + 1e-9) * 0.9
        vad = [(round(s["start"] / 16000, 2), round(s["end"] / 16000, 2)) for s in get_speech_timestamps(b, VadOptions(min_silence_duration_ms=200, speech_pad_ms=60, threshold=0.4))]
        lines = re.findall(r"說：「(.+?)」$", prompts[n], flags=re.M)
        words = []
        if lines:  # 無台詞段不轉寫，避免 Whisper 在靜音處捏造字幕署名
            segs, _ = m.transcribe(b, language="zh", vad_filter=True, condition_on_previous_text=False, word_timestamps=True, initial_prompt="以下是繁體中文對白。")
            for s in segs:
                words += [(round(x.start, 2), round(x.end, 2), x.word) for x in s.words]
        sc = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-vf", "select='gt(scene,0.18)',showinfo", "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        cuts = [round(float(x), 3) for x in re.findall(r"pts_time:([\d.]+)", sc)]
        res[str(n)] = dict(file=f, dur=round(duration(f), 3), lines=lines, vad=vad, words=words, cuts=cuts)
        heard = "".join(x[2] for x in words)
        flag = "" if norm(heard) == norm("".join(lines)) else "  <- 和原文不同，用耳朵確認"
        if lines:
            print(f"{n:02d} 原：{''.join(lines)}\n   聽：{heard}{flag}", flush=True)
        io.open(dst, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False))
    print("寫入", dst)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("command", choices=["frames", "subs", "analyze"])
    ap.add_argument("--segments")
    a = ap.parse_args()
    base = os.path.abspath(a.project)
    cfg, out, prompts = load(base)
    numbers = seg_numbers(a.segments, sorted(prompts))
    chk = os.path.join(out, "檢查")
    os.makedirs(chk, exist_ok=True)
    if a.command == "analyze":
        analyze(base, cfg, out, prompts, numbers, chk)
    elif a.command == "frames":
        pages(strips_for(base, cfg, out, numbers, chk, "fps=1,scale=180:-2", 15, 1), os.path.join(chk, "畫面總覽"))
    else:
        pages(strips_for(base, cfg, out, numbers, chk, "fps=2,crop=iw:ih*0.5:0:ih*0.45,scale=248:-2", 10, 2), os.path.join(chk, "字幕掃描"))


if __name__ == "__main__":
    main()
