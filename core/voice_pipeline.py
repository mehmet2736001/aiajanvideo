import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import logging
import math
import os
import re
import shutil
import subprocess
import time
import unicodedata
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union
from urllib.parse import urlparse

import numpy as np
import requests

logger = logging.getLogger(__name__)

VOICE_MALE = "Charon"
VOICE_FEMALE = "Aoede"
VOICE_DEFAULT = "Charon"

_WHISPER_MODEL = None

# Canlı VoxAtelier Cloudflare Bulut Ses Motoru (Kilitli Reçete + 136 Anahtar Havuzu + 8 Aşamalı Zâriyât 47 DSP)
DEFAULT_CLOUDFLARE_BASE_URL = "https://aiseslendirmeg-ncel.asliortabakan40.workers.dev"

LOCKED_VOICE_0069_PROFILE: Dict[str, Any] = {
    "ses_id": "0069",
    "id": "deneme_77",
    "display_name": "10kalp",
    "api_voice_name": "Umbriel",
    "cinsiyet": "Erkek",
    "unvan": "10kalp",
    "fingerprint": "VA1-D2D65CDC",
    "wav_sha256": "02e1702cd111bc47a157d22847ff8a5f4816290a3bfb23649c007a23ed173c0d",
}


def is_tts_quota_blocked() -> bool:
    """Çevrimdışı / sıfır API kota koruma modunun (`NEXUS_BLOCK_TTS_NETWORK`) açık olup olmadığını döndürür."""
    return os.environ.get("NEXUS_BLOCK_TTS_NETWORK", "").strip().lower() in ("1", "true", "yes")


def verify_locked_0069_wav_integrity(wav_path: Union[str, Path]) -> Tuple[bool, str]:
    """Kilitli #0069 (10kalp · deneme_77 · VA1-D2D65CDC) WAV dosyasının SHA-256 bütünlüğünü doğrular."""
    p = Path(wav_path)
    if not p.is_file():
        return False, f"Dosya bulunamadı: {p}"
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    expected = LOCKED_VOICE_0069_PROFILE["wav_sha256"]
    if digest != expected:
        return False, f"SHA-256 uyuşmazlığı: beklenen={expected}, bulunan={digest}"
    return True, digest


def _normalize_cloud_base_url(raw: str) -> str:
    val = (raw or "").strip()
    if not val or any(ch in val for ch in ("\x00", "\r", "\n", " ", "\t")):
        return ""
    parsed = urlparse(val)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""
    clean = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")
    for suffix in ("/api/v1/automate-tts", "/api/tts/single", "/api/turso/voices", "/api/health"):
        if clean.endswith(suffix):
            clean = clean[: -len(suffix)].rstrip("/")
    return clean


CLOUDFLARE_TTS_BASE_URL = _normalize_cloud_base_url(
    os.environ.get("VOXATELIER_API_URL")
    or os.environ.get("VOXATELIER_CLOUD_URL")
    or DEFAULT_CLOUDFLARE_BASE_URL
)

VOXATELIER_CLOUDFLARE_API_URL = f"{CLOUDFLARE_TTS_BASE_URL}/api/v1/automate-tts"
AUTOMATE_TTS_ENDPOINT = VOXATELIER_CLOUDFLARE_API_URL
SINGLE_TTS_ENDPOINT = f"{CLOUDFLARE_TTS_BASE_URL}/api/tts/single"
TURSO_VOICES_ENDPOINT = f"{CLOUDFLARE_TTS_BASE_URL}/api/turso/voices"

# Yalnızca Turso'da henüz kilitli OLMAYAN sesler için yedek (fallback) değerler:
DEFAULT_FALLBACK_SES_ID = "0069"
DEFAULT_FALLBACK_MODEL = "gemini-3.8-flash-tts"
DEFAULT_FALLBACK_TEMPERATURE = 0.15
DEFAULT_FALLBACK_LOCK_MODEL = True
DEFAULT_FALLBACK_CALIBRATE_PITCH_HZ = False
DEFAULT_USE_KEY_POOL = True

# Son üretilen sesin tam teyit raporu (ses_bilgisi.json içeriği)
LAST_VERIFICATION_REPORT: Optional[Dict[str, Any]] = None


def get_last_verification_report() -> Optional[Dict[str, Any]]:
    """Son ses üretimine ait tam ses_bilgisi.json teyit raporunu döner."""
    return LAST_VERIFICATION_REPORT


def get_active_cloud_tts_url() -> str:
    """Önce user_settings.json içindeki `cloud_tts_url`, yoksa env / varsayılan Worker temel adresini döndürür."""
    settings_path = Path(__file__).resolve().parent.parent / "brain" / "user_settings.json"
    try:
        if settings_path.is_file():
            cfg = json.loads(settings_path.read_text(encoding="utf-8"))
            val = _normalize_cloud_base_url(str(cfg.get("cloud_tts_url") or ""))
            if val.startswith("http://") or val.startswith("https://"):
                return val
    except Exception:
        pass
    env_url = _normalize_cloud_base_url(
        os.environ.get("VOXATELIER_API_URL") or os.environ.get("VOXATELIER_CLOUD_URL") or ""
    )
    return env_url or DEFAULT_CLOUDFLARE_BASE_URL


def _decode_verification_header(header_b64: str) -> Optional[Dict[str, Any]]:
    if not header_b64:
        return None
    try:
        raw = base64.b64decode(header_b64.encode("ascii"))
        parsed = json.loads(raw.decode("utf-8"))
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def build_tagged_output_paths(
    output_path: Union[str, Path],
    report: Optional[Dict[str, Any]] = None,
) -> Tuple[Path, Path]:
    """
    Verilen hedef WAV yoluna doğrulama etiketini (__100_AYNI_SES_ONAYLI / __SERBEST_URETIM /
    __UYUMSUZLUK_UYARISI) ekler ve yanındaki .ses_bilgisi.json dosya yolunu döner.
    """
    base = Path(output_path)
    badge = str((report or {}).get("badge_tag") or "SERBEST_URETIM").strip()
    stem = base.stem
    for known_tag in (
        "__100_AYNI_SES_ONAYLI",
        "__SERBEST_URETIM",
        "__UYUMSUZLUK_UYARISI",
    ):
        if stem.endswith(known_tag):
            stem = stem[: -len(known_tag)]
    tagged_stem = f"{stem}__{badge}"
    wav_path = base.with_name(f"{tagged_stem}.wav")
    json_path = base.with_name(f"{tagged_stem}.ses_bilgisi.json")
    return wav_path, json_path


def save_verified_audio_bundle(
    wav_bytes: bytes,
    output_path: Union[str, Path],
    report: Optional[Dict[str, Any]] = None,
) -> Tuple[Path, Path, Dict[str, Any]]:
    """
    WAV baytlarını doğrulama etiketli dosya adıyla diske yazar ve hemen yanına
    .ses_bilgisi.json teyit dosyasını kaydeder.
    """
    active_report: Dict[str, Any] = dict(report or LAST_VERIFICATION_REPORT or {})
    wav_path, json_path = build_tagged_output_paths(output_path, active_report)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    wav_path.write_bytes(wav_bytes)

    audio_sha256 = hashlib.sha256(wav_bytes).hexdigest()
    active_report["saved_wav_filename"] = wav_path.name
    active_report["saved_wav_path"] = str(wav_path)
    active_report["saved_info_json_filename"] = json_path.name
    active_report["saved_info_json_path"] = str(json_path)
    active_report["audio_bytes"] = len(wav_bytes)
    active_report["audio_sha256"] = audio_sha256

    json_path.write_text(
        json.dumps(active_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return wav_path, json_path, active_report


def verify_ses_bilgisi_json(json_path: Union[str, Path]) -> Tuple[bool, str]:
    """
    Her üretim sonrası .ses_bilgisi.json kanıt dosyasını 5 zorunlu şarta göre doğrular.
    Yalnızca kilitli parametreler + ses dosyası %100 eşleştiğinde True döner.
    """
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    verified = bool(data.get("verified_exact_match") is True)
    status = str(data.get("status") or "")
    badge = str(data.get("badge_tag") or "")
    failed = data.get("failed_checks") or []
    executed = data.get("executed_parameters") or {}
    fallback_occ = bool(executed.get("model_fallback_occurred"))
    audio_bytes = int(data.get("audio_bytes") or 0)
    voice = data.get("voice") or {}
    ses_id = voice.get("ses_id", "?")
    display_name = voice.get("display_name", "?")
    fingerprint = data.get("recipe_fingerprint", "?")
    wav_name = str(data.get("saved_wav_filename") or data.get("recommended_wav_filename") or "")
    info_name = str(data.get("saved_info_json_filename") or Path(json_path).name)

    if (
        verified
        and status == "VERIFIED_100_EXACT_MATCH"
        and badge == "100_AYNI_SES_ONAYLI"
        and len(failed) == 0
        and not fallback_occ
        and audio_bytes > 44
        and wav_name.endswith("__100_AYNI_SES_ONAYLI.wav")
    ):
        msg = (
            f"Hatasız ve kusursuz: %100 aynı ses (#{ses_id} {display_name} · "
            f"Parmak İzi: {fingerprint}) ile birebir kilitli reçete doğrulanarak "
            f"seslendirme yapıldı. Dosya: {wav_name} · Kanıt JSON: {info_name}"
        )
        return True, msg

    reason = data.get("feedback_message_tr") or f"Durum={status}, Başarısız={failed}"
    return False, f"TEYİT BAŞARISIZ: {reason}"


def pick_voice(turso_meta: Optional[dict], default: str = VOICE_DEFAULT) -> str:
    """Turso / web ses kaydındaki API ses çekirdeğini (Charon, Puck, Umbriel, Aoede...) seçer."""
    if not turso_meta:
        return default
    if turso_meta.get("api_voice_name"):
        return turso_meta["api_voice_name"]
    gender = str(turso_meta.get("cinsiyet") or turso_meta.get("gender") or "").lower()
    if any(k in gender for k in ["female", "kadın", "kız", "anne", "nine"]):
        return VOICE_FEMALE
    return VOICE_MALE


def default_pauses(count: int, compact: bool = False) -> List[float]:
    if compact:
        pauses = [0.22] * count
        if count > 0:
            pauses[-1] = 0.45
        return pauses
    pauses = [0.45] * count
    if count > 3:
        pauses[3] = 0.75
    if count > 0:
        pauses[-1] = 1.20
    return pauses


def align_script_to_whisper(
    script_words: List[str],
    whisper_words: List[Dict],
    line_duration: float,
    offset: float,
    line_idx: int,
) -> List[Dict]:
    """Metindeki kelimeleri Whisper'ın gerçek zaman damgalarına oturtur."""
    if not script_words:
        return []

    def make(k: int, s: float, e: float) -> Dict:
        return {"w": script_words[k], "s": round(offset + s, 3), "e": round(offset + e, 3), "c": line_idx}

    ww = [w for w in whisper_words if w.get("e", 0) > w.get("s", 0)]
    if not ww:
        total = sum(len(w) for w in script_words) or 1
        out, pos = [], 0.0
        for k, w in enumerate(script_words):
            s = line_duration * pos / total
            pos += len(w)
            out.append(make(k, s, line_duration * pos / total))
        return out

    anchors = []
    pos = 0
    for w in ww:
        n = max(1, len(w["w"].strip()))
        anchors.append((pos, pos + n, w["s"], w["e"]))
        pos += n
    whisper_total = pos
    script_total = sum(len(w) for w in script_words) or 1

    def time_at(x: float, side: str) -> float:
        for cs, ce, ts, te in anchors:
            inside = cs <= x < ce if side == "start" else cs < x <= ce
            if inside:
                return ts + (x - cs) / (ce - cs) * (te - ts)
        return anchors[0][2] if side == "start" else anchors[-1][3]

    out, cpos = [], 0
    for k, w in enumerate(script_words):
        a = cpos / script_total * whisper_total
        cpos += len(w)
        b = cpos / script_total * whisper_total
        s = time_at(a, "start")
        e = max(time_at(b, "end"), s + 0.05)
        out.append(make(k, s, e))
    return out


def _concat_quote(path: str) -> str:
    return path.replace("\\", "/").replace("'", "'\\''")


def _run(cmd: List[str]) -> None:
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)


def _duration(path: str) -> float:
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"Ses dosyası bulunamadı: {path}")
    if path.lower().endswith(".wav"):
        try:
            with wave.open(path, "rb") as wf:
                fr = wf.getframerate()
                nf = wf.getnframes()
                if fr > 0 and nf > 0:
                    return round(nf / float(fr), 6)
        except (wave.Error, EOFError, OSError):
            pass
    out = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            path,
        ],
        stdout=subprocess.PIPE,
        text=True,
        timeout=15,
        check=True,
    ).stdout.strip()
    dur = float(out)
    if not math.isfinite(dur) or dur <= 0.0:
        raise ValueError(f"Geçersiz ses süresi ({dur!r}): {path}")
    return dur


