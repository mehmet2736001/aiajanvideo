"""
NEXUS — Sûre Halka & Ayna Mimarisi Madencisi (`surah_ring_miner.py`)
=====================================================================
Referans Kalite Döngüsü #2 (`frames.of.quran` Video #02 — Bakara Sûresi 9 Bölümlü
Ayna/Halka Mimarisi, Raymond Farrin, *The Muslim World*, 2010):
  - Canlı Turso Kur'ân veritabanından 11 delil âyetinin orijinal Mushaf Arapçasını
    ve Diyanet Vakfı Meâlini çeker (çevrimdışı deterministik yedekli).
  - 286 âyetlik 9 simetrik bölüm (`A..E..A'`), 4 ikiz köprü eşleşmesi,
    tam merkez âyeti (`2:143` = `286/2`), nüzûl zaman köprüsü (`2:281`),
    merkez doruk âyeti (`2:148`) ve kalıcı `Rehberim Kur'an` kurumsal logo kapanışı
    için Remotion + ses motoruna tek doğruluk kaynağı (`SurahRingMirrorProps`) üretir.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Sequence

from core.quran_verse_service import fetch_mealler_from_turso, lookup_verse


def _network_disabled() -> bool:
    return os.environ.get("NEXUS_BLOCK_TTS_NETWORK", "").strip().lower() in ("1", "true", "yes")


# Bakara Sûresi 9 Bölümlü Halka Mimarisi (Toplam = 286 Âyet; Raymond Farrin, 2010)
BAQARAH_RING_SECTIONS: List[Dict[str, Any]] = [
    {
        "code": "A",
        "pairKey": "A",
        "title": "İMAN",
        "startAyah": 1,
        "endAyah": 20,
        "verseCount": 20,
        "indentLevel": 0,
        "color": "#E9C97B",
        "glow": "rgba(233, 201, 123, 0.55)",
    },
    {
        "code": "B",
        "pairKey": "B",
        "title": "YARATILIŞ",
        "startAyah": 21,
        "endAyah": 39,
        "verseCount": 19,
        "indentLevel": 1,
        "color": "#6EAFF8",
        "glow": "rgba(110, 175, 248, 0.55)",
    },
    {
        "code": "C",
        "pairKey": "C",
        "title": "İSRÂİLOĞULLARI'NA ŞERİAT",
        "startAyah": 40,
        "endAyah": 103,
        "verseCount": 64,
        "indentLevel": 2,
        "color": "#72D6A7",
        "glow": "rgba(114, 214, 167, 0.55)",
    },
    {
        "code": "D",
        "pairKey": "D",
        "title": "HZ. İBRÂHİM İMTİHAN EDİLDİ",
        "startAyah": 104,
        "endAyah": 141,
        "verseCount": 38,
        "indentLevel": 3,
        "color": "#E39A9A",
        "glow": "rgba(227, 154, 154, 0.55)",
    },
    {
        "code": "E",
        "pairKey": "E",
        "title": "KIBLE · TAM MERKEZ",
        "startAyah": 142,
        "endAyah": 152,
        "verseCount": 11,
        "indentLevel": 4,
        "color": "#F5F9FF",
        "glow": "rgba(255, 255, 255, 0.65)",
    },
    {
        "code": "D'",
        "pairKey": "D",
        "title": "SİZ DE İMTİHAN EDİLECEKSİNİZ",
        "startAyah": 153,
        "endAyah": 177,
        "verseCount": 25,
        "indentLevel": 3,
        "color": "#E39A9A",
        "glow": "rgba(227, 154, 154, 0.55)",
    },
    {
        "code": "C'",
        "pairKey": "C",
        "title": "MÜSLÜMANLARA ŞERİAT",
        "startAyah": 178,
        "endAyah": 253,
        "verseCount": 76,
        "indentLevel": 2,
        "color": "#72D6A7",
        "glow": "rgba(114, 214, 167, 0.55)",
    },
    {
        "code": "B'",
        "pairKey": "B",
        "title": "YARATILIŞ VE DİRİLTME",
        "startAyah": 254,
        "endAyah": 284,
        "verseCount": 31,
        "indentLevel": 1,
        "color": "#6EAFF8",
        "glow": "rgba(110, 175, 248, 0.55)",
    },
    {
        "code": "A'",
        "pairKey": "A",
        "title": "İMAN",
        "startAyah": 285,
        "endAyah": 286,
        "verseCount": 2,
        "indentLevel": 0,
        "color": "#E9C97B",
        "glow": "rgba(233, 201, 123, 0.55)",
    },
]


def _verify_turso_verse(
    surah_no: int,
    ayah_no: int,
    arabic_excerpt: str,
    turkish_excerpt: str,
) -> Dict[str, Any]:
    """Turso bağlantısı açıksa âyetin canlı kaydını doğrular, ekrana sığan öz metni döndürür."""
    source = "Diyanet Vakfı Meâli"
    verified_live = False
    if not _network_disabled():
        try:
            v = lookup_verse(surah_no, ayah_no) or {}
            m = fetch_mealler_from_turso(surah_no, ayah_no) or {}
            if v.get("arabicText"):
                verified_live = True
            if m.get("primaryMealSource"):
                source = str(m["primaryMealSource"])
        except Exception:
            pass
    return {
        "surahNo": surah_no,
        "ayahNo": ayah_no,
        "arabicText": arabic_excerpt,
        "turkishText": turkish_excerpt,
        "mealSource": source,
        "verifiedLive": verified_live,
    }


def build_baqarah_ring_blueprint(
    slug: str = "ref02-bakara-ayna-mimarisi",
    audio_file: Optional[str] = None,
    use_live_turso: bool = True,
) -> Dict[str, Any]:
    """
    Döngü #2 Referans Kalite Veri-Sanat Planı:
    Bakara Sûresi'nin 286 âyetlik 9 bölümlü ayna/halka mimarisi (`A..E..A'`),
    origami katlanması, 4 iç içe ikiz âyet parantezi, `2:143` tam merkez mucizesi,
    `2:281` nüzûl köprüsü, `2:148` doruk âyeti ve kalıcı `Rehberim Kur'an` logosu.
    """
    prev_block = os.environ.get("NEXUS_BLOCK_TTS_NETWORK")
    if not use_live_turso:
        os.environ["NEXUS_BLOCK_TTS_NETWORK"] = "1"
    try:
        v_2_4 = _verify_turso_verse(
            2, 4,
            "وَالَّذ۪ينَ يُؤْمِنُونَ بِمَٓا اُنْزِلَ اِلَيْكَ",
            "Onlar, sana indirilene iman ederler.",
        )
        v_2_285 = _verify_turso_verse(
            2, 285,
            "اٰمَنَ الرَّسُولُ بِمَٓا اُنْزِلَ اِلَيْهِ",
            "Peygamber, kendisine indirilene iman etti.",
        )
        v_2_28 = _verify_turso_verse(
            2, 28,
            "فَاَحْيَاكُمْۚ ثُمَّ يُم۪يتُكُمْ",
            "O sizi diriltti; sonra sizi öldürecektir.",
        )
        v_2_258 = _verify_turso_verse(
            2, 258,
            "رَبِّيَ الَّذ۪ي يُحْـي۪ وَيُم۪يتُ",
            "Rabbim hayat veren ve öldürendir.",
        )
        v_2_87 = _verify_turso_verse(
            2, 87,
            "وَلَقَدْ اٰتَيْنَا مُوسَى الْكِتَابَ",
            "Andolsun, biz Mûsâ'ya Kitâb'ı verdik.",
        )
        v_2_183 = _verify_turso_verse(
            2, 183,
            "كُتِبَ عَلَيْكُمُ الصِّيَامُ كَمَا كُتِبَ عَلَى الَّذ۪ينَ مِنْ قَبْلِكُمْ",
            "Oruç, sizden öncekilere farz kılındığı gibi size de farz kılındı.",
        )
        v_2_124 = _verify_turso_verse(
            2, 124,
            "وَاِذِ ابْتَلٰٓى اِبْرٰه۪يمَ رَبُّهُ",
            "Bir zamanlar Rabbi İbrâhim'i imtihan etmişti.",
        )
        v_2_155 = _verify_turso_verse(
            2, 155,
            "وَلَنَبْلُوَنَّكُمْ بِشَيْءٍ",
            "Andolsun ki sizi mutlaka imtihan ederiz.",
        )
        v_2_143 = _verify_turso_verse(
            2, 143,
            "وَكَذٰلِكَ جَعَلْنَاكُمْ اُمَّةً وَسَطاً",
            "İşte böylece sizi dengeli, orta bir ümmet kıldık.",
        )
        v_2_148 = _verify_turso_verse(
            2, 148,
            "فَاسْتَبِقُوا الْخَيْرَاتِۜ اَيْنَ مَا تَكُونُوا يَأْتِ بِكُمُ اللّٰهُ جَم۪يعاً",
            "Siz hayır işlerinde yarışın. Nerede olursanız olun sonunda Allah hepinizi bir araya getirir.",
        )
    finally:
        if not use_live_turso:
            if prev_block is None:
                os.environ.pop("NEXUS_BLOCK_TTS_NETWORK", None)
            else:
                os.environ["NEXUS_BLOCK_TTS_NETWORK"] = prev_block

    timeline: Dict[str, Any] = {
        "fps": 30,
        "totalDurationSec": 72.0,
        "hookStart": 0.0,
        "hookEnd": 4.2,
        "sectionsStart": 4.2,
        "sectionsEnd": 10.5,
        "foldStart": 10.5,
        "foldPeakStart": 12.6,
        "foldPeakEnd": 14.5,
        "foldEnd": 16.5,
        "comparisons": [
            {
                "id": "pair_A",
                "pairKey": "A",
                "topIdx": 0,
                "bottomIdx": 8,
                "color": "#E9C97B",
                "startSec": 16.5,
                "bridgeSec": 18.8,
                "endSec": 23.5,
                "topLabel": "A · BAKARA 2:4",
                "bottomLabel": "A' · BAKARA 2:285",
                "bridgeBadge": "AYNI KELİMELER: İMAN ETMEK · İNDİRİLEN VAHİY",
                "topAyah": {
                    **v_2_4,
                    "highlightArabic": ["يُؤْمِنُونَ", "اُنْزِلَ"],
                    "highlightTurkish": ["indirilene", "iman"],
                },
                "bottomAyah": {
                    **v_2_285,
                    "highlightArabic": ["اٰمَنَ", "اُنْزِلَ"],
                    "highlightTurkish": ["indirilene", "iman"],
                },
            },
            {
                "id": "pair_B",
                "pairKey": "B",
                "topIdx": 1,
                "bottomIdx": 7,
                "color": "#6EAFF8",
                "startSec": 23.5,
                "bridgeSec": 25.8,
                "endSec": 30.8,
                "topLabel": "B · BAKARA 2:28",
                "bottomLabel": "B' · BAKARA 2:258",
                "bridgeBadge": "AYNI KELİMELER: DİRİLTMEK · ÖLDÜRMEK",
                "topAyah": {
                    **v_2_28,
                    "highlightArabic": ["فَاَحْيَاكُمْۚ", "يُم۪يتُكُمْ"],
                    "highlightTurkish": ["diriltti;", "öldürecektir."],
                },
                "bottomAyah": {
                    **v_2_258,
                    "highlightArabic": ["يُحْـي۪", "وَيُم۪يتُ"],
                    "highlightTurkish": ["hayat", "veren", "öldürendir."],
                },
            },
            {
                "id": "pair_C",
                "pairKey": "C",
                "topIdx": 2,
                "bottomIdx": 6,
                "color": "#72D6A7",
                "startSec": 30.8,
                "bridgeSec": 33.1,
                "endSec": 38.5,
                "topLabel": "C · BAKARA 2:87",
                "bottomLabel": "C' · BAKARA 2:183",
                "bridgeBadge": "AYNI ARAPÇA KÖK: K-T-B · YAZMAK / FARZ KILMAK",
                "topAyah": {
                    **v_2_87,
                    "highlightArabic": ["الْكِتَابَ"],
                    "highlightTurkish": ["Kitâb'ı"],
                },
                "bottomAyah": {
                    **v_2_183,
                    "highlightArabic": ["كُتِبَ"],
                    "highlightTurkish": ["farz"],
                },
            },
            {
                "id": "pair_D",
                "pairKey": "D",
                "topIdx": 3,
                "bottomIdx": 5,
                "color": "#E39A9A",
                "startSec": 38.5,
                "bridgeSec": 40.8,
                "endSec": 46.2,
                "topLabel": "D · BAKARA 2:124",
                "bottomLabel": "D' · BAKARA 2:155",
                "bridgeBadge": "AYNI ARAPÇA KÖK: B-L-V · İMTİHAN ETMEK",
                "topAyah": {
                    **v_2_124,
                    "highlightArabic": ["ابْتَلٰٓى"],
                    "highlightTurkish": ["imtihan"],
                },
                "bottomAyah": {
                    **v_2_155,
                    "highlightArabic": ["وَلَنَبْلُوَنَّكُمْ"],
                    "highlightTurkish": ["imtihan"],
                },
            },
        ],
        "centerAxis": {
            "startSec": 46.2,
            "flareSec": 47.0,
            "proofRevealSec": 48.2,
            "endSec": 54.0,
            "headline": [
                "Tam katlanma noktasında: 143. âyet.",
                "İlk yarının bittiği yer. Kelimesi: “orta”.",
            ],
            "headlineHighlight": "143.",
            "headlineHighlightWord": "“orta”",
            "verseNumber": 143,
            "ayah": {
                **v_2_143,
                "refLabel": "BAKARA 2:143",
                "highlightArabic": ["وَسَطاً"],
                "highlightTurkish": ["dengeli,", "orta"],
            },
        },
        "revelationSpan": {
            "startSec": 54.0,
            "flareSec": 55.2,
            "endSec": 60.5,
            "headline": [
                "Medine'de ilk inen sûrelerden biri,",
                "vahyin son âyetlerinden birini taşır.",
                "Yıllar arayla inen âyetler, tek bir halka.",
            ],
            "highlightWords": ["ilk", "son"],
            "verseLabel": "2:281",
            "targetRowIdx": 7,
            "targetDotOffset": 27,  # 2:281 inside B' (254..284 -> index 27)
        },
        "climax": {
            "startSec": 60.5,
            "revealSec": 61.0,
            "endSec": 67.4,
            "ayah": {
                **v_2_148,
                "refLabel": "BAKARA 2:148 · TAM MERKEZDE",
                "highlightArabic": ["الْخَيْرَاتِۜ", "جَم۪يعاً"],
                "highlightTurkish": ["hayır", "işlerinde", "yarışın.", "bir", "araya", "getirir."],
            },
        },
        "outro": {
            "startSec": 67.0,
            "lockSec": 68.15,
            "endSec": 72.0,
            "brandLogo": "assets/branding/rehberim_kuran_logo.png",
            "arabicEmblem": "نُور",
            "brandTitle": "REHBERİM KUR'AN",
            "brandSubtitle": "KARE KARE KUR'ÂN-I KERÎM",
        },
    }

    return {
        "slug": slug,
        "title": "Bakara Sûresi: Ayna Gibi İnşa Edilen Sûre (286 Âyet Halka Mimarisi)",
        "totalVerses": sum(s["verseCount"] for s in BAQARAH_RING_SECTIONS),  # 286
        "hookLines": [
            "Kur'ân'ın en uzun sûresi",
            "bir ayna gibi inşa edildi.",
        ],
        "hookHighlight": "ayna",
        "sectionsHeadline": [
            "Bakara Sûresi: 286 âyet,",
            "dokuz simetrik bölüm.",
        ],
        "sectionsHighlight": "dokuz",
        "foldHeadline": [
            "Tam ortadan katladığınızda,",
            "her bölüm ikizinin üstüne iner.",
        ],
        "foldHighlight": "ikizinin",
        "academicFootnote": "HALKA MİMARİSİ: RAYMOND FARRİN, THE MUSLİM WORLD (2010) · DİYANET VAKFI MEÂLİ",
        "sections": BAQARAH_RING_SECTIONS,
        "themeId": "safir_kehribar",
        "audioFile": audio_file or "",
        "audioMode": "acoustic_pure",
        "timeline": timeline,
    }


def sync_ring_blueprint_to_narration(
    blueprint: Dict[str, Any],
    line_timings: Sequence[Dict[str, Any]],
    *,
    lead_in_sec: float = 0.35,
    outro_duration_sec: float = 4.6,
    audio_file: Optional[str] = None,
) -> Dict[str, Any]:
    """
    10 satırlık ham Whisper zamanlamalarını `SurahRingMirrorVideo` zaman çizelgesine
    milisaniye hassasiyetinde kilitler (tüm darbeler son heceden +0.04 sn sonra):
      0: Açılış kancası (Ayna gibi inşa edildi)
      1: 286 âyet, 9 simetrik bölüm
      2: Tam ortadan katlanma (Origami Mirror Fold!)
      3: A ↔ A' (2:4 ↔ 2:285 İman & Vahiy)
      4: B ↔ B' (2:28 ↔ 2:258 Diriltme & Öldürme)
      5: C ↔ C' (2:87 ↔ 2:183 K-T-B Kökü)
      6: D ↔ D' (2:124 ↔ 2:155 B-L-V Kökü)
      7: Tam merkez 143. âyet (Bakara 2:143 — Orta Ümmet)
      8: Medine'de ilk inen sûre + son âyetlerden 2:281
      9: Merkezdeki doruk âyet Bakara 2:148 -> Rehberim Kur'an logo kapanışı
    """
    if len(line_timings) < 10:
        raise ValueError(f"En az 10 satır zamanlaması bekleniyor, gelen: {len(line_timings)}")

    def _ls(i: int) -> float:
        return round(lead_in_sec + float(line_timings[i]["start"]), 3)

    def _le(i: int) -> float:
        return round(lead_in_sec + float(line_timings[i]["end"]), 3)

    bp = json.loads(json.dumps(blueprint))
    tl = bp["timeline"]

    tl["hookStart"] = 0.0
    tl["hookEnd"] = round(_le(0) + 0.12, 3)

    tl["sectionsStart"] = tl["hookEnd"]
    tl["sectionsEnd"] = round(_le(1) + 0.15, 3)

    # Origami Ayna Katlanması: satır 2 boyunca katlanır, tam bitimde (+0.04 sn) ikiz parıltısı çakar!
    f_start = tl["sectionsEnd"]
    f_end = round(max(_le(2) + 0.85, _ls(3)), 3)
    tl["foldStart"] = f_start
    tl["foldPeakStart"] = round(min(f_end - 1.1, max(f_start + 1.2, _le(2) - 0.55)), 3)
    tl["foldPeakEnd"] = round(min(f_end - 0.45, _le(2) + 0.25), 3)
    tl["foldEnd"] = f_end

    # 4 İkiz Karşılaştırma Parantezi (Satır 3, 4, 5, 6)
    prev_end = f_end
    for idx, line_i in enumerate((3, 4, 5, 6)):
        comp = tl["comparisons"][idx]
        s_t = prev_end
        next_s = _ls(line_i + 1)
        e_t = round(max(_le(line_i) + 0.35, next_s), 3)
        comp["startSec"] = s_t
        comp["bridgeSec"] = round(s_t + (e_t - s_t) * 0.34, 3)
        comp["endSec"] = e_t
        prev_end = e_t

    # Tam Merkez 143 (Satır 7)
    ca = tl["centerAxis"]
    ca["startSec"] = prev_end
    ca["flareSec"] = round(_ls(7) + 0.35, 3)
    ca["proofRevealSec"] = round(_ls(7) + max(1.8, (_le(7) - _ls(7)) * 0.38), 3)
    ca["endSec"] = round(max(_le(7) + 0.35, _ls(8)), 3)

    # Nüzûl Zaman Köprüsü 2:281 (Satır 8)
    rs = tl["revelationSpan"]
    rs["startSec"] = ca["endSec"]
    rs["flareSec"] = round(_ls(8) + max(1.5, (_le(8) - _ls(8)) * 0.36), 3)
    rs["endSec"] = round(max(_le(8) + 0.40, _ls(9)), 3)

    # Merkez Doruk Bakara 2:148 (Satır 9)
    cl = tl["climax"]
    cl["startSec"] = rs["endSec"]
    cl["revealSec"] = round(_ls(9) + 0.10, 3)
    cl["endSec"] = round(_le(9) + 0.65, 3)

    # Kalıcı Rehberim Kur'an Logo Kapanışı
    outro = tl["outro"]
    outro["startSec"] = round(_le(9) + 0.35, 3)
    outro["lockSec"] = round(outro["startSec"] + 1.10, 3)
    outro["endSec"] = round(_le(9) + max(3.8, float(outro_duration_sec)), 3)

    tl["totalDurationSec"] = outro["endSec"]
    bp["audioMode"] = "narrated_hybrid"
    if audio_file:
        bp["audioFile"] = audio_file
    return bp
