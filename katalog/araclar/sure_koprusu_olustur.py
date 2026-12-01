#!/usr/bin/env python3
"""
NEXUS Katalog Görev K-05 — 114 Sûre, Meşhur Âyetler & Siyer / Fihrist Köprüsü
=============================================================================
`E:\\tursovertitabanımgüncel\\kuran_master_fihrist_v2.db` içindeki 114 sûre,
sûre açıklamaları (`surah_descriptions`) ve 32 Kur'ân mekânını (`quran_places`)
`nexus_katalog.db`'deki 478 arkaplan + 1.953 CC0 ses (özellikle 224 `SFX-SR-*`
sûre açılış sesi ve `SFX-UZ-*` uzun döngü zeminleri) ile birleştirip
`sure_ayet_eslesmeleri` tablosunu doldurur.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.tefsir_fihrist_service import DEFAULT_FIHRIST_DB_PATH, PLACE_ID_TO_BG, _clean_text

_FOLD = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "â": "a", "î": "i", "û": "u", "é": "e",
    "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u",
    "Â": "a", "Î": "i", "Û": "u", "'": " ", "’": " ", "-": " ",
})


def _norm_surah(s: str) -> str:
    txt = (s or "").translate(_FOLD).lower()
    txt = re.sub(r"[^a-z0-9\s]", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


# Standart Elmalılı / Diyanet 114 Sûre adı yedeği (haricî fihrist yoksa bile 114 sûre garantilenir)
_FALLBACK_114_SURAHS: Tuple[str, ...] = (
    "Fâtiha", "Bakara", "Âl-i İmrân", "Nisâ", "Mâide", "En'âm", "A'râf", "Enfâl", "Tevbe", "Yûnus",
    "Hûd", "Yûsuf", "Ra'd", "İbrâhîm", "Hicr", "Nahl", "İsrâ", "Kehf", "Meryem", "Tâhâ",
    "Enbiyâ", "Hac", "Mü'minûn", "Nûr", "Furkân", "Şuarâ", "Neml", "Kasas", "Ankebût", "Rûm",
    "Lokmân", "Secde", "Ahzâb", "Sebe'", "Fâtır", "Yâsîn", "Sâffât", "Sâd", "Zümer", "Mü'min (Gâfir)",
    "Fussilet", "Şûrâ", "Zuhruf", "Duhân", "Câsiye", "Ahkâf", "Muhammed", "Fetih", "Hucurât", "Kâf",
    "Zâriyât", "Tûr", "Necm", "Kamer", "Rahmân", "Vâkıa", "Hadîd", "Mücâdele", "Haşr", "Mümtehine",
    "Saff", "Cum'a", "Münâfikûn", "Teğâbün", "Talâk", "Tahrîm", "Mülk", "Kalem", "Hâkka", "Meâric",
    "Nûh", "Cin", "Müzzemmil", "Müddessir", "Kıyâme", "İnsân", "Mürselât", "Nebe'", "Nâziât", "Abese",
    "Tekvîr", "İnfitâr", "Mutaffifîn", "İnşikâk", "Burûc", "Târık", "A'lâ", "Ğâşiye", "Fecr", "Beled",
    "Şems", "Leyl", "Duhâ", "İnşirâh", "Tîn", "Alak", "Kadir", "Beyyine", "Zilzâl", "Âdiyât",
    "Kâria", "Tekâsür", "Asr", "Hümeze", "Fîl", "Kureyş", "Mâûn", "Kevser", "Kâfirûn", "Nasr",
    "Tebbet", "İhlâs", "Felak", "Nâs",
)

# Yazım farkı olan sûre adları -> katalog SR / özel SFX eşleşmesi
_SURAH_SFX_OVERRIDES: Dict[int, List[str]] = {
    22: ["SFX-HU-HTV-01", "SFX-HU-HAR-01", "SFX-IS-BSM-02"],      # Hac
    26: ["SFX-KS-SYR-01", "SFX-IS-BEM-02", "SFX-IS-CLL-02"],      # Şuârâ (Musa & Kızıldeniz + Vahiy)
    31: ["SFX-IS-CEM-02", "SFX-IS-KRT-02", "SFX-IS-BSM-02"],      # Lokmân (Hikmet)
    97: ["SFX-SR-KDS-01", "SFX-SR-KDS-02"],                       # Kadir
    111: ["SFX-SR-LHB-01", "SFX-SR-LHB-02"],                      # Tebbet (Mesed / Leheb)
    113: ["SFX-SR-FNS-01", "SFX-SR-FNS-02"],                      # Felak
    114: ["SFX-SR-FNS-01", "SFX-SR-FNS-02"],                      # Nâs
}

# Özel Siyer & Meşhur Âyet Satırları (sure_no=0 Siyer özel olayları + (sure_no, ayet_no))
_FAMOUS_AYAH_SIYER_ROWS: List[Dict[str, Any]] = [
    {"sure_no": 0, "ayet_no": 571, "sure_adi": "Siyer · Yıl 571 Kutlu Doğum",
     "tema_ozeti": "571 Rebîülevvel seheri, Mekke sokakları, Kâbe şafağı ve dünyaya rahmetin doğuşu",
     "bg": ["bg_mecca_571_dawn_streets", "bg_kaaba_sacred_sanctuary", "bg_cloud_sea"],
     "zemin": ["SFX-UZ-ZNR-02", "SFX-IS-CLD-02"], "gecis": ["SFX-IS-BSM-02", "SFX-NU-SFT-02"], "vurgu": ["SFX-IS-CEM-02", "SFX-IS-BEM-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 0, "ayet_no": 572, "sure_adi": "Siyer · Kisrâ Sarayı & Sönen Ateş",
     "tema_ozeti": "571 gecesinde Medâin'deki Eyvân-ı Kisrâ'nın sarsılması, 14 burç ve bin yıllık ateşin sönmesi",
     "bg": ["bg_kisra_palace_extinguished_fire", "bg_volcanic_obsidian_mist"],
     "zemin": ["SFX-UZ-ZGC-02", "SFX-IS-HSD-02"], "gecis": ["SFX-IS-ZLZ-02", "SFX-NU-SFT-02"], "vurgu": ["SFX-IS-CLL-02", "SFX-IS-HSH-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 0, "ayet_no": 622, "sure_adi": "Siyer · Hicret & Medine Kubbe-i Hadrâ",
     "tema_ozeti": "Mekke'den Medine'ye hicret yolu, Sevr sekîneti, Kubâ ve Mescid-i Nebevî Kubbe-i Hadrâ şafağı",
     "bg": ["bg_medina_green_dome_dawn", "bg_medina_alley", "bg_desert_dunes", "bg_tevbe_quba_mosque_dawn"],
     "zemin": ["SFX-UZ-ZHZ-02", "SFX-KS-NDS-01", "SFX-IS-CMI-02"], "gecis": ["SFX-HU-HMD-01", "SFX-NU-SFT-02"], "vurgu": ["SFX-IS-CEM-02", "SFX-IS-AMN-01"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 1, "ayet_no": 1, "sure_adi": "Fâtiha 1:1 · Besmele",
     "tema_ozeti": "Rahmân ve Rahîm olan Allah'ın adıyla şafak ve rahmet kapısının açılışı",
     "bg": ["bg_fatiha_bismillah_dawn", "bg_kaaba_sacred_sanctuary"],
     "zemin": ["SFX-UZ-ZHZ-02", "SFX-IS-CMI-02"], "gecis": ["SFX-SR-FTH-01", "SFX-IS-BSM-02"], "vurgu": ["SFX-IS-CEM-02", "SFX-IS-AMN-01"],
     "yasakli": ["melodik"]},
    {"sure_no": 1, "ayet_no": 4, "sure_adi": "Fâtiha 1:4 · Mâliki Yevmiddîn & Mîzân",
     "tema_ozeti": "Din gününün tek sahibi ve hesap günü kurulan şaşmaz adâlet terazisi mîzân",
     "bg": ["bg_elmalili_001_004_maliki_yevmiddin_mizan", "bg_fatiha_yevmiddin_horizon", "bg_nisa_atom_scale_justice"],
     "zemin": ["SFX-UZ-ZCN-01", "SFX-UZ-ZHS-02"], "gecis": ["SFX-SR-FTH-01", "SFX-IS-CLL-02"], "vurgu": ["SFX-IS-KYM-01", "SFX-IS-ZLZ-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 2, "ayet_no": 127, "sure_adi": "Bakara 2:127 · Kâbe Temelleri",
     "tema_ozeti": "Hz. İbrâhim ve Hz. İsmâil'in Beytullah'ın temellerini yükseltmesi",
     "bg": ["bg_bakara_kaaba_foundations_rise", "bg_kaaba_courtyard"],
     "zemin": ["SFX-UZ-ZCM-02", "SFX-IS-CLD-02"], "gecis": ["SFX-SR-BKR-01", "SFX-HU-HTV-01"], "vurgu": ["SFX-IS-HSH-02", "SFX-IS-AMN-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 2, "ayet_no": 186, "sure_adi": "Bakara 2:186 · Fe İnnî Karîb (Duâ & İcâbet)",
     "tema_ozeti": "Kullarım Beni sana sorarsa Ben çok yakınım — dua edenin çağrısına icabet nuru",
     "bg": ["bg_elmalili_002_186_fe_inni_qarib_dua_icabet_whisper_nur", "bg_mosque_skyline", "bg_nisa_nuran_mubina_radiance"],
     "zemin": ["SFX-UZ-ZNR-02", "SFX-UZ-ZHZ-02"], "gecis": ["SFX-SR-BKR-01", "SFX-SR-BKS-01"], "vurgu": ["SFX-IS-HSH-02", "SFX-IS-AMN-01"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 2, "ayet_no": 255, "sure_adi": "Bakara 2:255 · Âyetü'l-Kürsî",
     "tema_ozeti": "Kürsüsü gökleri ve yeri kuşatan Hayy ve Kayyûm olan Allah'ın azameti",
     "bg": ["bg_bakara_ayetel_kursi_throne_cosmos", "bg_fatiha_alemin_cosmos", "bg_zariyat_47_expanding_cosmos", "bg_bakara_kitab_light_vault"],
     "zemin": ["SFX-UZ-ZNR-02", "SFX-UZ-ZHS-02"], "gecis": ["SFX-SR-AKR-01", "SFX-SR-AKR-02"], "vurgu": ["SFX-IS-CLL-02", "SFX-IS-BEM-02"],
     "yasakli": ["melodik"]},
    {"sure_no": 2, "ayet_no": 286, "sure_adi": "Bakara 2:286 · Âmenerrasûlü",
     "tema_ozeti": "Allah hiçbir nefse gücünün yeteceğinden fazlasını yüklemez; rahmet ve af duası",
     "bg": ["bg_fatiha_rahmet_valley", "bg_horizon_infinity_mirror"],
     "zemin": ["SFX-UZ-ZHZ-02", "SFX-IS-FYZ-01"], "gecis": ["SFX-SR-BKS-01", "SFX-SR-BKS-02"], "vurgu": ["SFX-IS-AMN-01", "SFX-DZ-DIS-01"],
     "yasakli": ["melodik"]},
    {"sure_no": 9, "ayet_no": 40, "sure_adi": "Tevbe 9:40 · Sevr Mağarası Sekîneti",
     "tema_ozeti": "Üzülme, şüphesiz Allah bizimle beraberdir — Sevr mağarasına inen sekînet",
     "bg": ["bg_tevbe_sevr_cave_sekine", "bg_canyon_stars", "bg_desert_dunes", "bg_hira_cave_horizon"],
     "zemin": ["SFX-UZ-ZGC-02", "SFX-KS-CVE-01"], "gecis": ["SFX-SR-TVB-01", "SFX-KS-NDS-01"], "vurgu": ["SFX-IS-CEM-02", "SFX-DZ-DKR-01"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 12, "ayet_no": 87, "sure_adi": "Yûsuf 12:87 · Ümit Kesmeyin",
     "tema_ozeti": "Allah'ın rahmetinden ümit kesmeyin — kuyu karanlığından sabır ve feraha çıkan nur",
     "bg": ["bg_yusuf_eleven_stars_well_light", "bg_elmalili_002_214_imtihan_sarsintisi_ve_nasrullahi_karib", "bg_sunrise_valley"],
     "zemin": ["SFX-UZ-ZHZ-02", "SFX-DG-WND-01"], "gecis": ["SFX-SR-YUS-01", "SFX-PK-YSF-01"], "vurgu": ["SFX-IS-CEM-01", "SFX-DZ-DSB-01"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 17, "ayet_no": 1, "sure_adi": "İsrâ 17:1 · Mescid-i Harâm'dan Mescid-i Aksâ'ya",
     "tema_ozeti": "Kudüs Mescid-i Aksâ, Kubbetü's-Sahra, Mevâzin kemerleri ve İsrâ gecesi",
     "bg": ["bg_isra_haram_to_aqsa_night", "bg_aqsa_courtyard_twilight", "bg_jerusalem_golden_rock_dawn"],
     "zemin": ["SFX-UZ-ZCM-02", "SFX-UZ-ZNR-02"], "gecis": ["SFX-SR-ISR-01", "SFX-IS-GIN-02"], "vurgu": ["SFX-IS-BEM-02", "SFX-IS-CLL-01"],
     "yasakli": ["melodik"]},
    {"sure_no": 21, "ayet_no": 107, "sure_adi": "Enbiyâ 21:107 · Âlemlere Rahmet",
     "tema_ozeti": "Seni ancak âlemlere rahmet olarak gönderdik (ve mâ erselnâke illâ rahmeten li'l-âlemîn)",
     "bg": ["bg_nisa_nuran_mubina_radiance", "bg_fatiha_rahmet_valley", "bg_medina_green_dome_dawn"],
     "zemin": ["SFX-UZ-ZNR-02", "SFX-IS-CNN-01"], "gecis": ["SFX-SR-ENB-01", "SFX-IS-BEM-02"], "vurgu": ["SFX-IS-CEM-02", "SFX-NU-SHM-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 24, "ayet_no": 35, "sure_adi": "Nûr 24:35 · Âyetü'n-Nûr",
     "tema_ozeti": "Allah göklerin ve yerin nurudur — billur kandil ve üst üste nur",
     "bg": ["bg_nur_35_mishkat_crystal_lamp", "bg_nisa_nuran_mubina_radiance", "bg_horizon_infinity_mirror"],
     "zemin": ["SFX-UZ-ZNR-02", "SFX-UZ-ZHZ-02"], "gecis": ["SFX-SR-NRS-01", "SFX-IS-KND-02"], "vurgu": ["SFX-IS-BEM-02", "SFX-NU-SHM-02"],
     "yasakli": ["melodik"]},
    {"sure_no": 24, "ayet_no": 40, "sure_adi": "Nûr 24:40 · Engin Deniz Karanlıkları",
     "tema_ozeti": "Derin fırtınalı denizde üst üste binen dalgalar ve nurun kıymeti",
     "bg": ["bg_nur_40_abyss_stacked_waves", "bg_stormy_sea_lighthouse"],
     "zemin": ["SFX-DG-STO-02", "SFX-UZ-ZGC-02"], "gecis": ["SFX-SR-NRS-01", "SFX-KS-SYR-01"], "vurgu": ["SFX-IS-HSH-02", "SFX-IS-CLL-01"],
     "yasakli": ["melodik"]},
    {"sure_no": 33, "ayet_no": 46, "sure_adi": "Ahzâb 33:46 · Nur Saçan Kandil (Sirâcen Münîrâ)",
     "tema_ozeti": "Allah'ın izniyle O'na çağıran davetçi ve aydınlatıcı kandil",
     "bg": ["bg_nur_35_mishkat_crystal_lamp", "bg_medina_alley", "bg_mamluk_lamp_gallery"],
     "zemin": ["SFX-UZ-ZNR-02", "SFX-UZ-ZHS-02"], "gecis": ["SFX-SR-AHZ-01", "SFX-IS-KND-02"], "vurgu": ["SFX-IS-BEM-02", "SFX-NU-SHM-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 39, "ayet_no": 53, "sure_adi": "Zümer 39:53 · Allah'ın Rahmetinden Ümit Kesmeyin",
     "tema_ozeti": "Ey kendi nefisleri aleyhine sınırı aşan kullarım, Allah'ın rahmetinden ümit kesmeyin",
     "bg": ["bg_zumer_53_mercy_horizon", "bg_fatiha_rahmet_valley", "bg_violet_twilight_cirrus"],
     "zemin": ["SFX-UZ-ZHZ-02", "SFX-IS-FYZ-03"], "gecis": ["SFX-SR-ZUM-01", "SFX-DZ-DIS-01"], "vurgu": ["SFX-IS-CEM-02", "SFX-IS-GOZ-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 55, "ayet_no": 19, "sure_adi": "Rahmân 55:19 · İki Deniz & Berzah",
     "tema_ozeti": "İki denizi birbirine salıvermiştir; aralarında aşamayacakları bir berzah engeli vardır",
     "bg": ["bg_rahman_19_two_seas_coral", "bg_furkan_two_seas_barrier", "bg_fatir_two_seas_pearls_depth"],
     "zemin": ["SFX-UZ-ZGC-02", "SFX-DG-STO-01"], "gecis": ["SFX-SR-RHM-01", "SFX-SR-RHM-02"], "vurgu": ["SFX-KS-SYR-01", "SFX-IS-CEM-02"],
     "yasakli": ["melodik"]},
    {"sure_no": 67, "ayet_no": 3, "sure_adi": "Mülk 67:3 · Yedi Gök Uyumu",
     "tema_ozeti": "Yedi göğü tabaka tabaka tam uyumla yaratan Rahmân'ın kainat düzeni",
     "bg": ["bg_zariyat_47_expanding_cosmos", "bg_fatiha_alemin_cosmos", "bg_enam_ibrahim_star_moon_sun"],
     "zemin": ["SFX-UZ-ZGC-02", "SFX-UZ-ZNR-02"], "gecis": ["SFX-SR-MLK-01", "SFX-SR-MLK-02"], "vurgu": ["SFX-EM-EKY-01", "SFX-NU-SHM-05"],
     "yasakli": ["melodik"]},
    {"sure_no": 94, "ayet_no": 5, "sure_adi": "İnşirâh 94:5 · Zorlukla Beraber Kolaylık",
     "tema_ozeti": "Şüphesiz her zorlukla beraber bir kolaylık vardır",
     "bg": ["bg_sunrise_valley", "bg_cloud_sea"],
     "zemin": ["SFX-UZ-ZHZ-02", "SFX-UZ-ZNR-01"], "gecis": ["SFX-SR-INS-01", "SFX-SR-INS-02"], "vurgu": ["SFX-IS-CEM-02", "SFX-IS-BEM-02"],
     "yasakli": ["melodik"]},
    {"sure_no": 96, "ayet_no": 1, "sure_adi": "Alak 96:1 · İkra · Hira'da İlk Vahiy",
     "tema_ozeti": "Yaratan Rabbinin adıyla oku! — Hira mağarasında ilk vahiy şafağı",
     "bg": ["bg_alak_1_hira_iqra_first_revelation", "bg_hira_cave_horizon", "bg_scriptorium_parchment_desk"],
     "zemin": ["SFX-UZ-ZHS-02", "SFX-KS-CVE-01"], "gecis": ["SFX-SR-ALK-01", "SFX-IS-GIN-03"], "vurgu": ["SFX-NU-PEN-03", "SFX-IS-BEM-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 103, "ayet_no": 1, "sure_adi": "Asr 103:1 · Zamanın Kıymeti",
     "tema_ozeti": "Andolsun ikindi vaktine ve akıp giden zamana; iman ve salih amelle kurtuluş",
     "bg": ["bg_asr_1_flowing_time_horizon", "bg_horizon_infinity_mirror", "bg_crimson_dusk_horizon"],
     "zemin": ["SFX-UZ-ZNR-02", "SFX-UZ-ZGC-01"], "gecis": ["SFX-SR-ASU-01", "SFX-SR-ASU-02"], "vurgu": ["SFX-IS-AKS-01", "SFX-IS-BEM-02"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 105, "ayet_no": 1, "sure_adi": "Fîl 105:1 · Fîl Yılı (571) Beytullah'ın Korunması",
     "tema_ozeti": "Rabbin fil sahiplerine ne yaptı görmedin mi? — Kâbe-i Muazzama ve 571 yılı",
     "bg": ["bg_fil_1_kaaba_protected_571", "bg_kaaba_sacred_sanctuary"],
     "zemin": ["SFX-UZ-ZGC-02", "SFX-UZ-ZCM-02"], "gecis": ["SFX-SR-FIL-01", "SFX-KS-BSW-01"], "vurgu": ["SFX-IS-CLL-02", "SFX-KS-SYH-01"],
     "yasakli": ["melodik", "deniz_firtina"]},
    {"sure_no": 112, "ayet_no": 1, "sure_adi": "İhlâs 112:1 · Tevhîd · Kul Hüvallâhü Ehad",
     "tema_ozeti": "De ki: O Allah birdir, Samed'dir — Mutlak Tevhîd ve Kozmik Vahdet",
     "bg": ["bg_ihlas_1_tawhid_pure_unity", "bg_elmalili_002_139_ve_nahnu_lehu_muhlisun_ihlas_hall", "bg_fatiha_alemin_cosmos"],
     "zemin": ["SFX-UZ-ZNR-02", "SFX-UZ-ZHS-02"], "gecis": ["SFX-SR-IHL-01", "SFX-SR-IHL-02"], "vurgu": ["SFX-IS-CLL-01", "SFX-IS-BEM-02"],
     "yasakli": ["melodik"]},
]


def _pick_theme_assets(theme_blob: str, existing_bgs: Set[str], existing_sfx: Set[str]) -> Tuple[List[str], List[str], List[str], List[str]]:
    """Sûre açıklaması ve Kur'ân mekânlarından en uygun flagship arkaplan + 3-katman ses önerisi seçer."""
    low = _norm_surah(theme_blob)
    if any(k in low for k in ("kabe", "haram", "mekke", "beytullah", "tavaf", "fil")):
        bgs = ["bg_kaaba_sacred_sanctuary", "bg_mecca_571_dawn_streets", "bg_fil_1_kaaba_protected_571"]
        zemin = ["SFX-UZ-ZCM-02", "SFX-UZ-ZNR-02"]
        vurgu = ["SFX-IS-HSH-02", "SFX-IS-BEM-02"]
    elif any(k in low for k in ("medine", "hicret", "ensar", "nebi", "muhacir", "uhud", "bedir")):
        bgs = ["bg_medina_green_dome_dawn", "bg_medina_alley", "bg_tevbe_quba_mosque_dawn"]
        zemin = ["SFX-UZ-ZHZ-02", "SFX-IS-CMI-02"]
        vurgu = ["SFX-IS-CEM-02", "SFX-IS-AMN-01"]
    elif any(k in low for k in ("kudus", "aksa", "isra", "mirac")):
        bgs = ["bg_isra_haram_to_aqsa_night", "bg_aqsa_courtyard_twilight", "bg_jerusalem_golden_rock_dawn"]
        zemin = ["SFX-UZ-ZCM-02", "SFX-UZ-ZNR-02"]
        vurgu = ["SFX-IS-GIN-02", "SFX-IS-BEM-02"]
    elif any(k in low for k in ("hira", "vahiy", "oku", "kalem", "kitap", "mushaf", "hikmet")):
        bgs = ["bg_alak_1_hira_iqra_first_revelation", "bg_scriptorium_parchment_desk", "bg_hira_cave_horizon"]
        zemin = ["SFX-UZ-ZHS-02", "SFX-UZ-ZNR-01"]
        vurgu = ["SFX-NU-PEN-03", "SFX-IS-BEM-02"]
    elif any(k in low for k in ("deniz", "gemi", "nuh", "tufan", "firtina", "cudi", "kizildeniz", "nil")):
        bgs = ["bg_stormy_sea_lighthouse", "bg_hud_noah_ark_cudi_dawn", "bg_ocean_moon"]
        zemin = ["SFX-UZ-ZGC-02", "SFX-DG-STO-02"]
        vurgu = ["SFX-KS-SYR-01", "SFX-KS-TFN-01"]
    elif any(k in low for k in ("col", "sevr", "hicr", "ad ", "semud", "ahkaf", "sabah", "duha")):
        bgs = ["bg_desert_dunes", "bg_canyon_stars", "bg_sandstorm_golden_dunes"]
        zemin = ["SFX-DG-WND-01", "SFX-UZ-ZGC-02"]
        vurgu = ["SFX-KS-NDS-01", "SFX-IS-CLL-01"]
    elif any(k in low for k in ("cennet", "rahmet", "irmak", "bahce", "bagislanma", "tovbe", "sukur")):
        bgs = ["bg_fatiha_rahmet_valley", "bg_sunrise_valley", "bg_olive_grove_dawn"]
        zemin = ["SFX-UZ-ZHZ-02", "SFX-UZ-ZDR-01"]
        vurgu = ["SFX-IS-CEM-02", "SFX-IS-AMN-01"]
    elif any(k in low for k in ("kiyamet", "hesap", "mizan", "terazi", "dirilis", "ahiret", "azap")):
        bgs = ["bg_elmalili_001_004_maliki_yevmiddin_mizan", "bg_fatiha_yevmiddin_horizon", "bg_nisa_atom_scale_justice"]
        zemin = ["SFX-UZ-ZHS-02", "SFX-UZ-ZGC-02"]
        vurgu = ["SFX-IS-CLL-02", "SFX-IS-ZLZ-02"]
    elif any(k in low for k in ("gok", "yildiz", "gunes", "ay ", "kainat", "yaratilis", "tevhid", "ars")):
        bgs = ["bg_milkyway", "bg_fatiha_alemin_cosmos", "bg_nebula"]
        zemin = ["SFX-UZ-ZNR-02", "SFX-IS-GSS-02"]
        vurgu = ["SFX-IS-CLL-01", "SFX-IS-YLD-02"]
    else:
        bgs = ["bg_cloud_sea", "bg_scriptorium_parchment_desk", "bg_horizon_infinity_mirror"]
        zemin = ["SFX-UZ-ZHZ-02", "SFX-UZ-ZNR-01"]
        vurgu = ["SFX-IS-BEM-02", "SFX-IS-KRT-02"]

    bgs_ok = [b for b in bgs if b in existing_bgs] or ["bg_cloud_sea"]
    zemin_ok = [z for z in zemin if z in existing_sfx] or ["SFX-UZ-ZHZ-02"]
    vurgu_ok = [v for v in vurgu if v in existing_sfx] or ["SFX-IS-BEM-02"]
    return bgs_ok, zemin_ok, [], vurgu_ok


