"""
NEXUS — Kur'an Yolu Tefsiri & Master Fihrist SQLite Servisi
===========================================================
E:\\tursovertitabanımgüncel\\kuran_master_fihrist_v2.db veritabanından
(salt-okunur, sıfır API kotası, sıfır gecikme):
  1. Diyanet Kur'an Yolu Tefsiri (`tr-diyanet-kuran-yolu` — 6236 âyet)
  2. Kelime-kelime Arapça (`quran_diyanet`) + Türkçe (`text_turkish`) + Kök (`words` — 6236 âyet)
  3. 32 Kur'ân Mekânı (`quran_places` & `quran_place_ayahs`)
  4. FTS5 tam-metin tefsir araması (`fts_tafsirs`)
  5. Tefsir metninden Hanefî fıkhına %100 uygun 2D Canvas sahne ilhamı çıkarımı.
"""

from __future__ import annotations

import os
import re
import sqlite3
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from core.utils import fold_tr_lower

DEFAULT_FIHRIST_DB_PATH = os.environ.get(
    "KURAN_FIHRIST_DB_PATH",
    r"E:\tursovertitabanımgüncel\kuran_master_fihrist_v2.db",
)
KURAN_YOLU_EDITION_ID = "tr-diyanet-kuran-yolu"
ELMALILI_TAM_EDITION_ID = "tr-elmalili-tam-tefsir"

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")

# Kur'ân mekânı -> 2D Canvas arkaplan eşleşmesi
PLACE_ID_TO_BG: Dict[int, str] = {
    1: "bg_fatiha_kaaba_sanctuary",
    2: "bg_isra_haram_to_aqsa_night",
    3: "bg_medina_green_dome_dawn",
    4: "bg_araf_sinai_tecelli_light",
    5: "bg_taha_tuwa_sacred_valley",
    6: "bg_hud_noah_ark_cudi_dawn",
    7: "bg_alak_1_hira_iqra_first_revelation",
    8: "bg_tevbe_sevr_cave_sekine",
    9: "bg_maide_arafat_completion_dawn",
    10: "bg_mina_muzdelife_pilgrim_lanterns",
    11: "bg_mina_muzdelife_pilgrim_lanterns",
    12: "bg_safa_merve_say_corridor",
    13: "bg_enfal_bedir_purifying_rain",
    14: "bg_uhud_mountain_steadfast_dawn",
    18: "bg_sebe_marib_dam_garden",
    21: "bg_hicr_medain_salih_carved_cliffs",
    25: "bg_kehf_cave_sun_arc",
    27: "bg_bakara_parted_sea_corridor",
    31: "bg_kehf_zulkarneyn_iron_barrier",
}


def _clean_text(raw: str) -> str:
    if not raw:
        return ""
    txt = _HTML_TAG_RE.sub(" ", str(raw))
    return _WS_RE.sub(" ", txt).strip()


def is_fihrist_available(db_path: str = DEFAULT_FIHRIST_DB_PATH) -> bool:
    return bool(db_path and os.path.isfile(db_path))


def _connect_ro(db_path: str = DEFAULT_FIHRIST_DB_PATH) -> Optional[sqlite3.Connection]:
    if not is_fihrist_available(db_path):
        return None
    try:
        uri = f"{Path(db_path).resolve().as_uri()}?mode=ro"
        return sqlite3.connect(uri, uri=True, timeout=2.0)
    except Exception:
        try:
            return sqlite3.connect(db_path, timeout=2.0)
        except Exception:
            return None


def _sanitize_fts5_query(query: str) -> str:
    """SQLite FTS5 sözdizimi hatası doğuran karakterleri (`:`, `'`, `()`, `*`) ve NFD birleşik noktayı temizler."""
    pre = str(query or "").replace("İ\u0307", "İ").replace("i\u0307", "i")
    raw = unicodedata.normalize("NFC", pre)
    cleaned = re.sub(r"[\"'`:()\[\]{}*+\-^/\\,;!?]+", " ", raw)
    tokens = [
        tok
        for tok in cleaned.split()
        if tok and tok.upper() not in ("AND", "OR", "NOT", "NEAR")
    ]
    return " ".join(tokens[:12])


