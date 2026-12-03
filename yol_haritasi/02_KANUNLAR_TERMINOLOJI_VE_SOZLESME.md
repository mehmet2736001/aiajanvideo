# NEXUS Kanunları — Canlı Stüdyo Kuralları ve Terminoloji Sözleşmesi

> **Anayasa → Kanunlar → Yönetmelikler (Seviye 2: Kanunlar):**
> Bu dosya `brain/studio_rules.json` üzerinden otomatik üretilir.
> Yapay zekâ ajanları (`director_brain.py`), video üretim hattı (`orchestrator.py`), meâl servisi (`quran_verse_service.py`) ve Web Stüdyosu tüm kuralları buradaki tek kaynaktan anlık okur.
> Son güncelleme: `2026-12-03 16:59:40`

## 1. Yasaklı Kelimeler & Anlık Terim İkameleri

- *(Henüz aktif kelime ikamesi eklenmedi. Örnek: `python katalog/araclar/kurallar.py ikame-ekle "tanrı" "ilâh"` veya Web Stüdyosu -> Ayarlar -> Kurallar sekmesinden anında eklenebilir.)*

## 2. Genel Stüdyo & Editoryal Kuralları

- **[Dil & İtikat] Ehl-i Sünnet & Doğru Türkçe** (`tr_kurani_saygi`): Kur'ân âyetleri hadis gibi 'Efendimiz buyurdu ki' kalıbıyla sunulmaz; ters itikat tamlamaları ve robotik geçiş kalıpları kullanılmaz.
- **[Görsel & Tipografi] 9:16 Dikey Güvenli Alan & Kontrast** (`reels_safe_zone`): Tüm sahneler 1080x1920 30 FPS dikey formatta ve alt altyazılar bottom>=300px güvenli alanında üretilir.
- **[ses_tasarimi] Seyrek & Yerinde Sinematik SFX (Aralıksız Çalmaz)** (`sfx_sparse_breathing`): Arka plan SFX sesleri video boyunca aralıksız çalmaz; anlatıcı sesi temiz ve önde kalır. Atmosfer zemini yalnızca açılış, doruk/kapanış gibi seçili anlarda yumuşak nefesle girip sessizliğe çekilir; geçiş (<=1.3 sn) ve vurgu (<=1.7 sn) sesleri yalnızca gerçek perde/âyet dönüm noktalarında seyrek ve ölçülü çalar.

## 3. Değişmez Çekirdek Kilitler

- **`ONLY_HANEFI_FIGURELESS` — Hanefî %100 Figürsüzlük Kilidi:** Tüm sahneler saf Remotion 2D Canvas + SVG ile çizilir; insan, yüz, el, canlı silüet veya yapay zeka video halüsinasyonu yasaktır.
- **`NO_MELODIC_DEFAULT` — Melodisiz & Enstrümansız SFX Kilidi:** Varsayılan olarak 1.864 adet ritimsiz/melodisiz CC0 ses (`gurultu`, `tonal`) kullanılır; maksimum 3 katman ve konuşmada -8 dB ducking uygulanır.
- **`VOICE_0069_IMMUTABLE` — Kilitli Anlatıcı Sesi (#0069 10kalp):** #0069 (10kalp · deneme_77 · VA1-D2D65CDC) orijinal WAV kaydı bayt düzeyinde korunur.
- **`ZAKIRUN_FONT_AND_ROSETTE` — Zakirun-Regular & Âyet Sonu Gülü Standardı:** Tüm Arapça Kur'ân metinleri Zakirun-Regular.ttf fontu ve AyetEndRosette âyet sonu gülü ile gösterilir.
- **`TURSO_PRIMARY_MEAL` — Diyanet Vakfı Birincil Meâl Referansı:** Turso `translations` / yerel `kuran_master_fihrist_v2.db` üzerinden öncelikli referans `diyanet_vakfi` (`tr-vakfi`), yedek `kuran_yolu` seçilir.
- **`CLEAN_PUBLIC_AND_CACHE_ISOLATION` — Saf Ana Uygulama & cache/ İzolasyonu:** Tüm render çıktıları (mp4, wav, kelimeler.json, pano.jpg, props.json), yüklemeler ve test kalıntıları yalnızca cache/ içinde tutulur; public/ klasöründe yalnızca fonts/, sfx/ ve assets/ kalır.

## 4. Anlık Güncelleme Komutları

```powershell
# Kelime yasağı / ikame ekle (anında diske, AI istemine ve video üretimine işler):
python katalog/araclar/kurallar.py ikame-ekle "tanrı" "ilâh"

# Genel üretim/üslup kuralı ekle:
python katalog/araclar/kurallar.py kural-ekle "Sahne başlıklarında soru işareti kullan." --baslik "Başlık Vurgusu"

# Aktif kuralları listele:
python katalog/araclar/kurallar.py listele
```
