# 07 — YÖNETMELİK: Ses Üretimi, Akustik Eşitleme ve Yayın Mastering Kılavuzu

> **Seviye 3 (Ses Mühendisliği):** Bu kılavuz, NEXUS AI Video Studio'da anlatıcı sesinin **Cloudflare VoxAtelier** motorundan nasıl üretildiğini, **neden bütünlüklü anlatı bloğu (`coherent_block_v2`)** stratejisinin seçildiğini ve ham TTS çıktısına **sonradan hangi yerel DSP / miksaj / yayın mastering katmanlarının** eklendiğini uçtan uca ve eksiksiz olarak belgeler.
>
> **İlgili Kod Dosyaları:** [`core/voice_pipeline.py`](../core/voice_pipeline.py) · [`core/sfx_mixer_service.py`](../core/sfx_mixer_service.py) · [`core/orchestrator.py`](../core/orchestrator.py)

---

## 1. Uçtan Uca Ses Boru Hattı (8 Aşamalı Akış)

```text
Türkçe Sahne Cümleleri (lines)
  │
  ├─[1] Metin Temizleme & Canlı Kural Kontrolü
  │       clean_for_speech() + core/studio_rules.py (yasaklı kelime / ikame denetimi)
  │
  ├─[2] Bütünlüklü Anlatı Bloğu Planlama (`coherent_block_v2`)
  │       group_lines_into_coherent_blocks() -> <=50 kelime (~25–30 sn / <=380 krk) dengeli bloklar
  │       (20–30 sn video = 1 tek pürüzsüz blok | 60 sn video = 2 dengeli blok)
  │
  ├─[3] Cloudflare VoxAtelier Bulut TTS Sentezi (`POST /api/v1/automate-tts`)
  │       Turso kilitli reçete #0069 (10kalp · Umbriel · gemini-3.8-flash-tts · VA1-D2D65CDC)
  │       + 136 anahtarlı smart-failover havuz + sunucu 8 aşamalı Zâriyât 47 DSP
  │       + her blokta X-VoxAtelier-Verified-Exact / SHA-256 kanıt doğrulaması
  │
  ├─[4] Çoklu Blok Şeffaf Tını (EQ) ve RMS Eşitlemesi              ◄── SONRADAN EKLENEN #1
  │       harmonize_audio_blocks_acoustics() (yalnızca >=2 bloklu 60+ sn videolarda)
  │       ├─ <650 Hz alçak geçiren + parabolik F0 ve 3-bant spektral eğim ölçümü
  │       ├─ Çapa blok kilidi (`enable_pitch_shift=False` — metalik faz-vokoder YOK)
  │       ├─ Yumuşak 2-bant `lowshelf (260 Hz)` + `highshelf (2200 Hz)` tını eşitlemesi (±2,6 dB)
  │       └─ Aktif konuşma RMS eşitlemesi (±4,0 dB) + 0,94 yumuşak `tanh` tepe koruması
  │
  ├─[5] Doğal Sıcak Oda Nefesi ve Mikro-Fade ile Birleştirme       ◄── SONRADAN EKLENEN #2
  │       _stitch_wav_phrases() + _estimate_quiet_floor_db() + _generate_warm_room_tone()
  │       ├─ Baş/son ölü sessizlik kırpma (-46 dBFS eşik, 25/40 ms pay)
  │       ├─ 10 ms giriş / 12 ms çıkış kosinüs mikro-fade (sıfır tık/çıt)
  │       ├─ Ek yerinde mutlak dijital sıfır yerine [-66, -56] dBFS sıcak kabin nefesi
  │       └─ Kayıpsız 24 kHz 16-bit Mono PCM WAV (`ses.wav` + `ses__100_AYNI_SES_ONAYLI.wav`)
  │
  ├─[6] Blok Bazlı `faster-whisper` Kelime & Sahne Hizalaması       ◄── SONRADAN EKLENEN #3
  │       Her blok WAV'ında ayrı Whisper (`base`, CPU, `int8`) hizalaması
  │       -> Sıfır kümülatif kayma + tam `c = line_idx` ataması -> `kelimeler.json`
  │       -> `orchestrator.py` sahne ve âyet kartlarını cümle sınırlarına 1'e 1 kilitler
  │
  ├─[7] Seyrek & Yerinde 3 Katmanlı Melodisiz CC0 SFX Miksajı       ◄── SONRADAN EKLENEN #4
  │       core/sfx_mixer_service.py (`master_3layer_stereo_k10` · kural: `sfx_sparse_breathing`)
  │       ├─ Aralıksız çalmaz: açılış/kapanış adacıkları (~%29 zemin), kısa geçiş (<=1,25 sn), nadir vurgu (<=1,65 sn)
  │       ├─ Konuşma anında -17 dB zemin / -10,5 dB cue ducking + âyet öncesi 0,40 sn sükûnet çukuru
  │       └─ Anlatıcı kanalına ek efekt/reverb uygulanmaz (`narratorUntouched: true`)
  │
  └─[8] Final MP4 2 Geçişli Doğrusal Reels/Shorts Mastering         ◄── SONRADAN EKLENEN #5
          core/orchestrator.py -> _master_final_mp4_audio_reels()
          ├─ Video akışına dokunulmaz (`-c:v copy`, sıfır kalite kaybı)
          ├─ 1. Geçiş: EBU R128 loudness ölçümü (`loudnorm print_format=json`)
          └─ 2. Geçiş: Doğrusal (`linear=true`) -14,0 LUFS / True Peak -1,0 dBFS / AAC 320k 48 kHz
```

