"""
NEXUS — Sahne Bestecisi (Scene Composer)
=======================================
1. Kelime zaman damgalarını süreye göre sahnelere böler (60 sn = 15 sahne).
2. Her sahneye Görsel Skills (arkaplan + animasyon) ve Metin Skills atar.
3. Video içi ve videolar arası tekrar kurallarını uygular.
"""

from __future__ import annotations

import re
import secrets
from collections import Counter
from typing import Any, Callable, Dict, List, Optional, Sequence, Set

from core.text_skills_library import TEXT_CATEGORY_LIMITS, TEXT_SKILLS
from core.utils import fold_tr_lower
from core.visual_skills_library import (
    ANIMATION_SKILLS,
    BACKGROUND_SKILLS,
    TAG_KEYWORDS,
    variant_combos,
)

SECONDS_PER_SCENE = 4.0  # <= 60 sn için: 60 sn = 15 sahne (4.0 sn/sahne)
LONG_VIDEO_MIN_SCENE_SEC = 4.0  # > 60 sn için: minimum 4 saniye
LONG_VIDEO_MAX_SCENE_SEC = 5.0  # > 60 sn için: maksimum 5 saniye
_rng = secrets.SystemRandom()

_TURKISH_CONJUNCTIONS = {
    "ve", "ama", "fakat", "lakin", "lâkin", "çünkü", "ki", "oysa",
    "halbuki", "ancak", "sonra", "işte", "öyleyse", "hatta", "yahut", "veya",
}

# Sinema Görevi #3: Siyer, Kutsal Mekân ve Atmosfer Akıllı Eşleyici
# Alakasız deniz/gemi/nifak/fıkıh-özel Bakara arka planlarının Siyer/Mekke/Medine/Hira/Kisrâ/Seher
# sahnelerine sızmasını önler ve her sahneyi kendi gerçek mekân dünyasına kilitler.
_WATER_EXPLICIT_STEMS = (
    "deniz", "okyanus", "gemi", "yelken", "dalga", "nehir", "ırmak", "irmak",
    "göl", "gol", "yağmur", "yagmur", "tufan", "nuh", "liman", "sahil",
    "şelale", "selale", "umman", "fırtına", "firtina", "suyu", "sular", "pınar", "pinar", "berzah",
)

_NARROW_ELMALILI_TOKENS = (
    "nifak", "talak", "iddet", "kisas", "riba", "sihir", "buzagi", "israil",
    "tesrik", "umre", "zilkade", "muta", "hulu", "hayiz", "emzirme", "covenant",
    "hac_bilinen", "mescidi_haram_hurmet_fitne", "ships", "tawhid_sea",
    "revelation_chain", "prophetic_chain", "enamte_middle_path", "kitab_furkan",
    "tahrif", "ketm", "taqlid", "vasiyyet", "ehille", "intehev",
    "yemini", "lagv", "dirar", "tariz", "tilke_ummetun",
    "ayat_beyyinat_tebdil", "tenbih_inverted_prism", "ijaz_unmatched_surah",
)

