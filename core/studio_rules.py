"""
NEXUS — Canlı Stüdyo Kuralları, Yasaklı Kelime / İkame ve Anlık Senkronizasyon Motoru
=====================================================================================
Tek doğruluk kaynağı: `brain/studio_rules.json`
Otomatik eşlenen belge: `yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md`

Amaç:
1. Kullanıcı veya herhangi bir yapay zekâ ajanı kalıcı bir kural ya da kelime yasağı
   verdiğinde (ör. "Videolarda asla 'tanrı' kelimesini kullanma, yerine 'ilâh' kullan"),
   hem JSON kural dosyasını hem `yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md`
   belgesini anında günceller.
2. Başyönetmen (`director_brain.py`), video üretim motoru (`orchestrator.py`),
   Kur'ân meâli servisi (`quran_verse_service.py`) ve Web Stüdyosu (`web/server.py`)
   dosya değişikliklerini her çağrıda mtime üzerinden otomatik algılar; yeniden başlatma
   gerekmeden ilk üretimde anında uygular.
"""

from __future__ import annotations

import os
import re
import threading
from datetime import datetime
from typing import Any, Dict, List, Optional

from core.utils import BASE_DIR, atomic_write_json, fold_tr_lower, read_json

STUDIO_RULES_FILE = os.path.join(BASE_DIR, "brain", "studio_rules.json")
CANLI_KURALLAR_MD_PATH = os.path.join(
    BASE_DIR, "yol_haritasi", "02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md"
)

_RULES_LOCK = threading.RLock()
_RULES_CACHE: Dict[str, Any] = {"path": "", "mtime_ns": -1, "data": None}

_TR_VOWELS = frozenset("aeıioöuüâîûAEIİOÖUÜÂÎÛ")
_TR_WORD_CLASS = "A-Za-zÇĞİÖŞÜçğıöşüâîûÂÎÛ"
_TR_NOUN_SUFFIX_PAT = (
    "lar|ler|ya|ye|yı|yi|yu|yü|nın|nin|nun|nün|ın|in|un|ün|"
    "da|de|ta|te|dan|den|tan|ten|sı|si|su|sü|yla|yle|dır|dir|dur|dür|tır|tir|tur|tür"
)


def _tr_upper(text: str) -> str:
    return (
        str(text)
        .replace("i", "İ")
        .replace("ı", "I")
        .replace("â", "Â")
        .replace("î", "Î")
        .replace("û", "Û")
        .upper()
    )


def _tr_capitalize(text: str) -> str:
    if not text:
        return ""
    first = _tr_upper(text[0])
    return first + text[1:]


