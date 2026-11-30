"""特效庫主程式。

  做特效.bat                      互動模式（拖檔案、打字）
  python fx.py list              列出全部效果與可改欄位
  python fx.py 3 -i 商品.png -p 標題=招牌之作
  python fx.py 10 -i 綠幕.mp4 -d 5
  加 --still 2.5 只輸出第 2.5 秒的單張預覽圖
"""
import argparse
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fxcore as core  # noqa: E402
import fx_01_10, fx_11_20, fx_21_31, fx_32_45, fx_46_57, fx_58_70, fx_71_83  # noqa: E402,F401

OUT = os.path.join(HERE, "輸出")


def free_path(path):
    """不覆蓋舊檔。"""
    base, ext = os.path.splitext(path)
    n, p = 2, path
    while os.path.exists(p):
        p = f"{base}_v{n}{ext}"
        n += 1
    return p


def render(no, inputs, params, dur=None, out=None, key="auto", still=None):
    if no not in core.EFFECTS:
        raise SystemExit(f"沒有效果 {no}，可用 1–{max(core.EFFECTS)}")
    spec = core.EFFECTS[no]
    dur = dur or spec["dur"]
    ctx = core.Ctx(spec, inputs, params, dur, key)
    frame = spec["fn"](ctx)
    ext = ".png" if still is not None else ".mp4"
    out = free_path(out or os.path.join(OUT, f"{no:02d}_{spec['name']}{ext}"))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    if still is not None:
        frame(still).convert("RGB").save(out)
    else:
        core.encode(out, frame, dur)
    return out


def show_list():
    for no, s in sorted(core.EFFECTS.items()):
        fields = "　".join(f"{k}={str(v)}".replace("\n", "\\n") for k, v in s["params"].items())
        print(f"{no:02d} {s['name']}（{s['dur']} 秒）\n   素材：{s['need']}\n   欄位：{fields}")


def split_paths(line):
    """解析拖進視窗的路徑（可多個，含引號）。"""
    found = re.findall(r'"([^"]+)"|(\S+)', line.strip())
    parts = [a or b for a, b in found]
    if parts and not all(os.path.isfile(p) for p in parts) and os.path.isfile(line.strip().strip('"')):
        return [line.strip().strip('"')]
    return parts


def interactive():
    print("=== 特效庫 ===")
    for no, s in sorted(core.EFFECTS.items()):
        print(f"{no:>3}. {s['name']}　{s['need']}")
    while True:
        raw = input("\n輸入效果編號（輸入 ? 看圖卡，直接按 Enter 結束）：").strip()
        if not raw:
            return
        if raw in ("?", "？"):
            cards = os.path.join(HERE, "圖卡", "圖卡目錄.html")
            os.startfile(cards) if os.path.exists(cards) else print("還沒有圖卡，先執行 cards.py")
            continue
        if not raw.isdigit() or int(raw) not in core.EFFECTS:
            print("沒有這個編號。")
            continue
        spec = core.EFFECTS[int(raw)]
        print(f"\n【{spec['name']}】素材：{spec['need']}")
        inputs = split_paths(input("把圖片或綠幕影片拖進來（可多個，沒有就按 Enter）："))
        params = {}
        print("逐項改字（按 Enter 用預設；換行打 \\n）")
        for k, v in spec["params"].items():
            shown = str(v).replace("\n", "\\n")
            val = input(f"  {k} [{shown}]：")
            if val:
                params[k] = val
        d = input(f"秒數 [{spec['dur']}]：").strip()
        try:
            t0 = time.time()
            print("製作中…")
            out = render(spec["no"], inputs, params, float(d) if d else None)
            print(f"完成（{time.time() - t0:.0f} 秒）：{out}")
            os.startfile(out)
        except SystemExit as e:
            print(e)
        except Exception as e:  # 互動模式要能繼續下一個
            print(f"失敗：{type(e).__name__}: {e}")


def main():
    if len(sys.argv) == 1:
        return interactive()
    if sys.argv[1] == "list":
        return show_list()
    ap = argparse.ArgumentParser(description="特效庫")
    ap.add_argument("no", type=int)
    ap.add_argument("-i", "--input", nargs="*", default=[], help="圖片或綠幕影片")
    ap.add_argument("-p", "--param", action="append", default=[], help="欄位=內容")
    ap.add_argument("-d", "--duration", type=float)
    ap.add_argument("-o", "--output")
    ap.add_argument("--key", choices=("auto", "on", "off"), default="auto", help="綠幕去背")
    ap.add_argument("--still", type=float, help="只輸出某一秒的 PNG")
    a = ap.parse_args()
    bad = [p for p in a.param if "=" not in p]
    if bad:
        raise SystemExit(f"欄位要寫成 名稱=內容：{bad}")
    params = dict(p.split("=", 1) for p in a.param)
    print(render(a.no, a.input, params, a.duration, a.output, a.key, a.still))


if __name__ == "__main__":
    main()