---

## 2. Ses Nasıl Oluşturulur? (Bulut TTS ve Blok Stratejisi)

### 2.1. Neden Ne Tek Uzun Metin Ne De 5–10 Kelimelik Mikro Çağrılar?

Canlı üretim ölçümleri iki uç yaklaşımın da ayrı sorun ürettiğini göstermiştir:

| Yaklaşım | Sonuç / Sorun |
|---|---|
| **Tek uzun çağrı (`>50` kelime / `>40 sn`)** | `gemini-3.8-flash-tts` 30–40. saniyeden sonra entonasyonu dağıtır, hızlanıp mekanikleşebilir. |
| **Çok küçük mikro çağrılar (`5–10` kelime / `4 sn`)** | Her çağrı birbirinden habersiz (*stateless*) başladığı için 3. cümleden sonra perde (`113 → 130 Hz`), bas oranı (`%52 → %24`) ve RMS (`-1,8 dB`) sıçrayarak "ses değişti" hissi yaratır. |
| **`coherent_block_v2` (`<=50` kelime / `~25–30 sn`) + Şeffaf EQ/RMS (Varsayılan)** | 20–30 sn videoları **tek pürüzsüz çağrıda** (`0` ek yeri, `0` perde kayması, `0` faz-vokoder metalikliği) üretir; 60 sn videoları `2` dengeli bloğa (`~45 + 45` kelime) bölüp yalnızca şeffaf EQ/RMS + sıcak oda nefesiyle birleştirir. |

### 2.2. Bütünlüklü Blok Planlayıcı (`group_lines_into_coherent_blocks`)

[`core/voice_pipeline.py`](../core/voice_pipeline.py) içindeki varsayılan sabitler:

- `COHERENT_BLOCK_MAX_WORDS = 50` (blok başına en fazla ~50 kelime / `~28–30 sn`)
- `COHERENT_BLOCK_MAX_CHARS = 380` (blok başına en fazla ~380 karakter)
- `COHERENT_BLOCK_MIN_TAIL_WORDS = 20` (sondaki bloğun kısa kalmasını engellemek için son iki bloğu dengeli paylaştırır)
- Tek bir sahne cümlesi kendi başına `max_words` / `max_chars` sınırını aşarsa `split_line_into_tts_phrases()` yalnızca doğal noktalama (`:`, `;`, `.`, `!`, `?`, `,`) veya Türkçe bağlaçlardan böler (`57.`, `29:57` gibi âyet/sıra numaralarını asla parçalamaz).
- **Örnekler:**
  - **20–30 sn video (`22–49` kelime, `5–6` sahne):** `1` tek pürüzsüz blok (`single_shot`, sıfır ek yeri, sıfır ton değişimi).
  - **60 sn video (`85–100` kelime, `15` sahne):** `2` dengeli blok (`~45 + 45` kelime, ~`28 + 28 sn`).
- Geriye dönük uyumluluk için istenirse `synthesize_and_align(..., grouping_mode="per_phrase")` parametresiyle `5–10` kelimelik nefes grubu modu da açık bırakılmıştır.

