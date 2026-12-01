"""
NEXUS Sinema Yönetmeni — Storyboard & Süreklilik Yönetmeni (Faz 3 · Görev #21)
==============================================================================
1. 5-Perdeli Sinema Film Arkı (ACT_1_HOOK -> ACT_2_RISING_WORLD -> ACT_3_TURN_REVELATION
   -> ACT_4_CLIMAX_AWE -> ACT_5_SEAL_SERENITY) ile her sahneye dramatik görev atar.
2. Gerçek film gramerine uygun çekim ölçeği ritmi (WIDE -> MEDIUM -> CLOSE_UP -> MEDIUM -> WIDE)
   üreterek arka arkaya aynı statik plan tekrarını engeller.
3. Ardışık sahneler arasında renk sıcaklığı hedefi (`colorTempTarget`), kamera hız/zoom
   direktifi (`cameraDirective`), 0.4 sn dramatik sessizlik bayrağı (`dramaticPauseBefore`)
   ve Türkçe yönetmen devamlılık notu (`continuityNote`) üretir.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

FIVE_ACT_META: Dict[str, Dict[str, Any]] = {
    "ACT_1_HOOK": {
        "label": "Perde 1 · Açılış Kancası & Atmosfer Kurulumu",
        "colorTemp": -0.26,
        "motionEnergy": 0.72,
    },
    "ACT_2_RISING_WORLD": {
        "label": "Perde 2 · Dünyanın Derinleşmesi & Yükseliş",
        "colorTemp": -0.06,
        "motionEnergy": 0.65,
    },
    "ACT_3_TURN_REVELATION": {
        "label": "Perde 3 · Dönüm Noktası & Vahiy/Hikmet Odaklanması",
        "colorTemp": 0.14,
        "motionEnergy": 0.56,
    },
    "ACT_4_CLIMAX_AWE": {
        "label": "Perde 4 · Duygusal & Manevî Zirve",
        "colorTemp": 0.32,
        "motionEnergy": 0.82,
    },
    "ACT_5_SEAL_SERENITY": {
        "label": "Perde 5 · Sekînet Mührü & Şafak Kapanışı",
        "colorTemp": 0.40,
        "motionEnergy": 0.44,
    },
}

SHOT_SCALE_DIRECTIVES: Dict[str, Dict[str, Any]] = {
    "WIDE_ESTABLISHING": {
        "label": "Geniş Plan (Establishing)",
        "zoomStart": 1.00,
        "zoomEnd": 1.08,
        "panBiasX": 22.0,
        "panBiasY": -6.0,
        "parallaxScale": 1.00,
    },
    "MEDIUM_ARCHITECTURAL": {
        "label": "Orta Plan (Mimari & Mekân)",
        "zoomStart": 1.04,
        "zoomEnd": 1.13,
        "panBiasX": -18.0,
        "panBiasY": -10.0,
        "parallaxScale": 1.16,
    },
    "CLOSE_UP_DETAIL": {
        "label": "Yakın Plan (Derin Tefekkür & Detay)",
        "zoomStart": 1.08,
        "zoomEnd": 1.17,
        "panBiasX": 10.0,
        "panBiasY": -14.0,
        "parallaxScale": 1.28,
    },
    "HERO_REVEAL": {
        "label": "Zirve Açılımı (Hero Crane Reveal)",
        "zoomStart": 1.14,
        "zoomEnd": 1.02,
        "panBiasX": 0.0,
        "panBiasY": -18.0,
        "parallaxScale": 1.22,
    },
    "WIDE_SERENE_HOLD": {
        "label": "Geniş Sekînet Kapanışı",
        "zoomStart": 1.06,
        "zoomEnd": 1.00,
        "panBiasX": 0.0,
        "panBiasY": -8.0,
        "parallaxScale": 0.92,
    },
}

_CYCLE_SCALES = ("WIDE_ESTABLISHING", "MEDIUM_ARCHITECTURAL", "CLOSE_UP_DETAIL", "MEDIUM_ARCHITECTURAL")


def assign_five_act_role(scene_index: int, total_scenes: int, editor_role: str) -> str:
    """Sahneyi 5-perdeli sinema dramatik arkına yerleştirir."""
    if scene_index == 0 or editor_role == "HOOK_OPENING":
        return "ACT_1_HOOK"
    if scene_index == total_scenes - 1 or editor_role == "FINALE_SEAL":
        return "ACT_5_SEAL_SERENITY"
    ratio = scene_index / max(1, total_scenes - 1)
    if ratio < 0.40:
        return "ACT_2_RISING_WORLD"
    if ratio < 0.68:
        return "ACT_3_TURN_REVELATION"
    return "ACT_4_CLIMAX_AWE"


def select_shot_scale(
    scene_index: int,
    total_scenes: int,
    act_id: str,
    editor_role: str,
    prev_scale: Optional[str],
) -> str:
    """Geniş -> Orta -> Yakın plan sinema gramerini koruyarak tekrarsız çekim ölçeği seçer."""
    if scene_index == 0:
        return "WIDE_ESTABLISHING"
    if scene_index == total_scenes - 1 or act_id == "ACT_5_SEAL_SERENITY":
        return "WIDE_SERENE_HOLD"
    if editor_role == "SACRED_QUOTE":
        return "CLOSE_UP_DETAIL" if prev_scale != "CLOSE_UP_DETAIL" else "HERO_REVEAL"
    if act_id == "ACT_4_CLIMAX_AWE" and prev_scale != "HERO_REVEAL":
        return "HERO_REVEAL"

    cand = _CYCLE_SCALES[scene_index % len(_CYCLE_SCALES)]
    if cand == prev_scale:
        # Ardışık aynı çekim ölçeğini kır (WIDE -> MEDIUM -> CLOSE_UP)
        if prev_scale == "WIDE_ESTABLISHING":
            cand = "MEDIUM_ARCHITECTURAL"
        elif prev_scale == "MEDIUM_ARCHITECTURAL":
            cand = "CLOSE_UP_DETAIL"
        else:
            cand = "MEDIUM_ARCHITECTURAL"
    return cand


REELS_SAFE_ZONE: Dict[str, int] = {
    "topPx": 180,
    "bottomPx": 300,
    "leftPx": 68,
    "rightPx": 116,
}

RHYTHM_SHIFT_MIN_SEC = 8.0


def build_cinema_storyboard(
    segments: Sequence[Dict[str, Any]],
    composed_plan: Sequence[Dict[str, Any]],
    seg_quotes: Sequence[Dict[str, Any]],
    title: str = "",
) -> List[Dict[str, Any]]:
    """
    Her sahne için 5-perdeli sinema storyboard direktifi üretir:
    - actId, actLabel, shotScale, shotScaleLabel
    - cameraDirective (zoomStart, zoomEnd, panBiasX, panBiasY, parallaxScale, motionEnergy)
    - colorTempTarget, dramaticPauseBefore (0.40 sn sessizlik)
    - K-11: İlk 0-3 sn viral açılış kancası (`viralHook`), her 8-10 sn'de görsel ritim değişimi
      (`rhythmEpoch`, `visualRhythmChange`) ve Shorts/Reels/TikTok güvenli alan (`reelsSafeZone`).
    """
    total = len(segments)
    storyboard: List[Dict[str, Any]] = []
    prev_scale: Optional[str] = None
    prev_bg_name = ""
    last_rhythm_sec = 0.0
    rhythm_epoch = 0

    for i in range(total):
        seg = segments[i] if i < len(segments) else {}
        raw_start = seg.get("startSec") if seg.get("startSec") is not None else seg.get("start")
        start_s = float(raw_start) if raw_start is not None else float(i * 4.0)
        raw_end = seg.get("endSec") if seg.get("endSec") is not None else seg.get("end")
        end_s = float(raw_end) if raw_end is not None else (start_s + 4.0)
        if end_s <= start_s:
            end_s = start_s + 4.0
        plan_item = composed_plan[i] if i < len(composed_plan) else {}
        q = seg_quotes[i] if i < len(seg_quotes) else {}
        editor_role = str(plan_item.get("editorRole") or "DEEP_CONTEMPLATION")
        bg_skill = (plan_item.get("background") or {}).get("skill") or {}
        bg_name = str(bg_skill.get("name") or "Sinema Mekânı")

        act_id = assign_five_act_role(i, total, editor_role)
        act_meta = FIVE_ACT_META[act_id]
        shot_scale = select_shot_scale(i, total, act_id, editor_role, prev_scale)
        scale_meta = SHOT_SCALE_DIRECTIVES[shot_scale]

        # Film boyunca pürüzsüz renk sıcaklığı eğrisi (soğuk gece -> sıcak şafak)
        arc_u = i / max(1, total - 1)
        base_temp = float(act_meta["colorTemp"])
        smooth_temp = round(base_temp * 0.65 + (-0.28 + arc_u * 0.68) * 0.35, 3)

        # Kritik âyet veya 4. perde zirve girişi öncesi 0.40 sn nefes / dramatik sessizlik bayrağı
        is_first_climax = act_id == "ACT_4_CLIMAX_AWE" and (
            not storyboard or storyboard[-1]["actId"] != "ACT_4_CLIMAX_AWE"
        )
        dramatic_pause = bool(
            i > 0 and (q.get("isQuote") or editor_role == "SACRED_QUOTE" or is_first_climax)
        )

        # K-11: Her 8-10 sn'de görsel ritim değişimi (rhythmEpoch & visualRhythmChange)
        is_rhythm_shift = False
        if i > 0 and ((start_s - last_rhythm_sec) >= RHYTHM_SHIFT_MIN_SEC or (end_s - start_s) >= 8.5):
            rhythm_epoch += 1
            is_rhythm_shift = True
            last_rhythm_sec = start_s

        # Kamera direktifi: 0-3 sn kanca ve ritim kırılım anlarında canlı hareket enerjisi
        pan_dir = 1.0 if (i + rhythm_epoch) % 2 == 0 else -1.0
        zoom_start = 1.12 if i == 0 else scale_meta["zoomStart"]
        zoom_end = 1.01 if i == 0 else scale_meta["zoomEnd"]
        energy = 0.82 if i == 0 else min(0.95, float(act_meta["motionEnergy"]) + (0.08 if is_rhythm_shift else 0.0))

        camera_directive = {
            "zoomStart": zoom_start,
            "zoomEnd": zoom_end,
            "panBiasX": round(scale_meta["panBiasX"] * pan_dir, 1),
            "panBiasY": scale_meta["panBiasY"],
            "parallaxScale": scale_meta["parallaxScale"],
            "motionEnergy": round(energy, 2),
        }

        viral_hook = (
            {
                "enabled": True,
                "windowSec": [0.0, 3.0],
                "hookType": "optical_horizon_reveal",
            }
            if i == 0
            else None
        )

        if i == 0:
            cont_note = f"0-3 sn Kanca Açılışı ({scale_meta['label']}): '{bg_name}' ile {act_meta['label']} kuruluyor."
        else:
            pause_txt = " · 0.4 sn dramatik nefes" if dramatic_pause else ""
            rhythm_txt = f" · Ritim #{rhythm_epoch}" if is_rhythm_shift else ""
            cont_note = (
                f"'{prev_bg_name}' → '{bg_name}' ({scale_meta['label']} · {act_meta['label']}{pause_txt}{rhythm_txt})"
            )

        storyboard.append({
            "sceneIndex": i,
            "startSec": round(start_s, 3),
            "endSec": round(end_s, 3),
            "actId": act_id,
            "actLabel": act_meta["label"],
            "shotScale": shot_scale,
            "shotScaleLabel": scale_meta["label"],
            "cameraDirective": camera_directive,
            "colorTempTarget": smooth_temp,
            "dramaticPauseBefore": dramatic_pause,
            "pauseDurationSec": 0.40 if dramatic_pause else 0.0,
            "viralHook": viral_hook,
            "rhythmEpoch": rhythm_epoch,
            "visualRhythmChange": is_rhythm_shift,
            "reelsSafeZone": dict(REELS_SAFE_ZONE),
            "continuityNote": cont_note,
            "filmTitle": title,
        })

        prev_scale = shot_scale
        prev_bg_name = bg_name

    return storyboard


def apply_cinema_storyboard(specs: List[Dict[str, Any]], title: str = "") -> List[Dict[str, Any]]:
    """5-perdeli sinema storyboard + K-11 0-3 sn kanca & 8-10 sn ritim direktiflerini sceneSpecs'e işler."""
    if not specs:
        return specs
    pseudo_segments = []
    for idx, sp in enumerate(specs):
        raw_s = sp.get("startSec")
        raw_e = sp.get("endSec")
        s_val = float(raw_s) if raw_s is not None else float(idx * 4.0)
        e_val = float(raw_e) if raw_e is not None else (s_val + 4.0)
        pseudo_segments.append({
            "text": str(sp.get("sceneCaption") or ""),
            "startSec": s_val,
            "endSec": e_val if e_val > s_val else s_val + 4.0,
        })

    pseudo_plan = []
    for sp in specs:
        km = sp.get("katalogMatchInfo") or {}
        bg_id = sp.get("backgroundId") or sp.get("bgTheme") or km.get("selectedBgId") or ""
        bg_name = (
            sp.get("backgroundName")
            or km.get("bgTitle")
            or km.get("bgLabel")
            or bg_id
            or "Sinema Mekânı"
        )
        pseudo_plan.append({
            "editorRole": sp.get("editorRole") or "DEEP_CONTEMPLATION",
            "background": {"skill": {"id": bg_id, "name": bg_name}},
        })
    pseudo_quotes = [{"isQuote": bool(sp.get("isQuote"))} for sp in specs]
    board = build_cinema_storyboard(pseudo_segments, pseudo_plan, pseudo_quotes, title=title)
    for sp, sb in zip(specs, board):
        sp["actId"] = sb["actId"]
        sp["actLabel"] = sb["actLabel"]
        sp["shotScale"] = sb["shotScale"]
        sp["shotScaleLabel"] = sb["shotScaleLabel"]
        sp["colorTempTarget"] = sb["colorTempTarget"]
        sp["dramaticPauseBefore"] = sb["dramaticPauseBefore"]
        sp["pauseDurationSec"] = sb["pauseDurationSec"]
        sp["viralHook"] = sb["viralHook"]
        sp["rhythmEpoch"] = sb["rhythmEpoch"]
        sp["visualRhythmChange"] = sb["visualRhythmChange"]
        sp["reelsSafeZone"] = sb["reelsSafeZone"]
        sp["storyboard"] = sb
    return specs


