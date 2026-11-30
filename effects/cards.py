"""產生特效圖卡：單張、分類頁、全部總覽、可播放的網頁目錄。

  python cards.py            補做缺的單張圖卡，重排分類頁和目錄
  python cards.py 33 34      重做指定編號
  python cards.py all        全部重做
"""
import html
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import demo  # noqa: E402
import fx  # noqa: E402,F401  (載入全部效果)
import fxcore as core  # noqa: E402

OUT = os.path.join(HERE, "圖卡")
SINGLE = os.path.join(OUT, "單張")

CATEGORIES = [
    ("A", "開場封面", "#F2B33D", [1, 2, 32]),
    ("B", "段落標題", "#FF5C6C", [11, 21, 33]),
    ("C", "數字數據", "#4FD6E6", [5, 8, 12, 13, 28, 34]),
    ("D", "清單步驟", "#8FD14F", [4, 17, 27, 29, 35, 39]),
    ("E", "工具介面", "#56E08E", [36, 37, 38, 40, 41]),
    ("F", "商品展示", "#E8894A", [3, 6, 18, 19, 20, 23, 30]),
    ("G", "情境圖解", "#B79BEA", [7, 9, 10, 14, 16, 22, 24, 25, 26]),
    ("H", "結尾引導", "#F06FB0", [15, 31, 42, 43]),
    ("I", "換場轉場", "#C9D1D9", [44, 45, 61, 62, 77, 82]),
    ("J", "口播質感", "#DE7757", [46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57]),
    ("K", "卡點快閃", "#FF7A45", [64, 67, 71, 72, 73, 74, 80, 81]),
    ("L", "開場名牌", "#E8C27A", [63, 65, 66, 68, 75, 78]),
    ("M", "版面氛圍", "#7FB8E8", [58, 59, 60, 69, 70, 76, 79, 83]),
]

MATERIAL = {
    1: "標誌 1 張", 2: "只要文字（可加標誌）", 3: "商品圖 1 張", 4: "圖 1–8 張", 5: "只要文字", 6: "主圖＋小圖 1–3",
    7: "只要文字（可放圖）", 8: "只要數字", 9: "圖或影片 1 個", 10: "綠幕影片", 11: "只要文字", 12: "只要數字（可加頭像）",
    13: "數值（可加商品）", 14: "長圖或風景圖", 15: "文字（可加標誌）", 16: "只要文字", 17: "只要文字", 18: "物件圖 1–3",
    19: "文字（可加圖）", 20: "主體圖 1 張", 21: "只要文字", 22: "只要文字", 23: "圖 2 張", 24: "文字（可加簽名圖）",
    25: "圖或影片 1 個", 26: "橫長圖 1 張", 27: "步驟文字（可加圖）", 28: "只要數字", 29: "只要文字", 30: "物件圖 1 張",
    31: "只要文字", 32: "綠幕／去背主角", 33: "文字（可放圖）", 34: "只要數字", 35: "文字（可加縮圖）", 36: "文字（可放圖）",
    37: "文字（可放片段圖）", 38: "文字（可放片段圖）", 39: "只要文字", 40: "只要文字", 41: "只要文字",
    42: "綠幕／去背主角", 43: "綠幕／去背主角", 44: "前後兩段畫面", 45: "前後兩段畫面",
    **{no: "口播影片或照片" for no in range(46, 58)},
    58: "人物照或影片", 59: "照片或影片 1 個", 60: "照片 1 張", 61: "前後兩段畫面", 62: "前後兩段畫面", 63: "照片 1 張",
    64: "照片 2 張以上", 65: "照片 1 張", 66: "人物影片或照片", 67: "前後兩段畫面", 68: "照片越多越好", 69: "照片 2 張以上",
    70: "照片或影片 1 個", 71: "照片 2 張以上", 72: "照片 2 張以上", 73: "照片 2 張以上", 74: "主畫面＋小圖 1–4",
    75: "風景照 1–2 張", 76: "照片 4–5 張", 77: "前後兩段畫面", 78: "照片越多越好", 79: "照片或影片 1 個",
    80: "照片 2 張以上", 81: "照片 2 張以上", 82: "同角度照片 2 張", 83: "只要文字（可加主角）",
}