_SIYER_PLACE_RULES: List[tuple[tuple[str, ...], List[str]]] = [
    # 0. Safâ & Merve & Sa'y (Bakara 2:158)
    (
        ("safâ", "safa", "merve", "sa'y", "mes'â"),
        ["bg_elmalili_002_158_safa_merve_seair_seven_shavt_corridor", "bg_safa_merve_say_corridor", "bg_bakara_safa_marwa_gallery"],
    ),
    # 1. Hira Mağarası & İlk Vahiy (Nur Dağı)
    (
        ("hira", "ilk vahiy", "ikra", "nur dağı", "nur dagi", "alâk", "alak"),
        [
            "bg_alak_1_hira_iqra_first_revelation",
            "bg_hira_cave_horizon",
            "bg_nisa_nuran_mubina_radiance",
            "bg_nur_35_mishkat_crystal_lamp",
            "bg_cave_light",
        ],
    ),
    # 1B. Sevr Mağarası & Tevbe 9:40 Hicret Emniyeti (Medine genel kuralından önce yakalanır)
    (
        ("sevr", "9:40", "mağarada", "magarada"),
        ["bg_tevbe_sevr_cave_sekine", "bg_cave_light", "bg_hira_cave_horizon", "bg_desert_dunes"],
    ),
    # 2. Kâbe-i Muazzama & Beytullah & Fil Yılı
    (
        ("kâbe", "kabe", "beytullah", "mescid-i haram", "tavaf", "hacer", "ebrehe", "fil yılı", "fil yili"),
        [
            "bg_kaaba_courtyard",
            "bg_kaaba_sacred_sanctuary",
            "bg_fil_1_kaaba_protected_571",
            "bg_maide_kaaba_qiyam_pillar",
            "bg_bakara_kaaba_foundations_rise",
        ],
    ),
    # 3. Medine-i Münevvere & Kubbe-i Hadrâ & Hicret & Kuba (yalnızca el emeği Medine/Kubbe/Kuba/Sokak dünyaları)
    (
        ("medine", "ravza", "yeşil kubbe", "yesil kubbe", "kubbetü", "mescid-i nebev", "ensar", "kuba", "hicret"),
        [
            "bg_medina_green_dome_dawn",
            "bg_prophets_green_dome",
            "bg_medina_alley",
            "bg_tevbe_quba_mosque_dawn",
        ],
    ),
    # 4A. Mekke Sokakları (saf Mekke 571 sokak ve ufuk dünyaları; asla Medine sokağı içermez)
    (
        ("mekke sokak", "mekke sokaklar"),
        [
            "bg_mecca_571_dawn_streets",
            "bg_ibrahim_barren_valley_mecca",
            "bg_fecr_1_ten_nights_dawn",
            "bg_desert_dunes",
        ],
    ),
    # 4B. Mekke 571 & Mekke Gecesi / Vadisi (Medine sokağı kesinlikle dışlanır)
    (
        ("mekke", "571", "beş yüz yetmiş bir", "bes yuz yetmis bir", "ümmü'l-kur"),
        [
            "bg_ibrahim_barren_valley_mecca",
            "bg_canyon_stars",
            "bg_fecr_1_ten_nights_dawn",
            "bg_mecca_571_dawn_streets",
            "bg_desert_dunes",
        ],
    ),
    # 5. Kisrâ Sarayı & Sönen Bin Yıllık Ateş
    (
        ("kisrâ", "kisra", "bin yıllık ateş", "bin yillik ates", "ateş söndü", "ates sondu", "sarayı sarsıldı", "sarayi sarsildi", "eyvan"),
        [
            "bg_kisra_palace_extinguished_fire",
            "bg_volcanic_obsidian_mist",
            "bg_caravanserai_arch",
            "bg_desert_camp",
            "bg_seljuk_muqarnas_portal",
        ],
    ),
    # 6. Nur Saçan Kandil / Sirâcen Münîrâ / Ahzâb 33:46
    (
        ("kandil", "sirâc", "sirac", "meşale", "mesale", "mişkât", "miskat", "nur saçan", "nur sacan", "ahzâb", "ahzab"),
        [
            "bg_nur_35_mishkat_crystal_lamp",
            "bg_mamluk_lamp_gallery",
            "bg_stone_mihrab_candlelight",
            "bg_candle_room",
        ],
    ),
    # 7. Kudüs & Mescid-i Aksâ & İsrâ / Mi'râc
    (
        ("kudüs", "kudus", "aksâ", "aksa", "isrâ", "isra", "mi'rac", "miraç", "mirac", "kubbetü's-sahra"),
        [
            "bg_aqsa_courtyard_twilight",
            "bg_jerusalem_golden_rock_dawn",
            "bg_isra_haram_to_aqsa_night",
            "bg_mosque_skyline",
            "bg_rum_sekine_tranquil_horizon",
            "bg_nisa_nuran_mubina_radiance",
        ],
    ),
    # 8. Rebîülevvel Seheri / Kutlu Şafak / Yetim Doğumu
    (
        ("rebîülevvel", "rebiülevvel", "rebiulevvel", "seher", "göklerin rengi", "goklerin rengi", "yetim", "kutlu doğum", "kutlu dogum"),
        [
            "bg_enam_falikul_isbah_dawn",
            "bg_fecr_1_ten_nights_dawn",
            "bg_sunrise_valley",
            "bg_fatiha_bismillah_dawn",
            "bg_violet_twilight_cirrus",
            "bg_cloud_sea",
        ],
    ),
    # 9. Âlemlere Rahmet (Enbiyâ 21:107)
    (
        ("âlemlere rahmet", "alemlere rahmet", "enbiyâ", "enbiya", "rahmet gönderdik", "rahmet gonderdik"),
        [
            "bg_fatiha_rahmet_valley",
            "bg_fatiha_alemin_cosmos",
            "bg_nisa_nuran_mubina_radiance",
            "bg_celestial_veil_folds",
            "bg_aurora",
        ],
    ),
    # 10. Salavât / Muhammed Mustafa / Efendimiz / Şefaat Duası
    (
        ("muhammed", "mustafa", "aleyhissalât", "aleyhissalat", "salavât", "salavat", "efendimiz", "resûlullah", "resulullah", "şefaat", "sefaat"),
        [
            "bg_medina_green_dome_dawn",
            "bg_prophets_green_dome",
            "bg_nisa_nuran_mubina_radiance",
            "bg_mosque_skyline",
            "bg_emerald_jade_depth",
            "bg_fatiha_bismillah_dawn",
        ],
    ),
    # 11. Karanlık Dünya / Câhiliye Gecesi
    (
        ("karanlık dünya", "karanlik dunya", "câhiliye", "cahiliye", "zulmet", "merhameti unut"),
        [
            "bg_canyon_stars",
            "bg_velvet_noir_vignette",
            "bg_desert_dunes",
            "bg_isra_teheccud_fecr_dawn",
            "bg_fecr_1_ten_nights_dawn",
        ],
    ),
    # 12. Âyetü'l-Kürsî / Arş & Semâvât Azâmeti (dar Bakara fıkıh ayetlerine sapmayı önler)
    (
        ("kürsî", "kursi", "hayy ve kayyûm", "hayy ve kayyum"),
        [
            "bg_bakara_ayetel_kursi_throne_cosmos",
            "bg_fatiha_alemin_cosmos",
            "bg_nisa_nuran_mubina_radiance",
            "bg_zariyat_47_expanding_cosmos",
        ],
    ),
    # 13. Asr Sûresi / Zaman / İkindi / Ömür
    (
        ("asr sûre", "asr sure", "asra", "ikindi vakti", "zaman", "ziyandadır", "ziyandadir"),
        [
            "bg_asr_1_flowing_time_horizon",
            "bg_horizon_infinity_mirror",
            "bg_crimson_dusk_horizon",
            "bg_zumer_53_mercy_horizon",
        ],
    ),
    # 14. Mülk Sûresi / Yedi Gök / Semâların Uyumu
    (
        ("mülk", "mulk", "yedi gök", "yedi gok", "tabaka tabaka"),
        [
            "bg_zariyat_47_expanding_cosmos",
            "bg_fatiha_alemin_cosmos",
            "bg_enam_ibrahim_star_moon_sun",
            "bg_fussilet_53_horizons_soul",
        ],
    ),
    # 15. İhlâs Sûresi / Tevhîd / Samed
    (
        ("ihlâs", "ihlas", "samed", "o allah birdir", "o allah tektir", "tevhid", "tevhîd"),
        [
            "bg_ihlas_1_tawhid_pure_unity",
            "bg_elmalili_002_139_ve_nahnu_lehu_muhlisun_ihlas_hall",
            "bg_fatiha_alemin_cosmos",
            "bg_nisa_nuran_mubina_radiance",
        ],
    ),
    # 16. Yûsuf Sûresi / Kuyu & On Bir Yıldız & Zindan Sabrı
    (
        ("yûsuf", "yusuf", "kuyu", "zindan", "12:87", "ümit kesmeyin", "umit kesmeyin"),
        [
            "bg_yusuf_eleven_stars_well_light",
            "bg_elmalili_002_214_imtihan_sarsintisi_ve_nasrullahi_karib",
            "bg_elmalili_002_195_infak_ihsan_tehlikeden_kurtulus_sur_nuru",
            "bg_cave_light",
        ],
    ),
    # 17. Rahmân 55:19 & Furkân 25:53 / İki Deniz & Görünmez Berzah
    (
        ("iki deniz", "berzah", "meracel", "55:19", "kavuşurlar", "kavusurlar"),
        [
            "bg_rahman_19_two_seas_coral",
            "bg_furkan_two_seas_barrier",
            "bg_fatir_two_seas_pearls_depth",
            "bg_elmalili_002_163_ilahun_vahid_rahman_rahim_tawhid_sea",
        ],
    ),
    # 18. Mîzân / Adâlet Terazisi & Hesap Günü
    (
        ("mîzân", "mizan", "terazi", "hesap günü", "hesap gunu", "yevmiddin"),
        [
            "bg_elmalili_001_004_maliki_yevmiddin_mizan",
            "bg_nisa_atom_scale_justice",
            "bg_fatiha_yevmiddin_horizon",
            "bg_elmalili_002_123_vetteku_yevmen_solemn_mizan",
        ],
    ),
    # 19. Bakara 2:186 / Fe İnnî Karîb & İcâbet Duâsı
    (
        ("2:186", "kullarım beni", "kullarim beni", "çok yakınım", "cok yakinim", "icâbet", "icabet", "münâcât", "munacat"),
        [
            "bg_elmalili_002_186_fe_inni_qarib_dua_icabet_whisper_nur",
            "bg_mosque_skyline",
            "bg_nisa_nuran_mubina_radiance",
            "bg_velvet_noir_vignette",
        ],
    ),
]

_BG_SKILL_IDS: Set[str] = {b["id"] for b in BACKGROUND_SKILLS}


def resolve_place_theme_pool(text: str) -> List[str]:
    """Sahne metnindeki en özgün kutsal mekân veya Siyer temasına özel öncelikli arkaplan havuzunu döndürür."""
    low = _norm(text)
    if not low:
        return []
    for triggers, bg_ids in _SIYER_PLACE_RULES:
        if any(tr in low for tr in triggers):
            valid = [bid for bid in bg_ids if bid in _BG_SKILL_IDS]
            if valid:
                return valid
    return []


def _text_mentions_water(text: str) -> bool:
    low = _norm(text)
    return any(stem in low for stem in _WATER_EXPLICIT_STEMS)


