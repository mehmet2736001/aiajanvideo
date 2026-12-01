# 02 · 1.953 CC0 Ses Kütüphanesi & Sinematik Miksaj Rehberi

Tüm ses varlıkları `katalog/veri/sfx_kutuphanesi/sesler/` altında **34 Türkçe kategori klasörüne** ayrılmış **1.953 adet CC0-1.0** sentezlenmiş `.mp3` / `.flac` dosyasından oluşur. Ek kaynak incelemeleri `katalog/veri/sfx_kutuphanesi/rehberler/` altındadır.

---

## 1. Anlatıcı Ses Kilidi & Melodisiz Kuralı

- **Kilitli Anlatıcı (`VOICE_0069_IMMUTABLE`):** `#0069 (10kalp · deneme_77 · VA1-D2D65CDC)` dosyası bayt düzeyinde dokunulmazdır; üzerine efekt veya hız değiştirme uygulanmaz.
- **Melodisiz Kilidi (`NO_MELODIC_DEFAULT`):**
  - İzinli (`melodisiz_uygun = 1`): **`1.864` ses** (`gurultu`: `377` [`41` döngü, `336` tekil] + `tonal`: `1.487` [`57` döngü, `1.430` tekil]).
  - Varsayılan Dışlı (`melodisiz_uygun = 0`): **`89` ses** (`melodik` — notalı UI/kısa sinyal sesleri; yalnızca `--izinli-melodik` / `allow_melodic=True` ile görünür).

---

## 2. 3-Katmanlı Sinematik Miksaj Standardı (`MAX_3_SFX_LAYERS`)

Aynı anda en fazla **3 katman** çalabilir:

| Katman | Görev | Örnek Varlıklar | Önerilen Fader / Miks Kuralı |
|---|---|---|---|
| **1. Zemin** | Kesintisiz atmosfer (`dongu=1`, `UZ_*`, `IS_*`) | `SFX-UZ-ZNR-02` (59.2s), `SFX-UZ-ZHZ-02`, `SFX-UZ-ZCM-02` | `-18` ile `-24 dB`; konuşma anında `speech_ducking_db <= -8.0 dB` ekstra baskılama |
| **2. Geçiş** | Sûre açılışı veya sahne geçişi (`SR_*`, `TR_*`, `NU_*`) | `SFX-SR-NRS-01`, `SFX-IS-BSM-02`, `SFX-NU-SFT-02` | `-11` ile `-16 dB`; geçiş anında kısa `0.40 sn` nefes boşluğu ile çakışmasız yerleşir |
| **3. Vurgu** | Âyet kartı, hat kalemi veya dramatik vurgu (`IS_*`, `HT_*`, `KS_*`) | `SFX-IS-CEM-02`, `SFX-IS-BEM-02`, `SFX-NU-PEN-03` | `-10` ile `-14 dB`; tepe master çıkış **`-0.9 dBFS` / `-1.5 dBFS`** tavanını geçmez |

---

## 3. 34 Kategori Klasörü & Adet Haritası

| Klasör | Adet | Klasör | Adet |
|---|---:|---|---:|
| `SR_sure_setleri` | 224 | `IM_iman_islam_esaslari` | 33 |
| `IS_islami_atmosfer` | 194 | `GN_gundelik` | 32 |
| `BS_besmele` | 159 | `HD_hadis_temalari` | 32 |
| `NU_nur_huzur` | 133 | `OY_oyun_8bit` | 32 |
| `UI_arayuz` | 125 | `RB_ramazan_bayram` | 30 |
| `TR_gecisler` | 91 | `YZ_yazi_belirme` | 30 |
| `TN_tonal_cinlama` | 69 | `KG_gerilim_korku` | 28 |
| `AH_ahlak_degerler` | 66 | `AR_olum_ahiret` | 27 |
| `EM_esmaul_husna` | 60 | `UY_uyari_alarm` | 25 |
| `KN_kanal_imzasi` | 60 | `CK_cocuk_dostu` | 24 |
| `VU_vuruslar` | 60 | `HT_hat_kaligrafi` | 23 |
| `DZ_dua_zikir` | 53 | `UZ_uzun_zeminler` | 16 |
| `PK_peygamber_kissalari` | 48 | `HU_hac_umre` | 15 |
| `ST_besmele_stemleri` | 48 | `CV_cuma_vaaz` | 12 |
| `SH_sahabe_halifeler` | 44 | `GS_stereo_genis` | 8 |
| `KS_kissa_sahne` | 42 | | |
| `SF_dijital_bilimkurgu` | 38 | | |
| `DG_doga_hava` | 37 | | |
| `CT_cizgi_film` | 35 | **Toplam** | **1.953** |

Her sesin RMS/Peak dB, süre, parlaklık (`parlaklik`), kullanım (`kullanim`), kaçın kuralları (`kacin_kurallari`) ve eşleştiği partnerler (`birlikte_kullan`) veritabanındaki `ses_detaylari` tablosundadır.
