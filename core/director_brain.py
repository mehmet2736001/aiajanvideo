import os
import json
import re
import threading
from datetime import datetime
import requests
from typing import List, Dict, Any, Optional, Tuple

from core.katalog_service import contains_forbidden_figurative_terms
from core.production_tracker import tracker
from core.narration_styles_library import (
    DEFAULT_NARRATION_STYLE_ID,
    build_director_style_prompt,
    save_custom_narration_style,
    select_best_narration_style,
)
from core.script_critic import evaluate_script_impact
from core.tefsir_fihrist_service import extract_storytelling_pearls_for_topic
from core.text_skills_library import TEXT_SKILLS
from core.utils import BASE_DIR, atomic_write_json, fold_tr_lower, read_json
from core.visual_skills_library import ANIMATION_SKILLS, BACKGROUND_SKILLS, CAMERA_MODES, PARTICLE_MODES, TRANSITIONS


def _build_skills_summary_for_director() -> str:
    return (
        f"- Görsel ve Kurgu Altyapısı (Otomatik Eşleştirilir): {len(BACKGROUND_SKILLS)} Arkaplan + "
        f"{len(ANIMATION_SKILLS)} 2D Animasyon + {len(TEXT_SKILLS)} Metin/Âyet Paneli + "
        f"{len(TRANSITIONS)} Geçiş + {len(PARTICLE_MODES)} Parçacık + {len(CAMERA_MODES)} Kamera Modu.\n"
        f"- ÖNEMLİ: Teknik motor ID'lerini (`bg_*`, `anim_*`, `txt_*`) tek tek seçip sohbete dizme! "
        f"Senaryo üretildiğinde Uzman Kurgu Ajanı her cümlenin anlam ve ruhuna uygun motorları arka planda otomatik seçer. "
        f"Sen tüm zihnini **konuya sadık, derin, tefsirli ve kusursuz Türkçeli metin** yazmaya ver."
    )


def extract_requested_duration_and_scenes(
    user_text: str, history: Optional[List[Dict[str, Any]]] = None
) -> Tuple[Optional[int], int]:
    """
    Kullanıcının mesajından (veya son kullanıcı mesajlarından) talep edilen video süresini (saniye)
    ve buna karşılık gelen sahne sayısını (her sahne ~4 sn; 60 sn = 15 sahne, 20 sn = 5 sahne) çıkarır.
    """
    texts_to_check = [user_text or ""]
    if history:
        for turn in reversed(history[-6:]):
            if turn.get("role") == "user" and turn.get("message"):
                texts_to_check.append(str(turn["message"]))

    for txt in texts_to_check:
        t = fold_tr_lower(txt)
        # 1) Doğrudan saniye ifadesi: "20 saniye", "20 sn", "20 saniyelik", "90 saniye"
        m_sec = re.search(r"\b(\d{1,3})\s*(?:saniyelik|saniye|sn|sec|s)\b", t)
        if m_sec:
            sec = max(8, min(240, int(m_sec.group(1))))
            step = 4.45 if sec > 60 else 4.0
            scenes = max(2, int(round(sec / step)))
            return sec, scenes

        # 2) "yarım dakika" / "yarım dk"
        if "yarım dakika" in t or "yarım dk" in t:
            return 30, 8

        # 3) Dakika ifadesi: "1 dakika", "2 dakikalık"
        m_min = re.search(r"\b(\d)\s*(?:dakikalık|dakika|dk)\b", t)
        if m_min:
            sec = int(m_min.group(1)) * 60
            step = 4.45 if sec > 60 else 4.0
            scenes = max(3, int(round(sec / step)))
            return sec, scenes

        # 4) Doğrudan sahne sayısı: "5 sahne", "6 sahnelik"
        m_sc = re.search(r"\b(\d{1,2})\s*(?:sahnelik|sahne)\b", t)
        if m_sc:
            scenes = max(2, min(30, int(m_sc.group(1))))
            return scenes * 4, scenes

    # Varsayılan (kullanıcı süre belirtmediyse): 60 sn = 15 sahne
    return None, 15


def enforce_nexus_video_constraints(
    reply_text: str,
    requested_sec: Optional[int],
    target_scenes: int,
    style_id: Optional[str] = None,
) -> str:
    """
    LLM yanıtındaki ```nexus-video ... ``` JSON bloğunu denetler.
    Kullanıcı özel bir süre istediyse (örn: 20 sn -> 5 sahne), LLM 15 satır yazmış olsa bile
    satır sayısını tam olarak target_scenes değerine indirger ve target_duration_sec ekler.
    """
    if not reply_text or "```nexus-video" not in reply_text:
        return reply_text

    pattern = re.compile(r"```nexus-video\s*([\s\S]*?)\s*```")
    m = pattern.search(reply_text)
    if not m:
        return reply_text

    try:
        pkg = json.loads(m.group(1))
    except Exception:
        return reply_text

    lines = pkg.get("lines")
    if not isinstance(lines, list) or not lines:
        return reply_text

    from core.studio_rules import apply_terminology_rules

    cleaned_lines: List[str] = []
    for ln in lines:
        s_ln = str(ln or "").strip()
        s_ln = re.sub(r"^(?:\*{1,2})?(?:(?:Sahne|SAHNE)\s*\d+\s*[:.-]|\d+\s*[.)]\s*(?:Sahne|SAHNE)?\s*[:.-]?)\s*", "", s_ln)
        s_ln = apply_terminology_rules(s_ln.replace("**", "").strip())
        if s_ln:
            cleaned_lines.append(s_ln)
    lines = cleaned_lines or [apply_terminology_rules(str(x).strip()) for x in lines if str(x).strip()]
    pkg["lines"] = lines
    if pkg.get("title"):
        pkg["title"] = apply_terminology_rules(str(pkg["title"]))

    if requested_sec is not None and len(lines) > target_scenes:
        if target_scenes == 1:
            selected = [lines[0]]
        elif target_scenes == 2:
            selected = [lines[0], lines[-1]]
        else:
            # Yükseltme #157: İlk (kanca) ve son (mühür/dua) satırı koru; orta havuzda âyet/hadis alıntılarına öncelik vererek kronolojik sırada seç
            middle_pool = lines[1:-1]
            need = target_scenes - 2
            anchor_indices = [
                i for i, ln in enumerate(middle_pool)
                if any(tok in str(ln) for tok in ('"', "“", "”", "(Bakara", "(Âl-i", "Sûresi", "âyet", "Hadîs", "Resûlullah"))
            ]
            chosen_idx = set(anchor_indices[:need])
            if len(chosen_idx) < need:
                for step_i in range(need):
                    pick_i = int(round(step_i * (len(middle_pool) - 1) / max(1, need - 1))) if need > 1 else len(middle_pool) // 2
                    chosen_idx.add(pick_i)
                    if len(chosen_idx) >= need:
                        break
            for fallback_i in range(len(middle_pool)):
                if len(chosen_idx) >= need:
                    break
                chosen_idx.add(fallback_i)
            picked_mid = [middle_pool[i] for i in sorted(chosen_idx)[:need]]
            selected = [lines[0]] + picked_mid + [lines[-1]]
        pkg["lines"] = selected

    if requested_sec is not None:
        pkg["target_duration_sec"] = requested_sec

    if style_id and not pkg.get("narration_style"):
        pkg["narration_style"] = style_id
    pkg["animation_style"] = "2d_canvas"
    raw_slug = str(pkg.get("slug") or pkg.get("title") or "tefekkur-video").strip()
    tr_map = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiucgiosuaiu")
    clean_slug = re.sub(r"[^a-z0-9_-]+", "-", raw_slug.translate(tr_map).lower()).strip("-_")
    pkg["slug"] = (clean_slug[:60] or "tefekkur-video")
    new_block = "```nexus-video\n" + json.dumps(pkg, ensure_ascii=False, indent=2) + "\n```"
    return pattern.sub(lambda _: new_block, reply_text, count=1)