### 2.3. Cloudflare VoxAtelier İstek Sözleşmesi ve Kilitli Reçete

Anlatıcı sesi yerel bir TTS modelinden değil, doğrudan **Cloudflare Worker VoxAtelier** sunucusundan çekilir:

- **Temel URL önceliği:** `brain/user_settings.json["cloud_tts_url"]` → `VOXATELIER_API_URL` / `VOXATELIER_CLOUD_URL` ortam değişkeni → varsayılan `https://aiseslendirmeg-ncel.asliortabakan40.workers.dev`.
- **Ana uç nokta:** `POST <BASE_URL>/api/v1/automate-tts` (katalog: `GET <BASE_URL>/api/turso/voices`, tekli yedek: `POST <BASE_URL>/api/tts/single`).
- **Gönderilen JSON gövdesi:**
  ```json
  {
    "ses_id": "0069",
    "voice_id": "deneme_77",
    "display_name": "10kalp",
    "text": "<temiz Türkçe blok metni>",
    "use_locked_recipe": true,
    "use_key_pool": true,
    "key_pool_strategy": "smart-failover",
    "response_format": "wav",
    "model": "gemini-3.8-flash-tts",
    "temperature": 0.15,
    "lock_model": true,
    "calibrate_pitch_hz": false
  }
  ```
- **Turso kilitli reçete (sunucuda zorunlu uygulanır):**
  - Ses kimliği: `#0069 · 10kalp · deneme_77 · Umbriel (Erkek)`
  - Model: `gemini-3.8-flash-tts` (`lock_model=true`, fallback kapalı)
  - Sabit parametreler: `seed=1498593951`, `temperature=0`, `pitch_ratio=0.979`, `target_pitch_hz=107`, `style_hash=126A6565B3EC85AC` (`1394` krk yönetmen stili)
  - Reçete Parmak İzi: **`VA1-D2D65CDC`**
- **Sunucu tarafı 8 aşamalı Zâriyât 47 DSP zinciri:** Her başarılı çağrıda sunucu `24 kHz 16-bit Mono WAV` çıktısına `highpass=f=75`, `afftdn=nf=-28:nr=10:tn=1`, 3-bant sıcak EQ (`160 Hz +1,4 dB`, `2800 Hz +2,0 dB`, `9000 Hz +1,3 dB`), `acompressor (-18 dB, 2.5:1)`, `asoftclip (tanh)` ve `loudnorm (I=-16, TP=-1.5, LRA=7)` uygulayıp döner.
- **Bağlantı ve kararlılık koruması:** Her istekte `Connection: close` (Cloudflare Worker izole bellek taşmasını — Error 1102 / HTTP 503 — önler), sıralı yürütme (`PHRASE_TTS_MAX_WORKERS = 1`), bloklar arası `0,60 sn` soğuma (`PHRASE_TTS_COOLDOWN_SEC`), `5` denemeli üstel geri çekilme ve izole geçici çalışma klasörü (`temp_voice/run_<pid>_<ms>`).
- **Kanıt başlıkları:** `X-VoxAtelier-Verified-Exact: true`, `X-VoxAtelier-Recipe-Fingerprint: VA1-D2D65CDC`, `X-VoxAtelier-Badge-Tag: 100_AYNI_SES_ONAYLI`, `X-VoxAtelier-Verification-Json-B64`. Tüm bloklar doğrulandığında `ses__100_AYNI_SES_ONAYLI.wav` ve SHA-256 doğrulamalı `ses__100_AYNI_SES_ONAYLI.ses_bilgisi.json` diske mühürlenir.

---

## 3. Sese Sonradan Hangi Özellikler Eklenir? (5 Yerel Stüdyo Katmanı)

Cloudflare'den gelen saf blok WAV dosyalarına video teslimine kadar **tam 5 kontrollü katman** eklenir:

### Katman 1 — Bloklar Arası Akustik Perde, Tını (EQ) ve RMS Eşitlemesi
**Fonksiyonlar:** `_measure_voice_acoustics()`, `_apply_ffmpeg_harmonize_filter()`, `harmonize_audio_blocks_acoustics()` ([`core/voice_pipeline.py`](../core/voice_pipeline.py))

