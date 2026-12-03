"""
NEXUS Sinematik 3-Katmanlı Melodisiz Stereo SFX Mikseri (Görev K-09)
====================================================================
`nexus_katalog.db` ve 1.953 CC0 telifsiz ses kütüphanesinden (`katalog/veri/sfx_kutuphanesi/`):
  1. Varsayılan melodisiz kilidi (`ses_tipi IN {"gurultu", "tonal"}`; `melodik` dışlanır).
  2. Aynı anda en fazla 3 katman miksler (`MAX_3_SFX_LAYERS`):
     - Katman 1 (`zemin`): sahneye uyarlı kesintisiz atmosferik yatak (0.45 sn kosinüs çapraz geçişli)
     - Katman 2 (`gecis`): sahne değişimi / J-cut geçiş nefesi (max 3.8 sn)
     - Katman 3 (`vurgu`): âyet / Siyer / dramatik vurgu aksanı
  3. Konuşma anında otomatik `ducking` (`<= -8.0 dB` düşüm, yumuşak zarflı) uygular.
  4. Kutsal âyet / Perde 4 doruk öncesinde `0.40 sn` dramatik sessizlik nefes çukuru açar.
  5. Kilitli ana anlatıcı `#0069 (10kalp · deneme_77 · VA1-D2D65CDC)` ses dosyasına BAYT DÜZEYİNDE
     asla dokunmaz (yalnızca bağımsız `cinema_sfx_bed.wav` kanalı üretir) ve çıkışı `-0.9 dBFS`
     tavan sınırlayıcı ile masterlar.
"""

from __future__ import annotations

import hashlib
import math
import os
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

from core.auto_cleanup import PROTECTED_AUDIT_SLUGS
from core.katalog_service import VOICE_LOCK_INFO
from core.sfx_library_service import (
    ALLOWED_NON_MELODIC_TYPES,
    _decode_mono_f32,
    _is_path_within,
    _safe_finite_float,
    is_sfx_library_available,
    resolve_sfx_entry,
)

MAX_SIMULTANEOUS_LAYERS = 3
PEAK_CEILING_DBFS = -0.9
SPEECH_DUCK_GAIN = 0.14      # ~ -17.1 dB konuşma altı derin çekilme (anlatıcıyı asla rahatsız etmez)
IDLE_BED_GAIN = 0.72         # Nefes boşluklarında yumuşak, ölçülü atmosfer nefesi
SILENCE_DIP_GAIN = 0.02      # ~ -34 dB kutsal âyet öncesi derin sükûnet çukuru
CUE_SPEECH_DUCK_GAIN = 0.30  # ~ -10.5 dB konuşma esnasında kısa cue kuyruğu bastırma
DEFAULT_PAUSE_SEC = 0.40
MIN_SPEECH_DUCKING_DB = -8.0
SPARSE_BED_FADE_IN_SEC = 0.65
SPARSE_BED_FADE_OUT_SEC = 0.85
GECIS_MAX_DUR_SEC = 1.25
VURGU_MAX_DUR_SEC = 1.65
_PROTECTED_SLUGS_LOWER = frozenset(s.lower() for s in PROTECTED_AUDIT_SLUGS)


def _validate_sfx_output_path(output_wav_path: str, narrator_wav_path: Optional[str] = None) -> str:
    """Çıktı yolunun geçerliliğini doğrular; kilitli #0069 / anlatıcı WAV üzerine yazımı engeller."""
    if not isinstance(output_wav_path, str) or not output_wav_path.strip() or "\x00" in output_wav_path:
        raise ValueError("Geçerli SFX çıktı WAV yolu zorunludur.")
    out_abs = os.path.abspath(output_wav_path)
    if narrator_wav_path and isinstance(narrator_wav_path, str) and narrator_wav_path.strip():
        if os.path.normcase(out_abs) == os.path.normcase(os.path.abspath(narrator_wav_path)):
            raise ValueError("Kilitli anlatıcı WAV üzerine SFX miksi yazılamaz.")
    out_p = Path(out_abs)
    fname_low = out_p.name.lower()
    if fname_low == "ses__100_ayni_ses_onayli.wav" or (
        fname_low == "ses.wav" and any(part.lower() in _PROTECTED_SLUGS_LOWER for part in out_p.parts)
    ):
        raise ValueError("Korumalı #0069 anlatıcı ses dosyası üzerine yazılamaz.")
    return out_abs


