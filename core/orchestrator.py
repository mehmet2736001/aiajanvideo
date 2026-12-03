import colorsys
import json
import math
import os
import re
import secrets
import shutil
import stat
import subprocess
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from core.auto_cleanup import clean_temp_artifacts
from core.production_tracker import tracker
from core.quran_verse_service import (
    SURAH_NAMES,
    _SURAH_ALIASES,
    _norm_tr,
    enrich_scene_quote,
    upper_tr_turkish,
)
from core.utils import (
    BASE_DIR,
    CACHE_PROJECTS_DIR,
    CACHE_STAGE_DIR,
    InvalidSlugError,
    atomic_write_json,
    fold_tr_lower,
    read_json,
    safe_join,
    validate_slug,
)

BRAIN_DIR = os.path.join(BASE_DIR, "brain")
PRODUCTION_OUT = CACHE_PROJECTS_DIR
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
RENDER_STAGE_DIR = CACHE_STAGE_DIR
VISUAL_REGISTRY_PATH = os.path.join(BRAIN_DIR, "used_visual_registry.json")

GENERIC_ENTRY = "src/index.ts"
GENERIC_COMPOSITION = "TefekkurVideo"
RENDER_TIMEOUT_SEC = 30 * 60
DEFAULT_REMOTION_TIMEOUT_FLAG = "--timeout=60000"
_SAFE_COMPOSITION_RE = re.compile(r"^[A-Za-z0-9_.-]+$")

_history_lock = threading.Lock()
_registry_lock = threading.Lock()
_PROGRESS_RE = re.compile(r"Rendered\s+(\d+)\s*/\s*(\d+)")

# 16 Benzersiz Prosedürel Gökyüzü Shader Modu
SKY_MODES = [
    "nebula_swirl",
    "aurora_curtains",
    "sunset_stratosphere",
    "eclipse_corona",
    "sacred_muqarnas_dome",
    "storm_vortex_clouds",
    "deep_ocean_abyss",
    "milkyway_arch",
    "golden_dawn_burst",
    "desert_twilight_haze",
    "emerald_rawda_glow",
    "rain_night_reflection",
    "cosmic_spiral_arms",
    "amber_lantern_warmth",
    "crystalline_prism_sky",
    "zenith_noor_pillar",
]

# 16 Benzersiz Prosedürel Ufuk & Mimari Dünya Modu
WORLD_MODES = [
    "medina_mudbrick_alleys",
    "desert_dune_caravan",
    "ottoman_mosque_silhouette",
    "islamic_arched_colonnade",
    "fortress_citadel_walls",
    "misty_mountain_fjord",
    "moonlit_sea_waves",
    "cypress_and_olive_grove",
    "canyon_gorge_cliffs",
    "hanging_bazaar_lanterns",
    "celestial_cloud_sea",
    "ancient_stone_bridge",
    "cave_of_contemplation",
    "terraced_sanctuary_steps",
    "reed_lake_shore",
    "pure_cosmic_void",
]

# 24 Benzersiz 2D Canvas Kinetik Merkez İllüstrasyon Modu (Eski hazır bileşenler tamamen kaldırıldı)
ILLUSTRATION_MODES = [
    "fortress_shield_aura",
    "whisper_shadow_dissolve",
    "sovereign_crown_seal",
    "mihrab_portal_opening",
    "luminous_dhikr_heart",
    "flowing_sand_hourglass",
    "sinking_horizon_sun",
    "equilibrium_scales",
    "qibla_navigation_rose",
    "spiral_galaxy_creation",
    "tuba_tree_of_light",
    "mercy_water_drop_ripples",
    "swaying_oil_kandil",
    "open_mushaf_light",
    "crescent_and_green_dome",
    "shattering_chains",
    "acoustic_echo_waves",
    "rising_prayer_streams",
    "eye_of_insight_lens",
    "straight_path_bridge",
    "eclipse_breakthrough",
    "celestial_orbit_harmony",
    "blooming_lotus_of_peace",
    "procedural_shamsa_medallion",
]

from core.visual_skills_library import (
    CAMERA_MODES,
    PARTICLE_MODES,
)


class ProductionError(RuntimeError):
    pass


def _normalize_remotion_cli_path(path_value: str) -> str:
    """Remotion CLI argümanları için Windows yollarını ileri eğik çizgiye normalize eder."""
    if not isinstance(path_value, str):
        raise ProductionError("Remotion dosya yolu metin olmalıdır.")
    cleaned = path_value.strip()
    if not cleaned:
        raise ProductionError("Remotion dosya yolu boş olamaz.")
    if any(ch in cleaned for ch in ("\x00", "\n", "\r")):
        raise ProductionError("Remotion dosya yolu geçersiz kontrol karakteri içeriyor.")
    is_unc = cleaned.startswith("\\\\") or cleaned.startswith("//")
    slashed = cleaned.replace("\\", "/")
    collapsed = re.sub(r"/+", "/", slashed.lstrip("/"))
    if is_unc:
        return "//" + collapsed
    return ("/" + collapsed) if slashed.startswith("/") else collapsed


def validate_render_props_file(
    props_file: str,
    *,
    require_generic_contract: bool = False,
) -> Dict[str, Any]:
    """Remotion `--props` JSON dosyasının okunabilirliğini ve dikey render şemasını doğrular."""
    norm_props = _normalize_remotion_cli_path(props_file)
    if not os.path.isfile(props_file):
        raise ProductionError(f"Render props JSON bulunamadı: {norm_props}")
    try:
        with open(props_file, "r", encoding="utf-8-sig") as pf:
            data = json.load(pf)
    except (OSError, ValueError) as exc:
        raise ProductionError(f"Render props JSON okunamadı ({norm_props}): {exc}") from exc
    if not isinstance(data, dict):
        raise ProductionError(f"Render props JSON nesne (dict) olmalıdır: {norm_props}")

    slug = str(data.get("slug") or "").strip()
    if not slug:
        raise ProductionError(f"Render props içinde geçerli `slug` eksik: {norm_props}")
    try:
        validate_slug(slug)
    except InvalidSlugError as exc:
        raise ProductionError(f"Render props içinde geçersiz `slug`: {slug}") from exc

    dur = data.get("audioDurationSec")
    if (
        isinstance(dur, bool)
        or not isinstance(dur, (int, float))
        or not math.isfinite(float(dur))
        or float(dur) <= 0.0
    ):
        raise ProductionError(f"Render props `audioDurationSec` pozitif sonlu sayı olmalıdır: {dur!r}")

    if require_generic_contract:
        audio_rel = str(data.get("audioFile") or "").strip()
        if not audio_rel or any(ch in audio_rel for ch in ("\x00", "\n", "\r")):
            raise ProductionError("Render props `audioFile` geçersiz veya boş.")

    if require_generic_contract or "sceneSpecs" in data:
        specs = data.get("sceneSpecs")
        if not isinstance(specs, list) or not specs:
            raise ProductionError("Render props `sceneSpecs` boş olmayan bir liste olmalıdır.")
        for idx, sp in enumerate(specs):
            if not isinstance(sp, dict):
                raise ProductionError(f"Render props `sceneSpecs[{idx}]` nesne olmalıdır.")
            s0 = sp.get("startSec")
            s1 = sp.get("endSec")
            if (
                isinstance(s0, bool)
                or isinstance(s1, bool)
                or not isinstance(s0, (int, float))
                or not isinstance(s1, (int, float))
                or not math.isfinite(float(s0))
                or not math.isfinite(float(s1))
                or float(s1) <= float(s0)
            ):
                raise ProductionError(f"Render props `sceneSpecs[{idx}]` geçersiz zaman aralığına sahip.")

    return data


def build_remotion_render_command(
    npx_path: str,
    entry: str,
    composition: str,
    out_path: str,
    props_file: Optional[str] = None,
    *,
    concurrency: int = 2,
    timeout_ms: int = 60000,
    public_dir: Optional[str] = None,
) -> List[str]:
    """Windows yol kaçışı ve güvenli bayraklarla Remotion render komut listesi oluşturur."""
    npx_clean = _normalize_remotion_cli_path(npx_path) if os.sep in npx_path or "/" in npx_path else str(npx_path or "").strip()
    if not npx_clean or any(ch in npx_clean for ch in ("\x00", "\n", "\r")):
        raise ProductionError("Geçersiz `npx` çalıştırılabilir yolu.")
    entry_clean = _normalize_remotion_cli_path(entry)
    comp_clean = str(composition or "").strip()
    if not comp_clean or not _SAFE_COMPOSITION_RE.match(comp_clean):
        raise ProductionError(f"Geçersiz Remotion kompozisyon kimliği: {composition!r}")
    out_clean = _normalize_remotion_cli_path(out_path)
    conc = max(1, int(concurrency))
    t_ms = max(1000, int(timeout_ms))
    timeout_flag = DEFAULT_REMOTION_TIMEOUT_FLAG if t_ms == 60000 else f"--timeout={t_ms}"
    cmd = [
        npx_clean,
        "remotion",
        "render",
        entry_clean,
        comp_clean,
        out_clean,
        f"--concurrency={conc}",
        timeout_flag,
    ]
    if public_dir is not None:
        cmd.append(f"--public-dir={_normalize_remotion_cli_path(public_dir)}")
    if props_file is not None:
        cmd.append(f"--props={_normalize_remotion_cli_path(props_file)}")
    return cmd


def _terminate_render_process(proc: Any) -> None:
    """Timeout/iptal durumunda Windows alt süreç ağacı dahil Remotion sürecini temizler."""
    pid = getattr(proc, "pid", None)
    if os.name == "nt" and isinstance(pid, int) and pid > 0:
        try:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        if proc.poll() is None:
            proc.kill()
    except OSError:
        pass


def _write_render_error_log(
    out_path: str,
    *,
    entry: str,
    composition: str,
    timed_out: bool,
    return_code: Optional[int],
    tail: List[str],
) -> Optional[str]:
    """Başarısız/zaman aşımlı render sonrası teşhis için `render_error.log` kaydı tutar."""
    try:
        out_dir = os.path.dirname(os.path.abspath(out_path))
        os.makedirs(out_dir, exist_ok=True)
        log_path = os.path.join(out_dir, "render_error.log")
        lines = [
            f"timestamp={datetime.now().isoformat()}",
            f"status={'TIMEOUT' if timed_out else 'FAILED'}",
            f"entry={_normalize_remotion_cli_path(entry)}",
            f"composition={composition}",
            f"return_code={return_code}",
            "--- tail ---",
            *[ln for ln in tail[-30:] if ln],
        ]
        with open(log_path, "w", encoding="utf-8") as lf:
            lf.write("\n".join(lines) + "\n")
        return log_path
    except OSError:
        return None


def resolve_render_target(project_slug: str, comp_id: Optional[str] = None) -> Dict[str, Any]:
    """Slug için hangi Remotion giriş dosyası/kompozisyonunun render edileceğini belirler."""
    validate_slug(project_slug)
    custom_index = os.path.join("src", project_slug, "index.ts")
    custom_video = os.path.join(BASE_DIR, "src", project_slug, "Video.tsx")
    if os.path.exists(os.path.join(BASE_DIR, custom_index)):
        comp = comp_id
        if not comp and os.path.exists(custom_video):
            try:
                with open(custom_video, "r", encoding="utf-8") as vf:
                    m = re.search(r'<Composition\s+id=["\']([^"\']+)["\']', vf.read())
                    comp = m.group(1) if m else None
            except OSError:
                pass
        if not comp:
            raise ProductionError(f"{custom_index} içinde <Composition id=...> bulunamadı.")
        return {"entry": _normalize_remotion_cli_path(custom_index), "composition": comp, "generic": False}
    return {"entry": GENERIC_ENTRY, "composition": comp_id or GENERIC_COMPOSITION, "generic": True}


