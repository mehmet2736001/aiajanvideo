# NEXUS Akıllı Medya & Sinema Katalogu — Ana Kullanım Kılavuzu

Bu kılavuz; hem yönetmen/geliştiricilerin hem de otonom yapay zekâ ajanlarının `katalog/` altındaki tüm görsel, işitsel ve Kur'ân/Siyer varlıklarını tek bir **SQLite + FTS5** motoru (`core/katalog_service.py`) üzerinden en hızlı ve kurallara %100 uygun biçimde kullanması için hazırlanmıştır.

---

## 1. Envanter Özeti (`nexus_katalog.db`)

| Tablo / Varlık Türü | Adet | Kapsam |
|---|---:|---|
| `bg` (Arkaplan Sahneleri) | **478** | 56 `flagship_faz2` + 243 `elmalili_6katman` + 179 `standart` |
| `anim` (Hareket Efektleri) | **150** | Sembolik sahne animasyonları (`visualMotionEngines.ts`) |
| `text` (Tipografi Motorları) | **75** | 7 kategoride 37 merkez + 37 alt-bant + 1 tam ekran |
| `transition` (Geçişler) | **36** | Optik & hareketli geçişler (`tr_*`, `cameraAndTransitions.ts`) |
| `particle` (Parçacıklar) | **28** | Prosedürel atmosfer parçacıkları (`pt_*`, `particleEngines.ts`) |
| `camera` (Kameralar) | **24** | 2.5D sinematik kamera hareketleri (`cam_*`, `cameraAndTransitions.ts`) |
| `style` (Anlatım Üslubu) | **5** | WPM & nefes bütçeli üsluplar (`style_*`, `narration_styles_library.py`) |
| `sfx` (CC0 Ses Efektleri) | **1.953** | 1.864 melodisiz (`gurultu` + `tonal`) + 89 `melodik` |
| **Toplam `varliklar`** | **2.749** | `varliklar_fts` + `43.580` etiket + `3.007` ilişki + `133` sûre/âyet köprüsü |

---

## 2. Python API Kullanımı (`core/katalog_service.py`)

### Tek Çağrıda Tam Üretim Reçetesi (`resolve_production_kit`)

```python
from core.katalog_service import resolve_production_kit

kit = resolve_production_kit("Nur Suresi 34. ayet")
recipe = kit["recipe"]

print("Arkaplan:", recipe["bg"]["id"], recipe["bg"]["kalite_sinifi"])
print("Metin:", recipe["text"]["id"], recipe["text"]["alt_tur"])
print("Kamera:", recipe["camera"]["runtime_id"])
print("Geçiş:", recipe["transition"]["runtime_id"])
print("Parçacık:", recipe["particle"]["runtime_id"])
print("Zemin SFX:", recipe["sfx"]["zemin"]["id"], recipe["sfx"]["zemin"]["dosya_yolu"])
print("Geçiş SFX:", recipe["sfx"]["gecis"]["id"])
print("Vurgu SFX:", recipe["sfx"]["vurgu"]["id"])
```

### FTS5 Çoklu Arama (`search_catalog`)

```python
from core.katalog_service import search_catalog

# Yalnızca melodisiz SFX sonuçları (varsayılan)
sfx_res = search_catalog("Hira magarasi sessizlik", tur="sfx", limit=6)

# Sadece Faz 2 el emeği arkaplan dünyaları
bg_res = search_catalog("571 Mekke Kabe", tur="bg", kalite_sinifi="flagship_faz2", limit=5)
```

### Çok Sahneli Aile-Tekrarsız Storyboard Reçetesi (`resolve_storyboard_recipes`)

```python
from core.katalog_service import resolve_storyboard_recipes

scenes = resolve_storyboard_recipes(
    [
        "571 gece Mekke sokakları ve Kâbe şafağı",
        "Kisrâ sarayında bin yıllık ateşin sönüşü",
        "Hira mağarasında İkra emri ve nur",
        "Medine Kubbe-i Hadrâ rahmet esintisi",
    ],
    topic="Kutlu Doğum",
)
# `NO_DUPLICATE_RENDERER_FAMILY` gereği her sahne farklı `renderer_ailesi` döndürür.
```

---

## 3. CLI Kullanımı (`katalog/araclar/sorgula.py`)

| Komut | Açıklama |
|---|---|
| `python katalog/araclar/sorgula.py "Nur Suresi 34. ayet"` | Âyet meâli + arkaplan + tipografi + kamera + geçiş + 3 katmanlı melodisiz SFX paketi basar |
| `python katalog/araclar/sorgula.py "571 Kutlu Dogum" --json` | Otomasyon / JS tüketimi için tam JSON üretim reçetesi üretir |
| `python katalog/araclar/sorgula.py "Kabe" --arama --tur bg --limit 10` | FTS5 BM25 + kural skoruna göre ilk 10 arkaplanı listeler |
| `python katalog/araclar/sorgula.py "Nûr 24:40 deniz" --hizli` | Haricî tefsir sorgusu atlayarak saf yerel DB çözümü döndürür |

---

## 4. Çekirdek Kural Motoru Özeti (`kurallar` Tablosu)

1. `ONLY_HANEFI_FIGURELESS`: Tüm görseller `%100` figürsüz (`hanefi_figursiz = 1`).
2. `NO_MELODIC_DEFAULT`: `allow_melodic=False` iken yalnızca `gurultu` ve `tonal` sesler gelir.
3. `VOICE_0069_IMMUTABLE`: `#0069 (10kalp · deneme_77 · VA1-D2D65CDC)` kilidi her reçetede raporlanır.
4. `MAX_3_SFX_LAYERS`: Zemin (`zemin`) + Geçiş (`gecis`) + Vurgu (`vurgu`), tepe `-0.9 dBFS`.
5. `NO_DUPLICATE_RENDERER_FAMILY`: Aynı `renderer_ailesi` aynı videoda tekrarlanmaz.
6. `NO_SEA_ON_LAND_SCENES`: Metinde su/deniz geçmedikçe `SU` kategorisi ve deniz/fırtına SFX/parçacıkları engellenir.
7. `NO_FLOATING_ICON_ON_CINEMA_WORLD`: `flagship_faz2` arka planlarında veya `center` zone kutsal kartlarda `anim_*` otomatik bastırılır (`anim = None`).
8. `DRAMATIC_PAUSE_BEFORE_SACRED`: Kutsal âyet / zirve sahneleri öncesi `0.40 sn` sessizlik öngörülür.

---

## 5. Güncelleme & Bütünlük Denetimi

Yeni görsel varlık, ses veya sûre eşlemesi eklendiğinde:

```powershell
python katalog/araclar/katalog_olustur.py
python katalog/araclar/dogrula.py
python -m pytest tests -q
npx tsc --noEmit
```
