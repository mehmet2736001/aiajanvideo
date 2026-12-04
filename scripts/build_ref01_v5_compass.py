"""
Rehberim Kur'an — Pilot Video #1 (V5: Gerçek Mushaf Yönlü Kur'ân Nokta Pusulası) Üretim Hattı
=============================================================================================
Özellikler:
  - Saf Yön C arka plan (merkezdeki gereksiz 12 köşeli usturlap dairesi tamamen kaldırıldı).
  - Yerel salt-okunur 114 sûre / 6.236 âyet / 77.429 kelime külliyatından %100 doğrulanmış
    gerçek Mushaf koordinatları ve sûre:âyet:kelime metadata paketleri.
  - RTL Mushaf Kalibrasyonu: 2.55× makro zoom ile Fâtiha 1..7 tıklama -> %20 şeffaf kehribar
    çerçeve -> 8. nokta Bakara 2:1 (286 âyet poligonu) -> 114 sûre domino taraması.
  - Sıralı Sûre & Âyet Canlı Pusulası: Dünya (40 sûre, 115) -> Âhiret (43 sûre, 115),
    De ki (57 sûre, 332) -> Dediler (58 sûre, 332), Hz. Îsâ (25) -> Hz. Âdem (25),
    Şehr / Ay (6 sûre, 12).
  - Kilitli #0069 (10kalp · VA1-D2D65CDC) + kalıcı ham `faster_whisper` 0-eksik-kelime
    denetimi (`audit_tts_completeness_whisper`) + `-14.0 LUFS` melodisiz akustik master.
  - Şeffaf `Rehberim Kur'an` kapanış logosu.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.precision_sfx_synth import mix_narrated_hybrid_soundtrack  # noqa: E402
from core.quran_matrix_miner import (  # noqa: E402
    build_quran_harmony_blueprint,
    sync_blueprint_to_narration,
)
from core.voice_pipeline import (  # noqa: E402
    audit_tts_completeness_whisper,
    synthesize_and_align,
)

SLUG = "ref01-kuran-matematik-matrisi"
PROJECT_DIR = ROOT / "cache" / "projeler" / SLUG
V5_VOICE_DIR = PROJECT_DIR / "v5_ses"
LEAD_IN_SEC = 0.35

# %100 ikilemesiz, yutulmaz, canlı Turso/SQLite külliyat rakamlarıyla birebir uyumlu 9 satırlık senaryo
V5_SCRIPT_LINES: List[str] = [
    "Kur'ân'daki her bir kelimeyi eksiksiz saydık.",
    "Ekrandaki her nokta bir âyettir. Sağdan sola, ilk yedi nokta Fâtiha Sûresi; sekizinci nokta Bakara Sûresi ile başlar. Tam altı bin iki yüz otuz altı âyet.",
    "Dünya kelimesi kırk sûrede yüz on beş kez geçer. Âhiret kelimesi ise kırk üç sûrede yine tam yüz on beş kez geçer.",
    "De ki emri elli yedi sûrede üç yüz otuz iki kez; dediler ifadesi ise elli sekiz sûrede yine tam üç yüz otuz iki kez geçer.",
    "Hazreti Îsâ'nın ismi Kur'ân'da yirmi beş kez; Hazreti Âdem'in ismi de yine tam yirmi beş kez geçer.",
    "Ve Âl-i İmrân Sûresi şöyle bildirir: Allah nezdinde Îsâ'nın durumu, Âdem'in durumu gibidir.",
    "Tekil hâliyle ay kelimesi, altı sûrede tam on iki kez geçer.",
    "Tevbe Sûresi de bu hakikati mühürler: Allah katında ayların sayısı on ikidir.",
    "Nisâ Sûresi şu soruyla düşündürür: Hâlâ Kur'ân üzerinde gereği gibi düşünmeyecekler mi? Eğer o, Allah'tan başkası tarafından gelmiş olsaydı, onda birçok tutarsızlık bulurlardı.",
]


def _find_word_time(
    raw_words: List[Dict[str, Any]],
    substrings: List[str],
    min_t: float,
    max_t: float,
    use_end: bool = False,
) -> Optional[float]:
    for w in raw_words:
        st = float(w["s"])
        en = float(w["e"])
        if st < min_t - 0.15 or st > max_t + 0.15:
            continue
        norm = str(w["norm"])
        if any(sub in norm for sub in substrings):
            return en if use_end else st
    return None


def build_audio_and_props(reuse_voice: bool = False) -> Dict[str, Any]:
    PROJECT_DIR.mkdir(parents=True, exist_ok=True)
    V5_VOICE_DIR.mkdir(parents=True, exist_ok=True)
    voice_wav = V5_VOICE_DIR / "narration.wav"

    if reuse_voice and voice_wav.is_file():
        print(f"[SES] Mevcut V5 #0069 kaydı yeniden kullanılıyor: {voice_wav}")
        tts_meta = {"reused": True, "audio_path": str(voice_wav)}
    else:
        print("[SES] Kilitli #0069 (10kalp · VA1-D2D65CDC) ile V5 anlatım sentezleniyor...")
        tts_meta = synthesize_and_align(
            V5_SCRIPT_LINES,
            output_dir=str(V5_VOICE_DIR),
            voice_id="0069",
            grouping_mode="coherent_blocks",
            harmonize_acoustics=True,
        )
        # synthesize_and_align çıktısını standardize et
        gen_wav = Path(tts_meta["audio_path"])
        if gen_wav.resolve() != voice_wav.resolve():
            shutil.copy2(gen_wav, voice_wav)

    print("[DENETİM] Kalıcı ham `faster_whisper` 0-eksik-kelime denetimi çalışıyor...")
    audit = audit_tts_completeness_whisper(str(voice_wav), V5_SCRIPT_LINES, model_size="base", language="tr")
    audit_path = V5_VOICE_DIR / "whisper_audit_v5.json"
    audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"[DENETİM] Kapsama={audit['coverage']*100:.2f}% "
        f"({audit['matched_word_count']}/{audit['expected_word_count']}), "
        f"Eksik={audit['missing_tokens']}"
    )
    print(f"[DENETİM] Ham Transkript: {audit['raw_transcript']}")

    line_timings = audit["line_timings_raw"]
    raw_words = audit["raw_words"]

    # Kalibrasyon alt-anlarını ham Whisper akustik zamanlarına kilitle!
    l1_s = float(line_timings[1]["start"])
    l1_e = float(line_timings[1]["end"])
    t_yedi = _find_word_time(raw_words, ["ilk", "yedi"], l1_s, l1_e) or (l1_s + (l1_e - l1_s) * 0.22)
    t_fatiha = _find_word_time(raw_words, ["fatiha"], l1_s, l1_e) or (t_yedi + 0.95)
    t_sekiz = _find_word_time(raw_words, ["sekiz"], l1_s, l1_e) or (t_fatiha + 1.15)
    t_bakara = _find_word_time(raw_words, ["bakara"], l1_s, l1_e) or (t_sekiz + 0.60)
    t_tam6236 = _find_word_time(raw_words, ["tam", "alti"], max(t_bakara + 0.3, l1_s), l1_e) or (l1_e - 1.65)

    cal_sub_beats = {
        "fatihaClickStartSec": max(l1_s + 0.15, t_yedi - 0.10),
        "fatihaClickEndSec": max(t_yedi + 0.65, t_fatiha - 0.05),
        "fatihaBoxLockSec": max(t_yedi + 0.70, t_fatiha),
        "bakaraDot8Sec": max(t_fatiha + 0.70, t_sekiz),
        "bakaraPolygonSec": max(t_sekiz + 0.35, t_bakara),
        "allSurahsSweepStartSec": max(t_bakara + 0.65, t_tam6236),
    }

    # Çift 0, 1, 2 için ikinci kelimenin (Âhiret / Dediler / Âdem) başladığı kesin ham Whisper anı!
    l2_s, l2_e = float(line_timings[2]["start"]), float(line_timings[2]["end"])
    l3_s, l3_e = float(line_timings[3]["start"]), float(line_timings[3]["end"])
    l4_s, l4_e = float(line_timings[4]["start"]), float(line_timings[4]["end"])

    split_ahiret = _find_word_time(raw_words, ["ahiret"], l2_s + 1.0, l2_e)
    split_dediler = _find_word_time(raw_words, ["dediler"], l3_s + 1.0, l3_e)
    split_adem = _find_word_time(raw_words, ["adem"], l4_s + 1.0, l4_e)
    # "Hazreti Âdem" ifadesinde "Hazreti" kelimesi hemen öncesindeyse oradan başlat
    if split_adem is not None:
        t_hz2 = _find_word_time(raw_words, ["hazret", "hz"], max(l4_s + 1.5, split_adem - 1.2), split_adem)
        if t_hz2 is not None:
            split_adem = t_hz2

    print(
        f"[SENKRON] Kalibrasyon={cal_sub_beats} | "
        f"Sıralı Bölümler: Âhiret={split_ahiret}, Dediler={split_dediler}, Âdem={split_adem}"
    )

    # Blueprint üret (yerel 114 sûre / 6.236 âyet / 77.429 kelime külliyatı + İlmi Kalkan!)
    bp = build_quran_harmony_blueprint(slug=SLUG, use_live_turso=True)
    synced = sync_blueprint_to_narration(
        bp,
        line_timings,
        lead_in_sec=LEAD_IN_SEC,
        outro_duration_sec=4.8,
        audio_file="ses_hibrit_v5.wav",
        pair_split_secs=[split_ahiret, split_dediler, split_adem],
        calibration_sub_beats=cal_sub_beats,
    )

    # Melodisiz -14.0 LUFS hibrit akustik + #0069 ses masterı
    hybrid_wav = PROJECT_DIR / "ses_hibrit_v5.wav"
    mix_rep = mix_narrated_hybrid_soundtrack(
        synced,
        str(voice_wav),
        str(hybrid_wav),
        lead_in_sec=LEAD_IN_SEC,
        target_lufs=-14.0,
    )
    print(f"[MASTER] Hibrit ses masterı hazır: {json.dumps(mix_rep.get('mastering', {}), ensure_ascii=False)}")

    props_path = PROJECT_DIR / "props_v5.json"
    props_path.write_text(json.dumps(synced, ensure_ascii=False, indent=2), encoding="utf-8")
    # Ana props.json'ı da güncelle (Web Stüdyo & uyumluluk için)
    (PROJECT_DIR / "props.json").write_text(json.dumps(synced, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "props_path": str(props_path),
        "hybrid_wav": str(hybrid_wav),
        "voice_wav": str(voice_wav),
        "audit": {k: v for k, v in audit.items() if k != "raw_words"},
        "mix_report": mix_rep,
        "duration_sec": synced["timeline"]["totalDurationSec"],
        "cal_beats": synced["timeline"]["calibration"],
        "pair_windows": [
            {
                "id": p["id"],
                "l": [p["leftScanStartSec"], p["leftScanEndSec"]],
                "r": [p["rightScanStartSec"], p["rightScanEndSec"]],
                "imp": p["impactSec"],
            }
            for p in synced["timeline"]["pairs"]
        ],
    }


def _stage_render_public_dir(stage_dir: Path, hybrid_wav: Path) -> None:
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)
    # public/ (assets, fonts, sfx) içeriğini güvenli biçimde kopyala + ses_hibrit_v5.wav ekle
    pub_src = ROOT / "public"
    for item in pub_src.iterdir():
        dst = stage_dir / item.name
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)
    shutil.copy2(hybrid_wav, stage_dir / hybrid_wav.name)


def render_stills_or_video(props_path: Path, hybrid_wav: Path, *, mode: str = "stills") -> None:
    props = json.loads(props_path.read_text(encoding="utf-8"))
    tl = props["timeline"]
    fps = int(tl.get("fps", 30))
    stage_dir = PROJECT_DIR / "_render_public_v5"
    _stage_render_public_dir(stage_dir, hybrid_wav)

    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
    try:
        if mode == "stills":
            stills_dir = PROJECT_DIR / "v5_stills"
            stills_dir.mkdir(parents=True, exist_ok=True)
            cal = tl["calibration"]
            p0 = tl["pairs"][0]
            p2 = tl["pairs"][2]
            orb = tl["orbital"]
            outro = tl["outro"]

            shots = [
                ("01_fatiha_box_zoom.png", cal["fatihaBoxLockSec"] + 0.30),
                ("02_bakara_dot8_poly.png", cal["bakaraPolygonSec"] + 0.35),
                ("03_dunya_sequential_hud.png", p0["leftScanStartSec"] + (p0["leftScanEndSec"] - p0["leftScanStartSec"]) * 0.52),
                ("04_ahiret_sequential_hud.png", p0["rightScanStartSec"] + (p0["rightScanEndSec"] - p0["rightScanStartSec"]) * 0.55),
                ("05_dunya_ahiret_impact.png", p0["impactSec"] + 0.25),
                ("06_isa_adam_proof_3_59.png", p2["proofAyah"]["revealSec"] + 1.25),
                ("07_shahr12_compass_hud.png", orb["scanStartSec"] + (orb["scanEndSec"] - orb["scanStartSec"]) * 0.62),
                ("08_outro_logo_saf_yon_c.png", outro["lockSec"] + 0.90),
            ]
            for name, sec in shots:
                fr = max(0, int(round(sec * fps)))
                out_png = stills_dir / name
                cmd = [
                    npx_cmd, "remotion", "still",
                    "src/index.ts", "QuranDataArtVideo", str(out_png),
                    f"--frame={fr}",
                    f"--props={props_path}",
                    f"--public-dir={stage_dir}",
                    "--log=error",
                ]
                print(f"[STILL] {name} (t={sec:.2f}s / f={fr})...")
                subprocess.run(cmd, cwd=str(ROOT), check=True)
            print(f"[STILL] Tüm 8 kontrol karesi üretildi: {stills_dir}")
        else:
            out_mp4 = PROJECT_DIR / f"{SLUG}.mp4"
            cmd = [
                npx_cmd, "remotion", "render",
                "src/index.ts", "QuranDataArtVideo", str(out_mp4),
                f"--props={props_path}",
                f"--public-dir={stage_dir}",
                "--codec=h264",
                "--crf=18",
                "--audio-codec=aac",
                "--audio-bitrate=192k",
                "--concurrency=4",
            ]
            print(f"[RENDER] Full HD 1080×1920 30 FPS video render başlıyor -> {out_mp4}")
            subprocess.run(cmd, cwd=str(ROOT), check=True)

            # 48 karelik pano.jpg + outro_logo_check.png üret
            pano_jpg = PROJECT_DIR / "pano.jpg"
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-y", "-i", str(out_mp4),
                    "-vf", "fps=48/" + str(float(tl["totalDurationSec"])) + ",scale=270:480,tile=8x6",
                    "-frames:v", "1", "-q:v", "2", str(pano_jpg),
                ],
                check=True,
            )
            outro_png = PROJECT_DIR / "outro_logo_check.png"
            outro_t = float(tl["outro"]["lockSec"]) + 0.9
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-y", "-ss", f"{outro_t:.2f}",
                    "-i", str(out_mp4), "-frames:v", "1", str(outro_png),
                ],
                check=True,
            )
            print(f"[RENDER] Tamamlandı! MP4={out_mp4}, pano={pano_jpg}, outro={outro_png}")
    finally:
        if stage_dir.exists():
            shutil.rmtree(stage_dir, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["audio", "stills", "render", "all"], default="audio")
    parser.add_argument("--reuse-voice", action="store_true")
    args = parser.parse_args()

    if args.mode in ("audio", "all"):
        res = build_audio_and_props(reuse_voice=args.reuse_voice)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    props_path = PROJECT_DIR / "props_v5.json"
    hybrid_wav = PROJECT_DIR / "ses_hibrit_v5.wav"

    if args.mode in ("stills", "all"):
        render_stills_or_video(props_path, hybrid_wav, mode="stills")
    if args.mode in ("render", "all"):
        render_stills_or_video(props_path, hybrid_wav, mode="render")


if __name__ == "__main__":
    main()
