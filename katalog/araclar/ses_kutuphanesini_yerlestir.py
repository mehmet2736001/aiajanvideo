#!/usr/bin/env python3
"""
NEXUS Katalog Görev K-02 — 1.953 CC0 Ses Kütüphanesi Kategorili Yerleştirici
=============================================================================
E:\\Skills\\ses kütüphanesi\\seskütüphanesi\\sfx-library içindeki:
  - 1.953 adet CC0 ses dosyasını (.mp3 / .flac) -> katalog/veri/sfx_kutuphanesi/sesler/<34_KATEGORI>/
  - 105 Türkçe rehber (.md) -> katalog/veri/sfx_kutuphanesi/rehberler/
  - catalog.json, catalog.csv, olay-esleme.json -> katalog/veri/sfx_kutuphanesi/kaynak/
  - Proje içi göreli yolları içeren manifest.json -> katalog/veri/sfx_kutuphanesi/manifest.json
altına tek seferde, kayıpsız ve idempotent (tekrar çalıştırılabilir) biçimde yerleştirir.
"""

from __future__ import annotations

import json
import os
import shutil
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_SFX_ROOT = Path(
    os.environ.get("NEXUS_SFX_SOURCE_DIR", r"E:\Skills\ses kütüphanesi\seskütüphanesi\sfx-library")
)
TARGET_SFX_ROOT = PROJECT_ROOT / "katalog" / "veri" / "sfx_kutuphanesi"
TAXONOMY_PATH = PROJECT_ROOT / "katalog" / "sema" / "etiket_taksonomisi.json"


def _copy_if_needed(src: Path, dst: Path) -> bool:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size == src.stat().st_size:
        return False
    shutil.copy2(src, dst)
    return True


def organize_sfx_library(
    source_root: Path = SOURCE_SFX_ROOT,
    target_root: Path = TARGET_SFX_ROOT,
) -> Dict[str, Any]:
    cat_src = source_root / "references" / "catalog.json"
    if not cat_src.is_file():
        raise FileNotFoundError(f"Kaynak catalog.json bulunamadı: {cat_src}")

    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    folder_map: Dict[str, str] = taxonomy.get("sfx_kategori_klasor_haritasi") or taxonomy.get("sfx_kategori_klasorleri") or {}
    rows: List[Dict[str, Any]] = json.loads(cat_src.read_text(encoding="utf-8"))

    sesler_dir = target_root / "sesler"
    rehber_dir = target_root / "rehberler"
    kaynak_dir = target_root / "kaynak"
    for d in (sesler_dir, rehber_dir, kaynak_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Kaynak metadata dosyalarını kopyala
    for fname in ("catalog.json", "catalog.csv", "olay-esleme.json"):
        sp = source_root / "references" / fname
        if sp.is_file():
            _copy_if_needed(sp, kaynak_dir / fname)

    # 2. Tüm Türkçe rehber (.md) dosyalarını ve SKILL.md kılavuzunu kopyala
    guides_copied = 0
    skill_md = source_root / "SKILL.md"
    if skill_md.is_file():
        _copy_if_needed(skill_md, rehber_dir / "sfx_library_kilavuzu.md")
        guides_copied += 1

    ref_root = source_root / "references"
    for md in sorted(ref_root.rglob("*.md")):
        rel = md.relative_to(ref_root)
        _copy_if_needed(md, rehber_dir / rel)
        guides_copied += 1

    # 3. 1.953 ses dosyasını 34 temiz kategori alt klasörüne yerleştir ve manifest oluştur
    manifest_items: List[Dict[str, Any]] = []
    cat_counts: Counter = Counter()
    copied_now = 0
    missing: List[str] = []

    for rec in rows:
        sid = str(rec["id"])
        cat_code = str(rec.get("kategori") or "DIGER").upper()
        folder_name = folder_map.get(cat_code, f"{cat_code}_diger")
        src_rel = str(rec.get("dosya") or "")
        src_file = source_root / src_rel
        if not src_file.is_file():
            missing.append(sid)
            continue

        dst_file = sesler_dir / folder_name / src_file.name
        if _copy_if_needed(src_file, dst_file):
            copied_now += 1
        cat_counts[folder_name] += 1

        rel_from_project = dst_file.relative_to(PROJECT_ROOT).as_posix()
        item = dict(rec)
        item["kategori_klasoru"] = folder_name
        item["proje_dosya_yolu"] = rel_from_project
        manifest_items.append(item)

    manifest = {
        "schema_version": "1.0-nexus-sfx-manifest",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_root": str(source_root),
        "total_sounds": len(manifest_items),
        "missing_sounds": len(missing),
        "category_folder_count": len(cat_counts),
        "guides_count": guides_copied,
        "non_melodic_count": sum(1 for x in manifest_items if x.get("ses_tipi") in {"gurultu", "tonal"}),
        "melodic_count": sum(1 for x in manifest_items if x.get("ses_tipi") == "melodik"),
        "seamless_loop_count": sum(1 for x in manifest_items if x.get("dongu")),
        "category_counts": dict(sorted(cat_counts.items())),
        "items": manifest_items,
    }
    manifest_path = target_root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "total_sounds": len(manifest_items),
        "copied_now": copied_now,
        "missing_count": len(missing),
        "category_folders": len(cat_counts),
        "guides_count": guides_copied,
        "manifest_path": str(manifest_path),
    }


if __name__ == "__main__":
    summary = organize_sfx_library()
    print("SFX_ORGANIZE_OK:", json.dumps(summary, ensure_ascii=False))
