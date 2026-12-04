"""
Rehberim Kur'an — Tam Hâkimiyet Kur'ân Külliyat & İlmi Doğrulama Motoru (`quran_miracle_db.py`)
==============================================================================================
114 sûre, 6.236 âyet, 77.429 kelime, 4.833 lem, 1.643 kök ve 335.287 basit harf üzerinde
milisaniye hızında, %100 kanıtlanabilir, halüsinasyonsuz veri-madenciliği sağlar.

Öncelik sırası:
  1. Yerel salt-okunur külliyat aynası: `cache/quran_corpus_master.db` (< 5 ms)
  2. Canlı Turso Kur'ân HTTP v2 pipeline (`data/turso_quran_secret.json`)
  3. Çevrimdışı / birim test deterministik çekirdeği (`NEXUS_BLOCK_TTS_NETWORK=1`)
"""

from __future__ import annotations

import os
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from core.quran_matrix_miner import (
    SURAH_AYAH_COUNTS,
    TOTAL_QURAN_VERSES,
    _network_disabled,
    _query_quran_turso,
    verse_to_mushaf_index,
)

BASE_DIR = Path(__file__).resolve().parents[1]
LOCAL_CORPUS_DB_PATH = BASE_DIR / "cache" / "quran_corpus_master.db"

# Diyanet / İslâmî Türkçe imlâya %100 uygun 114 sûre adı (1..114)
CANONICAL_SURAH_NAMES_TR: Tuple[str, ...] = (
    "Fâtiha", "Bakara", "Âl-i İmrân", "Nisâ", "Mâide", "En'âm", "A'râf", "Enfâl",
    "Tevbe", "Yûnus", "Hûd", "Yûsuf", "Ra'd", "İbrâhîm", "Hicr", "Nahl",
    "İsrâ", "Kehf", "Meryem", "Tâhâ", "Enbiyâ", "Hac", "Mü'minûn", "Nûr",
    "Furkân", "Şuarâ", "Neml", "Kasas", "Ankebût", "Rûm", "Lokmân", "Secde",
    "Ahzâb", "Sebe'", "Fâtır", "Yâsîn", "Sâffât", "Sâd", "Zümer", "Mü'min",
    "Fussilet", "Şûrâ", "Zuhruf", "Duhân", "Câsiye", "Ahkâf", "Muhammed", "Fetih",
    "Hucurât", "Kâf", "Zâriyât", "Tûr", "Necm", "Kamer", "Rahmân", "Vâkıa",
    "Hadîd", "Mücâdele", "Haşr", "Mümtehine", "Saf", "Cum'a", "Münâfikûn", "Tegâbün",
    "Talâk", "Tahrîm", "Mülk", "Kalem", "Hâkka", "Meâric", "Nûh", "Cin",
    "Müzzemmil", "Müddessir", "Kıyâme", "İnsân", "Mürselât", "Nebe'", "Nâziât", "Abese",
    "Tekvîr", "İnfitâr", "Mutaffifîn", "İnşikâk", "Burûc", "Târık", "A'lâ", "Gâşiye",
    "Fecr", "Beled", "Şems", "Leyl", "Duhâ", "İnşirâh", "Tîn", "Alak",
    "Kadir", "Beyyine", "Zilzâl", "Âdiyât", "Kâria", "Tekâsür", "Asr", "Hümeze",
    "Fîl", "Kureyş", "Mâûn", "Kevser", "Kâfirûn", "Nasr", "Tebbet", "İhlâs",
    "Felak", "Nâs",
)

assert len(CANONICAL_SURAH_NAMES_TR) == 114
assert len(SURAH_AYAH_COUNTS) == 114


def get_canonical_surah_name(surah_id: int) -> str:
    s = int(surah_id)
    if 1 <= s <= 114:
        return CANONICAL_SURAH_NAMES_TR[s - 1]
    raise ValueError(f"Geçersiz sûre numarası: {surah_id}")


def get_all_surah_spans() -> List[Dict[str, Any]]:
    """
    114 sûrenin kesin Mushaf nokta aralıklarını (`startIndex`..`endIndex`, 0..6235) döndürür.
    Örn: Fâtiha = 0..6 (7 âyet), Bakara = 7..292 (286 âyet), Nâs = 6230..6235 (6 âyet).
    """
    spans: List[Dict[str, Any]] = []
    cursor = 0
    for idx, cnt in enumerate(SURAH_AYAH_COUNTS, start=1):
        spans.append(
            {
                "surahId": idx,
                "surahName": CANONICAL_SURAH_NAMES_TR[idx - 1],
                "ayahCount": cnt,
                "startIndex": cursor,
                "endIndex": cursor + cnt - 1,
            }
        )
        cursor += cnt
    return spans


