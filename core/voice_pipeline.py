import base64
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
from typing import Any, Dict, List, Optional, Tuple, Union
from urllib.parse import urlparse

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
                resp = self.session.post(url, json=payload, timeout=timeout_sec)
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
                    time.sleep(min(4.0, 1.5 * attempt))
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
        verification_ok = False
        verification_msg = ""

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
) -> dict:
    """
    Sitedeki `/api/tts/single` ucu veya kullanıcının siteden indirip yüklediği
    `custom_audio_path` dosyasından **SIFIR FİLTRE / SIFIR EFEKT / SIFIR MP3 DÖNÜŞÜMÜ**
    ile saf `ses.wav` çıktısını ve kelime zamanlamasını üretir.
    """
    raw_lines = [l.strip() for l in lines if l and l.strip()]
    clean_lines: List[str] = []
    for l in raw_lines:
        c = clean_for_speech(l)
        if c and any(ch.isalnum() for ch in c):
            clean_lines.append(c)
    lines = clean_lines or ["Tefekkür ve hikmet üzerine derin bir yolculuk."]

    os.makedirs(output_dir, exist_ok=True)
    temp_dir = os.path.join(output_dir, "temp_voice")
    os.makedirs(temp_dir, exist_ok=True)
    for fname in os.listdir(temp_dir):
        if fname.endswith((".wav", ".txt")):
            try:
                os.remove(os.path.join(temp_dir, fname))
            except OSError:
                pass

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
        full_text = "\n".join(lines).strip()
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