@lru_cache(maxsize=512)
def get_word_by_word_from_fihrist(
    surah_no: int,
    ayah_no: int,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Optional[List[Tuple[str, str]]]:
    """6236 âyetin tamamı için yerel fihristten kelime-kelime (arapca, turkce) döndürür."""
    if not (1 <= int(surah_no) <= 114 and 1 <= int(ayah_no) <= 286):
        return None
    con = _connect_ro(db_path)
    if not con:
        return None
    try:
        rows = con.execute(
            "SELECT COALESCE(NULLIF(quran_diyanet,''), quran_uthmani), text_turkish "
            "FROM words WHERE surah_id = ? AND ayah_id = ? ORDER BY CAST(word_id AS INTEGER)",
            (int(surah_no), int(ayah_no)),
        ).fetchall()
        out: List[Tuple[str, str]] = []
        for ar, tr in rows:
            ar_s = (ar or "").strip()
            tr_s = (tr or "").replace("''", "'").strip()
            if ar_s:
                out.append((ar_s, tr_s))
        return out or None
    except Exception:
        return None
    finally:
        con.close()


@lru_cache(maxsize=512)
def get_kuran_yolu_tefsir(
    surah_no: int,
    ayah_no: int,
    max_chars: int = 900,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Optional[Dict[str, Any]]:
    """Diyanet Kur'an Yolu Tefsiri (`tr-diyanet-kuran-yolu`) + ilgili Kur'ân mekânlarını döndürür."""
    if not (1 <= int(surah_no) <= 114 and 1 <= int(ayah_no) <= 286):
        return None
    con = _connect_ro(db_path)
    if not con:
        return None
    try:
        row = con.execute(
            "SELECT text FROM tafsirs WHERE surah_id = ? AND ayah_id = ? AND edition_id = ? LIMIT 1",
            (int(surah_no), int(ayah_no), KURAN_YOLU_EDITION_ID),
        ).fetchone()
        if not row or not row[0]:
            return None
        full_clean = _clean_text(row[0])
        summary = full_clean if len(full_clean) <= max_chars else full_clean[: max_chars - 1].rsplit(" ", 1)[0] + "…"

        places = con.execute(
            "SELECT p.place_id, p.name_tr, p.category, p.country "
            "FROM quran_place_ayahs pa JOIN quran_places p ON p.place_id = pa.place_id "
            "WHERE pa.surah_id = ? AND pa.ayah_id = ?",
            (int(surah_no), int(ayah_no)),
        ).fetchall()
        place_list = [
            {
                "placeId": int(pid),
                "nameTr": str(name_tr or ""),
                "category": str(cat or ""),
                "country": str(country or ""),
                "suggestedBg": PLACE_ID_TO_BG.get(int(pid)),
            }
            for pid, name_tr, cat, country in places
        ]
        return {
            "surahNo": int(surah_no),
            "ayahNo": int(ayah_no),
            "editionId": KURAN_YOLU_EDITION_ID,
            "editionName": "Diyanet Kur'an Yolu Tefsiri",
            "summary": summary,
            "fullLength": len(full_clean),
            "places": place_list,
            "suggestedBg": next((p["suggestedBg"] for p in place_list if p.get("suggestedBg")), None),
        }
    except Exception:
        return None
    finally:
        con.close()


def search_kuran_yolu_tefsir(
    query: str,
    limit: int = 5,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> List[Dict[str, Any]]:
    """Kur'an Yolu Tefsiri içinde FTS5 ile anında konu/kavram araması yapar."""
    q = _sanitize_fts5_query(query)
    if not q:
        return []
    con = _connect_ro(db_path)
    if not con:
        return []
    try:
        rows = con.execute(
            "SELECT t.surah_id, t.ayah_id, t.verse_key, t.text "
            "FROM fts_tafsirs f JOIN tafsirs t ON t.id = f.rowid "
            "WHERE f.edition_id = ? AND f.text MATCH ? LIMIT ?",
            (KURAN_YOLU_EDITION_ID, q, max(1, min(int(limit), 20))),
        ).fetchall()
        results: List[Dict[str, Any]] = []
        for s_id, a_id, vkey, txt in rows:
            clean = _clean_text(txt)
            snippet = clean if len(clean) <= 320 else clean[:319].rsplit(" ", 1)[0] + "…"
            results.append({
                "surahNo": int(s_id),
                "ayahNo": int(a_id),
                "verseKey": str(vkey),
                "snippet": snippet,
            })
        return results
    except Exception:
        return []
    finally:
        con.close()


@lru_cache(maxsize=128)
def _get_elmalili_surah_raw(
    surah_no: int,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> str:
    con = _connect_ro(db_path)
    if not con:
        return ""
    try:
        row = con.execute(
            "SELECT text FROM tafsirs WHERE edition_id = ? AND surah_id = ? LIMIT 1",
            (ELMALILI_TAM_EDITION_ID, int(surah_no)),
        ).fetchone()
        if not row or not row[0]:
            return ""
        return str(row[0]).replace("\\'", "'").replace('\\"', '"')
    except Exception:
        return ""
    finally:
        con.close()


def get_elmalili_ayah_tefsir(
    surah_no: int,
    ayah_no: int,
    max_chars: int = 3200,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Optional[Dict[str, Any]]:
    """
    Hak Dini Kur'an Dili (Elmalılı Muhammed Hamdi Yazır — 9/10 Cilt Tam Tefsir)
    sûre metninden `Meâl-i Şerifi` blok başlıklarını izleyerek ilgili TEK ÂYETİN (`ayah_no`)
    gerçek tefsir bölümünü çıkarır.
    """
    raw = _get_elmalili_surah_raw(surah_no, db_path=db_path)
    if not raw:
        return None

    # 1. `Meâl-i Şerifi` bloklarını bul (OCR boşluklu `Meâl-i Şer ifi` dahil) ve her bloğun gerçek âyet numaralarını çıkar
    blocks: List[Tuple[int, int, List[int]]] = []
    meal_matches = list(re.finditer(r"Me[aâ]\s*l-i\s+Ş\s*e\s*r\s*i\s*f\s*i", raw))
    if meal_matches:
        # Sûre başı -> ilk Meâl-i Şerifi öncesi (1 .. ilk Meâl-i Şerifi bloğundaki en küçük âyet - 1)
        first_pos = meal_matches[0].start()
        first_header = raw[meal_matches[0].end() : min(len(raw), meal_matches[0].end() + 1800)]
        first_nums = [int(n) for n in re.findall(r"(?:^|\n)\s*(\d{1,3})\s*\\?[-–.]\s+", first_header)]
        opening_end = (min(first_nums) - 1) if first_nums and min(first_nums) > 1 else 1
        if first_pos > 120:
            blocks.append((0, first_pos, list(range(1, max(1, opening_end) + 1))))
        for idx, m in enumerate(meal_matches):
            b_start = m.start()
            b_end = meal_matches[idx + 1].start() if idx + 1 < len(meal_matches) else len(raw)
            header_slice = raw[m.end() : min(b_end, m.end() + 4200)]
            # Yükseltme #171: Aynı Meâl-i Şerifi bloğu içinde `224-Sözünüzde` (tire sonrası boşluksuz) ile `229- Boşamak` (boşluklu) bir arada olabilir.
            # Mevcut boşluklu eşleşmeleri çoğaltmadan yalnızca daha erken konumda yer alan boşluksuz meâl cümle başlıklarını (`N-CapitalLower`) öne çek/ekle.
            pos_by_num: Dict[int, int] = {}
            spaced_pairs: List[Tuple[int, int]] = [
                (hm.start(), int(re.sub(r"\s+", "", hm.group(1))))
                for hm in re.finditer(r"(?:^|\n)\s*(\d(?:\s?\d){0,2})\s*\\?[-–.]\s+", header_slice)
            ]
            for pos, num in spaced_pairs:
                if num not in pos_by_num or pos < pos_by_num[num]:
                    pos_by_num[num] = pos
            raw_pairs: List[Tuple[int, int]] = list(spaced_pairs)
            for hm in re.finditer(
                r"(?:^|\n)\s*(\d(?:\s?\d){0,2})\s*\\?[-–](?=[\"'(“]*[A-ZÇĞİÖŞÜ](?:[a-zçğıöşü]|\s+[a-zçğıöşü]))",
                header_slice,
            ):
                num = int(re.sub(r"\s+", "", hm.group(1)))
                pos = hm.start()
                if num not in pos_by_num:
                    raw_pairs.append((pos, num))
                    pos_by_num[num] = pos
                elif pos < pos_by_num[num]:
                    raw_pairs = [
                        (pos, num) if (pn == num and pp == pos_by_num[num]) else (pp, pn)
                        for pp, pn in raw_pairs
                    ]
                    pos_by_num[num] = pos
            raw_pairs.sort(key=lambda item: item[0])
            raw_nums = [num for _, num in raw_pairs]
            if not raw_nums:
                raw_nums = [
                    int(re.sub(r"\s+", "", n))
                    for n in re.findall(r"(?:^|\n)\s*(\d(?:\s?\d){0,2})\s*\\?[-–]\s*(?=[A-ZÇĞİÖŞÜ\"'“(])", header_slice)
                ]
            if raw_nums:
                lead = raw_nums[0]
                nums = [n for n in raw_nums if lead <= n <= lead + 24]
            else:
                nums = []
            blocks.append((b_start, b_end, nums))

    target_block = None
    matched_exact = False
    a_int = int(ayah_no)

    def _pick_best_block(candidates: List[Tuple[int, int, List[int]]]) -> Tuple[int, int, List[int]]:
        if len(candidates) == 1:
            return candidates[0]
        # OCR baskılarında aynı Meâl-i Şerifi grubu yinelenip ilkinde gövde eksik/hatalı olabilir (örn. Bakara 142-145).
        # Gerçek alt başlığı (`{a_int}-`) gövdesinde barındıran ve daha uzun olan tefsir bloğunu tercih et.
        spaced_a = r"\s?".join(str(a_int))
        sub_check = re.compile(rf"(?:^|\n)\s*{spaced_a}\s*\\?[-–.]\s*(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
        def _score(cand: Tuple[int, int, List[int]]) -> Tuple[int, int]:
            bs, be, _ = cand
            txt = raw[bs:be]
            has_body = 1 if len(list(sub_check.finditer(txt))) >= 2 else 0
            return (has_body, be - bs)
        return max(candidates, key=_score)

    # 1. geçiş: tam âyet numarası eşleşmesi önceliklidir
    exact_cands = [blk for blk in blocks if a_int in blk[2]]
    in_header_nums = bool(exact_cands)
    if exact_cands:
        target_block = _pick_best_block(exact_cands)
        matched_exact = True
    # 2. geçiş: tam eşleşme yoksa dar aralık eşleşmesi
    if target_block is None:
        range_cands = [blk for blk in blocks if blk[2] and min(blk[2]) <= a_int <= max(blk[2])]
        if range_cands:
            target_block = _pick_best_block(range_cands)
            matched_exact = True
    # 3. geçiş: Meâl-i Şerifi başlığı atlanmış ara âyetler (ör. Bakara 203-212: önceki bloğun bitimiyle sonraki bloğun başı arası)
    if target_block is None and blocks:
        enclosing_cands = []
        for idx, blk in enumerate(blocks):
            if not blk[2]:
                continue
            hi_cur = max(blk[2])
            next_lo = min(blocks[idx + 1][2]) if idx + 1 < len(blocks) and blocks[idx + 1][2] else (a_int + 1)
            if hi_cur < a_int < next_lo:
                enclosing_cands.append(blk)
        if enclosing_cands:
            target_block = enclosing_cands[0]

    if target_block:
        b_start, b_end, nums = target_block
        block_text = raw[b_start:b_end]
        # Blok Meâl-i Şerifi ile başlıyorsa ve özet listesinin ardından gerçek `\n{a_int}-` alt tefsir maddesi geliyorsa orayı hedefle
        body_match = None
        sub_matches: List[re.Match[str]] = []
        if block_text.startswith("Meâl-i") and a_int >= 4:
            spaced_a = r"\s?".join(str(a_int))
            sub_pat = re.compile(rf"(?:^|\n)\s*{spaced_a}\s*\\?[-–.]\s*(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
            sub_matches = list(sub_pat.finditer(block_text))
            if len(sub_matches) < 2 and in_header_nums:
                sub_pat_relaxed = re.compile(rf"(?:^|\n)\s*{spaced_a}\s*(?:\\?[-–.]\s*|\s+)(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
                sub_matches = list(sub_pat_relaxed.finditer(block_text))
            # Yükseltme #175: Çoklu Meâl-i Şerifi grubunun ara âyetlerinde tire düşmüş satır başı gövde başlığını (`\n228Şimdi`) yakala; grup sonu (`97-98`) dilimini bozmaz
            if len(sub_matches) == 1 and in_header_nums and nums and a_int < max(nums):
                fused_pat = re.compile(rf"(?:^|(?<=\n))[ \t]*{spaced_a}(?=[A-ZÇĞİÖŞÜ][a-zçğıöşü])")
                fused_after = [fm for fm in fused_pat.finditer(block_text) if fm.start() > sub_matches[0].end()]
                if fused_after:
                    sub_matches = [sub_matches[0], fused_after[0]]
            cand = None
            if len(sub_matches) >= 2 and sub_matches[0].start() < 4200:
                cand = sub_matches[1]
                # OCR baskılarında nadiren bir önceki âyetin giriş paragrafı yanlışlıkla `a_int-` başlığıyla tekrar edip
                # gerçek tefsir `a_int+1-` başlığının altında birleşmiş olabilir (örn. Bakara 125 -> 126).
                if a_int > 4:
                    prev_pat = re.compile(rf"(?:^|\n)\s*{a_int - 1}\s*[-–.]\s*(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
                    prev_matches = list(prev_pat.finditer(block_text))
                    if len(prev_matches) >= 2 and prev_matches[0].start() < 4200:
                        prev_head = _clean_text(block_text[prev_matches[1].end() : prev_matches[1].end() + 140])[:90]
                        cand_head = _clean_text(block_text[cand.end() : cand.end() + 140])[:90]
                        if len(prev_head) >= 50 and prev_head == cand_head:
                            shifted_pat = re.compile(rf"(?:^|\n)\s*{a_int + 1}\s*[-–.]\s*(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
                            shifted_matches = list(shifted_pat.finditer(block_text))
                            if len(shifted_matches) >= 2:
                                cand = shifted_matches[1]
            elif not in_header_nums:
                if sub_matches:
                    # Başlıksız devam eden ara âyetin tefsir maddesi doğrudan gövde içinde tek eşleşme olarak başlar (örn. Bakara 203-210)
                    after_header = [m for m in sub_matches if m.start() >= 2500]
                    cand = after_header[0] if after_header else sub_matches[-1]
                    matched_exact = True
                else:
                    # OCR baskısında bir önceki âyetin numarası iki kez basılmış olabilir (örn. Bakara 212'nin `2 11-` olarak basılması)
                    for back_k in (1, 2):
                        if a_int - back_k < 4:
                            break
                        prev_sp = r"\s?".join(str(a_int - back_k))
                        prev_sp_pat = re.compile(rf"(?:^|\n)\s*{prev_sp}\s*\\?[-–.]\s*(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
                        prev_body = [m for m in prev_sp_pat.finditer(block_text) if m.start() >= 2500]
                        if len(prev_body) > back_k:
                            cand = prev_body[back_k]
                            matched_exact = True
                            break
            if cand is not None:
                spaced_next = r"\s?".join(str(a_int + 1))
                next_sub_pat = re.compile(rf"\n\s*{spaced_next}\s*(?:[-–.]\s*|\s+)(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
                m_nxt = next_sub_pat.search(block_text, pos=cand.end())
                cand_end = m_nxt.start() if m_nxt else min(len(block_text), cand.start() + max_chars * 2)
                if not m_nxt and cand.start() >= 2500:
                    # OCR baskısında sonraki âyet aynı numarayla tekrar edildiyse (örn. 211 sonrası `2 11-`), orada kes
                    dup_cur_pat = re.compile(rf"\n\s*{spaced_a}\s*[-–.]\s*(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
                    m_dup = dup_cur_pat.search(block_text, pos=cand.end())
                    if m_dup:
                        cand_end = min(cand_end, m_dup.start())
                if cand_end - cand.start() >= 100:
                    body_match = (cand.start(), min(cand_end, cand.start() + max_chars * 2))

        if body_match is not None:
            excerpt_raw = block_text[body_match[0] : body_match[1]]
        elif len(nums) > 1 and a_int in nums:
            # Yükseltme #165: Meâl-i Şerifi grubundan sonra gelen sonraki âyetin (`max(nums)+1-`) gövdesine taşmayı engelle
            group_end = len(block_text)
            spaced_next_grp = r"\s?".join(str(max(nums) + 1))
            nxt_grp_pat = re.compile(rf"\n\s*{spaced_next_grp}\s*[-–.]\s*(?=[A-Za-zÇĞİÖŞÜçğıöşü\"'“(])")
            m_grp_end = nxt_grp_pat.search(block_text, pos=min(len(block_text), 4200))
            if m_grp_end:
                group_end = m_grp_end.start()
            if m_grp_end and sub_matches and len(sub_matches) == 1:
                hdr_start = sub_matches[0].start()
                spaced_next_in_hdr = r"\s?".join(str(a_int + 1))
                nxt_in_hdr = re.search(rf"\n\s*{spaced_next_in_hdr}\s*[-–.]", block_text[hdr_start + 3 :])
                hdr_end = hdr_start + 3 + nxt_in_hdr.start() if nxt_in_hdr else min(len(block_text), hdr_start + 900)
                meal_snippet = block_text[hdr_start : min(hdr_end, hdr_start + 900)].strip()
                body_tail_start = max(sub_matches[0].end(), group_end - max_chars)
                excerpt_raw = meal_snippet + "\n\n" + block_text[body_tail_start:group_end]
            else:
                pos_in_group = nums.index(a_int)
                slice_start = int(group_end * (pos_in_group / float(len(nums))))
                excerpt_raw = block_text[slice_start : min(group_end, slice_start + max_chars * 2)]
        elif len(nums) > 1 and min(nums) <= a_int <= max(nums):
            span = max(1, max(nums) - min(nums) + 1)
            slice_start = int(len(block_text) * ((a_int - min(nums)) / float(span)))
            excerpt_raw = block_text[slice_start : slice_start + max_chars * 2]
        else:
            excerpt_raw = block_text[: max_chars * 2]
    else:
        # `Meâl-i Şerifi` yoksa sûre metninde orantılı konumdan ilgili kesiti al
        con = _connect_ro(db_path)
        ayah_count = 7
        if con:
            try:
                r = con.execute("SELECT ayah_count FROM surahs WHERE surah_id = ?", (int(surah_no),)).fetchone()
                if r and r[0]:
                    ayah_count = max(1, int(r[0]))
            finally:
                con.close()
        frac = max(0.0, min(0.95, (a_int - 1) / float(ayah_count)))
        start_idx = int(len(raw) * frac)
        excerpt_raw = raw[start_idx : start_idx + max_chars * 2]

    clean = _clean_text(excerpt_raw)
    excerpt = clean if len(clean) <= max_chars else clean[: max_chars - 1].rsplit(" ", 1)[0] + "…"
    return {
        "surahNo": int(surah_no),
        "ayahNo": a_int,
        "editionId": ELMALILI_TAM_EDITION_ID,
        "editionName": "Hak Dini Kur'an Dili (Elmalılı Tam Tefsir)",
        "matchedExactHeading": matched_exact,
        "surahTotalChars": len(raw),
        "excerpt": excerpt,
    }


def get_ayah_by_ordinal(
    ordinal: int,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Optional[Dict[str, Any]]:
    """1..6236 kesin sıra numarasına göre TEK ÂYETİN temel bilgisini (asla atlamadan) döndürür."""
    ord_i = int(ordinal)
    if ord_i < 1 or ord_i > 6236:
        return None
    con = _connect_ro(db_path)
    if not con:
        return None
    try:
        row = con.execute(
            "SELECT a.surah_id, a.ayah_id, a.verse_key, COALESCE(NULLIF(a.quran_diyanet,''), a.quran_uthmani), s.sure_name "
            "FROM ayahs a JOIN surahs s ON s.surah_id = a.surah_id "
            "ORDER BY a.surah_id ASC, a.ayah_id ASC LIMIT 1 OFFSET ?",
            (ord_i - 1,),
        ).fetchone()
        if not row:
            return None
        return {
            "ordinal": ord_i,
            "surahNo": int(row[0]),
            "ayahNo": int(row[1]),
            "verseKey": str(row[2]),
            "arabic": str(row[3] or ""),
            "surahName": str(row[4] or ""),
        }
    except Exception:
        return None
    finally:
        con.close()


_MEAL_EDITION_BY_KEY: Dict[str, str] = {
    "diyanet_vakfi": "tr-vakfi",
    "kuran_yolu": "tr-diyanet-yeni",
    "hayrat_nesriyat": "tr-hayrat",
    "omer_nasuhi": "tr-bilmen",
    "suleyman_ates": "tr-ates",
    "elmalili": "tr-elmalili",
}
_MEAL_KEY_BY_EDITION: Dict[str, str] = {v: k for k, v in _MEAL_EDITION_BY_KEY.items()}


def get_mealler_from_fihrist(
    surah_no: int,
    ayah_no: int,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Dict[str, str]:
    """
    Yerel SQLite fihrist `translations` tablosundan tek ayet (SSSAAA) için 5+1 Türkçe meâli döndürür.
    Ağ bağlantısı olmadığında Turso çevrimdışı yedeği olarak kullanılır.
    """
    con = _connect_ro(db_path)
    if not con:
        return {}
    ayet_id = f"{int(surah_no):03d}{int(ayah_no):03d}"
    out: Dict[str, str] = {}
    try:
        rows = con.execute(
            "SELECT edition_id, text FROM translations WHERE ayet_id = ? "
            "AND edition_id IN ('tr-vakfi', 'tr-diyanet-yeni', 'tr-hayrat', 'tr-bilmen', 'tr-ates', 'tr-elmalili')",
            (ayet_id,),
        ).fetchall()
        for ed, txt in rows:
            key = _MEAL_KEY_BY_EDITION.get(str(ed or "").strip())
            cleaned = _clean_text(str(txt or ""))
            if key and cleaned:
                out[key] = cleaned
    except Exception:
        return {}
    finally:
        con.close()
    return out


def get_full_ayah_tefsir_bundle(
    ordinal: int,
    elmalili_max_chars: int = 3200,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Optional[Dict[str, Any]]:
    """Tek bir âyet için (ordinal 1..6236) Kur'an Yolu Meali + Elmalılı Hak Dini Tam Tefsiri + Kelime-Kelime + Mekân paketi."""
    meta = get_ayah_by_ordinal(ordinal, db_path=db_path)
    if not meta:
        return None
    s_no, a_no = meta["surahNo"], meta["ayahNo"]
    return {
        **meta,
        "kuranYolu": get_kuran_yolu_tefsir(s_no, a_no, db_path=db_path),
        "elmalili": get_elmalili_ayah_tefsir(s_no, a_no, max_chars=elmalili_max_chars, db_path=db_path),
        "words": get_word_by_word_from_fihrist(s_no, a_no, db_path=db_path) or [],
    }


_IN_SURAH_STOPWORDS = frozenset({
    "suresi", "suresinde", "suresindeki", "suresinin", "surede", "rabbimiz", "buyurur",
    "buyuruyor", "allah", "gibi", "ancak", "icin", "olan", "olarak", "uzere", "kadar",
    "bunu", "onun", "sizin", "bizim", "onlar", "daha", "sonra", "once", "fakat", "cunku",
    "hakkinda", "ayet", "ayeti", "ayetinde", "kuran", "peygamber", "efendimiz", "dedi",
    "derler", "kendi", "bize", "size", "sana", "bana", "olanlar", "sey", "seyi", "butun",
})


def _norm_ascii_fihrist(text: str) -> str:
    s = fold_tr_lower(text)
    for a, b in (("ş", "s"), ("ğ", "g"), ("ü", "u"), ("ö", "o"), ("ç", "c"), ("ı", "i"), ("â", "a"), ("î", "i"), ("û", "u")):
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


@lru_cache(maxsize=128)
def _get_surah_ayah_texts(
    surah_no: int,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Tuple[Tuple[int, str], ...]:
    """Bir sûredeki tüm âyetlerin Kur'an Yolu meâli + kelime-kelime Türkçe birleşimini önbellekli döndürür."""
    con = _connect_ro(db_path)
    if not con:
        return ()
    try:
        tafsir_rows = con.execute(
            "SELECT ayah_id, text FROM tafsirs WHERE surah_id = ? AND edition_id = ? ORDER BY ayah_id ASC",
            (int(surah_no), KURAN_YOLU_EDITION_ID),
        ).fetchall()
        word_rows = con.execute(
            "SELECT ayah_id, GROUP_CONCAT(text_turkish, ' ') FROM words WHERE surah_id = ? GROUP BY ayah_id",
            (int(surah_no),),
        ).fetchall()
        words_by_ayah = {int(aid): str(txt or "") for aid, txt in word_rows}
        out: List[Tuple[int, str]] = []
        seen: set[int] = set()
        for aid, txt in tafsir_rows:
            a_i = int(aid)
            seen.add(a_i)
            # Kur'an Yolu metninin ilk ~550 karakteri doğrudan meâli içerir
            meal_head = _clean_text(str(txt or ""))[:550]
            combined = _norm_ascii_fihrist(meal_head + " " + words_by_ayah.get(a_i, ""))
            out.append((a_i, combined))
        for a_i, wtxt in sorted(words_by_ayah.items()):
            if a_i not in seen:
                out.append((a_i, _norm_ascii_fihrist(wtxt)))
        return tuple(out)
    except Exception:
        return ()
    finally:
        con.close()


def find_best_ayah_in_surah(
    surah_no: int,
    query_text: str,
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Optional[int]:
    """
    Sinema Planı Görev #1: Sûre adı verilip âyet numarası yazılmadığında körü körüne 1. âyete düşmek yerine
    o sûre içinde meâl/kelime köklerine en iyi uyan gerçek âyet numarasını yerel SQLite fihristten bulur.
    """
    if not (1 <= int(surah_no) <= 114) or not query_text:
        return None
    ayah_texts = _get_surah_ayah_texts(int(surah_no), db_path=db_path)
    if not ayah_texts:
        return None
    q_norm = _norm_ascii_fihrist(query_text)
    raw_toks = [t for t in q_norm.split() if len(t) >= 4 and t not in _IN_SURAH_STOPWORDS]
    # Tekrar eden belirteçleri temizle
    toks = list(dict.fromkeys(raw_toks))
    if not toks:
        return None

    bigrams = [f"{toks[i]} {toks[i + 1]}" for i in range(len(toks) - 1)]
    best_ayah: Optional[int] = None
    best_score = 0.0
    best_hits = 0

    for ayah_id, hay in ayah_texts:
        if not hay:
            continue
        hay_words = set(hay.split())
        score = 0.0
        matched_toks = 0
        for tok in toks:
            if tok in hay_words:
                score += 2.2
                matched_toks += 1
            elif len(tok) >= 5 and tok[:5] in hay:
                score += 1.25
                matched_toks += 1
        for bg in bigrams:
            if bg in hay:
                score += 2.5
        if score > best_score or (score == best_score and matched_toks > best_hits):
            best_score = score
            best_hits = matched_toks
            best_ayah = ayah_id

    if best_ayah is not None and (best_hits >= 2 or (len(toks) <= 2 and best_score >= 2.2)):
        return best_ayah
    return None


_TRIVIAL_TR_GLOSS = frozenset({
    "ve", "ki", "o", "bu", "şu", "de", "da", "ile", "için", "gibi", "ise", "ama",
    "fakat", "bir", "olarak", "daha", "çok", "her", "kendi", "onlar", "biz", "sen",
    "ben", "siz", "muhakkak", "gerçekten", "elbette", "şüphesiz",
})


def _extract_concise_sentences(raw_text: str, max_sentences: int = 2, max_chars: int = 340) -> str:
    """Tefsir metninden başlık/numara gürültüsünü temizleyip en özlü 1–2 hikmet cümlesini seçer."""
    cleaned = _clean_text(raw_text)
    if not cleaned:
        return ""
    # Meâl başlığı tekrarını atlamak için anlamlı açıklama cümlelerini ayır
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", cleaned) if len(p.strip()) >= 28]
    if not parts:
        return cleaned[:max_chars].strip()
    picked: List[str] = []
    total = 0
    for p in parts:
        # Sadece âyet numarası veya parantezli meâl başlığıysa sonrakini tercih et
        if not picked and len(parts) > 2 and (p.startswith(("(", "[", "Âyet", "Ayet", "Meâl", "Meal")) or re.match(r"^\d+[:.\-]", p)):
            continue
        if total + len(p) + 1 > max_chars and picked:
            break
        picked.append(p)
        total += len(p) + 1
        if len(picked) >= max_sentences:
            break
    out = " ".join(picked or parts[:1]).strip()
    return out[:max_chars].rstrip(" ,;:")


def extract_storytelling_pearls(
    surah_no: int,
    ayah_no: int,
    *,
    preferred_meal: str = "diyanet_vakfi",
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Dict[str, Any]:
    """
    Bir sûre/âyet için senaryo yazarının kalbe dokunan derinlik kurabilmesi adına:
    1) En vurucu Arapça–Türkçe kelime/kök karşılıklarını,
    2) Elmalılı veya Kur'an Yolu tefsirinden özlü hikmet özetini,
    3) Varsa Kur'ân mekânı atmosfer ipucunu
    yerel Fihrist ve/veya canlı Turso üzerinden sıfır ek AI kotasıyla çıkarır.
    """
    s_no = int(surah_no)
    a_no = int(ayah_no)
    if not (1 <= s_no <= 114 and 1 <= a_no <= 286):
        return {"ok": False, "surahNo": s_no, "ayahNo": a_no, "promptBlock": ""}

    # 1. Kelime-kelime Arapça/Türkçe (önce yerel fihrist, yoksa Turso lookup_verse)
    wbw = get_word_by_word_from_fihrist(s_no, a_no, db_path=db_path) or []
    arabic_text = ""
    primary_meal = ""
    surah_name = ""
    try:
        from core.quran_verse_service import lookup_verse

        v = lookup_verse(s_no, a_no, preferred_meal=preferred_meal)
        if isinstance(v, dict):
            arabic_text = str(v.get("arabicText") or v.get("arabic") or "").strip()
            primary_meal = str(v.get("primaryMeal") or v.get("meal") or v.get("turkish") or "").strip()
            surah_name = str(v.get("surahName") or "").strip()
            if not wbw and isinstance(v.get("wordByWord"), list):
                wbw = [
                    (str(item.get("ar") or item.get("arabic") or ""), str(item.get("tr") or item.get("turkish") or ""))
                    for item in v["wordByWord"]
                    if isinstance(item, dict)
                ]
    except Exception:
        pass

    key_words: List[Dict[str, str]] = []
    seen_tr: set[str] = set()
    for ar, tr in wbw:
        ar_c = str(ar or "").strip()
        tr_c = str(tr or "").strip()
        tr_low = fold_tr_lower(re.sub(r"[^a-zA-ZçğıöşüÇĞİÖŞÜâîûÂÎÛ\s]", " ", tr_c)).strip()
        toks = [t for t in tr_low.split() if len(t) >= 4 and t not in _TRIVIAL_TR_GLOSS]
        if ar_c and toks and tr_low not in seen_tr:
            seen_tr.add(tr_low)
            key_words.append({"arabic": ar_c, "turkish": tr_c})
        if len(key_words) >= 4:
            break

    # 2. Tefsir incisi (Elmalılı Tam Tefsir veya Kur'an Yolu) + Kur'ân mekânı
    tafsir_insight = ""
    tafsir_source = ""
    place_hint = ""
    con = _connect_ro(db_path)
    if con:
        try:
            for ed_id, ed_label in (
                (ELMALILI_TAM_EDITION_ID, "Elmalılı Hamdi Yazır Tefsiri"),
                (KURAN_YOLU_EDITION_ID, "Diyanet Kur'an Yolu Tefsiri"),
            ):
                row = con.execute(
                    "SELECT text FROM tafsirs WHERE surah_id = ? AND ayah_id = ? AND edition_id = ? LIMIT 1",
                    (s_no, a_no, ed_id),
                ).fetchone()
                if row and row[0]:
                    tafsir_insight = _extract_concise_sentences(str(row[0]), max_sentences=2, max_chars=340)
                    if tafsir_insight:
                        tafsir_source = ed_label
                        break
            prow = con.execute(
                "SELECT p.name_tr FROM quran_places p "
                "JOIN quran_place_ayahs pa ON pa.place_id = p.id "
                "WHERE pa.surah_id = ? AND pa.ayah_id = ? LIMIT 1",
                (s_no, a_no),
            ).fetchone()
            if prow and prow[0]:
                place_hint = str(prow[0]).strip()
        except Exception:
            pass
        finally:
            con.close()

    lines_out = [f"Âyet Referansı: {surah_name or f'Sûre {s_no}'} {s_no}:{a_no}"]
    if primary_meal:
        lines_out.append(f"- Diyanet Vakfı Meâli: \"{primary_meal}\"")
    if key_words:
        kw_str = " | ".join(f"{k['arabic']} = {k['turkish']}" for k in key_words[:3])
        lines_out.append(f"- Kilit Kelime/Kök İncileri: {kw_str}")
    if tafsir_insight:
        lines_out.append(f"- Tefsir Hikmeti ({tafsir_source}): {tafsir_insight}")
    if place_hint:
        lines_out.append(f"- Kur'ân Mekânı Atmosferi: {place_hint}")
    lines_out.append(
        "- Kullanım Talimatı: Akademik ders gibi özetleme; bu kök/tefsir derinliğinden YALNIZCA tek bir "
        "'meğer bu kelime bunu anlatıyormuş' parıltısı süzüp duru Türkçe ile insanın kalbine bağla."
    )

    return {
        "ok": bool(primary_meal or key_words or tafsir_insight),
        "surahNo": s_no,
        "ayahNo": a_no,
        "surahName": surah_name,
        "arabicText": arabic_text,
        "primaryMeal": primary_meal,
        "keyWords": key_words,
        "tafsirSource": tafsir_source,
        "tafsirInsight": tafsir_insight,
        "placeHint": place_hint,
        "promptBlock": "\n".join(lines_out),
    }


def extract_storytelling_pearls_for_topic(
    topic_text: str,
    *,
    preferred_meal: str = "diyanet_vakfi",
    db_path: str = DEFAULT_FIHRIST_DB_PATH,
) -> Optional[Dict[str, Any]]:
    """Kullanıcı isteminden sûre/âyet referansını bulup `extract_storytelling_pearls()` döndürür."""
    if not topic_text or not str(topic_text).strip():
        return None
    try:
        from core.orchestrator import detect_quote_and_source
        from core.quran_verse_service import _SURAH_ALIASES, _norm_tr

        q = detect_quote_and_source(str(topic_text), project_title=str(topic_text))
        if isinstance(q, dict) and q.get("quoteType") == "verse":
            src = str(q.get("quoteSource") or "")
            # "BAKARA SÛRESİ · 186" -> surah_no=2, ayah_no=186
            m_src = re.match(r"(.+?)\s+S[UÛ]RES[İI](?:\s*·\s*(\d{1,3}))?", src, flags=re.IGNORECASE)
            if m_src:
                s_key = _norm_tr(m_src.group(1))
                s_no = _SURAH_ALIASES.get(s_key)
                if s_no:
                    a_no = int(m_src.group(2)) if m_src.group(2) else 0
                    if a_no <= 0:
                        a_no = find_best_ayah_in_surah(s_no, str(topic_text), db_path=db_path) or 1
                    return extract_storytelling_pearls(s_no, a_no, preferred_meal=preferred_meal, db_path=db_path)
    except Exception:
        pass
    return None



