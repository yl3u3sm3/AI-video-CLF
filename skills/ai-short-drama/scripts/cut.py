"""依語音與鏡頭點修剪各段，壓到指定長度並接片尾。

用法：  cut.py <專案> <剪輯設定.json> plan|render
需要先跑 qa.py analyze 產生 生成/檢查/分析.json。設定欄位見 references/提示詞與連戲.md「剪輯設定」。
"""
import io, os, sys, json, wave, subprocess, tempfile
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
base, cfg_path, mode = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
C = json.load(io.open(cfg_path, encoding="utf-8-sig"))
pj = json.load(io.open(os.path.join(base, "短劇.json"), encoding="utf-8-sig"))
chk = os.path.join(base, pj.get("out_dir", "生成"), "檢查")
A = json.load(io.open(os.path.join(chk, "分析.json"), encoding="utf-8"))
END = C.get("ending", "")
TARGET, FPS = C["target_seconds"], C.get("fps", 24)
PRE, POST = C.get("pad_before", 0.14), C.get("pad_after", 0.22)
W, H = C.get("size", [1080, 1920])
SRC_W, SRC_H = C.get("source_size", [496, 864])
key = lambda s: tuple(int(x) for x in s.split("."))
DROP = {int(k) for k in C.get("drop_segments", {})}
DROP_SHOT = {key(k) for k in C.get("drop_shots", {})}
SILENT = {key(k): v for k, v in C.get("silent_shots", {}).items()}
FLIP = {key(k) for k in C.get("flip_shots", [])}
FADE_IN = {int(k): v for k, v in C.get("fade_in", {}).items()}
FADE_OUT = {int(k): v for k, v in C.get("fade_out", {}).items()}
END_TEXT = C.get("end_text", {})  # {"segment": 32, "text": "劇終", "seconds": 1.9}
work = tempfile.mkdtemp(prefix="cut_")


def ffdur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)


def pieces():
    out = []
    for n in sorted(int(k) for k in A):
        if n in DROP:
            continue
        a = A[str(n)]
        edges = [0.0] + a["cuts"] + [a["dur"]]
        speech = [(s, e) for s, e in a["vad"]] + [(w[0], w[1]) for w in a["words"]] if a["lines"] else []
        for k in range(len(edges) - 1):
            s0, s1 = edges[k], edges[k + 1]
            if (n, k) in DROP_SHOT:
                continue
            if (n, k) in SILENT:
                x, y = SILENT[(n, k)]
                out.append([n, k, x, min(y, a["dur"]), False])
                continue
            inside = [(max(s, s0), min(e, s1)) for s, e in speech if min(e, s1) - max(s, s0) > 0.5 * min(e - s, 0.6)]
            if not inside:
                continue
            x = max(s0 + 0.02, min(s for s, _ in inside) - PRE)
            y = min(s1 - 0.02, max(e for _, e in inside) + POST)
            if out and out[-1][0] == n and x - out[-1][3] < 0.25:
                out[-1][3] = y
            else:
                out.append([n, k, x, y, True])
    return out


def speech_gain(n):
    a = A[str(n)]
    f = os.path.join(chk, f"a{n:02d}.wav")
    if not (a["lines"] and a["vad"] and os.path.exists(f)):
        return 0.0
    w = wave.open(f)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    sp = np.concatenate([x[int(s * 16000):int(e * 16000)] for s, e in a["vad"]])
    db = 20 * np.log10(np.sqrt(np.mean(sp ** 2)) + 1e-9)
    peak = 20 * np.log10(np.abs(sp).max() + 1e-9)
    return float(np.clip(min(-20 - db, -1.5 - peak), -8, 12))


def composite(idx, c, P):
    """聲音蓋畫面：刪掉位置衝突的畫面，把那句聲音疊到下一個畫面開頭，兩段畫面可疊化。
    c = {"replace": ["6.1","7.0","8.0"], "audio_head": [6, 2.80, 1.28], "video": [[7, 0.25, 3.60], [8, 0.70, 2.10]], "crossfade": 0.35}
    """
    (n1, s1, d1), (n2, s2, d2) = c["video"]
    an, astart, alen = c["audio_head"]
    xf = c.get("crossfade", 0.35)
    f = os.path.join(work, f"comp{idx}.mkv")
    fmt = f"fps={FPS},scale={SRC_W}:{SRC_H}:force_original_aspect_ratio=increase,crop={SRC_W}:{SRC_H},setsar=1,format=yuv420p,settb=1/{FPS}"
    au = "aresample=48000,aformat=channel_layouts=stereo"
    fc = (f"[0:v]{fmt}[a];[1:v]{fmt}[b];[a][b]xfade=transition=fade:duration={xf}:offset={d1 - xf}[v];"
          f"[2:a]volume={speech_gain(an):.2f}dB,{au},apad,atrim=0:{alen},afade=t=out:st={alen - 0.06}:d=0.06[g];"
          f"[0:a]volume={speech_gain(n1):.2f}dB,{au},atrim={alen}:{d1},asetpts=PTS-STARTPTS,afade=t=in:d=0.08[m];"
          f"[g][m]concat=n=2:v=0:a=1[x];[1:a]volume={speech_gain(n2):.2f}dB,{au}[y];[x][y]acrossfade=d={xf}[au]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s1), "-t", str(d1), "-i", A[str(n1)]["file"],
                    "-ss", str(s2), "-t", str(d2), "-i", A[str(n2)]["file"], "-ss", str(astart), "-t", str(alen), "-i", A[str(an)]["file"],
                    "-filter_complex", fc, "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-crf", "12", "-c:a", "pcm_s16le", f], check=True)
    keys = [key(k) for k in c["replace"]]
    at = next((i for i, p in enumerate(P) if (p[0], p[1]) == keys[0]), None)
    if at is None or [(p[0], p[1]) for p in P[at:at + len(keys)]] != keys:
        raise SystemExit(f"composite 的 replace 和剪輯清單對不上：{c['replace']}")
    cid = 900 + idx
    d = ffdur(f)
    P[at:at + len(keys)] = [[cid, 0, 0.0, d, False]]
    A[str(cid)] = dict(file=f, dur=d, lines=[], vad=[], words=[], cuts=[])


