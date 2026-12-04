"""
NEXUS — Kare-Hassas Prosedürel & Organik CC0 Akustik Sinema Ses Motoru (`precision_sfx_synth.py`)
==================================================================================================
Anayasa Kilidi `NO_MELODIC_DEFAULT` (%100 melodisiz & enstrümansız) uyumludur.
Müzik veya melodi üretmez; yerel CC0 organik foley varlıklarını (`public/sfx/`)
ve kare-hassas prosedürel akustik fiziği harmanlayarak pürüzsüz, tiz-hışırtısız,
IMAX derinliğinde stereo sinema sesi üretir:
  1. Organik İpek Hava Süpürmesi (gecis_whoosh / nur_whoosh + zamanla süpürülen filtre)
  2. 12 ms Elmas-Cam Telemetri Tıkları (sol/sağ stereo yayılımlı mikro kristal tıklar)
  3. Göğüste Hissedilen Sub-Bass + Bronz Yankı Şok Dalgası (sub_bass_hit + sıcak armonik)
  4. Kadife Karanlık Huşu Nefesi (< 260 Hz yumuşak uzay boşluğu — beyaz gürültü hışırtısı SIFIR!)

Çıktı 48 kHz 16-bit stereo WAV olup FFmpeg 2-geçişli doğrusal mastering ile
Reels yayın standardına (-14.2 LUFS, True Peak <= -1.0 dBTP) kilitlenir.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import wave
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

SAMPLE_RATE = 48000
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PUBLIC_SFX_DIR = os.path.join(BASE_DIR, "public", "sfx")


def _add_stereo(
    out_l: np.ndarray,
    out_r: np.ndarray,
    sig_l: np.ndarray,
    sig_r: np.ndarray,
    start_sec: float,
    gain: float = 1.0,
) -> None:
    if gain <= 0.0 or len(sig_l) == 0:
        return
    idx = int(round(start_sec * SAMPLE_RATE))
    if idx >= len(out_l):
        return
    src_start = 0
    if idx < 0:
        src_start = -idx
        idx = 0
    avail = min(len(sig_l) - src_start, len(out_l) - idx)
    if avail <= 0:
        return
    out_l[idx : idx + avail] += sig_l[src_start : src_start + avail] * gain
    out_r[idx : idx + avail] += sig_r[src_start : src_start + avail] * gain


def _bandpass_fft(x: np.ndarray, low_hz: float, high_hz: float) -> np.ndarray:
    n = len(x)
    if n < 4:
        return x.copy()
    freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)
    spec = np.fft.rfft(x)
    lo = max(18.0, low_hz)
    hi = max(lo + 30.0, high_hz)
    hp = 1.0 / np.sqrt(1.0 + (lo / np.maximum(freqs, 1e-3)) ** 4)
    lp = 1.0 / np.sqrt(1.0 + (freqs / hi) ** 4)
    return np.fft.irfft(spec * hp * lp, n=n)


def _pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """1/f pembe gürültü — sert beyaz gürültü hışırtısı olmadan ipeksi doğal hava dokusu."""
    white = rng.standard_normal(n)
    freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)
    spec = np.fft.rfft(white)
    scale = 1.0 / np.maximum(freqs, 25.0) ** 0.65
    scale[0] = 0.0
    pink = np.fft.irfft(spec * scale, n=n)
    rms = float(np.sqrt(np.mean(pink**2)) + 1e-9)
    return pink / rms


@lru_cache(maxsize=16)
def _load_organic_sfx_stereo(filename: str) -> Optional[Tuple[np.ndarray, np.ndarray]]:
    """`public/sfx/<filename>` organik CC0 sesini 48 kHz stereo float64 olarak yükler."""
    path = os.path.join(PUBLIC_SFX_DIR, filename)
    if not os.path.isfile(path):
        return None
    try:
        with wave.open(path, "rb") as wf:
            ch = wf.getnchannels()
            sr = wf.getframerate()
            sw = wf.getsampwidth()
            frames = wf.readframes(wf.getnframes())
        if sw != 2 or not frames:
            return None
        raw = np.frombuffer(frames, dtype=np.int16).astype(np.float64) / 32768.0
        if ch >= 2:
            left = raw[0::ch]
            right = raw[1::ch]
        else:
            left = raw
            right = raw.copy()
        if sr != SAMPLE_RATE and len(left) > 8:
            new_len = max(8, int(round(len(left) * (SAMPLE_RATE / float(sr)))))
            old_x = np.linspace(0.0, 1.0, len(left))
            new_x = np.linspace(0.0, 1.0, new_len)
            left = np.interp(new_x, old_x, left)
            right = np.interp(new_x, old_x, right)
        peak = float(max(np.max(np.abs(left)), np.max(np.abs(right)), 1e-9))
        return left / peak, right / peak
    except Exception:
        return None


def _fit_organic_clip(
    clip: Tuple[np.ndarray, np.ndarray],
    target_duration_sec: float,
    low_hz: float = 60.0,
    high_hz: float = 2800.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Organik CC0 klibi hedef süreye pürüzsüz uyarlar ve yumuşak zarfla şekillendirir."""
    cl, cr = clip
    n = max(64, int(round(target_duration_sec * SAMPLE_RATE)))
    old_x = np.linspace(0.0, 1.0, len(cl))
    new_x = np.linspace(0.0, 1.0, n)
    l_res = _bandpass_fft(np.interp(new_x, old_x, cl), low_hz, high_hz)
    r_res = _bandpass_fft(np.interp(new_x, old_x, cr), low_hz, high_hz)
    p = np.linspace(0.0, 1.0, n, endpoint=False)
    env = np.minimum(1.0, p / 0.12) * np.minimum(1.0, (1.0 - p) / 0.18)
    return l_res * env, r_res * env