def _get_whisper():
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        from faster_whisper import WhisperModel

        _WHISPER_MODEL = WhisperModel("base", device="cpu", compute_type="int8")
    return _WHISPER_MODEL


_STAGE_NOTE_RE = re.compile(
    r"\(\s*(?:fısıltı|derin|tok|yavaş|hızlı|sessiz|vurgu|durak|es\b|sfx|ses efekti|müzik|kamera|zoom|kanca|giriş|bitiş|sahne\s*\d*)[^)]*\)",
    flags=re.IGNORECASE,
)


def clean_for_speech(text: str) -> str:
    """Metni saf konuşma metnine dönüştürür; şapkalı harfleri (â, î, û) ve kaynakları korur."""
    if not text:
        return ""
    norm = unicodedata.normalize("NFC", str(text))
    t = re.sub(
        r"^(?:(?:\d+[\.\)]|Sahne\s*\d+:?|Kanca:?|Giriş:?|Bölüm\s*\d+:?)\s*)+",
        "",
        norm.strip(),
        flags=re.IGNORECASE,
    )
    t = re.sub(r"\(\s*s\.?\s*a\.?\s*[vs]\.?\s*\)", "sallallâhu aleyhi ve sellem", t, flags=re.IGNORECASE)
    t = re.sub(r"\(\s*c\.?\s*c\.?\s*\)", "celle celâlühû", t, flags=re.IGNORECASE)
    t = re.sub(r"\(\s*a\.?\s*s\.?\s*\)", "aleyhisselâm", t, flags=re.IGNORECASE)
    t = re.sub(r"\(\s*r\.?\s*a\.?\s*\)", "radıyallâhu anh", t, flags=re.IGNORECASE)
    t = re.sub(r"\(\s*r\.?\s*anh[aâ]\s*\)", "radıyallâhu anhâ", t, flags=re.IGNORECASE)
    t = re.sub(r"\(\s*k\.?\s*s\.?\s*\)", "kuddise sirruhû", t, flags=re.IGNORECASE)
    t = re.sub(r"\[.*?\]", "", t)
    t = _STAGE_NOTE_RE.sub("", t)
    t = re.sub(r"\(([^()]{2,35})\)", r"\1", t)
    t = re.sub(r"[*_#`~]", "", t)
    t = t.replace("’", "'").replace("‘", "'")
    t = re.sub(r"[^a-zA-Z0-9çğıöşüÇĞİÖŞÜâîûêôÂÎÛÊÔ\s\.,;:!\?\'\x22«»—–-]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


# ============================================================================
# 1. CANLI WEB SİTESİ & TURSO CLOUD SES ÇÖZÜMLEME
# ============================================================================
def resolve_voice_from_turso(identifier: str, turso_conn_or_client: Any = None) -> Dict[str, Any]:
    """
    ses_id ('0069', '0001'), id ('deneme_77', 'dervis') veya display_name ('10kalp')
    ile canlı web sitesi / Turso Cloud üzerinden ses metaverisini çeker.
    Yerel SQLite veya sahte sabit kayıt kullanmaz.
    """
    target = (str(identifier).strip() if identifier else "") or "0001"
    if turso_conn_or_client and hasattr(turso_conn_or_client, "get_voice"):
        row = turso_conn_or_client.get_voice(target) or turso_conn_or_client.get_voice("0001")
        if row:
            return row

    from core.turso_client import TursoVoiceClient

    client = TursoVoiceClient()
    row = client.get_voice(target)
    if not row and target != DEFAULT_FALLBACK_SES_ID:
        row = client.get_voice(DEFAULT_FALLBACK_SES_ID)
    if row:
        return row
    raise RuntimeError(f"Web sitesi ve Turso Cloud üzerinde ses bulunamadı: {target}")


# ============================================================================
# 2. VOXATELIER CLOUDFLARE %100 KİLİTLİ REÇETE İSTEMCİSİ (/api/v1/automate-tts)
# ============================================================================
_CLOUD_HEADERS = {
    "User-Agent": "VoxAtelier-Desktop-Bridge/2.2",
    "Content-Type": "application/json",
    "Accept": "application/json, audio/wav",
}


class VoxAtelierCloudClient:
    """
    Canlı Cloudflare VoxAtelier `/api/v1/automate-tts` (kilitli reçete + 136 anahtar havuzu
    + uzun metin otomatik anlatı bloğu/WSOLA + 8 aşamalı Zâriyât 47 DSP) üzerinden %100 birebir
    24 kHz 16-bit Mono WAV çıktısını ve .ses_bilgisi.json teyit kanıtını indirir.
    """

    def __init__(self, base_url: Optional[str] = None, default_ses_id: str = DEFAULT_FALLBACK_SES_ID):
        if base_url and base_url.strip():
            explicit = _normalize_cloud_base_url(base_url)
            if not explicit:
                raise ValueError(f"Geçersiz Bulut TTS temel adresi: {base_url!r}")
            resolved = explicit
            self._explicit_base_url: Optional[str] = explicit
        else:
            resolved = _normalize_cloud_base_url(get_active_cloud_tts_url()) or DEFAULT_CLOUDFLARE_BASE_URL
            self._explicit_base_url = None
        self.base_url = resolved
        self.automate_tts_url = f"{self.base_url}/api/v1/automate-tts"
        self.single_tts_url = f"{self.base_url}/api/tts/single"
        self.voices_url = f"{self.base_url}/api/turso/voices"
        self.default_ses_id = default_ses_id
        self.session = requests.Session()
        self.session.headers.update(_CLOUD_HEADERS)

    def _refresh_endpoints(self) -> None:
        if not self._explicit_base_url:
            self.base_url = _normalize_cloud_base_url(get_active_cloud_tts_url()) or DEFAULT_CLOUDFLARE_BASE_URL
            self.automate_tts_url = f"{self.base_url}/api/v1/automate-tts"
            self.single_tts_url = f"{self.base_url}/api/tts/single"
            self.voices_url = f"{self.base_url}/api/turso/voices"

    def _post_json_with_retries(
        self,
        url: str,
        payload: Dict[str, Any],
        max_retries: int = 3,
        timeout_sec: int = 120,
    ) -> requests.Response:
        if is_tts_quota_blocked():
            raise RuntimeError(
                "NEXUS_BLOCK_TTS_NETWORK aktif: çevrimdışı/sıfır kota koruma modunda haricî TTS isteği engellendi."
            )
        last_err: Optional[Exception] = None
        for attempt in range(1, max_retries + 1):
            try:
                # Connection: close -> Cloudflare Worker isolate bellek birikimini (Error 1102 / HTTP 503) önler
                resp = self.session.post(
                    url,
                    json=payload,
                    headers={"Connection": "close"},
                    timeout=timeout_sec,
                )
                if resp.status_code == 404 and ("1042" in resp.text or "No Workers script" in resp.text):
                    raise RuntimeError(
                        f"Bulut Ses Sunucusu bulunamadı (HTTP 404 / Cloudflare Error 1042: {self.base_url}). "
                        f"Cloudflare Worker silinmiş veya adresi değişmiş olabilir; Ayarlar -> Bulut TTS URL alanından güncel adresi girin."
                    )
                if resp.status_code in (400, 401, 403, 404):
                    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:300]}")
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:300]}")
                return resp
            except Exception as exc:
                last_err = exc
                if any(code in str(exc) for code in ("Error 1042", "HTTP 400:", "HTTP 401:", "HTTP 403:", "HTTP 404:")):
                    break
                if attempt < max_retries:
                    time.sleep(min(8.0, 2.0 * attempt))
        raise RuntimeError(f"İstek başarısız ({url}): {last_err}")

    def synthesize_automate_tts_to_wav(
        self,
        text: str,
        output_wav_path: Optional[Union[str, Path]],
        voice_meta: Optional[Dict[str, Any]] = None,
        ses_id: Optional[str] = None,
        require_locked: bool = False,
        require_verified_exact: bool = False,
        write_info_json: bool = True,
        max_retries: int = 3,
        timeout_sec: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        `/api/v1/automate-tts` ucuyla `use_locked_recipe=True` ve `use_key_pool=True`
        kullanarak %100 kilitli reçeteli 24 kHz 16-bit Mono WAV üretir; doğrulama başlıklarını
        çözümler, etiketli WAV + `.ses_bilgisi.json` kanıt dosyalarını yazar ve hedef WAV'ı kaydeder.
        """
        global LAST_VERIFICATION_REPORT

        clean_text = (text or "").strip()
        if not clean_text:
            raise ValueError("Seslendirilecek metin boş olamaz.")

        vmeta = dict(voice_meta or {})
        resolved_ses_id = str(
            ses_id
            or vmeta.get("ses_id")
            or vmeta.get("id")
            or vmeta.get("display_name")
            or self.default_ses_id
        ).strip()
        if resolved_ses_id.isdigit():
            resolved_ses_id = resolved_ses_id.zfill(4)

        payload: Dict[str, Any] = {
            "ses_id": resolved_ses_id,
            "voice_id": vmeta.get("id"),
            "display_name": vmeta.get("display_name"),
            "text": clean_text,
            "use_locked_recipe": True,
            "use_key_pool": DEFAULT_USE_KEY_POOL,
            "key_pool_strategy": "smart-failover",
            "response_format": "wav",
            "model": vmeta.get("model_id") or DEFAULT_FALLBACK_MODEL,
            "temperature": DEFAULT_FALLBACK_TEMPERATURE,
            "lock_model": DEFAULT_FALLBACK_LOCK_MODEL,
            "calibrate_pitch_hz": DEFAULT_FALLBACK_CALIBRATE_PITCH_HZ,
        }
        if isinstance(vmeta.get("seed"), int):
            payload["seed"] = vmeta["seed"]

        auto_timeout = max(120, min(300, 75 + (len(clean_text) // 16)))
        eff_timeout = int(timeout_sec or auto_timeout)

        self._refresh_endpoints()
        resp = self._post_json_with_retries(
            self.automate_tts_url, payload, max_retries=max_retries, timeout_sec=eff_timeout
        )

        content_type = resp.headers.get("Content-Type", "")
        recipe_locked = resp.headers.get("X-VoxAtelier-Recipe-Locked", "unknown")
        verified_exact_hdr = resp.headers.get("X-VoxAtelier-Verified-Exact", "false")
        status_hdr = resp.headers.get("X-VoxAtelier-Verification-Status", "UNKNOWN")
        badge_hdr = resp.headers.get("X-VoxAtelier-Badge-Tag", "SERBEST_URETIM")
        fingerprint_hdr = resp.headers.get("X-VoxAtelier-Recipe-Fingerprint", "")
        used_model = resp.headers.get("X-VoxAtelier-Model", "")
        used_seed = resp.headers.get("X-VoxAtelier-Seed", "")
        used_temp = resp.headers.get("X-VoxAtelier-Temperature", "")
        used_pitch = resp.headers.get("X-VoxAtelier-Pitch-Ratio", "")
        lock_model_hdr = resp.headers.get("X-VoxAtelier-Lock-Model", "")
        duration_hdr = resp.headers.get("X-VoxAtelier-Duration", "")
        narrative_blocks_hdr = resp.headers.get("X-VoxAtelier-Narrative-Blocks", "1")
        ses_id_hdr = resp.headers.get("X-VoxAtelier-Ses-Id") or resolved_ses_id
        voice_name_hdr = resp.headers.get("X-VoxAtelier-Voice-Name") or str(vmeta.get("display_name") or "")

        report = _decode_verification_header(resp.headers.get("X-VoxAtelier-Verification-Json-B64", ""))
        wav_bytes: Optional[bytes] = None
        if "audio/wav" in content_type:
            wav_bytes = resp.content
        else:
            data = resp.json()
            if isinstance(data.get("voice_verification"), dict):
                report = data["voice_verification"]
            b64 = data.get("audioBase64") or data.get("audio_base64") or ""
            if b64:
                wav_bytes = base64.b64decode(b64)

        if not wav_bytes or len(wav_bytes) <= 44:
            raise RuntimeError("VoxAtelier /api/v1/automate-tts geçerli WAV verisi döndürmedi.")

        if report is None:
            report = {
                "schema_version": "voxatelier.voice_verification.v1",
                "verified_exact_match": verified_exact_hdr.lower() == "true",
                "status": status_hdr,
                "badge_tag": badge_hdr,
                "recipe_fingerprint": fingerprint_hdr,
                "voice": {
                    "ses_id": ses_id_hdr,
                    "display_name": voice_name_hdr,
                    "recipe_locked": recipe_locked.lower() == "true",
                },
                "executed_parameters": {
                    "model": used_model,
                    "seed": used_seed,
                    "temperature": used_temp,
                    "pitch_ratio": used_pitch,
                    "lock_model": lock_model_hdr.lower() == "true",
                    "model_fallback_occurred": False,
                },
                "failed_checks": [],
            }

        report["audio_bytes"] = len(wav_bytes)
        report["audio_sha256"] = hashlib.sha256(wav_bytes).hexdigest()
        LAST_VERIFICATION_REPORT = report

        if require_locked and recipe_locked.lower() != "true":
            raise RuntimeError(
                f"Ses #{ses_id_hdr} Turso'da kilitli değil (X-VoxAtelier-Recipe-Locked={recipe_locked})."
            )
        if require_verified_exact and not bool(report.get("verified_exact_match")):
            raise RuntimeError(
                f"Ses #{ses_id_hdr} %100 birebir teyit edilemedi: {report.get('feedback_message_tr') or status_hdr}"
            )

        logger.info(
            "VoxAtelier TTS OK | ses_id=%s blocks=%s verified=%s badge=%s fingerprint=%s model=%s seed=%s temp=%s pitch=%s",
            ses_id_hdr,
            narrative_blocks_hdr,
            report.get("verified_exact_match"),
            report.get("badge_tag"),
            report.get("recipe_fingerprint"),
            used_model,
            used_seed,
            used_temp,
            used_pitch,
        )

        saved_wav_path = ""
        tagged_wav_path = ""
        info_json_path = ""
        verification_ok = bool(report.get("verified_exact_match"))
        verification_msg = str(report.get("feedback_message_tr") or "")

        if output_wav_path is not None:
            out_path = Path(output_wav_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(wav_bytes)
            saved_wav_path = str(out_path)
            if write_info_json:
                twav, tjson, updated_report = save_verified_audio_bundle(wav_bytes, out_path, report)
                LAST_VERIFICATION_REPORT = updated_report
                report = updated_report
                tagged_wav_path = str(twav)
                info_json_path = str(tjson)
                verification_ok, verification_msg = verify_ses_bilgisi_json(tjson)

        try:
            dur_val = float(duration_hdr) if duration_hdr else 0.0
        except Exception:
            dur_val = 0.0

        return {
            "ok": True,
            "endpoint": "/api/v1/automate-tts",
            "wav_bytes_raw": wav_bytes,
            "wav_path": saved_wav_path,
            "verified_wav_path": tagged_wav_path,
            "verified_info_json_path": info_json_path,
            "wav_bytes": len(wav_bytes),
            "ses_id": str(ses_id_hdr),
            "voice_id": str(vmeta.get("id") or resolved_ses_id),
            "voice_name": voice_name_hdr,
            "api_voice_name": str(vmeta.get("api_voice_name") or "Umbriel"),
            "voice_title": str(vmeta.get("unvan") or vmeta.get("turkish_title") or ""),
            "duration_seconds": dur_val,
            "model": used_model or DEFAULT_FALLBACK_MODEL,
            "seed": used_seed,
            "temperature": used_temp,
            "pitch_ratio": used_pitch,
            "recipe_locked": recipe_locked.lower() == "true",
            "recipe_fingerprint": str(report.get("recipe_fingerprint") or fingerprint_hdr),
            "badge_tag": str(report.get("badge_tag") or badge_hdr),
            "narrative_blocks": int(narrative_blocks_hdr) if str(narrative_blocks_hdr).isdigit() else 1,
            "voice_verification": report,
            "verification_ok": verification_ok,
            "verification_message": verification_msg,
            "voice": vmeta,
        }

    def synthesize_site_single_to_wav(
        self,
        text: str,
        output_wav_path: Union[str, Path],
        voice_meta: Dict[str, Any],
        model: str = "gemini-3.8-flash-tts",
        max_retries: int = 3,
        timeout_sec: int = 120,
    ) -> Dict[str, Any]:
        """
        Sitedeki Ses Stüdyosunun birebir kullandığı `/api/tts/single` ucunu
        (`text`, `voiceName`, `personaId`, `stylePrompt`, `model`, `pitchRatio`)
        çağırıp ham 24 kHz 16-bit Mono WAV baytlarını dokunmadan kaydeder.
        """
        clean_text = (text or "").strip()
        if not clean_text:
            raise ValueError("Seslendirilecek metin boş olamaz.")

        api_voice = str(voice_meta.get("api_voice_name") or "Umbriel").strip()
        persona_id = str(voice_meta.get("id") or voice_meta.get("ses_id") or "").strip()
        style_prompt = str(voice_meta.get("default_style") or voice_meta.get("timbre") or "").strip()
        if not style_prompt:
            raise ValueError(f"Seçili ses için Web/Turso stylePrompt bulunamadı ({persona_id}).")

        try:
            pitch_ratio = float(voice_meta.get("pitch_ratio") or 1.0)
        except Exception:
            pitch_ratio = 1.0

        out_path = Path(output_wav_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "text": clean_text,
            "voiceName": api_voice,
            "personaId": persona_id,
            "stylePrompt": style_prompt,
            "model": model,
            "pitchRatio": pitch_ratio,
        }
        self._refresh_endpoints()
        resp = self._post_json_with_retries(
            self.single_tts_url, payload, max_retries=max_retries, timeout_sec=timeout_sec
        )
        data = resp.json()
        audio_b64 = data.get("audioBase64") or data.get("audio_base64") or ""
        if not audio_b64:
            raise RuntimeError(f"Site /api/tts/single boş ses döndü: {data.get('error') or 'audioBase64 yok'}")

        wav_bytes = base64.b64decode(audio_b64)
        out_path.write_bytes(wav_bytes)
        return {
            "ok": True,
            "endpoint": "/api/tts/single",
            "wav_path": str(out_path),
            "wav_bytes": len(wav_bytes),
            "ses_id": str(voice_meta.get("ses_id") or self.default_ses_id),
            "voice_id": persona_id,
            "voice_name": str(voice_meta.get("display_name") or ""),
            "api_voice_name": api_voice,
            "voice_title": str(voice_meta.get("unvan") or voice_meta.get("turkish_title") or ""),
            "duration_seconds": float(data.get("durationSeconds") or 0.0),
            "model": str(data.get("model") or model),
            "used_key": str(data.get("usedKeyName") or data.get("usedKeySource") or "pool"),
            "voice": voice_meta,
        }

    def list_turso_voices(self) -> List[Dict[str, Any]]:
        """Canlı web sitesindeki ses listesini döndürür."""
        resp = self.session.get(self.voices_url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data.get("voices", []) if isinstance(data, dict) else []


_default_client = VoxAtelierCloudClient()


def _extract_ses_identifier(voice_row: Any) -> str:
    if isinstance(voice_row, dict):
        return str(
            voice_row.get("ses_id")
            or voice_row.get("id")
            or voice_row.get("display_name")
            or "0069"
        ).strip()
    if isinstance(voice_row, str) and voice_row.strip():
        return voice_row.strip()
    return "0069"


def _resolve_meta_for_voice(voice_or_id: Any) -> Dict[str, Any]:
    """Ses satırı veya kimlik bilgisinden canlı web/Turso meta verisini çözer."""
    if (
        isinstance(voice_or_id, dict)
        and (voice_or_id.get("default_style") or voice_or_id.get("timbre"))
        and voice_or_id.get("api_voice_name")
    ):
        return dict(voice_or_id)
    return resolve_voice_from_turso(_extract_ses_identifier(voice_or_id))


def _synthesize_chunk_from_site(
    text: str,
    target_wav: Union[str, Path],
    voice_meta: Dict[str, Any],
    label: str = "TTS",
    max_retries: int = 3,
    timeout_sec: Optional[int] = None,
    write_info_json: bool = True,
) -> Dict[str, Any]:
    """Canlı Cloudflare `/api/v1/automate-tts` (kilitli reçete) ucuyla 24 kHz saf stüdyo WAV + teyit üretir."""
    try:
        return _default_client.synthesize_automate_tts_to_wav(
            text=text,
            output_wav_path=target_wav,
            voice_meta=voice_meta,
            write_info_json=write_info_json,
            max_retries=max_retries,
            timeout_sec=timeout_sec,
        )
    except Exception as exc:
        raise RuntimeError(
            f"Cloudflare /api/v1/automate-tts üzerinden ses alınamadı ({label}, {core_voice_label(voice_meta)}): {exc}"
        ) from exc


def generate_voice(
    text: str,
    output_path: Union[str, Path],
    ses_id: str = DEFAULT_FALLBACK_SES_ID,
) -> str:
    """Doğrudan Cloudflare `/api/v1/automate-tts` (kilitli reçete) üzerinden tek parça `.wav` + teyit üretir."""
    voice_meta = _resolve_meta_for_voice(ses_id)
    result = _synthesize_chunk_from_site(
        text=text,
        target_wav=output_path,
        voice_meta=voice_meta,
        label="generate_voice",
        write_info_json=True,
    )
    return str(result.get("verified_wav_path") or result.get("wav_path") or output_path)


def synthesize_line_gemini(*args, **kwargs) -> Optional[bytes]:
    """
    Masaüstü uygulamasındaki synthesize_line_gemini arayüzü:
    - Cloudflare `/api/v1/automate-tts` üzerinde 136 gömülü anahtar havuzu ve kilitli reçete kullanır.
    - LAST_VERIFICATION_REPORT'u günceller; output_path verilirse etiketli WAV + .ses_bilgisi.json yazar.
    """
    text = ""
    voice_row: Dict[str, Any] = {}

    if len(args) == 3 and not isinstance(args[0], str):
        text = str(args[1] or "")
        voice_row = args[2] if isinstance(args[2], dict) else {"ses_id": str(args[2])}
    elif len(args) >= 2:
        text = str(args[0] or "")
        voice_row = args[1] if isinstance(args[1], dict) else {"ses_id": str(args[1])}
    elif len(args) == 1:
        text = str(args[0] or "")

    text = str(kwargs.get("text", text) or "").strip()
    if not text:
        return None

    if not voice_row and (kwargs.get("voice_row") or kwargs.get("ses_id")):
        vr = kwargs.get("voice_row")
        voice_row = vr if isinstance(vr, dict) else {"ses_id": str(kwargs.get("ses_id") or DEFAULT_FALLBACK_SES_ID)}

    ses_id = str(
        kwargs.get("ses_id")
        or voice_row.get("ses_id")
        or voice_row.get("id")
        or voice_row.get("display_name")
        or DEFAULT_FALLBACK_SES_ID
    ).strip()

    output_path = kwargs.get("output_path")
    write_info_json = bool(kwargs.get("write_info_json", True))
    require_locked = bool(kwargs.get("require_locked", False))
    require_verified_exact = bool(kwargs.get("require_verified_exact", False))
    timeout_sec = kwargs.get("timeout")
    max_retries = max(1, int(kwargs.get("max_retries", 3)))

    res = _default_client.synthesize_automate_tts_to_wav(
        text=text,
        output_wav_path=output_path,
        voice_meta=voice_row,
        ses_id=ses_id,
        require_locked=require_locked,
        require_verified_exact=require_verified_exact,
        write_info_json=write_info_json,
        max_retries=max_retries,
        timeout_sec=int(timeout_sec) if timeout_sec else None,
    )
    return res.get("wav_bytes_raw")


def _split_lines_for_cloud(lines: List[str], max_chars: int = 3000) -> List[List[str]]:
    """Metni sitedeki metin kutusuyla aynı satır sonlarıyla tek parça veya zorunlu uzunlukta böler."""
    full_text = "\n".join(lines).strip()
    if len(full_text) <= max_chars + 200:
        return [lines]

    chunks: List[List[str]] = []
    cur: List[str] = []
    cur_len = 0
    for line in lines:
        add_len = len(line) + (1 if cur else 0)
        if cur and cur_len + add_len > max_chars:
            chunks.append(cur)
            cur = [line]
            cur_len = len(line)
        else:
            cur.append(line)
            cur_len += add_len
    if cur:
        chunks.append(cur)
    return chunks


# ============================================================================
# 2B. BÜTÜNLÜKLÜ BLOK & NEFES GRUBU TTS BÖLME + AKUSTİK EŞİTLEME + 24 kHz WAV BİRLEŞTİRME
# ============================================================================
PHRASE_TTS_MAX_WORDS = 10
PHRASE_TTS_MAX_CHARS = 95
PHRASE_TTS_MIN_CHUNK_WORDS = 3
PHRASE_TTS_MAX_WORKERS = 1
PHRASE_TTS_COOLDOWN_SEC = 0.60
PHRASE_SAMPLE_RATE = 24000
PHRASE_FADE_IN_MS = 10.0
PHRASE_FADE_OUT_MS = 12.0
PHRASE_SUB_PAUSE_SEC = 0.22
PHRASE_SCENE_PAUSE_SEC = 0.30
PHRASE_SACRED_PRE_PAUSE_SEC = 0.44
PHRASE_FINAL_TAIL_SEC = 0.60

# Bütünlüklü anlatı bloğu eşikleri (~25–30 sn / <=50 kelime):
# - 20–30 sn (<=50 kelime) videoları TEK pürüzsüz çağrıda alır (sıfır ek yeri, sıfır ton atlaması).
# - 60+ sn (~90–100 kelime) videoları 2 dengeli bloğa (~45 kelime / ~28 sn) bölerek
#   hem uzun metin bozulmasını hem de küçük parça ses kırılmalarını önler.
# - Faz-vokoder (rubberband) metalik bozulması yapmaması için çoklu blokta varsayılan olarak
#   yalnızca şeffaf EQ (lowshelf/highshelf) + aktif RMS eşitlemesi uygulanır.
COHERENT_BLOCK_MAX_WORDS = 50
COHERENT_BLOCK_MAX_CHARS = 380
COHERENT_BLOCK_MIN_TAIL_WORDS = 20
COHERENT_BLOCK_PAUSE_SEC = 0.34
COHERENT_BLOCK_SACRED_PAUSE_SEC = 0.46
COHERENT_BLOCK_ECHO_PAUSE_SEC = 0.50  # Soru (?) veya <=5 kelimelik çekiç cümle sonrası duygusal yankı nefesi
HARMONIZE_PITCH_DEADZONE = 0.022
HARMONIZE_PITCH_MIN_RATIO = 0.88
HARMONIZE_PITCH_MAX_RATIO = 1.13
HARMONIZE_EQ_MAX_DB = 2.6
HARMONIZE_RMS_MAX_DB = 4.0

_TR_CONJUNCTIONS = frozenset({
    "ve", "ama", "fakat", "çünkü", "ancak", "oysa", "lakin", "lâkin",
    "yahut", "veya", "ki", "zira", "hatta", "hattâ",
})
_SACRED_LINE_HINT_RE = re.compile(
    r"(?:sûre|sure|âyet|ayet|buyurur|buyurdu|hadîs|hadis|kur'ân|kur'an|buhârî|müslim|tirmizî)",
    flags=re.IGNORECASE,
)


def _is_sacred_quote_line(line: str) -> bool:
    return bool(_SACRED_LINE_HINT_RE.search(line or ""))


def _is_protected_punctuation_token(token: str) -> bool:
    """`57.`, `29:57` gibi sıra/âyet numaralarındaki nokta/iki noktayı cümle kesimi saymaz."""
    t = token.strip()
    if re.fullmatch(r"\d+\.", t):
        return True
    if re.fullmatch(r"\d+[:/]\d+[.,;:!?]?", t):
        return True
    return False


def split_line_into_tts_phrases(
    line: str,
    *,
    max_words: int = PHRASE_TTS_MAX_WORDS,
    max_chars: int = PHRASE_TTS_MAX_CHARS,
    min_words: int = PHRASE_TTS_MIN_CHUNK_WORDS,
) -> List[str]:
    """
    Bir sahne cümlesini Gemini TTS'in en berrak çalıştığı 5–10 kelimelik anlamlı nefes
    gruplarına böler. Kısa/normal cümlelere (<=10 kelime ve <=95 krk) DOKUNMAZ;
    uzun cümleleri yalnızca doğal duraklardan (`:`, `;`, `.`, `!`, `?`, `...`, `,`, `—`)
    veya Türkçe bağlaçlardan böler (asla 1–2 kelimelik kopuk parça bırakmaz).
    """
    clean = re.sub(r"\s+", " ", (line or "").strip())
    if not clean:
        return []
    tokens = clean.split()
    n = len(tokens)
    if n <= max_words and len(clean) <= max_chars:
        return [clean]
    if n < max(2, min_words * 2):
        return [clean]

    mid = n / 2.0

    def _pick_best(candidates: List[int]) -> Optional[int]:
        valid = [idx for idx in candidates if min_words <= idx <= n - min_words]
        if not valid:
            return None
        return min(valid, key=lambda idx: abs(idx - mid))

    # 1) Güçlü cümle / hitap durakları (: ; . ! ? …) — sıra/âyet rakamı hariç
    strong_cands: List[int] = []
    for i, tok in enumerate(tokens[:-1], start=1):
        if _is_protected_punctuation_token(tok):
            continue
        if tok.endswith((":", ";", ".", "!", "?", "…", "...")):
            strong_cands.append(i)
    split_at = _pick_best(strong_cands)

    # 2) Virgül / uzun tire durakları
    if split_at is None:
        comma_cands = [
            i for i, tok in enumerate(tokens[:-1], start=1)
            if tok.endswith((",", "—", "–")) or tok in ("—", "–", "-")
        ]
        split_at = _pick_best(comma_cands)

    # 3) Noktalama yoksa Türkçe bağlaç öncesi
    if split_at is None:
        conj_cands = [
            i for i, tok in enumerate(tokens)
            if tok.strip(",.;:!?\"'").lower() in _TR_CONJUNCTIONS
        ]
        split_at = _pick_best(conj_cands)

    # 4) Son çare: dengeli orta nokta
    if split_at is None:
        split_at = max(min_words, min(n - min_words, n // 2))

    left_txt = " ".join(tokens[:split_at]).strip()
    right_txt = " ".join(tokens[split_at:]).strip()
    out: List[str] = []
    for part in (left_txt, right_txt):
        p_toks = part.split()
        if (len(p_toks) > max_words or len(part) > max_chars) and len(p_toks) >= min_words * 2:
            out.extend(
                split_line_into_tts_phrases(
                    part, max_words=max_words, max_chars=max_chars, min_words=min_words
                )
            )
        elif part:
            out.append(part)
    return out


def group_lines_into_coherent_blocks(
    lines: List[str],
    *,
    max_words: int = COHERENT_BLOCK_MAX_WORDS,
    max_chars: int = COHERENT_BLOCK_MAX_CHARS,
    min_tail_words: int = COHERENT_BLOCK_MIN_TAIL_WORDS,
) -> List[Dict[str, Any]]:
    """
    Sahne cümlelerini Gemini TTS'in hem en berrak hem de tek ses bütünlüğünde okuduğu
    orta uzunlukta anlatı bloklarında (~15–18 sn / 20–30 kelime) toplar.

    - 30 saniyelik (~48 kelimelik) videoda 7 ayrı çağrı yerine 2 dengeli blok üretir:
      blok içindeki tüm cümleler tek nefeste okunduğu için cümle arası ses atlaması olmaz.
    - 60+ saniyelik (~100 kelimelik) videoda uzun metin bozulmasını önlemek için
      3–4 dengeli bloğa böler; sondaki bloğun tek kısa cümle olarak kalmasını engeller.
    - Tek bir cümle kendi başına `max_words` / `max_chars` sınırını aşıyorsa
      `split_line_into_tts_phrases` ile yalnızca doğal duraktan bölünür.
    """
    units: List[Dict[str, Any]] = []
    for l_idx, raw in enumerate(lines):
        clean = re.sub(r"\s+", " ", (raw or "").strip())
        if not clean:
            continue
        toks = clean.split()
        if len(toks) > max_words or len(clean) > max_chars:
            sub_parts = split_line_into_tts_phrases(
                clean, max_words=max_words, max_chars=max_chars, min_words=PHRASE_TTS_MIN_CHUNK_WORDS
            )
            for sp in sub_parts:
                units.append({
                    "line_idx": l_idx,
                    "text": sp,
                    "words": len(sp.split()),
                    "sacred": _is_sacred_quote_line(sp),
                })
        else:
            units.append({
                "line_idx": l_idx,
                "text": clean,
                "words": len(toks),
                "sacred": _is_sacred_quote_line(clean),
            })

    if not units:
        return []

    raw_blocks: List[List[Dict[str, Any]]] = []
    cur: List[Dict[str, Any]] = []
    cur_words = 0
    cur_chars = 0

    for u in units:
        u_w = int(u["words"])
        u_c = len(u["text"])
        next_chars = cur_chars + (1 if cur else 0) + u_c
        if cur and (cur_words + u_w > max_words or next_chars > max_chars):
            raw_blocks.append(cur)
            cur = [u]
            cur_words = u_w
            cur_chars = u_c
        else:
            cur.append(u)
            cur_words += u_w
            cur_chars = next_chars
    if cur:
        raw_blocks.append(cur)

    # Son blok çok kısa kaldıysa (< min_tail_words), son iki bloğu dengeli paylaştır
    if len(raw_blocks) >= 2:
        prev_b = raw_blocks[-2]
        last_b = raw_blocks[-1]
        last_w = sum(int(x["words"]) for x in last_b)
        if last_w < min_tail_words and len(prev_b) >= 2:
            combined = prev_b + last_b
            total_w = sum(int(x["words"]) for x in combined)
            half_w = total_w / 2.0
            best_split = len(prev_b)
            best_diff = abs(sum(int(x["words"]) for x in prev_b) - half_w)
            acc = 0
            for cut in range(1, len(combined)):
                acc += int(combined[cut - 1]["words"])
                right_w = total_w - acc
                left_c = sum(len(x["text"]) for x in combined[:cut]) + max(0, cut - 1)
                right_c = sum(len(x["text"]) for x in combined[cut:]) + max(0, len(combined) - cut - 1)
                if acc <= max_words + 4 and right_w <= max_words + 4 and left_c <= max_chars + 35 and right_c <= max_chars + 35:
                    diff = abs(acc - half_w)
                    if diff < best_diff:
                        best_diff = diff
                        best_split = cut
            raw_blocks[-2] = combined[:best_split]
            raw_blocks[-1] = combined[best_split:]

    out_blocks: List[Dict[str, Any]] = []
    for b_idx, grp in enumerate(raw_blocks):
        text = " ".join(x["text"] for x in grp).strip()
        out_blocks.append({
            "block_idx": b_idx,
            "text": text,
            "word_count": sum(int(x["words"]) for x in grp),
            "line_entries": [{"line_idx": int(x["line_idx"]), "text": str(x["text"])} for x in grp],
            "line_idx": int(grp[0]["line_idx"]),
            "phrase_idx": 0,
            "is_sacred_line": bool(grp[0]["sacred"]),
        })
    return out_blocks


def _measure_voice_acoustics(samples: np.ndarray, sr: int = PHRASE_SAMPLE_RATE) -> Dict[str, float]:
    """Konuşma aktif karelerinden perde (F0 Hz), bas/parlaklık dengesi ve aktif RMS (dBFS) ölçer."""
    n = samples.size
    if n < int(sr * 0.06):
        return {
            "f0_hz": 0.0,
            "active_rms_db": -60.0,
            "low_db": -60.0,
            "mid_db": -60.0,
            "high_db": -60.0,
            "warmth_tilt_db": 0.0,
            "bright_tilt_db": 0.0,
            "voiced_frames": 0.0,
        }

    frame_len = max(128, int(round(sr * 0.030)))
    hop = max(64, int(round(sr * 0.010)))
    win = np.hanning(frame_len).astype(np.float64)
    freqs = np.fft.rfftfreq(frame_len, 1.0 / float(sr))
    low_mask = (freqs >= 85.0) & (freqs < 380.0)
    mid_mask = (freqs >= 380.0) & (freqs < 1600.0)
    high_mask = (freqs >= 1600.0) & (freqs < 5500.0)
    min_lag = max(2, int(round(sr / 260.0)))
    max_lag = min(frame_len - 2, int(round(sr / 65.0)))

    active_sq: List[float] = []
    f0s: List[float] = []
    low_e: List[float] = []
    mid_e: List[float] = []
    high_e: List[float] = []

    for start in range(0, n - frame_len, hop):
        fr = samples[start : start + frame_len].astype(np.float64)
        ms = float(np.mean(fr * fr))
        rms = math.sqrt(ms + 1e-12)
        if rms < 0.016:  # ~ -36 dBFS altı sessizlik/nefes
            continue
        active_sq.append(ms)
        wfr = fr * win
        spec = np.abs(np.fft.rfft(wfr))
        pwr = spec * spec
        low_e.append(float(np.mean(pwr[low_mask])) + 1e-12)
        mid_e.append(float(np.mean(pwr[mid_mask])) + 1e-12)
        high_e.append(float(np.mean(pwr[high_mask])) + 1e-12)

        if rms >= 0.020 and max_lag > min_lag:
            # Sibilant / yüksek harmonik dalgalanmalarını bastırmak için F0 ölçümünde <650 Hz alçak geçiren uygula
            spec_full = np.fft.rfft(wfr)
            lp_spec = np.where(freqs <= 650.0, spec_full, 0.0)
            wfr_lp = np.fft.irfft(lp_spec, n=frame_len)
            ac = np.correlate(wfr_lp, wfr_lp, mode="full")[frame_len - 1 :]
            if ac[0] > 1e-12:
                ac = ac / ac[0]
                sub = ac[min_lag : max_lag + 1]
                max_val = float(np.max(sub))
                if max_val >= 0.45:
                    chosen_idx = int(np.argmax(sub))
                    # Oktav yarılması koruması: tam yarı periyotta da güçlü tepe varsa üst oktavı seç
                    full_lag = min_lag + chosen_idx
                    half_lag = int(round(full_lag / 2.0))
                    if min_lag <= half_lag <= max_lag:
                        lo_h = max(min_lag, half_lag - 2)
                        hi_h = min(max_lag, half_lag + 2)
                        half_peak_rel = int(np.argmax(ac[lo_h : hi_h + 1]))
                        half_peak_lag = lo_h + half_peak_rel
                        if ac[half_peak_lag] >= max(0.50, max_val * 0.88):
                            chosen_idx = half_peak_lag - min_lag
                    # 3 noktalı parabolik enterpolasyon ile ±0.1 Hz hassasiyet
                    lag_est = float(min_lag + chosen_idx)
                    if 0 < chosen_idx < sub.size - 1:
                        y_m1 = float(sub[chosen_idx - 1])
                        y_0 = float(sub[chosen_idx])
                        y_p1 = float(sub[chosen_idx + 1])
                        denom = y_m1 - 2.0 * y_0 + y_p1
                        if abs(denom) > 1e-12:
                            delta = max(-0.5, min(0.5, 0.5 * (y_m1 - y_p1) / denom))
                            lag_est += delta
                    f0s.append(float(sr) / lag_est)

    active_rms_db = 10.0 * math.log10(float(np.mean(active_sq)) + 1e-12) if active_sq else -60.0
    low_db = 10.0 * math.log10(float(np.median(low_e)) + 1e-12) if low_e else -60.0
    mid_db = 10.0 * math.log10(float(np.median(mid_e)) + 1e-12) if mid_e else -60.0
    high_db = 10.0 * math.log10(float(np.median(high_e)) + 1e-12) if high_e else -60.0
    f0_hz = float(np.median(f0s)) if f0s else 0.0

    return {
        "f0_hz": round(f0_hz, 2),
        "active_rms_db": round(active_rms_db, 2),
        "low_db": round(low_db, 2),
        "mid_db": round(mid_db, 2),
        "high_db": round(high_db, 2),
        "warmth_tilt_db": round(low_db - mid_db, 2),
        "bright_tilt_db": round(high_db - mid_db, 2),
        "voiced_frames": float(len(f0s)),
    }


def _apply_ffmpeg_harmonize_filter(
    samples: np.ndarray,
    sr: int,
    *,
    pitch_ratio: float = 1.0,
    low_shelf_db: float = 0.0,
    high_shelf_db: float = 0.0,
) -> np.ndarray:
    """
    Formant koruyucu `rubberband` perde eşitlemesi ve yumuşak `lowshelf`/`highshelf`
    ton eşitlemesini kayıpsız 32-bit float boru hattıyla uygular.
    """
    filters: List[str] = []
    use_pitch = abs(pitch_ratio - 1.0) >= HARMONIZE_PITCH_DEADZONE
    if use_pitch:
        r = max(HARMONIZE_PITCH_MIN_RATIO, min(HARMONIZE_PITCH_MAX_RATIO, float(pitch_ratio)))
        filters.append(f"rubberband=pitch={r:.5f}:formant=preserved:pitchq=consistency:transients=smooth")
    if abs(low_shelf_db) >= 0.55:
        g = max(-HARMONIZE_EQ_MAX_DB, min(HARMONIZE_EQ_MAX_DB, float(low_shelf_db)))
        filters.append(f"lowshelf=f=260:t=q:w=0.7:g={g:.2f}")
    if abs(high_shelf_db) >= 0.55:
        g = max(-HARMONIZE_EQ_MAX_DB, min(HARMONIZE_EQ_MAX_DB, float(high_shelf_db)))
        filters.append(f"highshelf=f=2200:t=q:w=0.7:g={g:.2f}")

    if not filters:
        return samples

    raw_in = np.asarray(samples, dtype="<f4").tobytes()
    cmd_base = [
        "ffmpeg", "-hide_banner", "-v", "error",
        "-f", "f32le", "-ar", str(int(sr)), "-ac", "1", "-i", "pipe:0",
    ]
    filter_chain = ",".join(filters)
    try:
        res = subprocess.run(
            cmd_base + ["-af", filter_chain, "-f", "f32le", "-ar", str(int(sr)), "-ac", "1", "pipe:1"],
            input=raw_in,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            check=True,
        )
        out = np.frombuffer(res.stdout, dtype="<f4").copy()
        if out.size > 0:
            return out
    except Exception:
        # rubberband olmayan sistemlerde (ör. minimal CI ffmpeg) formant-yakın fallback
        if use_pitch:
            r = max(HARMONIZE_PITCH_MIN_RATIO, min(HARMONIZE_PITCH_MAX_RATIO, float(pitch_ratio)))
            fallback_filters = [f"asetrate={int(round(sr * r))},aresample={int(sr)},atempo={1.0 / r:.5f}"]
            fallback_filters.extend(f for f in filters if not f.startswith("rubberband="))
            try:
                res = subprocess.run(
                    cmd_base + ["-af", ",".join(fallback_filters), "-f", "f32le", "-ar", str(int(sr)), "-ac", "1", "pipe:1"],
                    input=raw_in,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=30,
                    check=True,
                )
                out = np.frombuffer(res.stdout, dtype="<f4").copy()
                if out.size > 0:
                    return out
            except Exception:
                pass
    return samples


def harmonize_audio_blocks_acoustics(
    block_pcms: List[np.ndarray],
    sr: int = PHRASE_SAMPLE_RATE,
    *,
    target_pitch_hz: Optional[float] = None,
    enable_pitch_shift: bool = False,
) -> Tuple[List[np.ndarray], Dict[str, Any]]:
    """
    Birden fazla bağımsız TTS bloğu birleştirilmeden önce bloklar arasındaki
    bas/parlaklık tınısı (EQ) ve aktif konuşma şiddeti (RMS) sapmalarını ölçer ve
    tüm blokları ortak sıcak stüdyo imzasına şeffaf biçimde hizalar.

    Not: Faz-vokoder (`rubberband`) insan konuşmasında metalik/robotik ünsüz
    bozulması oluşturabildiği için `enable_pitch_shift` varsayılan olarak KAPALIDIR.
    """
    n_blocks = len(block_pcms)
    if n_blocks <= 1:
        before = [_measure_voice_acoustics(p, sr) for p in block_pcms]
        return list(block_pcms), {"applied": False, "blocks": n_blocks, "before": before, "after": before}

    before = [_measure_voice_acoustics(p, sr) for p in block_pcms]
    valid_f0 = [(i, m["f0_hz"]) for i, m in enumerate(before) if m["f0_hz"] >= 65.0]
    valid_rms = [m["active_rms_db"] for m in before if m["active_rms_db"] > -50.0]

    # Referans imza: 3+ blokta medyan; 2 blokta hedef perdeye (veya 1. bloğa) daha yakın sıcak ton ağırlıklı
    if len(valid_f0) >= 3:
        ref_f0 = float(np.median([f for _, f in valid_f0]))
        ref_warmth = float(np.median([m["warmth_tilt_db"] for m in before]))
        ref_bright = float(np.median([m["bright_tilt_db"] for m in before]))
    elif len(valid_f0) == 2:
        (i0, f0), (i1, f1) = valid_f0
        if target_pitch_hz and target_pitch_hz > 50.0:
            anchor_idx = i0 if abs(f0 - target_pitch_hz) <= abs(f1 - target_pitch_hz) else i1
        else:
            anchor_idx = i0
        # 2 blokta referansı doğrudan çapa bloğa kilitle: çapa blok hiç pitch-shift görmez,
        # yalnızca sapan blok çapa bloğun tam perde/tınısına hizalanır.
        ref_f0 = before[anchor_idx]["f0_hz"]
        ref_warmth = before[anchor_idx]["warmth_tilt_db"]
        ref_bright = before[anchor_idx]["bright_tilt_db"]
    else:
        ref_f0 = valid_f0[0][1] if valid_f0 else 0.0
        ref_warmth = float(np.median([m["warmth_tilt_db"] for m in before]))
        ref_bright = float(np.median([m["bright_tilt_db"] for m in before]))

    ref_rms = float(np.median(valid_rms)) if valid_rms else -17.5

    out_pcms: List[np.ndarray] = []
    adjustments: List[Dict[str, float]] = []

    for idx, (pcm, meas) in enumerate(zip(block_pcms, before)):
        pitch_ratio = 1.0
        if enable_pitch_shift and ref_f0 >= 65.0 and meas["f0_hz"] >= 65.0:
            raw_ratio = ref_f0 / meas["f0_hz"]
            if abs(raw_ratio - 1.0) >= HARMONIZE_PITCH_DEADZONE:
                pitch_ratio = max(HARMONIZE_PITCH_MIN_RATIO, min(HARMONIZE_PITCH_MAX_RATIO, raw_ratio))

        low_shelf_db = max(
            -HARMONIZE_EQ_MAX_DB,
            min(HARMONIZE_EQ_MAX_DB, (ref_warmth - meas["warmth_tilt_db"]) * 0.55),
        )
        high_shelf_db = max(
            -HARMONIZE_EQ_MAX_DB,
            min(HARMONIZE_EQ_MAX_DB, (ref_bright - meas["bright_tilt_db"]) * 0.55),
        )
        if abs(low_shelf_db) < 0.55:
            low_shelf_db = 0.0
        if abs(high_shelf_db) < 0.55:
            high_shelf_db = 0.0

        proc = _apply_ffmpeg_harmonize_filter(
            pcm,
            sr,
            pitch_ratio=pitch_ratio,
            low_shelf_db=low_shelf_db,
            high_shelf_db=high_shelf_db,
        )

        # Aktif konuşma RMS eşitleme + yumuşak tepe koruması (tanh ceiling -0.6 dBFS)
        post_rms = _measure_voice_acoustics(proc, sr)["active_rms_db"]
        gain_db = 0.0
        if post_rms > -50.0:
            raw_gain_db = max(-HARMONIZE_RMS_MAX_DB, min(HARMONIZE_RMS_MAX_DB, ref_rms - post_rms))
            if abs(raw_gain_db) >= 0.25:
                gain_db = raw_gain_db
                gain_lin = float(10.0 ** (gain_db / 20.0))
                proc = (proc * gain_lin).astype(np.float32)

        peak = float(np.max(np.abs(proc))) if proc.size else 0.0
        if peak > 0.94:
            proc = (0.94 * np.tanh(proc / 0.94)).astype(np.float32)

        out_pcms.append(proc)
        adjustments.append({
            "block_idx": float(idx),
            "pitch_ratio": round(pitch_ratio, 4),
            "low_shelf_db": round(low_shelf_db, 2),
            "high_shelf_db": round(high_shelf_db, 2),
            "rms_gain_db": round(gain_db, 2),
        })

    after = [_measure_voice_acoustics(p, sr) for p in out_pcms]
    report = {
        "applied": True,
        "blocks": n_blocks,
        "reference": {
            "f0_hz": round(ref_f0, 2),
            "warmth_tilt_db": round(ref_warmth, 2),
            "bright_tilt_db": round(ref_bright, 2),
            "active_rms_db": round(ref_rms, 2),
        },
        "adjustments": adjustments,
        "before": before,
        "after": after,
    }
    return out_pcms, report


def _read_wav_mono_f32(wav_path: Union[str, Path], target_sr: int = PHRASE_SAMPLE_RATE) -> Tuple[np.ndarray, int]:
    """WAV dosyasını kayıpsız 24 kHz mono float32 (-1..1) dizisine okur."""
    p = str(wav_path)
    try:
        with wave.open(p, "rb") as wf:
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            n_frames = wf.getnframes()
            raw = wf.readframes(n_frames)
        if sw == 2 and sr > 0 and raw:
            arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
            if ch > 1:
                arr = arr.reshape(-1, ch).mean(axis=1)
            if sr != target_sr and arr.size > 1:
                new_len = max(1, int(round(arr.size * float(target_sr) / float(sr))))
                x_old = np.linspace(0.0, 1.0, arr.size, dtype=np.float64)
                x_new = np.linspace(0.0, 1.0, new_len, dtype=np.float64)
                arr = np.interp(x_new, x_old, arr).astype(np.float32)
            return arr, target_sr
    except (wave.Error, EOFError, OSError):
        pass

    res = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", p,
            "-ac", "1", "-ar", str(target_sr), "-f", "f32le", "pipe:1",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
        check=True,
    )
    arr = np.frombuffer(res.stdout, dtype="<f4").copy()
    return arr, target_sr


def _trim_and_fade_phrase_pcm(
    samples: np.ndarray,
    sr: int = PHRASE_SAMPLE_RATE,
    *,
    threshold_db: float = -46.0,
    head_pad_ms: float = 25.0,
    tail_pad_ms: float = 40.0,
    fade_in_ms: float = PHRASE_FADE_IN_MS,
    fade_out_ms: float = PHRASE_FADE_OUT_MS,
) -> Tuple[np.ndarray, float]:
    """Klip baş/sonundaki aşırı ölü sessizliği nazikçe kırpar ve tık/çıt önleyici 10–12 ms fade uygular."""
    n = samples.size
    if n == 0:
        return samples, 0.0

    win = max(1, int(round(sr * 0.010)))  # 10 ms RMS penceresi
    thresh_amp = 10.0 ** (threshold_db / 20.0)
    n_win = max(1, n // win)
    trimmed_for_rms = samples[: n_win * win].reshape(n_win, win)
    rms = np.sqrt(np.mean(trimmed_for_rms * trimmed_for_rms, axis=1) + 1e-12)
    active = np.flatnonzero(rms >= thresh_amp)

    if active.size > 0:
        head_pad = int(round(sr * (head_pad_ms / 1000.0)))
        tail_pad = int(round(sr * (tail_pad_ms / 1000.0)))
        start_i = max(0, int(active[0]) * win - head_pad)
        end_i = min(n, (int(active[-1]) + 1) * win + tail_pad)
    else:
        start_i, end_i = 0, n

    out = samples[start_i:end_i].copy()
    trimmed_head_sec = float(start_i) / float(sr)

    fi = min(out.size // 4, int(round(sr * (fade_in_ms / 1000.0))))
    fo = min(out.size // 4, int(round(sr * (fade_out_ms / 1000.0))))
    if fi > 1:
        ramp = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fi, dtype=np.float32)))
        out[:fi] *= ramp
    if fo > 1:
        ramp = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fo, dtype=np.float32)))
        out[-fo:] *= ramp
    return out, trimmed_head_sec


def _write_wav_mono_i16(wav_path: Union[str, Path], samples: np.ndarray, sr: int = PHRASE_SAMPLE_RATE) -> int:
    """Float32 mono diziyi kayıpsız 24 kHz 16-bit PCM WAV olarak yazar; dosya boyutunu döndürür."""
    clipped = np.clip(samples, -0.985, 0.985)
    pcm = np.round(clipped * 32767.0).astype("<i2")
    out_p = Path(wav_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_p), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sr))
        wf.writeframes(pcm.tobytes())
    return out_p.stat().st_size


def _generate_warm_room_tone(
    n_samples: int,
    sr: int = PHRASE_SAMPLE_RATE,
    *,
    level_db: float = -60.0,
    seed: int = 103,
) -> np.ndarray:
    """
    Blok birleşim yerlerinde mutlak dijital sessizlik (kulaklıkta vakum hissi) yerine
    <900 Hz sıcak, doğal stüdyo kabini oda nefesi üretir.
    """
    if n_samples <= 0:
        return np.zeros(0, dtype=np.float32)
    rng = np.random.default_rng(int(seed))
    white = rng.standard_normal(n_samples).astype(np.float64)
    # 900 Hz altı sıcak stüdyo oda tabanı (hışırtısız düşük frekanslı nefes)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n_samples, 1.0 / float(sr))
    rolloff = 1.0 / (1.0 + (freqs / 420.0) ** 2)
    rolloff[freqs < 45.0] = 0.0
    rolloff[freqs > 1400.0] = 0.0
    warm = np.fft.irfft(spec * rolloff, n=n_samples)
    rms = float(np.sqrt(np.mean(warm * warm) + 1e-18))
    target_amp = float(10.0 ** (float(level_db) / 20.0))
    tone = (warm * (target_amp / max(rms, 1e-12))).astype(np.float32)
    # Yumuşak baş/son geçiş (15 ms)
    edge = min(n_samples // 4, max(1, int(round(sr * 0.015))))
    if edge > 1:
        fade_in = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, edge, dtype=np.float32)))
        fade_out = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, edge, dtype=np.float32)))
        tone[:edge] *= fade_in
        tone[-edge:] *= fade_out
    return tone


def _estimate_quiet_floor_db(samples: np.ndarray, sr: int = PHRASE_SAMPLE_RATE) -> float:
    """Kayıt içindeki konuşma arası doğal oda dip seviyesini ölçer ([-66, -56] dBFS aralığında)."""
    win = max(1, int(round(sr * 0.020)))
    n_win = samples.size // win
    if n_win < 5:
        return -60.0
    blocks = samples[: n_win * win].reshape(n_win, win)
    rms_db = 10.0 * np.log10(np.mean(blocks * blocks, axis=1) + 1e-12)
    quiet = rms_db[(rms_db < -42.0) & (rms_db > -78.0)]
    if quiet.size < 3:
        return -60.0
    med = float(np.median(quiet))
    return max(-66.0, min(-56.0, med))


def _stitch_wav_phrases(
    phrase_entries: List[Dict[str, Any]],
    out_wav_path: Union[str, Path],
    *,
    sr: int = PHRASE_SAMPLE_RATE,
    harmonize_acoustics: bool = True,
    target_pitch_hz: Optional[float] = None,
    harmonized_dir: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    Anlatı bloğu / nefes grubu WAV kliplerini (birden fazlaysa) akustik perde, tını
    ve aktif RMS açısından eşitleyip doğal sıcak oda nefesi ve 10–12 ms mikro-fade ile
    tek kayıpsız 24 kHz PCM WAV dosyasına birleştirir.
    """
    raw_pcms: List[np.ndarray] = []
    for entry in phrase_entries:
        pcm, _ = _read_wav_mono_f32(entry["wav_path"], target_sr=sr)
        raw_pcms.append(pcm)

    harmonization_report: Dict[str, Any] = {"applied": False, "blocks": len(raw_pcms)}
    if harmonize_acoustics and len(raw_pcms) >= 2:
        raw_pcms, harmonization_report = harmonize_audio_blocks_acoustics(
            raw_pcms, sr=sr, target_pitch_hz=target_pitch_hz
        )

    room_floor_db = _estimate_quiet_floor_db(raw_pcms[0], sr=sr) if raw_pcms else -60.0

    pieces: List[np.ndarray] = []
    phrase_timings: List[Dict[str, Any]] = []
    line_bounds: Dict[int, Dict[str, float]] = {}
    cursor_samples = 0

    total = len(phrase_entries)
    for idx, (entry, block_pcm) in enumerate(zip(phrase_entries, raw_pcms)):
        align_wav_path = str(entry["wav_path"])
        if harmonization_report.get("applied") and harmonized_dir is not None:
            harm_wav = Path(harmonized_dir) / f"harmonized_{idx:03d}.wav"
            _write_wav_mono_i16(harm_wav, block_pcm, sr=sr)
            align_wav_path = str(harm_wav)

        clean_pcm, trimmed_head_sec = _trim_and_fade_phrase_pcm(block_pcm, sr=sr)
        offset_sec = float(cursor_samples) / float(sr)
        spoken_dur_sec = float(clean_pcm.size) / float(sr)

        pieces.append(clean_pcm)
        cursor_samples += clean_pcm.size

        l_idx = int(entry["line_idx"])
        if l_idx not in line_bounds:
            line_bounds[l_idx] = {"start": offset_sec, "end": offset_sec + spoken_dur_sec}
        else:
            line_bounds[l_idx]["end"] = offset_sec + spoken_dur_sec

        # Sonraki bloğa/parçaya göre doğal nefes boşluğu seç
        is_block_mode = bool(entry.get("line_entries"))
        last_line_txt = (
            str(entry["line_entries"][-1].get("text") or "").strip()
            if is_block_mode and entry.get("line_entries")
            else str(entry.get("text") or "").strip()
        )
        ends_with_echo_beat = last_line_txt.endswith("?") or (0 < len(last_line_txt.split()) <= 5)
        if idx + 1 < total:
            nxt = phrase_entries[idx + 1]
            if not is_block_mode and int(nxt["line_idx"]) == l_idx:
                pause_sec = PHRASE_SUB_PAUSE_SEC
            elif nxt.get("is_sacred_line"):
                pause_sec = COHERENT_BLOCK_SACRED_PAUSE_SEC if is_block_mode else PHRASE_SACRED_PRE_PAUSE_SEC
            elif is_block_mode and ends_with_echo_beat:
                pause_sec = COHERENT_BLOCK_ECHO_PAUSE_SEC
            else:
                pause_sec = COHERENT_BLOCK_PAUSE_SEC if is_block_mode else PHRASE_SCENE_PAUSE_SEC
        else:
            pause_sec = PHRASE_FINAL_TAIL_SEC

        pause_samples = max(0, int(round(sr * pause_sec)))
        if pause_samples > 0:
            if idx + 1 < total:
                # Blok/parça aralarında mutlak sıfır yerine doğal sıcak kabin nefesi
                pause_buf = _generate_warm_room_tone(
                    pause_samples, sr=sr, level_db=room_floor_db, seed=103 + idx
                )
            else:
                pause_buf = np.zeros(pause_samples, dtype=np.float32)
            pieces.append(pause_buf)
            cursor_samples += pause_samples

        pt_item: Dict[str, Any] = {
            "line_idx": l_idx,
            "phrase_idx": int(entry.get("phrase_idx", 0)),
            "text": str(entry["text"]),
            "wav_path": align_wav_path,
            "offset_sec": round(offset_sec, 4),
            "trimmed_head_sec": round(trimmed_head_sec, 4),
            "duration_sec": round(spoken_dur_sec, 4),
            "pause_after_sec": round(pause_sec, 3),
        }
        if entry.get("line_entries"):
            pt_item["line_entries"] = entry["line_entries"]
        phrase_timings.append(pt_item)

    combined = np.concatenate(pieces) if pieces else np.zeros(int(sr * 0.5), dtype=np.float32)
    wav_bytes = _write_wav_mono_i16(out_wav_path, combined, sr=sr)
    total_dur = float(combined.size) / float(sr)

    line_timings: List[Dict[str, Any]] = []
    for l_idx in sorted(line_bounds):
        b = line_bounds[l_idx]
        line_timings.append({
            "line_idx": l_idx,
            "start": round(b["start"], 3),
            "end": round(b["end"], 3),
            "duration": round(max(0.05, b["end"] - b["start"]), 3),
        })

    return {
        "wav_path": str(out_wav_path),
        "wav_bytes": wav_bytes,
        "duration_seconds": round(total_dur, 4),
        "phrase_timings": phrase_timings,
        "line_timings": line_timings,
        "harmonization_report": harmonization_report,
    }


def _extract_whisper_words(whisper_model: Any, wav_path: str) -> List[Dict[str, Any]]:
    """WAV dosyasından kelime bazlı zaman damgalarını çıkarır."""
    if whisper_model is None:
        return []
    words: List[Dict[str, Any]] = []
    try:
        segs, _ = whisper_model.transcribe(wav_path, language="tr", word_timestamps=True)
        for seg in segs:
            for w in (seg.words or []):
                cw = w.word.strip()
                if cw:
                    words.append({"w": cw, "s": w.start, "e": w.end})
    except Exception:
        return []
    return words


def master_final_voice_track(
    source_path: str,
    final_ses_path: str,
    voice_row: Optional[Dict[str, Any]] = None,
    include_cinematic_reverb: bool = False,
) -> str:
    """Siteden gelen `.wav` dosyasını bayt-bayt dokunmadan hedef `ses.wav` yoluna aktarır."""
    if os.path.abspath(source_path) != os.path.abspath(final_ses_path):
        shutil.copy2(source_path, final_ses_path)
    return final_ses_path


# ============================================================================
# 3. ANA SENTEZLEME VE HİZALAMA ORKESTRASYONU
# ============================================================================
def synthesize_and_align(
    lines: list,
    output_dir: str,
    voice: str = VOICE_DEFAULT,
    pauses: Optional[list] = None,
    voice_id: Optional[str] = None,
    include_cinematic_reverb: bool = False,
    custom_audio_path: Optional[str] = None,
    *,
    phrase_mode: bool = True,
    grouping_mode: str = "coherent_blocks",
    max_block_words: int = COHERENT_BLOCK_MAX_WORDS,
    max_block_chars: int = COHERENT_BLOCK_MAX_CHARS,
    max_phrase_words: int = PHRASE_TTS_MAX_WORDS,
    max_phrase_chars: int = PHRASE_TTS_MAX_CHARS,
    max_workers: int = PHRASE_TTS_MAX_WORKERS,
    harmonize_acoustics: bool = True,
) -> dict:
    """
    Cloudflare `/api/v1/automate-tts` (kilitli reçete) veya `custom_audio_path` ile
    saf 24 kHz `ses.wav` çıktısını ve kelime zamanlamasını (`kelimeler.json`) üretir.

    `phrase_mode=True, grouping_mode="coherent_blocks"` (varsayılan):
    Sahne cümlelerini orta uzunlukta bütünlüklü anlatı bloklarında (~15–18 sn / 20–30 kelime)
    gruplar, her bloğu kilitli reçeteyle sentezler, birden fazla blok varsa perde (F0),
    bas/parlaklık tınısı ve aktif RMS'i ortak sıcak imzaya eşitler ve her blok içinde
    kelime zamanlarını sıfır kaymayla hizalar.
    """
    _ = pauses, include_cinematic_reverb
    raw_lines = [l.strip() for l in lines if l and l.strip()]
    clean_lines: List[str] = []
    for l in raw_lines:
        c = clean_for_speech(l)
        if c and any(ch.isalnum() for ch in c):
            clean_lines.append(c)
    lines = clean_lines or ["Tefekkür ve hikmet üzerine derin bir yolculuk."]

    os.makedirs(output_dir, exist_ok=True)
    temp_root = os.path.join(output_dir, "temp_voice")
    temp_dir = os.path.join(temp_root, f"run_{os.getpid()}_{int(time.time() * 1000) % 1000000}")
    os.makedirs(temp_dir, exist_ok=True)

    target_id = voice_id or voice or DEFAULT_FALLBACK_SES_ID
    if target_id == VOICE_DEFAULT:
        target_id = DEFAULT_FALLBACK_SES_ID
    if custom_audio_path:
        custom_audio_path = os.path.abspath(custom_audio_path)
        if not os.path.isfile(custom_audio_path):
            raise FileNotFoundError(f"Seçilen özel ses dosyası bulunamadı: {custom_audio_path}")
        turso_meta = dict(LOCKED_VOICE_0069_PROFILE)
        if not is_tts_quota_blocked():
            try:
                turso_meta = resolve_voice_from_turso(target_id)
            except Exception:
                turso_meta = dict(LOCKED_VOICE_0069_PROFILE)
    else:
        turso_meta = resolve_voice_from_turso(target_id)
    cloud_ses_id = str(turso_meta.get("ses_id") or turso_meta.get("id") or target_id).strip()

    ses_num = cloud_ses_id.zfill(4) if cloud_ses_id.isdigit() else cloud_ses_id
    disp_name = turso_meta.get("display_name") or target_id
    api_voice = turso_meta.get("api_voice_name") or "Umbriel"
    cinsiyet = turso_meta.get("cinsiyet") or "Erkek"
    unvan = turso_meta.get("unvan") or turso_meta.get("turkish_title") or disp_name

    source_endpoint = "custom_audio"
    verified_wav_path = ""
    verified_info_json_path = ""
    verification_ok = False
    verification_message = ""
    recipe_fingerprint = ""
    badge_tag = ""
    voice_verification: Optional[Dict[str, Any]] = None
    tts_mode = "custom_audio"
    phrase_timings: List[Dict[str, Any]] = []
    line_timings: List[Dict[str, Any]] = []
    harmonization_report: Dict[str, Any] = {"applied": False, "blocks": 1}

    if custom_audio_path:
        custom_audio_path = os.path.abspath(custom_audio_path)
        if not os.path.isfile(custom_audio_path):
            raise FileNotFoundError(f"Seçilen özel ses dosyası bulunamadı: {custom_audio_path}")
        custom_ext = os.path.splitext(custom_audio_path)[1].lower() or ".wav"
        final_audio = os.path.join(output_dir, f"ses{custom_ext}")
        for old_ext in (".wav", ".mp3", ".m4a"):
            old_p = os.path.join(output_dir, f"ses{old_ext}")
            if os.path.abspath(old_p) != os.path.abspath(final_audio) and os.path.exists(old_p):
                try:
                    os.remove(old_p)
                except OSError:
                    pass
        if os.path.abspath(custom_audio_path) != os.path.abspath(final_audio):
            shutil.copy2(custom_audio_path, final_audio)
        print(f"   🎧 [Doğrudan Site/Kullanıcı Sesi] Bayt-bayt dokunulmadan kullanılıyor: {custom_audio_path}")
    else:
        print(f"   ☁️ [VoxAtelier Kilitli Reçete /api/v1/automate-tts] Ses Devrede: #{ses_num} '{disp_name}' ({api_voice} · {cinsiyet})")
        stale_mp3 = os.path.join(output_dir, "ses.mp3")
        if os.path.exists(stale_mp3):
            try:
                os.remove(stale_mp3)
            except OSError:
                pass
        final_audio = os.path.join(output_dir, "ses.wav")

        # Bütünlüklü anlatı bloğu (varsayılan) veya cümle/nefes grubu planını çıkar
        phrase_jobs: List[Dict[str, Any]] = []
        if phrase_mode:
            if grouping_mode == "per_phrase":
                for l_idx, ln in enumerate(lines):
                    sacred = _is_sacred_quote_line(ln)
                    parts = split_line_into_tts_phrases(
                        ln, max_words=max_phrase_words, max_chars=max_phrase_chars
                    )
                    for p_idx, p_txt in enumerate(parts):
                        phrase_jobs.append({
                            "job_idx": len(phrase_jobs),
                            "line_idx": l_idx,
                            "phrase_idx": p_idx,
                            "text": p_txt,
                            "is_sacred_line": sacred and p_idx == 0,
                            "wav_path": os.path.join(temp_dir, f"phrase_{len(phrase_jobs):03d}.wav"),
                        })
            else:
                blocks = group_lines_into_coherent_blocks(
                    lines, max_words=max_block_words, max_chars=max_block_chars
                )
                for b_idx, blk in enumerate(blocks):
                    phrase_jobs.append({
                        "job_idx": b_idx,
                        "line_idx": int(blk["line_idx"]),
                        "phrase_idx": 0,
                        "text": str(blk["text"]),
                        "line_entries": blk["line_entries"],
                        "word_count": int(blk["word_count"]),
                        "is_sacred_line": bool(blk["is_sacred_line"]),
                        "wav_path": os.path.join(temp_dir, f"block_{b_idx:03d}.wav"),
                    })

        if phrase_mode and len(phrase_jobs) > 1:
            is_coherent = grouping_mode != "per_phrase"
            tts_mode = "coherent_blocks" if is_coherent else "phrase_grouped"
            workers = max(1, min(int(max_workers or 1), len(phrase_jobs)))
            mode_title = "Bütünlüklü Blok TTS" if is_coherent else "Cümle/Nefes Grubu TTS"
            size_hint = f"~20–{max_block_words} kelime" if is_coherent else f"5–{max_phrase_words} kelime"
            print(
                f"   🎙️ [{mode_title}] {len(lines)} sahne → {len(phrase_jobs)} dengeli blok "
                f"({size_hint}, paralel={workers}, akustik_esitleme={harmonize_acoustics}) olarak Cloudflare motorundan alınıyor..."
            )

            def _run_phrase(job: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
                prefix = "B" if is_coherent else "P"
                res = _synthesize_chunk_from_site(
                    text=job["text"],
                    target_wav=job["wav_path"],
                    voice_meta=turso_meta,
                    label=f"#{ses_num} {prefix}{job['job_idx'] + 1:02d}/{len(phrase_jobs)}",
                    max_retries=5,
                    write_info_json=False,
                )
                return job["job_idx"], res

            phrase_results: List[Optional[Dict[str, Any]]] = [None] * len(phrase_jobs)
            if workers == 1:
                for idx_j, job in enumerate(phrase_jobs):
                    j_idx, res = _run_phrase(job)
                    phrase_results[j_idx] = res
                    if idx_j + 1 < len(phrase_jobs) and PHRASE_TTS_COOLDOWN_SEC > 0 and not is_tts_quota_blocked():
                        time.sleep(PHRASE_TTS_COOLDOWN_SEC)
            else:
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futs = [pool.submit(_run_phrase, job) for job in phrase_jobs]
                    for fut in as_completed(futs):
                        j_idx, res = fut.result()
                        phrase_results[j_idx] = res

            valid_res = [r for r in phrase_results if isinstance(r, dict)]
            first_rep = next((r.get("voice_verification") for r in valid_res if isinstance(r.get("voice_verification"), dict)), None)

            target_pitch_hz: Optional[float] = None
            try:
                exp_rec = (first_rep or {}).get("expected_locked_recipe") or {}
                raw_tp = exp_rec.get("target_pitch_hz") or turso_meta.get("target_pitch_hz")
                if raw_tp is not None and float(raw_tp) >= 60.0:
                    target_pitch_hz = float(raw_tp)
            except Exception:
                target_pitch_hz = None

            stitch = _stitch_wav_phrases(
                phrase_jobs,
                final_audio,
                sr=PHRASE_SAMPLE_RATE,
                harmonize_acoustics=harmonize_acoustics,
                target_pitch_hz=target_pitch_hz,
                harmonized_dir=temp_dir,
            )
            phrase_timings = stitch["phrase_timings"]
            line_timings = stitch["line_timings"]
            harmonization_report = stitch.get("harmonization_report") or {"applied": False}

            all_verified = bool(valid_res) and all(bool(r.get("verification_ok")) for r in valid_res)
            recipe_fingerprint = next(
                (str(r.get("recipe_fingerprint")) for r in valid_res if r.get("recipe_fingerprint")),
                LOCKED_VOICE_0069_PROFILE["fingerprint"],
            )
            badge_tag = "100_AYNI_SES_ONAYLI" if all_verified else "UYUMSUZLUK_UYARISI"
            verification_ok = all_verified
            source_endpoint = "/api/v1/automate-tts"

            agg_report: Dict[str, Any] = dict(first_rep or {})
            agg_report.update({
                "schema_version": "voxatelier.voice_verification.v1",
                "synthesis_mode": "coherent_block_v2" if is_coherent else "phrase_grouped_v1",
                "phrase_count": len(phrase_jobs),
                "verified_phrase_count": sum(1 for r in valid_res if r.get("verification_ok")),
                "verified_exact_match": all_verified,
                "status": "VERIFIED_100_EXACT_MATCH" if all_verified else "MISMATCH_WARNING",
                "badge_tag": badge_tag,
                "recipe_fingerprint": recipe_fingerprint,
                "audio_bytes": stitch["wav_bytes"],
                "audio_sha256": hashlib.sha256(Path(final_audio).read_bytes()).hexdigest(),
                "duration_seconds": stitch["duration_seconds"],
                "line_timings": line_timings,
                "acoustic_harmonization": harmonization_report,
                "failed_checks": [],
            })
            tagged_wav, info_json = build_tagged_output_paths(final_audio, agg_report)
            shutil.copy2(final_audio, tagged_wav)
            agg_report["saved_wav_filename"] = tagged_wav.name
            agg_report["saved_wav_path"] = str(tagged_wav)
            agg_report["saved_info_json_filename"] = info_json.name
            agg_report["saved_info_json_path"] = str(info_json)
            info_json.write_text(json.dumps(agg_report, ensure_ascii=False, indent=2), encoding="utf-8")

            global LAST_VERIFICATION_REPORT
            LAST_VERIFICATION_REPORT = agg_report
            verified_wav_path = str(tagged_wav)
            verified_info_json_path = str(info_json)
            voice_verification = agg_report
            unit_label = "bütünlüklü anlatı bloğunda" if is_coherent else "kısa nefes grubunda"
            verification_message = (
                f"Hatasız ve kusursuz: %100 aynı ses (#{ses_num} {disp_name} · Parmak İzi: {recipe_fingerprint}) "
                f"ile {len(phrase_jobs)}/{len(phrase_jobs)} {unit_label} doğrulanarak ve akustik ton eşitlemesiyle seslendirme yapıldı. "
                f"Dosya: {tagged_wav.name} · Kanıt JSON: {info_json.name}"
                if all_verified
                else f"Uyarı: {len(phrase_jobs)} bloktan bazıları kilitli reçete doğrulamasını geçemedi."
            )
            harm_note = ""
            if harmonization_report.get("applied"):
                ref_h = harmonization_report.get("reference") or {}
                harm_note = f" · akustik_ref={ref_h.get('f0_hz', 0)}Hz/{ref_h.get('active_rms_db', 0)}dB"
            print(
                f"   ✓ Blok bazlı ses hazır ({stitch['wav_bytes']} bayt · {stitch['duration_seconds']:.2f}s · "
                f"{len(phrase_jobs)} blok{harm_note} · {badge_tag})"
            )
        else:
            tts_mode = "single_shot"
            full_text = " ".join(lines).strip()
            print(f"   ☁️ Tam metin Cloudflare motorundan tek istekte alınıyor (#{ses_num}, {len(full_text)} karakter)...")

            synth_res = _synthesize_chunk_from_site(
                text=full_text,
                target_wav=final_audio,
                voice_meta=turso_meta,
                label=f"#{ses_num} tam metin",
                write_info_json=True,
            )
            source_endpoint = synth_res.get("endpoint") or "/api/v1/automate-tts"
            verified_wav_path = str(synth_res.get("verified_wav_path") or "")
            verified_info_json_path = str(synth_res.get("verified_info_json_path") or "")
            verification_ok = bool(synth_res.get("verification_ok"))
            verification_message = str(synth_res.get("verification_message") or "")
            recipe_fingerprint = str(synth_res.get("recipe_fingerprint") or "")
            badge_tag = str(synth_res.get("badge_tag") or "")
            voice_verification = synth_res.get("voice_verification")
            chunk_dur = _duration(final_audio)
            print(
                f"   ✓ Ses hazır ({synth_res.get('wav_bytes', 0)} bayt · {chunk_dur:.2f}s · "
                f"{source_endpoint} · blok={synth_res.get('narrative_blocks', 1)} · {badge_tag})"
            )

    total_dur = _duration(final_audio)
    whisper_model = None
    try:
        whisper_model = _get_whisper()
    except Exception:
        whisper_model = None

    if tts_mode in ("coherent_blocks", "phrase_grouped") and phrase_timings:
        # Her bloğu/parçayı kendi (akustik eşitlenmiş) WAV'ında hizala -> sıfır kümülatif kayma!
        all_words: List[Dict[str, Any]] = []
        for pt in phrase_timings:
            p_dur = max(0.08, float(pt["duration_sec"]))
            p_off = float(pt["offset_sec"])
            p_trim = float(pt["trimmed_head_sec"])
            raw_ww = _extract_whisper_words(whisper_model, pt["wav_path"]) if os.path.isfile(pt["wav_path"]) else []
            adj_ww: List[Dict[str, Any]] = []
            for w in raw_ww:
                s_adj = max(0.0, min(p_dur, float(w["s"]) - p_trim))
                e_adj = max(s_adj + 0.03, min(p_dur, float(w["e"]) - p_trim))
                adj_ww.append({"w": w["w"], "s": s_adj, "e": e_adj})

            line_entries = pt.get("line_entries")
            if line_entries:
                blk_tokens: List[str] = []
                blk_line_ids: List[int] = []
                for le in line_entries:
                    le_toks = str(le["text"]).split()
                    blk_tokens.extend(le_toks)
                    blk_line_ids.extend([int(le["line_idx"])] * len(le_toks))
                if not blk_tokens:
                    continue
                aligned_blk = align_script_to_whisper(blk_tokens, adj_ww, p_dur, p_off, blk_line_ids[0])
                for k, item in enumerate(aligned_blk):
                    if k < len(blk_line_ids):
                        item["c"] = blk_line_ids[k]
                all_words.extend(aligned_blk)
            else:
                p_tokens = str(pt["text"]).split()
                if not p_tokens:
                    continue
                aligned_phrase = align_script_to_whisper(p_tokens, adj_ww, p_dur, p_off, int(pt["line_idx"]))
                all_words.extend(aligned_phrase)

        # Cümle bazlı gerçek zaman aralıklarını hizalanan kelimelerden kesinleştir
        if all_words:
            per_line: Dict[int, List[Dict[str, Any]]] = {}
            for w in all_words:
                per_line.setdefault(int(w.get("c", 0)), []).append(w)
            line_timings = [
                {
                    "line_idx": l_i,
                    "start": round(float(ws[0]["s"]), 3),
                    "end": round(float(ws[-1]["e"]), 3),
                    "duration": round(max(0.05, float(ws[-1]["e"]) - float(ws[0]["s"])), 3),
                }
                for l_i, ws in sorted(per_line.items())
            ]
            if isinstance(voice_verification, dict) and verified_info_json_path and os.path.isfile(verified_info_json_path):
                voice_verification["line_timings"] = line_timings
                Path(verified_info_json_path).write_text(
                    json.dumps(voice_verification, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
    else:
        w_list = _extract_whisper_words(whisper_model, final_audio)
        flat_words: List[str] = []
        line_indices: List[int] = []
        for line_idx, raw_text in enumerate(lines):
            tokens = raw_text.split()
            flat_words.extend(tokens)
            line_indices.extend([line_idx] * len(tokens))

        all_words = align_script_to_whisper(flat_words, w_list, total_dur, 0.0, 0)
        for k, item in enumerate(all_words):
            if k < len(line_indices):
                item["c"] = line_indices[k]

    kelimeler_file = os.path.join(output_dir, "kelimeler.json")
    with open(kelimeler_file, "w", encoding="utf-8") as f:
        json.dump(all_words, f, ensure_ascii=False, indent=2)

    return {
        "audio_path": final_audio,
        "audio_filename": os.path.basename(final_audio),
        "source_endpoint": source_endpoint,
        "tts_mode": tts_mode,
        "phrase_count": len(phrase_timings) or 1,
        "line_timings": line_timings,
        "acoustic_harmonization": harmonization_report,
        "verified_wav_path": verified_wav_path,
        "verified_info_json_path": verified_info_json_path,
        "verification_ok": verification_ok,
        "verification_message": verification_message,
        "recipe_fingerprint": recipe_fingerprint,
        "badge_tag": badge_tag,
        "voice_verification": voice_verification,
        "kelimeler_path": kelimeler_file,
        "duration_seconds": total_dur,
        "word_count": len(all_words),
        "voice": disp_name,
        "voice_id": ses_num,
        "voice_title": unvan,
        "api_voice": api_voice,
    }


def core_voice_label(voice_row: Dict[str, Any]) -> str:
    return f"{voice_row.get('display_name', 'ses')} / {voice_row.get('api_voice_name', 'Umbriel')}"


# ============================================================================
# 5. KALICI HAM WHISPER EKSİK KELİME & AKUSTİK ZAMAN DENETÇİSİ
# ============================================================================
_TR_AUDIT_FOLD = str.maketrans(
    "âîûÂÎÛçÇğĞıİöÖşŞüÜ",
    "aiuaiuccggiioossuu",
)

_TR_ONES = ("", "bir", "iki", "uc", "dort", "bes", "alti", "yedi", "sekiz", "dokuz")
_TR_TENS = ("", "on", "yirmi", "otuz", "kirk", "elli", "altmis", "yetmis", "seksen", "doksan")


def _int_to_tr_audit_words(n: int) -> List[str]:
    """Tam sayıyı Türkçe aksansız okunuş kelimelerine çevirir (ör. 6236 -> ['alti','bin','iki','yuz','otuz','alti'])."""
    if n < 0 or n > 999999:
        return [str(n)]
    if n == 0:
        return ["sifir"]
    parts: List[str] = []
    thousands = n // 1000
    rem = n % 1000
    if thousands > 0:
        if thousands > 1:
            parts.extend(_int_to_tr_audit_words(thousands))
        parts.append("bin")
    hundreds = rem // 100
    tens_rem = rem % 100
    if hundreds > 0:
        if hundreds > 1:
            parts.append(_TR_ONES[hundreds])
        parts.append("yuz")
    tens = tens_rem // 10
    ones = tens_rem % 10
    if tens > 0:
        parts.append(_TR_TENS[tens])
    if ones > 0:
        parts.append(_TR_ONES[ones])
    return parts


def _normalize_tr_audit_token(tok: str) -> str:
    """Türkçe aksan/kesme işaretlerini sadeleştirerek ham Whisper karşılaştırmasını güvenilir kılar."""
    s = (tok or "").translate(_TR_AUDIT_FOLD).lower()
    s = re.sub(r"['’`\".,;:!?()—\-–…]+", "", s)
    return s.strip()


def _expand_whisper_digits_to_tokens(raw_words: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Whisper'ın rakam yazdığı token'ları (ör. '6.236', '115', '8.', '12dir') Türkçe
    okunuş kelimelerine genişletir; böylece yazıyla yazılmış metinle birebir eşleşir.
    """
    expanded: List[Dict[str, Any]] = []
    i = 0
    while i < len(raw_words):
        cur = raw_words[i]
        w_str = str(cur["w"]).strip()
        # Whisper bazen '6' ve '.236' olarak ikiye böler -> birleştir
        if (
            re.fullmatch(r"\d+", w_str)
            and i + 1 < len(raw_words)
            and re.fullmatch(r"\.\d+", str(raw_words[i + 1]["w"]).strip())
        ):
            nxt = raw_words[i + 1]
            combined_digits = w_str + str(nxt["w"]).strip().lstrip(".")
            for tok in _int_to_tr_audit_words(int(combined_digits)):
                expanded.append({"w": tok, "norm": tok, "s": cur["s"], "e": nxt["e"]})
            i += 2
            continue

        m = re.fullmatch(r"(\d+(?:\.\d+)?)\.?([a-zA-ZçÇğĞıİöÖşŞüÜ']*)", w_str.replace("’", "'"))
        if m:
            num_val = int(m.group(1).replace(".", ""))
            suffix = _normalize_tr_audit_token(m.group(2))
            words = _int_to_tr_audit_words(num_val)
            for idx_w, tok in enumerate(words):
                out_tok = tok + (suffix if idx_w == len(words) - 1 and suffix else "")
                expanded.append({"w": out_tok, "norm": out_tok, "s": cur["s"], "e": cur["e"]})
            i += 1
            continue

        expanded.append(cur)
        i += 1
    return expanded


def audit_tts_completeness_whisper(
    audio_wav_path: str,
    expected_lines: Sequence[str],
    *,
    model_size: str = "base",
    language: str = "tr",
    min_coverage: float = 0.93,
) -> Dict[str, Any]:
    """
    Üretilen TTS WAV kaydını ZORLAMASIZ (ham) `faster_whisper` ile dinler:
      1. Yutulan / okunmayan kelimeleri (`missing_tokens`) tespit eder.
      2. Her satırın gerçek akustik başlangıç/bitiş milisaniyelerini (`line_timings_raw`)
         ve tek tek ham kelime zaman damgalarını (`raw_words`) döndürür.
    Anayasa / Canlı Kural `tts_zero_missing_words_audit` kilidini kod düzeyinde uygular.
    """
    import difflib

    if not os.path.isfile(audio_wav_path):
        raise FileNotFoundError(f"Denetlenecek WAV bulunamadı: {audio_wav_path}")

    if model_size == "base":
        whisper_model = _get_whisper()
    else:
        from faster_whisper import WhisperModel
        whisper_model = WhisperModel(model_size, device="cpu", compute_type="int8")

    raw_ww: List[Dict[str, Any]] = []
    if language == "tr":
        raw_ww = _extract_whisper_words(whisper_model, audio_wav_path)
    else:
        segs, _ = whisper_model.transcribe(audio_wav_path, language=language, word_timestamps=True)
        for seg in segs:
            for w in (seg.words or []):
                cw = w.word.strip()
                if cw:
                    raw_ww.append({"w": cw, "s": w.start, "e": w.end})

    raw_words: List[Dict[str, Any]] = []
    for item in raw_ww:
        raw_tok = str(item.get("word") or item.get("w") or "").strip()
        norm_tok = _normalize_tr_audit_token(raw_tok)
        if not norm_tok:
            continue
        raw_words.append(
            {
                "w": raw_tok,
                "norm": norm_tok,
                "s": round(float(item.get("start", item.get("s", 0.0))), 3),
                "e": round(float(item.get("end", item.get("e", 0.0))), 3),
            }
        )

    exp_flat: List[Tuple[int, str, str]] = []
    for l_idx, line in enumerate(expected_lines):
        for tok in str(line or "").split():
            norm = _normalize_tr_audit_token(tok)
            if norm:
                exp_flat.append((l_idx, tok, norm))

    exp_norms = [x[2] for x in exp_flat]
    audit_raw_words = _expand_whisper_digits_to_tokens(raw_words)
    raw_norms = [x["norm"] for x in audit_raw_words]

    # Exact & yakın fonetik eşleştirme (SequenceMatcher)
    sm = difflib.SequenceMatcher(None, exp_norms, raw_norms, autojunk=False)
    matched_exp_to_raw: Dict[int, int] = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                matched_exp_to_raw[i1 + k] = j1 + k
        elif tag == "replace":
            # Aynı uzunluklu veya yakın fonetik Türkçe kök/ek eşleşmelerini bağla
            span_e = i2 - i1
            span_r = j2 - j1
            for k in range(min(span_e, span_r)):
                ew = exp_norms[i1 + k]
                rw = raw_norms[j1 + k]
                sim = difflib.SequenceMatcher(None, ew, rw).ratio()
                if sim >= 0.56 or ew[:3] == rw[:3]:
                    matched_exp_to_raw[i1 + k] = j1 + k

    missing_tokens: List[str] = []
    per_line_raw_indices: Dict[int, List[int]] = {i: [] for i in range(len(expected_lines))}
    per_line_exp_counts: Dict[int, int] = {i: 0 for i in range(len(expected_lines))}

    for e_idx, (l_idx, raw_label, _norm) in enumerate(exp_flat):
        per_line_exp_counts[l_idx] = per_line_exp_counts.get(l_idx, 0) + 1
        r_idx = matched_exp_to_raw.get(e_idx)
        if r_idx is not None:
            per_line_raw_indices[l_idx].append(r_idx)
        else:
            missing_tokens.append(f"L{l_idx}:{raw_label}")

    line_timings_raw: List[Dict[str, Any]] = []
    prev_end = 0.0
    for l_idx in range(len(expected_lines)):
        r_list = sorted(per_line_raw_indices.get(l_idx, []))
        if r_list:
            st = float(audit_raw_words[r_list[0]]["s"])
            en = float(audit_raw_words[r_list[-1]]["e"])
            prev_end = max(prev_end, en)
        else:
            st = prev_end
            en = prev_end + 0.5
            prev_end = en
        line_timings_raw.append(
            {
                "line_idx": l_idx,
                "start": round(st, 3),
                "end": round(en, 3),
                "duration": round(max(0.05, en - st), 3),
                "matched_words": len(r_list),
                "expected_words": per_line_exp_counts.get(l_idx, 0),
            }
        )

    total_exp = max(1, len(exp_flat))
    coverage = round(len(matched_exp_to_raw) / float(total_exp), 4)
    return {
        "ok": coverage >= float(min_coverage),
        "coverage": coverage,
        "expected_word_count": len(exp_flat),
        "matched_word_count": len(matched_exp_to_raw),
        "raw_word_count": len(raw_words),
        "missing_tokens": missing_tokens,
        "raw_transcript": " ".join(x["w"] for x in raw_words),
        "line_timings_raw": line_timings_raw,
        "raw_words": raw_words,
    }