def _sha256_file(path: Optional[str]) -> str:
    if not path or "\x00" in str(path) or not os.path.isfile(path):
        return ""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_valid_non_melodic_sfx(
    candidate: Optional[Dict[str, Any]],
    *,
    non_melodic_only: bool = True,
) -> Optional[Dict[str, Any]]:
    """Katalog SFX öğesini disk yolu, path-traversal koruması ve melodisiz kuralıyla doğrular."""
    if not isinstance(candidate, dict) or not candidate.get("id"):
        return None
    sfx_id = str(candidate["id"]).strip()
    if not sfx_id or "\x00" in sfx_id:
        return None
    ses_tipi = str(candidate.get("ses_tipi") or "")
    melodisiz_flag = candidate.get("melodisiz_uygun")

    if non_melodic_only:
        if melodisiz_flag is not None:
            try:
                if int(melodisiz_flag) != 1:
                    return None
            except (TypeError, ValueError):
                return None
        if ses_tipi and ses_tipi not in ALLOWED_NON_MELODIC_TYPES:
            return None

    disk_path = str(candidate.get("disk_yolu") or candidate.get("absPath") or "").strip()
    if "\x00" in disk_path:
        disk_path = ""
    if not disk_path and candidate.get("dosya_yolu"):
        rel_dosya = str(candidate["dosya_yolu"]).strip()
        if rel_dosya and "\x00" not in rel_dosya and not Path(rel_dosya).is_absolute():
            base_dir = Path(__file__).resolve().parent.parent
            cand_p = base_dir / rel_dosya
            if _is_path_within(cand_p, base_dir):
                disk_path = str(cand_p)

    if disk_path and os.path.isfile(disk_path) and ses_tipi in ALLOWED_NON_MELODIC_TYPES:
        return {
            "id": sfx_id,
            "ad": str(candidate.get("ad") or sfx_id),
            "ses_tipi": ses_tipi,
            "abs_path": disk_path,
            "sure_sn": max(0.05, _safe_finite_float(candidate.get("sure_sn"), 3.0)),
            "dongu": bool(candidate.get("dongu", False)),
            "onerilen_fader_db": _safe_finite_float(candidate.get("onerilen_fader_db"), -18.0),
        }

    # Disk yolu veya ses_tipi eksikse manifest üzerinden tamamla
    entry = resolve_sfx_entry(sfx_id, non_melodic_only=non_melodic_only)
    if not entry:
        return None
    return {
        "id": str(entry["id"]),
        "ad": str(entry.get("baslik") or candidate.get("ad") or sfx_id),
        "ses_tipi": str(entry.get("ses_tipi") or "tonal"),
        "abs_path": str(entry["abs_path"]),
        "sure_sn": max(0.05, _safe_finite_float(entry.get("sure_sn"), 3.0)),
        "dongu": bool(entry.get("dongu", False)),
        "onerilen_fader_db": _safe_finite_float(entry.get("onerilen_fader_db"), -18.0),
    }


def _clamp_db(val: float, lo: float, hi: float) -> float:
    safe_v = _safe_finite_float(val, lo)
    return max(lo, min(hi, safe_v))


def _merge_speech_spans(words: Sequence[Dict[str, Any]], gap_sec: float = 0.42) -> List[Tuple[float, float]]:
    """Kelime zaman damgalarından NaN/Inf güvenli doğal nefes/konuşma cümle aralıkları çıkarır."""
    spans: List[List[float]] = []
    safe_gap = max(0.0, _safe_finite_float(gap_sec, 0.42))
    for w in words or []:
        if not isinstance(w, dict):
            continue
        try:
            ws_raw = float(w.get("s", 0.0))
            we_raw = float(w.get("e", ws_raw))
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(ws_raw) and math.isfinite(we_raw)):
            continue
        ws = max(0.0, ws_raw)
        we = max(0.0, we_raw)
        if we <= ws:
            continue
        if spans and (ws - spans[-1][1]) < safe_gap:
            spans[-1][1] = max(spans[-1][1], we)
        else:
            spans.append([ws, we])
    return [(round(a, 4), round(b, 4)) for a, b in spans]


def _detect_narrator_speech_spans(
    narrator_wav_path: Optional[str],
    total_duration_sec: float,
    *,
    min_pause_sec: float = 0.24,
) -> List[Tuple[float, float]]:
    """
    Kilitli anlatıcı WAV dosyasından salt-okunur kısa pencereli RMS analizi ile gerçek
    sesli/sessiz konuşma aralıklarını çıkarır; kelime zaman damgaları aralıksız (0.0 gap)
    üretildiğinde nefes aralarında yatağın doğal biçimde nefes almasını sağlar.
    """
    if not narrator_wav_path or not os.path.isfile(narrator_wav_path):
        return []
    samples = _decode_mono_f32(narrator_wav_path, sr=16000)
    if samples is None or samples.size < 1600:
        return []
    win = 400  # 25 ms @ 16 kHz
    n_win = samples.size // win
    if n_win < 4:
        return []
    rms_frames = np.sqrt(np.mean(samples[: n_win * win].reshape(n_win, win) ** 2, axis=1))
    nonzero = rms_frames[rms_frames > 1e-4]
    if nonzero.size < 4:
        return []
    thr = float(np.percentile(nonzero, 70)) * 0.08
    active = rms_frames > thr
    idle_frac = float(np.mean(~active))
    if idle_frac < 0.04 or float(np.mean(active)) < 0.05:
        return []

    raw_spans: List[List[float]] = []
    step = win / 16000.0
    in_seg = False
    seg_s = 0.0
    for idx, flag in enumerate(active):
        t0 = idx * step
        if flag and not in_seg:
            in_seg = True
            seg_s = t0
        elif not flag and in_seg:
            in_seg = False
            raw_spans.append([seg_s, t0])
    if in_seg:
        raw_spans.append([seg_s, min(float(total_duration_sec), n_win * step)])

    merged: List[List[float]] = []
    for s0, e0 in raw_spans:
        if merged and (s0 - merged[-1][1]) < min_pause_sec:
            merged[-1][1] = max(merged[-1][1], e0)
        else:
            merged.append([s0, e0])
    return [(round(a, 4), round(b, 4)) for a, b in merged if (b - a) >= 0.06]


