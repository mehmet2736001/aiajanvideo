"""
NEXUS 100 Puanlık Edebî & Duygu Senaryo Denetçisi (`core/script_critic.py`)
===========================================================================
Hiç TTS / API kotası harcamadan dikey (9:16) Türkçe tefekkür senaryolarını
5 eksende (5 × 20 = 100 puan) değerlendirir:
  1. İlk 3 Sn Kanca Gücü (`hook_score`, 0-20)
  2. Somutluk & Vaazdan Uzaklık (`concreteness_score`, 0-20)
  3. Ritim Kontrastı & Kısa Çekiç Cümle (`rhythm_score`, 0-20)
  4. Prozodi, Nefes & Kelime Bütçesi (`prosody_score`, 0-20)
  5. İtikat, Kur'ânî Hassasiyet, Tekrarsızlık & Kapanış Mührü (`fidelity_score`, 0-20)

Dereceler:
  - >= 90 : USTA ANLATICI
  - 80-89 : İYİ (YAYINA HAZIR)
  - < 80  : REVİZYON GEREKLİ
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence

from core.katalog_service import contains_forbidden_figurative_terms
from core.studio_rules import find_forbidden_terms_in_text
from core.utils import fold_tr_lower

DRY_OPENER_PATTERNS = (
    "merhaba",
    "selam dostlar",
    "değerli izleyiciler",
    "kıymetli kardeşlerim",
    "bugün sizlere",
    "bu videoda",
    "islâm dininde",
    "islam dininde",
    "kur'ân-ı kerîm'de şöyle",
    "kuran'da şöyle",
)

PREACHY_PHRASES = (
    "gelin hep birlikte",
    "unutmayalım ki",
    "unutmamalıyız",
    "yapmalıyız",
    "etmeliyiz",
    "bilmeliyiz",
    "dikkat etmeliyiz",
    "kıymetli kardeşlerim",
    "değerli izleyiciler",
    "özetlemek gerekirse",
    "sonuç olarak şunu",
    "buradan anlıyoruz ki",
)

ROBOTIC_PHRASES = (
    "çınlar",
    "beyan eder",
    "şöyle tanıtır",
    "şöyle beyan",
    "önüne serer",
    "nida eder",
    "haykırır",
    "kalbe nakşeder",
    "nakşeder:",
    "fısıldar:",
    "yankılanır:",
    "tek bir ahad",
    "şeyin muhtacı",
    "muhtacı samad",
)

ABSTRACT_WORDS = frozenset({
    "hakikat", "istikamet", "gaflet", "sermaye", "mefhum", "mahiyet",
    "tefekkür", "tevekkül", "hakiki", "kat'i", "kati", "ulvi", "manevi",
    "müspet", "menfi", "idrak", "şuur", "hikmet", "bilinç",
})

CONCRETE_SENSORY_TOKENS = (
    "gece", "şafak", "sabah", "ayna", "kapı", "nefes", "göğüs", "göğsün",
    "fısıltı", "sessiz", "yıldız", "gök", "göğe", "galaksi", "kum", "buz",
    "ateş", "ışık", "karanlık", "yastık", "yüz", "kalp", "kalb", "utanç",
    "gözyaşı", "bekleyiş", "yol", "omuz", "ekran", "dil", "ses", "daral",
    "fırtına", "avuç", "güneş", "rüzgâr", "yağmur", "toprak", "secde",
)

SECOND_OR_FIRST_PERSON_MARKERS = (
    "sen", "sana", "senin", "seni", "biz", "bizi", "bize", "bizim",
    "göğsün", "kalbin", "kalbimiz", "yüzün", "yüzünü", "duaların", "utancın",
    "sanırsın", "görmedin", "düşündün", "sordun", "dediğin", "oldu mu",
    "ayırma", "indir", "kaldır", "çevir",
)

CLOSING_RESONANCE_MARKERS = (
    "rabbim", "yâ rabb", "ya rab", "âmîn", "amin", "açık", "sus",
    "dokundun", "görmedin", "ayırma", "indir", "kaldı", "kaybımız", "şahidimiz",
)

_SURAH_REPEAT_RE = re.compile(r"\b([A-Za-zÇĞİÖŞÜçğıöşüâîûÂÎÛ']+?\s+s[uû]resi)\b", re.IGNORECASE)
_NON_SIYER_HINTS = ("sûre", "sure", "âyet", "ayet", "inşirah", "asr", "zümer", "bakara", "duhâ", "duha", "zâriyât", "zariyat")
_SIYER_HINTS = ("medine", "resul", "peygamber", "sahabe", "ashab", "hicret", "siyer", "efendimiz", "mekke")


def _word_budget_bounds(target_duration_sec: Optional[int], style: Optional[Dict[str, Any]] = None) -> tuple[int, int]:
    """Hedef süre ve üsluba göre (ideal_min, ideal_max) kelime aralığını döndürür."""
    if not target_duration_sec or target_duration_sec <= 0:
        return (72, 105)
    sec = float(target_duration_sec)
    if sec <= 24:
        return (18, 28)
    if sec <= 36:
        return (36, 52)
    if sec <= 68:
        return (72, 104)
    wpm = float((style or {}).get("target_wpm") or 90)
    center = sec * (wpm / 60.0)
    return (max(20, int(round(center * 0.78))), max(32, int(round(center * 1.18))))


def evaluate_script_impact(
    lines: Sequence[str],
    *,
    topic: str = "",
    target_duration_sec: Optional[int] = None,
    style: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Senaryoyu 5 eksende (0-100 puan) değerlendirir; somut eksikleri ve aksiyon alınabilir
    iyileştirme önerilerini döndürür.
    """
    clean_lines = [re.sub(r"\s+", " ", str(ln or "").strip()) for ln in (lines or []) if str(ln or "").strip()]
    if not clean_lines:
        return {
            "score": 0,
            "grade": "REVİZYON GEREKLİ",
            "passed": False,
            "wordCount": 0,
            "lineCount": 0,
            "breakdown": {
                "hook": 0,
                "concreteness": 0,
                "rhythm": 0,
                "prosody": 0,
                "fidelity": 0,
            },
            "issues": ["Senaryo boş; en az 3 tam Türkçe cümle gereklidir."],
            "suggestions": ["Konunun insan kalbindeki somut karşılığıyla başlayan kısa cümleler yazın."],
        }

    joined = " ".join(clean_lines)
    j_low = fold_tr_lower(joined)
    topic_low = fold_tr_lower(topic or "")
    line_wcs = [len(ln.split()) for ln in clean_lines]
    total_words = sum(line_wcs)
    issues: List[str] = []
    suggestions: List[str] = []

    # ------------------------------------------------------------------
    # 1. İLK 3 SANİYE KANCA GÜCÜ (0-20)
    # ------------------------------------------------------------------
    hook_score = 20
    first = clean_lines[0]
    first_low = fold_tr_lower(first)
    first_wc = line_wcs[0]

    for bad_op in DRY_OPENER_PATTERNS:
        if bad_op in first_low:
            hook_score -= 10
            issues.append(f"Açılış satırı sunum/ders klişesi taşıyor: '{bad_op}'.")
            suggestions.append("İlk cümleyi doğrudan insanın yaşadığı somut bir an veya soruyla aç.")
            break

    if first_wc > 14:
        hook_score -= 5
        issues.append(f"Açılış cümlesi ilk 3 sn için fazla uzun ({first_wc} kelime; hedef 5-11 kelime).")
        suggestions.append("İlk satırı 6-10 kelimeye indirerek daha vurucu bir kanca kur.")
    elif first_wc < 3:
        hook_score -= 5
        issues.append("Açılış satırı tek/iki kelimede kopuk kalmış.")

    has_hook_magnet = (
        "?" in first
        or "..." in first
        or "…" in first
        or any(tok in first_low for tok in CONCRETE_SENSORY_TOKENS)
        or any(m in first_low for m in SECOND_OR_FIRST_PERSON_MARKERS)
    )
    if not has_hook_magnet:
        hook_score -= 6
        issues.append("İlk satırda somut imge, merak sorusu veya izleyiciye doğrudan temas yok.")
        suggestions.append("Açılışta 'Sen' aynası, somut bir gece/an imgesi veya zihni durduran bir soru kullan.")
    hook_score = max(0, min(20, hook_score))

    # ------------------------------------------------------------------
    # 2. SOMUTLUK & VAAZDAN UZAKLIK (0-20)
    # ------------------------------------------------------------------
    concreteness_score = 20
    preachy_hits = [p for p in PREACHY_PHRASES if p in j_low]
    if preachy_hits:
        concreteness_score -= min(12, 6 * len(preachy_hits))
        issues.append(f"Vaaz/emir tonu tespit edildi: {', '.join(preachy_hits[:3])}.")
        suggestions.append("'Yapmalıyız / unutmayalım' gibi vaaz kalıplarını çıkar; omuz hizasından samimi 'sen/biz' dili kur.")

    concrete_hits = sum(1 for tok in CONCRETE_SENSORY_TOKENS if tok in j_low)
    if concrete_hits == 0:
        concreteness_score -= 7
        issues.append("Metinde hiç somut/duyusal imge yok; tamamen soyut kavramlarla ilerliyor.")
        suggestions.append("En az 2 somut imge ekle (gece, ayna, göğüs darlığı, kapı, şafak, sessizlik, yıldız vb.).")
    elif concrete_hits == 1 and len(clean_lines) >= 5:
        concreteness_score -= 3
        suggestions.append("Bir somut günlük imge daha ekleyerek anlatımı daha canlı kılabilirsin.")

    # Tek satırda 3+ soyut terim yığılması
    for idx, ln in enumerate(clean_lines):
        toks = [re.sub(r"[^a-zçğıöşüâîû]", "", fold_tr_lower(t)) for t in ln.split()]
        abs_cnt = sum(1 for t in toks if t in ABSTRACT_WORDS)
        if abs_cnt >= 3:
            concreteness_score -= 4
            issues.append(f"{idx + 1}. satırda soyut kavramlar yığılmış ({abs_cnt} soyut terim).")
            suggestions.append(f"{idx + 1}. satırdaki soyut terimleri somut insan hissiyle değiştir.")
            break

    has_human_pronoun = any(m in j_low for m in SECOND_OR_FIRST_PERSON_MARKERS)
    if not has_human_pronoun:
        concreteness_score -= 4
        issues.append("Anlatım tamamen 3. tekil şahıs mesafesinde kalmış ('sen/biz' bağı yok).")
        suggestions.append("İzleyiciyi içine alan 'sen' veya 'biz' dokunuşu ekle.")
    concreteness_score = max(0, min(20, concreteness_score))

    # ------------------------------------------------------------------
    # 3. RİTİM KONTRASTI & KISA ÇEKİÇ CÜMLE (0-20)
    # ------------------------------------------------------------------
    rhythm_score = 20
    if len(clean_lines) >= 4:
        wc_spread = max(line_wcs) - min(line_wcs)
        has_hammer = any(3 <= wc <= 6 for wc in line_wcs)
        if wc_spread <= 1:
            rhythm_score -= 6
            issues.append("Tüm satırlar neredeyse aynı uzunlukta; ritim tekdüze akıyor.")
            suggestions.append("Akıcı bir satırın ardından 3-6 kelimelik kısa bir 'çekiç cümle' koyarak ritmi kır.")
        elif not has_hammer:
            rhythm_score -= 4
            issues.append("Senaryoda ritmi kıran kısa çekiç cümle (3-6 kelime) bulunmuyor.")
            suggestions.append("Orta veya final öncesi 4-6 kelimelik vurucu kısa bir cümle ekle (örn. 'Sessizlik... terk edilmek değildir.').")

        openers = [fold_tr_lower(ln.split()[0]) for ln in clean_lines if ln.split()]
        if any(openers[k] == openers[k + 1] == openers[k + 2] for k in range(len(openers) - 2)):
            rhythm_score -= 6
            issues.append("Art arda 3 satır aynı kelimeyle başlıyor; mekanik ritim oluşuyor.")
            suggestions.append("Ardışık satır açılış kelimelerini çeşitlendir.")

    bloated = [i + 1 for i, wc in enumerate(line_wcs) if wc > 16]
    if bloated:
        rhythm_score -= min(6, 3 * len(bloated))
        issues.append(f"Dikey 9:16 sahne için çok uzun satır(lar): {bloated} (>16 kelime).")
        suggestions.append("16 kelimeden uzun satırları iki nefeslik cümleye böl.")
    rhythm_score = max(0, min(20, rhythm_score))

    # ------------------------------------------------------------------
    # 4. PROZODİ, NEFES & KELİME BÜTÇESİ (#0069 10kalp) (0-20)
    # ------------------------------------------------------------------
    prosody_score = 20
    pause_marks = joined.count(",") + joined.count(";") + joined.count(":") + joined.count("...") + joined.count("…")
    ellipsis_cnt = joined.count("...") + joined.count("…")
    if len(clean_lines) >= 4 and pause_marks < 2:
        prosody_score -= 5
        issues.append("Metinde nefes/durak noktalaması (`,`, `:`, `...`) çok az; TTS düz okuyabilir.")
        suggestions.append("Vurucu kelimeler öncesine 2-3 adet ölçülü `,` veya `...` nefes durağı yerleştir.")
    if ellipsis_cnt > max(4, len(clean_lines)):
        prosody_score -= 4
        issues.append(f"Üç nokta (`...`) aşırı kullanılmış ({ellipsis_cnt} kez); konuşmayı yapay kesebilir.")
        suggestions.append("Üç noktayı yalnızca en kırılgan 2-4 durak noktasıyla sınırla.")

    if target_duration_sec:
        lo_w, hi_w = _word_budget_bounds(target_duration_sec, style)
        if total_words > hi_w + 8 or total_words < max(8, lo_w - 8):
            prosody_score -= 7
            issues.append(f"{target_duration_sec} sn için kelime sayısı dengesiz ({total_words} kelime; hedef {lo_w}-{hi_w}).")
            suggestions.append(f"Toplam kelime sayısını {lo_w}-{hi_w} aralığına çek.")
        elif total_words > hi_w or total_words < lo_w:
            prosody_score -= 3
            issues.append(f"{target_duration_sec} sn bütçesinin biraz dışında ({total_words} kelime; ideal {lo_w}-{hi_w}).")

    unterminated = [i + 1 for i, ln in enumerate(clean_lines) if not ln.endswith((".", "?", "!", ":", ";", "…", '"', "”", "'"))]
    if unterminated:
        prosody_score -= min(4, 2 * len(unterminated))
        issues.append(f"Noktalama ile bitmeyen satır(lar): {unterminated}.")
    prosody_score = max(0, min(20, prosody_score))

    # ------------------------------------------------------------------
    # 5. İTİKAT, KUR'ÂNÎ HASSASİYET, TEKRARSIZLIK & KAPANIŞ MÜHRÜ (0-20)
    # ------------------------------------------------------------------
    fidelity_score = 20

    bad_fig = contains_forbidden_figurative_terms(joined)
    if bad_fig:
        fidelity_score -= 12
        issues.append(f"Hanefî figürsüzlük kilidi ihlali: '{bad_fig}'.")

    for hit in find_forbidden_terms_in_text(joined):
        fidelity_score -= 8
        issues.append(f"Canlı terminoloji kuralı ihlali: '{hit['forbidden']}' -> '{hit['replacement']}'.")

    robot_hits = [r for r in ROBOTIC_PHRASES if r in j_low]
    if robot_hits:
        fidelity_score -= min(10, 5 * len(robot_hits))
        issues.append(f"Yapay veya itikaden hatalı ifade: {', '.join(robot_hits[:3])}.")

    is_non_siyer = any(h in topic_low or h in j_low for h in _NON_SIYER_HINTS) and not any(
        s in topic_low for s in _SIYER_HINTS
    )
    if is_non_siyer and any(c in j_low for c in ("medine ufuk", "akşam kızıl", "güneş batarken")):
        fidelity_score -= 8
        issues.append("Siyer dışı konuda 'Medine ufukları / akşam kızıllığı' klişesi kullanılmış.")
    if is_non_siyer and "efendimiz" in j_low and "buyurdu" in j_low:
        fidelity_score -= 8
        issues.append("Kur'ân âyeti hadis gibi 'Efendimiz buyurdu' kalıbıyla sunulmuş.")

    # Aynı sûre adının kısa videoda 3+ kez peş peşe tekrar etmesi
    surah_mentions = [fold_tr_lower(m) for m in _SURAH_REPEAT_RE.findall(joined)]
    if len(clean_lines) <= 8 and surah_mentions:
        top_mention = max(set(surah_mentions), key=surah_mentions.count)
        if surah_mentions.count(top_mention) >= 3:
            fidelity_score -= 3
            issues.append(f"'{top_mention}' ifadesi kısa videoda {surah_mentions.count(top_mention)} kez tekrarlanıyor.")
            suggestions.append("Sûre adını bir kez an; sonraki atıflarda 'devamında / üçüncü âyet' diyerek akıcılığı koru.")

    last = clean_lines[-1]
    last_low = fold_tr_lower(last)
    has_strong_seal = (
        "?" in last
        or any(m in last_low for m in CLOSING_RESONANCE_MARKERS)
        or (3 <= line_wcs[-1] <= 9)
    )
    if not has_strong_seal or line_wcs[-1] > 14:
        fidelity_score -= 4
        issues.append("Kapanış cümlesi yeterince öz ve iz bırakan bir mühür taşımıyor.")
        suggestions.append("Finali 5-9 kelimelik bir vicdan sorusu, samimi 'Rabbim bizi...' duası veya kısa bir mühürle bitir.")
    fidelity_score = max(0, min(20, fidelity_score))

    total_score = hook_score + concreteness_score + rhythm_score + prosody_score + fidelity_score
    if total_score >= 90:
        grade = "USTA ANLATICI"
    elif total_score >= 80:
        grade = "İYİ"
    else:
        grade = "REVİZYON GEREKLİ"

    return {
        "score": total_score,
        "grade": grade,
        "passed": total_score >= 88 and fidelity_score >= 16,
        "wordCount": total_words,
        "lineCount": len(clean_lines),
        "breakdown": {
            "hook": hook_score,
            "concreteness": concreteness_score,
            "rhythm": rhythm_score,
            "prosody": prosody_score,
            "fidelity": fidelity_score,
        },
        "issues": issues,
        "suggestions": list(dict.fromkeys(suggestions)),
    }
