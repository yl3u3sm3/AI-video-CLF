"""簡轉繁（Windows 內建逐字對照，會有少數一對多錯字，需人工校對）。"""
import ctypes

_map = ctypes.windll.kernel32.LCMapStringEx


def to_trad(text: str) -> str:
    if not text:
        return text
    flag = 0x04000000  # LCMAP_TRADITIONAL_CHINESE
    size = _map("zh-TW", flag, text, len(text), None, 0, None, None, 0)
    buf = ctypes.create_unicode_buffer(size)
    _map("zh-TW", flag, text, len(text), buf, size, None, None, 0)
    return buf[:size]