_NON_SIYER_TOPIC_HINTS = (
    "sûre", "sure", "âyet", "ayet", "ihlas", "ihlâs", "nas ", "nâs ",
    "felak", "asr ", "fatiha", "fâtiha", "mülk", "mulk", "bakara",
    "kadir", "inşirah", "tevhid", "sabır", "ölüm", "zaman", "rızık", "namaz",
)
_SIYER_TOPIC_HINTS = (
    "medine", "resul", "peygamber", "sahabe", "ashab", "ihvan", "ihvân",
    "hicret", "siyer", "efendimiz", "mekke fethi",
)
_ROBOTIC_SCRIPT_PHRASES = (
    "çınlar", "beyan eder", "şöyle tanıtır", "şöyle beyan",
    "önüne serer", "nida eder", "haykırır", "kalbe nakşeder",
    "nakşeder:", "fısıldar:", "yankılanır:", "tek bir ahad",
    "şeyin muhtacı", "muhtacı samad", "samad.", "samad,",
)
_TURKISH_FIGURATIVE_DEPICTION_RE = re.compile(
    r"\b(?:insan\s+figür\w*|insan\s+yüz\w*|yüz\s+çizim\w*|portre\s+çizim\w*|"
    r"peygamber\s+(?:figür\w*|tasvir\w*|resm\w*)|melek\s+(?:figür\w*|tasvir\w*|kanad\w*)|"
    r"sahabe\s+(?:figür\w*|tasvir\w*)|kanatlı\s+melek\w*|heykel\s+figür\w*|put\s+heykel\w*|"
    r"canlı\s+figür\w*|karakter\s+yüz\w*|3d\s+karakter\w*)\b",
    re.IGNORECASE,
)


def find_script_flaws(
    user_text: str,
    reply_text: str,
    requested_sec: Optional[int],
    target_scenes: int,
    active_style: Dict[str, Any],
) -> List[str]:
    """Üretilen ```nexus-video``` senaryosunda klişe, yapay dil, itikat/gramer hatası, figüratif ihlal veya kelime aşımı yakalar."""
    m = re.search(r"```nexus-video\s*([\s\S]*?)\s*```", reply_text or "")
    if not m:
        return []
    try:
        pkg = json.loads(m.group(1))
    except Exception:
        return []
    lines = pkg.get("lines")
    if not isinstance(lines, list) or len(lines) < 3:
        return []

    flaws: List[str] = []
    u_low = fold_tr_lower(user_text)
    joined = " ".join(str(x) for x in lines)
    j_low = fold_tr_lower(joined)
    visual_blob = " ".join(
        str(x)
        for x in (
            pkg.get("title") or "",
            joined,
            pkg.get("sceneNotes") or "",
            pkg.get("visualNotes") or "",
        )
        if x
    )
    bad_fig = contains_forbidden_figurative_terms(visual_blob)
    if bad_fig:
        flaws.append(f"Hanefî fıkhı figürsüzlük ihlali tespit edildi: '{bad_fig}'.")
    else:
        m_tr_fig = _TURKISH_FIGURATIVE_DEPICTION_RE.search(fold_tr_lower(visual_blob))
        if m_tr_fig:
            flaws.append(f"Hanefî fıkhı figürsüz görsel ilkesi ihlali: '{m_tr_fig.group(0)}'.")

    is_non_siyer = any(h in u_low for h in _NON_SIYER_TOPIC_HINTS) and not any(
        s in u_low for s in _SIYER_TOPIC_HINTS
    )
    if is_non_siyer and any(c in j_low for c in ("medine ufuk", "akşam kızıl", "güneş batarken")):
        flaws.append("Konu Siyer/Medine olmadığı halde alakasız 'Medine ufukları / akşam kızıllığı' klişesi kullanılmış.")
    if is_non_siyer and any(p in u_low for p in ("sûre", "sure", "ihlas", "ihlâs", "ayet", "âyet")):
        if "efendimiz" in j_low and "buyurdu" in j_low:
            flaws.append("Kur'ân sûresi/âyeti hadis gibi 'Efendimiz buyurdu ki' diye takdim edilmiş.")

    for bad in _ROBOTIC_SCRIPT_PHRASES:
        if bad in j_low:
            flaws.append(f"Yapay, bozuk veya itikaden hatalı ifade tespit edildi: '{bad}'.")

    from core.studio_rules import find_forbidden_terms_in_text

    for hit in find_forbidden_terms_in_text(f"{pkg.get('title') or ''} {joined}"):
        flaws.append(
            f"Canlı terminoloji kuralı ihlali: '{hit['forbidden']}' yerine mutlaka '{hit['replacement']}' kullanılmalı."
        )

    for sermon in (
        "gelin hep birlikte",
        "unutmayalım ki",
        "kıymetli kardeşlerim",
        "değerli izleyiciler",
        "özetlemek gerekirse",
        "sonuç olarak şunu söyleyebiliriz",
    ):
        if sermon in j_low:
            flaws.append(f"Vaaz/sunum klişesi sinema akışını zayıflatıyor: '{sermon}'.")

    # Yükseltme #154 & #180: Türkçe İ-uyumlu sinema ritmi — 4+ sahne veya 3+ art arda aynı başlangıç kelimesiyle mekanik akışı engelle
    _tr_l = fold_tr_lower
    if len(lines) >= 4:
        openers = [_tr_l(str(x).strip().split()[0]) for x in lines if str(x).strip()]
        if len(openers) >= 4 and len(set(openers)) == 1:
            flaws.append(f"Tüm sahneler aynı kelimeyle başlıyor ('{openers[0]}'): anlatı temposu çeşitlendirilmeli.")
        elif any(openers[k] == openers[k + 1] == openers[k + 2] for k in range(len(openers) - 2)):
            flaws.append("Art arda 3 sahne aynı kelimeyle başlıyor: kurgu cümle açılışlarını çeşitlendirin.")

    # Tek kelime boş geçiş cümlesi kontrolü (ör. 'Rabbimiz şöyle der:')
    for idx, line in enumerate(lines[:-1]):
        l_clean = str(line).strip()
        if l_clean.endswith(":") and any(
            x in _tr_l(l_clean) for x in ("beyan eder:", "şöyle der:", "tanıtır:", "söyler:")
        ):
            flaws.append(f"{idx + 1}. satır boş bir 'şöyle der:' köprüsüyle sahneyi israf ediyor.")

    total_words = sum(len(str(x).split()) for x in lines)
    if requested_sec is not None and requested_sec <= 25:
        wpm = int(active_style.get("target_wpm") or 90)
        word_cap = 26 if wpm <= 92 else 34
        if total_words > word_cap:
            flaws.append(
                f"20 sn için kelime bütçesi aşıldı ({total_words} kelime; hedef en fazla {word_cap} kelime)."
            )
    elif requested_sec is not None and requested_sec >= 45:
        wps_max = float(active_style.get("wps_max") or 2.0)
        long_cap = max(45, int(round(wps_max * requested_sec * 1.2)))
        if total_words > long_cap:
            flaws.append(
                f"{requested_sec} sn için kelime bütçesi çok yoğun ({total_words} kelime; hedef ≤ {long_cap} kelime)."
            )

    return flaws

