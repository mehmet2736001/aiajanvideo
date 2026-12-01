#!/usr/bin/env python3
"""
NEXUS Katalog CLI Aracı (Görev K-06)
====================================
Örnek Kullanım:
  python katalog/araclar/sorgula.py "Nur Suresi 34. ayet"
  python katalog/araclar/sorgula.py "571 Mekke şafağı Kutlu Doğum" --json
  python katalog/araclar/sorgula.py "Hira ilk vahiy" --arama --tur sfx --limit 8
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.katalog_service import (
    DEFAULT_KATALOG_DB_PATH,
    resolve_production_kit,
    search_catalog,
)

ALLOWED_TUR_TYPES = frozenset({"bg", "sfx", "anim", "text", "transition", "particle", "camera", "style"})


def _configure_utf8_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _print_recipe_summary(res: Dict[str, Any]) -> None:
    r = res["recipe"]
    bg = r.get("bg") or {}
    txt = r.get("text") or {}
    cam = r.get("camera") or {}
    tr = r.get("transition") or {}
    pt = r.get("particle") or {}
    st = r.get("style") or {}
    sfx = r.get("sfx") or {}

    print("=" * 72)
    print(f"NEXUS KATALOG REÇETESİ | Sorgu: {res['query']}")
    print(
        f"Süre: katalog={res['catalog_query_ms']} ms · toplam={res['elapsed_ms']} ms | "
        f"Su Bağlamı: {'EVET' if res['water_context'] else 'HAYIR (SU Engelli)'} | "
        f"Ses Kilidi: {'MELODİKSİZ' if not res['allow_melodic'] else 'MELODİK İZİNLİ'}"
    )
    print(f"Anlatıcı Kilidi: {res['voice_lock']['display']} [DEĞİŞTİRİLEMEZ]")
    if res["inferred_tags"]:
        print(f"Etiketler: {', '.join(res['inferred_tags'])}")

    vinfo = res.get("verse_info")
    if vinfo:
        print("-" * 72)
        print(f"Âyet: {vinfo.get('sourceLabel')}")
        if vinfo.get("tefsirSummary"):
            print(f"Meâl/Özet: {str(vinfo['tefsirSummary'])[:220]}")

    print("-" * 72)
    print(
        f"[BG]        {bg.get('id')} ({bg.get('ad')}) | "
        f"kalite={bg.get('kalite_sinifi')} | aile={bg.get('renderer_ailesi')} | skor={bg.get('skor')}"
    )
    if r.get("anim"):
        an = r["anim"]
        print(f"[ANIM]      {an.get('id')} ({an.get('ad')})")
    else:
        print(f"[ANIM]      YOK — {r.get('anim_suppressed_reason')}")
    print(f"[METİN]     {txt.get('id')} ({txt.get('ad')}) | zone={txt.get('alt_tur')}")
    print(f"[KAMERA]    {cam.get('runtime_id')} ({cam.get('ad')})")
    print(f"[GEÇİŞ]     {tr.get('runtime_id')} ({tr.get('ad')})")
    print(f"[PARÇACIK]  {pt.get('runtime_id')} ({pt.get('ad')})")
    print(f"[ÜSLUP]     {st.get('runtime_id')} ({st.get('ad')})")

    print("-" * 72)
    print("[3-KATMAN MELODİSİZ CC0 SFX PAKETİ]")
    for role_key, label in (("zemin", "1. Zemin"), ("gecis", "2. Geçiş"), ("vurgu", "3. Vurgu")):
        item = sfx.get(role_key)
        if not item:
            print(f"  {label}: -")
            continue
        sd = item.get("sfx_detay") or {}
        print(
            f"  {label}: {item.get('id')} | {item.get('ad')} | "
            f"tip={sd.get('ses_tipi')} · {sd.get('sure_sn')}s · {sd.get('onerilen_fader_db')} dB | "
            f"yol={item.get('dosya_yolu')} (disk={'OK' if item.get('eksiksiz_mi') else 'EKSİK'})"
        )
    print("=" * 72)


def _print_search_summary(res: Dict[str, Any]) -> None:
    print(
        f"NEXUS FTS5 ARAMA | '{res['query']}' -> {res['total_returned']} sonuç "
        f"({res['elapsed_ms']} ms, melodisiz={not res['allow_melodic']})"
    )
    for idx, it in enumerate(res["items"], start=1):
        extra = ""
        if it["tur"] == "sfx" and "sfx_detay" in it:
            sd = it["sfx_detay"]
            extra = f" | {sd['ses_tipi']} {sd['sure_sn']}s {sd['onerilen_fader_db']}dB"
        print(
            f" {idx:2d}. [{it['tur']:10s}] {it['id']} | {it['ad']} "
            f"(skor={it['skor']}, kalite={it['kalite_sinifi']}{extra})"
        )


def _emit_cli_error(message: str, as_json: bool) -> int:
    err = {"ok": False, "error": message}
    if as_json:
        print(json.dumps(err, ensure_ascii=False, indent=2))
    else:
        print(message, file=sys.stderr)
    return 2


def main() -> int:
    _configure_utf8_stdout()
    parser = argparse.ArgumentParser(description="NEXUS SQLite+FTS5 Katalog Sorgu Aracı")
    parser.add_argument("sorgu", help="Aranacak konu, sûre/âyet (ör. 'Nur Suresi 34. ayet') veya varlık ID")
    parser.add_argument("--json", action="store_true", help="Tam JSON çıktı ver")
    parser.add_argument("--arama", action="store_true", help="Tam reçete yerine ham FTS5 arama listesi ver")
    parser.add_argument("--tur", default=None, help="Varlık türü filtresi: bg,sfx,anim,text,transition,particle,camera,style")
    parser.add_argument("--limit", type=int, default=8, help="Döndürülecek aday sayısı (1..100, varsayılan: 8)")
    parser.add_argument("--db", default=DEFAULT_KATALOG_DB_PATH, help="Salt-okunur SQLite veritabanı yolu")
    parser.add_argument("--izinli-melodik", action="store_true", help="Melodik ses kilidini bilerek gevşet")
    parser.add_argument("--hizli", action="store_true", help="Haricî tefsir fihristini atlayıp salt DB sorgula")
    args = parser.parse_args()

    query_text = (args.sorgu or "").strip()
    if not query_text:
        return _emit_cli_error("Arama sorgusu boş olamaz.", bool(args.json))

    if args.tur:
        tur_tokens = [t.strip().lower() for t in str(args.tur).split(",") if t.strip()]
        invalid_turs = [t for t in tur_tokens if t not in ALLOWED_TUR_TYPES]
        if not tur_tokens or invalid_turs:
            return _emit_cli_error(f"Geçersiz --tur değeri: {invalid_turs or args.tur}", bool(args.json))

    safe_limit = max(1, min(100, int(args.limit)))
    try:
        if args.arama or args.tur:
            res = search_catalog(
                query_text,
                tur=args.tur,
                limit=safe_limit,
                allow_melodic=bool(args.izinli_melodik),
                include_verse_details=not args.hizli,
                db_path=str(args.db),
            )
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                _print_search_summary(res)
            return 0

        res = resolve_production_kit(
            query_text,
            limit_per_type=max(2, safe_limit),
            allow_melodic=bool(args.izinli_melodik),
            include_verse_details=not args.hizli,
            db_path=str(args.db),
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_recipe_summary(res)
        return 0
    except (FileNotFoundError, ValueError) as exc:
        return _emit_cli_error(str(exc), bool(args.json))


if __name__ == "__main__":
    raise SystemExit(main())
