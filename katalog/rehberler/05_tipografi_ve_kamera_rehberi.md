# 05 · Tipografi, Kamera, Geçiş, Parçacık & Güvenli Bölge Rehberi

Bu rehber, görsel dünya üzerine binen **75 tipografi**, **24 kamera**, **36 geçiş** ve **28 parçacık** motorunun teknik sözleşmesini özetler (`src/templates/animations/`).

---

## 1. 75 Tipografi Motoru (`text` Türü — `textMotionEngines.tsx`)

| Kategori | Adet | Alan (`zone`) & Kullanım |
|---|---:|---|
| `ZARIF` | 18 | Prizma, yaldız, ince cam & zarif editoryal altyazı barları (`lower` / `center` / `full`) |
| `KUTSAL_PENCERE` | 17 | Merkez (`center`) tezhipli âyet/hadis penceresi (`txt_ayet_*`, `txt_hadis_window`, `txt_emerald_kitabe`) |
| `EDITORYAL` | 12 | Kısa vurucu belgesel başlıkları ve satır altı odak kartları |
| `YAZIM` | 10 | Kamış kalem / mürekkep yazım ritmi ve satır içi odak |
| `SIIRSEL` | 8 | Nefesli şiirsel merkez/alt geçiş stili |
| `INFOGRAFIK` | 6 | Tarihî yıl (`571`, `622`), sayı ve Siyer zaman mührü |
| `KINETIK` | 4 | Yüksek ritimli kısa açılış / kanca cümleleri |

### Merkez Kartlar & Alt Yazı Kontrast Kuralları
- Merkez (`alt_tur = 'center'`) veya kutsal âyet sahnelerinde **`NO_FLOATING_ICON_ON_CINEMA_WORLD`** geçerlidir: `katalog_service.py` otomatik olarak `anim = None` döndürür, arka plan `centerVeil` koyultmasıyla Arapça/Türkçe metin okunabilirliğini korur.
- Alt bant (`lower`) ve pasif altyazılarda `rgba(248, 250, 252, 0.78)` seviyesinde yüksek kontrast ve dikey `9:16` Shorts/Reels/TikTok alt/sağ platform butonlarından kaçınan güvenli bölge (`safe-zone`) hizalaması uygulanır.

---

## 2. Kamera (24), Geçiş (36) ve Parçacık (28) ID Sözleşmesi

Veritabanındaki tekil `varliklar.id` önekleri ile TypeScript/Remotion çalışma zamanı (`runtime_id` / `alt_tur`) eşleşmesi:

| Tür | Veritabanı ID | Çalışma Zamanı (`runtime_id`) | Öne Çıkan Örnekler |
|---|---|---|---|
| `camera` (24) | `cam_<kod>` | `<kod>` | `contemplative_still_breathe`, `orbit_sway`, `macro_creep_in`, `dolly_push_breathe`, `majestic_pullback` |
| `transition` (36) | `tr_<kod>` | `<kod>` | `crossfade`, `flash_gold`, `iris_open`, `blur_in`, `shimmer_dissolve`, `wipe_up` (`OPTIK` kategorisi kutsal temalarda öne çıkar) |
| `particle` (28) | `pt_<kod>` | `<kod>` | `sunbeam_motes`, `nur_fireflies`, `ink_motes`, `prism_shards`, `sand_wind_grains`, `starlight_twinkle` |
| `style` (5) | `style_<kod>` | `<kod>` | `hasbihal_gurup`, `tefekkur_hikmet`, `munacat_seher`, `kissadan_hisse`, `ayet_tezhip` |

> **Önemli Not:** `TRANSITIONS` ve `CAMERA_MODES` içinde ortak kullanılan `"zoom_in"` ve `"zoom_out"` adları `tr_zoom_in` vs. `cam_zoom_in` önekleri sayesinde sıfır çakışmayla indekslenir; çalışma zamanına geçirirken her zaman `item["runtime_id"]` kullanın.
