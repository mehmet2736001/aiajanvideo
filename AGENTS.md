# AGENTS.md — AI Ajanı Giriş Köprüsü

Bu depodaki **tek yetkili anasayfa kılavuzu** kök dizindeki [`00_ONCE_BUNU_OKU.md`](00_ONCE_BUNU_OKU.md) dosyasıdır.

## Zorunlu Başlangıç Sırası (Anayasa → Kanunlar → Yönetmelikler)
1. **Anasayfa:** [`00_ONCE_BUNU_OKU.md`](00_ONCE_BUNU_OKU.md)
2. **Anayasa (Değişmez Kilitler):** [`yol_haritasi/01_ANAYASA_DEGISMEZ_KURALLAR.md`](yol_haritasi/01_ANAYASA_DEGISMEZ_KURALLAR.md)
3. **Kanunlar (Canlı Senkron Kurallar & Yasaklı Kelimeler):** [`yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md`](yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md) + `brain/studio_rules.json`
4. **Yönetmelikler:** `yol_haritasi/03_*.md` (Video Üretimi), `04_*.md` (Mimari & Geliştirme), `05_*.md` (Web Arayüzü), `06_*.md` (ZIP Teslim)
5. **Beceriler (`skills/` ve `.agents/skills/`):** `nexus-studio-master`, `nexus-live-rules`, `nexus-video-production`, `canvas-story-animation`

## Kritik Hatırlatmalar
- Kullanıcı yeni bir kelime yasağı/ikamesi veya genel kural bildirdiğinde anında çalıştır: `python katalog/araclar/kurallar.py ikame-ekle "tanrı" "ilâh"` (JSON ve Markdown dosyalarını ve çalışan kodu sıfır gecikmeyle günceller).
- Üretilen videolar, geçici medya ve test kalıntıları **yalnızca `cache/`** altına (`cache/projeler/<slug>/`) yazılır; `public/` içinde yalnızca `fonts/`, `sfx/`, `assets/` bulunur.
- Değişiklik sonrası 4 kapıyı geçir: `python katalog/araclar/dogrula.py`, `python -m ruff check core web katalog/araclar tests --select F,E722,ASYNC230`, `python -m pytest -q`, `npx tsc --noEmit -p tsconfig.json`.
- `api_keys.json`, `turso_credentials.json`, `data/turso_quran_secret.json` içindeki sırları asla okuma veya yazdırma.