def _resolve_local_db_path(db_path: Optional[Path] = None) -> Path:
    env_path = os.environ.get("NEXUS_QURAN_CORPUS_DB", "").strip()
    if db_path is not None:
        return Path(db_path)
    if env_path:
        return Path(env_path)
    return LOCAL_CORPUS_DB_PATH


def has_local_corpus(db_path: Optional[Path] = None) -> bool:
    p = _resolve_local_db_path(db_path)
    return p.is_file() and p.stat().st_size > 100_000


def _query_local_sqlite(
    sql: str,
    params: Sequence[Any] = (),
    db_path: Optional[Path] = None,
) -> Optional[List[Tuple[Any, ...]]]:
    p = _resolve_local_db_path(db_path)
    if not p.is_file():
        return None
    conn = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        return conn.execute(sql, tuple(params)).fetchall()
    finally:
        conn.close()


def get_corpus_summary(db_path: Optional[Path] = None) -> Dict[str, Any]:
    """Yerel külliyat (veya canlı Turso) özet istatistiklerini döndürür."""
    rows = _query_local_sqlite("SELECT key, value FROM corpus_meta", db_path=db_path)
    if rows:
        meta = {str(k): v for k, v in rows}
        return {
            "source": "local_sqlite_master",
            "surahs": int(meta.get("surahs", 114)),
            "ayahs": int(meta.get("ayahs", 6236)),
            "words": int(meta.get("words", 77429)),
            "lemmas": int(meta.get("lemmas", 4833)),
            "roots": int(meta.get("roots", 1643)),
            "total_letters_simple_clean": int(meta.get("total_letters_simple_clean", 335287)),
            "asbab_al_nuzul": int(meta.get("asbab_al_nuzul", 430)),
            "db_path": str(_resolve_local_db_path(db_path)),
        }
    return {
        "source": "builtin_constants",
        "surahs": 114,
        "ayahs": TOTAL_QURAN_VERSES,
        "words": 77429,
        "lemmas": 4833,
        "roots": 1643,
        "total_letters_simple_clean": 335287,
    }


def _rows_to_occurrences(rows: Sequence[Sequence[Any]]) -> List[Dict[str, Any]]:
    """
    SQL satırlarını (`surah_id, ayah_id, word_id, quran_diyanet, text_turkish, root_arabic, lemma`)
    Kur'ân Nokta Pusulası'nın eksiksiz `QuranWordOccurrence` sözleşmesine çevirir.
    Aynı âyette 2+ kez geçen kelimeleri `sameAyahIndex / sameAyahTotal` ile dürüstçe işaretler!
    """
    parsed: List[Dict[str, Any]] = []
    ayah_totals: Counter[Tuple[int, int]] = Counter()

    for r in rows:
        s_id = int(r[0])
        a_id = int(r[1])
        w_id = int(r[2]) if len(r) > 2 and r[2] is not None else 0
        ar_word = str(r[3] or "").strip() if len(r) > 3 else ""
        tr_word = str(r[4] or "").strip() if len(r) > 4 else ""
        root_ar = str(r[5] or "").strip() if len(r) > 5 else ""
        lemma_ar = str(r[6] or "").strip() if len(r) > 6 else ""
        m_idx = verse_to_mushaf_index(s_id, a_id)
        ayah_totals[(s_id, a_id)] += 1
        parsed.append(
            {
                "mushafIndex": m_idx,
                "surahId": s_id,
                "surahName": get_canonical_surah_name(s_id),
                "ayahId": a_id,
                "wordId": w_id,
                "arabicWord": ar_word,
                "turkishWord": tr_word,
                "rootArabic": root_ar,
                "lemma": lemma_ar,
            }
        )

    parsed.sort(key=lambda item: (item["mushafIndex"], item["wordId"]))

    seen_in_ayah: Counter[Tuple[int, int]] = Counter()
    for seq_no, item in enumerate(parsed, start=1):
        key = (item["surahId"], item["ayahId"])
        seen_in_ayah[key] += 1
        item["seq"] = seq_no
        item["sameAyahIndex"] = seen_in_ayah[key]
        item["sameAyahTotal"] = ayah_totals[key]

    return parsed