def _link_or_copy_dir(src_dir: str, dst_dir: str) -> str:
    """Klasörü ek kopya maliyetine girmeden junction/symlink ile bağlar; izin yoksa kopyalar."""
    abs_src = os.path.abspath(src_dir)
    abs_dst = os.path.abspath(dst_dir)
    if os.name == "nt":
        res = subprocess.run(
            ["cmd", "/c", "mklink", "/J", abs_dst, abs_src],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if res.returncode == 0 and os.path.isdir(abs_dst):
            return "junction"
    else:
        try:
            os.symlink(abs_src, abs_dst, target_is_directory=True)
            return "symlink"
        except OSError:
            pass
    shutil.copytree(abs_src, abs_dst, dirs_exist_ok=True)
    return "copy"


def _cleanup_remotion_public_stage(stage_info: Optional[Dict[str, Any]]) -> None:
    """Geçici `--public-dir` sahneleme dizinini hedef `public/` veya `cache/projeler/` dosyalarına dokunmadan temizler."""
    if not stage_info:
        return
    stage_dir = stage_info.get("dir")
    for path, kind in reversed(stage_info.get("records") or []):
        try:
            if not os.path.lexists(path):
                continue
            if kind == "symlink" or os.path.islink(path):
                os.unlink(path)
            elif kind == "junction":
                os.rmdir(path)
            elif kind == "file":
                os.remove(path)
            elif kind == "copy":
                is_reparse = False
                if os.name == "nt":
                    try:
                        attrs = getattr(os.lstat(path), "st_file_attributes", 0)
                        is_reparse = bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
                    except OSError:
                        is_reparse = True
                if is_reparse or os.path.islink(path):
                    os.rmdir(path)
                else:
                    shutil.rmtree(path, ignore_errors=True)
        except OSError:
            pass
    if stage_dir and os.path.isdir(stage_dir):
        try:
            os.rmdir(stage_dir)
        except OSError:
            pass


def _prepare_remotion_public_stage(project_dir: Optional[str], stage_slug: Optional[str]) -> Optional[Dict[str, Any]]:
    """`public/` çekirdek varlıklarını ve `cache/projeler/<slug>` medyasını render süresince birleştirir."""
    if not project_dir or not stage_slug or not os.path.isdir(project_dir):
        return None
    os.makedirs(RENDER_STAGE_DIR, exist_ok=True)
    stage_name = f"{stage_slug}_{os.getpid()}_{secrets.token_hex(4)}"
    stage_dir = safe_join(RENDER_STAGE_DIR, stage_name)
    os.makedirs(stage_dir, exist_ok=True)
    records: List[Any] = []
    stage_info: Dict[str, Any] = {"dir": stage_dir, "records": records}
    try:
        if os.path.isdir(PUBLIC_DIR):
            for name in sorted(os.listdir(PUBLIC_DIR)):
                src_entry = os.path.join(PUBLIC_DIR, name)
                dst_entry = os.path.join(stage_dir, name)
                if os.path.isdir(src_entry):
                    kind = _link_or_copy_dir(src_entry, dst_entry)
                    records.append((dst_entry, kind))
                elif os.path.isfile(src_entry):
                    shutil.copy2(src_entry, dst_entry)
                    records.append((dst_entry, "file"))
        slug_dst = safe_join(stage_dir, stage_slug)
        if not os.path.lexists(slug_dst):
            kind = _link_or_copy_dir(project_dir, slug_dst)
            records.append((slug_dst, kind))
        return stage_info
    except Exception:
        _cleanup_remotion_public_stage(stage_info)
        raise


def _render(
    entry: str,
    composition: str,
    out_path: str,
    props_file: Optional[str],
    *,
    stage_project_dir: Optional[str] = None,
    stage_slug: Optional[str] = None,
) -> None:
    npx = shutil.which("npx.cmd" if os.name == "nt" else "npx")
    if not npx:
        raise ProductionError("npx bulunamadı. Node.js kurulu ve PATH'te olmalı (npm install de çalıştırılmış olmalı).")
    if not os.path.isdir(os.path.join(BASE_DIR, "node_modules")):
        raise ProductionError("node_modules yok. Önce proje klasöründe `npm install` çalıştırın.")
    if props_file is not None:
        validate_render_props_file(props_file, require_generic_contract=False)

    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    err_log_path = os.path.join(out_dir, "render_error.log")
    stage_info = _prepare_remotion_public_stage(stage_project_dir, stage_slug)
    try:
        cmd = build_remotion_render_command(
            npx,
            entry,
            composition,
            out_path,
            props_file,
            public_dir=stage_info["dir"] if stage_info else None,
        )

        proc = subprocess.Popen(
            cmd, cwd=BASE_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
        )
        deadline = time.time() + RENDER_TIMEOUT_SEC
        timed_out = threading.Event()

        def _on_timeout() -> None:
            timed_out.set()
            _terminate_render_process(proc)

        watchdog = threading.Timer(RENDER_TIMEOUT_SEC, _on_timeout)
        watchdog.daemon = True
        watchdog.start()

        tail: List[str] = []
        last_pct = -1
        rc: Optional[int] = None
        try:
            assert proc.stdout is not None
            for chunk in iter(lambda: proc.stdout.readline(), ""):
                tail = (tail + [chunk.rstrip()])[-30:]
                for m in _PROGRESS_RE.finditer(chunk):
                    done, total = int(m.group(1)), max(1, int(m.group(2)))
                    pct = 65 + int(20 * done / total)
                    if pct != last_pct:
                        last_pct = pct
                        with tracker._lock:
                            tracker.progress_percent = pct
                            tracker.step_detail = f"Render: {done}/{total} kare"
                if time.time() > deadline:
                    _on_timeout()
                    break
            rc = proc.wait()
        finally:
            watchdog.cancel()
            if proc.stdout is not None:
                try:
                    proc.stdout.close()
                except OSError:
                    pass
            if proc.poll() is None:
                _terminate_render_process(proc)
    finally:
        _cleanup_remotion_public_stage(stage_info)

    if timed_out.is_set():
        saved_log = _write_render_error_log(
            out_path, entry=entry, composition=composition, timed_out=True, return_code=rc, tail=tail
        )
        suffix = f" (log: {saved_log})" if saved_log else ""
        raise ProductionError(f"Render {RENDER_TIMEOUT_SEC // 60} dakikayı aştı ve durduruldu.{suffix}")
    if rc != 0:
        saved_log = _write_render_error_log(
            out_path, entry=entry, composition=composition, timed_out=False, return_code=rc, tail=tail
        )
        log_note = f"\n[render_error.log: {saved_log}]" if saved_log else ""
        raise ProductionError("Remotion render başarısız:\n" + "\n".join(tail[-8:]) + log_note)
    if not os.path.exists(out_path):
        raise ProductionError("Render bitti ama çıktı dosyası oluşmadı.")
    if os.path.exists(err_log_path):
        try:
            os.remove(err_log_path)
        except OSError:
            pass


def _remux_direct_audio(final_mp4: str, audio_path: str) -> None:
    """
    Siteden gelen saf `.wav`/`.mp3` sesini Chromium WebAudio mikserine veya ek ses
    efektine uğratmadan tek geçişte doğrudan MP4 içine yerleştirir (`-c:v copy`).
    """
    if not os.path.isfile(final_mp4) or not os.path.isfile(audio_path):
        return
    tmp_mp4 = final_mp4 + ".remux_tmp.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-i", final_mp4,
        "-i", audio_path,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "320k",
        "-movflags", "+faststart",
        tmp_mp4,
    ]
    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=120)
    except subprocess.TimeoutExpired:
        print(f"   ⚠ _remux_direct_audio zaman aşımına uğradı (120s): {final_mp4}")
        res = None
    if res and res.returncode == 0 and os.path.isfile(tmp_mp4) and os.path.getsize(tmp_mp4) > 0:
        os.replace(tmp_mp4, final_mp4)
    else:
        if res and res.returncode != 0:
            err_tail = (res.stderr or b"").decode("utf-8", errors="ignore").strip()[-240:]
            print(f"   ⚠ _remux_direct_audio FFmpeg hatası ({res.returncode}): {err_tail}")
        if os.path.exists(tmp_mp4):
            try:
                os.remove(tmp_mp4)
            except OSError:
                pass


def _master_final_mp4_audio_reels(
    final_mp4: str,
    *,
    target_lufs: float = -14.0,
    true_peak_db: float = -1.0,
    lra: float = 7.0,
) -> Optional[Dict[str, float]]:
    """
    Final MP4 ses kanalını video akışını yeniden kodlamadan (`-c:v copy`) 2 geçişli
    doğrusal EBU R128 (`linear=true`) mastering ile Reels/Shorts yayın standardına
    (`-14.0 LUFS`, True Peak `-1.0 dBFS`) taşır; dinamik oran ve SFX ducking korunur.
    """
    if not os.path.isfile(final_mp4):
        return None
    # 1. Geçiş: EBU R128 ölçümü
    measure_cmd = [
        "ffmpeg", "-hide_banner", "-i", final_mp4,
        "-af", f"loudnorm=I={target_lufs:.1f}:TP={true_peak_db:.1f}:LRA={lra:.1f}:print_format=json",
        "-f", "null", "-",
    ]
    try:
        m_res = subprocess.run(
            measure_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60
        )
    except Exception:
        return None
    if m_res.returncode != 0:
        return None

    stderr_txt = (m_res.stderr or b"").decode("utf-8", errors="ignore")
    j_start = stderr_txt.rfind("{")
    j_end = stderr_txt.rfind("}")
    if j_start < 0 or j_end <= j_start:
        return None
    try:
        stats = json.loads(stderr_txt[j_start : j_end + 1])
        in_i = float(stats["input_i"])
        in_tp = float(stats["input_tp"])
        in_lra = float(stats["input_lra"])
        in_thresh = float(stats["input_thresh"])
        offset = float(stats["target_offset"])
    except Exception:
        return None

    if not math.isfinite(in_i) or in_i < -60.0:
        return None
    # Zaten hedef aralığındaysa (+/-0.5 LU ve tepe tavanın altındaysa) gereksiz yeniden kodlama yapma
    if abs(in_i - target_lufs) <= 0.5 and in_tp <= true_peak_db + 0.15:
        return {
            "before_lufs": round(in_i, 2),
            "before_tp_dbfs": round(in_tp, 2),
            "after_lufs": round(in_i, 2),
            "after_tp_dbfs": round(in_tp, 2),
            "applied": 0.0,
        }

    # 2. Geçiş: Doğrusal EBU R128 + kayıpsız video kopyası (`-c:v copy`)
    tmp_mp4 = final_mp4 + ".reels_master_tmp.mp4"
    af_pass2 = (
        f"loudnorm=I={target_lufs:.1f}:TP={true_peak_db:.1f}:LRA={lra:.1f}"
        f":measured_I={in_i:.2f}:measured_LRA={in_lra:.2f}"
        f":measured_TP={in_tp:.2f}:measured_thresh={in_thresh:.2f}"
        f":offset={offset:.2f}:linear=true:print_format=json"
    )
    apply_cmd = [
        "ffmpeg", "-y", "-hide_banner",
        "-i", final_mp4,
        "-map", "0:v:0",
        "-map", "0:a:0",
        "-c:v", "copy",
        "-af", af_pass2,
        "-c:a", "aac",
        "-b:a", "320k",
        "-ar", "48000",
        "-movflags", "+faststart",
        tmp_mp4,
    ]
    try:
        a_res = subprocess.run(
            apply_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=120
        )
    except Exception:
        a_res = None

    if a_res and a_res.returncode == 0 and os.path.isfile(tmp_mp4) and os.path.getsize(tmp_mp4) > 0:
        os.replace(tmp_mp4, final_mp4)
        out_txt = (a_res.stderr or b"").decode("utf-8", errors="ignore")
        oj_s, oj_e = out_txt.rfind("{"), out_txt.rfind("}")
        out_i, out_tp = target_lufs, true_peak_db
        if oj_s >= 0 and oj_e > oj_s:
            try:
                ost = json.loads(out_txt[oj_s : oj_e + 1])
                out_i = float(ost.get("output_i", target_lufs))
                out_tp = float(ost.get("output_tp", true_peak_db))
            except Exception:
                pass
        return {
            "before_lufs": round(in_i, 2),
            "before_tp_dbfs": round(in_tp, 2),
            "after_lufs": round(out_i, 2),
            "after_tp_dbfs": round(out_tp, 2),
            "applied": 1.0,
        }

    if os.path.exists(tmp_mp4):
        try:
            os.remove(tmp_mp4)
        except OSError:
            pass
    return None


