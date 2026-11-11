---
name: veo-video-generator
description: Veo 3 (veo-3.1-generate-preview / veo-2.0 / omni-flash) ve 136'lık API anahtar havuzu ile 10'ar saniyelik sinematik 9:16 dikey yapay zekâ videoları üretir, Turso Derviş (#0001) seslendirmesi ve Whisper senkronizasyonuyla birleştirir.
---

# Veo 3 AI Video Üretici & Ses Senkronizasyon Skilli (veo-video-generator)

Bu beceri, **Google Veo 3** (`veo-3.1-generate-preview`, `veo-3.0`, `veo-2.0-generate-001`) ve **Gemini Omni Flash** video modellerini kullanarak; 136 anahtarlık **API Key Havuzu** rotasyonu ile her sahne için **10'ar saniyelik** sinematik yapay zeka videoları üretir ve bu videoları orijinal **Turso Derviş (114 Hz) seslendirmesi** ile birleştirir.

---

## 🎯 Temel Yetenekler

1. **10'ar Saniyelik Sinematik Video Üretimi:**
   * Her sahne için `duration_seconds=10` parametresiyle akıcı, 24/30 FPS, 1080x1920 (9:16) veya 720x1280 dikey sinema formatında video klibi oluşturur.
   * Metinden Videoya (Text-to-Video) ve İlk Kareden Videoya (Image-to-Video / First-Frame) tam destek.
2. **136'lık API Key Havuzu (Otomatik Rotasyon & Failover):**
   * `api_keys.json` içindeki 136 API anahtarını dinamik olarak yönetir.
   * Herhangi bir anahtar 429 Quota/Rate Limit veya geçici hata aldığında anında bir sonraki sağlıklı anahtara geçer.
3. **Turso Derviş (#0001 114 Hz) Ses Entegrasyonu:**
   * Senaryo metnini Turso Derviş ses motoruyla seslendirir.
   * Whisper kelime bazlı zamanlamaları (word-level timestamps) çıkarır.
   * `ffmpeg` ile 10'ar saniyelik Veo video kliplerini ve ses parçasını kusursuz senkronizasyonla tek bir MP4 dosyasında birleştirir.
4. **Bütünleşik Sahne & Karakter Tutarlılığı:**
   * Sahne ve karakterler tek prompt ile bütünleşik olarak tarif edilir.
   * Kalabalık sahnelerinde (`crowd`) onlarca karakter, tefekkür ve tövbe sahnelerinde (`solitary`) tekil karakter kurgusu uygulanır.
   * İsteğe bağlı olarak `char_front.png` referans görseli `types.GenerateVideosSource(image=...)` ile başlangıç karesi olarak beslenebilir.

---

## 🛠️ Mimari ve Çalışma Akışı

```mermaid
flowchart TD
    A["Başyönetmen Senaryosu<br/>(Her Sahne ~10 sn)"] --> B["Turso Derviş Ses Motoru<br/>(114 Hz Ses + Whisper Zamanları)"]
    A --> C["Bütünleşik Sahne Promptları<br/>(Mekan + Karakter + Işık)"]
    C --> D["Veo 3 Üretim Motoru<br/>(136'lık API Key Havuz Rotasyonu)"]
    D --> E["10'ar Saniyelik Klipler<br/>(scene_0.mp4, scene_1.mp4, ...)"]
    B --> F["FFmpeg Bütünleştirme & Muxer"]
    E --> F
    F --> G["Nihai 1080x1920 Dikey MP4 Film"]
```

---

## 📋 Kullanım ve Komutlar

### 1. Tek Bir 10 Saniyelik Veo Klibi Üretme

```bash
python skills/veo-video-generator/scripts/veo_pool_client.py \
  --prompt "A wide cinematic 9:16 vertical shot of a modern city street under golden sunset light. A crowd of stylized white vinyl clay humanoid characters walk along the pavement with soft contact shadows and volumetric light rays." \
  --duration 10 \
  --aspect-ratio "9:16" \
  --output "out/veo_demo/scene_1.mp4"
```

### 2. İlk Kareden 10 Saniyelik Veo Klibi Üretme (Image-to-Video)

```bash
python skills/veo-video-generator/scripts/veo_pool_client.py \
  --image "public/character/char_front.png" \
  --prompt "The smooth white vinyl clay character starts walking forward with gentle rhythmic footsteps along a misty path, cinematic camera tracking, volumetric lighting." \
  --duration 10 \
  --output "out/veo_demo/scene_walk.mp4"
```

### 3. Çok Sahnelik Tam Film Üretimi (Ses + Veo + FFmpeg Muxing)

```bash
python skills/veo-video-generator/scripts/produce_veo_film.py \
  --slug "veo-tefekkur-film" \
  --title "Zamanın Aynası" \
  --voice "0001" \
  --script "scripts/senaryo.json"
```

---

## ⚙️ Desteklenen Modeller ve Öncelik Sırası

1. `veo-3.1-generate-preview`: En yeni nesil fotogerçekçi ve stilize Veo 3 video modeli (1080p / 720p).
2. `veo-3.0-generate-001` / `veo-2.0-generate-001`: Kararlı Veo video üretim motorları.
3. `gemini-omni-1.2-flash`: Ultra hızlı video üretim ve düzenleme alternatifi.

---

## 🔑 API Key Havuzu Kuralları

* Anahtarlar `api_keys.json` dosyasından okunur.
* Anahtarlar sıralı (round-robin) kullanılır.
* Bir anahtar `429 RESOURCE_EXHAUSTED` döndürdüğünde, sistem anında bir sonraki anahtara geçiş yapar ve işlemi kesintisiz sürdürür.
* Tüm anahtarların durumu `veo_pool_client.py` loglarında anlık olarak raporlanır.
