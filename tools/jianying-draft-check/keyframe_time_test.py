"""剪映關鍵影格時間基準測試。升級剪映後重跑一次，確認規則沒變。

1) python keyframe_time_test.py build <草稿根目錄> <素材資料夾>
2) 在剪映打開草稿「測試_關鍵影格時間」，匯出 1080P 30fps
3) python keyframe_time_test.py measure <匯出影片>

素材是黑底置中白方塊；每段 2 秒，縮放 0.4 → 1.0（中點）→ 0.4。量方塊寬度就知道剪映實際怎麼讀時間。
"""
import subprocess
import sys
from pathlib import Path

NAME = "測試_關鍵影格時間"
FPS, SEG, SRC = 30, 2_000_000, 10_000_000
# 代號, 速度, 來源起點, 寫法（segment＝從片段開頭算；source＝起點＋經過時間×速度；shift＝起點＋經過時間）
CASES = [("A", 1.0, SRC, "segment"), ("B", 1.0, SRC, "source"), ("C", 2.0, SRC, "source"), ("D", 2.0, SRC, "shift"),
         ("E", 0.5, SRC, "source"), ("F", 0.5, SRC, "shift"), ("G", 1.0, 0, "segment")]


def build(root, folder):
    import pyJianYingDraft as draft

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    video = folder / "白方塊.mp4"
    if not video.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=1080x1920:r=30:d=30", "-vf",
                        "drawbox=x=240:y=660:w=600:h=600:color=white:t=fill", "-pix_fmt", "yuv420p", str(video)],
                       check=True)
    script = draft.DraftFolder(root).create_draft(NAME, 1080, 1920, fps=FPS, allow_replace=False)
    script.append_track(draft.TrackSpec(draft.TrackType.video, name="測試"))
    material = draft.VideoMaterial(str(video))
    for n, (_, speed, start, mode) in enumerate(CASES):
        target = draft.Timerange(n * SEG, SEG)
        source = draft.Timerange(start, round(SEG * speed))
        extra = {} if speed == 1 else {"speed": speed}
        segment = draft.VideoSegment(material, target, source_timerange=source, **extra)
        segment.target_timerange = target
        for t, value in ((0, 0.4), (SEG // 2, 1.0), (SEG - 1, 0.4)):
            offset = {"segment": t, "source": start + round(t * speed), "shift": start + t}[mode]
            segment.add_keyframe(draft.KeyframeProperty.uniform_scale, offset, value)
        script.add_segment(segment, track="測試")
    script.save()
    print("草稿已建立：", Path(root) / NAME)


def measure(video):
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", "scale=540:960", "-f", "rawvideo", "-pix_fmt",
                          "gray", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 960, 540)
    scale = [(frame[480] > 128).sum() / 300 for frame in frames]
    for n, (code, speed, start, mode) in enumerate(CASES):
        got = [scale[n * 60 + k] for k in (1, 15, 30, 45, 58)]
        want = [0.4 + 0.6 * (1 - abs(k - 30) / 30) for k in (1, 15, 30, 45, 58)]
        error = max(abs(a - b) for a, b in zip(got, want))
        print(f"{code} 速度{speed} 起點{start / 1e6:.0f}s 寫法={mode:7s} 量到 {[round(v, 2) for v in got]} "
              f"最大誤差 {error:.2f} → {'正確' if error < 0.05 else '錯誤'}")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 3 and sys.argv[1] == "measure":
        measure(sys.argv[2])
    else:
        sys.exit(__doc__)