def infer_character_action(line: str) -> str:
    """Metindeki anahtar kelimelere göre en uygun insani beden dili eylemini türetir."""
    l = fold_tr_lower(line)
    if any(k in l for k in ["secde", "seccade", "alın", "namaz", "en yakın", "toprak", "teslimiyet"]):
        return "secde"
    if any(k in l for k in ["tövbe", "nedamet", "gözyaşı", "ağla", "diz çök", "kırık", "mahcup"]):
        return "kneel_repentance"
    if any(k in l for k in ["dua", "yalvar", "münacat", "niyaz", "ya rab", "allah'ım", "elleri"]):
        return "pray_hands"
    if any(k in l for k in ["baş", "sıkış", "keder", "pişman", "feryat", "çaresiz", "daral", "kor"]):
        return "clutch_head"
    if any(k in l for k in ["göz", "uyan", "sabah", "rüya", "gaflet", "kalk"]):
        return "rub_eyes"
    if any(k in l for k in ["şok", "dehşet", "korku", "titre", "ağız", "kıyamet", "siren", "panik"]):
        return "cover_mouth"
    if any(k in l for k in ["perde", "uzan", "pencere", "kapı", "dokun", "arala"]):
        return "reach"
    if any(k in l for k in ["sema", "gökyüzü", "yıldız", "kâinat", "ufuk", "güneş", "hayran", "nizam"]):
        return "look_up_awe"
    if any(k in l for k in ["boyun", "mahzun", "eğil", "yalnız", "aciz"]):
        return "bow_head"
    if any(k in l for k in ["şükür", "kurtuluş", "el salla", "tebessüm", "nur", "ferah", "aydınlık"]):
        return "wave_gratitude"
    if any(k in l for k in ["yürü", "adım", "yol", "sokak", "koş"]):
        return "walk"
    if any(k in l for k in ["tefekkür", "düşün", "ağır", "sessiz", "zaman", "akıp"]):
        return "walk_slow"
    return "walk"


def _build_all_surah_names_pattern() -> str:
    tokens = {
        fold_tr_lower(name)
        for name in SURAH_NAMES[1:]
        if name and len(name.strip()) >= 2
    }
    for alias in _SURAH_ALIASES.keys():
        clean = fold_tr_lower(alias).strip()
        if len(clean) >= 3:
            tokens.add(clean)
    # Tireli / kesmeli klasik yazımlar dahil
    tokens.update({
        "âl-i imrân", "al-i imran", "en'âm", "a'râf", "ra'd", "mü'minûn",
        "mü'min", "cum'a", "a'lâ", "fâtiha", "fatiha", "ankebût", "ankebut",
        "zümer", "zumer", "mülk", "mulk", "ihlas", "ihlâs", "nâs", "nas",
        "hûd", "hud", "nûr", "nur", "tûr", "tur", "kâf", "kaf", "sâd", "sad",
        "rûm", "rum", "tîn", "tin", "fîl", "fil", "cin", "hac", "asr", "saf",
    })
    ordered = sorted(tokens, key=len, reverse=True)
    return r"\b(" + "|".join(re.escape(t) for t in ordered) + r")\b"


_SURAH_NAMES_PATTERN = _build_all_surah_names_pattern()


_TR_ORDINAL_AYAH_MAP: Dict[str, int] = {
    "birinci": 1,
    "ilk": 1,
    "ikinci": 2,
    "üçüncü": 3,
    "ucuncu": 3,
    "dördüncü": 4,
    "dorduncu": 4,
    "beşinci": 5,
    "besinci": 5,
    "altıncı": 6,
    "altinci": 6,
    "yedinci": 7,
    "sekizinci": 8,
    "dokuzuncu": 9,
    "onuncu": 10,
}
_TR_ORDINAL_PATTERN = "|".join(sorted(_TR_ORDINAL_AYAH_MAP.keys(), key=len, reverse=True))


def _extract_ordinal_or_num_ayah(text_low: str) -> Optional[int]:
    """'beşinci âyet', '3. âyet' gibi ifadelerden âyet numarasını (1..286) çözer."""
    m_num = re.search(r"\b(\d{1,3})\s*\.?\s*(?:âyet|ayet)", text_low)
    if m_num:
        val = int(m_num.group(1))
        if 1 <= val <= 286:
            return val
    m_ord = re.search(rf"\b({_TR_ORDINAL_PATTERN})\s+(?:âyet|ayet)", text_low)
    if m_ord:
        return _TR_ORDINAL_AYAH_MAP.get(m_ord.group(1))
    return None


def _normalize_surah_label(raw_name: str) -> str:
    norm_key = _norm_tr(raw_name)
    surah_no = _SURAH_ALIASES.get(norm_key)
    if surah_no and 1 <= surah_no < len(SURAH_NAMES):
        return upper_tr_turkish(SURAH_NAMES[surah_no])
    return upper_tr_turkish(fold_tr_lower(raw_name))


def detect_quote_and_source(line: str, project_title: str = "") -> Dict[str, Any]:
    """Satırda Ayet veya Hadis-i Şerif alıntısı olup olmadığını ve kaynağını tam kelime sınırlarıyla tespit eder."""
    l = fold_tr_lower(line)
    t_low = fold_tr_lower(project_title)
    source = ""
    is_hadith = False
    is_verse = False

    # 1. Proje başlığında açık sûre adı varsa yakala (örn: "Nas Suresi: Vesveseden Huzura")
    title_surah = ""
    m_title = re.search(_SURAH_NAMES_PATTERN + r"\s*(?:sûresi|suresi)?", t_low)
    if m_title and ("sure" in t_low or "sûre" in t_low or m_title.group(1) in ("nas", "nâs", "felak", "ihlas", "ihlâs", "asr", "kevser", "mülk", "yasin", "yâsîn", "fetih", "kehf", "duha", "duhâ", "inşirâh", "zilzâl", "hadîd", "hadid", "zâriyât", "zariyat", "hûd", "hud")):
        title_surah = f"{_normalize_surah_label(m_title.group(1))} SÛRESİ"

    # 2. Hadis kaynakları (kelime sınırlarıyla)
    for src_key, src_label in [
        ("tirmizî", "TİRMİZÎ"),
        ("tirmizi", "TİRMİZÎ"),
        ("buhârî", "BUHÂRÎ"),
        ("buhari", "BUHÂRÎ"),
        ("müslim", "MÜSLİM"),
        ("ebû dâvûd", "EBÛ DÂVÛD"),
        ("ibn mâce", "İBN MÂCE"),
        ("riyâzü's-sâlihîn", "RİYÂZÜ'S-SÂLİHÎN"),
        ("hadis-i şerif", "HADİS-İ ŞERİF"),
    ]:
        if src_key in l:
            is_hadith = True
            source = src_label
            break

    # 3. Satır içinde açık "Sûre 17:1", "Bakara Sûresi'nde (2:255)", "İnşirâh Sûresi'nin beşinci âyeti" veya "Sûresi 34"
    m_sure_colon = re.search(
        _SURAH_NAMES_PATTERN + r"\s*(?:sûresi|suresi)?(?:'[a-zçğıöşüâîû]+)?[,\s()]*(?:\d{1,3})\s*[:/]\s*(\d{1,3})\b",
        l,
    )
    if m_sure_colon:
        is_verse = True
        s_name = _normalize_surah_label(m_sure_colon.group(1))
        source = f"{s_name} SÛRESİ · {m_sure_colon.group(2)}"
    else:
        m_sure_explicit = re.search(
            _SURAH_NAMES_PATTERN
            + rf"\s*(?:sûresi|suresi)(?:'[a-zçğıöşüâîû]+)?(?:[,\s]*(?:(\d{{1,3}})|({_TR_ORDINAL_PATTERN})))?",
            l,
        )
        if m_sure_explicit:
            is_verse = True
            s_name = _normalize_surah_label(m_sure_explicit.group(1))
            s_num = m_sure_explicit.group(2)
            s_ord = m_sure_explicit.group(3)
            resolved_a = int(s_num) if s_num else (_TR_ORDINAL_AYAH_MAP.get(s_ord) if s_ord else _extract_ordinal_or_num_ayah(l))
            source = f"{s_name} SÛRESİ · {resolved_a}" if resolved_a else f"{s_name} SÛRESİ"
        else:
            # "Bakara 186", "Zümer 53", "İnşirâh beşinci âyet" (sûresi kelimesi olmadan doğrudan sûre + numara/sıra)
            m_sure_short = re.search(
                _SURAH_NAMES_PATTERN
                + rf"\s+(?:(\d{{1,3}})\b|({_TR_ORDINAL_PATTERN})\s+(?:âyet|ayet))",
                l,
            )
            if m_sure_short:
                s_num_s = m_sure_short.group(2)
                s_ord_s = m_sure_short.group(3)
                cand_a = int(s_num_s) if s_num_s else _TR_ORDINAL_AYAH_MAP.get(s_ord_s or "")
                if cand_a and 1 <= cand_a <= 286:
                    is_verse = True
                    s_name = _normalize_surah_label(m_sure_short.group(1))
                    source = f"{s_name} SÛRESİ · {cand_a}"

    # 4. Doğrudan ayet meali kalıpları
    if not is_verse and any(
        k in l
        for k in [
            "âyet-i kerîme",
            "ayet-i kerime",
            "buyuruyor ki",
            "kur'ân'da",
            "kur'an'da",
            "de ki, sığınırım",
            "de ki: sığınırım",
            "emrolunduğun gibi dosdoğru ol",
            "insanların meliki",
            "insanların ilahı",
            "insanların ilâhı",
            "vesvesecinin şerrinden",
            "o allah birdir",
            "o allah tektir",
            "allah ahad",
            "allah samed",
            "samed'dir",
            "sameddir",
            "hiçbir şeye muhtaç olmayan",
            "doğmamıştır",
            "doğurulmamıştır",
            "doğurulmamış",
            "doğmamış ve doğurmamıştır",
            "doğurmamıştır ve doğrulmamıştır",
            "eşi ve benzeri yoktur",
            "dengi bulunmayan",
            "hiçbir dengi yoktur",
        ]
    ):
        is_verse = True
        source = source or title_surah or "KUR'ÂN-I KERÎM"

    if not is_verse and not is_hadith:
        from core.quran_verse_service import match_verse_phrase_ref

        phrase_ref = match_verse_phrase_ref(line)
        if phrase_ref:
            s_no, a_no = phrase_ref
            is_verse = True
            s_label = _normalize_surah_label(SURAH_NAMES[s_no])
            source = source or f"{s_label} SÛRESİ · {a_no}"

    if not is_hadith and not is_verse:
        if any(
            k in l
            for k in [
                "buyurdu ki",
                "buyurmuştur",
                "aleyhissalâtü vesselâm buyurdu",
                "sallallâhu aleyhi ve sellem buyurdu",
            ]
        ):
            is_hadith = True
            source = "HADİS-İ ŞERİF"

    is_quote = is_hadith or is_verse
    badge = "✦ ÂYET-İ KERÎME ✦" if is_verse else ("✦ HADİS-İ ŞERİF ✦" if is_hadith else "")
    return {
        "isQuote": is_quote,
        "quoteType": "verse" if is_verse else ("hadith" if is_hadith else None),
        "quoteSource": source,
        "quoteBadge": badge,
    }


def _hsl_to_hex(h_deg: float, s_pct: float, l_pct: float) -> str:
    """HSL (0..360, 0..100, 0..100) değerini #RRGGBB hex dizgesine çevirir."""
    h = (h_deg % 360.0) / 360.0
    s = max(0.0, min(1.0, s_pct / 100.0))
    l = max(0.0, min(1.0, l_pct / 100.0))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return f"#{int(round(r * 255)):02X}{int(round(g * 255)):02X}{int(round(b * 255)):02X}"


def _blend_hue_deg(h1: float, h2: float, weight2: float = 0.28) -> float:
    """Renk çemberi (0..360°) üzerinde iki tonu dairesel vektörle yumuşakça harmanlar."""
    w2 = max(0.0, min(1.0, float(weight2)))
    w1 = 1.0 - w2
    r1 = math.radians(h1 % 360.0)
    r2 = math.radians(h2 % 360.0)
    x = w1 * math.cos(r1) + w2 * math.cos(r2)
    y = w1 * math.sin(r1) + w2 * math.sin(r2)
    if abs(x) < 1e-6 and abs(y) < 1e-6:
        return h1 % 360.0
    return (math.degrees(math.atan2(y, x))) % 360.0