def audit_props_timeline_and_storyboard(props: Dict[str, Any]) -> Dict[str, Any]:
    """K-59: Remotion props.json içindeki zaman çizelgesi, storyboard ve Hanefî karakter kilidini doğrular."""
    violations: List[str] = []
    if not isinstance(props, dict):
        return {"ok": False, "violations": ["invalid_props_type"], "scenesCount": 0}

    if bool(props.get("useCharacter", False)):
        violations.append("useCharacter_must_be_false")
    if props.get("characterImageUrl"):
        violations.append("characterImageUrl_must_be_none")

    ks = props.get("katalogSummary")
    if isinstance(ks, dict):
        if ks.get("hanefiCompliant") is False:
            violations.append("katalogSummary_hanefiCompliant_false")
        if ks.get("nonMelodicLocked") is False:
            violations.append("katalogSummary_nonMelodicLocked_false")

    specs = props.get("sceneSpecs") or []
    if not specs:
        violations.append("empty_sceneSpecs")
        return {"ok": False, "violations": violations, "scenesCount": 0}

    audio_dur = float(props.get("audioDurationSec") or 0.0)
    prev_start = -1.0
    prev_end = 0.0
    max_end = 0.0
    max_rhythm = 0

    for idx, sp in enumerate(specs):
        s_val = float(sp.get("startSec") if sp.get("startSec") is not None else -1.0)
        e_val = float(sp.get("endSec") if sp.get("endSec") is not None else -1.0)
        if s_val < 0 or e_val <= s_val:
            violations.append(f"scene[{idx}]:invalid_timing:{s_val}..{e_val}")
        if s_val < prev_start - 0.05:
            violations.append(f"scene[{idx}]:non_monotonic_start:{s_val}<{prev_start}")
        if idx > 0 and s_val < prev_end - 0.05:
            violations.append(f"scene[{idx}]:overlapping_start:{s_val}<{prev_end}")
        prev_start = s_val
        prev_end = e_val
        max_end = max(max_end, e_val)

        if not sp.get("actId") or not sp.get("shotScale") or not sp.get("storyboard"):
            violations.append(f"scene[{idx}]:missing_storyboard_fields")
        if sp.get("reelsSafeZone") != REELS_SAFE_ZONE:
            violations.append(f"scene[{idx}]:safe_zone_mismatch")
        max_rhythm = max(max_rhythm, int(sp.get("rhythmEpoch") or 0))

    if audio_dur > 0.0 and max_end > audio_dur + 0.5:
        violations.append(f"timeline_exceeds_audio:{max_end:.2f}>{audio_dur:.2f}")

    sfx_meta = props.get("masterSfxMeta") or {}
    if sfx_meta and sfx_meta.get("mode") not in (None, "disabled"):
        if not bool(sfx_meta.get("nonMelodicVerified", True)):
            violations.append("masterSfxMeta_nonMelodicVerified_false")
        peak_db = sfx_meta.get("peakDbfs")
        if peak_db is not None and float(peak_db) > -0.89:
            violations.append(f"masterSfxMeta_peak_exceeds_ceiling:{peak_db}")

    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "scenesCount": len(specs),
        "audioDurationSec": round(audio_dur, 3),
        "maxEndSec": round(max_end, 3),
        "rhythmEpochs": max_rhythm,
    }