# 預覽畫面取在第幾成時間（預設 0.8）
POSTER = {1: 0.9, 5: 0.95, 7: 0.25, 8: 0.15, 10: 0.7, 32: 0.9, 36: 0.3, 38: 0.55, 41: 0.75, 43: 0.5, 44: 0.4, 45: 0.37,
          52: 0.55, 55: 0.6, 57: 0.95, 61: 0.3, 62: 0.35, 63: 0.45, 64: 0.33, 65: 0.6, 67: 0.4, 68: 0.55, 72: 0.93,
          74: 0.62, 75: 0.93, 76: 0.9, 77: 0.27, 78: 0.4, 80: 0.4, 81: 0.55, 82: 0.28}


def category_of(no):
    for key, name, color, nums in CATEGORIES:
        if no in nums:
            return key, name, color
    return "Z", "其他", "#CCCCCC"


def single(no, inputs, force=False):
    """一張圖卡：編號、名稱、預覽、需要什麼。"""
    path = os.path.join(SINGLE, f"{no:02d}.jpg")
    if os.path.exists(path) and not force:
        return path
    spec = core.EFFECTS[no]
    color = category_of(no)[2]
    frame = spec["fn"](core.Ctx(spec, inputs.get(no, []), {}, spec["dur"]))
    shot = frame(spec["dur"] * POSTER.get(no, 0.8)).resize((432, 768), core.LANCZOS)
    card = core.new(460, 920, "#17191C")
    badge = core.box(96, 66, 14, color)
    core.put(badge, core.text(f"{no:02d}", 40, "#101214", "num", 700), 48, 33)
    core.put(card, badge, 14, 47, anchor="lm")
    core.put(card, core.text(spec["name"], 42, wght=900, max_w=320), 126, 47, anchor="lm")
    core.put(card, core.rounded(shot, 20), 230, 94, anchor="mt")
    core.put(card, core.text(MATERIAL.get(no, spec["need"]), 30, "#E6E9EC", wght=600, max_w=290), 16, 892, anchor="lm")
    core.put(card, core.text(f"{spec['dur']:g} 秒", 28, color, wght=800), 444, 892, anchor="rm")
    os.makedirs(SINGLE, exist_ok=True)
    card.convert("RGB").save(path, quality=90)
    return path