def _compute_film_anchor_hue(title: str, lines: List[str]) -> float:
    """200. Âyet Yükseltmesi #140: Film geneli 3-perdeli renk bütünlüğü için ana film tonu çapasını seçer."""
    blob = fold_tr_lower(f"{title} {' '.join(lines[:4])}")
    if any(k in blob for k in ["mekke", "medine", "kâbe", "kabe", "hicret", "siyer", "çöl", "safâ", "merve", "ufuk"]):
        return 26.0   # Siyer & Hicaz kehribar-terakotası
    if any(k in blob for k in ["rahmet", "şifa", "merhamet", "oruç", "ramazan", "cennet", "mağfiret", "şükür", "kalp"]):
        return 178.0  # Huzur & mağfiret zümrüt-turkuazı
    return 216.0      # Tefekkür & kıble kraliyet safiri


def _generate_unique_palette(
    line_text: str,
    seed_val: int,
    used_palettes: set,
    scene_index: int = 0,
    total_scenes: int = 1,
    editor_role: str = "DEEP_CONTEMPLATION",
    anchor_hue: Optional[float] = None,
) -> List[str]:
    """
    Yükseltme #106 + #140 (Dairesel Film Renk Derecelendirme Yayı — Color Grading LUT Anchor):
    Sahnenin yerel duygu tonunu filmin ana renk çapasıyla dairesel çemberde harmanlayarak
    4 saniyede bir alakasız sıçrayan duvar kâğıtları yerine tek sinema filmi renk akışı kurar.
    """
    # Yükseltme #155: Türkçe İ/I-duyarlı ton seçimi ve tamamlayıcı film rengi (Orange/Teal, Zümrüt/İnci, Safir/Altın) derecelendirmesi
    l = fold_tr_lower(line_text)
    arc_ratio = scene_index / max(1, total_scenes - 1) if total_scenes > 1 else 0.5
    if any(k in l for k in ["vesvese", "fısıltı", "şer", "pusu", "düşman", "karanlık", "korku", "lanet", "gizle"]):
        base_hue = 248 + (seed_val % 24)  # Derin gece çiviti / obsidyen mor
        accent_hue = 38 + (seed_val % 14)  # Sıcak kehribar kontrastı
    elif any(k in l for k in ["kalp", "huzur", "sığın", "korun", "şifa", "zikir", "inşirah", "cennet", "rahmet"]):
        base_hue = 162 + (seed_val % 26)  # Zümrüt / ravza turkuazı
        accent_hue = 44 + (seed_val % 12)  # Parlak altın nur
    elif any(k in l for k in ["oruç", "oruc", "ramazan", "iftar", "sahur", "sefer", "yolcu", "ruhsat", "kolaylık"]):
        base_hue = 196 + (seed_val % 22)  # Sükûnet turkuaz-safiri & ramazan akşamı
        accent_hue = 42 + (seed_val % 12)  # Hilâl altını
    elif any(k in l for k in ["güneş", "ufuk", "medine", "mekke", "kâbe", "kabe", "safâ", "merve", "çöl", "akşam", "şafak"]):
        base_hue = 20 + (seed_val % 22)   # Mekke/Medine şafak kehribarı & terakota
        accent_hue = 46 + (seed_val % 12)
    elif editor_role == "SACRED_QUOTE":
        base_hue = 218 + (seed_val % 20)  # Kutsal âyet/hadis kraliyet safiri
        accent_hue = 44 + (seed_val % 10)  # Altın tezhip
    elif editor_role == "FINALE_SEAL" or arc_ratio >= 0.78:
        base_hue = 202 + (seed_val % 24)  # Şafak açılışı lacivert-turkuaz
        accent_hue = 46 + (seed_val % 12)  # İnci-altın final
    elif arc_ratio <= 0.25:
        base_hue = 226 + (seed_val % 22)  # Perde 1: Derin akşam/gece safiri
        accent_hue = 40 + (seed_val % 14)
    else:
        # Perde 2: Sinematik zümrüt-safir sürekliliği (rastgele neon sıçrama yok!)
        base_hue = (182 + int(arc_ratio * 38) + (seed_val % 18)) % 360
        accent_hue = 43 + (seed_val % 14)

    graded_base = _blend_hue_deg(base_hue, anchor_hue, 0.28) if anchor_hue is not None else float(base_hue)

    attempt = 0
    while True:
        h_shift = (attempt * 7 + (seed_val % 9)) % 360
        bh = (graded_base + h_shift) % 360
        ah = (accent_hue + (h_shift % 12)) % 360
        c_top = _hsl_to_hex(bh, 48 + (seed_val % 16), 5 + (attempt % 4))
        c_mid = _hsl_to_hex((bh + 6) % 360, 52 + (seed_val % 14), 13 + (attempt % 5))
        c_bot = _hsl_to_hex((bh + 14) % 360, 44 + (seed_val % 16), 21 + (attempt % 5))
        c_acc = _hsl_to_hex(ah, 86, 66 + (attempt % 7))
        # İkinci ışık tonu (c_glow): sıcak altına karşı zümrüt-turkuaz veya safir parıltıyla gerçek sinema derinliği
        glow_h = ((bh + 158) % 360) if (190 <= bh <= 255) else ((ah + 118) % 360 if (150 <= bh < 190) else ((ah - 14) % 360))
        c_glow = _hsl_to_hex(glow_h, 78, 60 + (attempt % 6))
        pal = [c_top, c_mid, c_bot, c_acc, c_glow]
        pal_key = "|".join(pal)
        if pal_key not in used_palettes or attempt > 40:
            used_palettes.add(pal_key)
            return pal
        attempt += 1


def _select_cinematic_camera(
    editor_role: str,
    scene_index: int,
    total_scenes: int,
    scene_seed: int,
    pref_cameras: List[str],
    line_text: str,
    prev_camera: str = "",
    katalog_hint: str = "",
) -> str:
    """Yükseltme #106 + #140 + #168 + K-08: Türkçe İ/I güvenli kamera yönlendirmesi ve ardışık sarsıntı/sallanma kırıcı koruma."""
    l = _tr_lower(line_text)
    if any(k in l for k in ["sars", "zelzele", "deprem", "fırtına", "gök gür", "şiddet", "ateş"]):
        pool = ["micro_shake_impact", "focus_pull_zoom", "dolly_push_breathe"]
    elif editor_role == "HOOK_OPENING":
        pool = ["majestic_pullback", "dolly_push_breathe", "crane_descend", "zoom_in"]
    elif editor_role == "SACRED_QUOTE":
        pool = ["contemplative_still_breathe", "macro_creep_in", "dolly_push_breathe", "zoom_in"]
    elif editor_role == "QUESTION_TENSION":
        pool = ["focus_pull_zoom", "orbit_sway", "ken_burns_nw", "tilt_shift_rock"]
    elif editor_role == "FINALE_SEAL":
        pool = ["crane_ascend", "float_up", "majestic_pullback", "contemplative_still_breathe"]
    else:
        pool = [
            "dolly_push_breathe", "horizon_glide", "ken_burns_ne", "ken_burns_sw",
            "pan_right", "pan_left", "float_up", "zoom_in", "zoom_out",
            "orbit_sway", "pendulum_arc", "crane_descend",
        ]
    valid = [c for c in pool if c in CAMERA_MODES]
    opposite = {
        "pan_left": "pan_right",
        "pan_right": "pan_left",
        "zoom_in": "zoom_out",
        "zoom_out": "zoom_in",
        "crane_descend": "crane_ascend",
        "crane_ascend": "crane_descend",
        "float_up": "float_down",
        "float_down": "float_up",
        "ken_burns_nw": "ken_burns_se",
        "ken_burns_se": "ken_burns_nw",
        "ken_burns_ne": "ken_burns_sw",
        "ken_burns_sw": "ken_burns_ne",
        "micro_shake_impact": "tilt_shift_rock",
        "tilt_shift_rock": "micro_shake_impact",
    }
    avoid = {c for c in (prev_camera, opposite.get(prev_camera, "")) if c}
    smooth = [c for c in valid if c not in avoid] or [c for c in valid if c != prev_camera] or valid
    if katalog_hint and katalog_hint in CAMERA_MODES and katalog_hint not in avoid:
        if editor_role != "DRAMATIC_CLIMAX" or katalog_hint in valid:
            return katalog_hint
    if pref_cameras and scene_index % 3 == 0:
        overlap = [c for c in pref_cameras if c in smooth] or [c for c in pref_cameras if c in valid and c != prev_camera]
        if overlap:
            return overlap[(scene_index + scene_seed) % len(overlap)]
    if smooth:
        return smooth[(scene_index + scene_seed) % len(smooth)]
    fallback = [c for c in CAMERA_MODES if c != prev_camera] or CAMERA_MODES
    return fallback[scene_index % len(fallback)]


def _select_cinematic_particles(
    bg_category: str,
    tags: List[str],
    editor_role: str,
    scene_index: int,
    scene_seed: int,
    pref_particles: List[str],
    katalog_hint: str = "",
) -> str:
    """Yükseltme #139 + K-08: 11 arkaplan kategorisinin tamamını (KOZMOS_DERIN, MEKKE_MEDINE, SIYER_MEKAN, ATMOSFER_SOYUT dahil) hakiki PARTICLE_MODES havuzuna bağlar."""
    tag_set = set(tags or [])
    if editor_role == "SACRED_QUOTE":
        pool = ["sunbeam_motes", "bokeh_spheres", "halo_rings_drift", "diamond_dust", "golden_embers"]
    elif bg_category == "SU" or (tag_set & {"water", "sea", "rain", "river"}):
        pool = ["falling_rain", "wave_spray", "mist_wisps", "rising_bubbles", "gentle_snow"]
    elif bg_category in ("KOZMOS", "KOZMOS_DERIN", "GOKYUZU") or (tag_set & {"cosmos", "stars", "night", "dawn"}):
        pool = ["starlight_twinkle", "shooting_stars", "cosmic_comets", "orbital_dust", "halo_rings_drift"]
    elif bg_category in ("MEKKE_MEDINE", "SIYER_MEKAN", "TARIH_MEKANI", "IC_MEKAN") or (tag_set & {"desert", "journey", "mekke", "medina", "kaaba"}):
        pool = ["lantern_sparks", "golden_embers", "sunbeam_motes", "sand_wind_grains", "nur_fireflies"]
    elif bg_category == "ATMOSFER_SOYUT":
        pool = ["prism_shards", "rune_glints", "halo_rings_drift", "sunbeam_motes", "bokeh_spheres"]
    elif bg_category == "DOGA" or (tag_set & {"nature", "orchard", "tree", "wind"}):
        pool = ["rose_petals_drift", "emerald_spores", "autumn_leaves_drift", "nur_fireflies", "sunbeam_motes"]
    else:
        pool = ["golden_embers", "lantern_sparks", "nur_fireflies", "ink_motes", "prism_shards"]
    valid = [p for p in pool if p in PARTICLE_MODES]
    if katalog_hint and katalog_hint in PARTICLE_MODES and scene_index % 2 == 1:
        water_particles = {"falling_rain", "wave_spray", "rising_bubbles"}
        if katalog_hint not in water_particles or bg_category == "SU" or (tag_set & {"water", "sea", "rain", "river"}):
            return katalog_hint
    if pref_particles and scene_index % 3 == 0:
        pref_valid = [p for p in pref_particles if p in valid] or [p for p in pref_particles if p in PARTICLE_MODES]
        if pref_valid:
            return pref_valid[(scene_index + scene_seed) % len(pref_valid)]
    if valid:
        return valid[(scene_index + scene_seed) % len(valid)]
    return PARTICLE_MODES[(scene_seed + scene_index * 7) % len(PARTICLE_MODES)]