P = pieces()
for i, c in enumerate(C.get("composites", [])):
    composite(i, c, P)
total = sum(p[3] - p[2] for p in P)
end_dur = ffdur(END) if END else 0.0
speed = max(1.0, total / (TARGET - end_dur))
print(f"pieces {len(P)}  修剪後 {total:.1f}s  片尾 {end_dur:.2f}s  加速 {speed:.3f}")
if speed > C.get("max_speed", 1.1):
    print("警告：加速超過上限，應多刪鏡頭或段落（刪台詞要列給使用者確認）")
if mode == "plan":
    for p in P:
        print(f"{p[0]:02d}.{p[1]} {p[2]:.2f}-{p[3]:.2f} ({p[3] - p[2]:.2f}){'' if p[4] else ' 空鏡'}")
    sys.exit(0)

out = os.path.join(base, C["output"].replace("/", os.sep))
if os.path.exists(out):
    raise SystemExit("輸出檔已存在，改版請換檔名：" + out)
os.makedirs(os.path.dirname(out), exist_ok=True)
first, last = {}, {}
for i, p in enumerate(P):
    first.setdefault(p[0], i)
    last[p[0]] = i
VF = f"scale=-2:{H}:flags=lanczos,crop={W}:{H},unsharp=5:5:0.4,setsar=1"
listing, done_frames, elapsed = [], 0, 0.0
for i, (n, k, x, y, talk) in enumerate(P):
    elapsed += (y - x) / speed
    frames = int(round(elapsed * FPS)) - done_frames
    done_frames += frames
    d = frames / FPS
    vf = [f"setpts=(PTS-STARTPTS)/{speed:.6f}", f"fps={FPS}", VF, "format=yuv420p", "tpad=stop_mode=clone:stop_duration=0.2"]
    if (n, k) in FLIP:
        vf.insert(0, "hflip")
    af = [f"atempo={speed:.6f}", f"volume={0.0 if n >= 900 else speech_gain(n):.2f}dB", "aresample=48000", "aformat=channel_layouts=stereo", "apad",
          f"atrim=0:{d:.6f}", "afade=t=in:d=0.025", f"afade=t=out:st={max(d - 0.035, 0):.4f}:d=0.035"]
    if n in FADE_IN and first[n] == i:
        vf.append(f"fade=t=in:d={FADE_IN[n]}")
        af.append(f"afade=t=in:d={FADE_IN[n]}")
    if END_TEXT and END_TEXT.get("segment") == n and last[n] == i:
        font = "C\\:/Windows/Fonts/msjhbd.ttc"
        vf.append(f"drawtext=fontfile='{font}':text='{END_TEXT['text']}':fontsize=92:fontcolor=white:borderw=3:bordercolor=black@0.6:x=(w-text_w)/2:y=h*0.44:enable='gte(t,{max(d - END_TEXT.get('seconds', 1.9), 0):.3f})'")
    if n in FADE_OUT and last[n] == i:
        st = max(d - FADE_OUT[n], 0)
        vf.append(f"fade=t=out:st={st:.3f}:d={FADE_OUT[n]}")
        af.append(f"afade=t=out:st={st:.3f}:d={FADE_OUT[n]}")
    f = os.path.join(work, f"p{i:03d}.mkv")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{x:.3f}", "-t", f"{y - x:.3f}", "-i", A[str(n)]["file"], "-vf", ",".join(vf), "-af", ",".join(af),
                    "-frames:v", str(frames), "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-c:a", "pcm_s16le", f], check=True)
    listing.append(f)
if END:
    f = os.path.join(work, "p999_end.mkv")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", END, "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p",
                    "-af", f"aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{end_dur:.6f}", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-c:a", "pcm_s16le", f], check=True)
    listing.append(f)
lst = os.path.join(work, "list.txt")
io.open(lst, "w", encoding="utf-8").write("".join(f"file '{os.path.basename(p)}'\n" for p in listing))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                "-af", "alimiter=limit=0.89:level=disabled", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)

rows = ["# 剪輯清單", "", f"加速 {speed:.3f} 倍；片尾 `{END or '無'}`。", "", "| 順序 | 段 | 原段落起訖（秒） | 成片起點 | 類型 |", "|---|---|---|---|---|"]
acc = 0.0
for i, (n, k, x, y, talk) in enumerate(P, 1):
    label = "合成" if n >= 900 else f"{n:02d}.{k}"
    rows.append(f"| {i} | {label}{'（鏡像）' if (n, k) in FLIP else ''} | {x:.2f}–{y:.2f} | {int(acc // 60)}:{acc % 60:04.1f} | {'台詞' if talk else '空鏡'} |")
    acc += (y - x) / speed
for title, field in (("整段刪除", "drop_segments"), ("段內刪掉的鏡頭", "drop_shots")):
    rows += ["", f"## {title}", ""] + [f"- {k}：{v}" for k, v in C.get(field, {}).items()]
io.open(os.path.splitext(out)[0] + "_剪輯清單.md", "w", encoding="utf-8").write("\n".join(rows) + "\n")
print(out, f"{ffdur(out):.3f}s")