def query_word_occurrences(
    where_sql: str,
    *,
    db_path: Optional[Path] = None,
    allow_remote_turso: bool = True,
) -> Tuple[List[Dict[str, Any]], str]:
    """
    Kelime geçişlerini önce yerel `quran_corpus_master.db`, yoksa canlı Turso üzerinden çeker.
    Dönen her kayıt tam `seq`, `mushafIndex (0..6235)`, `surahId`, `surahName`, `ayahId`,
    `wordId`, `arabicWord`, `turkishWord`, `sameAyahIndex`, `sameAyahTotal` taşır.
    """
    sql = (
        "SELECT surah_id, ayah_id, word_id, quran_diyanet, text_turkish, root_arabic, lemma "
        f"FROM words WHERE {where_sql} "
        "ORDER BY surah_id, ayah_id, word_id"
    )
    local_rows = _query_local_sqlite(sql, db_path=db_path)
    if local_rows is not None:
        return _rows_to_occurrences(local_rows), "local_sqlite_master"

    if allow_remote_turso and not _network_disabled():
        remote_rows = _query_quran_turso(sql, timeout=25.0)
        if remote_rows:
            return _rows_to_occurrences(remote_rows), "turso_live_morphology"

    return [], "unavailable"


def query_letter_frequencies(
    surah_id: Optional[int] = None,
    *,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Kur'ân'ın tamamında veya belirli bir sûrede (`surah_id`) basit temiz Arapça harf
    frekanslarını (`335.287` harf üzerinden) kesin olarak hesaplar.
    """
    where = f"WHERE surah_id = {int(surah_id)}" if surah_id is not None else ""
    sql = f"SELECT quran_simple_clean FROM words {where}"
    rows = _query_local_sqlite(sql, db_path=db_path)
    source = "local_sqlite_master"
    if rows is None:
        if not _network_disabled():
            rows = _query_quran_turso(sql, timeout=30.0)
            source = "turso_live_morphology"
        else:
            return {"source": "unavailable", "totalLetters": 0, "frequencies": {}}

    counter: Counter[str] = Counter()
    for r in (rows or []):
        text = str(r[0] or "")
        for ch in text:
            if "\u0621" <= ch <= "\u064A":
                counter[ch] += 1
    return {
        "source": source,
        "surahId": surah_id,
        "totalLetters": sum(counter.values()),
        "uniqueLetters": len(counter),
        "frequencies": dict(counter.most_common()),
    }


def query_primary_meal(
    surah_id: int,
    ayah_id: int,
    *,
    db_path: Optional[Path] = None,
) -> Optional[Dict[str, str]]:
    """Yerel külliyattan `tr-vakfi` (Diyanet Vakfı Meâli) ve Mushaf Arapçasını milisaniyede döndürür."""
    a_rows = _query_local_sqlite(
        "SELECT quran_diyanet, quran_uthmani FROM ayahs WHERE surah_id = ? AND ayah_id = ?",
        (int(surah_id), int(ayah_id)),
        db_path=db_path,
    )
    t_rows = _query_local_sqlite(
        "SELECT text FROM translations WHERE edition_id = 'tr-vakfi' AND surah_id = ? AND ayah_id = ?",
        (int(surah_id), int(ayah_id)),
        db_path=db_path,
    )
    if not a_rows and not t_rows:
        return None
    return {
        "arabicText": str(a_rows[0][0] or a_rows[0][1] or "").strip() if a_rows else "",
        "turkishText": str(t_rows[0][0] or "").strip() if t_rows else "",
        "mealSource": "Diyanet Vakfı Meâli",
    }


def verify_miracle_claim(
    claim_id: str,
    occurrences: Sequence[Dict[str, Any]],
    expected_count: int,
    *,
    methodology: str = "",
    strict: bool = True,
) -> Dict[str, Any]:
    """
    İlmi Doğrulama Kalkanı (Scientific Integrity Guard):
    Veritabanından çıkan gerçek sayım beklenen iddiayla birebir tutmazsa
    (`strict=True`) üretimi durdurur; doğrulanırsa kanıt sertifikası üretir.
    """
    actual_count = len(occurrences)
    distinct_surahs = sorted({int(o["surahId"]) for o in occurrences})
    distinct_ayahs = {(int(o["surahId"]), int(o["ayahId"])) for o in occurrences}
    passed = actual_count == int(expected_count)

    report = {
        "claimId": claim_id,
        "verified": passed,
        "expectedCount": int(expected_count),
        "actualCount": actual_count,
        "distinctSurahCount": len(distinct_surahs),
        "distinctAyahCount": len(distinct_ayahs),
        "firstRef": (
            f"{occurrences[0]['surahName']} {occurrences[0]['surahId']}:{occurrences[0]['ayahId']}"
            if occurrences
            else ""
        ),
        "lastRef": (
            f"{occurrences[-1]['surahName']} {occurrences[-1]['surahId']}:{occurrences[-1]['ayahId']}"
            if occurrences
            else ""
        ),
        "methodology": methodology,
    }
    if strict and not passed:
        raise ValueError(
            f"İLMİ DOĞRULAMA HATASI [{claim_id}]: Beklenen={expected_count}, "
            f"Veritabanı={actual_count} ({methodology})"
        )
    return report


# =============================================================================
# DOĞRULANMIŞ KLASİK KUR'ÂN SİMETRİ SORGULARI (PILOT #1 VE SONRASI)
# =============================================================================
VERIFIED_WORD_QUERIES: Dict[str, Dict[str, Any]] = {
    "dunya": {
        "where": "lemma = 'دُّنْيَا'",
        "expected": 115,
        "methodology": "Hafs/Diyanet words.lemma = 'دُّنْيَا' (40 sûre, 111 âyet, 115 geçiş)",
    },
    "akhira": {
        "where": "lem_id = 42 AND (quran_simple_clean LIKE '%اخرة%' OR quran_simple_clean LIKE '%آخرة%')",
        "expected": 115,
        "methodology": "Hafs/Diyanet words.lem_id = 42 + âhiret kökü (43 sûre, 113 âyet, 115 geçiş)",
    },
    "qul": {
        "where": "lem_id = 61 AND grammar_details LIKE '%IMPV%' AND grammar_details LIKE '%2MS%'",
        "expected": 332,
        "methodology": "words.lem_id = 61 emir 2. tekil şahıs (قُلْ — 332 geçiş)",
    },
    "qalu": {
        "where": "lem_id = 61 AND grammar_details LIKE '%PERF%' AND grammar_details LIKE '%3MP%'",
        "expected": 332,
        "methodology": "words.lem_id = 61 mâzî 3. çoğul şahıs (قَالُوا — 332 geçiş)",
    },
    "isa": {
        "where": "lem_id = 474",
        "expected": 25,
        "methodology": "words.lem_id = 474 (عِيسَى — 25 geçiş)",
    },
    "adam": {
        "where": "lem_id = 214",
        "expected": 25,
        "methodology": "words.lem_id = 214 (آدَم — 25 geçiş)",
    },
    "shahr_singular": {
        "where": (
            "lem_id = 749 "
            "AND quran_simple_clean NOT LIKE '%أشهر%' "
            "AND quran_simple_clean NOT LIKE '%الأشهر%' "
            "AND quran_simple_clean NOT LIKE '%الشهور%' "
            "AND quran_simple_clean NOT LIKE '%شهرين%'"
        ),
        "expected": 12,
        "methodology": "words.lem_id = 749 tekil 'şehr' (çoğul ve ikil hariç — tam 12 geçiş)",
    },
}


def fetch_verified_miracle_word(
    key: str,
    *,
    db_path: Optional[Path] = None,
    allow_remote_turso: bool = True,
    strict: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any], str]:
    """Önceden kanıtlanmış mucize sorgusunu çalıştırır ve İlmi Doğrulama Kalkanından geçirir."""
    if key not in VERIFIED_WORD_QUERIES:
        raise KeyError(f"Tanımsız mucize anahtarı: {key}")
    spec = VERIFIED_WORD_QUERIES[key]
    occs, source = query_word_occurrences(
        spec["where"],
        db_path=db_path,
        allow_remote_turso=allow_remote_turso,
    )
    if not occs:
        return [], {"claimId": key, "verified": False, "actualCount": 0, "expectedCount": spec["expected"]}, source
    cert = verify_miracle_claim(
        key,
        occs,
        spec["expected"],
        methodology=spec["methodology"],
        strict=strict,
    )
    return occs, cert, source