Yalnızca `len(blocks) >= 2` olduğunda otomatik devreye girer (`1` blokluk kısa videolara hiç dokunulmaz):

1. **Hassas akustik ölçüm (`_measure_voice_acoustics`):**
   - Yalnızca konuşma aktif kareleri (`RMS >= -36 dBFS`, `30 ms` Hann pencere, `10 ms` kaydırma) incelenir; nefes ve boşluklar ölçümü bozmaz.
   - **Perde (`F0 Hz`):** `>650 Hz` sibilant/harmonik dalgalanmaları bastırmak için `<650 Hz` alçak geçiren uygulanır, `65–260 Hz` aralığında otokorelasyon + oktav yarılması koruması + **3 noktalı parabolik enterpolasyon** ile **`±0,1 Hz`** hassasiyette medyan `F0` bulunur.
   - **Tını (spektral eğim):** 3 algısal ses bandı ölçülür: göğüs sıcaklığı (`85–380 Hz`), ana gövde (`380–1600 Hz`), parlaklık (`1600–5500 Hz`). Buradan `warmth_tilt_db = low - mid` ve `bright_tilt_db = high - mid` hesaplanır.
   - **Aktif konuşma şiddeti:** `active_rms_db` ölçülür.
2. **Çapa (referans) seçimi:**
   - **2 blokta:** Turso `target_pitch_hz` hedefine (`107 Hz`) daha yakın olan sıcak blok **doğrudan çapa** seçilir. Çapa blok hiç pitch-shift görmez; yalnızca sapan blok çapanın perde ve tınısına hizalanır.
   - **3+ blokta:** Tekil sapmalara dayanıklı olması için tüm blokların **medyanı** referans alınır.
3. **Yumuşak düzeltme sınırları (robotikleşmeyi engelleyen kilitler):**
   - **Perde kaydırma varsayılan olarak KAPALI (`enable_pitch_shift=False`):** Faz-vokoder (`rubberband`) insan konuşmasındaki Türkçe ünsüzlerde (`s, ş, z, r`) metalik/robotik etki oluşturabildiği için varsayılan üretimde **devre dışıdır** (yalnızca açıkça `enable_pitch_shift=True` verilirse `[0.88, 1.13]` aralığında çalışır).
   - **2-bant şeffaf tını eşitlemesi:** Fark `>= 0,55 dB` ise `lowshelf=f=260:t=q:w=0.7` ve `highshelf=f=2200:t=q:w=0.7` ile `0.55` katsayılı yumuşak düzeltme uygulanır (sınır: `±2,6 dB`).
   - **Aktif RMS eşitleme + tepe koruması:** Blokların aktif konuşma şiddeti medyan hedefe çekilir (sınır: `±4,0 dB`); `0,94` üzeri tepeler sert kırpma yerine yumuşak `tanh` tavanıyla korunur.
4. **Şeffaf kayıt:** Her bloğun önce/sonra `f0_hz`, `active_rms_db`, `warmth_tilt_db`, `bright_tilt_db` değerleri ve uygulanan katsayılar `ses__100_AYNI_SES_ONAYLI.ses_bilgisi.json` içindeki `acoustic_harmonization` bölümüne kaydedilir.

### Katman 2 — Ölü Sessizlik Kırpma, Mikro-Fade ve Sıcak Oda Nefesi (`Room-Tone`)
**Fonksiyonlar:** `_trim_and_fade_phrase_pcm()`, `_estimate_quiet_floor_db()`, `_generate_warm_room_tone()`, `_stitch_wav_phrases()` ([`core/voice_pipeline.py`](../core/voice_pipeline.py))

1. Her bloğun başındaki ve sonundaki ölü sessizlik (`-46 dBFS` eşiği) kırpılır; nefes başlangıcını kesmemek için başta `25 ms`, sonda `40 ms` doğal pay bırakılır.
2. Başta `10 ms`, sonda `12 ms` kosinüs eğrili mikro-fade uygulanarak dijital tık/çıt tamamen engellenir.
3. Blok aralarına (`0,34 sn` normal geçiş, `0,46 sn` kutsal âyet/hadis öncesi es) **mutlak dijital sıfır (`0.0`) konulmaz**. Bunun yerine kaydın kendi doğal sessiz dip seviyesi `_estimate_quiet_floor_db()` ile ölçülür (`[-66, -56] dBFS` aralığına sınırlanır) ve `<900 Hz` hışırtısız sıcak stüdyo oda nefesi (`_generate_warm_room_tone()`, `15 ms` yumuşak giriş/çıkışlı) eklenir. Böylece kulaklıkta dinlerken blok ek yerinde "oda sesi kesildi / vakum oluştu" hissi doğmaz.
4. Kapanışta `0,60 sn` sakin kuyruk eklenip tüm parça kayıpsız `24 kHz 16-bit Mono PCM WAV` (`ses.wav`) olarak yazılır.

