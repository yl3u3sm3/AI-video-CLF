"""人物去背：用 u2net_human_seg 模型，CPU 執行。環境變數 MATTE_MODEL 指到模型檔。"""
import functools
import os

import numpy as np
from PIL import Image
from scipy import ndimage

MODEL = os.environ.get("MATTE_MODEL", "u2net_human_seg.onnx")


@functools.lru_cache(1)
def session():
    try:
        import onnxruntime as ort
    except ImportError:
        raise SystemExit("去背需要 onnxruntime，請先安裝 onnxruntime。")
    if not os.path.isfile(MODEL):
        raise SystemExit(f"找不到去背模型：{MODEL}")
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = max(1, (os.cpu_count() or 8) // 2)  # 留一半核心，避免電腦卡住
    return ort.InferenceSession(MODEL, opt, providers=["CPUExecutionProvider"])


def _guided(guide, p, radius=6, eps=6e-4):
    """導向濾波：讓遮罩邊緣貼著原圖的邊緣（髮絲、肩膀）。"""
    box = lambda a: ndimage.uniform_filter(a, radius * 2 + 1)
    mg, mp = box(guide), box(p)
    a = (box(guide * p) - mg * mp) / (box(guide * guide) - mg * mg + eps)
    b = mp - a * mg
    return box(a) * guide + box(b)


def matte(im):
    """回傳和 im 同大小的 L 遮罩（255＝人物）。"""
    s = session()
    x = np.asarray(im.convert("RGB").resize((320, 320), Image.Resampling.LANCZOS), np.float32)
    x /= max(float(x.max()), 1.0)
    x = (x - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    y = (y - y.min()) / max(float(y.max() - y.min()), 1e-6)

    half = (im.width // 2, im.height // 2)
    coarse = np.asarray(Image.fromarray((y * 255).astype(np.uint8)).resize(half, Image.Resampling.BICUBIC),
                        np.float32) / 255
    guide = np.asarray(im.convert("L").resize(half, Image.Resampling.BILINEAR), np.float32) / 255
    fine = _guided(guide, coarse)
    fine = np.clip((fine - 0.5) * 1.7 + 0.5, 0, 1)
    return Image.fromarray((fine * 255).astype(np.uint8)).resize(im.size, Image.Resampling.BILINEAR)
