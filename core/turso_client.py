import base64
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from core.utils import fold_tr_lower

# Windows encoding safety
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CREDS_FILE = os.path.join(BASE_DIR, "turso_credentials.json")
CLOUDFLARE_TTS_BASE_URL = os.environ.get(
    "VOXATELIER_CLOUD_URL",
    "https://aiseslendirmeg-ncel.asliortabakan40.workers.dev",
).rstrip("/")
CLOUD_HTTP_HEADERS = {
    "User-Agent": "VoxAtelier-Desktop-Bridge/2.2",
    "Accept": "application/json",
}

DEFAULT_CONFIG = {
    "org_slug": os.environ.get("TURSO_ORG_SLUG", "zakirun002"),
    "db_name": os.environ.get("TURSO_DB_NAME", "aisesler"),
    "db_url": os.environ.get(
        "TURSO_DB_URL",
        "https://aisesler-zakirun002.aws-eu-west-1.turso.io/v2/pipeline",
    ),
    "api_token": os.environ.get("TURSO_API_TOKEN", ""),
    "jwt_token": os.environ.get("TURSO_JWT_TOKEN", ""),
}

_TURSO_VOICE_SELECT = """
    SELECT ses_id, id, display_name, turkish_title, yas, cinsiyet, unvan,
           category, custom_category, api_voice_name, gender, source,
           pitch_hz, pitch_ratio, is_favorite, heart_rating, audio_duration,
           updated_at, timbre, emotion_tone, default_style, audio_file_path
    FROM voices
"""


_LOCKED_0069_ALIASES = frozenset({"0069", "69", "deneme_77", "10kalp"})
_LOCKED_0069_LOCAL_ROW: Dict[str, Any] = {
    "ses_id": "0069",
    "id": "deneme_77",
    "display_name": "10kalp",
    "turkish_title": "10kalp",
    "yas": "Genç",
    "cinsiyet": "Erkek",
    "unvan": "10kalp",
    "category": "İslami Yayın & Tefekkür",
    "api_voice_name": "Umbriel",
    "gender": "male",
    "source": "designed",
    "pitch_hz": None,
    "pitch_ratio": 1.0,
    "is_favorite": True,
    "heart_rating": 3,
    "recipe_locked": True,
    "locked_recipe": None,
    "duration_sec": None,
    "audio_duration": None,
    "updated_at": None,
    "timbre": "",
    "emotion_tone": "Huşu & Dinginlik",
    "default_style": "hasbihal_gurup",
    "cached_sample_url": "/api/github/sample-audio/deneme_77",
    "has_sample": True,
}


def _validate_http_url(url: str) -> str:
    val = (url or "").strip().rstrip("/")
    if not val or any(ch in val for ch in ("\x00", "\r", "\n", " ", "\t")):
        return ""
    parsed = urlparse(val)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""
    return val


def _is_network_blocked() -> bool:
    return os.environ.get("NEXUS_BLOCK_TTS_NETWORK", "").strip().lower() in ("1", "true", "yes")