### Katman 3 — Blok Bazlı `faster-whisper` Hizalama ve Tam Cümle Sahne Kilidi
**Fonksiyonlar:** `_extract_whisper_words()`, `align_script_to_whisper()` ([`core/voice_pipeline.py`](../core/voice_pipeline.py)) · `build_scene_specs()` ([`core/orchestrator.py`](../core/orchestrator.py))

- Akustik eşitleme uygulanan blokların geçici WAV'ları (`harmonized_000.wav`, ...) diske yazılır ve `faster-whisper` (`base`, `cpu`, `int8`) uzun birleşik dosya yerine her `~15 sn`'lik blok üzerinde ayrı çalışır.
- Her kelimeye orijinal sahne cümle indeksi (`c = line_idx`) kesin olarak atanır ve `kelimeler.json` + kesin `line_timings` oluşturulur.
- `core/orchestrator.py` içindeki `has_exact_sentence_alignment` kontrolü sayesinde tüm sahne geçişleri ve Mushaf âyet kartları cümle ortasından kesilmeden birebir cümle sınırlarına kilitlenir.

### Katman 4 — Seyrek ve Yerinde 3 Katmanlı Melodisiz CC0 SFX Miksajı (`cinema_sfx_bed.wav`)
**Modül:** [`core/sfx_mixer_service.py`](../core/sfx_mixer_service.py) (`master_3layer_stereo_k10` · canlı kural: `sfx_sparse_breathing`)

- **Temel İlke (Aralıksız Çalmaz):** Arka plan sesleri video boyunca sürekli uğuldamaz; **anlatıcı sesi daima temiz ve önde kalır**, SFX yalnızca dramatik anlamı olan anlarda girip yumuşakça sessizliğe çekilir:
  - **Katman 1 — `zemin` (Seçili Atmosfer Adacıkları):** 30 sn (6 sahne) videoda yalnızca **açılış (`S0`)** ve **kapanış (`S_son`)** sahnelerinde; 60 sn (`10+` sahne) videoda ek olarak en fazla **1 orta doruk/âyet sahnesinde** (`0,65 sn` kosinüs açılış, `0,85 sn` kapanış erimesi; `-26,5..-23,0 dB`) çalar. Videonun gövdesinde (`~%60–70`) arka plan yatağı tamamen susar.
  - **Katman 2 — `gecis` (Kısa & Seyrek Dönüm Nefesi):** Yalnızca gerçek perde/ritim dönüm noktalarında, en fazla **`1,25 sn`** süreyle (`-21,5..-18,0 dB`) ve `>24 sn` videolarda en az **`9,0 sn`** sessiz aralık bırakarak çalar.
  - **Katman 3 — `vurgu` (Nadir Doruk Aksanı):** Yalnızca kutsal âyet açılışı / doruk anında, en fazla **`1,65 sn`** süreyle (`-20,5..-17,0 dB`) ve `>24 sn` videolarda en az **`9,5 sn`** aralıkla sahne girişindeki nefes boşluğuna yerleştirilir.
- **Derin Ducking & Sessizlik Penceresi:** Konuşma anında atmosfer zemini **`-17 dB`** (`SPEECH_DUCK_GAIN = 0.14`), kısa cue kuyrukları **`-10,5 dB`** (`CUE_SPEECH_DUCK_GAIN = 0.30`) kısılır; kutsal âyet öncesinde `0,40 sn` (`-34 dB`) sükûnet çukuru açılır ve `-0,9 dBFS` tavan korunur.
- Anlatıcı sesi ham kanalında korunur (`narratorUntouched: true`), ek yankı veya yapay reverb basılmaz. Remotion sahnesinde `cinema_sfx_bed.wav` `0,9` kazanç + `0,25 sn` açılış / `0,40 sn` kapanış fade'iyle sesle harmanlanır.

