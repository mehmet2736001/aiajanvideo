# 01 · Görsel Dünyalar Rehberi (478 Arkaplan & 56 Flagship Sinema Dünyası)

## 1. Kalite Katmanları (`kalite_sinifi`)

| Kalite Sınıfı | Adet | Kaynak Modül | Öncelik / Kullanım |
|---|---:|---|---|
| `flagship_faz2` | **56** | `src/templates/animations/cinema/{dogaSu,kozmos,siyerMekke}.ts` | 1. öncelik: 4-perdeli sinema renderları (`siyerMekke: 19`, `kozmos: 22`, `dogaSu: 15`) |
| `elmalili_6katman` | **243** | `src/templates/animations/backgroundEngines.ts` | 2. öncelik: Elmalılı *Hak Dini Kur'an Dili* tematik 6 katmanlı sahneler |
| `standart` | **179** | `backgroundEngines.ts` / `TefekkurVideo.tsx` | 3. öncelik: Genel gökyüzü, bulut denizi ve yardımcı atmosfer katmanları |

---

## 2. Öne Çıkan Flagship Dünyalar ve `renderer_ailesi` Haritası

Aşağıdaki dünyalarda `NO_DUPLICATE_RENDERER_FAMILY` kuralı gereği tek bir videoda aynı aile yalnızca **1 kez** kullanılabilir:

- **Mekke & Kâbe & Hira (`siyerMekke.ts`):**
  - `bg_mecca_571_dawn_streets` (`mecca_streets`) — 571 Mekke sokakları & şafak ışığı (kemersiz temiz çerçeve)
  - `bg_kaaba_sacred_sanctuary` / `bg_fil_1_kaaba_protected_571` (`kaaba_3d`) — 3B izometrik Kâbe-i Muazzama & Kisve şeridi
  - `bg_alak_1_hira_iqra_first_revelation` / `bg_hira_cave_horizon` (`hira_cave`) — Hira mağarası kaya ağzı & ufuk huzmesi
  - `bg_medina_green_dome_dawn` / `bg_medina_alley` / `bg_tevbe_quba_mosque_dawn` (`medina_dome` / `medina_lanterns`) — Kubbe-i Hadrâ & Medine kandil sokağı
  - `bg_kisra_palace_extinguished_fire` (`kisra_palace`) — Medâin Eyvân-ı Kisrâ sütunları & sönen bin yıllık ateş
  - `bg_isra_haram_to_aqsa_night` / `bg_aqsa_courtyard_twilight` / `bg_jerusalem_golden_rock_dawn` — Kudüs & Mescid-i Aksâ
  - `bg_scriptorium_parchment_desk` — Kamış kalem, hokka, hat & parşömen rahlesi
- **Kozmos & Mizan (`kozmos.ts`):**
  - `bg_nur_35_mishkat_crystal_lamp`, `bg_nisa_nuran_mubina_radiance`, `bg_bakara_kitab_light_vault`, `bg_fatiha_alemin_cosmos`, `bg_fatiha_yevmiddin_horizon`, `bg_sirat_mustakim_lightpath`, `bg_milkyway`, `bg_nebula`
- **Doğa, Çöl & Su (`dogaSu.ts`):**
  - `bg_desert_dunes`, `bg_canyon_stars`, `bg_desert_camp`, `bg_sandstorm_golden_dunes` (Hicret & Sevr çölü)
  - `bg_fatiha_rahmet_valley`, `bg_sunrise_valley`, `bg_olive_grove_dawn`, `bg_forest_cypress` (Rahmet vadisi)
  - `bg_nur_40_abyss_stacked_waves`, `bg_stormy_sea_lighthouse`, `bg_hud_noah_ark_cudi_dawn`, `bg_ocean_moon` (Su/deniz sahneleri)

---

## 3. Zorunlu Görsel Güvenlik Kuralları

1. **`ONLY_HANEFI_FIGURELESS`:** Her sahnede mimari, ışık, kaligrafi ve tabiat ön plandadır; hiçbir figüratif insan/hayvan/melek/put unsuru çizilmez.
2. **`NO_FLOATING_ICON_ON_CINEMA_WORLD`:** `flagship_faz2` dünyaların üzerine havada uçan slayt ikonları (`anim_*`) basılmaz; optik ışıklar beyaz/neon patlamayı önlemek için `lighter` yerine **`screen`** modunda işlenir (`cinemaPrimitives.ts`).
3. **`NO_SEA_ON_LAND_SCENES`:** Söz diziliminde su/deniz/dalga/fırtına/gemi/tufan bağlamı yoksa `SU` kategorisi ve fırtına dünyaları `katalog_service.py` tarafından otomatik dışlanır.
4. **Dikey Perde Önlemi:** Gökyüzü ve ufuk katmanlarında yapay dikey ışık perdesi yerine pürüzsüz atmosferik radial/gradient katmanlama tercih edilir.
