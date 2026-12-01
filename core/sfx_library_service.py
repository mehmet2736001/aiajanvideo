"""
NEXUS — Sinematik Ses & SFX Kütüphanesi Servisi (Faz 3 · Görev #23)
===================================================================
1. E:\\Skills\\ses kütüphanesi\\seskütüphanesi\\sfx-library (1.953 adet CC0-1.0,
   telifsiz, 34 kategorili ses efekti kütüphanesi) kataloğunu disk kopyalamadan okur.
2. Varsayılan olarak %100 melodisiz ve enstrümansız (`ses_tipi in {"gurultu", "tonal"}`)
   1.864 ses arasından sahnenin mekânına, duygusuna ve 5-perdeli storyboard arkına göre
   (zemin + geçiş whoosh + doruk sub-bass/vuruş + âyet/dua mührü) seçim yapar.
3. Kilitli #0069 (10kalp) anlatıcı sesine ASLA dokunmadan; konuşma anında otomatik
   müzik/zemin kısması (ducking) ve kritik âyet/doruk cümleleri öncesinde 0.40 sn
   dramatik sessizlik çukuru içeren tek parça `cinema_sfx_bed.wav` üretebilir.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from core.utils import fold_tr_lower

DEFAULT_SFX_LIBRARY_DIR = Path(
    os.environ.get("NEXUS_SFX_SOURCE_DIR", r"E:\Skills\ses kütüphanesi\seskütüphanesi\sfx-library")
)
PROJECT_SFX_MANIFEST = Path(__file__).resolve().parent.parent / "katalog" / "veri" / "sfx_kutuphanesi" / "manifest.json"
ALLOWED_NON_MELODIC_TYPES = frozenset({"gurultu", "tonal"})


def _safe_finite_float(val: Any, default: float) -> float:
    """NaN/Inf/tip hatalarına karşı güvenli sonlu float dönüştürücüsü."""
    if val is None or isinstance(val, bool):
        return float(default)
    try:
        parsed = float(val)
    except (TypeError, ValueError):
        return float(default)
    return parsed if math.isfinite(parsed) else float(default)


def _is_path_within(candidate_path: Path, allowed_root: Path) -> bool:
    """Sembolik bağ veya `..` traversal ile kök dizin dışına taşmayı engeller."""
    try:
        cand_res = candidate_path.resolve()
        root_res = allowed_root.resolve()
        return cand_res.is_relative_to(root_res)
    except (OSError, ValueError):
        return False


def get_sfx_library_root() -> Path:
    env_p = os.environ.get("NEXUS_SFX_LIBRARY_DIR", "").strip()
    if env_p and "\x00" not in env_p:
        return Path(env_p)
    if PROJECT_SFX_MANIFEST.is_file():
        return PROJECT_SFX_MANIFEST.parent
    return DEFAULT_SFX_LIBRARY_DIR


def is_sfx_library_available() -> bool:
    if PROJECT_SFX_MANIFEST.is_file() and not os.environ.get("NEXUS_SFX_LIBRARY_DIR", "").strip():
        return True
    root = get_sfx_library_root()
    return (root / "references" / "catalog.json").is_file() or (root / "manifest.json").is_file()


@lru_cache(maxsize=2)
def _load_catalog_index(root_str: str) -> Dict[str, Dict[str, Any]]:
    root_p = Path(root_str)
    manifest_p = root_p / "manifest.json"
    if manifest_p.is_file():
        try:
            data = json.loads(manifest_p.read_text(encoding="utf-8"))
            rows = data.get("items") or [] if isinstance(data, dict) else []
            return {str(r["id"]): r for r in rows if isinstance(r, dict) and r.get("id")}
        except (OSError, ValueError, TypeError):
            return {}
    cat_path = root_p / "references" / "catalog.json"
    if not cat_path.is_file():
        return {}
    try:
        rows = json.loads(cat_path.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            return {}
        return {str(r["id"]): r for r in rows if isinstance(r, dict) and r.get("id")}
    except (OSError, ValueError, TypeError):
        return {}


def load_sfx_catalog() -> Dict[str, Dict[str, Any]]:
    """Kütüphanedeki tüm ses kayıtlarını ID -> kayıt sözlüğü olarak döndürür."""
    root = get_sfx_library_root()
    if not ((root / "manifest.json").is_file() or (root / "references" / "catalog.json").is_file()):
        return {}
    return _load_catalog_index(str(root))


def resolve_sfx_entry(sfx_id: str, non_melodic_only: bool = True) -> Optional[Dict[str, Any]]:
    """Verilen SFX ID'sinin metaverisini ve path-traversal korumalı tam dosya yolunu döndürür."""
    if not isinstance(sfx_id, str) or not sfx_id.strip() or "\x00" in sfx_id:
        return None
    cat = load_sfx_catalog()
    rec = cat.get(sfx_id)
    if not rec:
        return None
    if non_melodic_only:
        if rec.get("ses_tipi") not in ALLOWED_NON_MELODIC_TYPES:
            return None
        melodisiz_flag = rec.get("melodisiz_uygun")
        if melodisiz_flag is not None and int(melodisiz_flag) != 1:
            return None

    proj_rel = str(rec.get("proje_dosya_yolu") or "").strip()
    if "\x00" in proj_rel:
        return None
    if proj_rel:
        allowed_root = Path(__file__).resolve().parent.parent
        rel_p = Path(proj_rel)
        if rel_p.is_absolute():
            return None
        abs_path = allowed_root / rel_p
    else:
        rel_dosya = str(rec.get("dosya") or "").strip()
        if not rel_dosya or "\x00" in rel_dosya:
            return None
        allowed_root = get_sfx_library_root()
        rel_p = Path(rel_dosya)
        if rel_p.is_absolute():
            return None
        abs_path = allowed_root / rel_p

    if not _is_path_within(abs_path, allowed_root) or not abs_path.is_file():
        return None
    out = dict(rec)
    out["abs_path"] = str(abs_path)
    return out