### Katman 5 — Final MP4 2 Geçişli Doğrusal Reels/Shorts Broadcast Mastering (`-14 LUFS`)
**Fonksiyon:** `_master_final_mp4_audio_reels()` ([`core/orchestrator.py`](../core/orchestrator.py))

Remotion'ın Chromium WebAudio mikseri mono anlatıcıyı stereo mikse koyarken `-3 dB` pan düşüşü yapabildiği ve yayın loudness limiti uygulamadığı için, render bittikten hemen sonra şu 2 geçişli mastering otomatik çalışır:

1. **1. Geçiş (Ölçüm):** FFmpeg `loudnorm=I=-14.0:TP=-1.0:LRA=7.0:print_format=json` ile final MP4'ün gerçek `input_i`, `input_tp`, `input_lra`, `input_thresh`, `target_offset` değerleri ölçülür.
2. **2. Geçiş (Doğrusal Uygulama):** Video akışına **hiç dokunulmadan (`-c:v copy`)** `linear=true` parametresiyle tek bir sabit doğrusal kazanç + şeffaf `-1,0 dBFS` True Peak koruması uygulanır ve `AAC 320 kbps · 48 kHz · +faststart` olarak MP4'e yazılır.
   - `linear=true` kullanıldığı için 1 geçişli AGC pompalaması oluşmaz; sesin doğal dinamik aralığı (`LRA ~3 LU`), konuşma/SFX ducking oranı ve âyet öncesi sessizlik pencereleri aynen korunur.
   - Ses zaten `-14,0 ± 0,5 LUFS` ve `-1,0 dBFS` altındaysa işlem atlanır (gereksiz yeniden kodlama yapılmaz).

---

## 4. Kota Koruması, Çevrimdışı Test ve Yeniden Kullanım

- **Sıfır Kota ile Yeniden Kurgu / Render:** Elde onaylı bir WAV zaten varsa `produce_video_from_lines(..., custom_audio_path=".../ses__100_AYNI_SES_ONAYLI.wav")` geçilir; Cloudflare'e yeni istek atılmadan doğrudan hizalama, SFX miksajı, render ve `-14 LUFS` mastering çalışır.
- **Test / Çevrimdışı Kilit:** `NEXUS_BLOCK_TTS_NETWORK=1` ortam değişkeni ayarlandığında dış Cloudflare/Turso TTS ağı tamamen bloke edilir.
- **Doğrulama Komutu:**
  ```powershell
  python -m ruff check core/voice_pipeline.py core/orchestrator.py tests/test_alignment.py --select F,E9,W6
  python -m pytest tests/test_alignment.py -q
  ```

---

## 5. Kanıtlanmış Referans Ölçümü (`Asr Sûresi · 32,90 sn`)

| Ölçüt | Eski (`7` mikro çağrı, ham Remotion çıkış) | Güncel (`coherent_block_v2` + Akustik Eşitleme + `-14 LUFS`) |
|---|---|---|
| **Cloudflare API Çağrısı** | `7` parça (`5–10` kelime) | **`2` dengeli blok** (`24 + 25` kelime, `2/2 %100 AYNI SES ONAYLI`) |
| **Bloklar Arası Perde (F0) Farkı** | `112,7 → 129,7 Hz` (`+17,0 Hz` sıçrama) | **`113,56 → 114,67 Hz`** (`1,11 Hz` — tek ağız bütünlüğü) |
| **Bloklar Arası Aktif RMS Farkı** | `-17,0 → -18,8 dB` (`1,8 dB` düşüş) | **`-17,24 → -17,10 dB`** (`0,14 dB`) |
| **Alt Bas Sıcaklığı (`low_db`) Farkı** | Yarı yarıya düşüş (`%52 → %24`) | **`17,41 → 17,14 dB`** (`0,27 dB`) |
| **Ek Yeri (`15,08–15,46 sn`)** | Mutlak dijital sıfır | **`-66,0 dBFS` sıcak oda nefesi** (görünmez geçiş) |
| **Final MP4 Loudness (EBU R128)** | `-17,9 LUFS` · True Peak `-5,9 dBFS` | **`-13,9 LUFS` · True Peak `-1,8 dBFS` · `0` kırpma · `LRA 2,9 LU`** |