def _default_studio_rules() -> Dict[str, Any]:
    return {
        "schema_version": 1,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "immutable_locks": [
            {
                "id": "ONLY_HANEFI_FIGURELESS",
                "title": "Hanefî %100 Figürsüzlük Kilidi",
                "description": "Tüm sahneler saf Remotion 2D Canvas + SVG ile çizilir; insan, yüz, el, canlı silüet veya yapay zeka video halüsinasyonu yasaktır.",
            },
            {
                "id": "NO_MELODIC_DEFAULT",
                "title": "Melodisiz & Enstrümansız SFX Kilidi",
                "description": "Varsayılan olarak 1.864 adet ritimsiz/melodisiz CC0 ses (`gurultu`, `tonal`) kullanılır; maksimum 3 katman ve konuşmada -8 dB ducking uygulanır.",
            },
            {
                "id": "VOICE_0069_IMMUTABLE",
                "title": "Kilitli Anlatıcı Sesi (#0069 10kalp)",
                "description": "#0069 (10kalp · deneme_77 · VA1-D2D65CDC) orijinal WAV kaydı bayt düzeyinde korunur.",
            },
            {
                "id": "ZAKIRUN_FONT_AND_ROSETTE",
                "title": "Zakirun-Regular & Âyet Sonu Gülü Standardı",
                "description": "Tüm Arapça Kur'ân metinleri Zakirun-Regular.ttf fontu ve AyetEndRosette âyet sonu gülü ile gösterilir.",
            },
            {
                "id": "TURSO_PRIMARY_MEAL",
                "title": "Diyanet Vakfı Birincil Meâl Referansı",
                "description": "Turso `translations` / yerel `kuran_master_fihrist_v2.db` üzerinden öncelikli referans `diyanet_vakfi` (`tr-vakfi`), yedek `kuran_yolu` seçilir.",
            },
            {
                "id": "CLEAN_PUBLIC_AND_CACHE_ISOLATION",
                "title": "Saf Ana Uygulama & cache/ İzolasyonu",
                "description": "Tüm render çıktıları (mp4, wav, kelimeler.json, pano.jpg, props.json), yüklemeler ve test kalıntıları yalnızca cache/ içinde tutulur; public/ klasöründe yalnızca fonts/, sfx/ ve assets/ kalır.",
            },
        ],
        "terminology_replacements": [],
        "general_rules": [
            {
                "id": "tr_kurani_saygi",
                "category": "Dil & İtikat",
                "title": "Ehl-i Sünnet & Doğru Türkçe",
                "rule": "Kur'ân âyetleri hadis gibi 'Efendimiz buyurdu ki' kalıbıyla sunulmaz; ters itikat tamlamaları ve robotik geçiş kalıpları kullanılmaz.",
                "updated_at": "2026-11-29 00:00:00",
            },
            {
                "id": "reels_safe_zone",
                "category": "Görsel & Tipografi",
                "title": "9:16 Dikey Güvenli Alan & Kontrast",
                "rule": "Tüm sahneler 1080x1920 30 FPS dikey formatta ve alt altyazılar bottom>=300px güvenli alanında üretilir.",
                "updated_at": "2026-11-29 00:00:00",
            },
        ],
    }


def _normalize_rules_payload(raw: Any) -> Dict[str, Any]:
    base = _default_studio_rules()
    if not isinstance(raw, dict):
        return base
    out = dict(base)
    if isinstance(raw.get("schema_version"), int):
        out["schema_version"] = raw["schema_version"]
    if raw.get("updated_at"):
        out["updated_at"] = str(raw["updated_at"])
    if isinstance(raw.get("immutable_locks"), list) and raw["immutable_locks"]:
        out["immutable_locks"] = raw["immutable_locks"]

    clean_terms: List[Dict[str, Any]] = []
    seen_f = set()
    for item in raw.get("terminology_replacements") or []:
        if not isinstance(item, dict):
            continue
        forb = str(item.get("forbidden") or "").strip()
        repl = str(item.get("replacement") or "").strip()
        if not forb or not repl:
            continue
        fkey = fold_tr_lower(forb)
        if fkey in seen_f:
            continue
        seen_f.add(fkey)
        clean_terms.append({
            "forbidden": forb,
            "replacement": repl,
            "whole_word": bool(item.get("whole_word", True)),
            "apply_to_meals": bool(item.get("apply_to_meals", True)),
            "note": str(item.get("note") or "").strip(),
            "updated_at": str(item.get("updated_at") or out["updated_at"]),
        })
    out["terminology_replacements"] = clean_terms

    if isinstance(raw.get("general_rules"), list):
        clean_general: List[Dict[str, Any]] = []
        seen_ids = set()
        for idx, gr in enumerate(raw["general_rules"]):
            if not isinstance(gr, dict):
                continue
            rtxt = str(gr.get("rule") or "").strip()
            if not rtxt:
                continue
            rid = re.sub(r"[^a-z0-9_-]+", "_", fold_tr_lower(str(gr.get("id") or f"rule_{idx + 1}"))).strip("_") or f"rule_{idx + 1}"
            if rid in seen_ids:
                rid = f"{rid}_{idx + 1}"
            seen_ids.add(rid)
            clean_general.append({
                "id": rid,
                "category": str(gr.get("category") or "Genel").strip() or "Genel",
                "title": str(gr.get("title") or rid).strip() or rid,
                "rule": rtxt,
                "updated_at": str(gr.get("updated_at") or out["updated_at"]),
            })
        out["general_rules"] = clean_general
    return out