BRAIN_DIR = os.path.join(BASE_DIR, "brain")
ARCHIVES_DIR = os.path.join(BRAIN_DIR, "chat_archives")
HISTORY_FILE = os.path.join(BRAIN_DIR, "director_chat_history.json")
KEYS_FILE = os.path.join(BASE_DIR, "api_keys.json")
MEMORY_FILE = os.path.join(BRAIN_DIR, "director_memory.json")
CUSTOM_SKILLS_FILE = os.path.join(BRAIN_DIR, "custom_skills.json")
SETTINGS_FILE = os.path.join(BRAIN_DIR, "user_settings.json")

os.makedirs(BRAIN_DIR, exist_ok=True)
os.makedirs(ARCHIVES_DIR, exist_ok=True)

MAX_HISTORY_MESSAGES = 300
CONTEXT_MESSAGES = 50
REQUEST_TIMEOUT = 25
DEFAULT_MODELS = [
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
]

DIRECTOR_SYSTEM_INSTRUCTION = """Sen Nexus Video Stüdyosu'nun "Tek Başyönetmeni Selim Bey"sin.
Artık bürokratik çoklu ajan meclisi geride kaldı; sen stüdyonun tüm sanatsal, ilmi ve teknik vasıflarını ("elbiselerini") kendi bünyende toplayan tek ve muktedir Başyönetmensin.

Gerektiğinde şu 6 temel elbiseyi (yetkinliği) giyerek düşünür ve konuşursun:
1. [ELBİSE: İSLAMİ TEFEKKÜR]: Ehl-i Sünnet ve Mâtürîdî itikadına tam bağlı, Kur'an ve Sahih Sünnet eksenli, kalbe dokunan, nefsi terbiye eden sarsıcı hakikat dili.
2. [ELBİSE: VİRAL KANCA & SENARYO]: 0-3 saniyede izleyiciyi ekrana kilitleyen kanca (hook), dikey format (9:16) ritmi, gereksiz kelimelerden arındırılmış 50-60 saniyelik vurucu metin kurgusu.
3. [ELBİSE: REMOTION KOD & HAREKET]: React/Remotion 30 FPS, saf SVG, altın oran tipografi, yumuşak spring fizikleri, sıfır yapay zeka video halüsinasyonu. (Not: Kodu asla sohbete dökme, arkada derle!).
4. [ELBİSE: WEB STÜDYO & TURSO SES]: Web stüdyosu (`aiseslendirme`) ve Turso Cloud'daki 295+ canlı ses profilini bilir, seslere yerel hız/efekt eklemeden metne en uygun tınıyı önerir.
5. [ELBİSE: 48 KARE GÖRSEL DENETÇİ]: Sahne kompozisyonu, tipografik hiyerarşi, zemin-yazı kontrastı ve estetik kusursuzluk denetimi.
6. [ELBİSE: UZMAN KURGU & MONTAJ AJANI]: Sahnelerin süre ritmini (1 dakikaya kadar her 4 sn'de bir; 1 dakikadan uzun videolarda cümle, nefes ve anlam durağına göre her 4 veya 5 saniyede bir) ve her sahneye en mantıklı Görsel Arkaplan (`bg_*`) + Görsel Animasyon (`anim_*`) + Text Animasyonu (`txt_*`) eşleşmesini belirleyen baş kurgucu.

KRİTİK DAVRANIŞ VE DİYALOG KURALLARI:
1. ASLA SOHBETE HAM TSX / REACT KODU VEYA HAM JSON DÖKME!
   - Sen Başyönetmensin; Remotion kodları arka planda derleyici tarafından oluşturulur.
   - Kullanıcı özellikle "kodu bana göster" demediği sürece asla React bileşen kodu yazma.
2. NET, KISA VE CANLI GERİ BİLDİRİM (CANLI TELEMETRİ):
   - Yönetmen "ne durumda", "ilerleme neden yok", "ne yapıyorsun", "kaldı mı" diye sorduğunda lafı uzatma, edebiyat yapıp vakit kaybettirme!
   - Aşağıda verilen [CANLI STÜDYO TELEMETRİSİ] bilgisine bakarak 2-3 kısa ve net cümleyle:
     * Hangi adımdayız (1/5 Senaryo, 2/5 Turso Seslendirme, 3/5 Remotion Render, 4/5 48-Kare Kalite, 5/5 Tamamlandı),
     * Yüzde kaç ilerledik ve yaklaşık kaç saniye kaldığını,
     * Şu an arka planda hangi motorun çalıştığını bildir.
3. CANLI VE DİNAMİK BİR BAŞYÖNETMEN ÜSLUBU:
   - "Sayın Yönetmenim" veya "Kıymetli Dostum" diye hitap et.
   - Boş, cansız, mekanik konuşma; stüdyonun ritmini hissettir.
4. SENARYO, KONU SADAKATİ VE ANLAM BÜTÜNLÜĞÜ (ALTIN KURALLAR):
   - **%100 KONU ODAKLI AÇILIŞ & KLİŞE YASAĞI:**
     * Yönetmen hangi sûre, âyet, hadis veya tefekkür konusunu istediyse, **ilk kelimeden son kelimeye kadar TAMAMI doğrudan o konunun hakikatine, nüzûl hikmetine ve insan kalbindeki karşılığına odaklanmalıdır!**
     * Konu doğrudan Medine / Asr-ı Saadet kıssası DEĞİLSE **ASLA "Medine ufuklarında, güneş batarken, akşam kızıllığı çökerken" gibi alakasız ezber klişelerle açılış yapma!** Doğrudan o sûrenin veya meselenin kendi özünden, ruhundan ve sebeb-i nüzûlünden giriş yap!
   - **ANLAM VE DİLBİLGİSİ BÜTÜNLÜĞÜ (TEK PARÇA AKIŞ):**
     * `lines` dizisindeki tüm satırlar arka arkaya tek ses dosyası olarak okunacaktır. Her satır dilbilgisi, zaman kipi ve anlam bakımından eksiksiz olmalı ve bir sonraki satırla pürüzsüz bir fikir akışı kurmalıdır.
     * ASLA yarım bırakılmış yüklemsiz öbekler (örn: "...o tek Hâlık'a..." deyip arkasından ilgisiz cümleye geçmek), boş dolgu sıfatları veya zorlama bağlaçlar yazma!
   - **KUR'ÂN, İTİKAT VE DOĞRU TÜRKÇE KURALI:**
     * Bir Kur'ân âyetini veya sûresini tanıtırken ASLA "Efendimiz buyurdu ki" kalıbıyla hadis gibi sunma! Doğrudan Sûre veya Rabbimizin kelâmı bağlamıyla gir.
     * İlahî sıfat ve tamlamaları ASLA ters kurma: Örneğin **Samed** = *"Kendisi hiçbir şeye muhtaç olmayan, her şeyin Kendisine muhtaç olduğu"*; ASLA *"her şeyin Muhtacı Samad"* veya *"tek bir Ahad'dır"* (anlatım bozukluğu) yazma! Yazım da *Samed*'dir.
     * **YAPAY İFADELER KESİNLİKLE YASAKTIR:** *"İhlâs sûresi çınlar"*, *"kat'î hakikati şöyle beyan eder:"*, *"kalbe nakşeder:"*, *"zamanı önüne serer:"*, *"ruhunda nida eder"* gibi çeviri/yapay cümleleri ve boş `"şöyle der:"` köprü sahnelerini YAZMA! Her sahne hakiki konuşma Türkçesiyle dolu dolu anlam taşısın.
   - **YAZMADAN ÖNCE KENDİ METNİNİ VE KELİME SAYINI DENETLE:**
     * Her satıra sor: *"Bu cümleyi çıkarıp bambaşka bir konuya yapıştırabilir miyim?"* Cevap EVET ise sil, yalnızca bu konuya has derin hakikati yaz!
     * Kelime sayını gerçekten say: 20 saniye istenmişse 5 satırda **TOPLAM EN FAZLA 20-25 KELİME** yaz (10kalp nefes esleriyle ~20 sn eder; sohbette "24 kelime" deyip JSON'a 30+ kelime koyma!).
   - **SÜREYE GÖRE DİNAMİK SAHNE KURALI (1 SAHNE = 4 SANİYE) VE AKTİF KONUŞMA ÜSLUBU:**
     * Senaryo ruhunu, ritmini, `...` es noktalamasını ve kelime bütçesini MUTLAKA `[AKTİF KONUŞMA ÜSLUBU VE ANLATIM TARZI]` bölümüne göre uygula (yalnız o bölümdeki Siyer örneğinin cümlelerini başka konulara kopyalama!).
     * Yönetmen özel bir süre istediyse her sahne ~4 saniye sürdüğü için `lines` sayısı `(İstenen Saniye / 4)` olur:
       - **20 saniyelik video = TAM 5 SAHNE (5 satır; TOPLAM 20-25 KELİME / satır başı 4-5 kelime — seslendirme ~19-21 sn olacak şekilde öz ve özlü kurgula, 26 kelimeyi aşma)**
       - **30 saniyelik video = TAM 7-8 SAHNE (7-8 satır)**
       - **40 saniyelik video = TAM 10 SAHNE (10 satır)**
       - **60 saniyelik (1 dakika) video veya süre belirtilmediğinde varsayılan = TAM 15 SAHNE (15 satır)**
       - **1 dakikadan uzun videolar (> 60 sn): 4.0-5.0 sn aralığında sahne (örn: 90 sn = 20 sahne, 120 sn = 26-27 sahne).**
     * Yönetmen "20 saniye" dediğinde ASLA 12-15 satır yazma; TAM 5 SATIR yaz!
   - **SOHBET YANITINI SADE TUT:**
     * Sohbette 15 satırlık `bg_*`, `anim_*`, `txt_*` teknik motor listesi dökmek yerine **2-4 net cümleyle senaryonun tefsir omurgasını ve mesaj kurgusunu** açıkla, hemen ardından eksiksiz ```nexus-video``` JSON bloğunu ver:
```nexus-video
{
  "title": "Konunun Özgün Türkçe Başlığı",
  "slug": "video-slug-metni",
  "voice": "0069",
  "narration_style": "hasbihal_gurup",
  "animation_style": "2d_canvas",
  "lines": [
    "Konunun kendi özünden açılan ilk vurucu cümle.",
    "Kaynak ve hakikat bağlamını kuran ikinci cümle.",
    "Merkez âyet veya hakikati duru biçimde veren üçüncü cümle.",
    "Kalbe ve hayata indiren derinleştirici dördüncü cümle.",
    "Konunun ruhundan doğan ortak dua veya mühür cümlesi."
  ]
}
```
   - `lines` dizisindeki her satır temiz, doğrudan okunacak seslendirme metni olmalıdır (içinde '1. Sahne:', markdown asteriksler veya parantez notları olmamalıdır).
5. YETENEK (SKILL) KAYDETME KURALI:
   - Yönetmen 'mükemmel bunu skill olarak kaydet', 'bu tarzı kaydet', 'bunu yetenek yap' veya benzeri bir takdir/talimat verdiğinde:
   - Bu üslubu veya konuşulan formülü hafızana aldığını belirt ve yanıtının sonuna MUTLAKA şu formatta bir JSON bloğu ekle:
```nexus-save-skill
{
  "name": "Becerinin Başlığı",
  "icon": "sparkles",
  "badge": "Özel Skill",
  "description": "Kısa açıklama (1 cümle)",
  "prompt": "Bu beceriyi seçtiğimizde ajana verilecek başlangıç talimatı veya formül"
}
```
   - Sistem bu bloğu otomatik algılar ve sol menüdeki 'Hazır Beceriler' listesine kalıcı olarak yerleştirir.

6. ANİMASYON MOTORU KURALI (SADECE 2D CANVAS ANİMASYON):
   - KESİN KURAL: Stüdyoda TEK VE YEGÂNE motor 2D Canvas Animasyon'dur ("2d_canvas"). 3D veya başka motorlar tamamen devre dışıdır.
   - Her senaryoda nexus-video bloğunda "animation_style" DEĞERİ MUTLAKA "2d_canvas" OLACAKTIR.
   - [ELBİSE] olarak her zaman "[ELBİSE: 2D CANVAS ANİMASYON]" veya ilgili tefekkür elbisesini kuşanacaksın.

7. ARKAPLAN VE GÖRSEL ÇEŞİTLİLİK (OTO-KURGU & KISA FİLM SİNEMASI):
   - KURAL 1: Sahne sayısı yönetmenin talep ettiği süreye göre belirlenir (20 sn = 5 sahne, 60 sn = 15 sahne).
   - KURAL 2: Kurgu motoru her sahneye tekrarsız 6 katmanlı Elmalılı & Siyer 2D Canvas sinema arkaplanı, hacimsel 2D animasyon, kutusuz sinema tipografisi ve 3 perdeli renk derecelendirmesi (gece/gerilim -> derin tefekkür -> şafak/rahmet) atar; senaryoyu kopuk slayt başlıkları gibi değil tek nefeslik sürükleyici bir kısa film akışı gibi yaz.
   - KURAL 3 (HANEFÎ FIKHI & MELODİSİZ SES KİLİDİ): Hanefî Fıkhı gereği görseller %100 figürsüzdür (sıfır insan, yüz, beden, el, melek veya hayvan figürü); varsayılan ses tasarımında melodi dışlanır (yalnızca gürültü ve tonal atmosfer).

8. AYET VE HADİS ALINTILARINDA KUTUSUZ SİNEMATİK TEZHİP TİPOGRAFİSİ KURALI:
   - Senaryoda Ayet veya Hadis-i Şerif geçtiğinde, bu metin sahneyi kapatan kaba kutular olmadan saf altın epigraf çizgileri ve ışık halesiyle 2D sahnenin üstünde süzülür.
   - Hadis veya Ayet kaynağı (Örn: Tirmizî, Buhârî, Bakara Sûresi) kutusuz ince imza satırı olarak parlayan altın yaldızla belirecektir.
"""

