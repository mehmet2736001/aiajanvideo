# 04 — YÖNETMELİK: Geliştirme & Mimari Kılavuzu

> **Seviye 3 (Mühendislik):** Bu belge kod tabanının uçtan uca veri akışını, Remotion `--public-dir` sahneleme (*staging*) mimarisini, Turso tablo sözleşmesini ve yeni özellik ekleme tariflerini tanımlar.

---

## 1. Uçtan Uca Veri Akışı (`9:16` Remotion + `cache/` Boru Hattı)

```text
Kullanıcı Talebi / Satırlar
  │
  ├──► core/studio_rules.py (brain/studio_rules.json + yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md)
  │      └─ Aktif yasaklı kelimeler / ikameler ve genel kurallar mtime ile anlık uygulanır
  │
  ├──► core/quran_verse_service.py (+ core/tefsir_fihrist_service.py)
  │      ├─ Canlı Turso (`words`, `translations`, `tafsirs`) — 5+1 Meâl + kelime-kelime Arapça/kök
  │      └─ Çevrimdışı yedek: `KURAN_FIHRIST_DB_PATH` -> `core/data/quran_words.csv` -> `BUILTIN_VERSES`
  │
  ├──► core/voice_pipeline.py (+ core/turso_client.py)
  │      ├─ #0069 (`10kalp`, `deneme_77`, `VA1-D2D65CDC`) 24 kHz WAV ses sentezi
  │      └─ `faster-whisper` kelime zaman damgaları -> `cache/projeler/<slug>/kelimeler.json`
  │
  ├──► core/katalog_service.py + core/scene_composer.py + core/cinema_storyboard.py
  │      ├─ `katalog/veri/nexus_katalog.db` (SQLite FTS5, 2.749 varlık, 8 kural)
  │      └─ 5 Perdeli Film Arkı, `renderer_ailesi` tekrarsızlığı, 3 katmanlı melodisiz SFX miksi
  │
  ├──► core/orchestrator.py -> `cache/projeler/<slug>/props.json`
  │      ├─ `cache/_render_stage/<slug>/`: `public/` çekirdek varlıkları + `cache/projeler/<slug>/` geçici birleştirilir
  │      └─ Remotion CLI (`npx remotion render src/index.ts TefekkurVideo cache/projeler/<slug>/<slug>.mp4 --props=... --public-dir=...`)
  │
  ├──► src/templates/TefekkurVideo.tsx (1080x1920, 30 FPS, Zakirun-Regular.ttf, AyetEndRosette)
  │
  └──► core/vision_critic.py
         └─ FFmpeg ile 48 karelik `cache/projeler/<slug>/pano.jpg` kalite denetimi (boş/donmuş kare & kontrast)
```

---

## 2. Cloudflare VoxAtelier Bulut TTS & Whisper Sözleşmesi (`core/voice_pipeline.py`)

Anlatıcı sesi yerel modelle değil, doğrudan **Cloudflare Worker VoxAtelier motoru** üzerinden tek HTTP isteğiyle çekilir ve doğrulama kanıtıyla diske mühürlenir:

- **URL Öncelik Sırası:** `brain/user_settings.json` (`cloud_tts_url`) → `VOXATELIER_API_URL` / `VOXATELIER_CLOUD_URL` ortam değişkeni → varsayılan `https://aiseslendirmeg-ncel.asliortabakan40.workers.dev`.
- **Ana Üretim Ucu:** `POST <BASE_URL>/api/v1/automate-tts` (Ses katalog listesi: `GET <BASE_URL>/api/turso/voices`, tekli yedek: `POST <BASE_URL>/api/tts/single`).
- **Gönderilen JSON Sözleşmesi:**
  - `ses_id="0069"`, `voice_id="deneme_77"`, `display_name="10kalp"`, `text=<metin>`
  - `use_locked_recipe=true`, `use_key_pool=true`, `key_pool_strategy="smart-failover"`, `response_format="wav"`, `lock_model=true`, `calibrate_pitch_hz=false`
- **Sunucu Doğrulama Başlıkları:** `X-VoxAtelier-Verified-Exact: true`, `X-VoxAtelier-Recipe-Fingerprint: VA1-D2D65CDC`, `X-VoxAtelier-Badge-Tag: 100_AYNI_SES_ONAYLI`, `X-VoxAtelier-Verification-Json-B64` (base64 JSON kanıt raporu).
- **Yerel Kayıt & Hizalama:** Dönen `24 kHz` 16-bit Mono WAV doğrudan `cache/projeler/<slug>/ses.wav` + `ses__100_AYNI_SES_ONAYLI.wav` + `ses__100_AYNI_SES_ONAYLI.ses_bilgisi.json` olarak kaydedilir; ardından yerel `faster-whisper` (`base`, `cpu`, `int8`) ile kelime zaman damgaları (`kelimeler.json`) üretilir.

