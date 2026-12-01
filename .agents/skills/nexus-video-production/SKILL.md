---
name: nexus-video-production
description: NEXUS AI Video Studio ile sıfırdan 1080x1920 30 FPS dikey İslâmî tefekkür, âyet veya Siyer videosu üretme becerisi (20 sn / 60 sn ritmi, Turso 5+1 meâl, #0069 10kalp ses kilidi, 3 katmanlı melodisiz SFX ve 48-kare kalite denetimi).
---

# NEXUS 9:16 Video Üretim Becerisi

## 1. Ön Kontrol
1. Aktif yasaklı kelimeler ve kurallar için `yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md` dosyasını kontrol et (`python katalog/araclar/kurallar.py listele`).
2. Kullanıcının istediği sûre/âyet veya konu için katalog + Turso meâl reçetesini incele:
   ```powershell
   python katalog/araclar/sorgula.py "Zümer Suresi 53. ayet"
   ```
3. Kırılgan veya eksik ortam varsa şu yapılandırmaları (`yol_haritasi/ornek_yapilandirma/` şablonlarına göre) doğrula:
   - `api_keys.json` (veya `GEMINI_API_KEYS`)
   - `turso_credentials.json` (ses profili için)
   - `data/turso_quran_secret.json` (canlı Turso 5+1 meâl + kelime-kelime Arapça için)

## 2. Senaryo ve Sahne Ritmi Kuralları
- **1 Dakikalık Video (60 sn):** `15` kısa, akıcı sahne satırı (satır başı ~4 sn, toplam `80–95` Türkçe kelime).
- **20 Saniyelik Video:** `5` kısa sahne satırı (toplam `20–25` kelime).
- **Kırmızı Çizgiler:**
  - Klişelerden (`"Medine ufuklarında güneş batarken..."`) konu Siyer değilse kaçın.
  - Âyeti hadis kalıbıyla (`"Efendimiz buyurdu ki"`) sunma.
  - Kutsal alıntı sahnelerinde âyet referansını metinde veya başlıkta açık geçir (`Zümer 53`, `Bakara 255` vb.) ki `enrich_scene_quote` Turso'dan gerçek Arapça metni (`Zakirun-Regular`), `AyetEndRosette` rozetini ve seçili meâli eklesin.

## 3. Üretim Komutu (Python API)

```python
from core.orchestrator import StudioOrchestrator

orch = StudioOrchestrator()
res = orch.produce_video_from_lines(
    project_slug="ornek-tefekkur-60s",
    title="Rahmet Kapısı · Zümer 53",
    lines=[
        # 15 adet Türkçe sahne cümlesi (1 dk) veya 5 cümle (20 sn)
        "...",
    ],
    voice_id="deneme_77",         # Kilitli #0069 10kalp
    enable_sfx=True,              # 3 katmanlı melodisiz CC0 SFX (zemin + gecis + vurgu)
    narration_style="hasbihal_gurup",
    preferred_meal="diyanet_vakfi",  # veya kuran_yolu / hayrat_nesriyat / omer_nasuhi / suleyman_ates / elmalili
)
print(res)
```

## 4. Çıktı ve Zorunlu Görsel Doğrulama
1. Üretim sonunda tüm çıktılar yalnızca **`cache/projeler/<slug>/`** içinde oluşur (`public/` ve kök temiz kalır):
   - Video: `cache/projeler/<slug>/<slug>.mp4`
   - Kalite Panosu: `cache/projeler/<slug>/pano.jpg` (48 kare ızgara)
   - Remotion Props: `cache/projeler/<slug>/props.json`
2. **Kritik Kontrol:** `res["quality_score"]` değerini, `blank_frames == 0`, `frozen_pairs == 0` ve `verification_ok` durumunu kontrol et; `pano.jpg` dosyasını mutlaka görsel olarak açıp Arapça hattın (`Zakirun-Regular`), âyet sonu gülünün (`AyetEndRosette`) ve alt yazı güvenli alanının (`bottom >= 300px`) taşmadığını doğrula.