def populate_surah_ayah_bridge(
    conn: sqlite3.Connection,
    fihrist_db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Dict[str, Any]:
    """
    `nexus_katalog.db` içindeki `sure_ayet_eslesmeleri` tablosunu:
      1) 114 Sûre genel satırları (`ayet_no IS NULL`, `kuran_master_fihrist_v2.db` verisiyle zenginleştirilmiş)
      2) 19+ meşhur Siyer & Kur'ân âyeti özel satırları (`ayet_no IS NOT NULL`)
    ile doldurur. Tüm ID'ler `varliklar` ile doğrulanır ve melodisiz kilide uyar.
    """
    existing_bgs = {r[0] for r in conn.execute("SELECT id FROM varliklar WHERE tur='bg'").fetchall()}
    existing_non_melodic_sfx = {
        r[0]
        for r in conn.execute("SELECT id FROM varliklar WHERE tur='sfx' AND melodisiz_uygun=1").fetchall()
    }

    # Katalogdaki tüm SFX-SR-* sûre seslerini normalize sûre adına indeksle
    sr_rows = conn.execute("SELECT id, ad FROM varliklar WHERE tur='sfx' AND kategori='SR'").fetchall()
    sr_by_norm: Dict[str, List[str]] = {}
    for sid, ad in sr_rows:
        head = _norm_surah(str(ad).split("·")[0])
        head = head.replace(" suresi", "").replace(" sureleri", "").replace(" nin son ayetleri", "").strip()
        if head:
            sr_by_norm.setdefault(head, []).append(sid)

    # Haricî fihrist veritabanından (varsa) 114 sûre + açıklama + sûre mekânlarını çek
    fihrist_surahs: Dict[int, Dict[str, Any]] = {}
    fihrist_places_by_surah: Dict[int, List[Tuple[int, str]]] = {}
    fihrist_connected = bool(fihrist_db_path and os.path.isfile(fihrist_db_path))
    if fihrist_connected:
        fc = sqlite3.connect(f"file:{fihrist_db_path.replace(os.sep, '/')}?mode=ro", uri=True, timeout=2.0)
        try:
            for s_id, s_name, desc_title, desc_body in fc.execute(
                "SELECT s.surah_id, s.sure_name, d.title, d.description "
                "FROM surahs s LEFT JOIN surah_descriptions d ON d.surah_id = s.surah_id ORDER BY s.surah_id"
            ).fetchall():
                clean_desc = _clean_text(desc_body or desc_title or "")
                fihrist_surahs[int(s_id)] = {
                    "sure_name": str(s_name or _FALLBACK_114_SURAHS[int(s_id) - 1]),
                    "desc": clean_desc[:280],
                }
            for s_id, pid, pname in fc.execute(
                "SELECT DISTINCT pa.surah_id, p.place_id, p.name_tr "
                "FROM quran_place_ayahs pa JOIN quran_places p ON p.place_id = pa.place_id"
            ).fetchall():
                fihrist_places_by_surah.setdefault(int(s_id), []).append((int(pid), str(pname or "")))
        finally:
            fc.close()

    conn.execute("DELETE FROM sure_ayet_eslesmeleri;")
    insert_rows: List[Tuple[Any, ...]] = []
    sr_matched_count = 0

    for sure_no in range(1, 115):
        finfo = fihrist_surahs.get(sure_no, {})
        sure_adi = finfo.get("sure_name") or _FALLBACK_114_SURAHS[sure_no - 1]
        desc_txt = finfo.get("desc") or f"{sure_adi} Sûresi"
        places = fihrist_places_by_surah.get(sure_no, [])
        place_names = ", ".join(pn for _, pn in places[:3])
        place_bgs = [PLACE_ID_TO_BG[pid] for pid, _ in places if pid in PLACE_ID_TO_BG and PLACE_ID_TO_BG[pid] in existing_bgs]

        # 1. `SFX-SR-*` birebir sûre sesi eşleşmesi
        sfx_gecis: List[str] = []
        if sure_no in _SURAH_SFX_OVERRIDES:
            sfx_gecis = [x for x in _SURAH_SFX_OVERRIDES[sure_no] if x in existing_non_melodic_sfx]
        else:
            ns = _norm_surah(sure_adi)
            cands = sr_by_norm.get(ns) or sr_by_norm.get(ns.replace(" ", ""))
            if not cands:
                for k, v in sr_by_norm.items():
                    if k.replace(" ", "") == ns.replace(" ", "") or ns in k or k in ns:
                        cands = v
                        break
            if cands:
                sfx_gecis = [x for x in sorted(cands) if x in existing_non_melodic_sfx]
        if sfx_gecis:
            sr_matched_count += 1
        if not sfx_gecis:
            sfx_gecis = [x for x in ("SFX-IS-BSM-02", "SFX-NU-SFT-02") if x in existing_non_melodic_sfx]

        # 2. Mekân + tema bazlı flagship arkaplan & uzun döngü zemin & vurgu
        theme_bgs, sfx_zemin, _, sfx_vurgu = _pick_theme_assets(
            f"{sure_adi} {desc_txt} {place_names}",
            existing_bgs,
            existing_non_melodic_sfx,
        )
        merged_bgs: List[str] = []
        for b in theme_bgs + place_bgs:
            if b in existing_bgs and b not in merged_bgs:
                merged_bgs.append(b)
            if len(merged_bgs) >= 4:
                break

        tema_ozeti = desc_txt[:220] if not place_names else f"{desc_txt[:150]} (Mekânlar: {place_names})"
        insert_rows.append((
            sure_no,
            None,
            sure_adi,
            tema_ozeti,
            json.dumps(merged_bgs, ensure_ascii=False),
            json.dumps(sfx_zemin, ensure_ascii=False),
            json.dumps(sfx_gecis, ensure_ascii=False),
            json.dumps(sfx_vurgu, ensure_ascii=False),
            json.dumps(["melodik", "insan_figuru"], ensure_ascii=False),
            "fihrist_koprusu_k05" if fihrist_connected else "yedek_114_sure_k05",
        ))

    # 3. Meşhur Âyet & Özel Siyer Satırları (`ayet_no IS NOT NULL`)
    special_count = 0
    for item in _FAMOUS_AYAH_SIYER_ROWS:
        bgs = [b for b in item["bg"] if b in existing_bgs] or ["bg_cloud_sea"]
        zemin = [z for z in item["zemin"] if z in existing_non_melodic_sfx] or ["SFX-UZ-ZHZ-02"]
        gecis = [g for g in item["gecis"] if g in existing_non_melodic_sfx] or ["SFX-NU-SFT-02"]
        vurgu = [v for v in item["vurgu"] if v in existing_non_melodic_sfx] or ["SFX-IS-BEM-02"]
        insert_rows.append((
            int(item["sure_no"]),
            int(item["ayet_no"]),
            str(item["sure_adi"]),
            str(item["tema_ozeti"]),
            json.dumps(bgs, ensure_ascii=False),
            json.dumps(zemin, ensure_ascii=False),
            json.dumps(gecis, ensure_ascii=False),
            json.dumps(vurgu, ensure_ascii=False),
            json.dumps(item.get("yasakli") or ["melodik"], ensure_ascii=False),
            "meshur_ayet_ve_siyer_k05",
        ))
        special_count += 1

    conn.executemany(
        """
        INSERT OR REPLACE INTO sure_ayet_eslesmeleri(
            sure_no, ayet_no, sure_adi, tema_ozeti,
            oncelikli_bg_ids, oncelikli_sfx_zemin, oncelikli_sfx_gecis, oncelikli_sfx_vurgu,
            yasakli_etiketler, notlar
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        insert_rows,
    )
    return {
        "total_rows": len(insert_rows),
        "surah_rows": 114,
        "special_ayah_siyer_rows": special_count,
        "sr_sfx_matched_surahs": sr_matched_count,
        "fihrist_connected": fihrist_connected,
    }


def main() -> None:
    from katalog.araclar.katalog_olustur import DEFAULT_DB_PATH
    con = sqlite3.connect(str(DEFAULT_DB_PATH))
    try:
        res = populate_surah_ayah_bridge(con)
        con.commit()
        con.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        print("SURE_KOPRUSU_OK:", json.dumps(res, ensure_ascii=False))
    finally:
        con.close()


if __name__ == "__main__":
    main()
