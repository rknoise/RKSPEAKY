"""Hangösszefűzés, csendvágás, exportálás (WAV/MP3/FLAC), hangerő-normalizálás, SRT felirat."""
import math
import textwrap

import numpy as np
import soundfile as sf


def read_mono(path):
    data, sr = sf.read(path, dtype="float32", always_2d=True)
    return data.mean(axis=1), sr


def trim_silence(x, sr, thr=0.004, keep_ms=70):
    if x.size == 0:
        return x
    idx = np.where(np.abs(x) > thr)[0]
    if idx.size == 0:
        return x[: int(sr * 0.1)]
    keep = int(sr * keep_ms / 1000)
    a, b = max(0, idx[0] - keep), min(x.size, idx[-1] + keep)
    return x[a:b]


def resample(x, sr_from, sr_to):
    if sr_from == sr_to:
        return x
    from scipy.signal import resample_poly
    g = math.gcd(int(sr_from), int(sr_to))
    return resample_poly(x, sr_to // g, sr_from // g).astype(np.float32)


def fade(x, sr, ms=8):
    n = min(int(sr * ms / 1000), x.size // 2)
    if n > 0:
        r = np.linspace(0, 1, n, dtype=np.float32)
        x = x.copy()
        x[:n] *= r
        x[-n:] *= r[::-1]
    return x


def normalize(x, sr, mode):
    if x.size == 0 or mode in (None, "", "off"):
        return x
    if mode == "lufs":
        try:
            import pyloudnorm as pyln
            meter = pyln.Meter(sr)
            loud = meter.integrated_loudness(x)
            if math.isfinite(loud):
                x = x * (10 ** ((-16.0 - loud) / 20))
        except Exception:
            mode = "peak"
    peak = float(np.max(np.abs(x)))
    ceiling = 10 ** (-1.0 / 20)
    if mode == "peak" and peak > 0:
        x = x * (ceiling / peak)
    elif peak > ceiling:  # lufs után védelem a csúcsok ellen
        x = x * (ceiling / peak)
    return x.astype(np.float32)


def export_audio(x, sr, path, fmt="wav", target_sr=0, norm="off"):
    if target_sr and target_sr != sr:
        x = resample(x, sr, target_sr)
        sr = target_sr
    x = normalize(x, sr, norm)
    fmt = fmt.lower()
    if fmt == "wav":
        sf.write(path, x, sr, subtype="PCM_24", format="WAV")
    elif fmt == "flac":
        sf.write(path, x, sr, subtype="PCM_24", format="FLAC")
    elif fmt == "mp3":
        sf.write(path, x, sr, format="MP3")
    else:
        raise ValueError(f"ismeretlen formátum: {fmt}")


def _ts(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(timings, path):
    lines = []
    for i, t in enumerate(timings, 1):
        txt = "\n".join(textwrap.wrap(t["text"], 42)[:4])
        lines.append(f"{i}\n{_ts(t['start'])} --> {_ts(t['end'])}\n{txt}\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
