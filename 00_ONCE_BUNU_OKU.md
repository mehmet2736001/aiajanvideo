# NEXUS AI Video Studio — ANASAYFA (`00_ONCE_BUNU_OKU.md`)

> Sen bu projeyi devralan **Yapay Zekâ Ajanı / Geliştiricisin**.
> Amacın: **%100 Hanefî fıkhına uygun (figürsüz), 1080×1920 (9:16, 30 FPS) İslâmî tefekkür, âyet ve Siyer videoları üretmek** ve **uygulamayı temiz mimari kurallarına sadık kalarak geliştirmektir**.

---

## 1. Hiyerarşik Okuma Sırası (Anayasa → Kanunlar → Yönetmelikler)

İşe başlamadan önce sırasıyla şu hiyerarşiyi izle:

| Sıra | Seviye & Belge | Hüküm Gücü | Ne Anlatır? |
|---:|---|---|---|
| **1** | [`yol_haritasi/01_ANAYASA_DEGISMEZ_KURALLAR.md`](yol_haritasi/01_ANAYASA_DEGISMEZ_KURALLAR.md) | **ANAYASA (Değişmez)** | Hanefî %100 figürsüzlük, `#0069 10kalp` ses kilidi, melodisiz 3 katmanlı CC0 SFX, `Zakirun-Regular.ttf` + `AyetEndRosette`, `diyanet_vakfi` birincil meâl referansı, **`public/` temizliği ve `cache/` izolasyonu**. |
| **2** | [`yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md`](yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md) | **KANUNLAR (Canlı Senkron)** | Kullanıcının eklediği yasaklı kelimeler & terim ikameleri (ör. `tanrı -> ilâh`) ve genel kurallar; `brain/studio_rules.json` ile anlık eşlenir. |
| **3** | [`yol_haritasi/03_YONETMELIK_VIDEO_URETIMI.md`](yol_haritasi/03_YONETMELIK_VIDEO_URETIMI.md) | **YÖNETMELİK (Video Üretimi)** | Katalog sorgusu → Turso 5+1 meâl → TTS/Whisper → Remotion `--public-dir` render → `cache/projeler/<slug>/` çıktıları → 48 kare `pano.jpg` denetimi. |
| **4** | [`yol_haritasi/04_YONETMELIK_GELISTIRME_MIMARI.md`](yol_haritasi/04_YONETMELIK_GELISTIRME_MIMARI.md) | **YÖNETMELİK (Geliştirme)** | Veri akışı, Turso şeması, yeni görsel (`bg_*`) / metin (`txt_*`) / SFX ekleme tarifleri ve zorunlu 4 doğrulama kapısı. |
| **5** | [`yol_haritasi/05_YONETMELIK_ARAYUZ_TASARIMI.md`](yol_haritasi/05_YONETMELIK_ARAYUZ_TASARIMI.md) | **YÖNETMELİK (Arayüz)** | Saf, sade Web Stüdyosu (`web/index.html`) 4 sekme yapısı ve `/cache/projeler/` dosya sunumu. |
| **6** | [`yol_haritasi/06_ZIP_PAKETLEME_VE_TESLIM.md`](yol_haritasi/06_ZIP_PAKETLEME_VE_TESLIM.md) | **TESLİM PROTOKOLÜ** | Dış ajana ZIP tesliminde nelerin dahil/hariç tutulacağı (`cache/`, `node_modules/`, gerçek anahtarlar hariç; `yol_haritasi/ornek_yapilandirma/` dahil). |
| **7** | [`yol_haritasi/07_SES_URETIM_VE_MASTERING_KILAVUZU.md`](yol_haritasi/07_SES_URETIM_VE_MASTERING_KILAVUZU.md) | **YÖNETMELİK (Ses & Mastering)** | Cloudflare `#0069 (10kalp)` bütünlüklü blok TTS (`coherent_block_v2`), çoklu blokta şeffaf EQ/RMS eşitleme, sıcak oda nefesi, seyrek sinematik SFX (`sfx_sparse_breathing`) ve final MP4 `-14 LUFS` mastering. |
| **8** | [`yol_haritasi/08_ANLATIM_VE_SENARYO_SANATI_KILAVUZU.md`](yol_haritasi/08_ANLATIM_VE_SENARYO_SANATI_KILAVUZU.md) | **YÖNETMELİK (Anlatım & Senaryo)** | 7 üsluplu akıllı yönlendirici (`auto`), canlı Turso/Fihrist tefsir & Arapça kök madencisi, 100 puanlık edebî denetçi (`script_critic.py`) ve `brain/ustalik_ornekleri.json` altın referansları. |
| **9** | [`yol_haritasi/09_UYGULAMA_GELISTIRME_KANUNU.md`](yol_haritasi/09_UYGULAMA_GELISTIRME_KANUNU.md) | **CANLI GELİŞTİRME KANUNU** | Her video sonrasında zorunlu doldurulan öz-eleştiri ve geliştirme günlüğü: ne yapıldı, kullanıcı neyi beğendi/beğenmedi, eksiklikler ve kalıcı sistem iyileştirmeleri. |

