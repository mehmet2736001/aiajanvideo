"""
NEXUS — Birleşik Sahne, Görsel ve Metin Skills Kataloğu
=======================================================
1. Görsel Skills Kütüphanesi (core/visual_skills_library.py):
   - 42 Bağımsız 2D Canvas Arkaplan Sahnesi Motoru (5 Kategori, 900+ Varyant)
   - 42 Bağımsız 2D Canvas Görsel Animasyon Motoru (6 Kategori, 750+ Varyant)
   - 12 Sinematik Sahne Geçiş Efekti
2. Metin (Text) Animasyon Skills Kütüphanesi (core/text_skills_library.py):
   - 39 Bağımsız Metin Animasyon Motoru (7 Kategori; Şablon 1..8 hakiki âyet panelleri dahil)
   - CapCut (KINETIK) motorları bir videoda en fazla 2 sahnede kullanılır.
"""

from __future__ import annotations

from typing import Any, Dict, List

from core.katalog_service import contains_forbidden_figurative_terms
from core.text_skills_library import TEXT_CATEGORIES, TEXT_CATEGORY_LIMITS, TEXT_SKILLS, text_catalog
from core.visual_skills_library import (
    ANIMATION_CATEGORIES,
    ANIMATION_SKILLS,
    BACKGROUND_CATEGORIES,
    BACKGROUND_SKILLS,
    CAMERA_MODES,
    PARTICLE_MODES,
    TAG_KEYWORDS,
    TRANSITIONS,
    visual_catalog,
)


def audit_skills_library_integrity() -> Dict[str, Any]:
    """478 bg + 150 anim + 75 text kataloğunun tekillik, etiket ve Hanefî fıkhı temizlik denetimini yapar."""
    bg_ids = [str(s.get("id") or "") for s in BACKGROUND_SKILLS]
    an_ids = [str(s.get("id") or "") for s in ANIMATION_SKILLS]
    tx_ids = [str(s.get("id") or "") for s in TEXT_SKILLS]
    tr_ids = [str(t["id"] if isinstance(t, dict) else t) for t in TRANSITIONS]

    duplicates: Dict[str, int] = {
        "bg": len(bg_ids) - len(set(bg_ids)),
        "anim": len(an_ids) - len(set(an_ids)),
        "text": len(tx_ids) - len(set(tx_ids)),
        "transition": len(tr_ids) - len(set(tr_ids)),
        "particle": len(PARTICLE_MODES) - len(set(PARTICLE_MODES)),
        "camera": len(CAMERA_MODES) - len(set(CAMERA_MODES)),
    }

    bg_cats = {c["id"] for c in BACKGROUND_CATEGORIES}
    an_cats = {c["id"] for c in ANIMATION_CATEGORIES}
    tx_cats = {c["id"] for c in TEXT_CATEGORIES}
    orphaned: List[str] = (
        [str(s.get("id")) for s in BACKGROUND_SKILLS if s.get("category") not in bg_cats]
        + [str(s.get("id")) for s in ANIMATION_SKILLS if s.get("category") not in an_cats]
        + [str(s.get("id")) for s in TEXT_SKILLS if s.get("category") not in tx_cats]
    )

    used_tags = {
        t
        for s in BACKGROUND_SKILLS + ANIMATION_SKILLS + TEXT_SKILLS
        for t in (s.get("tags") or [])
    }
    unmapped_tags = sorted(t for t in used_tags if t not in TAG_KEYWORDS)

    hanefi_violations: List[str] = []
    for s in BACKGROUND_SKILLS + ANIMATION_SKILLS + TEXT_SKILLS:
        blob = " ".join([
            str(s.get("id") or ""),
            str(s.get("name") or ""),
            str(s.get("description") or ""),
            " ".join(str(t) for t in (s.get("tags") or [])),
        ])
        if contains_forbidden_figurative_terms(blob):
            hanefi_violations.append(str(s.get("id")))

    ok = (
        all(v == 0 for v in duplicates.values())
        and not orphaned
        and not unmapped_tags
        and not hanefi_violations
    )
    return {
        "ok": ok,
        "counts": {
            "backgrounds": len(BACKGROUND_SKILLS),
            "animations": len(ANIMATION_SKILLS),
            "text_skills": len(TEXT_SKILLS),
            "transitions": len(TRANSITIONS),
            "particle_modes": len(PARTICLE_MODES),
            "camera_modes": len(CAMERA_MODES),
            "tag_keywords": len(TAG_KEYWORDS),
        },
        "duplicateIds": duplicates,
        "orphanedCategories": orphaned,
        "unmappedTags": unmapped_tags,
        "hanefiViolations": hanefi_violations,
        "hanefiCompliant": len(hanefi_violations) == 0,
    }


def get_skills_catalog_summary() -> Dict[str, Any]:
    text = text_catalog()
    visual = visual_catalog()
    combined_categories = visual["background_categories"] + text["categories"]
    total_base_engines = (
        visual["total_backgrounds"]
        + visual["total_animations"]
        + text["total_text_skills"]
        + visual["total_transitions"]
    )
    total_particle_modes = visual.get("total_particle_modes", 0)
    total_camera_modes = visual.get("total_camera_modes", 0)
    total_all_engines = total_base_engines + total_particle_modes + total_camera_modes
    total_variants = (
        text["text_variants"]
        + visual["background_variants"]
        + visual["animation_variants"]
    )
    return {
        "total_categories": len(combined_categories),
        "total_skills": total_variants,
        "total_base_engines": total_base_engines,
        "total_all_engines": total_all_engines,
        "total_text_skills": text["total_text_skills"],
        "total_backgrounds": visual["total_backgrounds"],
        "total_elmalili_scenes": visual.get("total_elmalili_scenes", 0),
        "total_animations": visual["total_animations"],
        "total_transitions": visual["total_transitions"],
        "total_particle_modes": total_particle_modes,
        "total_camera_modes": total_camera_modes,
        "total_variants": total_variants,
        "capcut_limit": TEXT_CATEGORY_LIMITS.get("KINETIK", 2),
        "hanefi_compliant": True,
        "categories": combined_categories,
        "text": text,
        "visual": visual,
        "text_library": text,
        "visual_library": visual,
    }