def sync_rules_markdown(rules: Optional[Dict[str, Any]] = None, md_path: Optional[str] = None) -> str:
    """`brain/studio_rules.json` kurallarını insan ve yapay zekâ dostu `yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md` dosyasına yazar."""
    data = rules if rules is not None else load_studio_rules()
    target_md = md_path or CANLI_KURALLAR_MD_PATH
    lines = [
        "# NEXUS Kanunları — Canlı Stüdyo Kuralları ve Terminoloji Sözleşmesi",
        "",
        "> **Anayasa → Kanunlar → Yönetmelikler (Seviye 2: Kanunlar):**",
        "> Bu dosya `brain/studio_rules.json` üzerinden otomatik üretilir.",
        "> Yapay zekâ ajanları (`director_brain.py`), video üretim hattı (`orchestrator.py`), meâl servisi (`quran_verse_service.py`) ve Web Stüdyosu tüm kuralları buradaki tek kaynaktan anlık okur.",
        f"> Son güncelleme: `{data.get('updated_at', '')}`",
        "",
        "## 1. Yasaklı Kelimeler & Anlık Terim İkameleri",
        "",
    ]
    terms = data.get("terminology_replacements") or []
    if not terms:
        lines.append("- *(Henüz aktif kelime ikamesi eklenmedi. Örnek: `python katalog/araclar/kurallar.py ikame-ekle \"tanrı\" \"ilâh\"` veya Web Stüdyosu -> Ayarlar -> Kurallar sekmesinden anında eklenebilir.)*")
    else:
        lines.append("| Yasaklı İfade | Yerine Kullanılacak | Tam Kelime | Meâllere Uygula | Not |")
        lines.append("|---|---|---:|---:|---|")
        for t in terms:
            ww = "Evet" if t.get("whole_word", True) else "Hayır"
            am = "Evet" if t.get("apply_to_meals", True) else "Hayır"
            note = (t.get("note") or "-").replace("|", "/")
            lines.append(f"| `{t['forbidden']}` | **`{t['replacement']}`** | {ww} | {am} | {note} |")

    lines.extend(["", "## 2. Genel Stüdyo & Editoryal Kuralları", ""])
    generals = data.get("general_rules") or []
    if not generals:
        lines.append("- *(Ek genel kural tanımlanmadı.)*")
    else:
        for gr in generals:
            lines.append(f"- **[{gr['category']}] {gr['title']}** (`{gr['id']}`): {gr['rule']}")

    lines.extend(["", "## 3. Değişmez Çekirdek Kilitler", ""])
    for lk in data.get("immutable_locks") or []:
        lines.append(f"- **`{lk['id']}` — {lk['title']}:** {lk['description']}")

    lines.extend([
        "",
        "## 4. Anlık Güncelleme Komutları",
        "",
        "```powershell",
        "# Kelime yasağı / ikame ekle (anında diske, AI istemine ve video üretimine işler):",
        'python katalog/araclar/kurallar.py ikame-ekle "tanrı" "ilâh"',
        "",
        "# Genel üretim/üslup kuralı ekle:",
        'python katalog/araclar/kurallar.py kural-ekle "Sahne başlıklarında soru işareti kullan." --baslik "Başlık Vurgusu"',
        "",
        "# Aktif kuralları listele:",
        "python katalog/araclar/kurallar.py listele",
        "```",
        "",
    ])
    content = "\n".join(lines)
    os.makedirs(os.path.dirname(os.path.abspath(target_md)), exist_ok=True)
    tmp_md = f"{target_md}.tmp.{os.getpid()}.{threading.get_ident()}"
    with open(tmp_md, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    os.replace(tmp_md, target_md)
    return content


def load_studio_rules() -> Dict[str, Any]:
    """`STUDIO_RULES_FILE` içeriğini mtime kontrollü önbellekle anlık döndürür."""
    with _RULES_LOCK:
        path = STUDIO_RULES_FILE
        try:
            st = os.stat(path)
            mtime_ns = st.st_mtime_ns
        except OSError:
            mtime_ns = -1

        if (
            _RULES_CACHE["data"] is not None
            and _RULES_CACHE["path"] == path
            and _RULES_CACHE["mtime_ns"] == mtime_ns
            and mtime_ns >= 0
        ):
            return _RULES_CACHE["data"]

        if mtime_ns >= 0:
            raw = read_json(path, {})
            normalized = _normalize_rules_payload(raw)
        else:
            normalized = _default_studio_rules()
            atomic_write_json(path, normalized)
            try:
                mtime_ns = os.stat(path).st_mtime_ns
            except OSError:
                mtime_ns = -1

        if not os.path.exists(CANLI_KURALLAR_MD_PATH) and path == os.path.join(BASE_DIR, "brain", "studio_rules.json"):
            try:
                sync_rules_markdown(normalized)
            except OSError:
                pass

        _RULES_CACHE["path"] = path
        _RULES_CACHE["mtime_ns"] = mtime_ns
        _RULES_CACHE["data"] = normalized
        return normalized


def save_studio_rules(rules: Dict[str, Any], *, sync_md: bool = True) -> Dict[str, Any]:
    """Kural sözlüğünü atomik olarak kaydeder ve `yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md` dosyasını günceller."""
    with _RULES_LOCK:
        normalized = _normalize_rules_payload(rules)
        normalized["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        atomic_write_json(STUDIO_RULES_FILE, normalized)
        if sync_md:
            sync_rules_markdown(normalized)
        try:
            mtime_ns = os.stat(STUDIO_RULES_FILE).st_mtime_ns
        except OSError:
            mtime_ns = -1
        _RULES_CACHE["path"] = STUDIO_RULES_FILE
        _RULES_CACHE["mtime_ns"] = mtime_ns
        _RULES_CACHE["data"] = normalized
        return normalized


def add_terminology_rule(
    forbidden: str,
    replacement: str,
    *,
    whole_word: bool = True,
    apply_to_meals: bool = True,
    note: str = "",
) -> Dict[str, Any]:
    """Yasaklı kelime/ifade ve yerine kullanılacak kelimeyi anında kalıcı olarak kaydeder."""
    forb_clean = str(forbidden or "").strip()
    repl_clean = str(replacement or "").strip()
    if not forb_clean or not repl_clean:
        raise ValueError("Yasaklı kelime ve yerine geçecek ifade boş bırakılamaz.")
    cur = load_studio_rules()
    terms = [
        dict(t)
        for t in (cur.get("terminology_replacements") or [])
        if fold_tr_lower(t.get("forbidden", "")) != fold_tr_lower(forb_clean)
    ]
    terms.append({
        "forbidden": forb_clean,
        "replacement": repl_clean,
        "whole_word": bool(whole_word),
        "apply_to_meals": bool(apply_to_meals),
        "note": str(note or "").strip(),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    updated = dict(cur)
    updated["terminology_replacements"] = terms
    return save_studio_rules(updated)


def remove_terminology_rule(forbidden: str) -> Dict[str, Any]:
    target = fold_tr_lower(str(forbidden or "").strip())
    cur = load_studio_rules()
    terms = [
        dict(t)
        for t in (cur.get("terminology_replacements") or [])
        if fold_tr_lower(t.get("forbidden", "")) != target
    ]
    updated = dict(cur)
    updated["terminology_replacements"] = terms
    return save_studio_rules(updated)


def add_general_rule(
    rule_text: str,
    *,
    title: str = "",
    category: str = "Genel",
    rule_id: Optional[str] = None,
) -> Dict[str, Any]:
    clean_rule = str(rule_text or "").strip()
    if len(clean_rule) < 3:
        raise ValueError("Kural metni en az 3 karakter olmalıdır.")
    cur = load_studio_rules()
    generals = [dict(g) for g in (cur.get("general_rules") or [])]
    rid = re.sub(
        r"[^a-z0-9_-]+",
        "_",
        fold_tr_lower(rule_id or title or clean_rule[:36]),
    ).strip("_") or f"kural_{len(generals) + 1}"
    generals = [g for g in generals if g.get("id") != rid]
    generals.append({
        "id": rid,
        "category": str(category or "Genel").strip() or "Genel",
        "title": str(title or clean_rule[:42]).strip(),
        "rule": clean_rule,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    updated = dict(cur)
    updated["general_rules"] = generals
    return save_studio_rules(updated)


def remove_general_rule(rule_id: str) -> Dict[str, Any]:
    target = str(rule_id or "").strip()
    cur = load_studio_rules()
    generals = [dict(g) for g in (cur.get("general_rules") or []) if g.get("id") != target]
    updated = dict(cur)
    updated["general_rules"] = generals
    return save_studio_rules(updated)


def _match_turkish_case(sample: str, replacement: str) -> str:
    if not sample:
        return replacement
    letters = [ch for ch in sample if ch.isalpha()]
    if letters and all(ch.isupper() or ch in ("Â", "Î", "Û", "İ") for ch in letters):
        return _tr_upper(replacement)
    if sample[0].isupper() or sample[0] in ("İ", "Â", "Î", "Û"):
        return _tr_capitalize(replacement)
    return replacement


def _adapt_turkish_suffix(stem_forb: str, stem_repl: str, apostrophe: str, suffix: str) -> str:
    """Türkçe ünlüyle bitip ünsüzle devam eden gövde değişimlerinde eki doğal uyarlar (ör. tanrıya -> ilâha)."""
    if not suffix:
        return ""
    forb_ends_vowel = stem_forb[-1] in _TR_VOWELS
    repl_ends_vowel = stem_repl[-1] in _TR_VOWELS
    s_low = fold_tr_lower(suffix)
    adapted = suffix
    if forb_ends_vowel and not repl_ends_vowel and len(s_low) >= 2:
        if s_low.startswith(("y", "n", "s")) and s_low[1] in _TR_VOWELS:
            adapted = suffix[1:]
    return f"{apostrophe}{adapted}"


def _build_word_flex_pattern(phrase: str) -> str:
    """Türkçe I/İ ve şapkalı ünlü duyarlı büyük/küçük harf duyarsız desen üretir."""
    char_map = {
        "i": "[iİîÎ]",
        "İ": "[iİîÎ]",
        "ı": "[ıI]",
        "I": "[ıI]",
        "a": "[aAâÂ]",
        "â": "[aAâÂ]",
        "Â": "[aAâÂ]",
        "u": "[uUûÛ]",
        "û": "[uUûÛ]",
        "Û": "[uUûÛ]",
    }
    parts: List[str] = []
    for ch in phrase:
        if ch in char_map:
            parts.append(char_map[ch])
        else:
            parts.append(re.escape(ch))
    return "".join(parts)


def apply_terminology_rules(text: str, *, is_meal: bool = False) -> str:
    """
    Aktif tüm yasaklı kelime / terim ikame kurallarını metne uygular.
    Büyük/küçük harf biçimini ve Türkçe ek uyumunu korur.
    """
    if not text or not isinstance(text, str):
        return "" if text is None else str(text)
    rules = load_studio_rules()
    terms = rules.get("terminology_replacements") or []
    if not terms:
        return text

    out = text
    for term in terms:
        if is_meal and not term.get("apply_to_meals", True):
            continue
        forb = str(term.get("forbidden") or "").strip()
        repl = str(term.get("replacement") or "").strip()
        if not forb or not repl:
            continue

        core_pat = _build_word_flex_pattern(forb)
        if term.get("whole_word", True):
            pat = re.compile(
                rf"(?<![{_TR_WORD_CLASS}])({core_pat})((?:['’]?)(?:{_TR_NOUN_SUFFIX_PAT}))?(?![{_TR_WORD_CLASS}])",
                flags=re.IGNORECASE | re.UNICODE,
            )

            def _repl_word(m: re.Match[str], _f: str = forb, _r: str = repl) -> str:
                stem_match = m.group(1) or ""
                tail = m.group(2) or ""
                apost = ""
                suf = tail
                if tail.startswith(("'", "’")):
                    apost = tail[0]
                    suf = tail[1:]
                adapted_repl = _match_turkish_case(stem_match, _r)
                adapted_suf = _adapt_turkish_suffix(_f, _r, apost, suf)
                return f"{adapted_repl}{adapted_suf}"

            out = pat.sub(_repl_word, out)
        else:
            pat = re.compile(rf"({core_pat})", flags=re.IGNORECASE | re.UNICODE)
            out = pat.sub(lambda m, _r=repl: _match_turkish_case(m.group(1), _r), out)
    return out


def find_forbidden_terms_in_text(text: str, *, is_meal: bool = False) -> List[Dict[str, str]]:
    """Metinde yasaklı kelime ihlali varsa bulur (denetim & otomatik polisaj için)."""
    if not text or not isinstance(text, str):
        return []
    rules = load_studio_rules()
    terms = rules.get("terminology_replacements") or []
    hits: List[Dict[str, str]] = []
    for term in terms:
        if is_meal and not term.get("apply_to_meals", True):
            continue
        forb = str(term.get("forbidden") or "").strip()
        repl = str(term.get("replacement") or "").strip()
        if not forb or not repl:
            continue
        core_pat = _build_word_flex_pattern(forb)
        if term.get("whole_word", True):
            pat = re.compile(
                rf"(?<![{_TR_WORD_CLASS}])({core_pat})((?:['’]?)(?:{_TR_NOUN_SUFFIX_PAT}))?(?![{_TR_WORD_CLASS}])",
                flags=re.IGNORECASE | re.UNICODE,
            )
        else:
            pat = re.compile(rf"({core_pat})", flags=re.IGNORECASE | re.UNICODE)
        if pat.search(text):
            hits.append({"forbidden": forb, "replacement": repl})
    return hits


def build_rules_prompt_block() -> str:
    """Başyönetmen (`director_brain.py`) sistem istemine enjekte edilen canlı kural bloğu."""
    rules = load_studio_rules()
    parts: List[str] = ["--- [CANLI STÜDYO KURALLARI & TERMİNOLOJİ SÖZLEŞMESİ] ---"]
    terms = rules.get("terminology_replacements") or []
    if terms:
        parts.append("YASAKLI KELİMELER VE ZORUNLU İKAMELER (ASLA İHLAL ETME):")
        for t in terms:
            scope_note = "senaryo ve meâller dahil" if t.get("apply_to_meals", True) else "yalnızca anlatım metni"
            parts.append(f"- ASLA «{t['forbidden']}» kullanma; yerine mutlaka «{t['replacement']}» kullan ({scope_note}).")
    else:
        parts.append("Aktif özel kelime yasağı: Yok.")

    generals = rules.get("general_rules") or []
    if generals:
        parts.append("GENEL EDİTORYAL KURALLAR:")
        for g in generals:
            parts.append(f"- [{g['category']}] {g['title']}: {g['rule']}")

    parts.append(
        "CANLI KURAL GÜNCELLEME YETENEĞİ: Yönetmen gelecekte 'bundan sonra asla X kelimesini kullanma, Y kullan' "
        "veya kalıcı bir kural ekle dediğinde cevabının sonuna şu JSON bloğunu ekle ki sistem diski anında güncellesin:\n"
        '```nexus-update-rule\n{"terminology": {"forbidden": "X", "replacement": "Y", "apply_to_meals": true}}\n```'
    )
    return "\n".join(parts)