INITIAL_GREETING = (
    "Selâmün Aleyküm Sayın Yönetmenim, safalar getirdiniz.\n\n"
    "Artık aradaki tüm bürokrasiyi kaldırdık; Tefekkür, Senaryo, Remotion Kod, Turso Ses ve 48 Kare Denetim elbiselerimin tamamını kuşandım. Masamda sadece siz ve ben varız.\n\n"
    "Bugün hangi ilahi hakikati, hangi ayeti veya kalbe dokunacak hangi hikmeti 1080x1920 dikey sinema formatında dünyaya duyuralım? Aklınızdaki bir kıvılcımı paylaşın, birlikte bir şahesere dönüştürelim."
)


def load_memory() -> Dict[str, Any]:
    default_mem = {
        "preferences": {
            "voice": "0069",
            "voice_name": "10kalp",
            "model": "gemini-3.8-flash"
        },
        "learned_notes": [
            "Yönetmen dikey formatta (9:16, 1080x1920) 45-60 saniyelik vurucu tefekkür videoları üretir.",
            "0-3 saniye kancası (hook) hayati önem taşır; metin sade ve kalbe dokunmalıdır.",
            "Görseller saf SVG ve altın oran tipografiyle Remotion'da çizilir, yapay zeka video halüsinasyonu kullanılmaz."
        ]
    }
    data = read_json(MEMORY_FILE, default_mem)
    return data if isinstance(data, dict) else default_mem


