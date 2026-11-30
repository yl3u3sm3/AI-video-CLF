"""把指定時間範圍依短停頓切成小段，逐段單獨轉寫，用來找切點與贅字。

用法：python -X utf8 chunks.py <模型資料夾> <16k wav> <輸出.json> <起-迄> [起-迄 ...]
音量門檻：10ms 一格的 RMS 低於 -35 dBFS 連續 0.12 秒以上視為停頓。
"""
import json
import os
import sys
import wave
from pathlib import Path

import numpy as np

nvidia = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
for bin_dir in nvidia.glob("*/bin"):
    os.add_dll_directory(str(bin_dir))
    os.environ["PATH"] = f"{bin_dir};{os.environ['PATH']}"

from faster_whisper import WhisperModel

from transcribe_util import to_trad

model_dir, wav, out = sys.argv[1:4]
with wave.open(wav) as wf:
    audio = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
SR, HOP = 16000, 160
frames = len(audio) // HOP
rms = np.sqrt(np.mean(audio[: frames * HOP].reshape(frames, HOP) ** 2, axis=1) + 1e-12)
loud = 20 * np.log10(rms) > -35

model = WhisperModel(model_dir, device="cuda", compute_type="int8_float16", local_files_only=True)
result = []
for spec in sys.argv[4:]:
    a, b = (float(x) for x in spec.split("-"))
    runs, start, quiet = [], None, 0
    for i in range(int(a * 100), int(b * 100) + 1):
        if loud[i]:
            if start is None:
                start = i
            last, quiet = i, 0
        elif start is not None:
            quiet += 1
            if quiet >= 12:
                runs.append((start, last + 1))
                start = None
    if start is not None:
        runs.append((start, last + 1))
    chunks = []
    for s, e in runs:
        if e - s < 6:
            continue
        clip = audio[max(0, s - 8) * HOP : (e + 8) * HOP]
        segs, _ = model.transcribe(clip, language="zh", beam_size=5, condition_on_previous_text=False,
                                   initial_prompt="以下是繁體中文。", without_timestamps=True)
        text = to_trad("".join(x.text for x in segs).strip())
        chunks.append({"start": s / 100, "end": e / 100, "text": text})
    result.append({"range": spec, "chunks": chunks})
    print(f"## {spec}")
    for c in chunks:
        print(f"  {c['start']:7.2f}-{c['end']:7.2f} ({c['end'] - c['start']:4.2f}) {c['text']}")
Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
