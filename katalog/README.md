# NEXUS Akıllı Medya & Sinema Katalogu

**2.749 doğrulanmış üretim varlığı**, **114 sûre + 19 özel Siyer/meşhur âyet köprüsü**, **1.953 CC0 telifsiz ses efekti** ve **8 zorunlu Hanefî/sinema kuralını** tek bir **SQLite + FTS5** veritabanında birleştiren hızlı üretim merkezi.

---

## 1 Dakikalık Hızlı Başlangıç

```powershell
# 1. Herhangi bir âyet, konu veya sahne için tam üretim reçetesi al (~25 ms):
python katalog/araclar/sorgula.py "Nur Suresi 34. ayet"
python katalog/araclar/sorgula.py "571 Mekke safagi Kutlu Dogum" --json

# 2. Yalnızca belirli türde FTS5 arama yap:
python katalog/araclar/sorgula.py "Hira ilk vahiy" --arama --tur bg --limit 5
python katalog/araclar/sorgula.py "rahmet huzur" --arama --tur sfx --limit 8

# 3. Veritabanını yeniden kur ve bütünlüğünü doğrula:
python katalog/araclar/katalog_olustur.py
python katalog/araclar/dogrula.py
```

---

## Klasör Haritası

- `katalog/KULLANIM_KILAVUZU.md`: İnsan ve AI ajanlar için uçtan uca Python API + CLI rehberi.
- `katalog/ETIKETLEME_KURALLARI.md`: Varlık ID öneki sözleşmesi (`tr_*`, `pt_*`, `cam_*`, `style_*`) ve 8 zorunlu kural.
- `katalog/veri/nexus_katalog.db`: Canlı **SQLite + FTS5** veritabanı (`2.749` varlık, `43.580` etiket kenarı, `3.007` ilişki, `133` sûre/âyet köprüsü).
- `katalog/veri/sfx_kutuphanesi/sesler/`: 34 Türkçe kategori klasöründe **1.953** `.mp3` / `.flac` CC0 ses + `rehberler/` altında kaynak kılavuzlar.
- `katalog/sema/`: `katalog_schema.sql` + `etiket_taksonomisi.json`.
- `katalog/araclar/`: `katalog_olustur.py`, `sure_koprusu_olustur.py`, `sorgula.py`, `dogrula.py`, `ses_kutuphanesini_yerlestir.py`.
- `katalog/rehberler/`:
  1. [01_gorsel_dunyalar_rehberi.md](rehberler/01_gorsel_dunyalar_rehberi.md) — 478 arkaplan & 56 Faz 2 amiral gemisi sinema dünyası
  2. [02_ses_kutuphanesi_rehberi.md](rehberler/02_ses_kutuphanesi_rehberi.md) — 1.953 CC0 ses, 34 klasör & melodisiz miksaj
  3. [03_kuran_tefsir_baglanti_rehberi.md](rehberler/03_kuran_tefsir_baglanti_rehberi.md) — 114 sûre + meşhur âyet/Siyer & Fihrist köprüsü
  4. [04_kurgu_storyboard_rehberi.md](rehberler/04_kurgu_storyboard_rehberi.md) — 5 perdeli film arkı, çekim ölçeği & 0.40 sn sessizlik
  5. [05_tipografi_ve_kamera_rehberi.md](rehberler/05_tipografi_ve_kamera_rehberi.md) — 75 metin + 24 kamera + 36 geçiş + 28 parçacık

---

## Değişmez Kırmızı Çizgiler

- **%100 Hanefî Fıkhı & İslâm Ahlâkı (`ONLY_HANEFI_FIGURELESS`):** Sıfır insan, yüz, el, beden, peygamber, melek, put veya canlı hayvan figürü.
- **Varsayılan Melodisiz Ses Kilidi (`NO_MELODIC_DEFAULT`):** Yalnızca `gurultu` + `tonal` (`1.864` ses) seçilir; `melodik` (`89` ses) varsayılan olarak dışlanır.
- **Kilitli Anlatıcı (`VOICE_0069_IMMUTABLE`):** `#0069 (10kalp · deneme_77 · VA1-D2D65CDC)` bayt düzeyinde dokunulmaz.
- **Konuşma Üzeri Baskılama & 3 Katman (`MAX_3_SFX_LAYERS`):** Aynı anda en fazla `zemin + gecis + vurgu`; konuşmada en az `-8 dB` *ducking*; tepe sınırı `-0.9 dBFS`.