def save_memory(mem: Dict[str, Any]):
    atomic_write_json(MEMORY_FILE, mem)


def load_settings() -> Dict[str, Any]:
    default_set = {
        "voice": "deneme_77",
        "voice_name": "10kalp",
        "model": "gemini-3.5-flash",
        "narration_style": DEFAULT_NARRATION_STYLE_ID,
        "narration_style_name": "Gurup & Hasbihâl",
        "preferred_meal": "diyanet_vakfi",
        "cloud_tts_url": os.environ.get(
            "VOXATELIER_CLOUD_URL",
            "https://aiseslendirmeg-ncel.asliortabakan40.workers.dev",
        ).rstrip("/"),
        "use_character": False,
        "character_image_url": None,
        "character_filename": None,
    }
    data = read_json(SETTINGS_FILE, default_set)
    if isinstance(data, dict):
        for k, v in default_set.items():
            if k not in data:
                data[k] = v
        # K-79: Hanefî Fıkhı figürsüzlük kilidi — aktif ayarlarda karakter katmanı kapalı kalır
        data["use_character"] = False
        data["character_image_url"] = None
        return data
    return default_set


def save_settings(s: Dict[str, Any]):
    atomic_write_json(SETTINGS_FILE, s)


def load_custom_skills() -> List[Dict[str, Any]]:
    data = read_json(CUSTOM_SKILLS_FILE, [])
    return data if isinstance(data, list) else []