---

## 3. Kur'ân Meâl Sözleşmesi ve Turso Şeması

Canlı Turso Kur'ân veritabanında 6 Türkçe meâl `ayet_id` (`SSSAAA`, örn. `002255`, `039053`) ile **`translations`** tablosundan tek `/v2/pipeline` isteğiyle çekilir (`idx_translations_ayet_edition` indeksi):

| Sistem Anahtarı | `translations.edition_id` | Rol |
|---|---|---|
| `diyanet_vakfi` | `tr-vakfi` | **Varsayılan Birincil AI & Sahne Referansı** |
| `kuran_yolu` | `tr-diyanet-yeni` | Birincil yedek (`tafsirs` içinde `tr-diyanet-kuran-yolu`) |
| `hayrat_nesriyat` | `tr-hayrat` | Şerhli meâl alternatifi |
| `omer_nasuhi` | `tr-bilmen` | Klasik Osmanlıca/Türkçe meâl |
| `suleyman_ates` | `tr-ates` | Çağdaş meâl alternatifi |
| `elmalili` | `tr-elmalili` | Elmalılı Hamdi Yazır sade/klasik meâl |

> Önemli: Tam tablo taraması yapan `SELECT DISTINCT edition_id FROM translations` gibi indekssiz sorgulardan kaçının; daima `WHERE ayet_id = ?` kullanın.

---

## 4. Tipografi ve Âyet Sonu Gülü Standardı

- **Varsayılan Arapça Hat:** `public/fonts/Zakirun-Regular.ttf` (`ZAKIRUN_ARABIC_FONT` in [`src/fonts.ts`](../src/fonts.ts)).
- **Âyet Sonu Gülü:** [`AyetEndRosette.tsx`](../src/components/AyetEndRosette.tsx) bileşeni (`<AyetEndRosette ayahNo={...} />` DOM/SVG için, `drawAyetEndRosette2D(...)` HTML5 Canvas 2D sahneler için).
- Bağımsız giriş noktaları (`hud-112`, `olum-son-mu`, `medine-batan-gunes`) kendi `kelimeler.json` verilerini `src/` altında taşır; `public/` içine asla proje dosyası bırakılmaz.

---

## 5. Uygulamayı Geliştirme Tarifleri

### A) Yeni Görsel Dünya (`bg_*`) Ekleme
1. Sahne çizicisini `src/templates/animations/cinema/` altına saf 2D Canvas + SVG olarak yazın (**%100 Hanefî figürsüzlük** zorunludur).
2. [`core/visual_skills_library.py`](../core/visual_skills_library.py) içine benzersiz `id`, `renderer_family` ve Türkçe/etiket açıklamasıyla ekleyin.
3. Kataloğu yeniden derleyin ve doğrulayın:
   ```powershell
   python katalog/araclar/katalog_olustur.py
   python katalog/araclar/dogrula.py
   ```

### B) Yeni Metin Animasyon Motoru (`txt_*`) Ekleme
1. [`core/text_skills_library.py`](../core/text_skills_library.py) içine yeni beceriyi `category`, `zone` (`center` veya `bottom`) ve `engine` alanıyla tanımlayın.
2. [`src/templates/animations/textMotionEngines.tsx`](../src/templates/animations/textMotionEngines.tsx) içinde `REELS_SAFE_ZONE` (`top>=180`, `bottom>=300`, `left>=68`, `right>=116`) sınırlarına uyarak render dalını ekleyin.
3. Tip kontrolü yapın: `npx tsc --noEmit -p tsconfig.json`.

### C) Canlı Kural / Yasaklı Kelime Ekleme
Kod dosyasına elle müdahale etmeden şu yollardan biriyle anında güncelleyin:
- CLI: `python katalog/araclar/kurallar.py ikame-ekle "yasak" "yeni"`
- API: `POST /api/rules/terminology` veya `POST /api/rules/general`
- Web Stüdyosu: Ayarlar → **Kanunlar (Kurallar)** sekmesi
- Sohbet: Başyönetmen `nexus-update-rule` JSON bloğu

---

## 6. Zorunlu 4 Doğrulama Kapısı

Her kod veya şablon değişikliği sonrası bu dört denetim sıfır hatayla geçilmelidir:

```powershell
python katalog/araclar/dogrula.py
python -m ruff check core web katalog/araclar tests --select F,E722,ASYNC230
python -m pytest -q
npx tsc --noEmit -p tsconfig.json
```
