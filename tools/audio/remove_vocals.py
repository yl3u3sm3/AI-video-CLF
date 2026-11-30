# -*- coding: utf-8 -*-
r"""把歌曲分成伴奏與人聲（Hybrid Demucs，torchaudio 官方模型，本機 CPU 運算）。
用法：python -I remove_vocals.py <歌曲> <輸出資料夾>
輸出 <歌名>_伴奏_去人聲.wav、<歌名>_人聲.wav。需要裝好 torch、torchaudio 的 Python。"""
import os, sys, time, ctypes, subprocess
import numpy as np
import torch
import torchaudio

sys.stdout.reconfigure(encoding='utf-8')
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
MODEL = os.environ.get('DEMUCS_MODEL', 'hdemucs_high_trained.pt')  # torchaudio 官方 Hybrid Demucs 權重
SR = 44100
torch.set_num_threads(4)

song, outdir = sys.argv[1], sys.argv[2]
name = os.path.splitext(os.path.basename(song))[0]
os.makedirs(outdir, exist_ok=True)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', song, '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                     capture_output=True, check=True).stdout
mix = torch.from_numpy(np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy())

model = torchaudio.models.hdemucs_high(sources=['drums', 'bass', 'other', 'vocals'])
model.load_state_dict(torch.load(MODEL, map_location='cpu', weights_only=True))
model.eval()

ref = mix.mean(0)
mean, std = ref.mean(), ref.std()
x = (mix - mean) / std
seg, ov = int(10 * SR), int(1 * SR)
n = x.shape[1]
acc = torch.zeros(4, 2, n)
weight = torch.zeros(n)
t0 = time.time()
for start in range(0, n, seg - ov):
    chunk = x[:, start:start + seg]
    length = chunk.shape[1]
    pad = torch.nn.functional.pad(chunk, (0, seg - length))
    with torch.no_grad():
        y = model(pad[None])[0][..., :length]
    w = torch.ones(length)
    k = min(ov, length)
    ramp = torch.linspace(0, 1, k + 2)[1:-1]
    if start > 0:
        w[:k] *= ramp
    if start + length < n:
        w[-k:] *= ramp.flip(0)
    acc[..., start:start + length] += y * w
    weight[start:start + length] += w
    print(f'{min(start + seg, n) / SR:6.1f} / {n / SR:.1f} 秒  已用 {time.time() - t0:.0f}s', flush=True)
    if start + length >= n:
        break
stems = acc / weight.clamp(min=1e-6) * std + mean
for label, wav in (('伴奏_去人聲', stems[:3].sum(0)), ('人聲', stems[3])):
    out = os.path.join(outdir, f'{name}_{label}.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', out],
                   input=wav.T.contiguous().numpy().astype(np.float32).tobytes(), check=True)
    print('wrote', out)
