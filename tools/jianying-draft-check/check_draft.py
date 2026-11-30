"""交草稿前的靜態檢查：在剪映打開「之前」跑（剪映存檔後會加密，就讀不到了）。

用法：python -X utf8 -B check_draft.py <草稿資料夾或 draft_content.json> [...]
結束碼：0 通過、1 有錯誤、2 讀不到（加密或格式不對）。只讀不寫。只用標準函式庫。
"""
import json
import sys
from pathlib import Path


TOLERANCE = 50_000  # 微秒


def lint(content):
    """回傳錯誤訊息清單。content 是 draft_content.json 解析後的內容。"""
    names = {}
    for kind in ("videos", "texts"):
        for m in content["materials"].get(kind, []):
            names[m["id"]] = Path(m.get("path") or "").name or m.get("material_name") or kind
    errors = []
    for index, track in enumerate(content["tracks"]):
        segments = sorted(track["segments"], key=lambda s: s["target_timerange"].get("start", 0))
        end = 0
        for s in segments:
            start, length = s["target_timerange"].get("start", 0), s["target_timerange"]["duration"]
            where = f"軌{index}「{track.get('name', '')}」{start / 1e6:.2f}–{(start + length) / 1e6:.2f} 秒 " \
                    f"{names.get(s.get('material_id'), '')}"
            kinds = {k["property_type"] for k in s.get("common_keyframes") or [] if k.get("keyframe_list")}
            has_x, has_y = "KFTypePositionX" in kinds, "KFTypePositionY" in kinds
            if has_x != has_y:
                errors.append(f"位置關鍵影格只有 {'X' if has_x else 'Y'}（剪映會隔格閃爍）：{where}")
            source = s.get("source_timerange") or {}  # 剪映存檔可能省略 0 起點
            used_from, used = source.get("start", 0), source.get("duration", length)
            low, high = used_from - TOLERANCE, used_from + used + TOLERANCE
            outside = sorted(k["property_type"][6:] for k in s.get("common_keyframes") or []
                             if len({round(p["values"][0], 5) for p in k["keyframe_list"]}) > 1  # 固定值不受影響
                             and any(not low <= p.get("time_offset", 0) <= high for p in k["keyframe_list"]))
            if outside:
                errors.append(f"關鍵影格時間不在素材使用範圍內（{'、'.join(outside)} 會失效）：{where}")
            if start < end:
                errors.append(f"同一軌片段重疊 {end - start} 微秒：{where}")
            end = start + length
    return errors


def main(paths):
    worst = 0
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            path = path / "draft_content.json"
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as err:
            print(f"讀不到（剪映存過檔會加密）：{path}　{type(err).__name__}")
            worst = max(worst, 2)
            continue
        errors = lint(content)
        print(f"{'失敗' if errors else '通過'}：{path.parent.name}　錯誤 {len(errors)}")
        for line in errors:
            print("  " + line)
        if errors:
            worst = max(worst, 1)
    return worst


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