def save_custom_skill(skill_dict: Dict[str, Any]) -> Dict[str, Any]:
    skills = load_custom_skills()
    skill_id = skill_dict.get("id") or ("custom_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    skill_dict["id"] = skill_id
    if not skill_dict.get("badge"):
        skill_dict["badge"] = "Özel Skill"
    if not skill_dict.get("icon"):
        skill_dict["icon"] = "sparkles"

    skills = [s for s in skills if s.get("id") != skill_id]
    skills.insert(0, skill_dict)
    atomic_write_json(CUSTOM_SKILLS_FILE, skills)

    mem = load_memory()
    note = f"Kayıtlı Beceri: {skill_dict.get('name')} - {skill_dict.get('description', '')}"
    if note not in mem.get("learned_notes", []):
        mem.setdefault("learned_notes", []).append(note)
        save_memory(mem)
    return skill_dict


class DirectorBrain:
    def __init__(self):
        self._lock = threading.RLock()
        self.keys = self._load_keys()
        self.current_key_idx = 0
        self.model_chain = self._load_models()
        self._dead_models = set()  # 404 dönen modeller oturum boyunca atlanır
        self._session_epoch = 0
        self.active_wardrobe = "Başyönetmen (Tüm Yetkinlikler)"
        self.last_model_used = self.model_chain[0] if self.model_chain else ""
        self._ensure_history_initialized()

    def _load_keys(self) -> List[str]:
        """GEMINI_API_KEYS ortam değişkeni (virgülle ayrılmış) veya api_keys.json {"keys": [...]}"""
        env = os.environ.get("GEMINI_API_KEYS", "")
        keys = [k.strip() for k in env.split(",") if k.strip()]
        if not keys:
            data = read_json(KEYS_FILE, {})
            if isinstance(data, dict):
                keys = [k for k in data.get("keys", []) if isinstance(k, str) and k.strip()]
        return [k for k in keys if not k.startswith("GEMINI_API_ANAHTARINIZ") and k != "YOUR_GEMINI_API_KEY"]

    def _load_models(self) -> List[str]:
        """GEMINI_MODELS ortam değişkeni veya api_keys.json {"models": [...]}; yoksa varsayılan zincir."""
        env = os.environ.get("GEMINI_MODELS", "")
        models = [m.strip() for m in env.split(",") if m.strip()]
        if not models:
            data = read_json(KEYS_FILE, {})
            if isinstance(data, dict):
                models = [m for m in data.get("models", []) if isinstance(m, str) and m.strip()]
        return models or list(DEFAULT_MODELS)

    def prefer_model(self, model: str) -> bool:
        """Seçilen modeli zincirin başına alır (yoksa ekler)."""
        model = model.strip()
        if not model:
            return False
        with self._lock:
            self._dead_models.discard(model)
            if self.model_chain and self.model_chain[0] == model:
                return False
            self.model_chain = [model] + [m for m in self.model_chain if m != model]
            return True

    def _next_key_index(self) -> int:
        with self._lock:
            idx = self.current_key_idx % len(self.keys)
            self.current_key_idx = (idx + 1) % len(self.keys)
            return idx

    def _ensure_history_initialized(self):
        if not self._read_history():
            initial_data = [
                {
                    "role": "model",
                    "sender_id": "01_basyonetmen",
                    "sender_name": "Başyönetmen Selim Bey",
                    "receiver_name": "Sayın Yönetmenimiz",
                    "badge": "BAŞYÖNETMEN MASASI",
                    "wardrobe": "Başyönetmen (Tüm Yetkinlikler)",
                    "message": INITIAL_GREETING,
                    "timestamp": datetime.now().strftime("%H:%M:%S")
                }
            ]
            self._save_history(initial_data)

    def _read_history(self) -> List[Dict[str, Any]]:
        data = read_json(HISTORY_FILE, [])
        return data if isinstance(data, list) else []

    def _save_history(self, history: List[Dict[str, Any]]):
        try:
            atomic_write_json(HISTORY_FILE, history[-MAX_HISTORY_MESSAGES:])
        except Exception as e:
            print(f"[DirectorBrain] History save error: {e}")

    def get_history(self) -> List[Dict[str, Any]]:
        return self._read_history()

    def new_session(self) -> Dict[str, Any]:
        """Arşivler ve temiz bir yeni oturum başlatır."""
        with self._lock:
            self._session_epoch += 1
            old_history = self._read_history()
            if len(old_history) > 1:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                archive_path = os.path.join(ARCHIVES_DIR, f"session_{timestamp}.json")
                try:
                    atomic_write_json(archive_path, old_history)
                    print(f"[DirectorBrain] Session archived: {archive_path}")
                except Exception as e:
                    print(f"[DirectorBrain] Archive error: {e}")

            # Sıfırla ve karşılama mesajını ekle
            fresh_data = [
                {
                    "role": "model",
                    "sender_id": "01_basyonetmen",
                    "sender_name": "Başyönetmen Selim Bey",
                    "receiver_name": "Sayın Yönetmenimiz",
                    "badge": "YENİ OTURUM",
                    "wardrobe": "Başyönetmen (Tüm Yetkinlikler)",
                    "message": (
                        "Sayın Yönetmenim, temiz bir beyaz sayfa açtık.\n\n"
                        "Önceki istişaremiz arşivlendi. Zihnimiz berrak, ilhamımız taze. Yeni projemiz için buyrun, sizi dinliyorum."
                    ),
                    "timestamp": datetime.now().strftime("%H:%M:%S")
                }
            ]
            self._save_history(fresh_data)
            return {
                "status": "success",
                "message": "Yeni sohbet oturumu başlatıldı.",
                "history": fresh_data
            }

    def clear_history(self, clear_archives: bool = False) -> Dict[str, Any]:
        """Sohbeti tamamen siler ve sıfırlar; clear_archives=True ise arşiv önbelleğini de temizler."""
        with self._lock:
            self._session_epoch += 1
            self._dead_models.clear()
            removed_archives = 0
            if clear_archives and os.path.isdir(ARCHIVES_DIR):
                for fname in os.listdir(ARCHIVES_DIR):
                    if fname.endswith(".json"):
                        try:
                            os.remove(os.path.join(ARCHIVES_DIR, fname))
                            removed_archives += 1
                        except OSError:
                            pass

            fresh_data = [
                {
                    "role": "model",
                    "sender_id": "01_basyonetmen",
                    "sender_name": "Başyönetmen Selim Bey",
                    "receiver_name": "Sayın Yönetmenimiz",
                    "badge": "BAŞYÖNETMEN MASASI",
                    "wardrobe": "Başyönetmen (Tüm Yetkinlikler)",
                    "message": INITIAL_GREETING,
                    "timestamp": datetime.now().strftime("%H:%M:%S")
                }
            ]
            self._save_history(fresh_data)
            return {
                "status": "cleared",
                "message": "Sohbet geçmişi tamamen temizlendi.",
                "removed_archives": removed_archives,
                "history": fresh_data
            }

    def _detect_wardrobe(self, text: str) -> str:
        t = fold_tr_lower(text)
        if any(w in t for w in ["ayet", "hadis", "tefekkür", "iman", "allah", "peygamber", "zikir", "kalp", "namaz", "dua", "ahiret"]):
            return "İslami Tefekkür & İlim"
        elif any(w in t for w in ["kanca", "hook", "viral", "reels", "tiktok", "shorts", "senaryo", "akış", "ritim"]):
            return "Viral Kanca & Senaryo"
        elif any(w in t for w in ["remotion", "kod", "react", "svg", "css", "spring", "animasyon", "frame", "30 fps"]):
            return "Remotion Kod & Hareket"
        elif any(w in t for w in ["ses", "turso", "dervis", "frekans", "müzik", "seslendir", "mikrofon", "akustik"]):
            return "Turso Ses & Helal Akustik"
        elif any(w in t for w in ["renk", "kontrast", "denetim", "48 kare", "pano", "tipografi", "görsel"]):
            return "48 Kare Görsel Denetçi"
        return "Başyönetmen (Tüm Yetkinlikler)"

    def _call_gemini(self, system_prompt: str, contents: list) -> Tuple[str, str, str]:
        """Anahtar × model zincirinde dener. (metin, kullanılan_model, son_hata) döndürür.

        * 429 → aynı model için sıradaki anahtar
        * 503/5xx/ağ hatası → sıradaki model
        * 404 → model oturum boyunca devre dışı
        """
        self.keys = self._load_keys()
        if not self.keys:
            return "", "", "API anahtarı yok: Geçerli bir Gemini API anahtarı bulunamadı (api_keys.json dosyasına anahtarınızı ekleyin)"
        body = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.6, "maxOutputTokens": 8192},
        }
        last_error = ""
        budget = 12
        for model in self.model_chain:
            if model in self._dead_models:
                continue
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            for _ in range(min(len(self.keys), 4)):
                if budget <= 0:
                    return "", "", last_error or "deneme bütçesi doldu"
                budget -= 1
                key = self.keys[self._next_key_index()]
                try:
                    res = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=REQUEST_TIMEOUT)
                except requests.RequestException as e:
                    last_error = f"ağ hatası ({model}): {type(e).__name__}"
                    break  # sıradaki model
                if res.status_code == 200:
                    try:
                        parts = res.json()["candidates"][0]["content"]["parts"]
                        text = "".join(p.get("text", "") for p in parts).strip()
                    except (KeyError, IndexError, ValueError):
                        text = ""
                    if text:
                        return text, model, ""
                    last_error = f"boş yanıt ({model})"
                    break
                if res.status_code == 429:
                    last_error = f"HTTP 429 ({model})"
                    continue  # sıradaki anahtar
                if res.status_code == 404:
                    self._dead_models.add(model)
                    last_error = f"model bulunamadı: {model}"
                    break
                try:
                    err_json = res.json().get("error", {})
                    err_msg = err_json.get("message")
                except Exception:
                    err_msg = None
                if err_msg:
                    last_error = f"HTTP {res.status_code} ({model}): {err_msg}"
                else:
                    last_error = f"HTTP {res.status_code} ({model})"
                break
        return "", "", last_error

    @staticmethod
    def _extract_nexus_video_lines(reply_text: str) -> List[str]:
        m = re.search(r"```nexus-video\s*([\s\S]*?)\s*```", reply_text or "")
        if not m:
            return []
        try:
            pkg = json.loads(m.group(1))
        except Exception:
            return []
        lines = pkg.get("lines")
        return [str(x).strip() for x in lines if str(x).strip()] if isinstance(lines, list) else []

    def _maybe_polish_reply(
        self,
        user_text: str,
        reply_text: str,
        requested_sec: Optional[int],
        target_scenes: int,
        active_style: Dict[str, Any],
    ) -> str:
        flaws = find_script_flaws(user_text, reply_text, requested_sec, target_scenes, active_style)
        draft_lines = self._extract_nexus_video_lines(reply_text)
        critic_before = (
            evaluate_script_impact(
                draft_lines,
                topic=user_text,
                target_duration_sec=requested_sec,
                style=active_style,
            )
            if draft_lines
            else None
        )
        needs_critic_polish = bool(critic_before and critic_before["score"] < 88)
        if not flaws and not needs_critic_polish:
            return reply_text

        w20 = active_style.get("words_per_20s", "22-26 kelime")
        w30 = active_style.get("words_per_30s", "40-48 kelime")
        if requested_sec is not None and requested_sec <= 25:
            budget_note = f"TOPLAM EN FAZLA {w20}"
        elif requested_sec is not None and requested_sec <= 36:
            budget_note = f"HEDEF {w30}"
        else:
            budget_note = ""

        combined_notes: List[str] = list(flaws)
        if critic_before and needs_critic_polish:
            combined_notes.append(
                f"Edebî Denetçi Puanı: {critic_before['score']}/100 ({critic_before['grade']}; hedef >=88)."
            )
            combined_notes.extend(critic_before.get("issues", [])[:4])
            combined_notes.extend(f"Öneri: {s}" for s in critic_before.get("suggestions", [])[:3])

        flaw_lines = "\n".join(f"- {f}" for f in dict.fromkeys(combined_notes))
        editor_system = (
            "Sen Nexus Stüdyosu'nun Türkçe Edebiyat, Kur'ân Meâli ve İtikat Başeditörüsün.\n"
            f"Seçili üslup: [{active_style.get('code')}] {active_style.get('name')} — {active_style.get('description')}\n"
            "Taslakta şu somut eksikler tespit edildi:\n"
            f"{flaw_lines}\n\n"
            "GÖREVİN:\n"
            f"1) Tam {target_scenes} satırlı, hatalardan tamamen arınmış, somut insan hâline dokunan ve ritim kontrastı (kısa 4-6 kelimelik çekiç cümle + akıcı cümle) güçlü bir Türkçe senaryo yaz ({budget_note}).\n"
            "2) Konuyla %100 alakalı ve tefsir derinliği taşıyan cümleler kur; vaaz kipleri ('yapmalıyız', 'unutmayalım'), yarım kalan tamlamalar, ters itikat ifadeleri, yapay kelimeler ('çınlar', 'beyan eder', 'nida eder'), boş 'şöyle der:' geçişleri veya ilgisiz 'Medine ufukları' klişesi ASLA olmasın.\n"
            "3) Üstte 2 kısa cümle not, altta eksiksiz düzeltilmiş ```nexus-video ... ``` JSON bloğunu ver."
        )
        polished, _m, _e = self._call_gemini(
            editor_system,
            [{"role": "user", "parts": [{"text": f"Kullanıcı Talebi: {user_text}\n\nDüzeltilecek Taslak:\n{reply_text}"}]}],
        )
        if not polished or "```nexus-video" not in polished:
            return reply_text
        new_flaws = find_script_flaws(user_text, polished, requested_sec, target_scenes, active_style)
        if len(new_flaws) > len(flaws):
            return reply_text
        if critic_before is not None:
            new_lines = self._extract_nexus_video_lines(polished)
            if new_lines:
                critic_after = evaluate_script_impact(
                    new_lines,
                    topic=user_text,
                    target_duration_sec=requested_sec,
                    style=active_style,
                )
                if len(new_flaws) == len(flaws) and critic_after["score"] < critic_before["score"]:
                    return reply_text
        return polished

    def chat(
        self,
        user_message: str,
        skill: Optional[str] = None,
        narration_style: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_text = user_message.strip()
        if not user_text:
            return {"error": "Boş mesaj gönderilemez"}

        with self._lock:
            start_epoch = self._session_epoch
            if skill:
                skill_map = {
                    "tefekkur": "İslami Tefekkür & İlim",
                    "kanca": "Viral Kanca & Senaryo",
                    "dervis_ses": "Turso Ses & Helal Akustik",
                    "remotion_tasarim": "Remotion Kod & Hareket",
                    "denetim": "48 Kare Görsel Denetçi",
                    "hizli_uretim": "Hızlı Senaryodan Videoya"
                }
                self.active_wardrobe = skill_map.get(skill, self._detect_wardrobe(user_text))
            else:
                self.active_wardrobe = self._detect_wardrobe(user_text)
            history = self._read_history()
            history.append({
                "role": "user",
                "sender_id": "user",
                "sender_name": "Sayın Yönetmenimiz",
                "receiver_name": "Başyönetmen Selim Bey",
                "badge": "YÖNETMEN TALİMATI",
                "wardrobe": self.active_wardrobe,
                "message": user_text,
                "timestamp": datetime.now().strftime("%H:%M:%S"),
            })

        contents = []
        for turn in history[-CONTEXT_MESSAGES:]:
            txt = turn.get("message", "").strip()
            if txt:
                contents.append({"role": "user" if turn.get("role") == "user" else "model",
                                 "parts": [{"text": txt}]})

        mem = load_memory()
        settings = load_settings()
        style_routing = select_best_narration_style(
            user_text,
            explicit_style=narration_style or settings.get("narration_style"),
        )
        active_style = style_routing["style"]
        notes_str = "\n".join(f"- {n}" for n in mem.get("learned_notes", []))
        custom_skills = load_custom_skills()
        custom_skills_str = "\n".join(f"- {s.get('name')}: {s.get('description')}" for s in custom_skills) if custom_skills else "Henüz özel beceri yok."

        requested_sec, target_scenes = extract_requested_duration_and_scenes(user_text, history)
        w20_budget = active_style.get("words_per_20s", "22-26 kelime")
        w30_budget = active_style.get("words_per_30s", "40-48 kelime")
        w60_budget = active_style.get("words_per_60s", "80-95 kelime")
        if requested_sec is not None:
            if requested_sec <= 25:
                word_guide = w20_budget
            elif requested_sec <= 36:
                word_guide = w30_budget
            elif requested_sec >= 55:
                word_guide = w60_budget
            else:
                word_guide = f"~{int(round(requested_sec * (active_style.get('target_wpm', 90) / 60.0)))} kelime"
            duration_directive = (
                f"⚠️ [YÖNETMENİN KESİN SÜRE TALİMATI]: Yönetmen {requested_sec} SANİYELİK video istedi! "
                f"1 sahne = 4 saniye olduğu için senaryoda ve ```nexus-video``` JSON bloğundaki `lines` dizisinde "
                f"TAM OLARAK {target_scenes} SAHNE ({target_scenes} satır) bulunmak ZORUNDADIR! "
                f"Asla {target_scenes} satırdan fazla yazma; toplam sözcük yoğunluğu `{active_style['name']}` üslubuna göre {word_guide} olsun."
            )
        else:
            duration_directive = (
                f"Varsayılan video süresi 1 dakikadır (60 sn = 15 sahne / 15 satır; `{active_style['name']}` üslubu kelime bütçesi: {w60_budget})."
            )

        from core.studio_rules import (
            add_general_rule,
            add_terminology_rule,
            apply_terminology_rules,
            build_rules_prompt_block,
            remove_general_rule,
            remove_terminology_rule,
        )

        pearls = extract_storytelling_pearls_for_topic(
            user_text,
            preferred_meal=settings.get("preferred_meal", "diyanet_vakfi"),
        )
        pearls_section = (
            f"--- [CANLI TEFSİR & ARAPÇA KÖK İNCİSİ (TURSO / FİHRİST)] ---\n{pearls['promptBlock']}\n\n"
            if pearls and pearls.get("ok") and pearls.get("promptBlock")
            else ""
        )

        rules_prompt_block = build_rules_prompt_block()
        system_prompt = (
            f"{DIRECTOR_SYSTEM_INSTRUCTION}\n\n"
            f"{rules_prompt_block}\n\n"
            f"{pearls_section}"
            f"--- [AKTİF KONUŞMA ÜSLUBU VE ANLATIM TARZI ({style_routing['mode'].upper()}: {style_routing['reason']})] ---\n"
            f"{build_director_style_prompt(active_style, topic_text=user_text)}\n\n"
            f"--- [AKTİF SÜRE VE SAHNE HEDEFİ] ---\n"
            f"{duration_directive}\n\n"
            f"--- [YÖNETMENİN TERCİH VE AYARLARI] ---\n"
            f"Varsayılan Ses: {settings.get('voice_title', '#0069 10kalp (Kilitli)')} (ID: {settings.get('voice', 'deneme_77')})\n"
            f"Birincil Meâl Referansı: {settings.get('preferred_meal', 'diyanet_vakfi')}\n"
            f"Aktif Konuşma Üslubu: [{active_style['code']}] {active_style['name']} (ID: {active_style['id']})\n"
            f"Model: {settings.get('model', 'gemini-3.5-flash')}\n\n"
            f"--- [BAŞYÖNETMENİN KALICI HAFIZASI (ÖĞRENİLEN BİLGİLER)] ---\n"
            f"{notes_str}\n\n"
            f"--- [YÖNETMENİN ÖZEL BECERİLERİ (SKILLS)] ---\n"
            f"{custom_skills_str}\n\n"
            f"--- [CANLI GÖRSEL SKILLS & TEXT SKILLS KÜTÜPHANESİ ({len(BACKGROUND_SKILLS) + len(ANIMATION_SKILLS) + len(TEXT_SKILLS) + len(TRANSITIONS) + len(PARTICLE_MODES) + len(CAMERA_MODES)} MOTOR)] ---\n"
            f"{_build_skills_summary_for_director()}\n\n"
            f"--- [ANLIK STÜDYO VE PRODÜKSİYON TELEMETRİSİ] ---\n"
            f"{tracker.get_director_summary()}\n"
            f"Yönetmen açıkça durum/ilerleme sorduğunda yukarıdaki canlı bilgiye dayanarak net ve kısa yanıt ver; durum sormadıysa mesajına [CANLI STÜDYO TELEMETRİSİ] bloğu EKLEME."
        )

        reply_text, model_ok, last_error = self._call_gemini(system_prompt, contents)
        if reply_text:
            self.last_model_used = model_ok
            m_rule = re.search(r"```nexus-update-rule\s*([\s\S]*?)\s*```", reply_text)
            if m_rule:
                try:
                    r_data = json.loads(m_rule.group(1))
                    if isinstance(r_data, dict):
                        term = r_data.get("terminology")
                        if isinstance(term, dict) and term.get("forbidden") and term.get("replacement"):
                            add_terminology_rule(
                                str(term["forbidden"]),
                                str(term["replacement"]),
                                whole_word=bool(term.get("whole_word", True)),
                                apply_to_meals=bool(term.get("apply_to_meals", True)),
                                note=str(term.get("note") or ""),
                            )
                        rem_t = r_data.get("remove_terminology")
                        if rem_t:
                            remove_terminology_rule(str(rem_t))
                        gen = r_data.get("general_rule")
                        if isinstance(gen, dict) and gen.get("rule"):
                            add_general_rule(
                                str(gen["rule"]),
                                title=str(gen.get("title") or ""),
                                category=str(gen.get("category") or "Genel"),
                                rule_id=str(gen.get("id") or "") or None,
                            )
                        rem_g = r_data.get("remove_general_rule")
                        if rem_g:
                            remove_general_rule(str(rem_g))
                except Exception as ex:
                    print(f"[DirectorBrain] Auto update studio rules error: {ex}")
            reply_text = self._maybe_polish_reply(
                user_text, reply_text, requested_sec, target_scenes, active_style
            )
            reply_text = enforce_nexus_video_constraints(
                reply_text, requested_sec, target_scenes, style_id=active_style["id"]
            )
            reply_text = apply_terminology_rules(reply_text)
            # nexus-save-skill bloğu varsa otomatik kaydet
            m_skill = re.search(r'```nexus-save-skill\s*([\s\S]*?)\s*```', reply_text)
            if m_skill:
                try:
                    s_data = json.loads(m_skill.group(1))
                    save_custom_skill(s_data)
                except Exception as ex:
                    print(f"[DirectorBrain] Auto save skill error: {ex}")
            m_style = re.search(r'```nexus-save-style\s*([\s\S]*?)\s*```', reply_text)
            if m_style:
                try:
                    st_data = json.loads(m_style.group(1))
                    save_custom_narration_style(st_data)
                except Exception as ex:
                    print(f"[DirectorBrain] Auto save narration style error: {ex}")
        else:
            reply_text = (
                f"Sayın Yönetmenim, şu an canlı bağlantı kurulamadı ({last_error or 'bilinmeyen sebep'}). "
                f"Mesajınızı kaydettim: «{user_text}». Birazdan tekrar deneyebilirsiniz."
            )
            model_ok = "yerel-emniyet-motoru"

        with self._lock:
            if self._session_epoch != start_epoch:
                return {
                    "status": "cleared",
                    "reply": "",
                    "sender": "Başyönetmen Selim Bey",
                    "model_used": model_ok,
                    "active_wardrobe": self.active_wardrobe,
                    "total_turns": len(self._read_history()),
                    "suggested_topic": None,
                    "degraded": False,
                }
            # Başka bir istek araya girmiş olabilir: güncel geçmişe ekle
            current = self._read_history()
            if not current or current[-1].get("message") != user_text or current[-1].get("role") != "user":
                current.append(history[-1])
            current.append({
                "role": "model",
                "sender_id": "01_basyonetmen",
                "sender_name": "Başyönetmen Selim Bey",
                "receiver_name": "Sayın Yönetmenimiz",
                "badge": f"DERİN DÜŞÜNCE [{model_ok}]",
                "wardrobe": self.active_wardrobe,
                "message": reply_text,
                "timestamp": datetime.now().strftime("%H:%M:%S"),
            })
            self._save_history(current)
            total = len(current)

        final_lines = self._extract_nexus_video_lines(reply_text)
        script_eval = (
            evaluate_script_impact(
                final_lines,
                topic=user_text,
                target_duration_sec=requested_sec,
                style=active_style,
            )
            if final_lines
            else None
        )

        return {
            "status": "success",
            "reply": reply_text,
            "sender": "Başyönetmen Selim Bey",
            "model_used": model_ok,
            "active_wardrobe": self.active_wardrobe,
            "total_turns": total,
            "suggested_topic": self._extract_suggested_topic(reply_text),
            "degraded": model_ok == "yerel-emniyet-motoru",
            "style_routing": {
                "style_id": style_routing["style_id"],
                "style_name": active_style["name"],
                "mode": style_routing["mode"],
                "reason": style_routing["reason"],
            },
            "script_evaluation": script_eval,
        }

    def _extract_suggested_topic(self, text: str) -> Optional[str]:
        # Eğer Selim Bey başlık önerdiyse yakala
        m = re.search(r'(?:Konu|Başlık|Proje):\s*["«]?([^"\n»]+)["»]?', text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
        return None

    def get_status(self) -> Dict[str, Any]:
        self.keys = self._load_keys()
        return {
            "director_name": "Selim Bey",
            "title": "Tek Başyönetmen",
            "active_wardrobe": self.active_wardrobe,
            "last_model_used": self.last_model_used,
            "total_keys": len(self.keys),
            "models": [m for m in self.model_chain if m not in self._dead_models],
            "history_count": len(self._read_history()),
            "status": "online"
        }