# Küratörlü, tamamı melodisiz (`gurultu` / `tonal`) İslâmî sinema ses havuzları
_AMBIENT_BEDS = {
    "siyer_desert": ("SFX-UZ-ZNR-02", "SFX-IS-CLD-02", "SFX-UZ-ZHZ-02"),
    "mercy_dawn": ("SFX-UZ-ZHZ-02", "SFX-IS-CNN-01", "SFX-UZ-ZNR-01"),
    "contemplation": ("SFX-UZ-ZHZ-01", "SFX-IS-FYZ-01", "SFX-IS-GSS-02"),
    "awe_cosmos": ("SFX-UZ-ZNR-02", "SFX-IS-GSS-02", "SFX-UZ-ZHZ-02"),
}

_SCENE_CUE_POOLS: Dict[str, Tuple[str, ...]] = {
    "HOOK_OPENING": ("SFX-IS-BSM-02", "SFX-BS-ONR-01", "SFX-IS-KRT-02"),
    "SACRED_QUOTE": ("SFX-IS-BEM-02", "SFX-IS-CEM-02", "SFX-NU-SHM-02", "SFX-TN-BWL-03"),
    "CLIMAX_SUBBASS": ("SFX-IS-CLL-02", "SFX-IS-HSH-02", "SFX-IS-ZLZ-02", "SFX-IS-KYM-01"),
    "TRANSITION_WHOOSH": ("SFX-NU-SFT-02", "SFX-TR-WHO-05", "SFX-NU-LRS-03", "SFX-IS-SYF-02"),
    "CALLIGRAPHY_HAT": ("SFX-NU-PEN-03", "SFX-IS-KLM-02", "SFX-IS-GLN-02"),
    "FINALE_SEAL": ("SFX-IS-AMN-03", "SFX-IS-AMN-01", "SFX-IS-MSH-02"),
}


def _pick_first_available(candidates: Sequence[str], used: set[str], non_melodic_only: bool = True) -> Optional[Dict[str, Any]]:
    for cid in candidates:
        if cid in used:
            continue
        rec = resolve_sfx_entry(cid, non_melodic_only=non_melodic_only)
        if rec:
            return rec
    for cid in candidates:
        rec = resolve_sfx_entry(cid, non_melodic_only=non_melodic_only)
        if rec:
            return rec
    return None