def synth_particle_shimmer_wind(
    duration_sec: float,
    rng: np.random.Generator,
    rising: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Parçacık toplanması/dağılması için hışırtısız ipek rüzgâr:
    Organik `nur_whoosh.wav` + 1/f sıcak pembe hava bandı + hafif kristal ışıltı.
    """
    n = max(64, int(round(duration_sec * SAMPLE_RATE)))
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    p = t / max(1e-6, duration_sec)

    env = (np.sin(np.pi * (p**0.84)) ** 1.45) if rising else (np.sin(np.pi * (p**0.72)) ** 1.35)

    # Sıcak pembe nefes (120-950 Hz: asla beyaz-gürültü statik hissi vermez)
    air_l = _bandpass_fft(_pink_noise(n, rng), 110.0, 920.0) * 0.24 * env
    air_r = _bandpass_fft(_pink_noise(n, rng), 110.0, 920.0) * 0.24 * env
    # Çok ince kristal toz ışıltısı
    shim_env = ((p**1.4) if rising else ((1.0 - p) ** 0.9)) * np.sin(np.pi * p)
    shim_l = _bandpass_fft(_pink_noise(n, rng), 3600.0, 7600.0) * 0.08 * shim_env
    shim_r = _bandpass_fft(_pink_noise(n, rng), 3600.0, 7600.0) * 0.08 * shim_env
    # Derin yumuşak basınç dalgası (62 -> 74 Hz)
    sub = np.sin(2.0 * np.pi * (62.0 + (12.0 * p if rising else -10.0 * p)) * t) * 0.14 * env

    sig_l = air_l + shim_l + sub
    sig_r = air_r + shim_r + sub

    org = _load_organic_sfx_stereo("nur_whoosh.wav") or _load_organic_sfx_stereo("gecis_whoosh.wav")
    if org is not None:
        ol, or_ = _fit_organic_clip(org, duration_sec, low_hz=90.0, high_hz=1850.0)
        sig_l += ol * 0.38
        sig_r += or_ * 0.38

    return sig_l, sig_r


def synth_scanner_whoosh(
    duration_sec: float,
    rng: np.random.Generator,
    pan: float = 0.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Gerçek CC0 `gecis_whoosh.wav` destekli ipeksi lazer başlangıç süpürmesi."""
    n = max(64, int(round(duration_sec * SAMPLE_RATE)))
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    p = t / max(1e-6, duration_sec)
    env = np.sin(np.pi * (p**0.80)) ** 1.65

    org = _load_organic_sfx_stereo("gecis_whoosh.wav") or _load_organic_sfx_stereo("nur_whoosh.wav")
    if org is not None:
        ol, or_ = _fit_organic_clip(org, duration_sec, low_hz=110.0, high_hz=2100.0)
        base_l = ol * 0.56
        base_r = or_ * 0.56
    else:
        base_l = _bandpass_fft(_pink_noise(n, rng), 130.0, 1250.0) * 0.34 * env
        base_r = _bandpass_fft(_pink_noise(n, rng), 130.0, 1250.0) * 0.34 * env

    body = np.sin(2.0 * np.pi * (112.0 * (1.0 - 0.28 * p)) * t) * 0.14 * env
    l_gain = math.cos((pan + 1.0) * math.pi * 0.25)
    r_gain = math.sin((pan + 1.0) * math.pi * 0.25)
    return (base_l + body) * l_gain, (base_r + body) * r_gain


def synth_telemetry_click(
    freq_hz: float,
    pan: float,
    rng: np.random.Generator,
    bright: float = 1.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    14 ms ultra-keskin elmas/cam mikro telemetri tıkı!
    Orta frekanslı 'bloop' sinüs sesi YOK; İsviçre saat mekanizması +
    kristal cam parıltısı hissi veren tüy kadar zarif akustik tık.
    """
    dur = 0.018
    n = int(round(dur * SAMPLE_RATE))
    t = np.linspace(0.0, dur, n, endpoint=False)

    # 0.5 ms keskin doğal darbe + 12 ms hızlı kristal sönüm
    attack = np.minimum(1.0, t / 0.0005)
    decay = np.exp(-t * 285.0)
    env = attack * decay

    # Yüksek kristal cam dokunuşu (2.6 kHz - 6.8 kHz) — hiç bloop yok!
    hi_f = max(2400.0, min(6400.0, freq_hz * 2.15))
    glass = (
        0.48 * np.sin(2.0 * np.pi * hi_f * t)
        + 0.34 * bright * np.sin(2.0 * np.pi * (hi_f * 1.58) * t) * np.exp(-t * 360.0)
    )
    crisp_tap = _bandpass_fft(rng.standard_normal(n), 2200.0, 7800.0) * np.exp(-t * 520.0) * 0.38
    mono = (glass + crisp_tap) * env

    p_clamped = max(-0.82, min(0.82, pan))
    l_gain = math.cos((p_clamped + 1.0) * math.pi * 0.25)
    r_gain = math.sin((p_clamped + 1.0) * math.pi * 0.25)
    return mono * l_gain, mono * r_gain


def synth_shockwave_impact(
    duration_sec: float = 2.65,
    base_freq_hz: float = 52.0,
    shimmer_hz: float = 392.0,
    rng: Optional[np.random.Generator] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Eşitlik (`115=115`, `332=332`, `25=25`, `12`) ve Rub el Hizb kilitlenme anı için:
    Organik `sub_bass_hit.wav` + derin temiz sub-bass düşüşü + geniş stereo bronz/cam yankı.
    """
    rng = rng or np.random.default_rng(77)
    n = max(128, int(round(duration_sec * SAMPLE_RATE)))
    t = np.linspace(0.0, duration_sec, n, endpoint=False)

    # 1. Derin sub-bass darbesi (86 Hz -> base_freq_hz -> 34 Hz)
    freq_sweep = base_freq_hz * 0.66 + (base_freq_hz * 1.08) * np.exp(-t * 13.5)
    phase_sub = 2.0 * np.pi * np.cumsum(freq_sweep) / SAMPLE_RATE
    sub_env = np.minimum(1.0, t / 0.005) * np.exp(-t * 1.72)
    sub = np.sin(phase_sub) * sub_env * 0.86

    # 2. Yumuşak sıcak göğüs vuruşu
    punch = np.sin(2.0 * np.pi * 114.0 * t) * np.minimum(1.0, t / 0.003) * np.exp(-t * 28.0) * 0.28
    low_air = _bandpass_fft(_pink_noise(n, rng), 55.0, 420.0) * np.exp(-t * 14.0) * 0.18

    # 3. Geniş stereo bronz/kristal inharmonik yankı (melodi yok!)
    bell_env = np.minimum(1.0, t / 0.014) * np.exp(-t * 1.32)
    bell_l = (
        0.15 * np.sin(2.0 * np.pi * shimmer_hz * t)
        + 0.065 * np.sin(2.0 * np.pi * (shimmer_hz * 2.756) * t + 0.4) * np.exp(-t * 2.3)
        + 0.03 * np.sin(2.0 * np.pi * (shimmer_hz * 5.404) * t + 1.1) * np.exp(-t * 3.8)
    ) * bell_env
    bell_r = (
        0.15 * np.sin(2.0 * np.pi * (shimmer_hz + 1.5) * t + 0.25)
        + 0.065 * np.sin(2.0 * np.pi * (shimmer_hz * 2.756 - 2.0) * t + 0.9) * np.exp(-t * 2.3)
        + 0.03 * np.sin(2.0 * np.pi * (shimmer_hz * 5.404 + 2.5) * t + 0.3) * np.exp(-t * 3.8)
    ) * bell_env

    l_ch = sub + punch + low_air + bell_l
    r_ch = sub + punch + low_air + bell_r

    # Organik sub_bass_hit + nur_cinlama harmanı (varsa)
    org_sub = _load_organic_sfx_stereo("sub_bass_hit.wav")
    if org_sub is not None:
        sl, sr = _fit_organic_clip(org_sub, min(duration_sec, 1.8), low_hz=30.0, high_hz=550.0)
        m = min(len(l_ch), len(sl))
        l_ch[:m] += sl[:m] * 0.30
        r_ch[:m] += sr[:m] * 0.30

    l_ch = np.tanh(l_ch * 1.04) * 0.92
    r_ch = np.tanh(r_ch * 1.04) * 0.92
    return l_ch, r_ch


def synth_sacred_air_swell(
    duration_sec: float,
    rng: np.random.Generator,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Âyet kanıtları açıldığında hışırtısız, kadife karanlık uzay/oda nefesi:
    Yalnızca < 280 Hz sıcak alt derinlik + fısıltı düzeyinde (60 Hz) huzurlu temel.
    """
    n = max(64, int(round(duration_sec * SAMPLE_RATE)))
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    p = t / max(1e-6, duration_sec)
    env = np.sin(np.pi * (p**0.85)) ** 1.35

    air_l = _bandpass_fft(_pink_noise(n, rng), 55.0, 260.0)
    air_r = _bandpass_fft(_pink_noise(n, rng), 55.0, 260.0)
    breath = np.sin(2.0 * np.pi * 60.0 * t) * 0.09
    return (air_l * 0.14 + breath) * env, (air_r * 0.14 + breath) * env


def _write_wav_stereo_16bit(path: str, left: np.ndarray, right: np.ndarray) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    peak = float(max(np.max(np.abs(left)), np.max(np.abs(right)), 1e-9))
    if peak > 0.96:
        scale = 0.96 / peak
        left = left * scale
        right = right * scale
    interleaved = np.empty(len(left) * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(np.round(left * 32767.0), -32768, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(np.round(right * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(interleaved.tobytes())


def _master_loudness_2pass(raw_wav: str, out_wav: str, target_lufs: float = -14.2) -> Dict[str, Any]:
    """FFmpeg 2-geçişli doğrusal EBU R128 mastering (-14.2 LUFS, TP <= -1.2 dBTP)."""
    report: Dict[str, Any] = {"target_lufs": target_lufs, "mastered": False}
    try:
        p1 = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-y", "-i", raw_wav,
                "-af", f"loudnorm=I={target_lufs}:TP=-1.2:LRA=8:print_format=json",
                "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.DOTALL)
        if not m:
            raise RuntimeError("loudnorm pass-1 JSON bulunamadı")
        stats = json.loads(m.group(0))
        af = (
            f"loudnorm=I={target_lufs}:TP=-1.2:LRA=8:linear=true"
            f":measured_I={stats['input_i']}"
            f":measured_TP={stats['input_tp']}"
            f":measured_LRA={stats['input_lra']}"
            f":measured_thresh={stats['input_thresh']}"
            f":offset={stats['target_offset']}"
        )
        p2 = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-y", "-i", raw_wav,
                "-af", af,
                "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le",
                out_wav,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        if p2.returncode == 0 and os.path.isfile(out_wav):
            report["mastered"] = True
            report["input_i"] = float(stats["input_i"])
            report["input_tp"] = float(stats["input_tp"])
            chk = subprocess.run(
                ["ffmpeg", "-hide_banner", "-i", out_wav, "-af", "ebur128=peak=true", "-f", "null", "-"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
            )
            mi = re.search(r"Integrated loudness:\s*I:\s*([-\d.]+)\s*LUFS", chk.stderr)
            mt = re.search(r"True peak:\s*Peak:\s*([-\d.]+)\s*dBFS", chk.stderr)
            if mi:
                report["output_lufs"] = float(mi.group(1))
            if mt:
                report["output_true_peak_dbtp"] = float(mt.group(1))
            return report
    except Exception as exc:
        report["fallback_reason"] = str(exc)

    if raw_wav != out_wav:
        shutil.copy2(raw_wav, out_wav)
    return report


def synthesize_data_art_soundtrack(
    blueprint: Dict[str, Any],
    output_wav_path: str,
    target_lufs: float = -14.2,
    seed: int = 202601,
) -> Dict[str, Any]:
    """
    `QuranDataArtProps` zaman çizelgesindeki her görsel olay için kare-hassas
    melodisiz sinematik stereo foley ses dosyasını sentezler ve masterlar.
    """
    tl = blueprint.get("timeline") or {}
    total_sec = float(tl.get("totalDurationSec", 52.5))
    total_samples = max(SAMPLE_RATE, int(round(total_sec * SAMPLE_RATE)))

    out_l = np.zeros(total_samples, dtype=np.float64)
    out_r = np.zeros(total_samples, dtype=np.float64)
    rng = np.random.default_rng(seed)
    events_log: List[Dict[str, Any]] = []

    # 1. Açılış: Parçacıkların 6.236 âyet matrisine toplanması
    c_start = float(tl.get("coalesceStart", 0.0))
    c_end = float(tl.get("coalesceEnd", 3.0))
    wl, wr = synth_particle_shimmer_wind(max(1.2, c_end - c_start + 0.35), rng, rising=True)
    _add_stereo(out_l, out_r, wl, wr, c_start, gain=0.52)
    events_log.append({"type": "coalesce_wind", "t": c_start})

    # Matris kalibrasyonu: Fâtiha 1..7 sıralı elmas tıkları + %20 kehribar kutu mührü + 8. nokta Bakara 2:1!
    cal_start = float(tl.get("calibrationStart", 3.0))
    cal_end = float(tl.get("calibrationEnd", 9.0))
    cal_sub = tl.get("calibration") if isinstance(tl.get("calibration"), dict) else None
    swl, swr = synth_scanner_whoosh(1.05, rng, pan=0.10)
    _add_stereo(out_l, out_r, swl, swr, cal_start - 0.12, gain=0.38)

    if cal_sub:
        f_s = float(cal_sub.get("fatihaClickStartSec", cal_start + 0.45))
        f_e = float(cal_sub.get("fatihaClickEndSec", f_s + 1.4))
        f_box = float(cal_sub.get("fatihaBoxLockSec", f_e + 0.08))
        b8_t = float(cal_sub.get("bakaraDot8Sec", f_box + 0.9))
        b_poly = float(cal_sub.get("bakaraPolygonSec", b8_t + 0.45))
        all_sw = float(cal_sub.get("allSurahsSweepStartSec", b_poly + 0.9))

        # Fâtiha 1 → 7: her âyet için 1 kesin elmas-cam stereo tıkı (sağdan sola kayan stereo pan!)
        f_dur = max(0.28, f_e - f_s)
        for k in range(7):
            tk = f_s + (k / 7.0) * f_dur
            pan_k = 0.56 - k * 0.09  # Sağ üst köşeden sola doğru zarif stereo hareket
            cl, cr = synth_telemetry_click(1720.0 + k * 90.0, pan=pan_k, rng=rng, bright=1.25)
            _add_stereo(out_l, out_r, cl, cr, tk, gain=0.34)

        # Fâtiha %20 kehribar çerçeve mührü
        seal_l, seal_r = synth_shockwave_impact(1.1, base_freq_hz=58.0, shimmer_hz=440.0, rng=rng)
        _add_stereo(out_l, out_r, seal_l, seal_r, f_box, gain=0.46)

        # 8. nokta (Bakara 2:1) safir açılış tıkı + 286 âyet poligon nefesi
        b_cl, b_cr = synth_telemetry_click(2180.0, pan=-0.12, rng=rng, bright=1.35)
        _add_stereo(out_l, out_r, b_cl, b_cr, b8_t, gain=0.42)
        b_wl, b_wr = synth_scanner_whoosh(0.85, rng, pan=-0.15)
        _add_stereo(out_l, out_r, b_wl, b_wr, b_poly, gain=0.36)

        # 114 sûre domino dalgası nefesi
        w114_l, w114_r = synth_particle_shimmer_wind(max(0.7, cal_end - all_sw), rng, rising=True)
        _add_stereo(out_l, out_r, w114_l, w114_r, all_sw, gain=0.28)
        events_log.append({"type": "calibration_fatiha_bakara", "t": f_s})
    else:
        fl, fr = synth_telemetry_click(1950.0, pan=0.45, rng=rng, bright=1.3)
        _add_stereo(out_l, out_r, fl, fr, cal_start + 0.55, gain=0.42)
        for k in range(14):
            tk = cal_start + 1.05 + (k / 14.0) * max(1.0, (cal_end - cal_start - 1.45))
            pan_k = -0.52 + 1.04 * ((k * 37) % 13) / 12.0
            freq_k = 1450.0 + ((k * 173) % 820)
            tl_s, tr_s = synth_telemetry_click(freq_k, pan=pan_k, rng=rng, bright=0.9)
            _add_stereo(out_l, out_r, tl_s, tr_s, tk, gain=0.19)
        events_log.append({"type": "calibration_twinkle", "t": cal_start})

    # 2. Simetri Çiftleri (115=115, 332=332, 25=25) — Sıralı Sol -> Sağ Stereo Telemetri Tıkları!
    pair_resonances = [
        (52.0, 392.0),  # Dünya = Âhiret
        (49.0, 440.0),  # De ki = Dediler
        (46.0, 352.0),  # Îsâ = Âdem
    ]
    for p_idx, pair in enumerate(tl.get("pairs") or []):
        p_start = float(pair["startSec"])
        scan_s = float(pair["scanStartSec"])
        scan_e = float(pair["scanEndSec"])
        l_start = float(pair.get("leftScanStartSec", scan_s))
        l_end = float(pair.get("leftScanEndSec", scan_s + (scan_e - scan_s) * 0.46))
        r_start = float(pair.get("rightScanStartSec", scan_s + (scan_e - scan_s) * 0.50))
        r_end = float(pair.get("rightScanEndSec", scan_e))
        impact_t = float(pair["impactSec"])
        scan_dur = max(0.8, scan_e - scan_s)

        # Organik lazer giriş süpürmesi
        whl, whr = synth_scanner_whoosh(0.85, rng, pan=-0.18)
        _add_stereo(out_l, out_r, whl, whr, p_start + 0.04, gain=0.44)
        # İkinci kelimeye (Sağ tarama) geçişte yumuşak stereo nefes
        whl2, whr2 = synth_scanner_whoosh(0.68, rng, pan=0.22)
        _add_stereo(out_l, out_r, whl2, whr2, max(l_end, r_start - 0.14), gain=0.32)
        # Tarama boyunca ipeksi düşük seviyeli hava akışı
        sl, sr = synth_particle_shimmer_wind(scan_dur, rng, rising=True)
        _add_stereo(out_l, out_r, sl, sr, scan_s, gain=0.16)

        # Sıralı gerçek âyet geçişlerine kilitli 14 ms kristal cam telemetri tıkları!
        left_indices = list(pair.get("left", {}).get("verseIndices") or [])
        right_indices = list(pair.get("right", {}).get("verseIndices") or [])
        max_ticks_side = 28
        for side_pan, base_f, indices, w_start, w_end in (
            (-0.46, 1520.0, left_indices, l_start, l_end),
            (0.46, 1880.0, right_indices, r_start, r_end),
        ):
            if not indices:
                continue
            w_dur = max(0.4, w_end - w_start)
            n_ticks = min(len(indices), max_ticks_side)
            for s_i in range(n_ticks):
                u = s_i / max(1.0, float(n_ticks - 1))
                t_fire = w_start + u * (w_dur * 0.94)
                freq = base_f + (u * 460.0) + ((s_i % 5) * 58.0)
                cl, cr = synth_telemetry_click(freq, pan=side_pan, rng=rng, bright=1.05)
                _add_stereo(out_l, out_r, cl, cr, t_fire, gain=0.21)

        # Tam eşitlik şok dalgası (Sub-Bass + Bronz Rezonans)
        sub_f, shim_f = pair_resonances[p_idx % len(pair_resonances)]
        pre_l, pre_r = synth_scanner_whoosh(0.42, rng, pan=0.0)
        _add_stereo(out_l, out_r, pre_l, pre_r, impact_t - 0.34, gain=0.34)
        imp_l, imp_r = synth_shockwave_impact(2.65, base_freq_hz=sub_f, shimmer_hz=shim_f, rng=rng)
        _add_stereo(out_l, out_r, imp_l, imp_r, impact_t, gain=0.98)
        events_log.append({"type": "pair_impact", "id": pair.get("id"), "t": impact_t})

        # Âyet delili (Âl-i İmrân 3:59) — huzurlu kadife nefes
        proof = pair.get("proofAyah")
        if isinstance(proof, dict) and proof.get("revealSec") is not None:
            rev_t = float(proof["revealSec"])
            end_t = float(pair["endSec"])
            al, ar = synth_sacred_air_swell(max(1.8, end_t - rev_t), rng)
            _add_stereo(out_l, out_r, al, ar, rev_t - 0.12, gain=0.40)

    # 3. 12 Yıldızlı Yörünge Saat Çemberi (Şehr = 12 -> Tevbe 9:36)
    orb = tl.get("orbital") or {}
    if orb:
        o_start = float(orb["startSec"])
        o_scan_s = float(orb["scanStartSec"])
        o_scan_e = float(orb["scanEndSec"])
        o_lock = float(orb["orbitLockSec"])
        o_end = float(orb["endSec"])

        whl, whr = synth_scanner_whoosh(0.88, rng, pan=0.0)
        _add_stereo(out_l, out_r, whl, whr, o_start + 0.05, gain=0.44)

        orb_indices = list(orb.get("verseIndices") or range(12))
        for k, v_idx in enumerate(orb_indices[:12]):
            row_norm = min(1.0, max(0.0, float(v_idx) / 6236.0))
            t_k = o_scan_s + row_norm * max(0.8, o_scan_e - o_scan_s)
            angle = (k / 12.0) * 2.0 * math.pi
            pan_k = math.sin(angle) * 0.55
            cl, cr = synth_telemetry_click(1480.0 + k * 95.0, pan=pan_k, rng=rng, bright=1.2)
            _add_stereo(out_l, out_r, cl, cr, t_k, gain=0.28)

        rl, rr = synth_particle_shimmer_wind(max(0.8, o_lock - o_scan_e + 0.18), rng, rising=True)
        _add_stereo(out_l, out_r, rl, rr, o_scan_e - 0.1, gain=0.34)

        imp_l, imp_r = synth_shockwave_impact(2.60, base_freq_hz=50.0, shimmer_hz=468.0, rng=rng)
        _add_stereo(out_l, out_r, imp_l, imp_r, o_lock, gain=0.96)
        events_log.append({"type": "orbital_lock", "t": o_lock})

        rev_o = float(orb.get("proofRevealSec", o_lock + 0.7))
        al, ar = synth_sacred_air_swell(max(1.8, o_end - rev_o), rng)
        _add_stereo(out_l, out_r, al, ar, rev_o - 0.1, gain=0.38)

    # 4. Doruk: Tüm 6.236 Nokta Aydınlanması + Nisâ 4:82 + Rub el Hizb Kapanışı
    climax = tl.get("climax") or {}
    if climax:
        sw_s = float(climax["sweepStartSec"])
        sw_e = float(climax["sweepEndSec"])
        dis_s = float(climax["dissolveStartSec"])
        cl_end = float(climax["endSec"])

        wl2, wr2 = synth_particle_shimmer_wind(max(1.6, sw_e - sw_s + 0.5), rng, rising=True)
        _add_stereo(out_l, out_r, wl2, wr2, sw_s, gain=0.52)
        al, ar = synth_sacred_air_swell(max(3.0, dis_s - sw_e + 0.8), rng)
        _add_stereo(out_l, out_r, al, ar, sw_e - 0.4, gain=0.42)
        dl, dr = synth_particle_shimmer_wind(max(1.4, cl_end - dis_s + 0.5), rng, rising=False)
        _add_stereo(out_l, out_r, dl, dr, dis_s, gain=0.48)

    outro = tl.get("outro") or {}
    if outro:
        lock_t = float(outro.get("lockSec", 49.55))
        imp_l, imp_r = synth_shockwave_impact(2.85, base_freq_hz=44.0, shimmer_hz=528.0, rng=rng)
        _add_stereo(out_l, out_r, imp_l, imp_r, lock_t, gain=0.94)
        events_log.append({"type": "outro_seal", "t": lock_t})

    # Son 0.65 sn pürüzsüz sessizliğe iniş
    fade_n = min(int(0.65 * SAMPLE_RATE), total_samples // 4)
    if fade_n > 0:
        fade_curve = np.linspace(1.0, 0.0, fade_n) ** 1.6
        out_l[-fade_n:] *= fade_curve
        out_r[-fade_n:] *= fade_curve

    with tempfile.TemporaryDirectory() as tmp_dir:
        raw_wav = os.path.join(tmp_dir, "raw_precision.wav")
        _write_wav_stereo_16bit(raw_wav, out_l, out_r)
        master_report = _master_loudness_2pass(raw_wav, output_wav_path, target_lufs=target_lufs)

    return {
        "output_wav": output_wav_path,
        "duration_sec": total_sec,
        "sample_rate": SAMPLE_RATE,
        "channels": 2,
        "non_melodic_compliant": True,
        "events_count": len(events_log),
        "events": events_log,
        "mastering": master_report,
    }


def _load_wav_mono_48k(path: str) -> np.ndarray:
    """Herhangi bir PCM 16-bit WAV dosyasını 48 kHz mono float64 dizisine çevirir."""
    with wave.open(path, "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        sw = wf.getsampwidth()
        frames = wf.readframes(wf.getnframes())
    if sw != 2 or not frames:
        raise ValueError(f"Desteklenmeyen veya boş WAV: {path}")
    raw = np.frombuffer(frames, dtype=np.int16).astype(np.float64) / 32768.0
    mono = raw.reshape(-1, ch).mean(axis=1) if ch > 1 else raw
    if sr != SAMPLE_RATE and len(mono) > 8:
        new_len = max(8, int(round(len(mono) * (SAMPLE_RATE / float(sr)))))
        old_x = np.linspace(0.0, 1.0, len(mono))
        new_x = np.linspace(0.0, 1.0, new_len)
        mono = np.interp(new_x, old_x, mono)
    return mono


def _compute_speech_duck_envelope(
    voice_mono: np.ndarray,
    *,
    duck_gain: float = 0.28,
    idle_gain: float = 0.78,
    threshold_rms: float = 0.018,
) -> np.ndarray:
    """
    Konuşma varken akustik SFX'i yumuşakça (-9.5 dB civarı) geri çeken,
    sessiz nefes/şok dalgası aralarında sinematik düzeye açan pürüzsüz sidechain zarfı.
    """
    n = len(voice_mono)
    win = max(64, int(0.040 * SAMPLE_RATE))  # 40 ms RMS penceresi
    sq = voice_mono**2
    csum = np.cumsum(np.insert(sq, 0, 0.0))
    # Kaydırılmış ortalama karekök (hızlı O(N))
    rms = np.zeros(n, dtype=np.float64)
    half = win // 2
    idx = np.arange(n)
    lo = np.maximum(0, idx - half)
    hi = np.minimum(n, idx + half)
    rms = np.sqrt(np.maximum(0.0, (csum[hi] - csum[lo]) / np.maximum(1, hi - lo)))

    # Yumuşak sigmoid geçişli konuşma aktivitesi (0 -> sessiz, 1 -> konuşuyor)
    activity = np.clip((rms - threshold_rms * 0.6) / max(1e-5, threshold_rms * 1.4), 0.0, 1.0)
    # 180 ms geniş yumuşatma çekirdeği -> tıklamasız kadife ducking
    smooth_win = max(64, int(0.180 * SAMPLE_RATE))
    c2 = np.cumsum(np.insert(activity, 0, 0.0))
    lo2 = np.maximum(0, idx - smooth_win // 2)
    hi2 = np.minimum(n, idx + smooth_win // 2)
    smooth_act = (c2[hi2] - c2[lo2]) / np.maximum(1, hi2 - lo2)

    return idle_gain - (idle_gain - duck_gain) * np.clip(smooth_act, 0.0, 1.0)


def mix_narrated_hybrid_soundtrack(
    blueprint: Dict[str, Any],
    voice_wav_path: str,
    output_wav_path: str,
    *,
    lead_in_sec: float = 0.35,
    target_lufs: float = -14.0,
    seed: int = 202601,
) -> Dict[str, Any]:
    """
    Kilitli `#0069 10kalp` anlatıcı sesini kare-hassas prosedürel akustik sinema
    ses tasarımıyla konuşma-duyarlı sidechain ducking kullanarak harmanlar ve
    2-geçişli doğrusal EBU R128 mastering ile -14.0 LUFS yayın standardına kilitler.
    """
    tl = blueprint.get("timeline") or {}
    total_sec = float(tl.get("totalDurationSec", 54.5))
    total_samples = max(SAMPLE_RATE, int(round(total_sec * SAMPLE_RATE)))

    with tempfile.TemporaryDirectory() as tmp_dir:
        sfx_only_wav = os.path.join(tmp_dir, "sfx_only.wav")
        sfx_rep = synthesize_data_art_soundtrack(
            blueprint,
            sfx_only_wav,
            target_lufs=-16.5,
            seed=seed,
        )
        # Sentezlenen stereo SFX'i yükle
        with wave.open(sfx_only_wav, "rb") as wf:
            sfx_raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        sfx_l = sfx_raw[0::2]
        sfx_r = sfx_raw[1::2]
        if len(sfx_l) < total_samples:
            sfx_l = np.pad(sfx_l, (0, total_samples - len(sfx_l)))
            sfx_r = np.pad(sfx_r, (0, total_samples - len(sfx_r)))
        else:
            sfx_l = sfx_l[:total_samples]
            sfx_r = sfx_r[:total_samples]

        # Anlatıcı sesini 48 kHz mono yükle ve lead_in_sec konumuna yerleştir
        v_mono = _load_wav_mono_48k(voice_wav_path)
        voice_buf = np.zeros(total_samples, dtype=np.float64)
        start_idx = max(0, int(round(lead_in_sec * SAMPLE_RATE)))
        avail = min(len(v_mono), total_samples - start_idx)
        if avail > 0:
            # 12 ms giriş/çıkış mikro sönümü -> sıfır klik
            seg = v_mono[:avail].copy()
            f_in = min(int(0.012 * SAMPLE_RATE), len(seg) // 4)
            if f_in > 0:
                seg[:f_in] *= np.linspace(0.0, 1.0, f_in)
                seg[-f_in:] *= np.linspace(1.0, 0.0, f_in)
            voice_buf[start_idx : start_idx + avail] = seg

        # Konuşma anında -9.5 dB yumuşak sidechain ducking -> ses tertemiz önde!
        duck_env = _compute_speech_duck_envelope(voice_buf, duck_gain=0.28, idle_gain=0.80)

        # Anlatıcı sesi referans seviyesi (0.92), SFX ise sidechain zarfıyla harmanlanır
        mix_l = voice_buf * 0.94 + sfx_l * duck_env
        mix_r = voice_buf * 0.94 + sfx_r * duck_env

        # Son 0.55 sn yumuşak bitiş
        fade_n = min(int(0.55 * SAMPLE_RATE), total_samples // 4)
        if fade_n > 0:
            fc = np.linspace(1.0, 0.0, fade_n) ** 1.5
            mix_l[-fade_n:] *= fc
            mix_r[-fade_n:] *= fc

        raw_mix = os.path.join(tmp_dir, "hybrid_raw.wav")
        _write_wav_stereo_16bit(raw_mix, mix_l, mix_r)
        master_rep = _master_loudness_2pass(raw_mix, output_wav_path, target_lufs=target_lufs)

    return {
        "output_wav": output_wav_path,
        "duration_sec": total_sec,
        "sample_rate": SAMPLE_RATE,
        "channels": 2,
        "audio_mode": "narrated_hybrid",
        "lead_in_sec": lead_in_sec,
        "non_melodic_compliant": True,
        "sfx_events_count": sfx_rep.get("events_count", 0),
        "mastering": master_rep,
    }


def synth_origami_fold_whoosh(
    duration_sec: float,
    rng: np.random.Generator,
    folding_up: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """Döngü #2 — Origami ayna katlanması ve açılması için pürüzsüz stereo hava katlaması."""
    n = max(64, int(round(duration_sec * SAMPLE_RATE)))
    t = np.linspace(0.0, duration_sec, n, endpoint=False)
    p = t / max(1e-6, duration_sec)
    env = np.sin(np.pi * (p**0.82)) ** 1.45

    air_l = _bandpass_fft(_pink_noise(n, rng), 130.0, 1400.0) * 0.28 * env
    air_r = _bandpass_fft(_pink_noise(n, rng), 130.0, 1400.0) * 0.28 * env
    # Katlanırken yukarı, açılırken aşağı yumuşak hava basıncı
    f0 = 76.0 + (28.0 * p if folding_up else 28.0 * (1.0 - p))
    press = np.sin(2.0 * np.pi * np.cumsum(f0) / SAMPLE_RATE) * 0.16 * env

    org = _load_organic_sfx_stereo("page_turn.wav") or _load_organic_sfx_stereo("gecis_whoosh.wav")
    if org is not None:
        ol, or_ = _fit_organic_clip(org, duration_sec, low_hz=120.0, high_hz=2200.0)
        air_l += ol * 0.34
        air_r += or_ * 0.34
    return air_l + press, air_r + press


def synth_bracket_trace_pulse(
    rng: np.random.Generator,
    freq_hz: float = 520.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Döngü #2 — Mimarî ikiz parantez çizgisi kilitlendiğinde berrak kristal-cam onay titreşimi."""
    dur = 1.35
    n = int(round(dur * SAMPLE_RATE))
    t = np.linspace(0.0, dur, n, endpoint=False)
    env = np.minimum(1.0, t / 0.008) * np.exp(-t * 2.4)
    l_sig = (
        0.22 * np.sin(2.0 * np.pi * freq_hz * t)
        + 0.09 * np.sin(2.0 * np.pi * (freq_hz * 2.756) * t + 0.3) * np.exp(-t * 3.8)
    ) * env
    r_sig = (
        0.22 * np.sin(2.0 * np.pi * (freq_hz + 1.8) * t + 0.2)
        + 0.09 * np.sin(2.0 * np.pi * (freq_hz * 2.756 - 2.2) * t + 0.8) * np.exp(-t * 3.8)
    ) * env
    sub = np.sin(2.0 * np.pi * 62.0 * t) * np.minimum(1.0, t / 0.006) * np.exp(-t * 3.2) * 0.38
    return l_sig + sub, r_sig + sub


def synthesize_ring_mirror_soundtrack(
    blueprint: Dict[str, Any],
    output_wav_path: str,
    target_lufs: float = -16.2,
    seed: int = 202602,
) -> Dict[str, Any]:
    """
    Döngü #2 (`SurahRingMirrorVideo`) için kare-hassas, %100 melodisiz stereo foley:
    9 bölüm çizim tıkları, origami katlanma/açılma, 4 ikiz parantez nabzı,
    `143` tam merkez patlaması, `2:281` parıltısı ve `Rehberim Kur'an` kapanış mührü.
    """
    tl = blueprint.get("timeline") or {}
    total_sec = float(tl.get("totalDurationSec", 72.0))
    total_samples = max(SAMPLE_RATE, int(round(total_sec * SAMPLE_RATE)))

    out_l = np.zeros(total_samples, dtype=np.float64)
    out_r = np.zeros(total_samples, dtype=np.float64)
    rng = np.random.default_rng(seed)
    events_log: List[Dict[str, Any]] = []

    # 1. Açılış 286 nokta akışı
    wl, wr = synth_particle_shimmer_wind(max(1.8, float(tl.get("hookEnd", 4.0))), rng, rising=True)
    _add_stereo(out_l, out_r, wl, wr, 0.0, gain=0.45)

    # 2. 9 Bölümün tek tek aydınlanma kristal tıkları
    s_start = float(tl.get("sectionsStart", 4.2))
    s_end = float(tl.get("sectionsEnd", 10.5))
    for i in range(9):
        ti = s_start + 0.25 + (i / 9.0) * max(1.2, (s_end - s_start - 0.8))
        pan_i = -0.35 + (i / 8.0) * 0.70
        cl, cr = synth_telemetry_click(1450.0 + i * 115.0, pan=pan_i, rng=rng, bright=1.15)
        _add_stereo(out_l, out_r, cl, cr, ti, gain=0.34)
    events_log.append({"type": "nine_sections_reveal", "t": s_start})

    # 3. Origami Ayna Katlanması (Fold Up -> Twin Lock Impact -> Unfold)
    f_start = float(tl.get("foldStart", 10.5))
    f_peak_s = float(tl.get("foldPeakStart", 12.6))
    f_peak_e = float(tl.get("foldPeakEnd", 14.5))
    f_end = float(tl.get("foldEnd", 16.5))

    fl_l, fl_r = synth_origami_fold_whoosh(max(0.7, f_peak_s - f_start), rng, folding_up=True)
    _add_stereo(out_l, out_r, fl_l, fl_r, f_start, gain=0.58)
    imp_l, imp_r = synth_shockwave_impact(2.4, base_freq_hz=50.0, shimmer_hz=416.0, rng=rng)
    _add_stereo(out_l, out_r, imp_l, imp_r, f_peak_s, gain=0.92)
    uf_l, uf_r = synth_origami_fold_whoosh(max(0.7, f_end - f_peak_e), rng, folding_up=False)
    _add_stereo(out_l, out_r, uf_l, uf_r, f_peak_e, gain=0.46)
    events_log.append({"type": "mirror_fold_impact", "t": f_peak_s})

    # 4. 4 İç İçe İkiz Parantez Karşılaştırması (A↔A', B↔B', C↔C', D↔D')
    comp_freqs = [392.0, 440.0, 492.0, 528.0]
    for idx, comp in enumerate(tl.get("comparisons") or []):
        c_s = float(comp["startSec"])
        c_b = float(comp["bridgeSec"])
        c_e = float(comp["endSec"])
        wl_c, wr_c = synth_scanner_whoosh(0.85, rng, pan=-0.22)
        _add_stereo(out_l, out_r, wl_c, wr_c, c_s, gain=0.42)
        pl, pr = synth_bracket_trace_pulse(rng, freq_hz=comp_freqs[idx % len(comp_freqs)])
        _add_stereo(out_l, out_r, pl, pr, c_b, gain=0.72)
        al, ar = synth_sacred_air_swell(max(1.5, c_e - c_s), rng)
        _add_stereo(out_l, out_r, al, ar, c_s, gain=0.34)
        events_log.append({"type": "bracket_pair", "id": comp.get("id"), "t": c_b})

    # 5. Tam Merkez 143 Patlaması (Bakara 2:143)
    ca = tl.get("centerAxis") or {}
    if ca:
        c_fl = float(ca.get("flareSec", 47.0))
        c_end = float(ca.get("endSec", 54.0))
        imp2_l, imp2_r = synth_shockwave_impact(2.7, base_freq_hz=48.0, shimmer_hz=468.0, rng=rng)
        _add_stereo(out_l, out_r, imp2_l, imp2_r, c_fl, gain=0.95)
        al2, ar2 = synth_sacred_air_swell(max(2.0, c_end - c_fl), rng)
        _add_stereo(out_l, out_r, al2, ar2, c_fl, gain=0.42)
        events_log.append({"type": "center_143_flare", "t": c_fl})

    # 6. Nüzûl Köprüsü 2:281 Parıltısı
    rs = tl.get("revelationSpan") or {}
    if rs:
        r_fl = float(rs.get("flareSec", 55.2))
        r_end = float(rs.get("endSec", 60.5))
        pl2, pr2 = synth_bracket_trace_pulse(rng, freq_hz=588.0)
        _add_stereo(out_l, out_r, pl2, pr2, r_fl, gain=0.80)
        al3, ar3 = synth_sacred_air_swell(max(2.0, r_end - float(rs.get("startSec", r_fl))), rng)
        _add_stereo(out_l, out_r, al3, ar3, float(rs.get("startSec", r_fl)), gain=0.38)
        events_log.append({"type": "revelation_281_flare", "t": r_fl})

    # 7. Merkez Doruk Bakara 2:148 + Rehberim Kur'an Logo Kapanışı
    climax = tl.get("climax") or {}
    if climax:
        cl_s = float(climax.get("startSec", 60.5))
        cl_e = float(climax.get("endSec", 67.4))
        al4, ar4 = synth_sacred_air_swell(max(2.5, cl_e - cl_s), rng)
        _add_stereo(out_l, out_r, al4, ar4, cl_s, gain=0.44)

    outro = tl.get("outro") or {}
    if outro:
        o_s = float(outro.get("startSec", 67.0))
        o_lock = float(outro.get("lockSec", 68.15))
        wl_o, wr_o = synth_particle_shimmer_wind(1.6, rng, rising=False)
        _add_stereo(out_l, out_r, wl_o, wr_o, o_s, gain=0.48)
        imp3_l, imp3_r = synth_shockwave_impact(2.9, base_freq_hz=44.0, shimmer_hz=528.0, rng=rng)
        _add_stereo(out_l, out_r, imp3_l, imp3_r, o_lock, gain=0.94)
        events_log.append({"type": "outro_rehberim_seal", "t": o_lock})

    fade_n = min(int(0.65 * SAMPLE_RATE), total_samples // 4)
    if fade_n > 0:
        fc = np.linspace(1.0, 0.0, fade_n) ** 1.6
        out_l[-fade_n:] *= fc
        out_r[-fade_n:] *= fc

    with tempfile.TemporaryDirectory() as tmp_dir:
        raw_wav = os.path.join(tmp_dir, "ring_raw.wav")
        _write_wav_stereo_16bit(raw_wav, out_l, out_r)
        master_rep = _master_loudness_2pass(raw_wav, output_wav_path, target_lufs=target_lufs)

    return {
        "output_wav": output_wav_path,
        "duration_sec": total_sec,
        "sample_rate": SAMPLE_RATE,
        "channels": 2,
        "non_melodic_compliant": True,
        "events_count": len(events_log),
        "events": events_log,
        "mastering": master_rep,
    }


def mix_ring_narrated_hybrid_soundtrack(
    blueprint: Dict[str, Any],
    voice_wav_path: str,
    output_wav_path: str,
    *,
    lead_in_sec: float = 0.35,
    target_lufs: float = -14.0,
    seed: int = 202602,
) -> Dict[str, Any]:
    """Döngü #2 Sûre Halka Mimarisi için #0069 (10kalp) + konuşma-duyarlı hibrit mastering."""
    tl = blueprint.get("timeline") or {}
    total_sec = float(tl.get("totalDurationSec", 72.0))
    total_samples = max(SAMPLE_RATE, int(round(total_sec * SAMPLE_RATE)))

    with tempfile.TemporaryDirectory() as tmp_dir:
        sfx_only_wav = os.path.join(tmp_dir, "ring_sfx_only.wav")
        sfx_rep = synthesize_ring_mirror_soundtrack(
            blueprint, sfx_only_wav, target_lufs=-16.5, seed=seed
        )
        with wave.open(sfx_only_wav, "rb") as wf:
            sfx_raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        sfx_l = sfx_raw[0::2]
        sfx_r = sfx_raw[1::2]
        if len(sfx_l) < total_samples:
            sfx_l = np.pad(sfx_l, (0, total_samples - len(sfx_l)))
            sfx_r = np.pad(sfx_r, (0, total_samples - len(sfx_r)))
        else:
            sfx_l = sfx_l[:total_samples]
            sfx_r = sfx_r[:total_samples]

        v_mono = _load_wav_mono_48k(voice_wav_path)
        voice_buf = np.zeros(total_samples, dtype=np.float64)
        start_idx = max(0, int(round(lead_in_sec * SAMPLE_RATE)))
        avail = min(len(v_mono), total_samples - start_idx)
        if avail > 0:
            seg = v_mono[:avail].copy()
            f_in = min(int(0.012 * SAMPLE_RATE), len(seg) // 4)
            if f_in > 0:
                seg[:f_in] *= np.linspace(0.0, 1.0, f_in)
                seg[-f_in:] *= np.linspace(1.0, 0.0, f_in)
            voice_buf[start_idx : start_idx + avail] = seg

        duck_env = _compute_speech_duck_envelope(voice_buf, duck_gain=0.28, idle_gain=0.82)
        mix_l = voice_buf * 0.94 + sfx_l * duck_env
        mix_r = voice_buf * 0.94 + sfx_r * duck_env

        fade_n = min(int(0.55 * SAMPLE_RATE), total_samples // 4)
        if fade_n > 0:
            fc = np.linspace(1.0, 0.0, fade_n) ** 1.5
            mix_l[-fade_n:] *= fc
            mix_r[-fade_n:] *= fc

        raw_mix = os.path.join(tmp_dir, "ring_hybrid_raw.wav")
        _write_wav_stereo_16bit(raw_mix, mix_l, mix_r)
        master_rep = _master_loudness_2pass(raw_mix, output_wav_path, target_lufs=target_lufs)

    return {
        "output_wav": output_wav_path,
        "duration_sec": total_sec,
        "sample_rate": SAMPLE_RATE,
        "channels": 2,
        "audio_mode": "narrated_hybrid",
        "lead_in_sec": lead_in_sec,
        "non_melodic_compliant": True,
        "sfx_events_count": sfx_rep.get("events_count", 0),
        "mastering": master_rep,
    }