def sheet(title, color, paths, cols, cell_w, target):
    ch = int(cell_w * 920 / 460)
    gap = 18
    rows = (len(paths) + cols - 1) // cols
    top = 110
    page = core.new(cols * cell_w + (cols + 1) * gap, top + rows * (ch + gap), "#070809")
    bar = core.box(14, 62, 7, color)
    core.put(page, bar, gap, 55, anchor="lm")
    core.put(page, core.text(title, 50, wght=900), gap + 30, 55, anchor="lm")
    core.put(page, core.text("回覆編號就能做", 30, "#9AA2AA", wght=600), page.width - gap, 55, anchor="rm")
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGBA").resize((cell_w, ch), core.LANCZOS)
        core.put(page, core.rounded(im, 22), gap + (i % cols) * (cell_w + gap), top + (i // cols) * (ch + gap), anchor="lt")
    page.convert("RGB").save(target, quality=90)
    print(target)


def webpage(numbers):
    data = []
    for no in numbers:
        spec = core.EFFECTS[no]
        key, cat, color = category_of(no)
        video = f"../示範/{no:02d}_{spec['name']}.mp4"
        has = os.path.exists(os.path.join(HERE, "示範", f"{no:02d}_{spec['name']}.mp4"))
        data.append(dict(no=no, name=spec["name"], cat=cat, color=color, img=f"單張/{no:02d}.jpg",
                         video=video if has else "", fields="、".join(spec["params"])))
    cats = "".join(f'<button data-c="{html.escape(n)}">{k} {html.escape(n)}</button>' for k, n, _, _ in CATEGORIES)
    page = """<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>特效圖卡</title>
<style>body{margin:0;background:#0b0c0e;color:#eee;font-family:"Noto Sans TC","Microsoft JhengHei",sans-serif}
header{position:sticky;top:0;background:#0b0c0ef2;padding:14px 20px;z-index:2}
button{background:#1d2024;color:#eee;border:1px solid #3a3f45;border-radius:20px;padding:8px 16px;margin:4px;font-size:15px;cursor:pointer}
button.on{background:#56e08e;color:#08130c;border-color:#56e08e}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:16px;padding:20px}
figure{margin:0;position:relative;cursor:pointer}img{width:100%;display:block;border-radius:12px}
video{position:absolute;left:3%;top:10.2%;width:94%;border-radius:10px}
figcaption{font-size:13px;color:#9aa2aa;padding:6px 4px}
#picked{position:fixed;bottom:0;left:0;right:0;background:#17191cf5;padding:12px 20px;font-size:17px}</style>
<header><button data-c="" class="on">全部</button>__CATS__</header><main></main>
<div id="picked">滑到圖卡上看動畫，點一下加入挑選。</div>
<script>const D=__DATA__,sel=[],main=document.querySelector('main'),box=document.getElementById('picked');
function draw(c){main.innerHTML='';D.filter(d=>!c||d.cat===c).forEach(d=>{const f=document.createElement('figure');
f.innerHTML='<img src="'+d.img+'" alt="'+d.name+'"><figcaption>可改：'+d.fields+'</figcaption>';
f.onmouseenter=()=>{if(!d.video)return;const v=document.createElement('video');v.src=d.video;v.muted=true;v.loop=true;v.autoplay=true;f.appendChild(v)};
f.onmouseleave=()=>f.querySelector('video')?.remove();
f.onclick=()=>{const k=String(d.no).padStart(2,'0')+' '+d.name,i=sel.indexOf(k);i<0?sel.push(k):sel.splice(i,1);
box.textContent=sel.length?'已挑：'+sel.join('、')+'　（把這行貼給 Claude）':'滑到圖卡上看動畫，點一下加入挑選。'};main.appendChild(f)})}
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{document.querySelectorAll('button').forEach(x=>x.classList.remove('on'));b.classList.add('on');draw(b.dataset.c)});draw('');</script></html>"""
    path = os.path.join(OUT, "圖卡目錄.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page.replace("__CATS__", cats).replace("__DATA__", json.dumps(data, ensure_ascii=False)))
    print(path)


def main(args):
    inputs = demo.cases()
    numbers = sorted(core.EFFECTS)
    redo = set(numbers) if args == ["all"] else {int(a) for a in args}
    paths = {no: single(no, inputs, no in redo) for no in numbers}
    listed = set()
    for key, name, color, nums in CATEGORIES:
        listed.update(nums)
        for page in range(0, len(nums), 8):
            part = nums[page:page + 8]
            suffix = f"_{page // 8 + 1}" if len(nums) > 8 else ""
            sheet(f"{key}　{name}", color, [paths[n] for n in part], min(4, max(3, len(part))), 360,
                  os.path.join(OUT, f"{key}_{name}{suffix}.jpg"))
    missing = [n for n in numbers if n not in listed]
    if missing:
        sheet("Z　其他", "#CCCCCC", [paths[n] for n in missing], 4, 360, os.path.join(OUT, "Z_其他.jpg"))
    ordered = [n for c in CATEGORIES for n in c[3]] + missing
    sheet("全部特效", "#56E08E", [paths[n] for n in ordered], 9, 220, os.path.join(OUT, "00_全部.jpg"))
    webpage(ordered)


if __name__ == "__main__":
    main(sys.argv[1:])