def build_cinematic_audio_plan(
    specs: Sequence[Dict[str, Any]],
    title: str = "",
    narration_style_id: str = "",
    non_melodic_only: bool = True,
) -> Dict[str, Any]:
    """
    Her sahne için 1.953 seslik kütüphaneden (varsa) melodisiz uzun zemin + geçiş whoosh +
    doruk sub-bass + âyet/final mührü ses planını ve 0.40 sn dramatik sessizlik pencerelerini üretir.
    """
    low_title = fold_tr_lower(title)
    if narration_style_id == "siyer_destani" or any(k in low_title for k in ("571", "mekke", "medine", "siyer", "kutlu", "hicret")):
        bed_key = "siyer_desert"
    elif any(k in low_title for k in ("rahmet", "cennet", "şafak", "dua")):
        bed_key = "mercy_dawn"
    elif any(k in low_title for k in ("kozmos", "kâinat", "yıldız", "mizan")):
        bed_key = "awe_cosmos"
    else:
        bed_key = "contemplation"

    used_ids: set[str] = set()
    bed_rec = _pick_first_available(_AMBIENT_BEDS[bed_key], used_ids, non_melodic_only=non_melodic_only)
    if bed_rec:
        used_ids.add(bed_rec["id"])

    cues: List[Dict[str, Any]] = []
    silence_windows: List[Dict[str, float]] = []

    for i, sp in enumerate(specs or []):
        start_s = max(0.0, _safe_finite_float(sp.get("startSec"), i * 4.0))
        act_id = str(sp.get("actId") or "")
        role = str(sp.get("editorRole") or "DEEP_CONTEMPLATION")
        bg_id = str(sp.get("backgroundId") or "")
        is_quote = bool(sp.get("isQuote"))
        pause_before = bool(sp.get("dramaticPauseBefore"))
        default_pause = 0.40 if pause_before else 0.0
        pause_dur = max(0.0, min(5.0, _safe_finite_float(sp.get("pauseDurationSec"), default_pause)))

        if pause_before and start_s > 0.2 and pause_dur > 0.05:
            win_start = round(max(0.0, start_s - pause_dur), 3)
            win_end = round(start_s, 3)
            if win_end > win_start:
                silence_windows.append({
                    "sceneIndex": i,
                    "startSec": win_start,
                    "endSec": win_end,
                    "durationSec": round(win_end - win_start, 3),
                })

        # Sahne rolüne ve mekânına göre en uygun melodisiz SFX cue seçimi
        if i == 0 or role == "HOOK_OPENING":
            pool = _SCENE_CUE_POOLS["HOOK_OPENING"]
            cue_kind = "opening_hook"
            target_db = -14.0
        elif is_quote or role == "SACRED_QUOTE":
            pool = _SCENE_CUE_POOLS["SACRED_QUOTE"]
            cue_kind = "sacred_quote"
            target_db = -15.5
        elif "kisra" in bg_id or act_id == "ACT_4_CLIMAX_AWE" or role == "QUESTION_TENSION":
            pool = _SCENE_CUE_POOLS["CLIMAX_SUBBASS"]
            cue_kind = "climax_subbass"
            target_db = -13.5
        elif "scriptorium" in bg_id or "mushaf" in bg_id or "calligraphy" in bg_id:
            pool = _SCENE_CUE_POOLS["CALLIGRAPHY_HAT"]
            cue_kind = "calligraphy_hat"
            target_db = -16.0
        elif act_id == "ACT_5_SEAL_SERENITY" or role == "FINALE_SEAL":
            pool = _SCENE_CUE_POOLS["FINALE_SEAL"]
            cue_kind = "finale_seal"
            target_db = -14.5
        else:
            pool = _SCENE_CUE_POOLS["TRANSITION_WHOOSH"]
            cue_kind = "transition_whoosh"
            target_db = -17.0

        rec = _pick_first_available(pool, used_ids, non_melodic_only=non_melodic_only)
        if rec:
            used_ids.add(rec["id"])
            cues.append({
                "sceneIndex": i,
                "timeSec": round(start_s, 3),
                "cueKind": cue_kind,
                "sfxId": rec["id"],
                "title": rec.get("baslik", ""),
                "sesTipi": rec.get("ses_tipi", ""),
                "absPath": rec["abs_path"],
                "durationSec": float(rec.get("sure_sn", 2.0)),
                "targetDb": target_db,
            })

    return {
        "libraryAvailable": is_sfx_library_available(),
        "nonMelodicOnly": non_melodic_only,
        "ambientBed": (
            {
                "sfxId": bed_rec["id"],
                "title": bed_rec.get("baslik", ""),
                "sesTipi": bed_rec.get("ses_tipi", ""),
                "absPath": bed_rec["abs_path"],
                "durationSec": float(bed_rec.get("sure_sn", 30.0)),
                "targetDb": -21.0,
            }
            if bed_rec
            else None
        ),
        "cues": cues,
        "silenceWindows": silence_windows,
    }