def _select_scene_sfx(
    editor_role: str,
    tx_skill: Dict[str, Any],
    bg_skill: Dict[str, Any],
    q_info: Dict[str, Any],
    transition_id: str,
    scene_index: int,
    total_scenes: int,
    scene_seed: int,
    prev_sfx: str = "",
) -> str:
    """Yükseltme #117: Sahnenin dramatik rolüne, metin/görsel motoruna ve tekrar yorgunluğuna göre sinematik ses efekti seçer."""
    tx_engine = str(tx_skill.get("engine") or "")
    tx_cat = str(tx_skill.get("category") or "")
    bg_cat = str(bg_skill.get("category") or "")
    is_quote = bool(q_info.get("isQuote"))

    def _pick(candidates: List[str]) -> str:
        if not candidates:
            return ""
        start = (scene_index + scene_seed) % len(candidates)
        for off in range(len(candidates)):
            cand = candidates[(start + off) % len(candidates)]
            if cand != prev_sfx:
                return cand
        return candidates[start]

    if scene_index == 0 or editor_role == "HOOK_OPENING":
        if is_quote and tx_engine == "ayet_nur_mihrab":
            return "sfx/nur_cinlama.wav"
        return (
            _pick(["sfx/divine_chime.wav", "sfx/kutsal_cinlama.wav"])
            if is_quote
            else _pick(["sfx/sub_bass_hit.wav", "sfx/divine_chime.wav"])
        )

    if total_scenes >= 3 and (scene_index == total_scenes - 1 or editor_role == "FINALE_SEAL"):
        return _pick(["sfx/divine_chime.wav", "sfx/nur_kase.wav", "sfx/nur_parilti.wav"])

    if tx_engine == "ayet_nur_mihrab":
        return "sfx/nur_cinlama.wav" if prev_sfx != "sfx/nur_cinlama.wav" else "sfx/kutsal_cinlama.wav"

    if tx_engine in ("ayet_ebru_levha", "ayet_mushaf_kelime", "ayet_acik_mushaf", "reed_pen") or tx_cat == "HAT_KALIGRAFI":
        return _pick(["sfx/nur_kalem_surtunmesi.wav", "sfx/page_turn.wav", "sfx/pen_draw.wav"])

    if tx_cat == "KUTSAL_PENCERE" or is_quote or editor_role == "SACRED_QUOTE":
        return _pick(["sfx/kutsal_cinlama.wav", "sfx/nur_parilti.wav", "sfx/nur_kase.wav", "sfx/nur_cinlama.wav"])

    if editor_role in ("QUESTION_TENSION", "DRAMATIC_CLIMAX"):
        return _pick(["sfx/sub_bass_hit.wav", "sfx/whoosh_cinematic.wav"])

    if editor_role == "CONCEPT_CONTRAST":
        return _pick(["sfx/marker_sweep.wav", "sfx/whoosh_cinematic.wav"])

    dramatic_transitions = {
        "flash_gold", "flash_white_nur", "flash_emerald", "mihrab_arch_reveal",
        "octagram_iris", "film_burn_warm", "shimmer_dissolve", "iris_open",
        "iris_close_reopen", "vignette_bloom", "depth_drop",
    }
    if transition_id in dramatic_transitions or scene_index % 2 == 1:
        if transition_id in ("flash_white_nur", "flash_gold", "shimmer_dissolve"):
            return _pick(["sfx/nur_parilti.wav", "sfx/nur_kase.wav", "sfx/kutsal_cinlama.wav"])
        if transition_id in ("mihrab_arch_reveal", "octagram_iris", "curtain_split") or bg_cat in ("MEKKE_MEDINE", "SIYER_MEKAN", "TARIH_MEKANI"):
            return _pick(["sfx/nur_cinlama.wav", "sfx/divine_chime.wav", "sfx/nur_kase.wav"])
        if bg_cat in ("KOZMOS", "KOZMOS_DERIN", "SU", "ATMOSFER_SOYUT"):
            return _pick(["sfx/nur_kase.wav", "sfx/nur_parilti.wav", "sfx/nur_whoosh.wav"])
        return _pick(["sfx/whoosh_cinematic.wav", "sfx/nur_whoosh.wav", "sfx/gecis_whoosh.wav", "sfx/nur_kase.wav"])

    return ""


def _tr_lower(text: str) -> str:
    """Yükseltme #156: Türkçe büyük 'İ/I' ve birleşik nokta (U+0307) için ortak `fold_tr_lower` sarmalayıcısı."""
    return fold_tr_lower(text)


def _select_ambient_music_file(active_style: Optional[Dict[str, Any]], title: str, lines: List[str]) -> str:
    """Yükseltme #118 + #156: Anlatım tarzı ve Türkçe İ/I-duyarlı sahne ruhuna göre sinematik ambient müzik yatağı seçer."""
    style_id = _tr_lower(str((active_style or {}).get("id") or ""))
    style_name = _tr_lower(str((active_style or {}).get("name") or ""))
    blob = _tr_lower(f"{style_id} {style_name} {title} {' '.join(lines[:4])}")
    if any(k in blob for k in ("epic", "epos", "destan", "sinema", "siyer", "fetih", "mekke", "kabe", "kâbe", "medine")):
        return "sfx/ambient_epic_cinematic.wav"
    if any(k in blob for k in ("belgesel", "documentary", "tarih", "ibret", "kıssa", "kissa", "ilim")):
        return "sfx/ambient_documentary.wav"
    if any(k in blob for k in (
        "tefekkur", "tefekkür", "tasavvuf", "mystic", "kalp", "ruh", "zikir", "dua", "ayet", "âyet",
        "kuran", "kur'an", "tefsir", "rahmet", "hikmet", "hidayet", "hidâyet", "sabır", "takva", "takvâ",
        "cennet", "ahiret", "âhiret", "mağfiret", "infak", "şükür",
    )):
        return "sfx/ambient_mystic.wav"
    return "sfx/ambient_music.wav"


def _tr_upper(text: str) -> str:
    """Türkçe küçük 'i/ı' harflerini 'İ/I' olarak doğru büyütür."""
    return upper_tr_turkish(text)


def _extract_scene_caption(line: str) -> str:
    """Yükseltme #163: Sahnenin kendi kelimelerinden Türkçe stopword + ortaç/bağlaç temizlikli 2 kelimelik kavramsal başlık çıkarır."""
    stop = {
        "bir", "bu", "şu", "o", "ve", "ile", "için", "işte", "gibi", "kadar", "daha", "çok",
        "en", "mi", "mı", "mu", "mü", "da", "de", "ki", "ne", "kim", "her", "hiç",
        "ama", "fakat", "ancak", "aslında", "artık", "sadece", "olan", "olur", "olsun",
        "seni", "senden", "kendi", "onların", "ta", "yer", "böyle", "şöyle", "böylece",
        "sonra", "önce", "çünkü", "ise", "bile", "bazı", "öylesi", "üzerine", "hakkında",
        "göre", "nasıl", "neden", "yalnız", "sanki", "bütün", "yine", "dahi",
        "olarak", "üzere", "halde", "rağmen", "tüm", "hiçbir", "olduğu", "olacak", "karşın", "dolayı",
    }
    words = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû']+", line)
    meaningful = [_tr_upper(w) for w in words if len(w) >= 3 and _tr_lower(w.strip("'")) not in stop]
    if len(meaningful) >= 2:
        return f"{meaningful[0]} · {meaningful[1]}"
    if meaningful:
        return meaningful[0]
    return "TEFEKKÜR & HİKMET"


def _select_semantic_modes(line: str) -> tuple:
    """Satırın anlamına en uygun (skyMode, worldMode, illustrationMode) üçlüsünü önerir."""
    l = _tr_lower(line)
    if any(k in l for k in ["fısıltı", "vesvese", "şüphe", "pusu", "düşman", "zehirli"]):
        return ("storm_vortex_clouds", "canyon_gorge_cliffs", "whisper_shadow_dissolve")
    if any(k in l for k in ["sığınırım", "sığındığın", "korunur", "kale", "kalkan", "şerrinden"]):
        return ("zenith_noor_pillar", "fortress_citadel_walls", "fortress_shield_aura")
    if any(k in l for k in ["melik", "hükümdar", "sultan", "hakim", "sahibi"]):
        return ("sacred_muqarnas_dome", "ottoman_mosque_silhouette", "sovereign_crown_seal")
    if any(k in l for k in ["kapı", "merci", "çalındığında", "ilâh", "ilahı", "rabbine"]):
        return ("golden_dawn_burst", "islamic_arched_colonnade", "mihrab_portal_opening")
    if any(k in l for k in ["kalp", "kalbin", "gönül", "zikir", "huzur", "sükûnet"]):
        return ("emerald_rawda_glow", "reed_lake_shore", "luminous_dhikr_heart")
    if any(k in l for k in ["güneş", "batarken", "ufuk", "hakikat güneşi", "dağılır"]):
        return ("sunset_stratosphere", "desert_dune_caravan", "eclipse_breakthrough")
    if any(k in l for k in ["vakit", "ömür", "zaman", "akşamüstü", "kum saati", "asır"]):
        return ("desert_twilight_haze", "desert_dune_caravan", "flowing_sand_hourglass")
    if any(k in l for k in ["medine", "peygamber", "efendimiz", "ashab", "sokak"]):
        return ("amber_lantern_warmth", "medina_mudbrick_alleys", "crescent_and_green_dome")
    if any(k in l for k in ["gece", "kandil", "fener", "karanlık", "uyumadan"]):
        return ("milkyway_arch", "hanging_bazaar_lanterns", "swaying_oil_kandil")
    if any(k in l for k in ["yankı", "sessiz", "sükût", "nidâ", "seda"]) or re.search(r"\b(?:ses\w*|söz\w*)\b", l):
        return ("aurora_curtains", "misty_mountain_fjord", "acoustic_echo_waves")
    if any(k in l for k in ["terazi", "mizan", "adalet", "tartı", "hesap", "heybe"]):
        return ("crystalline_prism_sky", "terraced_sanctuary_steps", "equilibrium_scales")
    if any(k in l for k in ["yön", "pusula", "kıble", "istikamet", "dosdoğru"]):
        return ("cosmic_spiral_arms", "ancient_stone_bridge", "qibla_navigation_rose")
    # Yükseltme #162: "sonsuz/kusur/masum" kelimelerinde yanlış eşleşen çıplak "su" yerine kelime sınırlı su kökü
    if any(k in l for k in ["deniz", "yağmur", "damla", "kevser", "nehir", "ırmak", "okyanus"]) or re.search(r"\bsu(?:yu|ya|da|dan|lar|yla|yun)?\b", l):
        return ("deep_ocean_abyss", "moonlit_sea_waves", "mercy_water_drop_ripples")
    if any(k in l for k in ["dua", "elhamdülillah", "şükür", "amin"]):
        return ("nebula_swirl", "celestial_cloud_sea", "rising_prayer_streams")
    if any(k in l for k in ["nefes", "ağaç", "hayat", "tebessüm", "filiz"]):
        return ("emerald_rawda_glow", "cypress_and_olive_grove", "tuba_tree_of_light")
    if any(k in l for k in ["korku", "azat", "kurtuluş", "yeksan"]):
        return ("eclipse_corona", "cave_of_contemplation", "shattering_chains")
    return ("nebula_swirl", "pure_cosmic_void", "procedural_shamsa_medallion")


def _extract_power_words(line: str) -> List[str]:
    """Yükseltme #160: Türkçe İ/I güvenli `_tr_lower()` ve genişletilmiş dolgu/bağlaç filtresi ile gerçek vurgu kelimelerini seçer."""
    stop = {
        "bir", "bu", "şu", "o", "ve", "ile", "için", "gibi", "kadar", "daha", "çok",
        "en", "mi", "mı", "mu", "mü", "da", "de", "ki", "ne", "kim", "her", "hiç",
        "ama", "fakat", "ancak", "lakin", "lâkin", "oysa", "halbuki", "çünkü", "hatta",
        "aslında", "artık", "sadece", "yalnız", "olan", "olur", "olsun", "böyle", "böylece",
        "işte", "sonra", "önce", "seni", "senden", "kendi", "onların", "bütün", "bazı",
        "ta", "yer", "ise", "diye", "veya", "yahut", "bile", "eğer", "hem", "yani",
    }
    words = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû']+", line)
    candidates = [_tr_upper(w) for w in words if len(w) >= 4 and _tr_lower(w) not in stop]
    if not candidates:
        candidates = [_tr_upper(w) for w in words if len(w) >= 2 and _tr_lower(w) not in stop]
    return candidates[:4]


