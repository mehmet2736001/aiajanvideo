"""
Rehberim Kur'an — Canlı Turso Kur'ân Külliyatını Yerel Salt-Okunur SQLite Aynasına Senkronlar
==============================================================================================
Hedef dosya: `cache/quran_corpus_master.db` (Anayasa Kilidi gereği tüm önbellek `cache/` içindedir).

Kapsam:
  - surahs (114 sûre, nüzûl sırası, Mekkî/Medenî, sayfa aralığı)
  - ayahs (6.236 âyet, cüz/sayfa/hizb/secde + Diyanet/Osmânî/SimpleClean hatları)
  - words (77.429 kelime, kök, lem, gramer/irab, kelime-kelime Türkçe anlam, 335.287 basit harf)
  - lemmas (4.833 sözlük maddesi)
  - roots (1.643 Arapça kök)
  - translations (Türkçe meâller: birincil `tr-vakfi` Diyanet Vakfı + `tr-diyanet-yeni` + `tr-elmalili`)
  - asbab_al_nuzul (430 sebeb-i nüzûl kaydı)
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, List, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.quran_matrix_miner import _query_quran_turso  # noqa: E402

DEFAULT_DB_PATH = ROOT / "cache" / "quran_corpus_master.db"


def _fetch_paginated(
    table: str,
    columns: Sequence[str],
    order_by: str,
    where_sql: str = "",
    batch_size: int = 8000,
) -> List[List[Any]]:
    cols_sql = ", ".join(columns)
    where_clause = f" WHERE {where_sql}" if where_sql else ""
    all_rows: List[List[Any]] = []
    offset = 0
    while True:
        sql = (
            f"SELECT {cols_sql} FROM {table}{where_clause} "
            f"ORDER BY {order_by} LIMIT {batch_size} OFFSET {offset}"
        )
        batch = _query_quran_turso(sql, timeout=45.0)
        if batch is None:
            raise RuntimeError(f"Turso sorgusu başarısız oldu: {table} (offset={offset})")
        if not batch:
            break
        all_rows.extend(batch)
        if len(batch) < batch_size:
            break
        offset += batch_size
    return all_rows


def _to_int_or_none(val: Any) -> Any:
    if val is None or val == "":
        return None
    try:
        return int(val)
    except Exception:
        return val


def build_local_quran_corpus(db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any]:
    t0 = time.time()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = db_path.with_suffix(".db.tmp")
    if tmp_path.exists():
        tmp_path.unlink()

    print("[1/7] surahs (114) çekiliyor...")
    surah_cols = [
        "surah_id", "inis_sirasi", "sure_name", "name_arabic", "name_latin",
        "ayah_count", "location", "sajda", "bismillah_pre", "page_start", "page_end",
    ]
    surahs = _fetch_paginated("surahs", surah_cols, "surah_id", batch_size=200)

    print("[2/7] ayahs (6.236) çekiliyor...")
    ayah_cols = [
        "ayet_id", "verse_key", "surah_id", "ayah_id", "page_no", "juz_no",
        "hizb_no", "rub_no", "ruku_no", "sajdah_number", "sajdah_type",
        "quran_diyanet", "quran_uthmani", "quran_simple_clean", "quran_imlaei_simple",
    ]
    ayahs = _fetch_paginated("ayahs", ayah_cols, "surah_id, ayah_id", batch_size=3500)

    print("[3/7] words (77.429) çekiliyor...")
    word_cols = [
        "kelime_id", "ayet_id", "surah_id", "ayah_id", "word_id", "page_no", "juz_no",
        "satir_no", "pos", "pos_tr", "pos_ar", "irab_case", "grammar_details",
        "root_id", "root_arabic", "lem_id", "lemma", "verb_form",
        "quran_diyanet", "quran_uthmani", "quran_simple_clean", "text_turkish", "text_latin",
    ]
    words = _fetch_paginated("words", word_cols, "kelime_id", batch_size=10000)

    print("[4/7] lemmas (4.833) çekiliyor...")
    lemma_cols = ["lem_id", "lemma_ar", "lemma_buckwalter"]
    lemmas = _fetch_paginated("lemmas", lemma_cols, "lem_id", batch_size=5000)

    print("[5/7] roots (1.643) çekiliyor...")
    root_cols = ["root_id", "root_arabic", "root_arabic_styled", "root_english"]
    roots = _fetch_paginated("roots", root_cols, "root_id", batch_size=3000)

    print("[6/7] Türkçe meâller (tr-vakfi, tr-diyanet-yeni, tr-elmalili) çekiliyor...")
    tr_cols = ["id", "ayet_id", "verse_key", "surah_id", "ayah_id", "edition_id", "text"]
    translations = _fetch_paginated(
        "translations",
        tr_cols,
        "id",
        where_sql="edition_id IN ('tr-vakfi', 'tr-diyanet-yeni', 'tr-elmalili')",
        batch_size=8000,
    )

    print("[7/7] asbab_al_nuzul (430) çekiliyor...")
    nuzul_cols = ["id", "ayet_id", "verse_key", "surah_id", "ayah_id", "source", "context_text"]
    nuzul = _fetch_paginated("asbab_al_nuzul", nuzul_cols, "id", batch_size=1000)

    conn = sqlite3.connect(str(tmp_path))
    try:
        cur = conn.cursor()
        cur.executescript(
            """
            PRAGMA journal_mode = OFF;
            PRAGMA synchronous = OFF;

            CREATE TABLE surahs (
                surah_id INTEGER PRIMARY KEY,
                inis_sirasi INTEGER,
                sure_name TEXT,
                name_arabic TEXT,
                name_latin TEXT,
                ayah_count INTEGER,
                location INTEGER,
                sajda INTEGER,
                bismillah_pre INTEGER,
                page_start INTEGER,
                page_end INTEGER
            );

            CREATE TABLE ayahs (
                ayet_id TEXT PRIMARY KEY,
                verse_key TEXT,
                surah_id INTEGER NOT NULL,
                ayah_id INTEGER NOT NULL,
                page_no INTEGER,
                juz_no INTEGER,
                hizb_no INTEGER,
                rub_no INTEGER,
                ruku_no INTEGER,
                sajdah_number INTEGER,
                sajdah_type TEXT,
                quran_diyanet TEXT,
                quran_uthmani TEXT,
                quran_simple_clean TEXT,
                quran_imlaei_simple TEXT
            );

            CREATE TABLE words (
                kelime_id INTEGER PRIMARY KEY,
                ayet_id TEXT,
                surah_id INTEGER NOT NULL,
                ayah_id INTEGER NOT NULL,
                word_id INTEGER NOT NULL,
                page_no INTEGER,
                juz_no INTEGER,
                satir_no INTEGER,
                pos TEXT,
                pos_tr TEXT,
                pos_ar TEXT,
                irab_case TEXT,
                grammar_details TEXT,
                root_id INTEGER,
                root_arabic TEXT,
                lem_id INTEGER,
                lemma TEXT,
                verb_form TEXT,
                quran_diyanet TEXT,
                quran_uthmani TEXT,
                quran_simple_clean TEXT,
                text_turkish TEXT,
                text_latin TEXT
            );

            CREATE TABLE lemmas (
                lem_id INTEGER PRIMARY KEY,
                lemma_ar TEXT,
                lemma_buckwalter TEXT
            );

            CREATE TABLE roots (
                root_id INTEGER PRIMARY KEY,
                root_arabic TEXT,
                root_arabic_styled TEXT,
                root_english TEXT
            );

            CREATE TABLE translations (
                id INTEGER PRIMARY KEY,
                ayet_id TEXT,
                verse_key TEXT,
                surah_id INTEGER NOT NULL,
                ayah_id INTEGER NOT NULL,
                edition_id TEXT NOT NULL,
                text TEXT
            );

            CREATE TABLE asbab_al_nuzul (
                id INTEGER PRIMARY KEY,
                ayet_id TEXT,
                verse_key TEXT,
                surah_id INTEGER NOT NULL,
                ayah_id INTEGER NOT NULL,
                source TEXT,
                context_text TEXT
            );

            CREATE TABLE corpus_meta (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            """
        )

        cur.executemany(
            "INSERT INTO surahs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    _to_int_or_none(r[0]), _to_int_or_none(r[1]),
                    (r[2] or "").strip() if isinstance(r[2], str) else r[2],
                    r[3], r[4], _to_int_or_none(r[5]), _to_int_or_none(r[6]),
                    _to_int_or_none(r[7]), _to_int_or_none(r[8]),
                    _to_int_or_none(r[9]), _to_int_or_none(r[10]),
                )
                for r in surahs
            ],
        )

        cur.executemany(
            "INSERT INTO ayahs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    r[0], r[1], _to_int_or_none(r[2]), _to_int_or_none(r[3]),
                    _to_int_or_none(r[4]), _to_int_or_none(r[5]), _to_int_or_none(r[6]),
                    _to_int_or_none(r[7]), _to_int_or_none(r[8]), _to_int_or_none(r[9]),
                    r[10], r[11], r[12], r[13], r[14],
                )
                for r in ayahs
            ],
        )

        cur.executemany(
            "INSERT INTO words VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    _to_int_or_none(r[0]), r[1], _to_int_or_none(r[2]), _to_int_or_none(r[3]),
                    _to_int_or_none(r[4]), _to_int_or_none(r[5]), _to_int_or_none(r[6]),
                    _to_int_or_none(r[7]), r[8], r[9], r[10], r[11], r[12],
                    _to_int_or_none(r[13]), r[14], _to_int_or_none(r[15]), r[16], r[17],
                    r[18], r[19], r[20], r[21], r[22],
                )
                for r in words
            ],
        )

        cur.executemany(
            "INSERT INTO lemmas VALUES (?,?,?)",
            [(_to_int_or_none(r[0]), r[1], r[2]) for r in lemmas],
        )

        cur.executemany(
            "INSERT INTO roots VALUES (?,?,?,?)",
            [(_to_int_or_none(r[0]), r[1], r[2], r[3]) for r in roots],
        )

        cur.executemany(
            "INSERT INTO translations VALUES (?,?,?,?,?,?,?)",
            [
                (
                    _to_int_or_none(r[0]), r[1], r[2],
                    _to_int_or_none(r[3]), _to_int_or_none(r[4]), r[5], r[6],
                )
                for r in translations
            ],
        )

        cur.executemany(
            "INSERT INTO asbab_al_nuzul VALUES (?,?,?,?,?,?,?)",
            [
                (
                    _to_int_or_none(r[0]), r[1], r[2],
                    _to_int_or_none(r[3]), _to_int_or_none(r[4]), r[5], r[6],
                )
                for r in nuzul
            ],
        )

        cur.executescript(
            """
            CREATE INDEX idx_ayahs_sa ON ayahs(surah_id, ayah_id);
            CREATE INDEX idx_words_saw ON words(surah_id, ayah_id, word_id);
            CREATE INDEX idx_words_lem_id ON words(lem_id);
            CREATE INDEX idx_words_lemma ON words(lemma);
            CREATE INDEX idx_words_root_id ON words(root_id);
            CREATE INDEX idx_words_root_ar ON words(root_arabic);
            CREATE INDEX idx_words_clean ON words(quran_simple_clean);
            CREATE INDEX idx_tr_ed_sa ON translations(edition_id, surah_id, ayah_id);
            CREATE INDEX idx_nuzul_sa ON asbab_al_nuzul(surah_id, ayah_id);
            """
        )

        total_letters = cur.execute(
            "SELECT SUM(LENGTH(REPLACE(COALESCE(quran_simple_clean, ''), ' ', ''))) FROM words"
        ).fetchone()[0]

        summary = {
            "surahs": len(surahs),
            "ayahs": len(ayahs),
            "words": len(words),
            "lemmas": len(lemmas),
            "roots": len(roots),
            "translations": len(translations),
            "asbab_al_nuzul": len(nuzul),
            "total_letters_simple_clean": int(total_letters or 0),
            "synced_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        cur.executemany(
            "INSERT INTO corpus_meta VALUES (?, ?)",
            [(k, str(v)) for k, v in summary.items()],
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()

    if db_path.exists():
        db_path.unlink()
    for _attempt in range(5):
        try:
            os.replace(str(tmp_path), str(db_path))
            break
        except PermissionError:
            time.sleep(0.25)
    else:
        os.replace(str(tmp_path), str(db_path))

    summary["db_path"] = str(db_path)
    summary["size_mb"] = round(db_path.stat().st_size / (1024 * 1024), 2)
    summary["elapsed_sec"] = round(time.time() - t0, 2)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Turso Kur'ân külliyatını yerel SQLite önbelleğine senkronlar.")
    parser.add_argument("--out", default=str(DEFAULT_DB_PATH), help="Hedef SQLite dosya yolu")
    args = parser.parse_args()
    summary = build_local_quran_corpus(Path(args.out))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
