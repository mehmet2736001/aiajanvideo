"""
NEXUS FTS5 Akıllı Medya & Sinema Katalog Sorgu Servisi (K-06)
=============================================================
`katalog/veri/nexus_katalog.db` (SQLite + FTS5) üzerinden:
  1. Türkçe diyakritik-katlamalı BM25 FTS5 tam metin arama (`varliklar_fts`)
  2. Kanonik etiket & eşanlam grafiği genişletme (`etiketler`, `varlik_etiketleri`)
  3. 114 Sûre + meşhur âyet / Siyer olay köprüsü (`sure_ayet_eslesmeleri`) + Tefsir Fihristi
  4. Varlık birliktelik grafiği (`varlik_iliskileri` / `birlikte_kullan`)
  5. 8 zorunlu kural motoru (`kurallar`):
     - `ONLY_HANEFI_FIGURELESS`: sıfır insan/yüz/beden/melek/hayvan figürü
     - `NO_MELODIC_DEFAULT`: varsayılan olarak yalnızca `gurultu` + `tonal` (1.864 ses)
     - `VOICE_0069_IMMUTABLE`: kilitli `#0069 (10kalp · deneme_77 · VA1-D2D65CDC)`
     - `MAX_3_SFX_LAYERS`: zemin + geçiş + vurgu (en fazla 3 katman)
     - `NO_DUPLICATE_RENDERER_FAMILY`: tek videoda tekrar eden sahne ailesi yok
     - `NO_SEA_ON_LAND_SCENES`: su/deniz geçmeyen metinde SU/deniz varlıkları engellenir
     - `NO_FLOATING_ICON_ON_CINEMA_WORLD`: flagship dünyalar & merkez kartlarda `anim_*` bastırılır
     - `DRAMATIC_PAUSE_BEFORE_SACRED`: kutsal âyet/doruk öncesi 0.40 sn dramatik sessizlik
ile tek çağrıda <15 ms kataloğa dayalı tam üretim reçetesi döndürür.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
import time
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

_STATIC_CATALOG_LOCK = threading.RLock()

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_KATALOG_DB_PATH = os.path.join(BASE_DIR, "katalog", "veri", "nexus_katalog.db")

VOICE_LOCK_INFO: Dict[str, Any] = {
    "ses_id": "0069",
    "voice_id": "deneme_77",
    "label": "10kalp",
    "fingerprint": "VA1-D2D65CDC",
    "display": "#0069 (10kalp · deneme_77 · VA1-D2D65CDC)",
    "immutable": True,
}

DEFAULT_AUDIO_MIX_DEFAULTS: Dict[str, Any] = {
    "speech_ducking_db": -8.0,
    "dramatic_pause_sec": 0.40,
    "peak_ceiling_dbfs": -0.9,
    "max_simultaneous_sfx_layers": 3,
}

_FOLD_TRANS = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "â": "a", "î": "i", "û": "u", "é": "e", "ê": "e",
    "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u",
    "Â": "a", "Î": "i", "Û": "u", "Ê": "e",
})

_QUERY_STOPWORDS = frozenset({
    "ve", "ile", "bir", "bu", "su", "o", "de", "da", "ki", "ne", "mi", "mu",
    "icin", "gibi", "olan", "olarak", "kadar", "uzere", "suresi", "sure", "suresinde",
    "ayet", "ayeti", "ayetinde", "ayetler", "ayetleri", "kuran", "kerim",
})

_WATER_EXACT_TOKENS = frozenset({"su", "nuh", "cudi", "nil", "derya"})
_WATER_STEMS = (
    "deniz", "okyanus", "firtin", "tufan", "dalga", "sefine", "gemi",
    "yagmur", "irmak", "nehir", "kizildeniz", "suyu", "sular", "abiss", "fener", "berzah",
)

_SIYER_EVENT_RULES: Tuple[Tuple[Tuple[str, ...], int, int], ...] = (
    (("571", "kutlu dogum", "mevlid", "veladet", "rebiulevvel", "rebiul evvel", "amine"), 0, 571),
    (("kisra", "medain", "eyvan", "14 burc", "bin yillik ates", "sonen ates", "save golu"), 0, 572),
    (("hicret", "622", "kubbe i hadra", "yesil kubbe", "kuba mescidi", "medine"), 0, 622),
)

_SACRED_TEXT_KEYWORDS = (
    "ayet", "ayetel", "besmele", "fatiha", "hadis", "kuran", "vahiy", "ikra",
    "tefsir", "meal", "ilahi kelam", "nuzul", "sure", "huzur", "dua", "munacat",
)

_SFX_DEFAULT_LAYER_SEEDS: Dict[str, Tuple[str, ...]] = {
    "zemin": (
        "SFX-UZ-ZHZ-02", "SFX-UZ-ZNR-02", "SFX-UZ-ZHS-02", "SFX-UZ-ZCM-02",
        "SFX-UZ-ZCN-02", "SFX-UZ-ZDR-02", "SFX-UZ-ZGC-02", "SFX-UZ-ZYG-02",
        "SFX-UZ-ZHZ-01", "SFX-UZ-ZNR-01", "SFX-UZ-ZHS-01", "SFX-UZ-ZCM-01",
        "SFX-UZ-ZCN-01", "SFX-UZ-ZDR-01", "SFX-UZ-ZGC-01", "SFX-UZ-ZYG-01",
    ),
    "gecis": ("SFX-IS-BSM-02", "SFX-NU-SFT-02", "SFX-NU-LRS-02"),
    "vurgu": ("SFX-IS-CEM-02", "SFX-IS-BEM-02", "SFX-IS-KRT-02", "SFX-IS-AMN-01"),
}

_ELMALILI_SURAH_RE = re.compile(r"^bg_elmalili_(\d{3})_")


def norm_ascii(text: str) -> str:
    """Türkçe büyük/küçük/şapkalı (NFD İ\u0307 dâhil) karakterleri güvenli biçimde küçük ASCII'ye katlar."""
    raw = str(text or "").replace("I\u0307", "i").replace("i\u0307", "i").replace("\u0307", "")
    folded = raw.translate(_FOLD_TRANS).lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", folded)
    return re.sub(r"\s+", " ", cleaned).strip()


def _safe_json_loads(raw: Any, default: Any) -> Any:
    """Bozuk JSON satırlarının katalog yüklemesini çökertmesini önler."""
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return default


def _validate_db_path(db_path: str) -> str:
    try:
        path_str = os.fspath(db_path)
    except TypeError as exc:
        raise ValueError("Geçerli katalog veritabanı yolu zorunludur.") from exc
    if not isinstance(path_str, str) or not path_str.strip() or "\x00" in path_str:
        raise ValueError("Geçersiz veya boş katalog veritabanı yolu.")
    if not os.path.isfile(path_str):
        raise FileNotFoundError(f"NEXUS katalog veritabanı bulunamadı: {path_str}")
    return os.path.abspath(path_str)


def has_water_context(text: str) -> bool:
    """Su/deniz/fırtına geçmeyen kara sahnelerinde SU varlıklarını dışlamak için bağlam kontrolü."""
    toks = norm_ascii(text).split()
    for tok in toks:
        if tok in _WATER_EXACT_TOKENS:
            return True
        if any(tok.startswith(stem) or stem in tok for stem in _WATER_STEMS if len(tok) >= 4):
            return True
    return False


def _connect_ro(db_path: str) -> sqlite3.Connection:
    abs_db = _validate_db_path(db_path)
    uri = f"{Path(abs_db).as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA cache_size = -16384")
    return conn


def _db_version_key(db_path: str) -> Tuple[str, int, int]:
    abs_db = _validate_db_path(db_path)
    st = os.stat(abs_db)
    return (abs_db, int(st.st_mtime_ns), int(st.st_size))


