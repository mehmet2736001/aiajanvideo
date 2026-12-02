# 03 — YÖNETMELİK: 9:16 Video Üretim Protokolü

> **Seviye 3 (Operasyon):** Bu belge uçtan uca bir video talebinin nasıl planlanıp, render edilip ve görsel olarak doğrulanacağını adım adım açıklar.

---

## 1. Ön Kontrol (Başlamadan Önce)
1. Aktif yasaklı kelimeler ve ikameler için [`02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md`](02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md) dosyasını kontrol et:
   ```powershell
   python katalog/araclar/kurallar.py listele
   ```
2. İstenen sûre, âyet veya konu için akıllı FTS5 kataloğunu & Turso meâl köprüsünü sorgula:
   ```powershell
   python katalog/araclar/sorgula.py "Zümer Suresi 53. ayet"
   ```
3. Ortam anahtarlarının (`api_keys.json`, `turso_credentials.json`, `data/turso_quran_secret.json` veya ortam değişkenleri) hazır olduğundan emin ol. Şablonlar [`ornek_yapilandirma/`](ornek_yapilandirma/) altındadır.

---

## 2. Senaryo & Sahne Ritmi Kuralları
- **1 Dakikalık Video (60 sn):** **`15`** kısa, akıcı cümle/sahne (`~4 sn/sahne`, toplam `80–95` Türkçe kelime → `3–4` bütünlüklü TTS bloğu).
- **30 Saniyelik Video (~30–33 sn):** **`6`** kısa, akıcı cümle/sahne (toplam `45–50` Türkçe kelime → `2` dengeli TTS bloğu).
- **20 Saniyelik Video:** **`5`** kısa cümle/sahne (toplam `20–25` Türkçe kelime → `1` tek TTS bloğu).
- **Ses & Yayın Mastering:** Tüm ses sentezi, bloklar arası akustik perde/EQ/RMS eşitleme, oda nefesi birleştirme ve final MP4 `-14 LUFS / -1,0 dBFS` mastering detayları için [`07_SES_URETIM_VE_MASTERING_KILAVUZU.md`](07_SES_URETIM_VE_MASTERING_KILAVUZU.md) belgesine uyulur.
- **İlk 0–3 Saniye Kanca:** İlk cümle izleyiciyi ekran başında tutacak güçlü bir soru, tefekkür kapısı veya âyet vurgusu olmalıdır.
- **Editoryal Kırmızı Çizgiler:**
  - Konu Siyer değilse klişe kalıplardan (`"Medine ufuklarında güneş batarken..."`) kaçın.
  - Âyet-i kerîmeyi asla hadis kalıbıyla (`"Efendimiz buyurdu ki"`) sunma.
  - Kutsal alıntı sahnelerinde âyet referansını açık geçir (`Zümer 53`, `Bakara 255`, `Hûd 112` vb.) ki [`enrich_scene_quote()`](../core/quran_verse_service.py) Turso'dan gerçek Arapça hattı (`Zakirun-Regular`), `<AyetEndRosette />` rozetini ve seçili Türkçe meâli otomatik enjekte etsin.

---

## 3. Video Üretimi (Python API veya Web Stüdyosu)

```python
from core.orchestrator import StudioOrchestrator

orch = StudioOrchestrator()
res = orch.produce_video_from_lines(
    project_slug="ornek-tefekkur-60s",
    title="Rahmet Kapısı · Zümer 53",
    lines=[
        # 15 kısa Türkçe sahne cümlesi (1 dk) veya 5 cümle (20 sn)
        "...",
    ],
    voice_id="deneme_77",            # Kilitli #0069 10kalp
    enable_sfx=True,                 # 3 katmanlı melodisiz CC0 SFX (zemin + gecis + vurgu)
    narration_style="hasbihal_gurup",
    preferred_meal="diyanet_vakfi",  # veya kuran_yolu, hayrat_nesriyat, omer_nasuhi, suleyman_ates, elmalili
)
print(res)
```

---

## 4. Çıktı Konumları & Zorunlu 48-Kare Kalite Denetimi

Üretim başarıyla tamamlandığında **yalnızca** [`cache/projeler/<slug>/`](../cache/projeler/) içinde şu dosyalar oluşur (`public/` ve kök dizine hiçbir şey bırakılmaz):
- `cache/projeler/<slug>/<slug>.mp4` — `1080×1920`, 30 FPS dikey video
- `cache/projeler/<slug>/pano.jpg` — 48 karelik görsel denetim panosu
- `cache/projeler/<slug>/props.json` — Remotion sahne ve ses sözleşmesi
- `cache/projeler/<slug>/ses.wav` & `kelimeler.json` & `cinema_sfx_bed.wav`

**Teslim Öncesi Kontrol Listesi:**
1. `res["score"]` (Kalite Puanı `>= 90`), `blank_frames == 0` ve `frozen_pairs == 0` olduğunu doğrula.
2. `verification_ok` (`#0069 10kalp`) bilgisini doğrula.
3. `pano.jpg` dosyasını mutlaka görsel olarak açıp Arapça hattın (`Zakirun-Regular`), âyet sonu gülünün (`AyetEndRosette`), güvenli alanın (`bottom >= 300px`) ve kontrastın kusursuz olduğunu kontrol et.
