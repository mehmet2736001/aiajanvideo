#!/usr/bin/env python3
"""
NEXUS Canlı Kurallar & Terminoloji Yönetim CLI Aracı
====================================================
Hem insan geliştiricilerin hem yapay zekâ ajanlarının yasaklı kelimeleri,
terim ikamelerini ve genel stüdyo kurallarını anlık güncelleyip diske
(`brain/studio_rules.json` + `yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md`) senkronize etmesi içindir.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.studio_rules import (  # noqa: E402
    CANLI_KURALLAR_MD_PATH,
    STUDIO_RULES_FILE,
    add_general_rule,
    add_terminology_rule,
    load_studio_rules,
    remove_general_rule,
    remove_terminology_rule,
    sync_rules_markdown,
)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="NEXUS Canlı Kurallar & Terminoloji CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("listele", help="Aktif kuralları ve yasaklı kelime ikamelerini listeler")
    p_list.add_argument("--json", action="store_true", help="JSON çıktısı ver")

    p_add_t = sub.add_parser("ikame-ekle", help="Yasaklı kelime ve ikame terimi anında ekler")
    p_add_t.add_argument("forbidden", help="Asla kullanılmayacak kelime/ifade")
    p_add_t.add_argument("replacement", help="Yerine kullanılacak kelime/ifade")
    p_add_t.add_argument("--not", dest="note", default="", help="Açıklama notu")
    p_add_t.add_argument("--alt-dize", action="store_true", help="Tam kelime yerine metin içindeki alt eşleşmeleri de değiştir")
    p_add_t.add_argument("--meale-uygulama", action="store_true", help="Kur'ân meâllerine dokunma, yalnızca anlatımda uygula")

    p_del_t = sub.add_parser("ikame-sil", help="Yasaklı kelime ikamesini kaldırır")
    p_del_t.add_argument("forbidden", help="Silinecek yasaklı kelime")

    p_add_g = sub.add_parser("kural-ekle", help="Genel stüdyo / üretim kuralı ekler")
    p_add_g.add_argument("rule", help="Kural metni")
    p_add_g.add_argument("--baslik", default="", help="Kısa başlık")
    p_add_g.add_argument("--kategori", default="Genel", help="Kural kategorisi")
    p_add_g.add_argument("--id", default="", help="İsteğe bağlı benzersiz ID")

    p_del_g = sub.add_parser("kural-sil", help="Genel stüdyo kuralını siler")
    p_del_g.add_argument("rule_id", help="Silinecek kural ID'si")

    sub.add_parser("esitle", help="yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md dosyasını brain/studio_rules.json ile senkronlar")

    args = parser.parse_args()

    if args.cmd == "listele":
        rules = load_studio_rules()
        if args.json:
            print(json.dumps(rules, ensure_ascii=False, indent=2))
        else:
            print(f"JSON: {STUDIO_RULES_FILE}")
            print(f"MD  : {CANLI_KURALLAR_MD_PATH}")
            print("Yasaklı İkameler:", len(rules.get("terminology_replacements") or []))
            for t in rules.get("terminology_replacements") or []:
                print(f"  - {t['forbidden']} -> {t['replacement']} (meal={t.get('apply_to_meals')})")
            print("Genel Kurallar:", len(rules.get("general_rules") or []))
            for g in rules.get("general_rules") or []:
                print(f"  - [{g['id']}] {g['title']}: {g['rule']}")
        return 0

    if args.cmd == "ikame-ekle":
        res = add_terminology_rule(
            args.forbidden,
            args.replacement,
            whole_word=not args.alt_dize,
            apply_to_meals=not args.meale_uygulama,
            note=args.note,
        )
        print(f"✓ İkame kaydedildi & senkronlandı: '{args.forbidden}' -> '{args.replacement}' (toplam={len(res['terminology_replacements'])})")
        return 0

    if args.cmd == "ikame-sil":
        res = remove_terminology_rule(args.forbidden)
        print(f"✓ İkame silindi: '{args.forbidden}' (kalan={len(res['terminology_replacements'])})")
        return 0

    if args.cmd == "kural-ekle":
        res = add_general_rule(args.rule, title=args.baslik, category=args.kategori, rule_id=args.id or None)
        print(f"✓ Kural kaydedildi & senkronlandı (toplam={len(res['general_rules'])})")
        return 0

    if args.cmd == "kural-sil":
        res = remove_general_rule(args.rule_id)
        print(f"✓ Kural silindi: '{args.rule_id}' (kalan={len(res['general_rules'])})")
        return 0

    if args.cmd == "esitle":
        rules = load_studio_rules()
        sync_rules_markdown(rules)
        print(f"✓ Eşitlendi: {CANLI_KURALLAR_MD_PATH}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
