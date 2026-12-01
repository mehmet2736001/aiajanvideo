# NEXUS Akıllı Medya & Sinema Katalogu — Etiketleme, İsimlendirme ve Kalite Kuralları

Bu belge `katalog/` sisteminin **resmî veri sözleşmesi**dir. Hem yapay zekâ ajanları hem Python/TypeScript modülleri tüm varlık ekleme, etiketleme ve sorgulama işlemlerini aşağıdaki standartlara göre yapar.

---

## 1. Klasör Yapısı

- `katalog/sema/katalog_schema.sql`: SQLite + FTS5 şeması (`katalog_meta`, `varliklar`, `ses_detaylari`, `etiketler`, `varlik_etiketleri`, `sure_ayet_eslesmeleri`, `kurallar`, `varlik_iliskileri`, `varliklar_fts`).
- `katalog/sema/etiket_taksonomisi.json`: Zorunlu Hanefî/melodisiz kurallar, 3 ana grupta kanonik etiket sözlüğü ve 34 SFX kategori klasörü haritası.
- `katalog/veri/nexus_katalog.db`: Tüm **2.749** varlığı tek dosyada sunan derlenmiş FTS5 veritabanı.
- `katalog/veri/sfx_kutuphanesi/sesler/<34_KATEGORI>/`: **1.953 adet** telifsiz CC0-1.0 ses dosyası (`.mp3` / `.flac`) + 105 Türkçe rehber (`rehberler/`).
- `katalog/araclar/katalog_olustur.py`: Kaynak koddan ve `manifest.json`'dan veritabanını deterministik olarak yeniden inşa eden ETL motoru.
- `katalog/araclar/dogrula.py`: Veritabanı bütünlüğü, diskteki 1.953 ses dosyasının varlığı, FTS5 senkronizasyonu ve zorunlu kuralları denetleyen doğrulayıcı.

---

## 2. Varlık Türleri ve Tekil ID Sözleşmesi

`varliklar.id` birincil anahtarının çarpışmaması için (`zoom_in` / `zoom_out` geçiş ve kamera modlarında aynı ada sahip olduğundan) şu önek standardı uygulanır:

| `tur` | Adet | `varliklar.id` Formatı | Çalışma Zamanı Kodu (`alt_tur` / `runtime_id`) | Kaynak Modül |
|---|---:|---|---|---|
| `bg` | 478 | `bg_*` | `bg_mecca_571_dawn_streets` | `cinema/*.ts`, `backgroundEngines.ts` |
| `anim` | 150 | `anim_*` | `anim_lantern_swing` | `visualMotionEngines.ts` |
| `text` | 75 | `txt_*` | `engine` alanı (`ayet_kisa_lacivert` vb.) | `textMotionEngines.tsx` |
| `transition` | 36 | `tr_<kod>` | `tr_zoom_in` -> `zoom_in` | `cameraAndTransitions.ts` |
| `particle` | 28 | `pt_<kod>` | `pt_nur_fireflies` -> `nur_fireflies` | `particleEngines.ts` |
| `camera` | 24 | `cam_<kod>` | `cam_orbit_sway` -> `orbit_sway` | `cameraAndTransitions.ts` |
| `style` | 5 | `style_<kod>` | `style_siyer_destani` -> `siyer_destani` | `narration_styles_library.py` |
| `sfx` | 1.953 | `SFX-<KAT>-<AİLE>-<NN>` | `SFX-UZ-ZNR-02` | `katalog/veri/sfx_kutuphanesi/` |

---

## 3. Kalite Sınıfları ve Öncelik Hiyerarşisi

1. **`flagship_faz2`**: `src/templates/animations/cinema/` altında (`siyerMekke.ts`, `kozmos.ts`, `dogaSu.ts`) fotoğrafik `screen` harmanlamalı, 3-nokta ışıklı ve 4-perdeli olarak el emeğiyle yazılmış amiral gemisi sinema dünyaları. Eşleşen temalarda her zaman en yüksek skoru alır.
2. **`elmalili_6katman`**: Elmalılı Hamdi Yazır *Hak Dini Kur'an Dili* âyet tefsirlerinden üretilmiş 6 katmanlı tematik sahneler.
3. **`cc0_sentez`**: NumPy/TDF ile sıfırdan sentezlenmiş telifsiz 1.953 ses varlığı (tüm teknik RMS/Peak/Spektral verileri `ses_detaylari` tablosundadır).
4. **`standart`**: Temel gökyüzü/doğa arka planları, 150 animasyon, 75 tipografi, 36 geçiş, 28 parçacık, 24 kamera ve 5 anlatım üslubu.

