"""閃爍成因對照測試：同一張白色方塊放在固定位置，每段只改一個條件，量剪映匯出的位置有沒有跳。

1) python flicker_cause_test.py build <草稿根目錄> <素材資料夾>
2) 剪映打開「測試_閃爍原因」匯出 1080P 30fps
3) python flicker_cause_test.py measure <匯出影片>
"""
import subprocess
import sys
from pathlib import Path

NAME, FPS, SEG = "測試_閃爍原因", 30, 2_000_000
X0, Y0 = 0.4, 0.6  # 片段固定位置（半個畫布為單位，右、上為正）
# 代號, 說明, 固定位置, 關鍵影格 {屬性: [(秒, 值)]}, 內建入場動畫, 素材
CASES = [
    ("T1", "無關鍵影格", (0, Y0), {}, None, "png"),
    ("T2", "只有 X（移動）", (0, Y0), {"position_x": [(0, -0.4), (0.3, 0)]}, None, "png"),
    ("T3", "只有 X（兩點同值）", (0, Y0), {"position_x": [(0, 0), (0.3, 0)]}, None, "png"),
    ("T4", "只有 X（單一點）", (0, Y0), {"position_x": [(0, 0)]}, None, "png"),
    ("T5", "只有 Y（移動），X 固定非 0", (X0, Y0), {"position_y": [(0, 0.3), (0.3, Y0)]}, None, "png"),
    ("T6", "X＋Y 成對", (0, Y0), {"position_x": [(0, -0.4), (0.3, 0)], "position_y": [(0, Y0), (0.3, Y0)]}, None, "png"),
    ("T7", "只有透明度", (0, Y0), {"alpha": [(0, 0.5), (0.3, 1)]}, None, "png"),
    ("T8", "只有縮放", (0, Y0), {"uniform_scale": [(0, 0.8), (0.3, 1)]}, None, "png"),
    ("T9", "內建入場：向右滑動（無關鍵影格）", (0, Y0), {}, "向右滑动", "png"),
    ("T10", "內建入場：渐显（無關鍵影格）", (0, Y0), {}, "渐显", "png"),
    ("T11", "只有 X，Y 為負", (0, -Y0), {"position_x": [(0, -0.4), (0.3, 0)]}, None, "png"),
    ("T12", "只有 X，素材是影片", (0, Y0), {"position_x": [(0, -0.4), (0.3, 0)]}, None, "mp4"),
]


def build(root, folder):
    import pyJianYingDraft as draft

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    black, png, mp4 = folder / "全黑.mp4", folder / "方塊.png", folder / "方塊影片.mp4"
    for path, source in ((black, ["-f", "lavfi", "-i", "color=black:s=1080x1920:r=30:d=30"]),
                         (png, ["-f", "lavfi", "-i", "color=white:s=300x150:d=1", "-frames:v", "1"]),
                         (mp4, ["-f", "lavfi", "-i", "color=white:s=300x150:r=30:d=5"])):
        if not path.exists():
            extra = [] if path.suffix == ".png" else ["-pix_fmt", "yuv420p"]
            subprocess.run(["ffmpeg", "-v", "error", "-y", *source, *extra, str(path)], check=True)
    script = draft.DraftFolder(root).create_draft(NAME, 1080, 1920, fps=FPS, allow_replace=False)
    script.append_track(draft.TrackSpec(draft.TrackType.video, name="底"))
    script.append_track(draft.TrackSpec(draft.TrackType.video, name="方塊"))
    script.add_segment(draft.VideoSegment(draft.VideoMaterial(str(black)), draft.Timerange(0, SEG * len(CASES))),
                       track="底")
    materials = {"png": draft.VideoMaterial(str(png)), "mp4": draft.VideoMaterial(str(mp4))}
    for n, (_, _, (x, y), keyframes, intro, kind) in enumerate(CASES):
        segment = draft.VideoSegment(materials[kind], draft.Timerange(n * SEG, SEG),
                                     source_timerange=draft.Timerange(0, SEG),
                                     clip_settings=draft.ClipSettings(scale_x=0.28, scale_y=0.28, transform_x=x,
                                                                      transform_y=y))
        for prop, points in keyframes.items():
            for seconds, value in points:
                scaled = value * 0.28 if prop == "uniform_scale" else value
                segment.add_keyframe(getattr(draft.KeyframeProperty, prop), round(seconds * 1e6), scaled)
        if intro:
            segment.add_animation(getattr(draft.IntroType, intro), 300_000)
        script.add_segment(segment, track="方塊")
    script.save()
    print("草稿已建立：", Path(root) / NAME)


def measure(video):
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", "scale=270:480", "-f", "rawvideo", "-pix_fmt",
                          "gray", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 480, 270)
    for n, (code, label, (x, y), _, _, _) in enumerate(CASES):
        centers = []
        for frame in frames[n * 60 + 15 : n * 60 + 58]:  # 進場結束後
            ys, xs = np.nonzero(frame > 60)
            centers.append((round(float(xs.mean()) * 4), round(float(ys.mean()) * 4)) if len(ys) else None)
        want = (round(540 + x * 540), round(960 - y * 960))
        wrong = sum(c is None or abs(c[0] - want[0]) > 12 or abs(c[1] - want[1]) > 12 for c in centers)
        seen = sorted({c for c in centers if c}, key=str)[:4]
        print(f"{code:4s}{label:24s} 應在 {want}　位置不對 {wrong:2d}/{len(centers)} 格　出現過 {seen} "
              f"→ {'閃爍' if wrong else '正常'}")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 3 and sys.argv[1] == "measure":
        measure(sys.argv[2])
    else:
        sys.exit(__doc__)
