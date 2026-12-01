# 03 · 114 Sûre, Kur'ân Tefsir Fihristi & Siyer Bağlantı Rehberi

Bu rehber, kullanıcı veya yönetmen **"Nûr Sûresi 34"**, **"Enbiyâ 21:107"** veya **"571 Kutlu Doğum"** dediğinde sistemin nasıl milisaniyeler içinde eksiksiz görsel + Arapça kelime/meâl + 3 katmanlı melodisiz ses çıkardığını açıklar.

---

## 1. İki Katmanlı Çözüm Mimarisi

1. **Haricî Tefsir Fihristi (`E:\tursovertitabanımgüncel\kuran_master_fihrist_v2.db`):**
   - `core/quran_verse_service.py` + `core/tefsir_fihrist_service.py` üzerinden Arapça metin, kelime-kelime Türkçe anlamlar, Diyanet *Kur'an Yolu* özeti, Elmalılı *Hak Dini Kur'an Dili* blokları ve 32 Kur'ân mekânı (`quran_places`) okunur.
2. **İç Köprü Tablosu (`sure_ayet_eslesmeleri` — 133 Satır):**
   - `katalog/araclar/sure_koprusu_olustur.py` tarafından doldurulur ve `katalog/veri/nexus_katalog.db` içine gömülür.
   - **114 Sûre Genel Satırı (`sure_no 1..114, ayet_no IS NULL`):** Tüm 114 sûre kapsanır; doğrudan `SR_sure_setleri` (`SFX-SR-*`) açılış sesleri, mekân-uyumlu flagship arkaplanlar ve uzun zemin/vurgu sesleri bağlıdır. (`Hac`, `Şuarâ`, `Lokmân` için özel alan SFX eşlemeleri tanımlıdır.)
   - **19 Özel Âyet & Siyer Satırı (`ayet_no IS NOT NULL`):**
     - Siyer Olayları (`sure_no = 0`): `0:571` (*Yıl 571 Kutlu Doğum*), `0:572` (*Kisrâ Sarayı & Sönen Ateş*), `0:622` (*Hicret & Kubbe-i Hadrâ*).
     - Meşhur Âyetler: `1:1`, `2:127`, `2:255` (*Âyetü'l-Kürsî*), `2:286`, `9:40` (*Sevr Sekîneti*), `12:87`, `17:1` (*İsrâ & Mescid-i Aksâ*), `21:107` (*Âlemlere Rahmet*), `24:35` (*Âyetü'n-Nûr*), `24:40` (*Engin Deniz Karanlıkları*), `33:46`, `39:53`, `94:5`, `96:1` (*İkra / Hira*), `105:1` (*Fîl Yılı*), `112:1` (*İhlâs*).

---

## 2. Akıllı Farkındalık: Nûr 24:34 vs. Nûr 24:40

- **`"Nur Suresi 34. ayet"`:** Kara ve vahiy/öğüt bağlamı taşıdığı için `NO_SEA_ON_LAND_SCENES` devrededir; deniz/fırtına varlıkları engellenir (`bg_nur_40_abyss_stacked_waves` seçilmez). Nûr âyetleri + kozmik hikmet (`bg_fatiha_alemin_cosmos` / `bg_bakara_kitab_light_vault`) + `KUTSAL_PENCERE` merkez kart + `SFX-SR-NRS-01` gelir.
- **`"Nur 24:40 engin deniz dalgalari"`:** Âyetin kendi metninde deniz ve üst üste dalgalar geçtiği için su bağlamı açılır; tam nokta atışı olarak `bg_nur_40_abyss_stacked_waves` + `SFX-DG-STO-02` + `SFX-SR-NRS-01` seçilir.
- **Alakasız Elmalılı Koruyucusu:** Belirli bir sûre numarası (ör. `24`) istendiğinde, yalnızca kelime benzerliği yüzünden başka sûrelerin (`bg_elmalili_002_*` gibi) `flagship_faz2` veya hedef sûre dünyalarının önüne geçmesi skor cezası (`-10.0`) ile engellenir.