class TursoVoiceClient:
    """
    Canlı Website (`/api/turso/voices`, `/api/github/sample-audio`) ve
    doğrudan Turso Cloud pipeline (`turso_credentials.json`) üzerinden çalışan
    %100 bulut ses istemcisi. Yerel SQLite / dosya önbelleği kullanmaz.
    """

    def __init__(self, cloud_base_url: Optional[str] = None):
        if cloud_base_url is not None and cloud_base_url.strip():
            resolved = _validate_http_url(cloud_base_url)
            if not resolved:
                raise ValueError(f"Geçersiz Cloud TTS URL şeması: {cloud_base_url!r}")
        else:
            resolved = ""
            settings_file = os.path.join(BASE_DIR, "brain", "user_settings.json")
            try:
                if os.path.isfile(settings_file):
                    with open(settings_file, "r", encoding="utf-8") as f:
                        cfg = json.load(f)
                    val = _validate_http_url(str(cfg.get("cloud_tts_url") or ""))
                    if val:
                        resolved = val
            except Exception:
                pass
        self.cloud_base_url = resolved or _validate_http_url(CLOUDFLARE_TTS_BASE_URL) or CLOUDFLARE_TTS_BASE_URL
        self._cache_lock = threading.RLock()
        self._voices_cache: Optional[List[dict]] = None
        self._voices_ts: float = 0.0
        self.load_creds()

    def load_creds(self) -> None:
        if os.path.exists(CREDS_FILE):
            try:
                with open(CREDS_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        self.config = {**DEFAULT_CONFIG, **loaded}
                        return
            except Exception as e:
                print(f"[TursoVoiceClient] Mevcut kimlik dosyasi okunamadi, uzerine yazilmayacak: {e}")
                self.config = DEFAULT_CONFIG.copy()
                return
        self.config = DEFAULT_CONFIG.copy()
        self.save_creds()

    def save_creds(self) -> None:
        try:
            with open(CREDS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2)
        except Exception:
            pass

    def refresh_jwt_token(self) -> Optional[str]:
        """Turso Platform API üzerinden yeni bir DB JWT token alır."""
        if _is_network_blocked():
            return None
        org = str(self.config.get("org_slug") or "zakirun002").strip()
        db = str(self.config.get("db_name") or "aisesler").strip()
        api_token = self.config.get("api_token")
        if not api_token or "/" in org or "/" in db:
            return None
        url = f"https://api.turso.tech/v1/organizations/{org}/databases/{db}/auth/tokens"

        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {api_token}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            new_jwt = data.get("jwt")
            if new_jwt:
                self.config["jwt_token"] = new_jwt
                self.save_creds()
                return new_jwt
        return None

    def _query_cloud(self, sql: str, args: Optional[list] = None) -> List[dict]:
        """Turso Cloud HTTP pipeline endpoint'ine sorgu gönderir."""
        if _is_network_blocked():
            raise RuntimeError("NEXUS_BLOCK_TTS_NETWORK aktif: haricî Turso ağ sorgusu engellendi.")
        db_url = _validate_http_url(str(self.config.get("db_url") or ""))
        if not db_url:
            raise ValueError(f"Geçersiz Turso DB URL şeması: {self.config.get('db_url')!r}")
        stmt: Dict[str, Any] = {"sql": sql}
        if args:
            stmt["args"] = [{"type": "text", "value": str(a)} for a in args]

        payload = {"requests": [{"type": "execute", "stmt": stmt}]}
        body = json.dumps(payload).encode("utf-8")

        for attempt in range(2):
            req = urllib.request.Request(
                db_url,
                data=body,
                headers={
                    "Authorization": f"Bearer {self.config.get('jwt_token')}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                    results = res.get("results", [])
                    if results and results[0].get("type") == "ok":
                        exec_res = results[0]["response"]["result"]
                        cols = [c["name"] for c in exec_res.get("cols", [])]
                        rows = []
                        for row in exec_res.get("rows", []):
                            row_dict = {}
                            for i, col in enumerate(cols):
                                row_dict[col] = row[i].get("value")
                            rows.append(row_dict)
                        return rows
                    if results and results[0].get("type") == "error":
                        raise RuntimeError(results[0].get("error", "Turso hatası"))
            except urllib.error.HTTPError as e:
                if e.code == 401 and attempt == 0 and self.refresh_jwt_token():
                    continue
                raise
        return []

    def execute(self, sql: str, args: Optional[list] = None) -> List[dict]:
        """Doğrudan canlı Turso Cloud üzerinde SQL çalıştırır."""
        return self._query_cloud(sql, args)

    @staticmethod
    def _normalize_voice(r: dict) -> dict:
        """Website (/api/turso/voices) veya Turso Cloud kaydını ortak masaüstü şemasına normalleştirir."""
        ses_raw = r.get("ses_id") or r.get("sesId") or ""
        ses_id = str(ses_raw).zfill(4) if str(ses_raw).strip().isdigit() else str(ses_raw).strip()
        vid = str(r.get("id") or "").strip()

        fav_val = r.get("isFavorite") if "isFavorite" in r else r.get("is_favorite")
        is_fav = fav_val in (1, "1", True, "true", "True")

        dur_raw = r.get("cachedSampleDuration")
        if dur_raw in (None, ""):
            dur_raw = r.get("audio_duration")
        dur = None
        try:
            if dur_raw not in (None, ""):
                dur = round(float(dur_raw), 1)
        except Exception:
            pass

        h_rating = 0
        try:
            hr = r.get("heartRating") if "heartRating" in r else r.get("heart_rating")
            h_rating = int(hr or 0)
        except Exception:
            pass

        pitch_hz = None
        try:
            if r.get("pitch_hz") not in (None, ""):
                pitch_hz = float(r["pitch_hz"])
        except Exception:
            pass

        pitch_raw = r.get("pitchRatio") if r.get("pitchRatio") is not None else r.get("pitch_ratio")
        try:
            pitch_ratio = float(pitch_raw) if pitch_raw not in (None, "") else 1.0
        except Exception:
            pitch_ratio = 1.0

        gender_raw = str(r.get("gender") or "").strip().lower()
        cinsiyet = str(r.get("cinsiyet") or "").strip() or (
            "Kadın" if gender_raw == "female" else "Erkek"
        )
        turkish_title = str(r.get("turkishTitle") or r.get("turkish_title") or "").strip()
        unvan = str(r.get("unvan") or "").strip() or turkish_title

        raw_cat = r.get("custom_category") or r.get("category")
        best_for = r.get("bestFor")
        if raw_cat and str(raw_cat).strip().lower() != "islamic":
            cat = str(raw_cat).strip()
        elif isinstance(best_for, list) and best_for:
            cat = ", ".join(str(x).strip() for x in best_for if str(x).strip())
        elif isinstance(best_for, str) and best_for.strip():
            cat = best_for.strip()
        else:
            cat = str(raw_cat or "İslami Yayın & Tefekkür").strip()

        sample_url = str(r.get("cachedSampleUrl") or r.get("cached_sample_url") or "").strip()
        if not sample_url and vid:
            sample_url = f"/api/github/sample-audio/{vid}"

        rec_locked = r.get("recipeLocked") if "recipeLocked" in r else r.get("recipe_locked")
        return {
            "ses_id": ses_id,
            "id": vid,
            "display_name": str(r.get("displayName") or r.get("display_name") or vid).strip(),
            "turkish_title": turkish_title or unvan,
            "yas": str(r.get("yas") or "Genç").strip(),
            "cinsiyet": cinsiyet,
            "unvan": unvan,
            "category": cat,
            "api_voice_name": str(r.get("apiVoiceName") or r.get("api_voice_name") or "Umbriel").strip(),
            "gender": gender_raw or ("female" if "kadın" in cinsiyet.lower() else "male"),
            "source": str(r.get("source") or "designed").strip(),
            "pitch_hz": pitch_hz,
            "pitch_ratio": pitch_ratio,
            "is_favorite": is_fav,
            "heart_rating": h_rating,
            "recipe_locked": rec_locked in (1, "1", True, "true", "True"),
            "locked_recipe": r.get("lockedRecipe") or r.get("locked_recipe"),
            "duration_sec": dur,
            "audio_duration": dur,
            "updated_at": r.get("updated_at"),
            "timbre": str(r.get("timbre") or "").strip(),
            "emotion_tone": str(r.get("emotion_tone") or "Huşu & Dinginlik").strip(),
            "default_style": str(r.get("defaultStyle") or r.get("default_style") or "").strip(),
            "cached_sample_url": sample_url,
            "has_sample": bool(sample_url or r.get("has_sample", True)),
        }

    def _fetch_turso_category_map(self) -> Dict[str, str]:
        """Website /api/turso/voices custom_category alanını atlarsa Turso'dan kategori eşlemesini alır."""
        try:
            rows = self._query_cloud("SELECT id, custom_category, category FROM voices")
            cat_map: Dict[str, str] = {}
            for r in rows:
                vid = str(r.get("id") or "").strip()
                cat = r.get("custom_category") or r.get("category")
                if vid and cat and str(cat).strip().lower() != "islamic":
                    cat_map[vid] = str(cat).strip()
            return cat_map
        except Exception:
            return {}

    def _fetch_site_voices(self) -> Optional[List[dict]]:
        """Birincil kaynak: web sitesi `/api/turso/voices` ucundan tüm sesleri çeker."""
        if _is_network_blocked():
            return None
        last_err: Optional[Exception] = None
        for attempt in range(2):
            try:
                req = urllib.request.Request(
                    f"{self.cloud_base_url}/api/turso/voices",
                    headers=CLOUD_HTTP_HEADERS,
                    method="GET",
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                raw_list = (
                    data.get("voices")
                    if isinstance(data, dict)
                    else (data if isinstance(data, list) else None)
                )
                if raw_list:
                    cat_map = (
                        self._fetch_turso_category_map()
                        if not any(r.get("custom_category") for r in raw_list[:5])
                        else {}
                    )
                    normalized = []
                    for r in raw_list:
                        if cat_map and not r.get("custom_category") and r.get("id") in cat_map:
                            r = {**r, "custom_category": cat_map[r["id"]]}
                        normalized.append(self._normalize_voice(r))
                    return normalized
            except Exception as exc:
                last_err = exc
                if attempt == 0:
                    time.sleep(1.0)
        if last_err:
            print(f"[TURSO CLIENT] Web sitesi ses listesi alınamadı, Turso Cloud yedeğine geçiliyor: {last_err}")
        return None

    def _fetch_turso_cloud_voices(self) -> List[dict]:
        """Yedek kaynak: doğrudan Turso Cloud `voices` tablosundan tüm sesleri çeker."""
        sql = (
            _TURSO_VOICE_SELECT
            + " ORDER BY CAST(heart_rating AS INTEGER) DESC, is_favorite DESC, ses_id ASC"
        )
        rows = self._query_cloud(sql)
        return [self._normalize_voice(r) for r in rows]

    @staticmethod
    def _sort_voices(voices: List[dict]) -> List[dict]:
        voices.sort(
            key=lambda x: (
                -int(x.get("heart_rating") or 0),
                -int(bool(x.get("is_favorite"))),
                str(x.get("ses_id") or ""),
            )
        )
        return voices

    def list_voices(self, force_refresh: bool = False, ttl_sec: float = 300.0) -> List[dict]:
        """
        Web sitesinden (`/api/turso/voices`), site zaman aşımına uğrarsa doğrudan
        Turso Cloud veritabanından tüm canlı sesleri döndürür; önbellek kilitlidir.
        """
        with self._cache_lock:
            now = time.time()
            if not force_refresh and self._voices_cache is not None and (now - self._voices_ts) < ttl_sec:
                return list(self._voices_cache)

            voices = self._fetch_site_voices()
            if not voices:
                try:
                    voices = self._fetch_turso_cloud_voices()
                except Exception:
                    if self._voices_cache is not None:
                        return list(self._voices_cache)
                    raise
            if not voices:
                if self._voices_cache is not None:
                    return list(self._voices_cache)
                raise RuntimeError("Web sitesi ve Turso Cloud üzerinden ses listesi alınamadı.")

            self._sort_voices(voices)
            self._voices_cache = voices
            self._voices_ts = now
            return list(voices)

    def get_voice(self, identifier: str) -> Optional[dict]:
        """
        ses_id ('0001', '0069', '1'), id ('dervis', 'deneme_77'),
        display_name ('derviş', '10kalp') veya category ile web/Turso içinden arar.
        """
        if not identifier:
            return None
        clean = str(identifier).strip()
        padded = clean.zfill(4) if clean.isdigit() else clean
        clean_lower = fold_tr_lower(clean)
        padded_lower = fold_tr_lower(padded)

        try:
            voices = self.list_voices()
        except Exception:
            if clean_lower in _LOCKED_0069_ALIASES or padded_lower in _LOCKED_0069_ALIASES:
                return dict(_LOCKED_0069_LOCAL_ROW)
            raise

        for v in voices:
            if (
                fold_tr_lower(str(v.get("ses_id") or "")) in (clean_lower, padded_lower)
                or fold_tr_lower(str(v.get("id") or "")) == clean_lower
                or fold_tr_lower(str(v.get("display_name") or "")) == clean_lower
                or fold_tr_lower(str(v.get("category") or "")) == clean_lower
            ):
                return v
        for v in voices:
            if (
                clean_lower in fold_tr_lower(str(v.get("display_name") or ""))
                or clean_lower in fold_tr_lower(str(v.get("turkish_title") or ""))
            ):
                return v

        if _is_network_blocked():
            return dict(_LOCKED_0069_LOCAL_ROW) if clean_lower in _LOCKED_0069_ALIASES else None

        # Önbellekte yoksa doğrudan canlı Turso Cloud'da ara (yeni eklenmiş sesler)
        rows = self._query_cloud(
            _TURSO_VOICE_SELECT
            + " WHERE ses_id IN (?, ?) OR lower(id) = lower(?) OR lower(display_name) = lower(?) LIMIT 1",
            [clean, padded, clean, clean],
        )
        if rows:
            with self._cache_lock:
                self._voices_cache = None
            return self._normalize_voice(rows[0])
        return None

    def toggle_favorite(self, identifier: str) -> bool:
        """Sesin favori durumunu doğrudan canlı Turso Cloud üzerinde günceller."""
        voice = self.get_voice(identifier)
        if not voice:
            return False
        new_val = 0 if voice.get("is_favorite") else 1
        with self._cache_lock:
            self._voices_cache = None
        self._query_cloud("UPDATE voices SET is_favorite = ? WHERE id = ?", [new_val, voice["id"]])
        return bool(new_val == 1)

    def get_sample_audio(self, identifier: str) -> Tuple[Optional[bytes], Optional[str]]:
        """Önizleme sesini web sitesi (`/api/github/sample-audio/{id}`), yoksa canlı Turso Cloud'dan çeker."""
        if _is_network_blocked():
            return None, None
        voice = self.get_voice(identifier)
        sample_url = (voice or {}).get("cached_sample_url") or ""
        if not sample_url and voice and voice.get("id"):
            sample_url = f"/api/github/sample-audio/{voice['id']}"

        if sample_url:
            raw_url = sample_url if sample_url.startswith("http") else f"{self.cloud_base_url}{sample_url}"
            full_url = _validate_http_url(raw_url)
            if full_url:
                try:
                    req = urllib.request.Request(full_url, headers=CLOUD_HTTP_HEADERS, method="GET")
                    with urllib.request.urlopen(req, timeout=25) as resp:
                        payload = json.loads(resp.read().decode("utf-8"))
                    b64_str = payload.get("audioBase64") or ""
                    if payload.get("ok") and b64_str:
                        if "," in b64_str:
                            b64_str = b64_str.split(",", 1)[1]
                        return base64.b64decode(b64_str), (payload.get("mimeType") or "audio/wav")
                except Exception as e:
                    print(f"[TURSO CLIENT] Web örnek ses alınamadı ({identifier}): {e}")

        if voice and voice.get("id"):
            rows = self._query_cloud(
                "SELECT audio_base64, audio_mime_type FROM voices WHERE id = ? LIMIT 1",
                [voice["id"]],
            )
            if rows and rows[0].get("audio_base64"):
                b64_str = rows[0]["audio_base64"]
                if "," in b64_str:
                    b64_str = b64_str.split(",", 1)[1]
                return base64.b64decode(b64_str), (rows[0].get("audio_mime_type") or "audio/wav")

        return None, None


if __name__ == "__main__":
    client = TursoVoiceClient()
    all_v = client.list_voices()
    print(f"Canlı Ses Sayısı (Web + Turso): {len(all_v)}")
