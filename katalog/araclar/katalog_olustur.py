#!/usr/bin/env python3
"""
NEXUS Katalog Görev K-03 — SQLite + FTS5 Akıllı Medya & Sinema Katalog ETL Motoru
=================================================================================
Projedeki TÜM prodüksiyon varlıklarını tek bir sorgulanabilir SQLite + FTS5
veritabanında (`katalog/veri/nexus_katalog.db`) birleştirir:
  - 478 Arkaplan Sahnesi (BACKGROUND_SKILLS; Faz 2 el emeği + Elmalılı 6 katmanlı)
  - 150 Görsel Animasyon (ANIMATION_SKILLS)
  - 75 Tipografi / Metin Motoru (TEXT_SKILLS)
  - 36 Sinematik Sahne Geçişi (TRANSITIONS)
  - 28 Prosedürel Parçacık Modu (PARTICLE_MODES)
  - 24 Sinematik Kamera Hareketi (CAMERA_MODES)
  - 5 Anlatım Üslubu (NARRATION_STYLES)
  - 1.953 CC0 Telifsiz Ses Efekti (katalog/veri/sfx_kutuphanesi/manifest.json)
Toplam: 2.749 varlık + etiket sözlüğü + 8 zorunlu Hanefî/melodisiz kural + FTS5 indeksi.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.narration_styles_library import NARRATION_STYLES
from core.scene_composer import visual_renderer_family
from core.text_skills_library import TEXT_CATEGORIES, TEXT_SKILLS
from core.visual_skills_library import (
    ANIMATION_CATEGORIES,
    ANIMATION_SKILLS,
    BACKGROUND_CATEGORIES,
    BACKGROUND_SKILLS,
    CAMERA_MODES,
    PARTICLE_MODES,
    TRANSITIONS,
)

SCHEMA_PATH = PROJECT_ROOT / "katalog" / "sema" / "katalog_schema.sql"
TAXONOMY_PATH = PROJECT_ROOT / "katalog" / "sema" / "etiket_taksonomisi.json"
SFX_MANIFEST_PATH = PROJECT_ROOT / "katalog" / "veri" / "sfx_kutuphanesi" / "manifest.json"
DEFAULT_DB_PATH = PROJECT_ROOT / "katalog" / "veri" / "nexus_katalog.db"

_FOLD_TRANS = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "â": "a", "î": "i", "û": "u", "é": "e",
    "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u",
    "Â": "a", "Î": "i", "Û": "u",
})

_PARTICLE_META: Dict[str, Tuple[str, str, List[str]]] = {
    "rising_sparks": ("Yükselen Altın Kıvılcımlar", "Göğe doğru süzülen sıcak kehribar ve nur kıvılcımları.", ["nur", "ates", "ummit"]),
    "orbital_dust": ("Yörüngesel Kozmik Toz", "Merkez etrafında yavaşça dönen derin felek toz zerreleri.", ["kozmos", "yildiz"]),
    "inward_shield": ("Koruyucu İçe Toplanan Nur", "Merkeze doğru koruyucu halka biçiminde süzülen zerreler.", ["eman", "koruma"]),
    "outward_pulse": ("Dışa Yayılan Sekînet Dalgası", "Merkezden çevreye huzurlu ışık halkaları halinde dağılan zerreler.", ["rahmet", "sekinet"]),
    "falling_rain": ("Rahmet Yağmuru Damlaları", "Yukarıdan eğik veya dik inen bereket yağmuru çizgileri.", ["deniz_firtina", "rahmet"]),
    "spiral_vortex": ("Sarmal Girdap Akışı", "Manevî yoğunlaşma anlarında dönerek yükselen partikül sarmalı.", ["kozmos", "zaman"]),
    "nur_fireflies": ("Seher Nur Zerreleri", "Karanlık gecede nazikçe nefes alıp veren altın ışık noktaları.", ["nur", "gece", "dua"]),
    "gentle_snow": ("Sakin Kış Kar Taneleri", "Ağır ve huzurlu biçimde süzülen beyaz kristal taneler.", ["huzur", "gece"]),
    "rose_petals_drift": ("Rüzgârda Süzülen Gül Yaprakları", "Rahmet ve Kutlu Doğum sahnelerinde nazikçe akan gül yaprakları.", ["rahmet", "mekke", "medine"]),
    "starlight_twinkle": ("Titreyen Semâ Yıldızları", "Derin gece göğünde farklı parlaklık fazlarında parıldayan yıldızlar.", ["kozmos", "gece"]),
    "golden_embers": ("Sönen Kor & Sıcak Köz", "Kisrâ ocağı veya imtihan sahnelerinde yükselen sıcak köz taneleri.", ["kisra", "ates"]),
    "ink_motes": ("Kamış Kalem Mürekkep Tozları", "Hat masası ve Mushaf sahnelerinde havada asılı altın mürekkep zerreleri.", ["ilim_hat", "kuran"]),
    "shooting_stars": ("Kayan Yıldız & Şahap İzleri", "Gece semâsında çapraz geçen kısa parlak yıldız izleri.", ["kozmos", "gece"]),
    "bokeh_spheres": ("Yumuşak Sinematik Lens Bokehi", "Ön-plan alan derinliği hissi veren bulanık sıcak ışık küreleri.", ["sinema", "nur"]),
    "rising_bubbles": ("Berrak Su Altı Kabarcıkları", "Derin deniz ve şadırvan sahnelerinde yüzeye yükselen hava kabarcıkları.", ["deniz_firtina", "su"]),
    "sand_wind_grains": ("Hicaz Çölü Rüzgâr Kumu", "Mekke ve Hicret çölü sahnelerinde yatay savrulan ince kum taneleri.", ["col_sevr", "mekke", "hicret"]),
    "prism_shards": ("Kristal Işık Kırılım Parçaları", "Işığın prizmadan kırılmasını andıran şeffaf geometrik ışıltılar.", ["nur", "hikmet"]),
    "autumn_leaves_drift": ("Hüzünlü Sonbahar Yaprakları", "Ömrün geçişi ve ibret sahnelerinde ağır süzülen yapraklar.", ["zaman", "ibret"]),
    "diamond_dust": ("Elmas Şebnem Tozu", "Sabah seherinde güneş ışığını yakalayan parlak mikro taneler.", ["nur", "vadi_cennet"]),
    "mist_wisps": ("İnce Vadi Sisi Tülleri", "Ufuk boyunca yavaşça akan yarı-saydam sabah sisi tutamları.", ["vadi_cennet", "huzur"]),
    "rune_glints": ("Kadim Hat & Tezhip Parıltıları", "Parşömen ve girih desenleri üzerinde gezinen minik altın ışıltılar.", ["ilim_hat", "tezhip"]),
    "cosmic_comets": ("Derin Uzay Kuyruklu Işıkları", "Karanlık uzay katmanlarından ağırça süzülen parlak izler.", ["kozmos", "tevhid"]),
    "sunbeam_motes": ("Şafak Huzmesinde Uçuşan Tozlar", "Mağara ağzı ve mescid pencerelerinden inen huzmelerde parlayan tozlar.", ["hira", "nur", "mekke"]),
    "emerald_spores": ("Ravza Zümrüt Işık Zerreleri", "Medine ve Cennet bahçesi sahnelerinde yüzen zümrüt parıltılar.", ["medine", "vadi_cennet", "rahmet"]),
    "lantern_sparks": ("Kandil Alevi Sıcak Parıltısı", "Sokak ve mescid kandilleri etrafında titreşen sıcak ışık noktaları.", ["mekke", "medine", "dua"]),
    "feather_down": ("Hafif Sekînet Zerreleri", "Dua ve kapanış mühründe yavaşça süzülen sükûnet dokusu.", ["sekinet", "dua"]),
    "wave_spray": ("Fırtına Denizi Serpintisi", "Dalgalı gece denizi ön planında savrulan ince su serpintileri.", ["deniz_firtina"]),
    "halo_rings_drift": ("Genişleyen Nur Halkaları", "Zikir ve âyet sahnelerinde sessizce açılıp sönen ince ışık halkaları.", ["zikir", "tevhid"]),
}

_CAMERA_META: Dict[str, Tuple[str, str, float]] = {
    "zoom_in": ("Yavaş Sinematik Yakınlaşma", "Merkeze doğru sabırlı ve derin odaklanma.", -0.05),
    "zoom_out": ("Görkemli Geniş Açılım", "Detaydan büyük manzaraya açılan geniş açı hareketi.", 0.05),
    "pan_left": ("Sola Yatay Pan", "Ufuk boyunca sola ağır sinematik kaydırma.", 0.0),
    "pan_right": ("Sağa Yatay Pan", "Ufuk boyunca sağa ağır sinematik kaydırma.", 0.0),
    "float_up": ("Göğe Yükselen Süzülüş", "Kubbeden semâya doğru yükselen huzurlu dikey hareket.", 0.12),
    "float_down": ("İniş & Topraklanma", "Semâdan yeryüzü ve mekâna inen vakarlı hareket.", -0.05),
    "ken_burns_nw": ("Kuzeybatı Ken Burns Süzülüşü", "Sol üste doğru çapraz belgesel odak kayması.", 0.0),
    "ken_burns_ne": ("Kuzeydoğu Ken Burns Süzülüşü", "Sağ üste doğru çapraz belgesel odak kayması.", 0.08),
    "ken_burns_sw": ("Güneybatı Ken Burns Süzülüşü", "Sol alta doğru ağır fotoğrafik çekim.", -0.05),
    "ken_burns_se": ("Güneydoğu Ken Burns Süzülüşü", "Sağ alta doğru ağır fotoğrafik çekim.", 0.05),
    "dolly_push_breathe": ("Nefesli Dolly İtişi", "Anlatıcı nefesine uyumlu mikro yakınlaşma.", 0.10),
    "orbit_sway": ("Mimari Yörünge Salınımı", "Kâbe veya kubbe etrafında çok hafif 3B bakış açısı kayması.", 0.05),
    "pendulum_arc": ("Sarkaç Yayı Hareketi", "Huzurlu, ritmik yatay kavis hareketi.", 0.0),
    "handheld_doc": ("Doğal Belgesel Nefesi", "Hafif canlılık veren organik kamera salınımı (kıssa için).", -0.10),
    "crane_descend": ("Vinçle Mekâna İniş", "Yukarıdan sokağa veya avluya inen görkemli açılış hareketi.", 0.0),
    "crane_ascend": ("Vinçle Doruğa Yükseliş", "Duygusal dorukta ufku açan yukarı vinç hareketi.", 0.20),
    "spiral_drift": ("Yavaş Sarmal Sürükleniş", "Kozmik ve felek sahnelerine uygun döngüsel kavis.", -0.10),
    "horizon_glide": ("Ufuk Çizgisi Boyunca Süzülüş", "Çöl veya deniz ufkunda kesintisiz yatay akış.", 0.10),
    "focus_pull_zoom": ("Netlik Çekimli Yakın Plan", "Ön plandan derin merkeze odak transferi.", 0.05),
    "micro_shake_impact": ("Sarsıntı & İbret Vuruşu", "Kisrâ sarayı sarsıntısı veya zelzele anları için kontrollü titreşim (âyette yasaklı).", -0.25),
    "tilt_shift_rock": ("Yumuşak Eğim Sallanışı", "Deniz dalgası ve sükûnet sahneleri için hafif eğim.", -0.05),
    "contemplative_still_breathe": ("Huşû Sabit Nefes Planı", "Kutsal âyet kartlarında gözü yormayan neredeyse sabit nefes.", 0.18),
    "macro_creep_in": ("Mikro Yakın İlerleyiş", "Hat levhası veya kandile milimetrik yaklaşım.", 0.10),
    "majestic_pullback": ("Sekînet Geri Çekilme Finali", "Kapanış duası sırasında tüm dünyayı kucaklayan geniş açı.", 0.30),
}


def norm_ascii(text: str) -> str:
    return (text or "").translate(_FOLD_TRANS).lower()


def _detect_flagship_sources() -> Dict[str, str]:
    """src/templates/animations/cinema/*.ts içindeki tüm Faz 2 el emeği dünyaları okur."""
    cinema_dir = PROJECT_ROOT / "src" / "templates" / "animations" / "cinema"
    out: Dict[str, str] = {}
    if not cinema_dir.is_dir():
        return out
    for ts_file in sorted(cinema_dir.glob("*.ts")):
        if ts_file.name in ("cinemaPrimitives.ts", "index.ts"):
            continue
        src = ts_file.read_text(encoding="utf-8")
        m = re.search(r"export const \w+_WORLD_IDS\s*=\s*new Set<string>\(\[(.*?)\]\);", src, re.S)
        if not m:
            continue
        rel = ts_file.relative_to(PROJECT_ROOT).as_posix()
        for bid in re.findall(r'"([^"]+)"', m.group(1)):
            out[bid] = rel
    return out


def _detect_extra_background_ids() -> Set[str]:
    bg_path = PROJECT_ROOT / "src" / "templates" / "animations" / "backgroundEngines.ts"
    if not bg_path.is_file():
        return set()
    src = bg_path.read_text(encoding="utf-8")
    m = re.search(r"export const EXTRA_BACKGROUND_IDS\s*=\s*\[(.*?)\]\s*as const", src, re.S)
    if not m:
        return set()
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def _infer_temp_from_tags(tags: Iterable[str], tods: Iterable[str] = ()) -> float:
    tset = {str(x).lower() for x in tags}
    tod_set = {str(x).lower() for x in tods}
    score = 0.0
    if tset & {"dawn", "light", "mercy", "paradise", "sun", "hope", "nur", "fire", "kisra"} or "dawn" in tod_set:
        score += 0.30
    if tset & {"night", "storm", "fear", "abyss", "gece", "kozmos"} or tod_set == {"night"}:
        score -= 0.28
    return round(max(-1.0, min(1.0, score)), 2)


def _canonical_tags_for_text(blob: str, taxonomy_groups: Dict[str, Dict[str, List[str]]]) -> Set[str]:
    low = norm_ascii(blob)
    found: Set[str] = set()
    for _grp, mapping in taxonomy_groups.items():
        for canon, syns in mapping.items():
            if canon in low or any(norm_ascii(s) in low for s in syns):
                found.add(canon)
    return found


def build_nexus_katalog_db(db_path: Path = DEFAULT_DB_PATH) -> Dict[str, Any]:
    """
    Tüm görsel, metin, geçiş, parçacık, kamera, üslup ve 1.953 CC0 ses varlıklarını
    FTS5 destekli `nexus_katalog.db` veritabanına sıfırdan ve deterministik olarak inşa eder.
    """
    if not SCHEMA_PATH.is_file():
        raise FileNotFoundError(f"Şema bulunamadı: {SCHEMA_PATH}")
    if not TAXONOMY_PATH.is_file():
        raise FileNotFoundError(f"Taksonomi bulunamadı: {TAXONOMY_PATH}")
    if not SFX_MANIFEST_PATH.is_file():
        raise FileNotFoundError(f"SFX manifest bulunamadı: {SFX_MANIFEST_PATH}")

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    build_path = db_path.with_name(f"{db_path.name}.build.tmp")
    for p in (build_path, Path(str(build_path) + "-wal"), Path(str(build_path) + "-shm")):
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass

    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    tax_groups: Dict[str, Dict[str, List[str]]] = taxonomy.get("etiket_gruplari") or {}
    manifest = json.loads(SFX_MANIFEST_PATH.read_text(encoding="utf-8"))
    sfx_items: List[Dict[str, Any]] = manifest.get("items") or []

    flagship_sources = _detect_flagship_sources()
    extra_bg_ids = _detect_extra_background_ids()

    bg_cat_titles = {c["id"]: c["title"] for c in BACKGROUND_CATEGORIES}
    an_cat_titles = {c["id"]: c["title"] for c in ANIMATION_CATEGORIES}
    tx_cat_titles = {c["id"]: c["title"] for c in TEXT_CATEGORIES}

    conn = sqlite3.connect(str(build_path))
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        now_iso = datetime.now().isoformat(timespec="seconds")

        # 1. Kanonik Etiketler & Kurallar
        canon_rows: List[Tuple[str, str, str, str]] = []
        for grp_name, mapping in tax_groups.items():
            for canon, syns in mapping.items():
                canon_rows.append((
                    canon,
                    grp_name,
                    f"{grp_name} grubuna ait kanonik NEXUS sinema/ses etiketi: {canon}",
                    ", ".join(syns),
                ))
        conn.executemany(
            "INSERT OR REPLACE INTO etiketler(etiket, grup, aciklama, es_anlamlar) VALUES (?, ?, ?, ?)",
            canon_rows,
        )

        rule_rows: List[Tuple[str, str, int, int, str, str]] = []
        for r in taxonomy.get("zorunlu_kurallar") or []:
            rule_rows.append((
                str(r["kod"]),
                str(r.get("kategori", "genel")),
                int(r.get("oncelik", 100)),
                1 if r.get("zorunlu", True) else 0,
                str(r.get("aciklama", "")),
                json.dumps(r.get("parametre") or {}, ensure_ascii=False),
            ))
        conn.executemany(
            "INSERT OR REPLACE INTO kurallar(kod, kategori, oncelik, zorunlu, aciklama, parametre_json) VALUES (?, ?, ?, ?, ?, ?)",
            rule_rows,
        )

        varlik_rows: List[Tuple[Any, ...]] = []
        ses_rows: List[Tuple[Any, ...]] = []
        tag_edges: Dict[Tuple[str, str], float] = {}
        fts_rows: List[Tuple[Any, ...]] = []
        counts_by_tur: Dict[str, int] = {}

        def _add_asset(
            vid: str,
            tur: str,
            alt_tur: str,
            kategori: str,
            kategori_ad: str,
            aile: str,
            renderer_ailesi: str,
            ad: str,
            aciklama: str,
            dosya_yolu: str,
            kaynak_kodu_yolu: str,
            kalite_sinifi: str,
            hanefi_figursiz: int,
            melodisiz_uygun: int,
            zaman_dilimi: str,
            renk_sicakligi: float,
            meta_obj: Dict[str, Any],
            explicit_tags: Iterable[str],
            kullanim_mood_str: str = "",
        ) -> None:
            counts_by_tur[tur] = counts_by_tur.get(tur, 0) + 1
            varlik_rows.append((
                vid, tur, alt_tur, kategori, kategori_ad, aile, renderer_ailesi,
                ad, aciklama, dosya_yolu, kaynak_kodu_yolu, kalite_sinifi,
                hanefi_figursiz, melodisiz_uygun, zaman_dilimi, renk_sicakligi,
                json.dumps(meta_obj, ensure_ascii=False),
            ))
            raw_tags = {str(t).strip().lower() for t in explicit_tags if str(t).strip()}
            searchable_blob = " ".join([
                vid, alt_tur, kategori, kategori_ad, aile, renderer_ailesi,
                ad, aciklama, kullanim_mood_str, " ".join(sorted(raw_tags)),
            ])
            canon_tags = _canonical_tags_for_text(searchable_blob, tax_groups)
            for ct in canon_tags:
                tag_edges[(vid, ct)] = max(tag_edges.get((vid, ct), 0.0), 1.4)
            for rt in raw_tags:
                tag_edges[(vid, rt)] = max(tag_edges.get((vid, rt), 0.0), 1.0)

            all_tags_sorted = sorted(canon_tags | raw_tags)
            etiketler_metni = " ".join(all_tags_sorted)
            norm_blob = norm_ascii(" ".join([
                vid, alt_tur, kategori, kategori_ad, renderer_ailesi,
                ad, aciklama, etiketler_metni, kullanim_mood_str,
            ]))
            fts_rows.append((
                vid, tur, kategori, ad, aciklama, etiketler_metni, kullanim_mood_str, norm_blob
            ))

        # 2. 478 Arkaplan Sahnesi (BACKGROUND_SKILLS)
        for bg in BACKGROUND_SKILLS:
            bid = str(bg["id"])
            cat = str(bg.get("category", ""))
            tod = ",".join(bg.get("timeOfDay") or [])
            if bid in flagship_sources:
                qual = "flagship_faz2"
                src_code = flagship_sources[bid]
            elif bid.startswith("bg_elmalili_"):
                qual = "elmalili_6katman"
                src_code = "src/templates/animations/backgroundEngines.ts"
            else:
                qual = "standart"
                src_code = (
                    "src/templates/animations/backgroundEngines.ts"
                    if bid in extra_bg_ids
                    else "src/templates/TefekkurVideo.tsx"
                )
            _add_asset(
                vid=bid,
                tur="bg",
                alt_tur=qual,
                kategori=cat,
                kategori_ad=bg_cat_titles.get(cat, cat),
                aile=cat.lower(),
                renderer_ailesi=visual_renderer_family(bid),
                ad=str(bg.get("name", bid)),
                aciklama=str(bg.get("description", "")),
                dosya_yolu="",
                kaynak_kodu_yolu=src_code,
                kalite_sinifi=qual,
                hanefi_figursiz=1,
                melodisiz_uygun=1,
                zaman_dilimi=tod,
                renk_sicakligi=_infer_temp_from_tags(bg.get("tags") or [], bg.get("timeOfDay") or []),
                meta_obj={"options": bg.get("options") or {}, "timeOfDay": bg.get("timeOfDay") or []},
                explicit_tags=bg.get("tags") or [],
            )

        # 3. 150 Görsel Animasyon (ANIMATION_SKILLS)
        for an in ANIMATION_SKILLS:
            aid = str(an["id"])
            cat = str(an.get("category", ""))
            _add_asset(
                vid=aid,
                tur="anim",
                alt_tur=cat.lower(),
                kategori=cat,
                kategori_ad=an_cat_titles.get(cat, cat),
                aile=cat.lower(),
                renderer_ailesi=cat.lower(),
                ad=str(an.get("name", aid)),
                aciklama=str(an.get("description", "")),
                dosya_yolu="",
                kaynak_kodu_yolu="src/templates/animations/visualMotionEngines.ts",
                kalite_sinifi="standart",
                hanefi_figursiz=1,
                melodisiz_uygun=1,
                zaman_dilimi="",
                renk_sicakligi=_infer_temp_from_tags(an.get("tags") or []),
                meta_obj={"options": an.get("options") or {}},
                explicit_tags=an.get("tags") or [],
            )

        # 4. 75 Tipografi / Metin Motoru (TEXT_SKILLS)
        for tx in TEXT_SKILLS:
            tid = str(tx["id"])
            cat = str(tx.get("category", ""))
            eng = str(tx.get("engine", ""))
            _add_asset(
                vid=tid,
                tur="text",
                alt_tur=str(tx.get("zone", "lower")),
                kategori=cat,
                kategori_ad=tx_cat_titles.get(cat, cat),
                aile=eng,
                renderer_ailesi=eng,
                ad=str(tx.get("name", tid)),
                aciklama=str(tx.get("description", "")),
                dosya_yolu="",
                kaynak_kodu_yolu="src/templates/animations/textMotionEngines.tsx",
                kalite_sinifi="standart",
                hanefi_figursiz=1,
                melodisiz_uygun=1,
                zaman_dilimi="",
                renk_sicakligi=0.15 if cat == "KUTSAL_PENCERE" else 0.0,
                meta_obj={
                    "engine": eng,
                    "zone": tx.get("zone"),
                    "roles": tx.get("roles"),
                    "subtitleBar": bool(tx.get("subtitleBar", False)),
                    "minWords": int(tx.get("minWords", 1)),
                    "variants": tx.get("variants") or [],
                },
                explicit_tags=list(tx.get("tags") or []) + list(tx.get("roles") or []),
                kullanim_mood_str=f"zone:{tx.get('zone')} roles:{','.join(tx.get('roles') or [])}",
            )

        # 5. 36 Sinematik Geçiş (TRANSITIONS) — runtime id `tr_<kod>`, alt_tur = <kod>
        for tr in TRANSITIONS:
            kod = str(tr["id"])
            t_cat = "OPTIK" if any(k in kod for k in ("crossfade", "blur", "shimmer", "vignette", "film_burn", "iris", "flash", "mihrab", "ink")) else "HAREKETLI"
            _add_asset(
                vid=f"tr_{kod}",
                tur="transition",
                alt_tur=kod,
                kategori=t_cat,
                kategori_ad="Sinematik Sahne Geçişi",
                aile=t_cat.lower(),
                renderer_ailesi=kod,
                ad=str(tr["name"]),
                aciklama=f"35mm sahne geçiş efekti: {tr['name']} ({kod})",
                dosya_yolu="",
                kaynak_kodu_yolu="src/templates/animations/cameraAndTransitions.ts",
                kalite_sinifi="standart",
                hanefi_figursiz=1,
                melodisiz_uygun=1,
                zaman_dilimi="",
                renk_sicakligi=0.2 if "gold" in kod or "warm" in kod else 0.0,
                meta_obj={"runtime_id": kod},
                explicit_tags=["gecis", t_cat.lower(), kod.replace("_", " ")],
            )

        # 6. 28 Parçacık Modu (PARTICLE_MODES) — id `pt_<kod>`, alt_tur = <kod>
        for pm in PARTICLE_MODES:
            p_name, p_desc, p_tags = _PARTICLE_META.get(
                pm, (pm.replace("_", " ").title(), f"Prosedürel atmosfer parçacık motoru: {pm}", [])
            )
            _add_asset(
                vid=f"pt_{pm}",
                tur="particle",
                alt_tur=pm,
                kategori="ATMOSFER",
                kategori_ad="Prosedürel Parçacık Atmosferi",
                aile="partikül",
                renderer_ailesi=pm,
                ad=p_name,
                aciklama=p_desc,
                dosya_yolu="",
                kaynak_kodu_yolu="src/templates/animations/particleEngines.ts",
                kalite_sinifi="standart",
                hanefi_figursiz=1,
                melodisiz_uygun=1,
                zaman_dilimi="",
                renk_sicakligi=_infer_temp_from_tags(p_tags),
                meta_obj={"runtime_id": pm},
                explicit_tags=list(p_tags) + ["parcacik", pm.replace("_", " ")],
            )

        # 7. 24 Kamera Hareketi (CAMERA_MODES) — id `cam_<kod>`, alt_tur = <kod>
        for cm in CAMERA_MODES:
            c_name, c_desc, c_temp = _CAMERA_META.get(
                cm, (cm.replace("_", " ").title(), f"2.5D Sinematik kamera hareketi: {cm}", 0.0)
            )
            _add_asset(
                vid=f"cam_{cm}",
                tur="camera",
                alt_tur=cm,
                kategori="SINE_KAMERA",
                kategori_ad="2.5D Sinematik Kamera Koreografisi",
                aile="kamera",
                renderer_ailesi=cm,
                ad=c_name,
                aciklama=c_desc,
                dosya_yolu="",
                kaynak_kodu_yolu="src/templates/animations/cameraAndTransitions.ts",
                kalite_sinifi="standart",
                hanefi_figursiz=1,
                melodisiz_uygun=1,
                zaman_dilimi="",
                renk_sicakligi=c_temp,
                meta_obj={"runtime_id": cm},
                explicit_tags=["kamera", cm.replace("_", " ")],
            )

        # 8. 5 Anlatım Üslubu (NARRATION_STYLES) — id `style_<kod>`, alt_tur = <kod>
        for st in NARRATION_STYLES:
            sid = str(st["id"])
            _add_asset(
                vid=f"style_{sid}",
                tur="style",
                alt_tur=sid,
                kategori=str(st.get("category", "Üslup")),
                kategori_ad=str(st.get("category", "Anlatım Üslubu")),
                aile=str(st.get("code", sid)),
                renderer_ailesi=sid,
                ad=str(st.get("name", sid)),
                aciklama=str(st.get("description", "")),
                dosya_yolu="",
                kaynak_kodu_yolu="core/narration_styles_library.py",
                kalite_sinifi="standart",
                hanefi_figursiz=1,
                melodisiz_uygun=1,
                zaman_dilimi="",
                renk_sicakligi=0.1,
                meta_obj={
                    "runtime_id": sid,
                    "target_wpm": st.get("target_wpm"),
                    "recommended_voices": st.get("recommended_voices"),
                    "preferred_camera_modes": st.get("preferred_camera_modes"),
                    "preferred_particle_modes": st.get("preferred_particle_modes"),
                },
                explicit_tags=list(st.get("preferred_tags") or []) + ["uslub", sid],
            )

        # 9. 1.953 CC0 Ses Kütüphanesi (SFX)
        all_sfx_ids: Set[str] = set()
        birlikte_pairs: List[Tuple[str, str, str, float]] = []
        for s in sfx_items:
            sfx_id = str(s["id"])
            all_sfx_ids.add(sfx_id)
            ses_tipi = str(s.get("ses_tipi") or "tonal")
            is_non_melodic = 1 if ses_tipi in {"gurultu", "tonal"} else 0
            moods = s.get("mood") or []
            sahne_ani = s.get("sahne_ani") or []
            video_turleri = s.get("video_turleri") or []
            tags_all = list(s.get("tags_tr") or []) + list(s.get("tags_en") or []) + list(moods) + list(sahne_ani)
            kullanim_str = " · ".join(filter(None, [
                str(s.get("kullanim") or ""),
                "Sahne: " + ", ".join(sahne_ani) if sahne_ani else "",
                "Mood: " + ", ".join(moods) if moods else "",
                "Video: " + ", ".join(video_turleri) if video_turleri else "",
            ]))
            sfx_temp = -0.25 if any(k in norm_ascii(kullanim_str) for k in ("korku", "azap", "gece", "firtina")) else 0.15

            _add_asset(
                vid=sfx_id,
                tur="sfx",
                alt_tur=str(s.get("alt_kategori") or ""),
                kategori=str(s.get("kategori") or ""),
                kategori_ad=str(s.get("kategori_ad") or ""),
                aile=str(s.get("aile") or ""),
                renderer_ailesi=str(s.get("kategori_klasoru") or ""),
                ad=str(s.get("baslik") or s.get("ad") or sfx_id),
                aciklama=str(s.get("karakter") or ""),
                dosya_yolu=str(s.get("proje_dosya_yolu") or ""),
                kaynak_kodu_yolu="core/sfx_library_service.py",
                kalite_sinifi="cc0_sentez",
                hanefi_figursiz=1,
                melodisiz_uygun=is_non_melodic,
                zaman_dilimi="",
                renk_sicakligi=sfx_temp,
                meta_obj={
                    "kategori_klasoru": s.get("kategori_klasoru"),
                    "dongu": bool(s.get("dongu", False)),
                    "ses_tipi": ses_tipi,
                    "sure_sn": s.get("sure_sn"),
                },
                explicit_tags=tags_all,
                kullanim_mood_str=kullanim_str,
            )

            ses_rows.append((
                sfx_id,
                float(s.get("sure_sn", 0.0)),
                int(s.get("ornek_hizi_hz", 44100)),
                int(s.get("kanal_sayisi", 1)),
                str(s.get("sure_sinifi") or ""),
                str(s.get("parlaklik") or ""),
                float(s.get("spektral_merkez_hz", 0.0)),
                float(s.get("rms_db", -20.0)),
                float(s.get("peak_db", -1.5)),
                str(s.get("karakter") or ""),
                str(s.get("kullanim") or ""),
                ", ".join(video_turleri),
                ", ".join(sahne_ani),
                ", ".join(moods),
                int(s.get("yogunluk_1_5", 2)),
                ses_tipi,
                1 if s.get("dongu") else 0,
                str(s.get("onerilen_seviye") or ""),
                float(s.get("onerilen_fader_db", -18.0)),
                str(s.get("kacin") or ""),
                ", ".join(s.get("birlikte_kullan") or []),
                str(s.get("lisans") or "CC0-1.0"),
            ))

            for tgt in s.get("birlikte_kullan") or []:
                birlikte_pairs.append((sfx_id, str(tgt), "birlikte_kullan", 1.2))

        # Toplu eklemeler (tek transaction içinde ultra hızlı)
        conn.executemany(
            """
            INSERT INTO varliklar(
                id, tur, alt_tur, kategori, kategori_ad, aile, renderer_ailesi,
                ad, aciklama, dosya_yolu, kaynak_kodu_yolu, kalite_sinifi,
                hanefi_figursiz, melodisiz_uygun, zaman_dilimi, renk_sicakligi, meta_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            varlik_rows,
        )
        conn.executemany(
            """
            INSERT INTO ses_detaylari(
                varlik_id, sure_sn, ornek_hizi_hz, kanal_sayisi, sure_sinifi, parlaklik,
                spektral_merkez_hz, rms_db, peak_db, karakter, kullanim, video_turleri,
                sahne_ani, mood, yogunluk_1_5, ses_tipi, dongu, onerilen_seviye,
                onerilen_fader_db, kacin_kurallari, birlikte_kullan, lisans
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ses_rows,
        )
        conn.executemany(
            "INSERT INTO varlik_etiketleri(varlik_id, etiket, agirlik) VALUES (?, ?, ?)",
            [(vid, etk, w) for (vid, etk), w in tag_edges.items()],
        )
        conn.executemany(
            """
            INSERT INTO varliklar_fts(
                varlik_id, tur, kategori, ad, aciklama, etiketler_metni, kullanim_ve_mood, arama_metni_norm
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            fts_rows,
        )

        # Var olan hedef ID'lere sahip `birlikte_kullan` ilişkilerini ekle + flagship sahne <-> SFX bağları
        all_varlik_ids = {r[0] for r in varlik_rows}
        valid_rel_edges: Dict[Tuple[str, str, str], float] = {}
        for src_id, tgt_id, rel_type, w in birlikte_pairs:
            if src_id in all_varlik_ids and tgt_id in all_varlik_ids and src_id != tgt_id:
                valid_rel_edges[(src_id, tgt_id, rel_type)] = w

        flagship_sfx_map: List[Tuple[str, Tuple[str, ...]]] = [
            ("bg_mecca_571_dawn_streets", ("SFX-UZ-ZNR-02", "SFX-IS-CLD-02", "SFX-IS-BSM-02")),
            ("bg_kaaba_sacred_sanctuary", ("SFX-UZ-ZHZ-02", "SFX-IS-BEM-02", "SFX-IS-CEM-02")),
            ("bg_alak_1_hira_iqra_first_revelation", ("SFX-IS-GSS-02", "SFX-IS-GIN-03", "SFX-IS-BEM-02")),
            ("bg_medina_green_dome_dawn", ("SFX-IS-CNN-01", "SFX-IS-CMI-02", "SFX-IS-AMN-03")),
            ("bg_kisra_palace_extinguished_fire", ("SFX-IS-CLL-02", "SFX-IS-ZLZ-02", "SFX-IS-HSH-02")),
            ("bg_scriptorium_parchment_desk", ("SFX-NU-PEN-03", "SFX-IS-KLM-02", "SFX-IS-GLN-02")),
            ("bg_stormy_sea_lighthouse", ("SFX-KS-SYR-02", "SFX-DG-STO-02")),
            ("bg_fatiha_yevmiddin_horizon", ("SFX-UZ-ZNR-02", "SFX-IS-CLL-02", "SFX-IS-AMN-03")),
        ]
        for bg_id, sfx_list in flagship_sfx_map:
            if bg_id in all_varlik_ids:
                for sid in sfx_list:
                    if sid in all_varlik_ids:
                        valid_rel_edges[(bg_id, sid, "birlikte_kullan")] = 1.8

        conn.executemany(
            "INSERT OR REPLACE INTO varlik_iliskileri(kaynak_id, hedef_id, iliski_turu, agirlik) VALUES (?, ?, ?, ?)",
            [(s, t, rt, w) for (s, t, rt), w in valid_rel_edges.items()],
        )

        # Katalog metadata
        from katalog.araclar.sure_koprusu_olustur import populate_surah_ayah_bridge
        bridge_stats = populate_surah_ayah_bridge(conn)

        total_varliklar = len(varlik_rows)
        meta_rows = [
            ("schema_version", "1.1-k05-fihrist-bridge", now_iso),
            ("built_at", now_iso, now_iso),
            ("total_varliklar", str(total_varliklar), now_iso),
            ("counts_by_tur_json", json.dumps(counts_by_tur, ensure_ascii=False, sort_keys=True), now_iso),
            ("flagship_faz2_count", str(sum(1 for r in varlik_rows if r[11] == "flagship_faz2")), now_iso),
            ("non_melodic_sfx_count", str(sum(1 for r in varlik_rows if r[1] == "sfx" and r[13] == 1)), now_iso),
            ("sure_ayet_eslesmeleri_count", str(bridge_stats["total_rows"]), now_iso),
            ("voice_locked", "#0069 (10kalp · deneme_77 · VA1-D2D65CDC)", now_iso),
        ]
        conn.executemany(
            "INSERT OR REPLACE INTO katalog_meta(anahtar, deger, guncellendi) VALUES (?, ?, ?)",
            meta_rows,
        )
        conn.commit()
        # Tek dosyalı temiz paket için WAL checkpoint
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    finally:
        conn.close()

    for suf in ("-wal", "-shm"):
        p = Path(str(db_path) + suf)
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass
    os.replace(str(build_path), str(db_path))
    for suf in ("-wal", "-shm"):
        bp = Path(str(build_path) + suf)
        if bp.exists():
            try:
                bp.unlink()
            except OSError:
                pass

    return {
        "db_path": str(db_path),
        "db_bytes": db_path.stat().st_size,
        "total_varliklar": len(varlik_rows),
        "counts_by_tur": counts_by_tur,
        "ses_detaylari_count": len(ses_rows),
        "etiketler_count": len(canon_rows),
        "varlik_etiketleri_count": len(tag_edges),
        "kurallar_count": len(rule_rows),
        "varlik_iliskileri_count": len(valid_rel_edges),
        "fts_count": len(fts_rows),
        "sure_ayet_bridge": bridge_stats,
    }


def main() -> None:
    res = build_nexus_katalog_db()
    print("KATALOG_BUILD_OK:", json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