---

## 4. Kanonik Etiket Grupları & Türkçe Normalizasyon

- Tüm metin ve etiketler `norm_ascii()` ile katlanır: `ç→c`, `ğ→g`, `ı/İ/I/î→i`, `ö→o`, `ş→s`, `ü/û→u`, `â→a`.
- `varliklar_fts` tablosundaki `arama_metni_norm` sütunu `unicode61 remove_diacritics 2` ile indekslenir; böylece kullanıcı `Kâbe`, `kabe` veya `KABE` yazdığında aynı BM25 puanıyla sonuç döner.
- Üç kanonik etiket grubu (`etiket_taksonomisi.json`):
  - **Kutsal Mekânlar:** `mekke`, `kabe`, `hira`, `medine`, `kudus`, `kisra`, `safa_merve`
  - **Manevî Temalar:** `nur`, `rahmet`, `tevhid`, `ibret`, `takva`, `dua`, `mizan_ahiret`, `ilim_hat`
  - **Doğa & Atmosfer:** `col_sevr`, `deniz_firtina`, `kozmos`, `vadi_cennet`

---

## 5. Zorunlu 8 Güvenlik ve Sinema Kuralı (İhlali Yasaktır)

1. **`ONLY_HANEFI_FIGURELESS`**: %100 Hanefî fıkhı & İslâm ahlâkı — hiçbir görselde insan, yüz, el, beden, peygamber, melek, put veya canlı hayvan figürü bulunamaz (`hanefi_figursiz = 1`).
2. **`NO_MELODIC_DEFAULT`**: Varsayılan ses seçiminde yalnızca ritimsiz ve melodisiz (`gurultu` + `tonal`) **1.864 ses** kullanılır; `melodik` (`89` ses) varsayılan olarak dışlanır (`melodisiz_uygun = 1`).
3. **`VOICE_0069_IMMUTABLE`**: Kilitli ana anlatıcı sesi `#0069 (10kalp · deneme_77 · VA1-D2D65CDC)` bayt düzeyinde korunur; zemin/SFX konuşma sırasında en az `8 dB` kısılır (*ducking*).
4. **`MAX_3_SFX_LAYERS`**: Aynı anda en fazla **3 ses katmanı** (uzun dikişsiz zemin + sahne geçişi + âyet/kelime/dramatik vurgu) kullanılır; tepe çıkış `-0.9 dBFS` / `-1.5 dBFS` ile sınırlıdır.
5. **`NO_DUPLICATE_RENDERER_FAMILY`**: Tek videoda aynı görsel `renderer_ailesi` (`kaaba_3d`, `medina_dome` vb.) birden fazla kez seçilemez.
6. **`NO_SEA_ON_LAND_SCENES`**: Metinde deniz, gemi, nehir, tufan, yağmur veya su geçmiyorsa `SU` kategorisi seçilemez.
7. **`NO_FLOATING_ICON_ON_CINEMA_WORLD`**: Tam-sahne sinema dünyalarında ve merkez âyet kartlarında havada asılı slayt `anim_*` ikonu kapatılır; optik ışıklar `lighter` yerine `screen` harmanlamada işlenir.
8. **`DRAMATIC_PAUSE_BEFORE_SACRED`**: Kutsal âyet ve Perde 4 doruk sahneleri öncesinde `0.40 sn` dramatik nefes/sessizlik boşluğu bırakılır.

---

## 6. Güncelleme İş Akışı

Yeni bir görsel motor, Elmalılı sahnesi veya ses eklendikten sonra mutlaka şu iki komut çalıştırılmalıdır:

```powershell
python katalog/araclar/katalog_olustur.py
python katalog/araclar/dogrula.py
```
