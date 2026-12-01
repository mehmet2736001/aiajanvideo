#!/usr/bin/env python3
"""
NEXUS Katalog Görev K-04 — SQLite + FTS5 Bütünlük ve Kural Denetleyicisi
========================================================================
`nexus_katalog.db` veritabanını canlı kaynak kod (visual/text/style kütüphaneleri),
1.953 CC0 ses dosyası, %100 Hanefî figürsüzlük ilkesi, melodisiz ses kilidi (#0069)
ve FTS5 arama sağlığı açısından baştan sona doğrular.

Kullanım:
  python katalog/araclar/dogrula.py
"""

from __future__ import annotations

import json
import math
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.narration_styles_library import NARRATION_STYLES
from core.text_skills_library import TEXT_SKILLS
from core.visual_skills_library import (
    ANIMATION_SKILLS,
    BACKGROUND_SKILLS,
    CAMERA_MODES,
    PARTICLE_MODES,
    TRANSITIONS,
)
from core.katalog_service import contains_forbidden_figurative_terms
from katalog.araclar.katalog_olustur import DEFAULT_DB_PATH, TAXONOMY_PATH, norm_ascii

REQUIRED_TABLES = (
    "katalog_meta",
    "varliklar",
    "ses_detaylari",
    "etiketler",
    "varlik_etiketleri",
    "sure_ayet_eslesmeleri",
    "kurallar",
    "varlik_iliskileri",
    "varliklar_fts",
)