def build_scene_specs(
    lines: List[str],
    project_slug: str = "default",
    title: str = "",
    words: Optional[List[Dict[str, Any]]] = None,
    duration: Optional[float] = None,
    narration_style: Optional[Any] = None,
    preferred_meal: Optional[str] = None,
    persist_registry: bool = True,
) -> List[Dict[str, Any]]:
    """
    5 Temel Kurala göre sahne planı üretir:
      1. 1 dakikalık (60 sn) videoda 15 arkaplan sahnesi üretir (sahne başına ~4 sn).
      2. Her sahnenin arkaplanı (backgroundId / skyMode / worldMode / palette) ayrıdır.
      3. Her sahnede farklı bir görsel animasyon (animationId) ve metin animasyonu (textEngine) çalışır.
      4. Görsel Animasyon Kütüphanesi ve Metin Animasyon Kütüphanesi ayrı katmanlardır.
      5. CapCut (KINETIK) metin animasyonları videoda en fazla 2 sahnede kullanılır.
    """
    from core.narration_styles_library import select_best_narration_style
    from core.studio_rules import apply_terminology_rules
    from core.scene_composer import (
        SECONDS_PER_SCENE,
        compose_scene_plan,
        normalize_scene_timeline,
        scene_count_for_duration,
        smart_editor_segment_scenes,
    )

    title = apply_terminology_rules(title or "")
    lines = [
        apply_terminology_rules(str(ln)) if str(ln).strip() else ""
        for ln in (lines or [])
    ]

    style_id_arg = narration_style.get("id") if isinstance(narration_style, dict) else narration_style
    active_style = (
        narration_style
        if isinstance(narration_style, dict)
        else select_best_narration_style(
            f"{title} {' '.join(lines or [])}",
            explicit_style=style_id_arg,
        )["style"]
    )

    with _registry_lock:
        reg = read_json(
            VISUAL_REGISTRY_PATH,
            {
                "used_palettes": [],
                "used_world_Signatures": [],
                "used_illustration_signatures": [],
                "used_skill_ids": [],
                "used_bg_sigs": [],
                "used_anim_sigs": [],
                "used_text_sigs": [],
                "recent_bg": [],
                "recent_anim": [],
                "recent_text": [],
                "used_seeds": [],
                "total_videos_built": 0,
            },
        )
        if not isinstance(reg, dict):
            reg = {"total_videos_built": 0}

        used_palettes = set(reg.get("used_palettes", []))
        raw_worlds = list(reg.get("used_world_Signatures", []))
        if len(raw_worlds) >= len(SKY_MODES) * len(WORLD_MODES) - 24:
            raw_worlds = raw_worlds[-30:]
        used_worlds = set(raw_worlds)
        ordered_worlds: List[str] = list(raw_worlds)
        used_illusts = set(reg.get("used_illustration_signatures", []))
        used_seeds = set(reg.get("used_seeds", []))
        video_build_no = int(reg.get("total_videos_built", 0)) + 1

        entropy_seed = secrets.randbits(28) ^ int(time.time() * 1000) ^ (video_build_no * 7919)

        # 1. KURAL: <= 60 sn videolarda 4 sn/sahne (60 sn = 15 sahne, 20 sn = 5 sahne);
        # > 60 sn (1 dakikadan uzun) videolarda Uzman Kurgu Ajanı her 4 ile 5 saniyede bir en mantıklı duraktan sahne değiştirir!
        segments: List[Dict[str, Any]] = []
        last_w_end = float(words[-1]["e"]) if words else 0.0
        eff_dur = float(max(duration or 0.0, last_w_end))
        expected_min_lines = max(3, int(round(float(eff_dur or (len(lines) * 4.0)) / 5.5)))

        def _build_smart_segments() -> List[Dict[str, Any]]:
            raw_segs = smart_editor_segment_scenes(words, lines, eff_dur)
            out: List[Dict[str, Any]] = []
            for s_idx, seg in enumerate(raw_segs):
                for sw in seg["words"]:
                    sw["c"] = s_idx
                out.append({
                    "start": seg["start"],
                    "end": seg["end"],
                    "words": seg["words"],
                    "text": seg["text"],
                })
            # Orijinal words listesinin (ve kelimeler.json'ın) da birebir aynı sahne indeksini taşımasını garantile
            out = normalize_scene_timeline(out, eff_dur, all_words=words)
            for ow in words:
                mid = (float(ow.get("s", 0.0)) + float(ow.get("e", 0.0))) * 0.5
                assigned = len(out) - 1
                for s_idx, seg in enumerate(out):
                    next_start = float("inf") if s_idx == len(out) - 1 else float(out[s_idx + 1]["start"])
                    cur_start = float("-inf") if s_idx == 0 else float(seg["start"])
                    if cur_start <= mid < next_start:
                        assigned = s_idx
                        break
                ow["c"] = assigned
            return out

        has_exact_sentence_alignment = bool(
            words
            and lines
            and len(lines) >= expected_min_lines
            and (eff_dur / max(1, len(lines))) <= 5.5
            and all(any(int(w.get("c", -1)) == i for w in words) for i in range(len(lines)))
        )

        if words and eff_dur > 60.5 and not has_exact_sentence_alignment:
            # 1 dakikadan uzun ve az satırlı video: Uzman Kurgu Ajanı 4-5 sn'de bir en mantıklı duraktan böler
            segments = _build_smart_segments()
        elif words and len(lines) >= expected_min_lines:
            # Süreyle orantılı doğal sahne cümleleri (cümle bazlı TTS dâhil): cümle ortasından kesmeden J-Cut sınırlarına kilitle!
            from core.scene_composer import compute_jcut_cut_time

            total_dur = float(max(eff_dur, 1.0))
            for s_idx, line_text in enumerate(lines):
                ws = [w for w in words if int(w.get("c", 0) or 0) == s_idx]
                start_s = 0.0 if s_idx == 0 else segments[-1]["end"]
                next_ws = [w for w in words if int(w.get("c", 0) or 0) > s_idx]
                if s_idx == len(lines) - 1:
                    end_s = total_dur
                elif next_ws:
                    end_s = compute_jcut_cut_time(
                        float(ws[-1]["e"]) if ws else start_s,
                        float(next_ws[0]["s"]),
                        clamp_min=start_s + 0.25,
                    )
                else:
                    end_s = float(ws[-1]["e"]) if ws else (s_idx + 1) * (total_dur / len(lines))
                segments.append({
                    "start": round(start_s, 3),
                    "end": round(max(start_s + 0.2, end_s), 3),
                    "words": ws,
                    "text": line_text,
                })
            segments = normalize_scene_timeline(segments, total_dur, all_words=words)
        elif words and eff_dur > 0:
            segments = _build_smart_segments()
        elif duration and duration > 0 and lines:
            target_n = scene_count_for_duration(duration, sec_per_scene=SECONDS_PER_SCENE)
            seg_dur = float(duration) / max(1, target_n)
            for s_idx in range(target_n):
                line_text = lines[s_idx % len(lines)]
                segments.append({
                    "start": round(s_idx * seg_dur, 3),
                    "end": round((s_idx + 1) * seg_dur, 3),
                    "words": [],
                    "text": line_text,
                })
            segments = normalize_scene_timeline(segments, float(duration), all_words=words)
        else:
            for s_idx, line_text in enumerate(lines):
                segments.append({
                    "start": float(s_idx * 4.0),
                    "end": float((s_idx + 1) * 4.0),
                    "words": [],
                    "text": line_text,
                })
            segments = normalize_scene_timeline(segments, float(max(1.0, len(lines) * 4.0)), all_words=words)

        # Alıntı / Âyet / Hadis tespiti (4+ adayda açık sûre:âyet & hadis referanslarını koru; fazlasını dengeli sınırla)
        raw_quotes = [detect_quote_and_source(seg["text"], project_title=title) for seg in segments]
        quote_indices = [idx for idx, q in enumerate(raw_quotes) if q["isQuote"]]
        has_explicit_verse = any(
            raw_quotes[idx].get("quoteType") == "verse" and (raw_quotes[idx].get("quoteSource") or "").strip()
            for idx in quote_indices
        )
        has_explicit_hadith = any(
            raw_quotes[idx].get("quoteType") == "hadith" and (raw_quotes[idx].get("quoteSource") or "").strip()
            for idx in quote_indices
        )
        max_quotes = 4 if (has_explicit_verse and has_explicit_hadith) else 3
        if len(quote_indices) <= max_quotes:
            allowed_quote_indices = set(quote_indices)
        else:
            def _quote_priority(qi: int):
                low_q = fold_tr_lower(segments[qi].get("text") or "")
                sc = 0
                if re.search(r"\b\d{1,3}\s*[:/]\s*\d{1,3}\b", low_q):
                    sc += 4
                if any(k in low_q for k in ("buyurur", "buyurdu", "kürsî", "kursi")):
                    sc += 3
                if raw_quotes[qi].get("quoteType") == "verse":
                    sc += 1
                return (sc, -abs(qi - len(segments) // 2))

            ranked = sorted(quote_indices, key=_quote_priority, reverse=True)
            chosen_quotes: List[int] = []
            if has_explicit_hadith:
                hadith_best = next(
                    (
                        qi for qi in ranked
                        if raw_quotes[qi].get("quoteType") == "hadith"
                        and (raw_quotes[qi].get("quoteSource") or "").strip()
                    ),
                    None,
                )
                if hadith_best is not None:
                    chosen_quotes.append(hadith_best)
            for qi in ranked:
                if len(chosen_quotes) >= max_quotes:
                    break
                if qi not in chosen_quotes:
                    chosen_quotes.append(qi)
            allowed_quote_indices = set(chosen_quotes)

        seg_quotes: List[Dict[str, Any]] = []
        for idx, q in enumerate(raw_quotes):
            q_copy = dict(q)
            if q_copy["isQuote"] and idx not in allowed_quote_indices:
                q_copy["isQuote"] = False
                q_copy["quoteType"] = None
                q_copy["quoteSource"] = ""
                q_copy["quoteBadge"] = ""
            elif q_copy.get("isQuote") and q_copy.get("quoteType") == "verse":
                q_copy = enrich_scene_quote(
                    q_copy,
                    segments[idx]["text"],
                    project_title=title,
                    preferred_meal=preferred_meal or "diyanet_vakfi",
                )
            seg_quotes.append(q_copy)

        # Görsel + Metin Skills Bestecisi (K-08: SQLite+FTS5 Katalog güdümlü seçim)
        composed_plan = compose_scene_plan(segments, seg_quotes, reg, narration_style=active_style, topic=title)
        pref_particles = [p for p in (active_style.get("preferred_particle_modes") or []) if p in PARTICLE_MODES]
        pref_cameras = [c for c in (active_style.get("preferred_camera_modes") or []) if c in CAMERA_MODES]

        video_skies = set()
        video_worlds = set()
        film_anchor_hue = _compute_film_anchor_hue(title, [s["text"] for s in segments])
        specs: List[Dict[str, Any]] = []

        for i, seg in enumerate(segments):
            line = seg["text"]
            q_info = seg_quotes[i]
            plan_item = composed_plan[i]

            bg_skill = plan_item["background"]["skill"]
            bg_params = plan_item["background"]["params"]
            anim_skill = plan_item["animation"]["skill"]
            anim_params = plan_item["animation"]["params"]
            tx_skill = plan_item["text"]["skill"]
            tx_params = plan_item["text"]["params"]
            transition_id = plan_item["transition"]

            scene_seed = (entropy_seed + i * 104729 + secrets.randbelow(9973)) % 900000 + 100000
            while scene_seed in used_seeds:
                scene_seed = (scene_seed + 7919) % 900000 + 100000
            used_seeds.add(scene_seed)

            sky_mode = SKY_MODES[(scene_seed + i * 3) % len(SKY_MODES)]
            if sky_mode in video_skies:
                for step in range(1, len(SKY_MODES) + 1):
                    cand = SKY_MODES[(scene_seed + step) % len(SKY_MODES)]
                    if cand not in video_skies:
                        sky_mode = cand
                        break
            video_skies.add(sky_mode)

            world_mode = WORLD_MODES[(scene_seed + i * 7) % len(WORLD_MODES)]
            picked_world = False
            for step in range(len(WORLD_MODES)):
                cand_name = world_mode if step == 0 else WORLD_MODES[(scene_seed + step) % len(WORLD_MODES)]
                sig = f"{sky_mode}:{cand_name}"
                if cand_name not in video_worlds and sig not in used_worlds:
                    world_mode = cand_name
                    used_worlds.add(sig)
                    ordered_worlds.append(sig)
                    picked_world = True
                    break
            if not picked_world:
                for sky_step in range(len(SKY_MODES)):
                    alt_sky = SKY_MODES[(scene_seed + sky_step) % len(SKY_MODES)]
                    if alt_sky in video_skies:
                        continue
                    for w_step in range(len(WORLD_MODES)):
                        cand_name = WORLD_MODES[(scene_seed + w_step) % len(WORLD_MODES)]
                        sig = f"{alt_sky}:{cand_name}"
                        if cand_name not in video_worlds and sig not in used_worlds:
                            sky_mode = alt_sky
                            world_mode = cand_name
                            used_worlds.add(sig)
                            ordered_worlds.append(sig)
                            picked_world = True
                            break
                    if picked_world:
                        break
            if not picked_world:
                sig = f"{sky_mode}:{world_mode}"
                used_worlds.add(sig)
                ordered_worlds.append(sig)
            video_skies.add(sky_mode)
            video_worlds.add(world_mode)

            editor_role = plan_item.get("editorRole", "DEEP_CONTEMPLATION")
            palette = _generate_unique_palette(
                line,
                scene_seed,
                used_palettes,
                scene_index=i,
                total_scenes=len(segments),
                editor_role=editor_role,
                anchor_hue=film_anchor_hue,
            )
            symmetry = [6, 8, 10, 12, 14, 16, 18, 20, 24][(scene_seed // 7) % 9]
            ring_count = 3 + ((scene_seed // 13) % 5)
            illust_sig = f"{bg_skill['id']}:{anim_skill['id']}:{tx_skill['id']}:{video_build_no}"
            used_illusts.add(illust_sig)

            prev_sfx = str(specs[-1].get("sfxFile") or "") if specs else ""
            sfx_file = _select_scene_sfx(
                editor_role=editor_role,
                tx_skill=tx_skill,
                bg_skill=bg_skill,
                q_info=q_info,
                transition_id=transition_id,
                scene_index=i,
                total_scenes=len(segments),
                scene_seed=scene_seed,
                prev_sfx=prev_sfx,
            )

            kr = plan_item.get("katalogRecipe") or {}
            kr_sfx = kr.get("sfxLayers") or {}
            specs.append({
                "sceneIndex": i,
                "startSec": seg["start"],
                "endSec": seg["end"],
                "wordCount": int(seg.get("wordCount", len(seg.get("words") or []))),
                "wordStartIdx": seg.get("wordStartIdx"),
                "wordEndIdx": seg.get("wordEndIdx"),
                "env": f"{bg_skill['id']}__{anim_skill['id']}",
                "backgroundId": bg_skill["id"],
                "backgroundName": bg_skill["name"],
                "backgroundCategory": bg_skill["category"],
                "backgroundParams": bg_params,
                "animationId": anim_skill["id"],
                "animationName": anim_skill["name"],
                "animationCategory": anim_skill["category"],
                "animationParams": anim_params,
                "textSkillId": tx_skill["id"],
                "textEngine": tx_skill["engine"],
                "textSkillName": tx_skill["name"],
                "textCategory": tx_skill["category"],
                "textZone": tx_skill.get("zone", "lower"),
                "textParams": tx_params,
                "subtitleBar": bool(tx_skill.get("subtitleBar", False)),
                "transition": transition_id,
                "sfxFile": sfx_file,
                "skyMode": sky_mode,
                "worldMode": world_mode,
                "illustrationMode": anim_skill["id"],
                "skillId": f"{bg_skill['id']}__{anim_skill['id']}__{tx_skill['id']}",
                "skillCategory": "AYET_WINDOW" if q_info.get("quoteType") == "verse" else (
                    "HADIS_WINDOW" if q_info.get("quoteType") == "hadith" else tx_skill["category"]
                ),
                "skillName": f"{bg_skill['name']} + {anim_skill['name']} + {tx_skill['name']}",
                "layoutMode": tx_skill["engine"],
                "visualProp": anim_skill["id"],
                "powerWords": _extract_power_words(line),
                "palette": palette,
                "seed": scene_seed,
                "symmetry": symmetry,
                "ringCount": ring_count,
                "particleMode": _select_cinematic_particles(
                    bg_skill["category"],
                    plan_item.get("tags") or [],
                    editor_role,
                    i,
                    scene_seed,
                    pref_particles,
                    katalog_hint=str(kr.get("particleMode") or ""),
                ),
                "cameraMode": _select_cinematic_camera(
                    editor_role,
                    i,
                    len(segments),
                    scene_seed,
                    pref_cameras,
                    line,
                    prev_camera=str(specs[-1].get("cameraMode") or "") if specs else "",
                    katalog_hint=str(kr.get("cameraMode") or ""),
                ),
                "narrationStyleId": active_style["id"],
                "narrationStyleName": active_style["name"],
                "sceneCaption": _extract_scene_caption(line),
                "editorRole": plan_item.get("editorRole", "DEEP_CONTEMPLATION"),
                "editorDecision": plan_item.get("editorDecision", ""),
                "katalogSfxLayers": kr_sfx,
                "disableFloatingAnim": bool(kr.get("suppressedAnim", False)),
                "katalogMatchInfo": {
                    "selectedBgId": kr.get("selectedBgId") or bg_skill["id"],
                    "bgQuality": kr.get("bgQuality", ""),
                    "rendererFamily": kr.get("rendererFamily", ""),
                    "suppressedAnim": bool(kr.get("suppressedAnim", False)),
                    "inferredTags": kr.get("inferredTags") or [],
                    "waterContext": bool(kr.get("waterContext", False)),
                    "rulesApplied": kr.get("rulesApplied") or [],
                },
                **q_info,
            })

        if persist_registry:
            reg["used_palettes"] = list(used_palettes)[-2000:]
            reg["used_world_Signatures"] = ordered_worlds[-2000:]
            reg["used_illustration_signatures"] = list(used_illusts)[-2000:]
            reg["used_seeds"] = list(used_seeds)[-4000:]
            reg["total_videos_built"] = video_build_no
            try:
                atomic_write_json(VISUAL_REGISTRY_PATH, reg)
            except Exception as e:
                print(f"[Orchestrator] Visual registry save warning: {e}")

    # Faz 3 · Görev #21: 5-Perdeli Film Arkı & Geniş->Orta->Yakın Plan Storyboard Sürekliliği
    from core.cinema_storyboard import apply_cinema_storyboard
    apply_cinema_storyboard(specs)

    return specs


def build_katalog_summary(specs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """K-08 / K-58: Sahne reçetelerinden FTS5 katalog, Hanefî fıkhı ve melodisiz kural özetini derler."""
    from core.katalog_service import audit_plan_hanefi_and_non_melodic_compliance

    families: List[str] = []
    sfx_ids: List[str] = []
    suppressed_count = 0
    matched_scenes = 0
    rules_seen: List[str] = []
    for sp in specs:
        km = sp.get("katalogMatchInfo") or {}
        if km.get("selectedBgId"):
            matched_scenes += 1
        fam = str(km.get("rendererFamily") or "")
        if fam and fam not in families:
            families.append(fam)
        if km.get("suppressedAnim") or sp.get("disableFloatingAnim"):
            suppressed_count += 1
        for rcode in km.get("rulesApplied") or []:
            if rcode not in rules_seen:
                rules_seen.append(rcode)
        sfx_d = sp.get("katalogSfxLayers") or {}
        for rk in ("zemin", "gecis", "vurgu"):
            it = sfx_d.get(rk)
            if it and it.get("id"):
                sfx_ids.append(str(it["id"]))

    audit = audit_plan_hanefi_and_non_melodic_compliance(specs)
    return {
        "engine": "sqlite_fts5_k08",
        "totalScenes": len(specs),
        "katalogMatchedScenes": matched_scenes,
        "uniqueRendererFamilies": families,
        "suppressedFloatingAnimScenes": suppressed_count,
        "resolvedSfxCount": len(sfx_ids),
        "uniqueSfxIdsCount": len(set(sfx_ids)),
        "nonMelodicLocked": bool(audit["nonMelodicLocked"]),
        "hanefiCompliant": bool(audit["hanefiCompliant"]),
        "complianceViolations": list(audit["violations"]),
        "voiceLock": "#0069 (10kalp · deneme_77 · VA1-D2D65CDC)",
        "rulesApplied": rules_seen,
    }


def build_master_sfx_props_bundle(
    scene_specs: List[Dict[str, Any]],
    words: List[Dict[str, Any]],
    duration: float,
    project_slug: str,
    public_project_dir: str,
    *,
    title: str = "",
    narration_style_id: str = "",
    narrator_wav_path: Optional[str] = None,
    enable_sfx: bool = True,
) -> Dict[str, Any]:
    """
    K-10: `core/sfx_mixer_service.py` (3-katmanlı melodisiz stereo mikser) ile
    `cinema_sfx_bed.wav` ana ses şeridini oluşturup `props.json` alanlarını döndürür.
    """
    if not enable_sfx:
        return {
            "cinemaSfxBedFile": "",
            "masterSfxMeta": {
                "mode": "disabled",
                "nonMelodicVerified": True,
                "narratorUntouched": True,
                "voiceLock": "#0069 (10kalp · deneme_77 · VA1-D2D65CDC)",
            },
        }

    bed_out = os.path.join(public_project_dir, "cinema_sfx_bed.wav")
    try:
        from core.sfx_mixer_service import render_3layer_master_sfx_wav

        res = render_3layer_master_sfx_wav(
            scene_specs,
            words=words,
            total_duration_sec=duration,
            output_wav_path=bed_out,
            title=title,
            narration_style_id=narration_style_id,
            narrator_wav_path=narrator_wav_path,
            non_melodic_only=True,
        )
        if res.get("ok") and res.get("wavPath") and os.path.isfile(res["wavPath"]):
            m = res.get("metrics") or {}
            plan = res.get("plan") or {}
            return {
                "cinemaSfxBedFile": f"{project_slug}/cinema_sfx_bed.wav",
                "masterSfxMeta": {
                    "mode": "master_3layer_stereo_k10",
                    "nonMelodicVerified": bool(m.get("nonMelodicVerified", True)),
                    "maxSimultaneousLayers": int(m.get("maxSimultaneousLayers", 3)),
                    "measuredSpeechDuckingDb": m.get("measuredSpeechDuckingDb"),
                    "peakDbfs": m.get("peakDbfs"),
                    "ceilingDbfs": m.get("ceilingDbfs", -0.9),
                    "silenceWindowsCount": int(m.get("silenceWindowsCount", 0)),
                    "bedSegmentsCount": int(m.get("bedSegmentsCount", 0)),
                    "gecisCuesPlaced": int(m.get("gecisCuesPlaced", 0)),
                    "vurguCuesPlaced": int(m.get("vurguCuesPlaced", 0)),
                    "narratorUntouched": bool(res.get("narratorUntouched", True)),
                    "voiceLock": (plan.get("voiceLock") or {}).get(
                        "display", "#0069 (10kalp · deneme_77 · VA1-D2D65CDC)"
                    ),
                },
            }
    except Exception as _mix_err:
        print(f"   ⚠️ Master 3-katman SFX mikser uyarısı (yedek hatta geçiliyor): {_mix_err}")

    try:
        from core.sfx_library_service import build_cinematic_audio_plan, render_cinema_sfx_bed_wav

        cinema_audio_plan = build_cinematic_audio_plan(
            scene_specs,
            title=title,
            narration_style_id=narration_style_id,
            non_melodic_only=True,
        )
        if cinema_audio_plan.get("libraryAvailable"):
            rendered_bed = render_cinema_sfx_bed_wav(
                cinema_audio_plan,
                words=words,
                total_duration_sec=duration,
                output_wav_path=bed_out,
            )
            if rendered_bed and os.path.isfile(rendered_bed):
                return {
                    "cinemaSfxBedFile": f"{project_slug}/cinema_sfx_bed.wav",
                    "masterSfxMeta": {
                        "mode": "cinema_bed_fallback",
                        "nonMelodicVerified": True,
                        "maxSimultaneousLayers": 3,
                        "silenceWindowsCount": len(cinema_audio_plan.get("silenceWindows") or []),
                        "narratorUntouched": True,
                        "voiceLock": "#0069 (10kalp · deneme_77 · VA1-D2D65CDC)",
                    },
                }
    except Exception as _sfx_err:
        print(f"   ⚠️ Sinematik SFX bed uyarısı (yerleşik SFX'e dönülüyor): {_sfx_err}")

    return {
        "cinemaSfxBedFile": "",
        "masterSfxMeta": {
            "mode": "legacy_per_scene",
            "nonMelodicVerified": True,
            "narratorUntouched": True,
            "voiceLock": "#0069 (10kalp · deneme_77 · VA1-D2D65CDC)",
        },
    }


class StudioOrchestrator:
    """Fikirden nihai 30 FPS 1080x1920 MP4 videoya kadar tüm süreci yürütür."""

    def __init__(self):
        self.brain_memory_path = os.path.join(BRAIN_DIR, "experience_memory.json")
        self.history_path = os.path.join(BRAIN_DIR, "video_history.json")
        self.memory = read_json(self.brain_memory_path, {})

    def _append_history(self, entry: dict) -> None:
        with _history_lock:
            hist = read_json(self.history_path, [])
            if not isinstance(hist, list):
                hist = []
            hist.append(entry)
            atomic_write_json(self.history_path, hist[-500:])

    def produce_video_from_lines(
        self,
        project_slug: str,
        title: str,
        lines: List[str],
        category: str = "İslami Tefekkür",
        comp_id: Optional[str] = None,
        voice_id: Optional[str] = None,
        animation_style: str = "2d_canvas",
        character_actions: Optional[List[str]] = None,
        scene_types: Optional[List[str]] = None,
        custom_audio_path: Optional[str] = None,
        enable_sfx: Optional[bool] = None,
        narration_style: Optional[str] = None,
        preferred_meal: Optional[str] = None,
    ) -> dict:
        try:
            return self._produce(
                project_slug, title, lines, category, comp_id, voice_id,
                animation_style, character_actions, scene_types,
                custom_audio_path=custom_audio_path, enable_sfx=enable_sfx,
                narration_style=narration_style, preferred_meal=preferred_meal,
            )
        except Exception as e:
            tracker.fail(str(e))
            print(f"   ✗ Üretim hatası: {e}")
            return {"status": "error", "error": str(e)}

    def _produce(
        self, project_slug, title, lines, category, comp_id, voice_id,
        animation_style: str = "2d_canvas",
        character_actions: Optional[List[str]] = None,
        scene_types: Optional[List[str]] = None,
        custom_audio_path: Optional[str] = None,
        enable_sfx: Optional[bool] = None,
        narration_style: Optional[str] = None,
        preferred_meal: Optional[str] = None,
    ) -> dict:
        from core.narration_styles_library import select_best_narration_style
        from core.studio_rules import apply_terminology_rules
        from core.vision_critic import generate_and_evaluate_pano
        from core.voice_pipeline import clean_for_speech, synthesize_and_align
        from core.director_brain import load_settings

        st = load_settings()
        active_style = select_best_narration_style(
            f"{title} {' '.join(str(x) for x in (lines or []))}",
            explicit_style=narration_style or st.get("narration_style"),
        )["style"]
        title = apply_terminology_rules(title or "")

        validate_slug(project_slug)
        raw_lines = [l.strip() for l in (lines or []) if l and l.strip()]
        clean_lines = []
        for l in raw_lines:
            c = apply_terminology_rules(clean_for_speech(l))
            if c and any(ch.isalnum() for ch in c):
                clean_lines.append(c)
        lines = clean_lines or ["Tefekkür ve hikmet üzerine derin bir yolculuk."]
        target = resolve_render_target(project_slug, comp_id)

        print(f"\n🎬 [01_basyonetmen] PRODÜKSİYON BAŞLATILDI: {title}  ({project_slug})")
        tracker.start(project_title=title, voice_name=voice_id or "dervis", total_lines=len(lines))

        proj_dir = safe_join(PRODUCTION_OUT, project_slug)
        os.makedirs(proj_dir, exist_ok=True)

        # 1) Ses + kelime zamanlaması (Cloudflare /api/v1/automate-tts kilitli reçete + %100 doğrulama)
        tracker.update_step(2, "Seslendirme & Senkronizasyon",
                            f"{len(lines)} sahne seslendiriliyor ve kilitli ses reçetesi doğrulanıyor...", 30, 40)
        voice_result = synthesize_and_align(
            lines, proj_dir, voice_id=voice_id or "0069", custom_audio_path=custom_audio_path
        )
        duration = voice_result["duration_seconds"]
        word_count = voice_result["word_count"]
        audio_filename = voice_result.get("audio_filename") or os.path.basename(voice_result["audio_path"])
        print(f"   ✓ Ses: {duration:.2f} sn, {word_count} kelime ({audio_filename})")
        if voice_result.get("verification_message"):
            print(f"   🔐 {voice_result['verification_message']}")
            tracker.log(voice_result["verification_message"])

        wps = word_count / max(1.0, duration)
        wps_min = float(active_style.get("wps_min", 0.90))
        wps_max = float(active_style.get("wps_max", 2.50))
        pace_note = None
        if wps > wps_max:
            pace_note = f"Tempo yüksek ({wps:.2f} kelime/sn · {active_style['name']} hedefi ≤ {wps_max:.2f}): metni sadeleştirmeyi düşünün."
        elif wps < wps_min:
            pace_note = f"Tempo çok düşük ({wps:.2f} kelime/sn · {active_style['name']} hedefi ≥ {wps_min:.2f}): metin uzatılabilir."
        if pace_note:
            tracker.log(pace_note)

        # 2) Render
        tracker.update_step(3, "30 FPS Remotion Dikey Render",
                            "1080x1920 2D Canvas sahneler derleniyor...", 65, 60)
        final_mp4 = os.path.join(proj_dir, f"{project_slug}.mp4")
        if os.path.exists(final_mp4):
            try:
                os.remove(final_mp4)
            except OSError:
                pass
        pano_path = os.path.join(proj_dir, "pano.jpg")
        if os.path.exists(pano_path):
            try:
                os.remove(pano_path)
            except OSError:
                pass

        sfx_enabled = bool(st.get("enable_sfx", False)) if enable_sfx is None else bool(enable_sfx)
        active_meal = str(preferred_meal or st.get("preferred_meal") or "diyanet_vakfi").strip() or "diyanet_vakfi"
        props_file = None
        if target["generic"]:
            with open(voice_result["kelimeler_path"], "r", encoding="utf-8") as f:
                words = json.load(f)

            scene_specs = build_scene_specs(
                lines,
                project_slug,
                title=title,
                words=words,
                duration=duration,
                narration_style=active_style,
                preferred_meal=active_meal,
            )
            atomic_write_json(voice_result["kelimeler_path"], words)

            # K-10: Tek parça senkron 3-katmanlı melodisiz stereo master SFX şeridi
            master_sfx_bundle = build_master_sfx_props_bundle(
                scene_specs,
                words=words,
                duration=duration,
                project_slug=project_slug,
                public_project_dir=os.path.dirname(voice_result["kelimeler_path"]),
                title=title,
                narration_style_id=active_style["id"],
                narrator_wav_path=voice_result.get("audio_path"),
                enable_sfx=sfx_enabled,
            )
            cinema_sfx_bed_rel = str(master_sfx_bundle.get("cinemaSfxBedFile") or "")

            props = {
                "slug": project_slug,
                "title": title,
                "words": words,
                "audioDurationSec": duration,
                "audioFile": f"{project_slug}/{audio_filename}",
                "enableSfx": sfx_enabled,
                "ambientMusicFile": _select_ambient_music_file(active_style, title, lines),
                "cinemaSfxBedFile": cinema_sfx_bed_rel,
                "masterSfxMeta": master_sfx_bundle.get("masterSfxMeta") or {},
                "audioMix": {
                    "voiceGain": float(st.get("mix_voice_gain", 1.0) or 1.0),
                    "ambientGain": float(st.get("mix_ambient_gain", 1.0) or 1.0),
                    "sfxGain": float(st.get("mix_sfx_gain", 1.0) or 1.0),
                },
                "animationStyle": "2d_canvas",
                "narrationStyle": active_style["id"],
                "narrationStyleName": active_style["name"],
                "preferredMeal": active_meal,
                "voiceName": voice_result.get("voice", "10kalp"),
                "voiceId": voice_result.get("voice_id", "0069"),
                "voiceTitle": voice_result.get("voice_title", ""),
                "useCharacter": False,
                "characterImageUrl": None,
                "katalogSummary": build_katalog_summary(scene_specs),
                "sceneSpecs": scene_specs,
            }
            props_file = os.path.join(proj_dir, "props.json")
            atomic_write_json(props_file, props)
            validate_render_props_file(props_file, require_generic_contract=True)

        _render(
            target["entry"],
            target["composition"],
            final_mp4,
            props_file,
            stage_project_dir=proj_dir,
            stage_slug=project_slug,
        )
        if not sfx_enabled and voice_result.get("audio_path"):
            _remux_direct_audio(final_mp4, voice_result["audio_path"])
        reels_master = _master_final_mp4_audio_reels(final_mp4)
        if reels_master and reels_master.get("applied"):
            print(
                f"   🎚️ Reels Master (-14 LUFS): {reels_master['before_lufs']:.1f} → {reels_master['after_lufs']:.1f} LUFS "
                f"(TP {reels_master['before_tp_dbfs']:.1f} → {reels_master['after_tp_dbfs']:.1f} dBFS)"
            )
        size_mb = os.path.getsize(final_mp4) / 1024 / 1024
        print(f"   ✓ Video: {final_mp4} ({size_mb:.2f} MB)")

        # 3) Kalite denetimi
        tracker.update_step(4, "48-Kare Kalite Denetimi",
                            "48 kare taranıyor: boş kare, kontrast ve hareket kontrolü...", 88, 8)
        pano_path = os.path.join(proj_dir, "pano.jpg")
        critic = generate_and_evaluate_pano(final_mp4, pano_path, duration)
        score = critic.get("score") if critic.get("status") == "success" else None
        notes = critic.get("notes") or ([critic["message"]] if critic.get("message") else [])
        if pace_note:
            notes = [pace_note] + list(notes)
        if score is None:
            tracker.log(f"⚠️ Kalite denetimi yapılamadı: {critic.get('message')}")
        print(f"   🏆 Kalite puanı: {score if score is not None else 'hesaplanamadı'}")

        # 4) Hafıza + temizlik
        ts_nocache = int(time.time())
        self._append_history({
            "id": f"vid_{ts_nocache}_{project_slug}",
            "title": title,
            "category": category,
            "narration_style": active_style["id"],
            "narration_style_name": active_style["name"],
            "duration_seconds": round(duration, 2),
            "word_count": word_count,
            "quality_score": score,
            "quality_notes": notes,
            "status": "mastered" if score is not None else "rendered",
            "created_at": datetime.now().isoformat(),
            "output_path": os.path.relpath(final_mp4, BASE_DIR).replace(os.sep, "/"),
            "pano_path": os.path.relpath(pano_path, BASE_DIR).replace(os.sep, "/"),
        })
        cleaned = clean_temp_artifacts(proj_dir)
        print(f"   🧹 Temizlenen geçici dosya: {cleaned / 1024:.1f} KB")

        result_pkg = {
            "project_slug": project_slug,
            "title": title,
            "video_url": f"/cache/projeler/{project_slug}/{project_slug}.mp4?v={ts_nocache}",
            "pano_url": f"/cache/projeler/{project_slug}/pano.jpg?v={ts_nocache}",
            "audio_url": f"/cache/projeler/{project_slug}/{audio_filename}?v={ts_nocache}",
            "score": score,
            "notes": notes,
            "duration": duration,
            "word_count": word_count,
        }
        tracker.complete(result_pkg)
        return {
            "status": "success",
            "video_path": final_mp4,
            "pano_path": pano_path,
            "audio_path": voice_result.get("audio_path"),
            "audio_url": result_pkg["audio_url"],
            "source_endpoint": voice_result.get("source_endpoint"),
            "verified_wav_path": voice_result.get("verified_wav_path"),
            "verified_info_json_path": voice_result.get("verified_info_json_path"),
            "verification_ok": voice_result.get("verification_ok"),
            "verification_message": voice_result.get("verification_message"),
            "recipe_fingerprint": voice_result.get("recipe_fingerprint"),
            "badge_tag": voice_result.get("badge_tag"),
            "voice_verification": voice_result.get("voice_verification"),
            "score": score,
            "notes": notes,
            "duration": duration,
            "word_count": word_count,
        }