def build_3layer_mix_plan(
    specs: Sequence[Dict[str, Any]],
    *,
    title: str = "",
    narration_style_id: str = "",
    non_melodic_only: bool = True,
    speech_ducking_db: float = MIN_SPEECH_DUCKING_DB,
    dramatic_pause_sec: float = DEFAULT_PAUSE_SEC,
    peak_ceiling_dbfs: float = PEAK_CEILING_DBFS,
) -> Dict[str, Any]:
    """
    Her sahnedeki `katalogSfxLayers` (`zemin`, `gecis`, `vurgu`) ve storyboard
    `dramaticPauseBefore` bilgisinden en fazla 3 eşzamanlı katmanlı miks planı kurar.
    """
    del title, narration_style_id
    bed_segments: List[Dict[str, Any]] = []
    gecis_cues: List[Dict[str, Any]] = []
    vurgu_cues: List[Dict[str, Any]] = []
    silence_windows: List[Dict[str, float]] = []

    fallback_zemin = _resolve_valid_non_melodic_sfx({"id": "SFX-UZ-ZNR-02"}, non_melodic_only=non_melodic_only)
    fallback_gecis_pool = [
        rec
        for rec in (
            _resolve_valid_non_melodic_sfx({"id": sid}, non_melodic_only=non_melodic_only)
            for sid in ("SFX-NU-SFT-02", "SFX-NU-SFT-01", "SFX-NU-SHM-01", "SFX-NU-SHM-07")
        )
        if rec
    ]
    fallback_gecis = fallback_gecis_pool[0] if fallback_gecis_pool else None
    fallback_vurgu = _resolve_valid_non_melodic_sfx({"id": "SFX-IS-BEM-02"}, non_melodic_only=non_melodic_only)

    used_gecis_ids: Set[str] = set()
    used_vurgu_ids: Set[str] = set()
    prev_gecis_id: Optional[str] = None
    safe_pause_default = max(0.0, min(5.0, _safe_finite_float(dramatic_pause_sec, DEFAULT_PAUSE_SEC)))

    specs_list = list(specs or [])
    n_scenes = len(specs_list)
    scene_bounds: List[Tuple[float, float]] = []
    cur_t = 0.0
    for sp in specs_list:
        s0 = max(0.0, _safe_finite_float(sp.get("startSec"), cur_t))
        e0 = _safe_finite_float(sp.get("endSec"), s0 + 4.0)
        if e0 <= s0:
            e0 = s0 + 4.0
        scene_bounds.append((s0, e0))
        cur_t = e0
    total_plan_dur = scene_bounds[-1][1] if scene_bounds else 0.0

    # Seyrek sinematik nefes planı (aralıksız arka plan sesi YOK):
    # - Zemin (`bed`) yalnızca açılış, kapanış ve uzun videolarda (10+ sahne) 1 orta doruk sahnesinde nefes alır;
    #   videonun gövdesinde anlatıcı sesi saf sessizlik içinde önde kalır.
    active_bed_indices: Set[int] = set()
    if n_scenes >= 1:
        active_bed_indices.add(0)
    if n_scenes >= 3:
        active_bed_indices.add(n_scenes - 1)
    if n_scenes >= 10:
        # 1 dakikalık (10–15 sahne) videolarda orta doruk/âyet sahnesine 1 seçili atmosfer nefesi ekle
        mid_lo = 3
        mid_hi = n_scenes - 4
        climax_candidates = [
            i for i in range(mid_lo, mid_hi + 1)
            if bool(specs_list[i].get("isQuote")) or specs_list[i].get("actId") in ("ACT_3_TURN_REVELATION", "ACT_4_CLIMAX_AWE")
        ]
        mid_pick = climax_candidates[0] if climax_candidates else (n_scenes // 2)
        active_bed_indices.add(mid_pick)

    # Geçiş ve vurgu arası minimum sessiz aralık (video uzunluğuna göre dengeli seyreltme)
    if total_plan_dur > 24.0:
        min_gecis_gap = 9.0
        min_vurgu_gap = 9.5
    elif total_plan_dur > 12.0:
        min_gecis_gap = 3.5
        min_vurgu_gap = 4.8
    else:
        min_gecis_gap = 2.0
        min_vurgu_gap = 3.5
    last_gecis_time = -999.0
    last_vurgu_time = -999.0
    prev_act_id: Optional[str] = None
    prev_was_quote = False

    for idx, sp in enumerate(specs_list):
        start_s, end_s = scene_bounds[idx]
        act_id = str(sp.get("actId") or "")
        is_quote = bool(sp.get("isQuote"))
        is_last = idx == n_scenes - 1

        pause_before = bool(sp.get("dramaticPauseBefore", False))
        raw_pause = sp.get("pauseDurationSec")
        pause_dur = (
            max(0.0, min(5.0, _safe_finite_float(raw_pause, safe_pause_default)))
            if raw_pause is not None
            else (safe_pause_default if pause_before else 0.0)
        )
        if pause_before and start_s > 0.25 and pause_dur > 0.05:
            actual_start = max(0.0, start_s - pause_dur)
            actual_dur = round(start_s - actual_start, 4)
            if actual_dur > 0.05:
                silence_windows.append({
                    "sceneIndex": idx,
                    "startSec": round(actual_start, 4),
                    "endSec": round(start_s, 4),
                    "durationSec": actual_dur,
                })

        kr_sfx = sp.get("katalogSfxLayers") or {}

        # Katman 1 (Zemin): Yalnızca seçili atmosfer pencerelerinde (açılış / doruk / kapanış) yumuşak nefes
        if idx in active_bed_indices:
            zemin_rec = _resolve_valid_non_melodic_sfx(kr_sfx.get("zemin"), non_melodic_only=non_melodic_only) or fallback_zemin
            if zemin_rec:
                zemin_db = _clamp_db(zemin_rec["onerilen_fader_db"], -26.5, -23.0)
                if (
                    bed_segments
                    and bed_segments[-1]["sfxId"] == zemin_rec["id"]
                    and abs(bed_segments[-1]["endSec"] - start_s) < 0.08
                ):
                    bed_segments[-1]["endSec"] = round(end_s, 4)
                else:
                    bed_segments.append({
                        "sceneIndex": idx,
                        "sfxId": zemin_rec["id"],
                        "title": zemin_rec["ad"],
                        "sesTipi": zemin_rec["ses_tipi"],
                        "absPath": zemin_rec["abs_path"],
                        "startSec": round(start_s, 4),
                        "endSec": round(end_s, 4),
                        "targetDb": round(zemin_db, 2),
                    })

        # Katman 2 (Geçiş): Yalnızca gerçek perde/ritim dönümlerinde, kısa (<=1.25 sn) ve seyrek
        gecis_start = start_s if idx == 0 else max(0.0, start_s - 0.14)
        if pause_before and start_s > 0.25:
            gecis_start = start_s
        is_meaningful_turn = (
            idx == 0
            or is_last
            or pause_before
            or total_plan_dur <= 12.0
            or (bool(act_id) and act_id != prev_act_id)
            or bool(sp.get("visualRhythmChange"))
            or (is_quote and not prev_was_quote)
            or (not is_quote and prev_was_quote)
        )
        gecis_gap_ok = (
            (idx == 0)
            or ((gecis_start - last_gecis_time) >= min_gecis_gap)
            or (total_plan_dur <= 24.0 and (pause_before or is_last) and len(gecis_cues) < 3)
        )
        if is_meaningful_turn and gecis_gap_ok:
            gecis_rec = _resolve_valid_non_melodic_sfx(kr_sfx.get("gecis"), non_melodic_only=non_melodic_only)
            if gecis_rec and idx > 0 and gecis_rec["id"] == prev_gecis_id:
                alt_gecis = next(
                    (c for c in fallback_gecis_pool if c["id"] not in used_gecis_ids),
                    None,
                ) or next(
                    (c for c in fallback_gecis_pool if c["id"] != prev_gecis_id),
                    None,
                )
                if alt_gecis:
                    gecis_rec = alt_gecis
            if not gecis_rec:
                gecis_rec = next(
                    (c for c in fallback_gecis_pool if c["id"] != prev_gecis_id),
                    fallback_gecis,
                )
            if gecis_rec:
                used_gecis_ids.add(gecis_rec["id"])
                prev_gecis_id = gecis_rec["id"]
                last_gecis_time = gecis_start
                gecis_cues.append({
                    "sceneIndex": idx,
                    "layer": "gecis",
                    "sfxId": gecis_rec["id"],
                    "title": gecis_rec["ad"],
                    "sesTipi": gecis_rec["ses_tipi"],
                    "absPath": gecis_rec["abs_path"],
                    "timeSec": round(gecis_start, 4),
                    "maxDurSec": GECIS_MAX_DUR_SEC,
                    "pan": -0.08 if len(gecis_cues) % 2 == 0 else 0.08,
                    "targetDb": round(_clamp_db(gecis_rec["onerilen_fader_db"], -21.5, -18.0), 2),
                })

        # Katman 3 (Vurgu): Yalnızca seyrek doruk / kutsal âyet girişi / kapanış mührü anlarında (<=1.65 sn)
        vurgu_time = min(end_s - 0.30, start_s + 0.08)
        is_peak_moment = (
            (is_quote and not prev_was_quote)
            or (is_quote and act_id in ("ACT_3_TURN_REVELATION", "ACT_4_CLIMAX_AWE"))
            or (act_id == "ACT_4_CLIMAX_AWE")
            or (is_last and len(vurgu_cues) < 2)
        )
        vurgu_gap_ok = (vurgu_time - last_vurgu_time) >= min_vurgu_gap
        if is_peak_moment and vurgu_gap_ok:
            vurgu_rec = _resolve_valid_non_melodic_sfx(kr_sfx.get("vurgu"), non_melodic_only=non_melodic_only) or fallback_vurgu
            if vurgu_rec:
                used_vurgu_ids.add(vurgu_rec["id"])
                last_vurgu_time = vurgu_time
                vurgu_cues.append({
                    "sceneIndex": idx,
                    "layer": "vurgu",
                    "sfxId": vurgu_rec["id"],
                    "title": vurgu_rec["ad"],
                    "sesTipi": vurgu_rec["ses_tipi"],
                    "absPath": vurgu_rec["abs_path"],
                    "timeSec": round(max(start_s, vurgu_time), 4),
                    "maxDurSec": VURGU_MAX_DUR_SEC,
                    "pan": 0.10 if len(vurgu_cues) % 2 == 0 else -0.10,
                    "targetDb": round(_clamp_db(vurgu_rec["onerilen_fader_db"], -20.5, -17.0), 2),
                })

        prev_act_id = act_id or prev_act_id
        prev_was_quote = is_quote

    # Çok kısa veya alıntısız çok sahneli videolarda en az 2 ölçülü vurgu garantisi (5+ sahne)
    if n_scenes >= 5 and len(vurgu_cues) < 2 and fallback_vurgu:
        existing_v_scenes = {int(c["sceneIndex"]) for c in vurgu_cues}
        for cand_idx in (0, n_scenes // 2, n_scenes - 1):
            if len(vurgu_cues) >= 2:
                break
            if cand_idx in existing_v_scenes:
                continue
            s0, e0 = scene_bounds[cand_idx]
            vt = max(s0, min(e0 - 0.15, s0 + 0.08))
            if total_plan_dur > 24.0 and any(abs(c["timeSec"] - vt) < min_vurgu_gap * 0.75 for c in vurgu_cues):
                continue
            kr_c = (specs_list[cand_idx].get("katalogSfxLayers") or {}).get("vurgu")
            vrec = _resolve_valid_non_melodic_sfx(kr_c, non_melodic_only=non_melodic_only) or fallback_vurgu
            vurgu_cues.append({
                "sceneIndex": cand_idx,
                "layer": "vurgu",
                "sfxId": vrec["id"],
                "title": vrec["ad"],
                "sesTipi": vrec["ses_tipi"],
                "absPath": vrec["abs_path"],
                "timeSec": round(vt, 4),
                "maxDurSec": VURGU_MAX_DUR_SEC,
                "pan": 0.10 if len(vurgu_cues) % 2 == 0 else -0.10,
                "targetDb": round(_clamp_db(vrec["onerilen_fader_db"], -20.5, -17.0), 2),
            })
            existing_v_scenes.add(cand_idx)
        vurgu_cues.sort(key=lambda c: c["timeSec"])

    all_used_items = bed_segments + gecis_cues + vurgu_cues
    melodisiz_ok = all(it.get("sesTipi") in ALLOWED_NON_MELODIC_TYPES for it in all_used_items)

    return {
        "libraryAvailable": is_sfx_library_available(),
        "nonMelodicOnly": bool(non_melodic_only),
        "nonMelodicVerified": melodisiz_ok,
        "maxSimultaneousLayers": MAX_SIMULTANEOUS_LAYERS,
        "speechDuckingDb": round(min(_safe_finite_float(speech_ducking_db, MIN_SPEECH_DUCKING_DB), MIN_SPEECH_DUCKING_DB), 2),
        "dramaticPauseSec": round(safe_pause_default, 3),
        "peakCeilingDbfs": round(min(_safe_finite_float(peak_ceiling_dbfs, PEAK_CEILING_DBFS), PEAK_CEILING_DBFS), 2),
        "voiceLock": dict(VOICE_LOCK_INFO),
        "bedSegments": bed_segments,
        "gecisCues": gecis_cues,
        "vurguCues": vurgu_cues,
        "silenceWindows": silence_windows,
    }


def _place_mono_cue_stereo(
    buf_l: np.ndarray,
    buf_r: np.ndarray,
    seg: np.ndarray,
    start_idx: int,
    pan: float,
) -> None:
    """Tek kanallı SFX darbesini sabit güçlü pan kanunuyla stereo mikse ekler."""
    n_samples = buf_l.shape[0]
    if start_idx >= n_samples or seg.size == 0:
        return
    take = min(seg.size, n_samples - start_idx)
    if take <= 0:
        return
    p = max(-1.0, min(1.0, float(pan)))
    angle = (p + 1.0) * (math.pi / 4.0)
    gl = math.cos(angle)
    gr = math.sin(angle)
    slice_seg = seg[:take]
    buf_l[start_idx : start_idx + take] += slice_seg * gl
    buf_r[start_idx : start_idx + take] += slice_seg * gr


def _render_cue_layer(
    cues: Sequence[Dict[str, Any]],
    n_samples: int,
    sr: int,
    decode_cache: Dict[str, Optional[np.ndarray]],
) -> Tuple[np.ndarray, np.ndarray, int]:
    """Bir cue katmanını (`gecis` veya `vurgu`) birbiriyle çakışmayan tekil şerit olarak stereo üretir."""
    layer_l = np.zeros(n_samples, dtype=np.float32)
    layer_r = np.zeros(n_samples, dtype=np.float32)
    placed_count = 0

    for c_idx, cue in enumerate(cues):
        ap = str(cue.get("absPath") or "")
        if not ap or not os.path.isfile(ap):
            continue
        if ap not in decode_cache:
            decode_cache[ap] = _decode_mono_f32(ap, sr=sr)
        raw = decode_cache[ap]
        if raw is None or raw.size == 0:
            continue

        max_dur = float(cue.get("maxDurSec") or 3.6)
        start_idx = max(0, min(n_samples - 1, int(round(float(cue.get("timeSec", 0.0)) * sr))))
        # Aynı katmanda bir sonraki cue başlamadan 50 ms önce önceki sönümlenir (katman sayımı <= 1 garantisi)
        if c_idx + 1 < len(cues):
            next_start = int(round(float(cues[c_idx + 1].get("timeSec", 0.0)) * sr))
            if next_start > start_idx:
                budget = max(int(0.25 * sr), next_start - start_idx - int(0.05 * sr))
                max_samples = min(raw.size, int(max_dur * sr), budget)
            else:
                max_samples = min(raw.size, int(max_dur * sr))
        else:
            max_samples = min(raw.size, int(max_dur * sr))

        seg = raw[:max_samples].copy()
        if seg.size == 0:
            continue
        fade_in = min(seg.size // 4, int(0.025 * sr))
        fade_out = min(seg.size, int(0.30 * sr))
        if fade_in > 1:
            seg[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
        if fade_out > 1:
            seg[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)

        peak = float(np.max(np.abs(seg))) or 1.0
        target_lin = 10.0 ** (float(cue.get("targetDb", -15.5)) / 20.0)
        seg *= target_lin / peak

        _place_mono_cue_stereo(layer_l, layer_r, seg, start_idx, float(cue.get("pan", 0.0)))
        placed_count += 1

    return layer_l, layer_r, placed_count


def render_3layer_master_sfx_wav(
    specs: Sequence[Dict[str, Any]],
    words: Sequence[Dict[str, Any]],
    total_duration_sec: float,
    output_wav_path: str,
    *,
    title: str = "",
    narration_style_id: str = "",
    narrator_wav_path: Optional[str] = None,
    non_melodic_only: bool = True,
    sr: int = 44100,
) -> Dict[str, Any]:
    """
    1.953 melodisiz kütüphaneden sahneye uyarlı 3-katmanlı (`zemin + gecis + vurgu`)
    stereo WAV miksini üretir ve teknik kalite metriklerini döndürür.
    Kilitli #0069 ses dosyasına (`narrator_wav_path`) ASLA yazmaz/değiştirmez.
    """
    narrator_sha_before = _sha256_file(narrator_wav_path)
    out_wav_abs = _validate_sfx_output_path(output_wav_path, narrator_wav_path)
    safe_sr = max(8000, int(sr))
    safe_total_dur = max(0.5, _safe_finite_float(total_duration_sec, 0.5))

    plan = build_3layer_mix_plan(
        specs,
        title=title,
        narration_style_id=narration_style_id,
        non_melodic_only=non_melodic_only,
    )
    if (
        not plan["libraryAvailable"]
        or (non_melodic_only and not plan["nonMelodicVerified"])
        or (not plan["bedSegments"] and not plan["gecisCues"] and not plan["vurguCues"])
    ):
        return {
            "ok": False,
            "wavPath": None,
            "plan": plan,
            "metrics": {},
            "narratorUntouched": _sha256_file(narrator_wav_path) == narrator_sha_before,
        }

    n_samples = max(int(0.5 * safe_sr), int(round(safe_total_dur * safe_sr)))
    sr = safe_sr
    total_duration_sec = safe_total_dur
    decode_cache: Dict[str, Optional[np.ndarray]] = {}

    # 1. Katman 1 (`zemin`): yalnızca seçili atmosfer adacıklarında yumuşak nefesle girip sessizliğe çekilen yatak
    bed_mono = np.zeros(n_samples, dtype=np.float32)
    bed_active_mask = np.zeros(n_samples, dtype=bool)
    xfade_len = int(0.45 * sr)
    prev_bed_end = 0
    bed_segments_list = list(plan["bedSegments"])
    for b_idx, bseg in enumerate(bed_segments_list):
        ap = str(bseg.get("absPath") or "")
        if not ap or not os.path.isfile(ap):
            continue
        if ap not in decode_cache:
            decode_cache[ap] = _decode_mono_f32(ap, sr=sr)
        raw_bed = decode_cache[ap]
        if raw_bed is None or raw_bed.size == 0:
            continue

        s_idx = max(0, min(n_samples, int(round(float(bseg["startSec"]) * sr))))
        e_idx = max(s_idx, min(n_samples, int(round(float(bseg["endSec"]) * sr))))
        seg_len = e_idx - s_idx
        if seg_len <= 0:
            continue

        raw_rms = float(np.sqrt(np.mean(raw_bed.astype(np.float64) ** 2))) or 1e-6
        raw_peak = float(np.max(np.abs(raw_bed))) or 1.0
        target_db = _clamp_db(float(bseg["targetDb"]), -26.5, -23.0)
        target_rms = (10.0 ** (target_db / 20.0)) * 0.18
        scale = min(target_rms / raw_rms, 0.34 / raw_peak)
        norm_bed = raw_bed * np.float32(scale)

        # Dikişsiz döngü doldurma (ilk sessiz fade-in başlığını atlayarak tutarlı atmosfer sağlar)
        seg_buf = np.empty(seg_len, dtype=np.float32)
        pos = 0
        head_skip = int(0.85 * sr) if norm_bed.size > int(2.5 * sr) else 0
        offset = (s_idx + head_skip) % norm_bed.size
        while pos < seg_len:
            take = min(norm_bed.size - offset, seg_len - pos)
            seg_buf[pos : pos + take] = norm_bed[offset : offset + take]
            pos += take
            offset = 0

        # Adacık başı ve sonu: komşu segment yoksa uzun yumuşak kosinüs nefesle girip sessizliğe erir
        has_prev_contiguous = b_idx > 0 and (s_idx - prev_bed_end) < int(0.12 * sr)
        next_start_idx = (
            max(0, min(n_samples, int(round(float(bed_segments_list[b_idx + 1]["startSec"]) * sr))))
            if b_idx + 1 < len(bed_segments_list)
            else n_samples + sr
        )
        has_next_contiguous = (b_idx + 1 < len(bed_segments_list)) and (next_start_idx - e_idx) < int(0.12 * sr)

        if has_prev_contiguous:
            overlap = prev_bed_end - s_idx
            if overlap > 4:
                local_xf = min(xfade_len, seg_len // 2, overlap)
                if local_xf > 4:
                    fi = np.linspace(0.0, 1.0, local_xf, dtype=np.float32)
                    seg_buf[:local_xf] *= np.sin(fi * (math.pi * 0.5)).astype(np.float32)
                    bed_mono[s_idx : s_idx + local_xf] *= np.cos(fi * (math.pi * 0.5)).astype(np.float32)
            else:
                head_xf = min(int(0.22 * sr), seg_len // 3)
                if head_xf > 4:
                    fh = np.linspace(0.0, 1.0, head_xf, dtype=np.float32)
                    seg_buf[:head_xf] *= np.sin(fh * (math.pi * 0.5)).astype(np.float32)
        else:
            island_in = min(int(SPARSE_BED_FADE_IN_SEC * sr), seg_len // 3)
            if island_in > 4:
                fi = np.linspace(0.0, 1.0, island_in, dtype=np.float32)
                seg_buf[:island_in] *= np.sin(fi * (math.pi * 0.5)).astype(np.float32)

        if not has_next_contiguous:
            island_out = min(int(SPARSE_BED_FADE_OUT_SEC * sr), seg_len // 2)
            if island_out > 4:
                fo = np.linspace(0.0, 1.0, island_out, dtype=np.float32)
                seg_buf[-island_out:] *= np.cos(fo * (math.pi * 0.5)).astype(np.float32)

        bed_mono[s_idx:e_idx] += seg_buf
        bed_active_mask[s_idx:e_idx] = True
        prev_bed_end = max(prev_bed_end, e_idx)

    # 2. Konuşma Ducking Zarfı (<= -8 dB) + 0.40 sn Dramatik Sessizlik Penceresi
    speech_spans = _merge_speech_spans(words)
    covered_sec = sum(max(0.0, pe - ps) for ps, pe in speech_spans)
    if narrator_wav_path and (not speech_spans or covered_sec > float(total_duration_sec) * 0.94):
        vad_spans = _detect_narrator_speech_spans(narrator_wav_path, float(total_duration_sec))
        if vad_spans:
            speech_spans = vad_spans
    env = np.full(n_samples, IDLE_BED_GAIN, dtype=np.float32)
    speech_mask = np.zeros(n_samples, dtype=bool)
    for ps, pe in speech_spans:
        a = max(0, int(round((ps - 0.10) * sr)))
        b = min(n_samples, int(round((pe + 0.12) * sr)))
        if b > a:
            env[a:b] = SPEECH_DUCK_GAIN
            speech_mask[a:b] = True

    silence_mask = np.zeros(n_samples, dtype=bool)
    for sw in plan["silenceWindows"]:
        a = max(0, int(round(float(sw["startSec"]) * sr)))
        b = min(n_samples, int(round(float(sw["endSec"]) * sr)))
        if b > a:
            env[a:b] = SILENCE_DIP_GAIN
            silence_mask[a:b] = True

    smooth_win = max(1, int(0.065 * sr))
    kernel = np.ones(smooth_win, dtype=np.float32) / float(smooth_win)
    env_smooth = np.convolve(env, kernel, mode="same").astype(np.float32)
    bed_ducked = bed_mono * env_smooth

    # Yatakta sinematik stereo genişlik (Haas 8 ms gecikme)
    delay = max(1, int(0.008 * sr))
    bed_l = bed_ducked
    bed_r = np.concatenate([np.zeros(delay, dtype=np.float32), bed_ducked[:-delay]]) if delay < n_samples else bed_ducked.copy()

    # 3. Katman 2 (Geçiş) + Katman 3 (Vurgu)
    gecis_l, gecis_r, gecis_cnt = _render_cue_layer(plan["gecisCues"], n_samples, sr, decode_cache)
    vurgu_l, vurgu_r, vurgu_cnt = _render_cue_layer(plan["vurguCues"], n_samples, sr, decode_cache)

    # Konuşma / dramatik sessizlik anında cue kuyrukları anlatıcıyı asla bastırmamalı (-10.5 dB konuşma, -24 dB sessizlik)
    cue_env = np.where(silence_mask, 0.06, np.where(speech_mask, CUE_SPEECH_DUCK_GAIN, 0.85)).astype(np.float32)
    cue_env_smooth = np.convolve(cue_env, kernel, mode="same").astype(np.float32)
    gecis_l *= cue_env_smooth
    gecis_r *= cue_env_smooth
    vurgu_l *= cue_env_smooth
    vurgu_r *= cue_env_smooth

    mix_l = np.nan_to_num(bed_l + gecis_l + vurgu_l, nan=0.0, posinf=0.0, neginf=0.0)
    mix_r = np.nan_to_num(bed_r + gecis_r + vurgu_r, nan=0.0, posinf=0.0, neginf=0.0)

    # Master giriş/çıkış yumuşak fade (kısa kliplerde fade bölgelerinin üst üste çökmesini önle)
    fi_n = min(n_samples // 3, int(0.55 * sr))
    fo_n = min(n_samples // 3, int(0.95 * sr))
    if fi_n > 1:
        fi_arr = np.linspace(0.0, 1.0, fi_n, dtype=np.float32)
        mix_l[:fi_n] *= fi_arr
        mix_r[:fi_n] *= fi_arr
    if fo_n > 1:
        fo_arr = np.linspace(1.0, 0.0, fo_n, dtype=np.float32)
        mix_l[-fo_n:] *= fo_arr
        mix_r[-fo_n:] *= fo_arr

    # -0.9 dBFS Master Tavan Sınırlayıcı (`PEAK_CEILING_DBFS`)
    ceiling_lin = 10.0 ** (PEAK_CEILING_DBFS / 20.0)
    raw_peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))))
    if raw_peak > ceiling_lin and raw_peak > 0.0:
        scale = ceiling_lin / raw_peak
        mix_l *= scale
        mix_r *= scale

    stereo = np.stack([mix_l, mix_r], axis=1)
    pcm16 = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    out_p = Path(out_wav_abs)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_p), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    # Kalite ölçümü (aktif atmosfer bölgeleri üzerinden gerçek ducking + seyrek kapsama oranı)
    peak_after = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))))
    peak_dbfs = round(20.0 * math.log10(max(peak_after, 1e-9)), 3)

    idle_bed_mask = bed_active_mask & (~speech_mask) & (~silence_mask)
    speech_bed_mask = bed_active_mask & speech_mask & (~silence_mask)
    bed_rms_idle = float(np.sqrt(np.mean(bed_ducked[idle_bed_mask] ** 2))) if np.any(idle_bed_mask) else 0.0
    bed_rms_speech = float(np.sqrt(np.mean(bed_ducked[speech_bed_mask] ** 2))) if np.any(speech_bed_mask) else 0.0
    measured_duck_db: Optional[float] = None
    if bed_rms_idle > 1e-6 and bed_rms_speech > 1e-7:
        measured_duck_db = round(20.0 * math.log10(bed_rms_speech / bed_rms_idle), 2)

    env_rms_idle = float(np.sqrt(np.mean(env_smooth[~speech_mask & ~silence_mask] ** 2))) if np.any(~speech_mask & ~silence_mask) else 0.0
    env_rms_speech = float(np.sqrt(np.mean(env_smooth[speech_mask & ~silence_mask] ** 2))) if np.any(speech_mask & ~silence_mask) else 0.0
    applied_env_duck_db: Optional[float] = None
    if env_rms_idle > 1e-6 and env_rms_speech > 1e-7:
        applied_env_duck_db = round(20.0 * math.log10(env_rms_speech / env_rms_idle), 2)
    if measured_duck_db is None and applied_env_duck_db is not None:
        measured_duck_db = applied_env_duck_db

    # Duyulabilir SFX aktiflik oranı (25 ms kare RMS > -42 dBFS -> aralıksız çalmadığını kanıtlar)
    act_win = max(1, int(0.025 * sr))
    n_act = n_samples // act_win
    if n_act > 0:
        mono_pow = 0.5 * (mix_l[: n_act * act_win] ** 2 + mix_r[: n_act * act_win] ** 2)
        frame_rms = np.sqrt(np.mean(mono_pow.reshape(n_act, act_win), axis=1))
        sfx_active_ratio = round(float(np.mean(frame_rms > 0.008)), 3)
    else:
        sfx_active_ratio = 0.0

    silence_min_env = float(np.min(env_smooth[silence_mask])) if np.any(silence_mask) else None
    narrator_sha_after = _sha256_file(narrator_wav_path)

    return {
        "ok": True,
        "wavPath": str(out_p),
        "durationSec": round(n_samples / float(sr), 3),
        "sampleRate": sr,
        "channels": 2,
        "plan": plan,
        "metrics": {
            "maxSimultaneousLayers": MAX_SIMULTANEOUS_LAYERS,
            "bedSegmentsCount": len(plan["bedSegments"]),
            "bedCoverageRatio": round(float(np.mean(bed_active_mask)), 3),
            "sfxActiveCoverageRatio": sfx_active_ratio,
            "gecisCuesPlaced": gecis_cnt,
            "vurguCuesPlaced": vurgu_cnt,
            "silenceWindowsCount": len(plan["silenceWindows"]),
            "silenceMinGain": round(silence_min_env, 4) if silence_min_env is not None else None,
            "measuredSpeechDuckingDb": measured_duck_db,
            "appliedEnvelopeDuckingDb": applied_env_duck_db,
            "speechCoverageRatio": round(float(np.mean(speech_mask)), 3),
            "peakDbfs": peak_dbfs,
            "ceilingDbfs": PEAK_CEILING_DBFS,
            "withinCeiling": peak_dbfs <= PEAK_CEILING_DBFS + 0.01,
            "nonMelodicVerified": plan["nonMelodicVerified"],
        },
        "narratorUntouched": narrator_sha_before == narrator_sha_after,
    }
