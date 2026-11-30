"""產生剪映草稿時的關鍵影格規則（只用標準函式庫，任何 venv 都能匯入）。剪映 11.9.1 實測。

1. 片段只有「位置 X」關鍵影格、沒有「位置 Y」時，剪映會每隔一格把畫面畫到上下對稱的位置（閃爍）。
   只要任一軸要打關鍵影格，兩軸都要在相同時間點打 → pair_position()
2. 影片、照片片段的 time_offset 是「素材時間」，不是片段開頭起算。寫錯時推鏡、淡入淡出會停在固定值
   → source_offset()。文字片段沒有素材時間，照片段開頭起算。
"""


def source_offset(elapsed, source_start, speed=1.0):
    """片段開頭起算的時間（微秒）→ add_keyframe 要填的 time_offset。source_start 是最後實際採用的來源起點。"""
    return source_start + round(elapsed * speed)


def _at(points, t):
    """points=[[時間, 值]] 在時間 t 的值（中間線性內插，頭尾維持不變）。"""
    if t <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            return v1 if t1 == t0 else v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return points[-1][1]


def pair_position(keyframes, clip, x="x", y="y"):
    """keyframes：{屬性: [[時間, 值]]}；clip：固定值。回傳新的 keyframes，位置兩軸時間點一致。"""
    present = [k for k in (x, y) if keyframes.get(k)]
    if not present:
        return keyframes
    times = sorted({t for k in present for t, _ in keyframes[k]})
    out = dict(keyframes)
    for k in (x, y):
        points = sorted(keyframes[k]) if keyframes.get(k) else [[times[0], clip.get(k, 0.0)]]
        out[k] = [[t, round(_at(points, t), 6)] for t in times]
    return out