def validate_nexus_katalog_db(db_path: Path = DEFAULT_DB_PATH) -> Dict[str, Any]:
    """`nexus_katalog.db` için tüm bütünlük, dosya varlığı, kural ve FTS5 denetimlerini çalıştırır."""
    db_path = Path(db_path)
    errors: List[str] = []
    warnings: List[str] = []
    checks: Dict[str, Any] = {}

    if not db_path.is_file():
        return {
            "ok": False,
            "db_path": str(db_path),
            "errors": [f"Veritabanı bulunamadı: {db_path}"],
            "warnings": [],
            "checks": {},
        }

    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    expected_counts = {
        "bg": len(BACKGROUND_SKILLS),
        "anim": len(ANIMATION_SKILLS),
        "text": len(TEXT_SKILLS),
        "transition": len(TRANSITIONS),
        "particle": len(PARTICLE_MODES),
        "camera": len(CAMERA_MODES),
        "style": len(NARRATION_STYLES),
        "sfx": 1953,
    }

    try:
        conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
    except sqlite3.Error:
        conn = sqlite3.connect(str(db_path))
    try:
        # 1. SQLite dosya sağlığı & Foreign Key bütünlüğü
        integ = conn.execute("PRAGMA integrity_check;").fetchone()[0]
        if integ != "ok":
            errors.append(f"SQLite integrity_check başarısız: {integ}")
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            errors.append(f"Foreign key ihlali ({len(fk_violations)} adet): {fk_violations[:3]}")
        checks["sqlite_integrity"] = integ

        # 2. Tabloların varlığı
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        missing_tables = [t for t in REQUIRED_TABLES if t not in tables]
        if missing_tables:
            errors.append(f"Eksik tablolar: {missing_tables}")

        # 3. Tür bazında canlı kaynak kodla birebir sayı uyumu
        db_counts = dict(
            conn.execute("SELECT tur, COUNT(*) FROM varliklar GROUP BY tur").fetchall()
        )
        checks["counts_by_tur"] = db_counts
        for tur, exp_n in expected_counts.items():
            got_n = int(db_counts.get(tur, 0))
            if got_n != exp_n:
                errors.append(f"'{tur}' sayısı uyuşmuyor: beklenen={exp_n}, bulunan={got_n}")

        # 4. 1.953 SFX teknik kayıt + ses_tipi/fader aralığı + fiziksel ses dosyası varlık denetimi
        sfx_detail_n = conn.execute("SELECT COUNT(*) FROM ses_detaylari").fetchone()[0]
        if sfx_detail_n != expected_counts["sfx"]:
            errors.append(f"ses_detaylari satır sayısı eksik: {sfx_detail_n} != {expected_counts['sfx']}")

        missing_audio_files: List[str] = []
        sfx_paths = conn.execute(
            "SELECT v.id, v.dosya_yolu, v.melodisiz_uygun, s.ses_tipi, s.onerilen_fader_db "
            "FROM varliklar v JOIN ses_detaylari s ON s.varlik_id = v.id WHERE v.tur = 'sfx'"
        ).fetchall()
        melody_flag_mismatch: List[str] = []
        invalid_sfx_meta: List[str] = []
        non_melodic_n = 0
        melodic_n = 0
        for vid, rel_path, mel_flag, ses_tipi, fader_db in sfx_paths:
            if not rel_path or not (PROJECT_ROOT / rel_path).is_file():
                missing_audio_files.append(vid)
            if ses_tipi not in ("gurultu", "tonal", "melodik"):
                invalid_sfx_meta.append(f"{vid}:ses_tipi={ses_tipi!r}")
            elif ses_tipi in ("gurultu", "tonal"):
                non_melodic_n += 1
            else:
                melodic_n += 1
            if fader_db is None or not math.isfinite(float(fader_db)) or not (-45.0 <= float(fader_db) <= 12.0):
                invalid_sfx_meta.append(f"{vid}:fader_db={fader_db!r}")
            expected_non_melodic = 1 if ses_tipi in ("gurultu", "tonal") else 0
            if int(mel_flag) != expected_non_melodic:
                melody_flag_mismatch.append(vid)

        if missing_audio_files:
            errors.append(f"Diskte eksik SFX dosyası ({len(missing_audio_files)} adet): {missing_audio_files[:5]}")
        if melody_flag_mismatch:
            errors.append(f"melodisiz_uygun bayrağı tutarsız ({len(melody_flag_mismatch)}): {melody_flag_mismatch[:5]}")
        if invalid_sfx_meta:
            errors.append(f"Geçersiz ses_detaylari kaydı ({len(invalid_sfx_meta)}): {invalid_sfx_meta[:5]}")
        checks["sfx_files_verified"] = len(sfx_paths) - len(missing_audio_files)
        checks["non_melodic_sfx_count"] = non_melodic_n
        checks["melodic_sfx_count"] = melodic_n

        # 5. Faz 2 Flagship kaynak dosya varlığı
        flagship_rows = conn.execute(
            "SELECT id, kaynak_kodu_yolu FROM varliklar WHERE kalite_sinifi='flagship_faz2'"
        ).fetchall()
        missing_ts = [
            f"{vid}->{kp}"
            for vid, kp in flagship_rows
            if not kp or not (PROJECT_ROOT / kp).is_file()
        ]
        if missing_ts:
            errors.append(f"Flagship TypeScript dosyası eksik: {missing_ts[:5]}")
        checks["flagship_faz2_count"] = len(flagship_rows)

        # 6. %100 Hanefî Fıkhı Figürsüzlük (Bayrak + Metin/Ad İçeriği) & Zorunlu Kurallar Denetimi
        non_hanefi = conn.execute("SELECT COUNT(*) FROM varliklar WHERE hanefi_figursiz != 1").fetchone()[0]
        if non_hanefi:
            errors.append(f"Hanefî figürsüzlük bayrağı 1 olmayan kayıt: {non_hanefi}")

        fig_leaks: List[str] = []
        for vid, v_ad, v_desc in conn.execute("SELECT id, ad, aciklama FROM varliklar").fetchall():
            bad_term = contains_forbidden_figurative_terms(f"{vid} {v_ad or ''} {v_desc or ''}")
            if bad_term:
                fig_leaks.append(f"{vid}:{bad_term}")
        if fig_leaks:
            errors.append(f"Hanefî fıkhına aykırı figüratif varlık içeriği ({len(fig_leaks)}): {fig_leaks[:5]}")
        checks["hanefi_content_audit"] = "clean" if not fig_leaks and not non_hanefi else f"violations:{len(fig_leaks) + non_hanefi}"

        exp_rules = {r["kod"] for r in taxonomy.get("zorunlu_kurallar") or []}
        db_rules = {r[0] for r in conn.execute("SELECT kod FROM kurallar").fetchall()}
        missing_rules = sorted(exp_rules - db_rules)
        if missing_rules:
            errors.append(f"Eksik katalog kuralları: {missing_rules}")
        checks["rules_verified"] = len(db_rules)

        # 7. FTS5 Senkronizasyonu ve Örnek Türkçe/Diyakritik Arama Sağlığı
        total_v = conn.execute("SELECT COUNT(*) FROM varliklar").fetchone()[0]
        total_fts = conn.execute("SELECT COUNT(*) FROM varliklar_fts").fetchone()[0]
        if total_v != total_fts:
            errors.append(f"FTS5 senkron değil: varliklar={total_v}, varliklar_fts={total_fts}")
        checks["fts_sync_count"] = total_fts

        smoke_queries = ("mekke", "kâbe", "medine", "hira", "kisrâ", "huzur", "rahmet", "mizan")
        smoke_hits: Dict[str, int] = {}
        for q in smoke_queries:
            n_hits = conn.execute(
                "SELECT COUNT(*) FROM varliklar_fts WHERE varliklar_fts MATCH ?",
                (norm_ascii(q),),
            ).fetchone()[0]
            smoke_hits[q] = int(n_hits)
            if n_hits <= 0:
                errors.append(f"FTS5 duman sorgusu sıfır sonuç döndürdü: '{q}'")
        checks["fts_smoke_hits"] = smoke_hits

        # 8. Etiket ve ilişki grafiği + 114 Sûre/Âyet Köprüsü sağlığı
        rel_cnt = conn.execute("SELECT COUNT(*) FROM varlik_iliskileri").fetchone()[0]
        tag_cnt = conn.execute("SELECT COUNT(*) FROM varlik_etiketleri").fetchone()[0]
        if rel_cnt < 100 or tag_cnt < 1000:
            warnings.append(f"Beklenenden düşük graf yoğunluğu: etiket_bağı={tag_cnt}, ilişki={rel_cnt}")
        checks["varlik_etiketleri_count"] = tag_cnt
        checks["varlik_iliskileri_count"] = rel_cnt

        surah_general_cnt = conn.execute(
            "SELECT COUNT(DISTINCT sure_no) FROM sure_ayet_eslesmeleri WHERE sure_no BETWEEN 1 AND 114 AND ayet_no IS NULL"
        ).fetchone()[0]
        total_bridge_cnt = conn.execute("SELECT COUNT(*) FROM sure_ayet_eslesmeleri").fetchone()[0]
        if surah_general_cnt != 114:
            errors.append(f"sure_ayet_eslesmeleri 114 sûrenin tamamını kapsamıyor: {surah_general_cnt}/114")
        # Köprüdeki tüm BG (Hanefî figürsüz=1) ve SFX ID'lerinin gerçekten varliklar'da (ve sesin melodisiz) olduğunu doğrula
        valid_bgs = {r[0] for r in conn.execute("SELECT id FROM varliklar WHERE tur='bg' AND hanefi_figursiz=1").fetchall()}
        valid_sfx = {r[0] for r in conn.execute("SELECT id FROM varliklar WHERE tur='sfx' AND melodisiz_uygun=1").fetchall()}
        for s_no, a_no, bg_j, zem_j, gec_j, vur_j in conn.execute(
            "SELECT sure_no, ayet_no, oncelikli_bg_ids, oncelikli_sfx_zemin, oncelikli_sfx_gecis, oncelikli_sfx_vurgu FROM sure_ayet_eslesmeleri"
        ).fetchall():
            try:
                bg_list = json.loads(bg_j)
                if not isinstance(bg_list, list) or not bg_list:
                    errors.append(f"sure_ayet_eslesmeleri ({s_no}:{a_no}) boş/geçersiz oncelikli_bg_ids")
                else:
                    for bid in bg_list:
                        if bid not in valid_bgs:
                            errors.append(f"sure_ayet_eslesmeleri ({s_no}:{a_no}) geçersiz bg_id: {bid}")
                for col_name, sfx_json in (("zemin", zem_j), ("gecis", gec_j), ("vurgu", vur_j)):
                    sfx_list = json.loads(sfx_json)
                    if not isinstance(sfx_list, list) or not sfx_list:
                        errors.append(f"sure_ayet_eslesmeleri ({s_no}:{a_no}) boş/geçersiz {col_name}")
                    else:
                        for sid in sfx_list:
                            if sid not in valid_sfx:
                                errors.append(f"sure_ayet_eslesmeleri ({s_no}:{a_no}) geçersiz/melodik sfx_id: {sid}")
            except (TypeError, ValueError) as exc:
                errors.append(f"sure_ayet_eslesmeleri ({s_no}:{a_no}) bozuk JSON: {exc}")
        checks["sure_ayet_bridge_rows"] = total_bridge_cnt
        checks["sure_114_covered"] = surah_general_cnt

    finally:
        conn.close()

    return {
        "ok": len(errors) == 0,
        "db_path": str(db_path),
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    res = validate_nexus_katalog_db()
    print("KATALOG_VALIDATE_RESULT:", json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