def _decode_mono_f32(path: str, sr: int = 44100, timeout_sec: float = 20.0) -> Optional[Any]:
    """MP3/FLAC/WAV ses dosyasını ffmpeg ile zaman aşımı korumalı tek kanallı float32 dizisine çözer."""
    import numpy as np

    if not isinstance(path, str) or not path.strip() or "\x00" in path or not os.path.isfile(path):
        return None
    safe_sr = max(8000, int(sr))
    try:
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(safe_sr), "pipe:1"],
            capture_output=True,
            check=True,
            timeout=max(1.0, float(timeout_sec)),
        )
        arr = np.frombuffer(proc.stdout, dtype=np.float32)
        if arr.size == 0:
            return None
        return np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    except Exception:
        return None


def render_cinema_sfx_bed_wav(
    audio_plan: Dict[str, Any],
    words: Sequence[Dict[str, Any]],
    total_duration_sec: float,
    output_wav_path: str,
    sr: int = 44100,
) -> Optional[str]:
    """
    1.953 seslik kütüphaneden seçilen uzun zemin + sahne geçiş/doruk/âyet efektlerini:
      - Konuşma anında otomatik müzik/zemin ducking (-8.5 dB),
      - Kritik âyet/doruk öncesinde 0.40 sn dramatik sessizlik (-26 dB nefes çukuru),
      - Nazik stereo genişletme ve -1.5 dBFS yumuşak tepe sınırlamasıyla
    tek bir `cinema_sfx_bed.wav` kanalına miksler. Kilitli #0069 ses dosyasına DOKUNMAZ.
    """
    import wave
    import numpy as np

    if not isinstance(output_wav_path, str) or not output_wav_path.strip() or "\x00" in output_wav_path:
        raise ValueError("Geçerli WAV çıktı yolu zorunludur.")
    if not isinstance(audio_plan, dict) or not audio_plan.get("libraryAvailable"):
        return None
    bed_info = audio_plan.get("ambientBed")
    cues = audio_plan.get("cues") or []
    if not bed_info and not cues:
        return None

    safe_sr = max(8000, int(sr))
    safe_dur = max(1.0, _safe_finite_float(total_duration_sec, 1.0))
    n_samples = max(safe_sr, int(round(safe_dur * safe_sr)))
    bed_track = np.zeros(n_samples, dtype=np.float32)
    cue_track = np.zeros(n_samples, dtype=np.float32)

    # 1. Uzun döngüsel atmosfer zemini
    if isinstance(bed_info, dict) and bed_info.get("absPath") and os.path.isfile(str(bed_info["absPath"])):
        bed_raw = _decode_mono_f32(str(bed_info["absPath"]), sr=safe_sr)
        if bed_raw is not None and bed_raw.size > 0:
            peak = float(np.max(np.abs(bed_raw))) or 1.0
            target_db = _safe_finite_float(bed_info.get("targetDb"), -21.0)
            gain = (10.0 ** (target_db / 20.0)) / peak
            bed_norm = bed_raw * gain
            pos = 0
            while pos < n_samples:
                take = min(bed_norm.size, n_samples - pos)
                bed_track[pos : pos + take] += bed_norm[:take]
                pos += take

    # 2. Konuşma anında akıcı ducking zarfı + 0.40 sn dramatik sessizlik çukurları
    env = np.full(n_samples, 0.92, dtype=np.float32)
    phrase_spans: List[List[float]] = []
    for w in words or []:
        ws_raw = _safe_finite_float(w.get("s") if isinstance(w, dict) else None, -1.0)
        we_raw = _safe_finite_float(w.get("e") if isinstance(w, dict) else None, -1.0)
        if ws_raw < 0.0 and we_raw < 0.0:
            continue
        ws = max(0.0, ws_raw)
        we = max(0.0, we_raw)
        if we <= ws:
            continue
        if phrase_spans and ws - phrase_spans[-1][1] < 0.55:
            phrase_spans[-1][1] = max(phrase_spans[-1][1], we)
        else:
            phrase_spans.append([ws, we])
    for ps, pe in phrase_spans:
        a = max(0, min(n_samples, int((ps - 0.18) * safe_sr)))
        b = max(0, min(n_samples, int((pe + 0.22) * safe_sr)))
        if b > a:
            env[a:b] = 0.36  # Konuşma sırasında -8.8 dB ducking

    for sw in audio_plan.get("silenceWindows") or []:
        if not isinstance(sw, dict):
            continue
        sw_s = _safe_finite_float(sw.get("startSec"), -1.0)
        sw_e = _safe_finite_float(sw.get("endSec"), -1.0)
        if sw_s < 0.0 or sw_e <= sw_s:
            continue
        a = max(0, min(n_samples, int(sw_s * safe_sr)))
        b = max(a, min(n_samples, int(sw_e * safe_sr)))
        if b > a:
            env[a:b] = 0.05  # Kritik cümle öncesi 0.40 sn dramatik nefes sessizliği

    # Yumuşak hareketli ortalama (pop/klik olmadan 160 ms geçiş)
    win = max(1, int(0.16 * safe_sr))
    kernel = np.ones(win, dtype=np.float32) / float(win)
    env_smooth = np.convolve(env, kernel, mode="same").astype(np.float32)
    bed_track *= env_smooth

    # 3. Sahne geçişi whoosh, doruk sub-bass ve kutsal âyet/final efektleri
    for cue in cues:
        if not isinstance(cue, dict):
            continue
        ap = cue.get("absPath")
        if not ap or not os.path.isfile(str(ap)):
            continue
        raw = _decode_mono_f32(str(ap), sr=safe_sr)
        if raw is None or raw.size == 0:
            continue
        # En fazla 4.2 sn ile sınırla ki sahneler birbirine çamurlaşmasın
        max_len = min(raw.size, int(4.2 * safe_sr))
        seg = raw[:max_len].copy()
        fade_out = min(seg.size, int(0.35 * safe_sr))
        if fade_out > 1:
            seg[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)
        peak = float(np.max(np.abs(seg))) or 1.0
        target_db = _safe_finite_float(cue.get("targetDb"), -15.5)
        gain = (10.0 ** (target_db / 20.0)) / peak
        seg *= gain
        cue_t = max(0.0, _safe_finite_float(cue.get("timeSec"), 0.0))
        start_idx = max(0, min(n_samples - 1, int(cue_t * safe_sr)))
        take = min(seg.size, n_samples - start_idx)
        cue_track[start_idx : start_idx + take] += seg[:take]

    mix = np.nan_to_num(bed_track + cue_track, nan=0.0, posinf=0.0, neginf=0.0)
    # Giriş (0.6s) ve kapanış (1.1s) yumuşak fade (kısa kliplerde çakışmayı önle)
    fi = min(n_samples // 3, int(0.6 * safe_sr))
    fo = min(n_samples // 3, int(1.1 * safe_sr))
    if fi > 1:
        mix[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    if fo > 1:
        mix[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    # -1.5 dBFS yumuşak limiter
    peak_mix = float(np.max(np.abs(mix)))
    ceiling = 10.0 ** (-1.5 / 20.0)
    if peak_mix > ceiling and peak_mix > 0:
        mix *= ceiling / peak_mix

    # Hafif sinematik stereo genişlik (Haas 9 ms mikro gecikme)
    delay_samples = max(1, int(0.009 * safe_sr))
    left = mix
    right = (
        np.concatenate([np.zeros(delay_samples, dtype=np.float32), mix[:-delay_samples]])
        if delay_samples < n_samples
        else mix.copy()
    )
    stereo = np.stack([left, right], axis=1)
    pcm16 = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    out_p = Path(output_wav_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_p), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(safe_sr)
        wf.writeframes(pcm16.tobytes())
    return str(out_p)