def _is_offtheme_background(skill: Dict[str, Any], text: str, allow_water: bool) -> bool:
    """Alakasız deniz/gemi, Mekke sahnesine Medine sokağı veya dar Bakara fıkıh arkaplanlarını eler."""
    bid = str(skill.get("id", ""))
    low = _norm(text)
    if not allow_water and bid != "bg_cloud_sea":
        bid_tokens = set(bid.lower().split("_"))
        if skill.get("category") == "SU" or bool(bid_tokens & {"sea", "ocean", "ships", "ark", "flood", "lighthouse", "waves"}):
            return True
    has_quds = any(k in low for k in (
        "kudüs", "kudus", "aksâ", "aksa", "isrâ", "isra", "kubbetü",
    ))
    has_explicit_mecca_kaaba = any(k in low for k in (
        "mekke", "kâbe", "kabe", "hira", "ebabil", "fil yılı", "mescid-i harâm", "mescid-i haram",
    ))
    has_mecca_or_quds = has_quds or has_explicit_mecca_kaaba
    has_medina = any(k in low for k in ("medine", "hicret", "kubâ", "kuba", "ensar", "yesrib", "ravza", "yeşil kubbe", "yesil kubbe"))
    if has_mecca_or_quds and not has_medina and (bid.startswith("bg_medina_") or bid in ("bg_prophets_green_dome", "bg_tevbe_quba_mosque_dawn")):
        return True
    if has_quds and not has_explicit_mecca_kaaba and (bid == "bg_fil_1_kaaba_protected_571" or bid.startswith("bg_kaaba_") or bid in ("bg_bakara_kaaba_foundations_rise", "bg_maide_kaaba_qiyam_pillar")):
        return True
    has_kisra_ctx = any(k in low for k in ("kisrâ", "kisra", "ateş", "ates", "saray", "sasani", "eyvan", "sarsıldı", "sarsildi"))
    has_peaceful_dua = any(k in low for k in ("sekînet", "sekinet", "rabbim gönül", "rabbimiz", "huzur", "dua"))
    if bid in ("bg_kisra_palace_extinguished_fire", "bg_volcanic_obsidian_mist") and not has_kisra_ctx and (has_quds or has_peaceful_dua):
        return True
    if bid.startswith("bg_elmalili_") and any(tok in bid for tok in _NARROW_ELMALILI_TOKENS):
        # Ancak metin gerçekten o konuyu konuşuyorsa izin ver
        if not any(kw in low for kw in (
            "münafık", "munafik", "nifak", "talak", "boşa", "iddet", "kısas", "kisas",
            "faiz", "riba", "sihir", "buzağı", "israiloğul", "teşrik", "umre", "zilkade",
            "tahrif", "taklit", "taklid", "vasiyet", "hilâl", "hilal", "yemin",
            "lağv", "lagv", "dîrâr", "dirar", "miras", "kefaret", "keffaret",
            "i'câz", "icaz", "tebdil", "ketm",
        )):
            return True
    return False


# v3 Görsel Denetim Düzeltmesi (Görev #13) + K-16 Mekke sokak ayrımı: Aynı görsel renderer ailesinin
# tek videoda iki kez tekrarlanmasını önleyen aile haritası
_VISUAL_RENDERER_FAMILIES: Dict[str, str] = {
    "bg_kaaba_courtyard": "kaaba_3d",
    "bg_kaaba_sacred_sanctuary": "kaaba_3d",
    "bg_fil_1_kaaba_protected_571": "kaaba_3d",
    "bg_bakara_kaaba_foundations_rise": "kaaba_3d",
    "bg_maide_kaaba_qiyam_pillar": "kaaba_3d",
    "bg_medina_green_dome_dawn": "medina_dome",
    "bg_prophets_green_dome": "medina_dome",
    "bg_alak_1_hira_iqra_first_revelation": "hira_cave",
    "bg_hira_cave_horizon": "hira_cave",
    "bg_cave_light": "hira_cave",
    "bg_mecca_571_dawn_streets": "mecca_streets",
    "bg_ibrahim_barren_valley_mecca": "barren_valley_mecca",
    "bg_kisra_palace_extinguished_fire": "kisra_palace",
    "bg_volcanic_obsidian_mist": "kisra_palace",
    "bg_aqsa_courtyard_twilight": "quds_aqsa",
    "bg_jerusalem_golden_rock_dawn": "jerusalem_golden_rock",
    "bg_isra_haram_to_aqsa_night": "isra_night_journey",
}


def visual_renderer_family(bg_id: str) -> str:
    return _VISUAL_RENDERER_FAMILIES.get(bg_id, bg_id)


def _norm(text: str) -> str:
    return fold_tr_lower(text)


def compute_jcut_cut_time(prev_end: float, next_onset: float, clamp_min: float = 0.0) -> float:
    """Nefes boşluklarında sahne geçişini konuşma başlamadan ~160ms önce başlatır (J-Cut)."""
    gap = max(0.0, float(next_onset) - float(prev_end))
    if gap >= 0.22:
        pre_roll = min(0.16, gap * 0.38)
        cut_t = max(float(prev_end) + gap * 0.35, float(next_onset) - pre_roll)
    else:
        cut_t = (float(prev_end) + float(next_onset)) * 0.5
    return round(max(float(clamp_min), cut_t), 3)