def _row_to_dict(row: sqlite3.Row, *, tags: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    dosya_yolu = str(row["dosya_yolu"] or "")
    disk_yolu = os.path.join(BASE_DIR, dosya_yolu.replace("/", os.sep)) if dosya_yolu else ""
    meta = _safe_json_loads(row["meta_json"], {})
    if not isinstance(meta, dict):
        meta = {}
    item: Dict[str, Any] = {
        "id": str(row["id"]),
        "runtime_id": str(meta.get("runtime_id") or row["alt_tur"] or row["id"]),
        "tur": str(row["tur"]),
        "alt_tur": str(row["alt_tur"] or ""),
        "kategori": str(row["kategori"] or ""),
        "kategori_ad": str(row["kategori_ad"] or ""),
        "aile": str(row["aile"] or ""),
        "renderer_ailesi": str(row["renderer_ailesi"] or ""),
        "ad": str(row["ad"]),
        "aciklama": str(row["aciklama"] or ""),
        "dosya_yolu": dosya_yolu,
        "disk_yolu": disk_yolu,
        "kaynak_kodu_yolu": str(row["kaynak_kodu_yolu"] or ""),
        "kalite_sinifi": str(row["kalite_sinifi"] or ""),
        "hanefi_figursiz": int(row["hanefi_figursiz"]),
        "melodisiz_uygun": int(row["melodisiz_uygun"]),
        "zaman_dilimi": str(row["zaman_dilimi"] or ""),
        "renk_sicakligi": float(row["renk_sicakligi"] or 0.0),
        "meta": meta,
        "_tag_weights": dict(tags or {}),
    }
    if dosya_yolu:
        item["eksiksiz_mi"] = os.path.isfile(disk_yolu)
    if "ses_tipi" in row.keys() and row["ses_tipi"] is not None:
        item["sfx_detay"] = {
            "sure_sn": float(row["sure_sn"]),
            "ornek_hizi_hz": int(row["ornek_hizi_hz"]),
            "kanal_sayisi": int(row["kanal_sayisi"]),
            "sure_sinifi": str(row["sure_sinifi"]),
            "parlaklik": str(row["parlaklik"]),
            "rms_db": float(row["rms_db"]),
            "peak_db": float(row["peak_db"]),
            "kullanim": str(row["kullanim"]),
            "sahne_ani": str(row["sahne_ani"]),
            "mood": str(row["mood"]),
            "yogunluk_1_5": int(row["yogunluk_1_5"]),
            "ses_tipi": str(row["ses_tipi"]),
            "dongu": bool(row["dongu"]),
            "onerilen_seviye": str(row["onerilen_seviye"]),
            "onerilen_fader_db": float(row["onerilen_fader_db"]),
            "kacin_kurallari": str(row["kacin_kurallari"]),
            "birlikte_kullan": [x.strip() for x in str(row["birlikte_kullan"] or "").split(",") if x.strip()],
            "lisans": str(row["lisans"] or "CC0-1.0"),
        }
    return item


@lru_cache(maxsize=6)
def _load_static_catalog_cached(abs_db_path: str, mtime_ns: int, size_bytes: int) -> Dict[str, Any]:
    """Kurallar, kanonik etiketler, 114+19 köprü satırları ve görsel varlıkları mtime+boyut anahtarıyla önbellekler."""
    del mtime_ns, size_bytes
    conn = _connect_ro(abs_db_path)
    try:
        rules = [
            {
                "kod": str(r["kod"]),
                "kategori": str(r["kategori"]),
                "oncelik": int(r["oncelik"]),
                "zorunlu": bool(r["zorunlu"]),
                "aciklama": str(r["aciklama"]),
                "parametre": _safe_json_loads(r["parametre_json"], {}),
            }
            for r in conn.execute("SELECT * FROM kurallar ORDER BY oncelik ASC").fetchall()
        ]

        tags: Dict[str, Dict[str, Any]] = {}
        synonym_to_tags: Dict[str, List[str]] = {}
        for r in conn.execute("SELECT etiket, grup, aciklama, es_anlamlar FROM etiketler").fetchall():
            code = str(r["etiket"])
            syns = [norm_ascii(x) for x in str(r["es_anlamlar"] or "").split(",") if norm_ascii(x)]
            norm_code = norm_ascii(code.replace("_", " "))
            if norm_code and norm_code not in syns:
                syns.append(norm_code)
            tags[code] = {
                "etiket": code,
                "grup": str(r["grup"]),
                "aciklama": str(r["aciklama"]),
                "es_anlamlar": syns,
            }
            for syn in syns:
                synonym_to_tags.setdefault(syn, []).append(code)

        bridge_by_key: Dict[Tuple[int, Optional[int]], Dict[str, Any]] = {}
        for r in conn.execute(
            "SELECT * FROM sure_ayet_eslesmeleri ORDER BY sure_no ASC, COALESCE(ayet_no, -1) ASC"
        ).fetchall():
            s_no = int(r["sure_no"])
            a_no = int(r["ayet_no"]) if r["ayet_no"] is not None else None
            bridge_by_key[(s_no, a_no)] = {
                "id": int(r["id"]),
                "sure_no": s_no,
                "ayet_no": a_no,
                "sure_adi": str(r["sure_adi"]),
                "tema_ozeti": str(r["tema_ozeti"] or ""),
                "oncelikli_bg_ids": _safe_json_loads(r["oncelikli_bg_ids"], []),
                "oncelikli_sfx_zemin": _safe_json_loads(r["oncelikli_sfx_zemin"], []),
                "oncelikli_sfx_gecis": _safe_json_loads(r["oncelikli_sfx_gecis"], []),
                "oncelikli_sfx_vurgu": _safe_json_loads(r["oncelikli_sfx_vurgu"], []),
                "yasakli_etiketler": _safe_json_loads(r["yasakli_etiketler"], []),
                "notlar": str(r["notlar"] or ""),
            }

        # Tüm varlık etiketleri & ilişkileri tek geçişte yüklenir (sorgu başına sıfır ek roundtrip)
        tag_map: Dict[str, Dict[str, float]] = {}
        for tr in conn.execute("SELECT varlik_id, etiket, agirlik FROM varlik_etiketleri").fetchall():
            tag_map.setdefault(str(tr["varlik_id"]), {})[str(tr["etiket"])] = float(tr["agirlik"])

        rel_map: Dict[str, Dict[str, float]] = {}
        for rr in conn.execute("SELECT kaynak_id, hedef_id, agirlik FROM varlik_iliskileri").fetchall():
            rel_map.setdefault(str(rr["kaynak_id"]), {})[str(rr["hedef_id"])] = float(rr["agirlik"])

        # Görsel varlıklar (bg, anim, text, transition, particle, camera, style) RAM'de hazır tutulur
        visual_by_tur: Dict[str, List[Dict[str, Any]]] = {}
        visual_by_id: Dict[str, Dict[str, Any]] = {}
        for vr in conn.execute("SELECT * FROM varliklar WHERE tur != 'sfx' ORDER BY id ASC").fetchall():
            vid = str(vr["id"])
            item = _row_to_dict(vr, tags=tag_map.get(vid))
            visual_by_tur.setdefault(item["tur"], []).append(item)
            visual_by_id[vid] = item

        sfx_by_id: Dict[str, Dict[str, Any]] = {}
        sfx_safety_by_id: Dict[str, Tuple[int, int, str]] = {}
        for sr_row in conn.execute(
            "SELECT v.*, s.sure_sn, s.ornek_hizi_hz, s.kanal_sayisi, s.sure_sinifi, s.parlaklik, "
            "       s.spektral_merkez_hz, s.rms_db, s.peak_db, s.karakter, s.kullanim, "
            "       s.video_turleri, s.sahne_ani, s.mood, s.yogunluk_1_5, s.ses_tipi, "
            "       s.dongu, s.onerilen_seviye, s.onerilen_fader_db, s.kacin_kurallari, "
            "       s.birlikte_kullan, s.lisans "
            "FROM varliklar v LEFT JOIN ses_detaylari s ON s.varlik_id = v.id "
            "WHERE v.tur = 'sfx'"
        ).fetchall():
            sid = str(sr_row["id"])
            sfx_by_id[sid] = _row_to_dict(sr_row, tags=tag_map.get(sid))
            sfx_safety_by_id[sid] = (
                int(sr_row["hanefi_figursiz"]),
                int(sr_row["melodisiz_uygun"]),
                str(sr_row["ses_tipi"] or ""),
            )

        tag_to_sfx_weights: Dict[str, List[Tuple[str, float]]] = {}
        for vid, t_weights in tag_map.items():
            if vid in sfx_by_id:
                for tcode, tw in t_weights.items():
                    tag_to_sfx_weights.setdefault(tcode, []).append((vid, tw))

        multi_syns: List[Tuple[str, List[str]]] = []
        word_syns_by_p3: Dict[str, List[Tuple[str, List[str]]]] = {}
        for syn, codes in synonym_to_tags.items():
            if not syn:
                continue
            if " " in syn or not syn.isalnum():
                multi_syns.append((syn, codes))
            elif len(syn) >= 3:
                word_syns_by_p3.setdefault(syn[:3], []).append((syn, codes))

        surah_name_single: Dict[str, Tuple[int, Dict[str, Any]]] = {}
        surah_name_multi: List[Tuple[str, int, Dict[str, Any]]] = []
        for (b_sno, b_ano), b_row in bridge_by_key.items():
            if b_sno > 0 and b_ano is None:
                s_norm = norm_ascii(b_row["sure_adi"])
                if len(s_norm) >= 4:
                    if " " in s_norm:
                        surah_name_multi.append((s_norm, b_sno, b_row))
                    else:
                        surah_name_single[s_norm] = (b_sno, b_row)

        all_ids_upper: List[Tuple[str, str, str]] = [
            (vid.upper(), vid, item["tur"]) for vid, item in visual_by_id.items()
        ] + [
            (sid.upper(), sid, "sfx") for sid in sfx_by_id
        ]

        meta = {
            str(r["anahtar"]): str(r["deger"])
            for r in conn.execute("SELECT anahtar, deger FROM katalog_meta").fetchall()
        }
        return {
            "rules": rules,
            "tags": tags,
            "synonym_to_tags": synonym_to_tags,
            "synonym_index": {"multi": multi_syns, "p3": word_syns_by_p3},
            "surah_name_single": surah_name_single,
            "surah_name_multi": surah_name_multi,
            "all_ids_upper": all_ids_upper,
            "bridge_by_key": bridge_by_key,
            "tag_map": tag_map,
            "rel_map": rel_map,
            "visual_by_tur": visual_by_tur,
            "visual_by_id": visual_by_id,
            "sfx_by_id": sfx_by_id,
            "sfx_safety_by_id": sfx_safety_by_id,
            "tag_to_sfx_weights": tag_to_sfx_weights,
            "meta": meta,
        }
    finally:
        conn.close()


def _get_static_catalog(db_path: str) -> Dict[str, Any]:
    with _STATIC_CATALOG_LOCK:
        abs_path, mtime_ns, size_bytes = _db_version_key(db_path)
        return _load_static_catalog_cached(abs_path, mtime_ns, size_bytes)


def _infer_canonical_tags(
    norm_text: str,
    synonym_to_tags: Dict[str, List[str]],
    *,
    synonym_index: Optional[Dict[str, Any]] = None,
) -> Dict[str, float]:
    """Normalize metin içindeki eşanlamlılardan kanonik etiket ağırlık haritası üretir."""
    padded = f" {norm_text} "
    scores: Dict[str, float] = {}
    if synonym_index is not None:
        for syn, codes in synonym_index["multi"]:
            matched = f" {syn} " in padded if " " in syn else (len(syn) >= 3 and syn in norm_text)
            if matched:
                w = 1.6 if " " in syn else 1.2
                for code in codes:
                    scores[code] = max(scores.get(code, 0.0), w)
        p3_map: Dict[str, List[Tuple[str, List[str]]]] = synonym_index["p3"]
        for tok in set(re.findall(r"[a-z0-9]+", norm_text)):
            if len(tok) < 3:
                continue
            for syn, codes in p3_map.get(tok[:3], ()):
                if tok.startswith(syn):
                    for code in codes:
                        scores[code] = max(scores.get(code, 0.0), 1.2)
        return scores

    for syn, codes in synonym_to_tags.items():
        if not syn:
            continue
        if " " in syn:
            matched = f" {syn} " in padded
        elif len(syn) >= 3:
            matched = bool(re.search(rf"\b{re.escape(syn)}", norm_text))
        else:
            matched = False
        if matched:
            for code in codes:
                scores[code] = max(scores.get(code, 0.0), 1.6 if " " in syn else 1.2)
    return scores


_EXPLICIT_QURAN_MARKERS = (
    "sure", "suresi", "suresinde", "suresindeki", "suresini",
    "ayet", "ayeti", "ayetinde", "ayetel", "ayetul", "kursi",
    "kuran", "kur an",
)
_KURSI_COMPACT_KEYS = ("ayetulkursi", "ayetelkursi")

_THEMATIC_BG_PRIORITY_RULES: Tuple[Tuple[Tuple[str, ...], Tuple[str, ...]], ...] = (
    (("sevr", " 9 40 "), ("bg_tevbe_sevr_cave_sekine", "bg_cave_light")),
    (("yusuf", "kuyu", "zindan", " 12 87 "), ("bg_yusuf_eleven_stars_well_light", "bg_elmalili_002_214_imtihan_sarsintisi_ve_nasrullahi_karib")),
    (("iki deniz", "berzah", " 55 19 "), ("bg_rahman_19_two_seas_coral", "bg_furkan_two_seas_barrier", "bg_fatir_two_seas_pearls_depth")),
    (("mizan", "terazi", "hesap gunu", "yevmiddin"), ("bg_elmalili_001_004_maliki_yevmiddin_mizan", "bg_nisa_atom_scale_justice", "bg_fatiha_yevmiddin_horizon")),
    ((" 2 186 ", "kullarim beni", "cok yakinim", "icabet", "munacat"), ("bg_elmalili_002_186_fe_inni_qarib_dua_icabet_whisper_nur",)),
)


def _has_explicit_quran_intent(query: str) -> bool:
    nq = norm_ascii(query)
    if not nq:
        return False
    if re.search(r"\b\d{1,3}\s*[:/]\s*\d{1,3}\b", query or ""):
        return True
    nq_compact = re.sub(r"[^a-z0-9]+", "", nq)
    if any(k in nq_compact for k in _KURSI_COMPACT_KEYS):
        return True
    words = nq.split()
    if any(m in words or m in nq for m in _EXPLICIT_QURAN_MARKERS):
        return True
    # Sadece doğrudan "Nur 34", "İhlas" gibi kısa (<= 3 kelimelik) sûre/âyet sorgularına izin ver
    return len(words) <= 3


def _parse_query_verse_ref(query: str) -> Optional[Tuple[int, int]]:
    """Sorgudan Sûre/Âyet referansı (`24:34`, `Nur Suresi 34`, vb.) çıkarır."""
    m_num = re.search(r"\b(\d{1,3})\s*[:/]\s*(\d{1,3})\b", query or "")
    if m_num:
        s_no, a_no = int(m_num.group(1)), int(m_num.group(2))
        if 1 <= s_no <= 114 and 1 <= a_no <= 286:
            return (s_no, a_no)
    if not _has_explicit_quran_intent(query):
        return None
    nq_compact = re.sub(r"[^a-z0-9]+", "", norm_ascii(query))
    if any(k in nq_compact for k in _KURSI_COMPACT_KEYS):
        return (2, 255)
    try:
        from core.quran_verse_service import parse_verse_ref
        return parse_verse_ref(query)
    except Exception:
        return None


def _build_fts_match(tokens: Iterable[str]) -> str:
    """FTS5 sözdizim hatası oluşturmayan güvenli OR sorgusu kurar."""
    cleaned: List[str] = []
    seen: Set[str] = set()
    for raw in tokens:
        t = re.sub(r"[^a-z0-9]", "", raw.lower())
        if len(t) < 2 or t in seen or t in _QUERY_STOPWORDS:
            continue
        seen.add(t)
        cleaned.append(f'"{t}"*')
    if not cleaned:
        for raw in tokens:
            t = re.sub(r"[^a-z0-9]", "", raw.lower())
            if len(t) >= 2 and t not in seen:
                seen.add(t)
                cleaned.append(f'"{t}"')
    return " OR ".join(cleaned[:8])


def _resolve_query_context(
    query: str,
    static_meta: Dict[str, Any],
    *,
    include_verse_details: bool = True,
) -> Dict[str, Any]:
    raw_query = (query or "").strip()
    norm_q = norm_ascii(raw_query)
    padded_q = f" {norm_q} "
    bridge_by_key: Dict[Tuple[int, Optional[int]], Dict[str, Any]] = static_meta["bridge_by_key"]

    bridge_matches: List[Dict[str, Any]] = []
    seen_bridge_ids: Set[int] = set()

    def _add_bridge(row: Optional[Dict[str, Any]]) -> None:
        if row and row["id"] not in seen_bridge_ids:
            seen_bridge_ids.add(row["id"])
            copied = dict(row)
            for list_key in (
                "oncelikli_bg_ids",
                "oncelikli_sfx_zemin",
                "oncelikli_sfx_gecis",
                "oncelikli_sfx_vurgu",
                "yasakli_etiketler",
            ):
                if isinstance(copied.get(list_key), list):
                    copied[list_key] = list(copied[list_key])
            bridge_matches.append(copied)

    for kws, s_no, a_no in _SIYER_EVENT_RULES:
        if any((f" {kw} " in padded_q if " " in kw or kw.isdigit() else kw in norm_q) for kw in kws):
            _add_bridge(bridge_by_key.get((s_no, a_no)))

    verse_ref = _parse_query_verse_ref(raw_query)
    verse_info: Optional[Dict[str, Any]] = None
    surah_no: Optional[int] = verse_ref[0] if verse_ref else None
    ayah_no: Optional[int] = verse_ref[1] if verse_ref else None

    if surah_no is not None and ayah_no is not None:
        _add_bridge(bridge_by_key.get((surah_no, ayah_no)))
        _add_bridge(bridge_by_key.get((surah_no, None)))
        if include_verse_details:
            try:
                from core.quran_verse_service import lookup_verse
                verse_info = lookup_verse(surah_no, ayah_no)
            except Exception:
                verse_info = None

    if not surah_no and _has_explicit_quran_intent(raw_query):
        for s_norm, b_sno, b_row in static_meta.get("surah_name_multi", ()):
            if f" {s_norm} " in padded_q:
                surah_no = b_sno
                _add_bridge(b_row)
                break
        if not surah_no:
            s_single = static_meta.get("surah_name_single") or {}
            for tok in norm_q.split():
                hit = s_single.get(tok)
                if hit:
                    surah_no, b_row = hit
                    _add_bridge(b_row)
                    break

    priority_bgs: Dict[str, float] = {}
    priority_zemin: Dict[str, float] = {}
    priority_gecis: Dict[str, float] = {}
    priority_vurgu: Dict[str, float] = {}
    forbidden_tags: Set[str] = set()
    semantic_chunks: List[str] = [norm_q]

    for idx, br in enumerate(bridge_matches):
        # Özel Siyer/âyet satırları yüksek öncelik alır
        tier_boost = 18.0 if br["ayet_no"] is not None else 11.0
        for rank, bg_id in enumerate(br["oncelikli_bg_ids"]):
            priority_bgs[bg_id] = max(priority_bgs.get(bg_id, 0.0), tier_boost - rank * 1.1)
        for rank, s_id in enumerate(br["oncelikli_sfx_zemin"]):
            priority_zemin[s_id] = max(priority_zemin.get(s_id, 0.0), tier_boost - rank * 1.0)
        for rank, s_id in enumerate(br["oncelikli_sfx_gecis"]):
            priority_gecis[s_id] = max(priority_gecis.get(s_id, 0.0), tier_boost - rank * 1.0)
        for rank, s_id in enumerate(br["oncelikli_sfx_vurgu"]):
            priority_vurgu[s_id] = max(priority_vurgu.get(s_id, 0.0), tier_boost - rank * 1.0)
        for yt in br["yasakli_etiketler"]:
            forbidden_tags.add(norm_ascii(yt))
        if idx == 0 and br["tema_ozeti"]:
            semantic_chunks.append(norm_ascii(br["tema_ozeti"]))

    for t_triggers, t_bg_ids in _THEMATIC_BG_PRIORITY_RULES:
        if any((kw in padded_q if kw.startswith(" ") else kw in norm_q) for kw in t_triggers):
            for rank, bg_id in enumerate(t_bg_ids):
                priority_bgs[bg_id] = max(priority_bgs.get(bg_id, 0.0), 34.0 - rank * 14.0)

    if verse_info:
        sug_bg = str(verse_info.get("suggestedBg") or "").strip()
        if sug_bg:
            priority_bgs[sug_bg] = max(priority_bgs.get(sug_bg, 0.0), 16.0)
        gloss_words = " ".join(
            str(w.get("turkce") or "") for w in (verse_info.get("arabicWords") or [])[:24]
        )
        meal_head = str(verse_info.get("primaryMeal") or verse_info.get("tursoMealDiyanet") or "")[:240]
        summary_head = str(verse_info.get("tefsirSummary") or "")[:240]
        semantic_chunks.append(norm_ascii(f"{gloss_words} {meal_head} {summary_head}"))

    combined_semantic = " ".join(c for c in semantic_chunks if c).strip()
    inferred_tags = _infer_canonical_tags(
        combined_semantic,
        static_meta["synonym_to_tags"],
        synonym_index=static_meta.get("synonym_index"),
    )
    for tag_code in inferred_tags:
        tag_syns = static_meta["tags"].get(tag_code, {}).get("es_anlamlar", [])
        combined_semantic += " " + norm_ascii(tag_code.replace("_", " "))
        if tag_syns:
            combined_semantic += " " + " ".join(tag_syns[:3])

    water_ctx = has_water_context(raw_query) or has_water_context(
        " ".join(br["tema_ozeti"] for br in bridge_matches if br["ayet_no"] is not None)
    ) or (
        bool(verse_info) and has_water_context(str(verse_info.get("tefsirSummary") or "")[:220])
    )
    if not water_ctx:
        forbidden_tags.add("deniz_firtina")

    is_sacred_quote = bool(verse_info or surah_no) or any(
        kw in norm_q for kw in _SACRED_TEXT_KEYWORDS
    )

    tokens = combined_semantic.split()
    fts_match = _build_fts_match(tokens)
    direct_ids = [
        tok for tok in re.findall(r"[A-Za-z0-9_-]{4,}", raw_query)
        if ("-" in tok or "_" in tok)
    ]

    return {
        "raw_query": raw_query,
        "norm_query": norm_q,
        "surah_no": surah_no,
        "ayah_no": ayah_no,
        "verse_info": verse_info,
        "bridge_matches": bridge_matches,
        "inferred_tags": inferred_tags,
        "water_context": water_ctx,
        "is_sacred_quote": is_sacred_quote,
        "forbidden_tags": forbidden_tags,
        "priority_bgs": priority_bgs,
        "priority_zemin": priority_zemin,
        "priority_gecis": priority_gecis,
        "priority_vurgu": priority_vurgu,
        "fts_match": fts_match,
        "direct_ids": direct_ids,
    }


def _strip_internal_fields(item: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(item)
    out.pop("_tag_weights", None)
    return out


def _score_candidate_raw(
    item: Dict[str, Any],
    ctx: Dict[str, Any],
    *,
    bm25_by_id: Dict[str, float],
    cooccur_weights: Optional[Dict[str, float]] = None,
    sfx_role: Optional[str] = None,
    nq_bg_flags: Optional[Tuple[bool, bool]] = None,
) -> Tuple[float, float, float, float, float, float, float]:
    vid = item["id"]
    tur = item["tur"]
    item_tags: Dict[str, float] = item.get("_tag_weights") or {}
    inferred_tags: Dict[str, float] = ctx["inferred_tags"]

    bm25_comp = bm25_by_id.get(vid, 0.0)
    tag_comp = 0.0
    for t, w in item_tags.items():
        inf_w = inferred_tags.get(t)
        if inf_w is not None:
            tag_comp += (2.0 if w > 2.0 else w) * inf_w
    cooccur_comp = cooccur_weights.get(vid, 0.0) if cooccur_weights else 0.0

    bridge_comp = 0.0
    if tur == "bg":
        bridge_comp = ctx["priority_bgs"].get(vid, 0.0)
        # Belirli bir sûre istendiğinde ilgisiz başka sûrelerin Elmalılı katmanını geriye çek
        if ctx["surah_no"]:
            m_elm = _ELMALILI_SURAH_RE.match(vid)
            if m_elm and int(m_elm.group(1)) != int(ctx["surah_no"]):
                bridge_comp -= 10.0
        # K-16 + K-19: Saf Mekke/Kâbe/Hira veya Kudüs/İsrâ cümlelerinde (Medine/Hicret geçmedikçe) Medine dünyalarını geriye çek
        if nq_bg_flags is not None:
            has_mecca_or_quds, has_medina = nq_bg_flags
        else:
            nq_bg = ctx["norm_query"]
            has_mecca_or_quds = any(k in nq_bg for k in ("mekke", "kabe", "hira", "fil yili", "kudus", "aksa", "isra", "kubbetu"))
            has_medina = any(k in nq_bg for k in ("medine", "hicret", "kuba", "yesrib", "ensar", "yesil kubbe", "ravza"))
        if has_mecca_or_quds and not has_medina and (vid.startswith("bg_medina_") or vid in ("bg_prophets_green_dome", "bg_tevbe_quba_mosque_dawn")):
            bridge_comp -= 16.0
    elif tur == "sfx":
        if sfx_role == "zemin":
            bridge_comp = ctx["priority_zemin"].get(vid, 0.0)
        elif sfx_role == "gecis":
            bridge_comp = ctx["priority_gecis"].get(vid, 0.0)
            # İsimli sûre jenerikleri (SFX-SR-*) yalnızca hedef sûre eşleştiğinde kullanılır
            if item["kategori"] == "SR" and vid not in ctx["priority_gecis"]:
                bridge_comp -= 14.0
        elif sfx_role == "vurgu":
            bridge_comp = ctx["priority_vurgu"].get(vid, 0.0)
            if item["kategori"] in ("SR", "UZ"):
                bridge_comp -= 18.0
        else:
            bridge_comp = max(
                ctx["priority_zemin"].get(vid, 0.0),
                ctx["priority_gecis"].get(vid, 0.0),
                ctx["priority_vurgu"].get(vid, 0.0),
            )
            if item["kategori"] == "SR" and vid not in ctx["priority_gecis"]:
                bridge_comp -= 12.0

    ks_name = item["kalite_sinifi"]
    qual_comp = 11.5 if ks_name == "flagship_faz2" else (2.5 if ks_name == "elmalili_6katman" else (1.0 if ks_name == "cc0_sentez" else 0.6))

    role_comp = 0.0
    if tur == "sfx" and "sfx_detay" in item:
        sd = item["sfx_detay"]
        if sfx_role == "zemin":
            # Zemin katmanı daima dikişsiz döngü veya uzun (>=12 sn) atmosfer olmalıdır
            if item["kategori"] == "UZ":
                role_comp += 18.0
            elif sd["dongu"] and sd["sure_sn"] >= 12.0:
                role_comp += 16.0
            elif sd["dongu"]:
                role_comp += 6.0
            if sd["sure_sn"] >= 12.0:
                role_comp += 5.5
            elif sd["sure_sn"] >= 8.0:
                role_comp += 2.5
            elif sd["sure_sn"] < 8.0:
                role_comp -= 12.0 if sd["dongu"] else 24.0
        elif sfx_role == "gecis":
            if item["kategori"] in ("SR", "TR", "NU", "BS"):
                role_comp += 3.5
            if 0.8 <= sd["sure_sn"] <= 14.0:
                role_comp += 1.5
        elif sfx_role == "vurgu":
            if not sd["dongu"] and 0.4 <= sd["sure_sn"] <= 9.0:
                role_comp += 3.0
            if item["kategori"] in ("IS", "HT", "NU", "YZ"):
                role_comp += 2.0
    elif tur == "text":
        if ctx["is_sacred_quote"] and item["kategori"] == "KUTSAL_PENCERE":
            role_comp += 6.5
        elif not ctx["is_sacred_quote"] and item["alt_tur"] == "lower":
            role_comp += 2.0
    elif tur == "camera":
        if ctx["is_sacred_quote"] and item["runtime_id"] in (
            "contemplative_still_breathe", "dolly_push_breathe", "macro_creep_in"
        ):
            role_comp += 4.5
    elif tur == "transition":
        if item["kategori"] == "OPTIK":
            role_comp += 1.8
    elif tur == "style":
        if ctx["is_sacred_quote"] and item["runtime_id"] in ("ayet_tezhip", "tefekkur_hikmet"):
            role_comp += 3.5

    total_score = round(bm25_comp + tag_comp + bridge_comp + qual_comp + cooccur_comp + role_comp, 4)
    return (total_score, bm25_comp, tag_comp, bridge_comp, qual_comp, cooccur_comp, role_comp)


def _materialize_scored_item(
    item: Dict[str, Any],
    comps: Tuple[float, float, float, float, float, float, float],
) -> Dict[str, Any]:
    total_score, bm25_comp, tag_comp, bridge_comp, qual_comp, cooccur_comp, role_comp = comps
    item_tags: Dict[str, float] = item.get("_tag_weights") or {}
    out = _strip_internal_fields(item)
    out["skor"] = total_score
    out["skor_detay"] = {
        "bm25": round(bm25_comp, 3),
        "etiket": round(tag_comp, 3),
        "kopru": round(bridge_comp, 3),
        "kalite": round(qual_comp, 3),
        "iliski": round(cooccur_comp, 3),
        "rol": round(role_comp, 3),
    }
    out["etiketler"] = sorted(item_tags.keys())
    return out


def _score_candidate(
    item: Dict[str, Any],
    ctx: Dict[str, Any],
    *,
    bm25_by_id: Dict[str, float],
    cooccur_weights: Optional[Dict[str, float]] = None,
    sfx_role: Optional[str] = None,
) -> Tuple[float, Dict[str, Any]]:
    comps = _score_candidate_raw(
        item,
        ctx,
        bm25_by_id=bm25_by_id,
        cooccur_weights=cooccur_weights,
        sfx_role=sfx_role,
    )
    return (comps[0], _materialize_scored_item(item, comps))


def _allows_asset(
    item: Dict[str, Any],
    *,
    allow_melodic: bool,
    require_hanefi: bool,
    enforce_water_guard: bool,
    water_ctx: bool,
    excl_fams: Set[str],
    excl_ids: Set[str],
    kalite_sinifi: Optional[str],
) -> bool:
    vid = item["id"]
    tur = item["tur"]
    if vid in excl_ids:
        return False
    if require_hanefi and item["hanefi_figursiz"] != 1:
        return False
    if not allow_melodic and tur == "sfx" and item["melodisiz_uygun"] != 1:
        return False
    if kalite_sinifi and item["kalite_sinifi"] != kalite_sinifi:
        return False
    if tur == "bg" and item["renderer_ailesi"] in excl_fams:
        return False
    if enforce_water_guard and not water_ctx:
        if tur == "bg" and item["kategori"] == "SU":
            return False
        item_tags = item.get("_tag_weights") or {}
        if "deniz_firtina" in item_tags and tur in ("bg", "particle", "sfx") and item["kategori"] in ("SU", "DG"):
            norm_title = norm_ascii(item["ad"] + " " + item["aciklama"])
            if any(k in norm_title for k in ("deniz", "dalga", "firtina", "gemi", "okyanus")):
                return False
    return True


def _fetch_bm25_and_sfx_rows(
    conn: sqlite3.Connection,
    ctx: Dict[str, Any],
    static_meta: Dict[str, Any],
    *,
    need_sfx: bool,
    tur_list: Optional[Sequence[str]],
    allow_melodic: bool,
    require_hanefi: bool,
    extra_sfx_ids: Iterable[str] = (),
    fts_limit: int = 240,
) -> Tuple[Dict[str, float], Dict[str, Dict[str, Any]]]:
    """Tek FTS5 taraması + tek SFX detay sorgusuyla tüm aday havuzunu yükler."""
    bm25_by_id: Dict[str, float] = {}
    sfx_ids: Set[str] = set()

    where_extra: List[str] = []
    params: List[Any] = []
    if require_hanefi:
        where_extra.append("v.hanefi_figursiz = 1")
    if not allow_melodic:
        where_extra.append("(v.tur != 'sfx' OR v.melodisiz_uygun = 1)")
    if tur_list:
        ph = ",".join("?" for _ in tur_list)
        where_extra.append(f"v.tur IN ({ph})")
        params.extend(tur_list)
    where_sql = (" AND " + " AND ".join(where_extra)) if where_extra else ""

    if ctx["fts_match"]:
        fts_sql = f"""
            SELECT varliklar_fts.varlik_id, v.tur, bm25(varliklar_fts) AS bscore
            FROM varliklar_fts
            JOIN varliklar v ON v.id = varliklar_fts.varlik_id
            WHERE varliklar_fts MATCH ?{where_sql}
            ORDER BY bscore ASC
            LIMIT ?
        """
        try:
            fts_rows = conn.execute(fts_sql, [ctx["fts_match"], *params, fts_limit]).fetchall()
        except sqlite3.OperationalError:
            fts_rows = []
        for r in fts_rows:
            vid = str(r["varlik_id"])
            bm25_by_id[vid] = max(0.0, min(12.0, -float(r["bscore"])))
            if r["tur"] == "sfx":
                sfx_ids.add(vid)

    all_ids_upper: List[Tuple[str, str, str]] = static_meta.get("all_ids_upper") or []
    for did in ctx["direct_ids"]:
        did_u = did.upper()
        did_norm_u = did.rstrip("-_").upper()
        if all_ids_upper:
            matched_cnt = 0
            for vid_u, vid, vtur in all_ids_upper:
                if vid_u == did_u or vid_u.startswith(did_norm_u):
                    exact_boost = 16.0 if vid_u == did_u else 11.0
                    bm25_by_id[vid] = max(bm25_by_id.get(vid, 0.0), exact_boost)
                    if vtur == "sfx":
                        sfx_ids.add(vid)
                    matched_cnt += 1
                    if matched_cnt >= 20:
                        break
        else:
            did_norm = did.rstrip("-_")
            rows_did = conn.execute(
                "SELECT id, tur FROM varliklar WHERE UPPER(id) = UPPER(?) OR UPPER(id) LIKE UPPER(?) LIMIT 20",
                (did, f"{did_norm}%"),
            ).fetchall()
            for row in rows_did:
                vid = str(row["id"])
                exact_boost = 16.0 if vid.upper() == did_u else 11.0
                bm25_by_id[vid] = max(bm25_by_id.get(vid, 0.0), exact_boost)
                if row["tur"] == "sfx":
                    sfx_ids.add(vid)

    sfx_by_id: Dict[str, Dict[str, Any]] = {}
    if need_sfx:
        sfx_ids.update(ctx["priority_zemin"].keys())
        sfx_ids.update(ctx["priority_gecis"].keys())
        sfx_ids.update(ctx["priority_vurgu"].keys())
        sfx_ids.update(extra_sfx_ids)
        for seed_list in _SFX_DEFAULT_LAYER_SEEDS.values():
            sfx_ids.update(seed_list)

        cached_sfx = static_meta.get("sfx_by_id") or {}
        if ctx["inferred_tags"] and len(sfx_ids) < 60:
            tag_to_sfx = static_meta.get("tag_to_sfx_weights") or {}
            if tag_to_sfx:
                sfx_tag_scores: Dict[str, float] = {}
                for tcode in ctx["inferred_tags"]:
                    for svid, sw in tag_to_sfx.get(tcode, ()):
                        rec_c = cached_sfx.get(svid)
                        if not rec_c:
                            continue
                        if not allow_melodic and rec_c["melodisiz_uygun"] != 1:
                            continue
                        if require_hanefi and rec_c["hanefi_figursiz"] != 1:
                            continue
                        sfx_tag_scores[svid] = sfx_tag_scores.get(svid, 0.0) + sw
                top_tagged = sorted(sfx_tag_scores.items(), key=lambda x: -x[1])[:60]
                for svid, _ in top_tagged:
                    sfx_ids.add(svid)
            else:
                tag_ph = ",".join("?" for _ in ctx["inferred_tags"])
                sfx_tag_where = "v.tur = 'sfx'" + ("" if allow_melodic else " AND v.melodisiz_uygun = 1")
                for r in conn.execute(
                    f"""
                    SELECT ve.varlik_id
                    FROM varlik_etiketleri ve
                    JOIN varliklar v ON v.id = ve.varlik_id
                    WHERE ve.etiket IN ({tag_ph}) AND {sfx_tag_where}
                    GROUP BY ve.varlik_id
                    ORDER BY SUM(ve.agirlik) DESC
                    LIMIT 60
                    """,
                    list(ctx["inferred_tags"].keys()),
                ).fetchall():
                    sfx_ids.add(str(r["varlik_id"]))

        if sfx_ids:
            if cached_sfx:
                for sid in sfx_ids:
                    rec_c = cached_sfx.get(sid)
                    if not rec_c:
                        continue
                    if not allow_melodic and rec_c["melodisiz_uygun"] != 1:
                        continue
                    if require_hanefi and rec_c["hanefi_figursiz"] != 1:
                        continue
                    sfx_by_id[sid] = dict(rec_c)
            else:
                ph_s = ",".join("?" for _ in sfx_ids)
                sfx_filter = " AND v.melodisiz_uygun = 1" if not allow_melodic else ""
                hanefi_filter = " AND v.hanefi_figursiz = 1" if require_hanefi else ""
                sql = f"""
                    SELECT v.*, s.sure_sn, s.ornek_hizi_hz, s.kanal_sayisi, s.sure_sinifi, s.parlaklik,
                           s.spektral_merkez_hz, s.rms_db, s.peak_db, s.karakter, s.kullanim,
                           s.video_turleri, s.sahne_ani, s.mood, s.yogunluk_1_5, s.ses_tipi,
                           s.dongu, s.onerilen_seviye, s.onerilen_fader_db, s.kacin_kurallari,
                           s.birlikte_kullan, s.lisans
                    FROM varliklar v
                    JOIN ses_detaylari s ON s.varlik_id = v.id
                    WHERE v.id IN ({ph_s}){hanefi_filter}{sfx_filter}
                """
                tag_map = static_meta["tag_map"]
                for sr in conn.execute(sql, list(sfx_ids)).fetchall():
                    sid = str(sr["id"])
                    sfx_by_id[sid] = _row_to_dict(sr, tags=tag_map.get(sid))

    return bm25_by_id, sfx_by_id


def _rank_pool(
    pool: Iterable[Dict[str, Any]],
    ctx: Dict[str, Any],
    *,
    bm25_by_id: Dict[str, float],
    limit: int,
    allow_melodic: bool,
    require_hanefi: bool,
    enforce_water_guard: bool,
    excl_fams: Set[str],
    excl_ids: Set[str],
    kalite_sinifi: Optional[str] = None,
    sfx_role: Optional[str] = None,
    cooccur_weights: Optional[Dict[str, float]] = None,
) -> List[Dict[str, Any]]:
    scored: List[Tuple[float, str, Dict[str, Any], Tuple[float, float, float, float, float, float, float]]] = []
    water_ctx = bool(ctx["water_context"])
    nq_bg = ctx["norm_query"]
    nq_bg_flags = (
        any(k in nq_bg for k in ("mekke", "kabe", "hira", "fil yili", "kudus", "aksa", "isra", "kubbetu")),
        any(k in nq_bg for k in ("medine", "hicret", "kuba", "yesrib", "ensar", "yesil kubbe", "ravza")),
    )
    for item in pool:
        if not _allows_asset(
            item,
            allow_melodic=allow_melodic,
            require_hanefi=require_hanefi,
            enforce_water_guard=enforce_water_guard,
            water_ctx=water_ctx,
            excl_fams=excl_fams,
            excl_ids=excl_ids,
            kalite_sinifi=kalite_sinifi,
        ):
            continue
        comps = _score_candidate_raw(
            item,
            ctx,
            bm25_by_id=bm25_by_id,
            cooccur_weights=cooccur_weights,
            sfx_role=sfx_role,
            nq_bg_flags=nq_bg_flags,
        )
        scored.append((-comps[0], item["id"], item, comps))
    scored.sort(key=lambda pair: (pair[0], pair[1]))
    return [_materialize_scored_item(item, comps) for _, _, item, comps in scored[:limit]]


def search_catalog(
    query: str,
    *,
    tur: Optional[Union[str, Sequence[str]]] = None,
    limit: int = 12,
    allow_melodic: bool = False,
    require_hanefi: bool = True,
    enforce_water_guard: Optional[bool] = None,
    excluded_renderer_families: Optional[Iterable[str]] = None,
    excluded_ids: Optional[Iterable[str]] = None,
    kalite_sinifi: Optional[str] = None,
    include_verse_details: bool = False,
    db_path: str = DEFAULT_KATALOG_DB_PATH,
) -> Dict[str, Any]:
    """SQLite FTS5 + etiket + kural skorlaması ile katalogda hızlı arama yapar."""
    t0 = time.perf_counter()
    try:
        safe_limit = max(1, min(200, int(limit)))
    except (TypeError, ValueError):
        safe_limit = 12
    static_meta = _get_static_catalog(db_path)
    ctx = _resolve_query_context(query, static_meta, include_verse_details=include_verse_details)

    if tur is None:
        tur_list: Optional[Sequence[str]] = None
    elif isinstance(tur, str):
        tur_list = [t.strip() for t in tur.split(",") if t.strip()]
    else:
        tur_list = list(tur)

    need_sfx = tur_list is None or "sfx" in tur_list
    water_guard = True if enforce_water_guard is None else bool(enforce_water_guard)
    excl_fams = {str(x) for x in (excluded_renderer_families or ()) if x}
    excl_ids = {str(x) for x in (excluded_ids or ()) if x}

    conn = _connect_ro(db_path)
    try:
        bm25_by_id, sfx_by_id = _fetch_bm25_and_sfx_rows(
            conn,
            ctx,
            static_meta,
            need_sfx=need_sfx,
            tur_list=tur_list,
            allow_melodic=allow_melodic,
            require_hanefi=require_hanefi,
            fts_limit=max(120, safe_limit * 12),
        )
    finally:
        conn.close()

    pool: List[Dict[str, Any]] = []
    if tur_list is None:
        for items in static_meta["visual_by_tur"].values():
            pool.extend(items)
        pool.extend(sfx_by_id.values())
    else:
        for t in tur_list:
            if t == "sfx":
                pool.extend(sfx_by_id.values())
            else:
                pool.extend(static_meta["visual_by_tur"].get(t, []))

    items = _rank_pool(
        pool,
        ctx,
        bm25_by_id=bm25_by_id,
        limit=safe_limit,
        allow_melodic=allow_melodic,
        require_hanefi=require_hanefi,
        enforce_water_guard=water_guard,
        excl_fams=excl_fams,
        excl_ids=excl_ids,
        kalite_sinifi=kalite_sinifi,
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "ok": True,
        "query": query,
        "norm_query": ctx["norm_query"],
        "elapsed_ms": elapsed_ms,
        "allow_melodic": allow_melodic,
        "water_context": ctx["water_context"],
        "inferred_tags": sorted(ctx["inferred_tags"].keys()),
        "surah_no": ctx["surah_no"],
        "ayah_no": ctx["ayah_no"],
        "total_returned": len(items),
        "items": items,
    }


def resolve_production_kit(
    query: str,
    *,
    limit_per_type: int = 5,
    allow_melodic: bool = False,
    excluded_renderer_families: Optional[Iterable[str]] = None,
    excluded_sfx_ids: Optional[Iterable[str]] = None,
    require_quote_mode: Optional[bool] = None,
    include_verse_details: bool = True,
    db_path: str = DEFAULT_KATALOG_DB_PATH,
) -> Dict[str, Any]:
    """
    Tek sorgudan (ör. "Nur Suresi 34. ayet" veya "571 Mekke şafağı"):
      - Arkaplan dünyası (+ alternatif farklı aileler)
      - Merkez / alt-bant tipografi motoru
      - Sinematik geçiş, parçacık, kamera, anlatım üslubu
      - 3 katmanlı melodisiz CC0 SFX paketi (`zemin`, `gecis`, `vurgu`) + fader dB + disk yolu
      - 8 kural uyumu & `#0069 10kalp` kilit raporu
    döndürür.
    """
    t0 = time.perf_counter()
    try:
        limit_per_type = max(1, min(50, int(limit_per_type)))
    except (TypeError, ValueError):
        limit_per_type = 5
    static_meta = _get_static_catalog(db_path)
    ctx = _resolve_query_context(query, static_meta, include_verse_details=include_verse_details)
    if require_quote_mode is not None:
        ctx["is_sacred_quote"] = bool(require_quote_mode)

    excl_fams = {str(x) for x in (excluded_renderer_families or ()) if x}
    excl_sfx = {str(x) for x in (excluded_sfx_ids or ()) if x}

    # Olası birliktelik SFX komşularını da tek SQL sorgusuyla çek
    rel_map = static_meta["rel_map"]
    extra_rel_sfx: Set[str] = set()
    for bg_id in ctx["priority_bgs"]:
        extra_rel_sfx.update(rel_map.get(bg_id, {}).keys())

    t_cat0 = time.perf_counter()
    conn = _connect_ro(db_path)
    try:
        bm25_by_id, sfx_by_id = _fetch_bm25_and_sfx_rows(
            conn,
            ctx,
            static_meta,
            need_sfx=True,
            tur_list=None,
            allow_melodic=allow_melodic,
            require_hanefi=True,
            extra_sfx_ids=extra_rel_sfx,
            fts_limit=240,
        )
    finally:
        conn.close()

    visual_by_tur = static_meta["visual_by_tur"]
    bg_hits = _rank_pool(
        visual_by_tur.get("bg", []),
        ctx,
        bm25_by_id=bm25_by_id,
        limit=max(6, limit_per_type * 3),
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=excl_fams,
        excl_ids=set(),
    )
    selected_bg = bg_hits[0] if bg_hits else None

    bg_alternatives: List[Dict[str, Any]] = []
    used_fams: Set[str] = {selected_bg["renderer_ailesi"]} if selected_bg else set()
    for alt in bg_hits[1:]:
        fam = alt["renderer_ailesi"]
        if fam not in used_fams:
            used_fams.add(fam)
            bg_alternatives.append(alt)
        if len(bg_alternatives) >= max(2, limit_per_type - 1):
            break

    cooccur_weights: Dict[str, float] = {}
    if selected_bg:
        for tgt_id, w in rel_map.get(selected_bg["id"], {}).items():
            cooccur_weights[tgt_id] = float(w) * 3.0

    text_hits = _rank_pool(
        visual_by_tur.get("text", []),
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=set(),
    )
    selected_text = text_hits[0] if text_hits else None

    anim_hits = _rank_pool(
        visual_by_tur.get("anim", []),
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=set(),
    )
    is_flagship_bg = bool(
        selected_bg and selected_bg["kalite_sinifi"] in ("flagship_faz2", "elmalili_6katman")
    )
    is_center_text = bool(selected_text and selected_text["alt_tur"] == "center")
    if is_flagship_bg or is_center_text:
        selected_anim = None
        anim_suppressed_reason = (
            "NO_FLOATING_ICON_ON_CINEMA_WORLD: Tam-sahne flagship dünya "
            "veya merkez kutsal kart üzerinde havada asılı anim_* ikonu kapatıldı."
        )
    else:
        selected_anim = anim_hits[0] if anim_hits else None
        anim_suppressed_reason = ""

    transition_hits = _rank_pool(
        visual_by_tur.get("transition", []),
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=set(),
    )
    particle_hits = _rank_pool(
        visual_by_tur.get("particle", []),
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=set(),
    )
    camera_hits = _rank_pool(
        visual_by_tur.get("camera", []),
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=set(),
    )
    style_hits = _rank_pool(
        visual_by_tur.get("style", []),
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=set(),
    )

    sfx_pool = list(sfx_by_id.values())
    taken_sfx: Set[str] = set(excl_sfx)
    zemin_hits = _rank_pool(
        sfx_pool,
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=taken_sfx,
        sfx_role="zemin",
        cooccur_weights=cooccur_weights,
    )
    if not zemin_hits and taken_sfx:
        zemin_hits = _rank_pool(
            sfx_pool,
            ctx,
            bm25_by_id=bm25_by_id,
            limit=limit_per_type,
            allow_melodic=allow_melodic,
            require_hanefi=True,
            enforce_water_guard=True,
            excl_fams=set(),
            excl_ids=set(),
            sfx_role="zemin",
            cooccur_weights=cooccur_weights,
        )
    sfx_zemin = zemin_hits[0] if zemin_hits else None
    if sfx_zemin:
        taken_sfx.add(sfx_zemin["id"])
        for partner_id in (sfx_zemin.get("sfx_detay") or {}).get("birlikte_kullan", []):
            cooccur_weights[partner_id] = max(cooccur_weights.get(partner_id, 0.0), 3.5)

    gecis_hits = _rank_pool(
        sfx_pool,
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=taken_sfx,
        sfx_role="gecis",
        cooccur_weights=cooccur_weights,
    )
    sfx_gecis = gecis_hits[0] if gecis_hits else None
    if sfx_gecis:
        taken_sfx.add(sfx_gecis["id"])

    vurgu_hits = _rank_pool(
        sfx_pool,
        ctx,
        bm25_by_id=bm25_by_id,
        limit=limit_per_type,
        allow_melodic=allow_melodic,
        require_hanefi=True,
        enforce_water_guard=True,
        excl_fams=set(),
        excl_ids=taken_sfx,
        sfx_role="vurgu",
        cooccur_weights=cooccur_weights,
    )
    sfx_vurgu = vurgu_hits[0] if vurgu_hits else None

    catalog_ms = round((time.perf_counter() - t_cat0) * 1000.0, 2)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "ok": True,
        "query": query,
        "norm_query": ctx["norm_query"],
        "catalog_query_ms": catalog_ms,
        "elapsed_ms": elapsed_ms,
        "surah_no": ctx["surah_no"],
        "ayah_no": ctx["ayah_no"],
        "verse_info": ctx["verse_info"],
        "bridge_matches": ctx["bridge_matches"],
        "inferred_tags": sorted(ctx["inferred_tags"].keys()),
        "water_context": ctx["water_context"],
        "allow_melodic": allow_melodic,
        "voice_lock": dict(VOICE_LOCK_INFO),
        "rules_applied": [r["kod"] for r in static_meta["rules"]],
        "recipe": {
            "bg": selected_bg,
            "bg_alternatives": bg_alternatives,
            "anim": selected_anim,
            "anim_suppressed_reason": anim_suppressed_reason,
            "text": selected_text,
            "transition": transition_hits[0] if transition_hits else None,
            "particle": particle_hits[0] if particle_hits else None,
            "camera": camera_hits[0] if camera_hits else None,
            "style": style_hits[0] if style_hits else None,
            "sfx": {
                "zemin": sfx_zemin,
                "gecis": sfx_gecis,
                "vurgu": sfx_vurgu,
            },
            "audio_mix_defaults": dict(DEFAULT_AUDIO_MIX_DEFAULTS),
        },
        "candidates": {
            "bg": [selected_bg, *bg_alternatives] if selected_bg else [],
            "text": text_hits,
            "transition": transition_hits,
            "particle": particle_hits,
            "camera": camera_hits,
            "style": style_hits,
            "anim": anim_hits,
            "sfx_zemin": zemin_hits,
            "sfx_gecis": gecis_hits,
            "sfx_vurgu": vurgu_hits,
        },
    }


def resolve_storyboard_recipes(
    scenes: Sequence[str],
    *,
    topic: str = "",
    allow_melodic: bool = False,
    include_verse_details: bool = False,
    db_path: str = DEFAULT_KATALOG_DB_PATH,
) -> List[Dict[str, Any]]:
    """
    Ardışık sahne listesi için `NO_DUPLICATE_RENDERER_FAMILY` kuralını koruyarak
    (aynı renderer ailesini tekrarlamadan) çoklu sahne üretim reçetesi üretir.
    """
    used_families: Set[str] = set()
    prev_zemin: Set[str] = set()
    recipes: List[Dict[str, Any]] = []
    for raw_scene in scenes:
        q = f"{topic} {raw_scene}".strip() if topic else str(raw_scene)
        kit = resolve_production_kit(
            q,
            limit_per_type=4,
            allow_melodic=allow_melodic,
            excluded_renderer_families=used_families,
            excluded_sfx_ids=prev_zemin,
            include_verse_details=include_verse_details,
            db_path=db_path,
        )
        bg = kit["recipe"].get("bg")
        if bg and bg.get("renderer_ailesi"):
            used_families.add(bg["renderer_ailesi"])
        zemin = (kit["recipe"].get("sfx") or {}).get("zemin")
        prev_zemin = {zemin["id"]} if zemin else set()
        recipes.append(kit)
    return recipes


FORBIDDEN_FIGURATIVE_RE = re.compile(
    r"\b(?:humanoid|cartoon[_\s-]?eyes?|vinyl[_\s-]?clay|winged[_\s-]?angel|"
    r"stick[_\s-]?figure|stickman|face[_\s-]?mesh|selfie|portrait[_\s-]?face|bipedal)\b",
    re.IGNORECASE,
)


def contains_forbidden_figurative_terms(text: Optional[str]) -> Optional[str]:
    """Metinde yasaklı figüratif/canlı görsel betimlemesi varsa eşleşen terimi döndürür."""
    if not text:
        return None
    m = FORBIDDEN_FIGURATIVE_RE.search(str(text))
    return m.group(0) if m else None


def audit_plan_hanefi_and_non_melodic_compliance(
    specs: Sequence[Dict[str, Any]],
    *,
    db_path: str = DEFAULT_KATALOG_DB_PATH,
) -> Dict[str, Any]:
    """
    K-58: Sahne reçeteleri/planı için %100 Hanefî Fıkhı figürsüzlük ve varsayılan
    melodisiz SFX (`ses_tipi IN {'gurultu', 'tonal'}`) kilidini DB + metin üzerinden denetler.
    """
    visual_by_id: Dict[str, Dict[str, Any]] = {}
    sfx_safety_by_id: Dict[str, Tuple[int, int, str]] = {}
    if os.path.isfile(db_path):
        static_meta = _get_static_catalog(db_path)
        visual_by_id = static_meta.get("visual_by_id") or {}
        sfx_safety_by_id = static_meta.get("sfx_safety_by_id") or {}

    hanefi_ok = True
    non_melodic_ok = True
    violations: List[str] = []
    checked_assets = 0

    for idx, sp in enumerate(specs or []):
        if not isinstance(sp, dict):
            continue
        if bool(sp.get("useCharacter")) or str(sp.get("characterImageUrl") or "").strip():
            hanefi_ok = False
            violations.append(f"scene[{idx}]:figurative_character_enabled")
        km = sp.get("katalogMatchInfo") or {}
        bg_id = str(km.get("selectedBgId") or sp.get("backgroundId") or sp.get("bgTheme") or "")
        anim_id = str(sp.get("visualAnim") or sp.get("animationId") or sp.get("animId") or "")

        for vid in (bg_id, anim_id):
            if not vid:
                continue
            checked_assets += 1
            rec = visual_by_id.get(vid)
            if rec:
                if int(rec.get("hanefi_figursiz", 1)) != 1:
                    hanefi_ok = False
                    violations.append(f"scene[{idx}]:non_hanefi_asset:{vid}")
                bad = contains_forbidden_figurative_terms(
                    f"{vid} {rec.get('ad', '')} {rec.get('aciklama', '')}"
                )
                if bad:
                    hanefi_ok = False
                    violations.append(f"scene[{idx}]:figurative_term_in_asset:{vid}:{bad}")

        for vis_field in ("visualPrompt", "prompt", "sceneVisualNote"):
            val = sp.get(vis_field)
            bad = contains_forbidden_figurative_terms(str(val)) if val else None
            if bad:
                hanefi_ok = False
                violations.append(f"scene[{idx}]:figurative_prompt:{vis_field}:{bad}")

        sfx_d = sp.get("katalogSfxLayers") or {}
        for rk in ("zemin", "gecis", "vurgu"):
            it = sfx_d.get(rk)
            if not isinstance(it, dict) or not it.get("id"):
                continue
            checked_assets += 1
            sid = str(it["id"])
            ses_tipi = str(it.get("ses_tipi") or "").lower()
            mel_val = it.get("melodisiz_uygun")
            mel_int: Optional[int] = None
            if mel_val is not None:
                try:
                    mel_int = int(mel_val)
                except (TypeError, ValueError):
                    mel_int = -1
            safety = sfx_safety_by_id.get(sid)
            if ses_tipi == "melodik" or (mel_int is not None and mel_int != 1):
                non_melodic_ok = False
                violations.append(f"scene[{idx}]:melodic_sfx:{rk}:{sid}")
            elif safety is not None and (safety[1] != 1 or safety[2].lower() == "melodik"):
                non_melodic_ok = False
                violations.append(f"scene[{idx}]:db_melodic_sfx:{rk}:{sid}")
            elif safety is not None and safety[0] != 1:
                hanefi_ok = False
                violations.append(f"scene[{idx}]:non_hanefi_sfx:{rk}:{sid}")

    return {
        "hanefiCompliant": hanefi_ok,
        "nonMelodicLocked": non_melodic_ok,
        "violations": violations,
        "checkedAssets": checked_assets,
    }