Ek teknik referanslar:
- [`yol_haritasi/MASTER_PROMPT.md`](yol_haritasi/MASTER_PROMPT.md) — **Tek Prompt İle Tam Kontrol** (kopyala-yapıştır ana ajan istemi + kanıtlanmış 7 adımlı üretim reçetesi)
- [`yol_haritasi/AJAN_TEST_GOREVI.md`](yol_haritasi/AJAN_TEST_GOREVI.md) — Dış yapay zekâ ajanını sınamak için hazır görev metni & 10 maddelik puan kartı
- [`katalog/KULLANIM_KILAVUZU.md`](katalog/KULLANIM_KILAVUZU.md) — `2.749` varlık & `1.953` CC0 SFX içeren SQLite FTS5 kataloğu
- [`skills/`](skills/) & [`.agents/skills/`](.agents/skills/) — Modüler AI beceri kartları (`frames-of-quran-ustalik` **Yaşayan Beceri Kanunu**, `nexus-studio-master`, `nexus-video-production`, `nexus-live-rules`, `canvas-story-animation`, `3d-stories-canvas-animation`)

---

## 2. Tek Bakışta Temiz Klasör Haritası

```text
├── 00_ONCE_BUNU_OKU.md     ← ANASAYFA (Her yapay zekâ ajanının ilk açacağı kılavuz)
├── yol_haritasi/           ← Anayasa, Kanunlar (otomatik senkron), Yönetmelikler & örnek yapılandırmalar
├── core/                   ← Python motoru (TTS, Whisper, Turso 5+1 meâl, SFX mikser, canlı kurallar)
├── web/                    ← FastAPI stüdyo sunucusu + saf tek sayfalık arayüz (index.html)
├── src/                    ← Remotion 1080×1920 2D Canvas + SVG şablonları (TefekkurVideo, Zakirun, AyetEndRosette)
├── katalog/                ← SQLite FTS5 medya kataloğu (2.749 varlık, 1.953 CC0 SFX) + CLI araçları
├── public/                 ← YALNIZCA çekirdek uygulama varlıkları: fonts/, sfx/, assets/ (ASLA eski proje yok!)
├── brain/                  ← Canlı kurallar (studio_rules.json), stüdyo ayarları ve ajan tanımları
├── skills/ (.agents/)      ← Ajan beceri paketleri (SKILL.md)
├── cache/                  ← TÜM üretilen videolar, yüklemeler, test çıktıları, eski çalışmalar ve araç önbellekleri
│   ├── projeler/<slug>/    ← Aktif & son üretilen videolar (.mp4, .wav, kelimeler.json, pano.jpg, props.json)
│   ├── arsiv/              ← Arşivlenen eski çalışmalar
│   ├── uploads/            ← Arayüzden yüklenen geçici ses dosyaları
│   ├── test_ciktilari/     ← Testlerde oluşturulan geçici çıktılar
│   └── tooling/            ← pytest & ruff yerel önbellekleri
└── tests/                  ← Otomatik pytest doğrulama paketi
```

> **Altın İzolasyon Kuralı:** `public/`, `src/` ve kök dizinde **asla** önceki video çıktısı, deneme karesi veya test kalıntısı bırakılmaz. Tüm üretim çıktıları ve test/arşiv kalıntıları yalnızca **`cache/`** içinde tutulur.

---

## 3. Hızlı Başlangıç (3 Temel Komut)

```powershell
# A) Web Stüdyosunu Başlat (http://127.0.0.1:8000 | Windows menü: BASLAT.bat)
python -m web.server

# B) Kullanıcı yeni kelime yasağı veya kural bildirdiğinde ANINDA işle (örn. "tanrı" -> "ilâh"):
python katalog/araclar/kurallar.py ikame-ekle "tanrı" "ilâh"

# C) Her değişiklik sonrası ZORUNLU 4 doğrulama kapısı:
python katalog/araclar/dogrula.py
python -m ruff check core web katalog/araclar tests --select F,E722,ASYNC230
python -m pytest -q
npx tsc --noEmit -p tsconfig.json
```
