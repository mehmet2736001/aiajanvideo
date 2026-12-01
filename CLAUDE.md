# CLAUDE.md

Projeyi devralan Claude ajanları için ana harita ve kurallar aşağıdaki tek noktadan yüklenir:

- @00_ONCE_BUNU_OKU.md
- @yol_haritasi/01_ANAYASA_DEGISMEZ_KURALLAR.md
- @yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md
- @yol_haritasi/04_YONETMELIK_GELISTIRME_MIMARI.md

## Hızlı Protokol
- Yeni kelime yasağı/ikamesi için anında çalıştır: `python katalog/araclar/kurallar.py ikame-ekle "yasak" "yeni"`
- Tüm üretim & test çıktıları `cache/` altında tutulur; `public/` yalnız `fonts/`, `sfx/`, `assets/` içerir.
- Değişiklik sonrası doğrula: `dogrula.py`, `ruff check --select F,E722,ASYNC230`, `pytest -q`, `npx tsc --noEmit`.
- Gizli anahtar dosyalarını (`api_keys.json`, `turso_credentials.json`, `data/turso_quran_secret.json`) asla yazdırma.