def normalize_scene_timeline(
    segments: Sequence[Dict[str, Any]],
    total_dur: float,
    *,
    min_scene_sec: float = 0.35,
    all_words: Optional[Sequence[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    Sahne zaman aralığını [0.0, total_dur] içinde boşluksuz, örtüşmesiz ve kesin artan yapar;
    kelime sınır indekslerini (`wordStartIdx`..`wordEndIdx`, `wordCount`) tutarlı biçimde bağlar.
    """
    out = [dict(seg) for seg in segments]
    n = len(out)
    if n == 0:
        return out

    eff_total = round(max(0.2, float(total_dur or 0.0)), 3)
    min_step = min(float(min_scene_sec), eff_total / max(1.0, n * 1.5))

    if n == 1:
        out[0]["start"] = 0.0
        out[0]["end"] = round(max(0.05, eff_total), 3)
    else:
        boundaries: List[float] = [0.0]
        prev_b = 0.0
        for idx in range(1, n):
            raw_b = out[idx].get("start")
            if raw_b is None:
                raw_b = out[idx - 1].get("end")
            if raw_b is None or isinstance(raw_b, bool):
                raw_b = eff_total * (idx / n)
            lo = prev_b + min_step
            hi = max(lo, eff_total - (n - idx) * min_step)
            clamped = round(min(max(float(raw_b), lo), hi), 3)
            if clamped <= prev_b and eff_total > prev_b + 0.02 * (n - idx + 1):
                clamped = round(min(hi, prev_b + max(0.01, (eff_total - prev_b) / (n - idx + 1))), 3)
            boundaries.append(clamped)
            prev_b = clamped
        final_end = round(max(prev_b + 0.05, eff_total), 3)
        boundaries.append(final_end)
        for idx in range(n):
            out[idx]["start"] = boundaries[idx]
            out[idx]["end"] = boundaries[idx + 1]

    id_to_idx = {id(w): wi for wi, w in enumerate(all_words)} if all_words is not None else {}
    for s_idx, seg in enumerate(out):
        seg_ws = list(seg.get("words") or [])
        for sw in seg_ws:
            sw["c"] = s_idx
        seg["words"] = seg_ws
        if all_words is not None and len(all_words) > 0:
            idxs = [id_to_idx[id(sw)] for sw in seg_ws if id(sw) in id_to_idx]
            if not idxs:
                s0 = float(seg["start"])
                s1 = float(seg["end"])
                is_last = s_idx == n - 1
                idxs = [
                    wi
                    for wi, aw in enumerate(all_words)
                    if (
                        (s_idx == 0 or ((float(aw.get("s", 0.0)) + float(aw.get("e", 0.0))) * 0.5) >= s0)
                        and (is_last or ((float(aw.get("s", 0.0)) + float(aw.get("e", 0.0))) * 0.5) < s1)
                    )
                ]
            if idxs:
                seg["wordStartIdx"] = min(idxs)
                seg["wordEndIdx"] = max(idxs)
                seg["wordCount"] = len(seg_ws) if seg_ws else len(idxs)
            else:
                seg["wordStartIdx"] = None
                seg["wordEndIdx"] = None
                seg["wordCount"] = 0
        else:
            seg["wordCount"] = len(seg_ws)
    return out


def extract_tags(text: str) -> Set[str]:
    tokens = re.findall(r"[a-zçğıöşüâîû']+", _norm(text))
    tags: Set[str] = set()
    for tag, kws in TAG_KEYWORDS.items():
        if any(tok.startswith(kw) for kw in kws for tok in tokens):
            tags.add(tag)
    return tags


def scene_count_for_duration(duration: float, sec_per_scene: float = SECONDS_PER_SCENE) -> int:
    dur = float(max(1.0, duration))
    if dur > 60.0 and sec_per_scene == SECONDS_PER_SCENE:
        # 1 dakikadan uzun videolarda Uzman Kurgu Ajanı 4.0 - 5.0 sn aralığında (~4.5 sn) sahne hedefi belirler
        return max(15, int(round(dur / 4.45)))
    return max(1, int(round(dur / sec_per_scene)))


def smart_editor_segment_scenes(
    words: Sequence[Dict[str, Any]],
    lines: Sequence[str],
    duration: float,
) -> List[Dict[str, Any]]:
    """
    UZMAN KURGU AJANI (Smart Montage & Pacing Agent):
    - Video <= 60 sn ise: her sahne ~4.0 sn (veya senaryo zaten 4 sn'lik doğal cümlelerden oluşuyorsa cümle bazlı).
    - Video > 60 sn ise: sahneler HER 4 İLE 5 SANİYEDE BİR değişir!
      Uzman Kurgu Ajanı 4.0 sn ile 5.0 sn arasındaki en mantıklı kesim noktasını
      (cümle sonu, nefes boşluğu, virgül, bağlaç veya anlam durağı) dinamik olarak seçer;
      5.5 saniyeyi aşan uzun cümleleri en doğal durak noktasından iki sahneye böler.
    """
    ws = [dict(w) for w in (words or []) if str(w.get("w", "")).strip()]
    last_end = float(ws[-1]["e"]) if ws else 0.0
    total_dur = float(max(duration or 0.0, last_end, 1.0))

    if not ws:
        target_n = scene_count_for_duration(total_dur)
        seg_dur = total_dur / max(1, target_n)
        out: List[Dict[str, Any]] = []
        for s_idx in range(target_n):
            line_text = lines[s_idx % len(lines)] if lines else ""
            out.append({
                "start": round(s_idx * seg_dur, 3),
                "end": round((s_idx + 1) * seg_dur, 3),
                "words": [],
                "text": line_text,
                "line": s_idx,
            })
        return out

    is_long_video = total_dur > 60.5
    min_step = LONG_VIDEO_MIN_SCENE_SEC if is_long_video else 3.4
    max_step = LONG_VIDEO_MAX_SCENE_SEC if is_long_video else 4.8
    ideal_step = 4.45 if is_long_video else 4.0

    # Eğer <= 60 sn ise ve cümle sayısı zaten ideal sahne sayısıyla uyumluysave hiçbir cümle aşırı uzun değilse:
    expected_n = max(2, int(round(total_dur / ideal_step)))
    if not is_long_video and lines and abs(len(lines) - expected_n) <= 2:
        line_segs: List[Dict[str, Any]] = []
        max_line_dur = 0.0
        for s_idx, line_text in enumerate(lines):
            l_ws = [w for w in ws if int(w.get("c", 0) or 0) == s_idx]
            if not l_ws:
                continue
            s_t = 0.0 if not line_segs else line_segs[-1]["end"]
            next_ws = [w for w in ws if int(w.get("c", 0) or 0) > s_idx]
            if next_ws:
                e_t = compute_jcut_cut_time(float(l_ws[-1]["e"]), float(next_ws[0]["s"]), clamp_min=s_t + 0.25)
            else:
                e_t = total_dur
            max_line_dur = max(max_line_dur, e_t - s_t)
            line_segs.append({
                "start": round(s_t, 3),
                "end": round(e_t, 3),
                "words": l_ws,
                "text": line_text,
                "line": s_idx,
            })
        if line_segs and max_line_dur <= 5.6:
            line_segs[-1]["end"] = round(total_dur, 3)
            return normalize_scene_timeline(line_segs, total_dur)

    # Uzman Kurgu Ajanı Dinamik Kesim Algoritması (4.0 - 5.0 sn penceresinde en mantıklı durak)
    cuts: List[int] = []
    cur_start_idx = 0
    cur_start_time = 0.0

    while cur_start_idx < len(ws):
        remaining_dur = total_dur - cur_start_time
        if remaining_dur <= max_step + 0.55 or len(ws) - cur_start_idx <= 2:
            break

        target_time = cur_start_time + ideal_step
        win_min = cur_start_time + min_step
        win_max = cur_start_time + max_step

        best_i: Optional[int] = None
        best_cost = float("inf")

        for i in range(cur_start_idx + 1, len(ws)):
            # Yükseltme #158: Son sahneyi 1 kelimelik yetim parçaya bölmemek için sondan en az 2 kelime koru
            if len(ws) - cur_start_idx >= 4 and len(ws) - i < 2:
                continue
            prev_w = ws[i - 1]
            cur_w = ws[i]
            cut_t = (float(prev_w["e"]) + float(cur_w["s"])) * 0.5
            seg_len = cut_t - cur_start_time

            if seg_len < min_step - 0.65:
                continue
            if seg_len > max_step + 0.85 and best_i is not None:
                break

            gap = max(0.0, float(cur_w["s"]) - float(prev_w["e"]))
            prev_str = str(prev_w.get("w", "")).strip()
            cur_clean = re.sub(r"[^\wçğıöşüâîû]", "", _norm(str(cur_w.get("w", "")).strip()))

            # 4.0 - 5.0 sn aralığının dışına çıkarsa ceza uygula, içindeyse esnek bırak
            window_penalty = 0.0
            if cut_t < win_min:
                window_penalty = (win_min - cut_t) * 2.2
            elif cut_t > win_max:
                window_penalty = (cut_t - win_max) * 2.4

            dist_cost = abs(cut_t - target_time) * 0.55 + window_penalty

            # Uzman Kurgu Mantıksal Kesim Bonusları:
            bonus = 0.0
            if cur_w.get("c") != prev_w.get("c"):
                bonus += 1.25  # Cümle/satır geçişi en doğal kesim yeridir
            if re.search(r"[.!?…]+[\"»']?$", prev_str):
                bonus += 0.85  # Tam cümle bitişi
            elif re.search(r"[,;:—–]$", prev_str):
                bonus += 0.48  # Virgül / yan cümle durağı
            if cur_clean in _TURKISH_CONJUNCTIONS:
                bonus += 0.42  # Yükseltme #158: Noktalama temizlenmiş bağlaç öncesi nefes noktası
            bonus += min(gap, 0.75) * 1.15  # Gerçek ses nefes boşluğu

            cost = dist_cost - bonus
            if cost < best_cost:
                best_cost = cost
                best_i = i

        if best_i is None:
            best_i = min(len(ws) - 1, cur_start_idx + max(1, len(ws) // max(2, expected_n)))
        if best_i <= cur_start_idx:
            best_i = cur_start_idx + 1
        if best_i >= len(ws):
            break

        cuts.append(best_i)
        cur_start_time = (float(ws[best_i - 1]["e"]) + float(ws[best_i]["s"])) * 0.5
        cur_start_idx = best_i

    bounds = [0] + cuts + [len(ws)]
    segs: List[Dict[str, Any]] = []
    for j in range(len(bounds) - 1):
        a, b = bounds[j], bounds[j + 1]
        chunk = ws[a:b]
        orig_line_idx = Counter(int(w.get("c", 0) or 0) for w in chunk).most_common(1)[0][0]
        for w in chunk:
            w["c"] = j
        start = 0.0 if j == 0 else compute_jcut_cut_time(float(ws[a - 1]["e"]), float(ws[a]["s"]))
        seg_text = " ".join(str(w.get("w", "")).strip() for w in chunk).strip()
        if not seg_text and lines:
            seg_text = lines[min(orig_line_idx, len(lines) - 1)]
        segs.append({
            "start": start,
            "end": round(total_dur, 3),
            "words": chunk,
            "text": seg_text,
            "line": orig_line_idx,
        })
    return normalize_scene_timeline(segs, total_dur)


def segment_words_into_scenes(
    words: Sequence[Dict[str, Any]], duration: float, sec_per_scene: float = SECONDS_PER_SCENE
) -> List[Dict[str, Any]]:
    """Kelimeleri süreye göre eşit uzunlukta sahnelere böler; kesimleri doğal duraklamalara oturtur."""
    ws = [w for w in (words or []) if str(w.get("w", "")).strip()]
    last_end = float(ws[-1]["e"]) if ws else 0.0
    duration = float(max(duration or 0.0, last_end, 1.0))
    if not ws:
        return [{"start": 0.0, "end": duration, "words": [], "line": 0}]

    n = min(scene_count_for_duration(duration, sec_per_scene), len(ws))
    cuts: List[int] = []
    last = 0
    for k in range(1, n):
        target = duration * k / n
        lo, hi = last + 1, len(ws) - (n - k)
        best_i, best_score = lo, float("inf")
        for i in range(lo, hi + 1):
            prev, cur = ws[i - 1], ws[i]
            gap = max(0.0, float(cur["s"]) - float(prev["e"]))
            score = abs(float(cur["s"]) - target) - 0.9 * min(gap, 0.8)
            if cur.get("c") != prev.get("c"):
                score -= 0.6
            if re.search(r"[.!?;:,…]$", str(prev["w"])):
                score -= 0.35
            if score < best_score:
                best_i, best_score = i, score
        cuts.append(best_i)
        last = best_i

    bounds = [0] + cuts + [len(ws)]
    segs: List[Dict[str, Any]] = []
    for j in range(len(bounds) - 1):
        a, b = bounds[j], bounds[j + 1]
        chunk = ws[a:b]
        start = 0.0 if j == 0 else compute_jcut_cut_time(float(ws[a - 1]["e"]), float(ws[a]["s"]))
        line = Counter(int(w.get("c", 0) or 0) for w in chunk).most_common(1)[0][0]
        segs.append({"start": round(start, 3), "words": chunk, "line": line})
    for j, s in enumerate(segs):
        s["end"] = segs[j + 1]["start"] if j + 1 < len(segs) else round(duration, 3)
    return segs


_MINIMAL_ICON_BGS: Set[str] = {
    "bg_dark_void",
    "bg_night_stars",
    "bg_cosmic_stars",
    "bg_dawn_horizon",
    "bg_desert_dunes",
    "bg_mountain_mist",
    "bg_snow_night",
    "bg_storm_clouds",
}


def _sig(skill_id: str, params: Dict[str, Any]) -> str:
    return skill_id + "|" + "|".join(f"{k}={params[k]}" for k in sorted(params))


def _choose(
    pool: Sequence[Dict[str, Any]],
    tags: Set[str],
    used_in_video: Set[str],
    recent: Sequence[str],
    used_sigs: Set[str],
    filters: Sequence[Callable[[Dict[str, Any]], bool]],
    avoid_id: Optional[str] = None,
    boost_tags: Optional[Set[str]] = None,
    scene_tokens: Optional[Set[str]] = None,
    prefer_elmalili: bool = False,
    preferred_categories: Optional[Set[str]] = None,
    preferred_intensity: Optional[float] = None,
    preferred_tod: Optional[str] = None,
    katalog_boosts: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Yükseltme #105 (Sinema Yönetmeni Semantik Seçici):
    - Etiket örtüşmesinin yanında sahne metnindeki Türkçe kökleri doğrudan motorun adı ve tefsir açıklamasıyla eşleştirir.
    - 6 katmanlı Elmalılı sinema sahnelerine (`bg_elmalili_*`) tematik uyum olduğunda öncelik verir.
    - Katalog BM25 FTS5 + kural skorundan gelen varlıklara hedefli semantik destek (`katalog_boosts`) ekler.
    - Film perdesi (açılış/gelişme/zirve) kategori ritmini korur ve aşırı rastgeleliği (1.8 -> 0.55) daraltır.
    """
    cands: List[Dict[str, Any]] = []
    for f in filters:
        cands = [s for s in pool if s["id"] not in used_in_video and f(s)]
        if cands:
            break
    if not cands:
        for f in filters:
            cands = [s for s in pool if s["id"] != avoid_id and f(s)]
            if cands:
                break
    if not cands:
        cands = [s for s in pool if s["id"] != avoid_id] or list(pool)

    rc = Counter(recent)
    b_tags = boost_tags or set()
    toks = {t for t in (scene_tokens or set()) if len(t) >= 4}
    pref_cats = preferred_categories or set()
    k_boost = katalog_boosts or {}

    def score(s: Dict[str, Any]) -> float:
        s_tags = set(s.get("tags", []))
        tag_hits = len(tags & s_tags)
        desc_bonus = 0.0
        if toks:
            hay = _norm(f"{s.get('name', '')} {s.get('description', '')}")
            stem_hits = sum(1 for tok in toks if tok[:5] in hay)
            desc_bonus = min(4.8, stem_hits * 1.15)
        elmalili_bonus = 0.0
        if prefer_elmalili and str(s.get("id", "")).startswith("bg_elmalili_"):
            elmalili_bonus = 1.1 if (tag_hits > 0 or desc_bonus >= 1.15) else 0.35
        cat_bonus = 0.55 if (pref_cats and s.get("category") in pref_cats) else 0.0
        return (
            2.4 * tag_hits
            + desc_bonus
            + elmalili_bonus
            + cat_bonus
            + float(k_boost.get(str(s.get("id", "")), 0.0))
            + 0.85 * len(b_tags & s_tags)
            - 0.85 * rc.get(s["id"], 0)
            + _rng.uniform(0.0, 0.55)
        )

    skill = max(cands, key=score)
    combos = variant_combos(skill)
    fresh = [c for c in combos if _sig(skill["id"], c) not in used_sigs]
    cand_combos = fresh or combos
    if preferred_intensity is not None:
        fresh_int = [
            c for c in fresh
            if isinstance(c.get("intensity"), (int, float))
            and abs(float(c["intensity"]) - float(preferred_intensity)) < 0.05
        ]
        all_int = [
            c for c in combos
            if isinstance(c.get("intensity"), (int, float))
            and abs(float(c["intensity"]) - float(preferred_intensity)) < 0.05
        ]
        if fresh_int:
            cand_combos = fresh_int
        elif all_int:
            cand_combos = all_int
    if preferred_intensity is not None or preferred_tod is not None:
        def _combo_score(c: Dict[str, Any]) -> float:
            s = 0.0
            if preferred_intensity is not None and isinstance(c.get("intensity"), (int, float)):
                s += 2.0 - abs(float(c["intensity"]) - float(preferred_intensity))
            if preferred_tod and c.get("timeOfDay") == preferred_tod:
                s += 1.5
            return s
        best_c = max(_combo_score(c) for c in cand_combos)
        cand_combos = [c for c in cand_combos if _combo_score(c) >= best_c - 1e-6]
    params = _rng.choice(cand_combos)
    sig = _sig(skill["id"], params)
    used_sigs.add(sig)
    return {"skill": skill, "params": params, "signature": sig}


def _select_emotional_transition(
    scene_index: int,
    total_scenes: int,
    editor_role: str,
    tags: Set[str],
    used_tr: Set[str],
    prev_tr: Optional[str],
    katalog_hint: str = "",
) -> str:
    """
    Yükseltme #105 + K-08 (Duygu & Ritim Odaklı Sinema Geçiş Koreografisi):
    Rastgele geçiş ruleti yerine sahnenin dramatik rolüne (açılış, âyet/hadis, soru gerilimi, şafak/rahmet, final)
    en uygun 35mm sinematik geçişi seçer; katalog önerisi bu duygusal havuzdaysa önceliklendirir.
    """
    if scene_index == 0:
        return "crossfade"

    if editor_role == "SACRED_QUOTE":
        preferred = ["mihrab_arch_reveal", "flash_gold", "octagram_iris", "shimmer_dissolve", "flash_white_nur", "iris_open"]
    elif editor_role == "FINALE_SEAL":
        preferred = ["flash_white_nur", "flash_gold", "shimmer_dissolve", "vignette_bloom", "crossfade"]
    elif editor_role == "QUESTION_TENSION":
        preferred = ["vignette_bloom", "blur_in", "depth_drop", "iris_close_reopen", "ink_bleed_reveal"]
    elif tags & {"dawn", "hope", "mercy", "paradise", "light", "glad_tidings", "forgiveness"}:
        preferred = ["flash_gold", "film_burn_warm", "shimmer_dissolve", "flash_emerald", "iris_open", "crossfade"]
    elif tags & {"mekke", "medina", "kaaba", "mosque", "qibla", "prayer", "hajj"}:
        preferred = ["mihrab_arch_reveal", "curtain_split", "octagram_iris", "film_burn_warm", "crossfade"]
    else:
        preferred = [
            "crossfade", "blur_in", "shimmer_dissolve", "vignette_bloom",
            "film_burn_warm", "ink_bleed_reveal", "depth_drop", "iris_open",
            "curtain_split", "flash_emerald", "flash_gold", "octagram_iris",
        ]

    tr_opts = [t for t in preferred if t not in used_tr and t != prev_tr]
    if katalog_hint and katalog_hint in tr_opts:
        return katalog_hint
    # Yükseltme #159: Uzun filmlerde mekanik slayt süpürmelerine (wipe_*/slide_*) düşmeden önce saf optik/irîs/ışık havuzunu önceliklendir, sonra uzun video benzersizliği için tüm havuzu aç
    optical_cinema_pool = (
        "crossfade", "blur_in", "shimmer_dissolve", "vignette_bloom",
        "film_burn_warm", "ink_bleed_reveal", "depth_drop", "iris_open",
        "iris_close_reopen", "flash_gold", "flash_white_nur", "flash_emerald",
        "mihrab_arch_reveal", "octagram_iris", "curtain_split", "split_top_bottom",
    )
    extended_pool = optical_cinema_pool + (
        "zoom_in", "zoom_out", "slide_up", "slide_down",
        "slide_left", "slide_right", "wipe_right", "wipe_left",
        "wipe_up", "wipe_down", "diagonal_wipe_ne", "diagonal_wipe_sw",
    )
    if not tr_opts:
        tr_opts = [t for t in optical_cinema_pool if t not in used_tr and t != prev_tr]
        if katalog_hint and katalog_hint in tr_opts and editor_role != "SACRED_QUOTE":
            return katalog_hint
    if not tr_opts:
        tr_opts = [t for t in extended_pool if t not in used_tr and t != prev_tr]
    if not tr_opts:
        tr_opts = [t for t in preferred if t != prev_tr] or [t for t in extended_pool if t != prev_tr] or ["crossfade"]
    return tr_opts[0] if len(tr_opts) == 1 else _rng.choice(tr_opts[:3])


def _compact_katalog_recipe(
    text: str,
    topic: str,
    used_fams: Set[str],
    is_quote: bool,
    *,
    allow_melodic: bool = False,
    excluded_sfx_ids: Optional[Set[str]] = None,
    quote_info: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """FTS5 katalog servisinden sahneye özel arkaplan/metin/kamera/3-katman ses rehberi üretir."""
    import os
    import sqlite3
    from core.katalog_service import DEFAULT_KATALOG_DB_PATH, resolve_production_kit

    if not os.path.isfile(DEFAULT_KATALOG_DB_PATH):
        return None
    try:
        qinfo = quote_info or {}
        surah_no = qinfo.get("surahNo")
        ayah_no = qinfo.get("ayahNo")
        clean_line = (text or "").strip()
        topic_verse_ref = None
        if topic and not (surah_no and ayah_no):
            try:
                from core.quran_verse_service import parse_verse_ref
                topic_verse_ref = parse_verse_ref(topic)
            except Exception:
                topic_verse_ref = None

        if surah_no and ayah_no:
            query = f"{surah_no}:{ayah_no} {clean_line}".strip()
        elif topic_verse_ref:
            query = f"{topic_verse_ref[0]}:{topic_verse_ref[1]} {clean_line}".strip()
        elif len(clean_line.split()) >= 5:
            # Zengin Siyer/hikmet cümlesinde `topic` (ör. 571) sonradan gelen Hira/Kisrâ sahnelerini gölgelemesin
            query = clean_line
        else:
            query = f"{topic} {clean_line}".strip() if topic else clean_line
        kit = resolve_production_kit(
            query,
            limit_per_type=4,
            allow_melodic=allow_melodic,
            excluded_renderer_families=used_fams,
            excluded_sfx_ids=excluded_sfx_ids,
            require_quote_mode=is_quote,
            include_verse_details=False,
        )
        rec = kit.get("recipe") or {}
        bg_cands = kit.get("candidates", {}).get("bg") or ([rec["bg"]] if rec.get("bg") else [])
        bg_boosts: Dict[str, float] = {}
        for rank, cand in enumerate(bg_cands[:3]):
            if cand and cand.get("id"):
                bg_boosts[str(cand["id"])] = max(bg_boosts.get(str(cand["id"]), 0.0), 3.4 - rank * 1.1)
        tx_cands = kit.get("candidates", {}).get("text") or ([rec["text"]] if rec.get("text") else [])
        tx_boosts: Dict[str, float] = {}
        for rank, cand in enumerate(tx_cands[:3]):
            if cand and cand.get("id"):
                tx_boosts[str(cand["id"])] = max(tx_boosts.get(str(cand["id"]), 0.0), 1.8 - rank * 0.5)

        sfx_layers: Dict[str, Optional[Dict[str, Any]]] = {}
        for role in ("zemin", "gecis", "vurgu"):
            item = (rec.get("sfx") or {}).get(role)
            if not item:
                sfx_layers[role] = None
                continue
            sd = item.get("sfx_detay") or {}
            sfx_layers[role] = {
                "id": item["id"],
                "ad": item["ad"],
                "dosya_yolu": item.get("dosya_yolu", ""),
                "disk_yolu": item.get("disk_yolu", ""),
                "ses_tipi": sd.get("ses_tipi", ""),
                "sure_sn": sd.get("sure_sn", 0.0),
                "dongu": bool(sd.get("dongu", False)),
                "onerilen_fader_db": sd.get("onerilen_fader_db", -18.0),
                "melodisiz_uygun": int(item.get("melodisiz_uygun", 1)),
            }

        sel_bg = rec.get("bg") or {}
        sel_tr = rec.get("transition") or {}
        sel_pt = rec.get("particle") or {}
        sel_cam = rec.get("camera") or {}
        sel_st = rec.get("style") or {}
        return {
            "bgId": sel_bg.get("id", ""),
            "bgQuality": sel_bg.get("kalite_sinifi", ""),
            "rendererFamily": sel_bg.get("renderer_ailesi", ""),
            "transitionMode": sel_tr.get("runtime_id", ""),
            "particleMode": sel_pt.get("runtime_id", ""),
            "cameraMode": sel_cam.get("runtime_id", ""),
            "styleId": sel_st.get("runtime_id", ""),
            "suppressedAnim": rec.get("anim") is None,
            "animSuppressedReason": rec.get("anim_suppressed_reason", ""),
            "inferredTags": kit.get("inferred_tags") or [],
            "waterContext": bool(kit.get("water_context", False)),
            "rulesApplied": kit.get("rules_applied") or [],
            "voiceLock": kit.get("voice_lock") or {},
            "bgBoosts": bg_boosts,
            "txBoosts": tx_boosts,
            "sfxLayers": sfx_layers,
        }
    except (FileNotFoundError, sqlite3.Error, OSError):
        return None


def compose_scene_plan(
    segments: Sequence[Dict[str, Any]],
    seg_quotes: Sequence[Dict[str, Any]],
    reg: Dict[str, Any],
    narration_style: Optional[Dict[str, Any]] = None,
    topic: str = "",
    use_katalog: bool = True,
) -> List[Dict[str, Any]]:
    total = len(segments)
    used_bg_sigs = set(reg.get("used_bg_sigs", []))
    used_an_sigs = set(reg.get("used_anim_sigs", []))
    used_tx_sigs = set(reg.get("used_text_sigs", []))
    recent_bg = list(reg.get("recent_bg", []))[-60:]
    recent_an = list(reg.get("recent_anim", []))[-60:]
    recent_tx = list(reg.get("recent_text", []))[-60:]
    style_boost_tags = set((narration_style or {}).get("preferred_tags") or [])

    v_bg: Set[str] = set()
    v_bg_families: Set[str] = set()
    v_an: Set[str] = set()
    v_tx: Set[str] = set()
    v_tr: Set[str] = set()
    v_cue_sfx: Set[str] = set()
    v_zemin_history: List[str] = []
    v_zemin_counts: Counter = Counter()
    cat_counts: Counter = Counter()
    prev = {"bg": None, "an": None, "tx": None, "tx_cat": None, "tr": None}
    plan: List[Dict[str, Any]] = []

    for i, seg in enumerate(segments):
        text = seg.get("text", "")
        q = seg_quotes[i]
        tags = extract_tags(text)
        scene_tokens = set(re.findall(r"[a-zçğıöşüâîû']+", _norm(text)))
        if q.get("isQuote"):
            tags.add("hadith" if q.get("quoteType") == "hadith" else "verse")
        n_words = len(seg.get("words") or []) or len(text.split())

        if q.get("isQuote"):
            editor_role = "SACRED_QUOTE"
        elif i == 0:
            editor_role = "HOOK_OPENING"
        elif i == total - 1 and total > 2:
            editor_role = "FINALE_SEAL"
        elif "?" in text:
            editor_role = "QUESTION_TENSION"
        else:
            editor_role = "DEEP_CONTEMPLATION"

        # 3-Perdeli Film Kategori Ritim Önerisi (Siyer & Mekke-Medine + Kozmos/Mimari/Soyut tüm 11 kategori dahil)
        arc_ratio = i / max(1, total - 1)
        is_sacred_place = bool(tags & {"mekke", "medina", "kaaba", "hajj", "qibla", "safa", "merve", "city"}) or bool(
            scene_tokens & {"mekke", "medine", "kâbe", "kabe", "hira", "hicret", "peygamber", "efendimiz", "siyer"}
        )
        if is_sacred_place:
            pref_bg_cats = {"MEKKE_MEDINE", "SIYER_MEKAN", "TARIH_MEKANI", "MIMARI"}
        elif editor_role == "SACRED_QUOTE":
            pref_bg_cats = {"MIMARI", "KOZMOS", "MEKKE_MEDINE", "ATMOSFER_SOYUT"}
        elif arc_ratio < 0.28:
            pref_bg_cats = {"KOZMOS", "KOZMOS_DERIN", "GOKYUZU", "DOGA", "SIYER_MEKAN"}
        elif arc_ratio > 0.75:
            pref_bg_cats = {"KOZMOS", "GOKYUZU", "MIMARI", "ATMOSFER_SOYUT"}
        else:
            pref_bg_cats = {"MIMARI", "DOGA", "SU", "IC_MEKAN", "TARIH_MEKANI", "KOZMOS"}

        any_f: Callable[[Dict[str, Any]], bool] = lambda s: True
        sugg_bg = str(q.get("suggestedBg") or "").strip()
        place_pool = resolve_place_theme_pool(text)
        place_pool_set = set(place_pool)
        allow_water = _text_mentions_water(text)
        theme_safe_f: Callable[[Dict[str, Any]], bool] = (
            lambda s, txt=text, aw=allow_water: not _is_offtheme_background(s, txt, aw)
        )
        future_reserved = {
            str(seg_quotes[j].get("suggestedBg") or "").strip()
            for j in range(i + 1, total)
            if str(seg_quotes[j].get("suggestedBg") or "").strip()
        } - ({sugg_bg} if sugg_bg else set())
        unreserved_f: Callable[[Dict[str, Any]], bool] = lambda s, res=future_reserved: s["id"] not in res
        family_fresh_f: Callable[[Dict[str, Any]], bool] = (
            lambda s, used_fams=v_bg_families: visual_renderer_family(s["id"]) not in used_fams
        )
        bg_filters: List[Callable[[Dict[str, Any]], bool]] = []
        if sugg_bg:
            bg_filters.append(lambda s, sid=sugg_bg, ff=family_fresh_f: s["id"] == sid and ff(s))
        if place_pool_set:
            bg_filters.append(lambda s, pset=place_pool_set, res=future_reserved, tf=theme_safe_f, ff=family_fresh_f: s["id"] in pset and s["id"] not in res and tf(s) and ff(s))
            bg_filters.append(lambda s, pset=place_pool_set, tf=theme_safe_f, ff=family_fresh_f: s["id"] in pset and tf(s) and ff(s))
        if future_reserved:
            bg_filters.append(lambda s, res=future_reserved, tf=theme_safe_f, ff=family_fresh_f: s["id"] not in res and tf(s) and ff(s))
        bg_filters.append(lambda s, tf=theme_safe_f, ff=family_fresh_f: tf(s) and ff(s))
        if sugg_bg:
            bg_filters.append(lambda s, sid=sugg_bg: s["id"] == sid)
        if place_pool_set:
            bg_filters.append(lambda s, pset=place_pool_set, res=future_reserved, tf=theme_safe_f: s["id"] in pset and s["id"] not in res and tf(s))
            bg_filters.append(lambda s, pset=place_pool_set, tf=theme_safe_f: s["id"] in pset and tf(s))
        if future_reserved:
            bg_filters.append(lambda s, res=future_reserved, tf=theme_safe_f: s["id"] not in res and tf(s))
            bg_filters.append(unreserved_f)
        bg_filters.append(theme_safe_f)
        bg_filters.append(any_f)

        scene_excl_sfx = (
            set(v_cue_sfx)
            | set(v_zemin_history[-14:])
            | {zid for zid, cnt in v_zemin_counts.items() if cnt >= 2}
        )
        kr = (
            _compact_katalog_recipe(
                text,
                topic,
                v_bg_families,
                bool(q.get("isQuote")),
                excluded_sfx_ids=scene_excl_sfx,
                quote_info=q,
            )
            if use_katalog
            else None
        )
        if kr:
            sfx_d = kr.get("sfxLayers") or {}
            z_item = sfx_d.get("zemin")
            if z_item and z_item.get("id"):
                z_id = str(z_item["id"])
                v_zemin_history.append(z_id)
                v_zemin_counts[z_id] += 1
            for rk in ("gecis", "vurgu"):
                r_item = sfx_d.get(rk)
                if r_item and r_item.get("id"):
                    v_cue_sfx.add(str(r_item["id"]))
        kr_bg_boosts = dict((kr or {}).get("bgBoosts") or {})
        for rank_p, pid in enumerate(place_pool[:3]):
            kr_bg_boosts[pid] = max(kr_bg_boosts.get(pid, 0.0), (18.0, 8.0, 3.0)[rank_p])
        kr_tx_boosts = (kr or {}).get("txBoosts") or {}

        # Yükseltme #161 + Sinema Görevi #3: Gerilim/imtihan sahnelerinde karanlık-kontrast dramaturjisini güçlendir;
        # Siyer / Kutsal Mekân sahnelerinde özel mekân havuzu Elmalılı genel bonusu tarafından ezilmesin
        is_siyer_style = str((narration_style or {}).get("id") or "") == "siyer_destani"
        use_elmalili_pref = not (place_pool_set or is_sacred_place or is_siyer_style)
        pref_int = 1.25 if editor_role in {"HOOK_OPENING", "SACRED_QUOTE", "FINALE_SEAL", "QUESTION_TENSION"} else 1.0
        pref_tod = (
            "dawn" if editor_role == "FINALE_SEAL"
            else ("night" if editor_role in {"HOOK_OPENING", "QUESTION_TENSION"} else None)
        )
        bg = _choose(
            BACKGROUND_SKILLS, tags, v_bg, recent_bg, used_bg_sigs, bg_filters, prev["bg"],
            boost_tags=style_boost_tags, scene_tokens=scene_tokens,
            prefer_elmalili=use_elmalili_pref, preferred_categories=pref_bg_cats,
            preferred_intensity=pref_int, preferred_tod=pref_tod,
            katalog_boosts=kr_bg_boosts,
        )
        an = _choose(
            ANIMATION_SKILLS, tags, v_an, recent_an, used_an_sigs, [any_f], prev["an"],
            boost_tags=style_boost_tags, scene_tokens=scene_tokens,
        )

        def role_ok(s: Dict[str, Any]) -> bool:
            roles = s.get("roles", ["body"])
            if q.get("isQuote"):
                return "quote" in roles
            if i == 0:
                return "hook" in roles
            if i == total - 1 and total > 2:
                return "finale" in roles
            return "body" in roles

        def limit_ok(s: Dict[str, Any]) -> bool:
            lim = TEXT_CATEGORY_LIMITS.get(s["category"])
            return lim is None or cat_counts[s["category"]] < lim

        def words_ok(s: Dict[str, Any]) -> bool:
            return n_words >= int(s.get("minWords", 1))

        strict = lambda s: role_ok(s) and limit_ok(s) and words_ok(s) and s["category"] != prev["tx_cat"]
        relaxed = lambda s: role_ok(s) and limit_ok(s) and words_ok(s)
        loose = lambda s: limit_ok(s) and words_ok(s) and s["category"] != prev["tx_cat"]
        # Sinematik kurgu filtresi (Yükseltme #170: kutusuz 4B EDITORYAL motorları da dâhil ederek çeşitliliği artır; PowerPoint INFOGRAFIK/KINETIK kutuları hariç tutulur)
        _filmic_cats = {"ZARIF", "SIIRSEL", "YAZIM", "EDITORYAL"}
        _filmic_engines = {
            "word_fade_rise", "blur_reveal", "cinematic_letterbox", "split_mask_reveal",
            "spotlight_focus", "sufi_whirl_fade", "whisper_glow_pulse", "gold_etch_script",
            "ink_wash_brush", "calligraphy_ink_reveal", "staggered_poetry", "breath_sync_lines",
            "vertical_couplet", "editorial_lower_third", "karaoke_gold_line",
        }
        is_filmic_tx = lambda s: (s["category"] in _filmic_cats or s.get("engine") in _filmic_engines) and s["category"] not in {"INFOGRAFIK", "KINETIK"}
        filmic_strict = lambda s: is_filmic_tx(s) and strict(s)
        filmic_relaxed = lambda s: is_filmic_tx(s) and relaxed(s)
        if q.get("isQuote") and q.get("quoteType") == "verse" and q.get("arabicText"):
            is_arabic_ayet = lambda s: s["engine"].startswith("ayet_") and s["engine"] != "ayet_window"
            ayet_strict = lambda s: is_arabic_ayet(s) and limit_ok(s) and words_ok(s) and s["id"] != prev["tx"]
            ayet_relaxed = lambda s: is_arabic_ayet(s) and words_ok(s)
            tx_filters = [ayet_strict, ayet_relaxed, strict, relaxed, loose]
        elif q.get("isQuote") and q.get("quoteType") == "hadith":
            is_hadith_tx = lambda s: s["engine"] in ("hadis_green_crescent_card", "hadis_window", "glass_card_quote", "parchment_scroll")
            hadis_strict = lambda s: is_hadith_tx(s) and limit_ok(s) and words_ok(s) and s["id"] != prev["tx"]
            hadis_relaxed = lambda s: is_hadith_tx(s) and words_ok(s)
            tx_filters = [hadis_strict, hadis_relaxed, strict, relaxed, loose]
        else:
            tx_filters = [filmic_strict, filmic_relaxed, strict, relaxed, loose]
        tx = _choose(
            TEXT_SKILLS, tags, v_tx, recent_tx, used_tx_sigs, tx_filters, prev["tx"],
            katalog_boosts=kr_tx_boosts,
        )

        # Yükseltme #105 + K-08: Duygu & dramatik role göre sinematik geçiş koreografisi (duygusal havuz içinde katalog önerisini önceliklendir)
        kr_tr = str((kr or {}).get("transitionMode") or "")
        tr = _select_emotional_transition(
            i, total, editor_role, tags, v_tr, prev["tr"], katalog_hint=kr_tr
        )
        v_tr.add(tr)

        for chosen, vset, recent, key in ((bg, v_bg, recent_bg, "bg"), (an, v_an, recent_an, "an"), (tx, v_tx, recent_tx, "tx")):
            vset.add(chosen["skill"]["id"])
            recent.append(chosen["skill"]["id"])
            prev[key] = chosen["skill"]["id"]
        chosen_fam = visual_renderer_family(bg["skill"]["id"])
        v_bg_families.add(chosen_fam)
        if kr:
            kr["selectedBgId"] = bg["skill"]["id"]
            kr["rendererFamily"] = chosen_fam
            if bg["skill"]["id"] not in _MINIMAL_ICON_BGS:
                kr["suppressedAnim"] = True
        cat_counts[tx["skill"]["category"]] += 1
        prev["tx_cat"] = tx["skill"]["category"]
        prev["tr"] = tr

        seg_dur = round(float(seg.get("end", 4.0)) - float(seg.get("start", 0.0)), 2)

        tag_label = ", ".join(sorted(tags)) if tags else "genel tefekkür"
        editor_decision = (
            f"Uzman Kurgu Ajanı [{seg_dur:.1f}sn · {editor_role}]: "
            f"Tema ({tag_label}) -> {bg['skill']['name']} + {an['skill']['name']} + {tx['skill']['name']}"
        )

        plan.append({
            "background": bg,
            "animation": an,
            "text": tx,
            "transition": tr,
            "tags": sorted(tags),
            "editorRole": editor_role,
            "editorDecision": editor_decision,
            "katalogRecipe": kr,
        })

    reg["used_bg_sigs"] = list(used_bg_sigs)[-3000:]
    reg["used_anim_sigs"] = list(used_an_sigs)[-3000:]
    reg["used_text_sigs"] = list(used_tx_sigs)[-3000:]
    reg["recent_bg"] = recent_bg[-60:]
    reg["recent_anim"] = recent_an[-60:]
    reg["recent_text"] = recent_tx[-60:]
    return plan
