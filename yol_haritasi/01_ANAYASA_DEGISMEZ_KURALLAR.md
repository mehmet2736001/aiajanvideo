# 01 — ANAYASA: Değişmez Çekirdek Kilitler

> **Seviye 1 (En Üst Hüküm):** Bu belgedeki maddeler proje var olduğu sürece değişmez kabul edilir. Hiçbir yeni özellik, istem (*prompt*), API parametresi veya render şablonu bu 6 anayasa maddesini delemez.

---

## Madde 1 — %100 Hanefî Fıkhı Figürsüzlük Kilidi (`ONLY_HANEFI_FIGURELESS`)
- Videolarda hiçbir surette **insan, yüz, göz, el, organ, peygamber, melek, sahabe veya canlı hayvan figürü / silüeti** yer alamaz.
- Haricî AI karakter üretimi, yüz/karakter görseli yükleme (`/api/character/upload` -> HTTP `403`) ve `use_character = true` özelliği kalıcı olarak kilitlidir.
- Tüm görseller **%100 kodla** (Remotion 2D Canvas + saf SVG mimarî, tabiat, hat, kaligrafi ve kozmoloji katmanları) çizilir.

## Madde 2 — Varsayılan Melodisiz & Enstrümansız CC0 SFX Kilidi (`NO_MELODIC_DEFAULT`)
- Ses tasarımında yalnızca ritimsiz/enstrümansız (`gurultu` + `tonal`) kategorisinden **`1.864` melodisiz CC0 ses** kullanılır; müzik/melodi/enstrüman (`89` adet `melodik`) varsayılan üretimde dışlanır.
- Tek bir anda en fazla **3 eşzamanlı ses katmanı** (`zemin` + `gecis` + `vurgu`) çalar.
- Konuşma anında alt sesler en az **`-8 dB` ducking** ile kısılır; konuşma öncesi **`0.40 sn` dramatik sessizlik** bırakılabilir ve master çıkış **`-0.9 dBFS`** limiter ile korunur.

## Madde 3 — Kilitli Anlatıcı Sesi (`VOICE_0069_IMMUTABLE`)
- Anlatıcı sesi **`#0069 (10kalp · deneme_77 · VA1-D2D65CDC)`** Profili üzerinde bayt düzeyinde kilitlidir.
- 24 kHz WAV ses verisi yeniden kodlanmaz ve ses klonlama kimliği değiştirilmez; referans master WAV kaydı (`cache/projeler/kutlu-dogum-571-1dk/ses__100_AYNI_SES_ONAYLI.wav`) SHA-256 ile doğrulanır.
- Uçtan uca ses sentezi (`coherent_block_v2`), bloklar arası akustik eşitleme, oda nefesi birleştirme ve final MP4 `-14 LUFS` yayın mastering kuralları [`07_SES_URETIM_VE_MASTERING_KILAVUZU.md`](07_SES_URETIM_VE_MASTERING_KILAVUZU.md) dosyasında tanımlıdır.

## Madde 4 — Varsayılan Arapça Hat & Âyet Sonu Gülü (`ZAKIRUN_FONT_AND_ROSETTE`)
- Tüm Arapça Kur'ân metinleri yalnızca [`public/fonts/Zakirun-Regular.ttf`](../public/fonts/Zakirun-Regular.ttf) (`ZAKIRUN_ARABIC_FONT`) ile render edilir; eski `Scheherazade New` fontu kullanılmaz.
- Âyet numaraları ham Unicode âyet işareti (`۝`) ile değil, projeye özel [`AyetEndRosette`](../src/components/AyetEndRosette.tsx) bileşeni (`<AyetEndRosette />` DOM/SVG ve `drawAyetEndRosette2D` 2D Canvas) ile gösterilir.

## Madde 5 — Diyanet Vakfı Birincil Meâl & Turso Sözleşmesi (`TURSO_PRIMARY_MEAL`)
- Kur'ân meâlleri ana Turso veritabanındaki `translations` tablosundan `ayet_id` (`SSSAAA`, örn. `002255`, `039053`) ile çekilir (çevrimdışı ortamda yerel SQLite/CSV yedeği devreye girer).
- **Varsayılan birincil AI ve sahne referansı:** `diyanet_vakfi` (`tr-vakfi`).
- Desteklenen diğer meâller: `kuran_yolu` (`tr-diyanet-yeni`), `hayrat_nesriyat` (`tr-hayrat`), `omer_nasuhi` (`tr-bilmen`), `suleyman_ates` (`tr-ates`) ve `elmalili` (`tr-elmalili`).

## Madde 6 — Saf Ana Uygulama & `cache/` İzolasyon Kanunu (`CLEAN_PUBLIC_AND_CACHE_ISOLATION`)
- **`public/` içinde yalnızca 3 kalıcı klasör bulunabilir:** [`public/fonts/`](../public/fonts/), [`public/sfx/`](../public/sfx/), [`public/assets/`](../public/assets/).
- Üretilen bütün projeler (`.mp4`, `ses.wav`, `kelimeler.json`, `cinema_sfx_bed.wav`, `props.json`, `pano.jpg`) yalnızca **`cache/projeler/<slug>/`** içine yazılır.
- Remotion render aşamasında [`core/orchestrator.py`](../core/orchestrator.py) `cache/_render_stage/<slug>/` altında geçici sahneleme (*staging*) dizini kurup `--public-dir` bayrağıyla render alır ve bitiminde siler.
- Testlerde üretilen dosyalar **`tmp_path`** veya **`cache/test_ciktilari/`**, tool önbellekleri **`cache/tooling/`** içinde tutulur; kök dizine `out/`, `.pytest_cache/`, `.ruff_cache/` veya deneme kareleri bırakılmaz.
- Hiçbir gizli anahtar (`api_keys.json`, `turso_credentials.json`, `data/turso_quran_secret.json`) çıktıya, loga veya ZIP paketine yazdırılmaz.
