---
name: sfx-library
description: 1953 sesli, 34 kategorili, telifsiz (CC0, ticari kullanıma uygun, YouTube Content ID riski olmayan) ses efekti kütüphanesi. Video düzenlerken ses efekti, geçiş (whoosh), tıklama, bildirim, vuruş/impact, riser, çınlama, kase, cam tıkı, kalem sürtünmesi, yağmur/rüzgâr/gök gürültüsü, komik/cartoon, korku, oyun, uyarı, geri sayım gibi herhangi bir SFX gerektiğinde, bir sahne veya video türü için hangi sesin uygun olduğu sorulduğunda ya da bir SFX ID'siyle dosya bulunacağında mutlaka kullan; kullanıcı "ses efekti" demese bile. İslami videolar (ayet, dua, zikir, kıssa, kıyamet/cennet temaları, vakitler, tespih, abdest, hat) için özel İS kategorisi ve tema rehberi içerir; sesler ritimsiz ve melodisizdir.
---

# SFX Library

1953 orijinal ses, 34 kategori, 572 aile. Hepsi sıfırdan sentezlenmiştir (CC0-1.0): üçüncü taraf kayıt veya sample yoktur, bu yüzden ticari kullanım ve YouTube yüklemelerinde telif iddiası beklenmez.

Sesi dinleyemezsin. Karar için katalogdaki yazılı alanlara güven: `karakter` (nasıl duyulur), `kullanim` (nerede kullanılır), `video_turleri`, `sahne_ani`, `mood`, `yogunluk_1_5`, `ses_tipi`, `onerilen_seviye`, `kacin`.

## Hızlı iş akışı

0. **Besmele ile açılan/biten video ise** önce `references/besmele-rehberi.md` dosyasına bak (BS kategorisi: açılış, kelime serisi, Allah/Rahman/Rahim vurgusu, geçiş, zemin, nur/ışık, sure kartı, kapanış, kısa video, vakit; hazır zaman çizelgeleriyle).
0. **Besmele açılışını katmanlara ayırıp özelleştirmek (stem) veya stereo/geniş ses istenirse** önce `references/stem-ve-stereo-rehberi.md` dosyasına bak (ST ve GS kategorileri).
0. **Kanal intro/outro/ses logosu, harf harf veya kelime kelime yazı belirme, nur geçişi, 30-60 sn uzun zemin ya da iftar/imsak geri sayımı ise** önce `references/uretim-rehberi.md` dosyasına bak (KN, YZ ve RB geri sayım).
0. **Ahlak/değer, hadis teması, iman ve İslam esasları, ölüm-ahiret sahneleri veya sahâbe anlatımı ise** önce `references/ahlak-iman-ahiret-rehberi.md` dosyasına bak (AH, IM, AR, SH ve HD kategorileri).
0. **Peygamber kıssası veya Cuma/vaaz içeriği ise** önce `references/peygamber-cuma-rehberi.md` dosyasına bak (PK ve CV kategorileri).
0. **Dini olmayan/genel video (abone ol, alt yazı bandı, logo vuruşu, swipe, onay tiki) ise** önce `references/genel-video-rehberi.md` dosyasına bak.
0. **Belirli bir sure, Esmâü'l-Hüsnâ kartı veya hac/umre videosu ise** önce `references/sure-esma-hac-rehberi.md` dosyasına bak (SR, EM ve HU kategorileri).
0. **Ramazan/bayram, hat/kaligrafi animasyonu veya çocuk içeriği ise** önce `references/ramazan-hat-cocuk-rehberi.md` dosyasına bak (RB, HT ve CK kategorileri).
0. **Dua, zikir, ayet sonu, vakit girişi veya peygamber kıssası ise** önce `references/dua-kissa-rehberi.md` dosyasına bak (DZ ve KS kategorileri: dua türüne göre atmosfer, tesbih/ayet sonu/secde işaretleri, beş vakit girişi, deniz yarılması, tufan, mağara, Miraç vb.).
0. **İslami içerik (ayet, dua, zikir, kıssa, hat) ise** önce `references/islami-tema-rehberi.md` dosyasına bak; temaya göre (rahmet, azap, kıyamet, tövbe, dua, vakitler, ibadet sahneleri) hazır ID'ler var. Ses seçimini `IS`, `NU`, `TN`, `DG` kategorilerinden yap.
1. **Hızlı başlangıç:** video türü belliyse `references/hizli-secim.md` dosyasındaki hazır seti kullan.
1. **Video türü belliyse** önce `references/recipes.md` dosyasına bak; sahne sahne hazır ID listesi var (ayet sakin/dramatik, dua, kıssa, kısa video, logo, eğitim, komedi, korku, haber, oyun, geri sayım).
2. **Reçetede yoksa ara:** `python scripts/search_sfx.py "<kelimeler>" [filtreler]`
3. **Sonucu seç:** en yüksek `skor`, sahneye uygun `sure_sn`, uygun `yogunluk`; `kacin` alanını oku.
4. **Karıştır:** tekrar eden anlarda (tuş, tık, kelime belirme) aynı ailenin birkaç varyantını sırayla kullan.
5. **Kullanıcıya hangi ID'leri seçtiğini söyle** ki sonradan değiştirebilsin. Katalogda olmayan ID uydurma.

## Arama filtreleri

| Filtre | Anlamı |
|---|---|
| `--kategori UI` | Kategori kodu veya adı |
| `--aile WHO` | Tek bir aile |
| `--alt acilis` | Alt kategori (AH: degerler; IM: iman-esaslari, islam-sartlari; AR: ahiret-sahneleri; SH: sahabe; HD: hadis-temalari; KN: intro, outro, ses-logosu; UZ: uzun-zeminler; ST: besmele-stemleri; GS: stereo-genis; YZ: harf, kelime; RB: ramazan, bayram, geri-sayim; PK: peygamberler; CV: cuma; SR: kisa-sureler, uzun-sureler, diger-sureler, cuz-29-30, orta-sureler; EM: isim-gruplari; HU: atmosfer;  HT: yazim, suslemeler; CK: geri-bildirim, gorsel-gecis; DZ: dua-atmosferi, isaretler, vakit-girisi; KS: dogal-olaylar, mekan-yolculuk, mucize-yukselis, siyer-olaylari; BS: acilis, kelime, vurgu, gecis, zemin, nur-isik, sure-karti, kapanis, kisa, vakit; IS: acilis-kapanis, vurgu-kartlar, isik-gokyuzu, vakitler, zeminler, ibadet-sahneleri, hat-zaman, ahiret-uyari) |
| `--video ayet` | Video türü içinde geçen kelime (ayet, dua, komedi, korku, oyun, eğitim, tanıtım, haber...) |
| `--sahne geçiş` | Sahne anı (açılış, geçiş, vurgu, kelime/harf belirme, başlık girişi, final, arka plan, uyarı, doğru, hata) |
| `--mood sakin` | Duygu/atmosfer |
| `--ses-tipi gurultu,tonal` | `gurultu` = perdesiz gürültü, `tonal` = perdeli ama melodisiz, `melodik` = nota dizisi |
| `--max-sure 2` / `--min-sure 1` | Saniye sınırı |
| `--max-yogunluk 2` | 1 çok hafif, 5 çok sert |
| `--dongu` | Yalnızca döngülenebilir (zemin) sesler |
| `--id SFX-NU-BWL-03` | Tek sesin tüm kaydı |
| `--kategoriler` | Kategori özeti |

Örnek: `python scripts/search_sfx.py "kelime belirme" --video ayet --ses-tipi gurultu,tonal`

## Kategoriler

`references/kategoriler.md` tüm kategori ve aile kodlarını ve ne zaman bakılacağını listeler. Ayrıntılı liste: `references/kategori/<KOD>.md` (alt kategorisi olan BS, IS, DZ, KS, RB, HT, CK, SR, EM, HU, PK, CV, AH, IM, AR, SH, HD, KN, YZ, UZ, ST ve GS için `references/kategori/<KOD>/<alt>.md` ve `_index.md`) (aile açıklaması + varyant satırları). Kategoriler: **ST Stem setleri (48 ses)**, **GS Geniş stereo sesler (8 ses)**, **UZ Uzun zeminler (16 ses)**, **KN Kanal imzası (60 ses)**, **YZ Yazı belirme (30 ses)**, **HD Hadis temaları (32 ses)**, **AH Ahlak ve değerler (66 ses)**, **IM İman ve İslam esasları (33 ses)**, **AR Ölüm ve ahiret sahneleri (27 ses)**, **SH Sahâbe ve halifeler (44 ses)**, **PK Peygamber kıssaları (48 ses)**, **CV Cuma ve vaaz (12 ses)**, **SR Sure setleri (224 ses, 6 alt kategori)**, **EM Esmâü'l-Hüsnâ (60 ses)**, **HU Hac ve umre (15 ses)**, **RB Ramazan ve bayram (24 ses)**, **HT Hat ve kaligrafi (23 ses)**, **CK Çocuk dostu (24 ses)**, **DZ Dua ve zikir (50 ses)**, **KS Kıssa ve sahne (42 ses)**, **BS Besmele (155 ses, 10 alt kategori)**, **IS İslami içerik atmosferi (182 ses, 8 alt kategori)**, UI arayüz, TR geçiş, VU vuruş, CT çizgi film, SF bilim kurgu/dijital, TN tonal/çınlama, NU nur/huzur, DG doğa/hava, KG gerilim/korku, GN gündelik, OY oyun/8-bit, UY uyarı/alarm.

Büyük dosyalar: `references/catalog.json` ve `catalog.csv` çok büyüktür (yaklaşık 2.1 MB); bağlama komple yükleme, `search_sfx.py` veya kategori dosyalarını kullan.

## ID formatı

`SFX-<KATEGORİ>-<AİLE>-<NN>`, örn. `SFX-TN-BWL-03` (tonal kategori, kase ailesi, 3. varyant). ID kalıcıdır; mevcut ailelere yalnızca sona varyant eklenir.

## Ses tipi ve içerik hassasiyeti

Bazı içerik üreticileri (ör. dini içerik) melodik/enstrümantal sesten kaçınır. `ses_tipi` bunun için var: `gurultu` ve `tonal` melodisizdir; `melodik` nota dizisi içerir (başarı arpeji, bildirim, 8-bit melodiler). Kullanıcı melodisiz istiyorsa `--ses-tipi gurultu,tonal` kullan. NU (Nur ve huzur) kategorisi ritimsiz ve melodisizdir.

## Ses kalitesi, dosya formatı ve mix

**Kalite:** Sesler 44.1 kHz mono sentezlenir (GS kategorisi stereodur). Döngü seslerinde kenar fade'i uygulanmaz; dikişsizlik çapraz geçişle sağlanır. Testere ve kare dalgalar kenar yumuşatmalıdır (PolyBLEP, aliasing yok). 16-bit kaydın sessiz kuyruklarında niceleme bozulmasını önlemek için TPDF dither uygulanır. Sesler tutarlı yüksekliğe getirilmiştir: hedef RMS -20 dBFS, tepe en fazla -1.5 dBFS (kodlama aşımına pay). Çok sivri sesler (tık, vuruş) tepe sınırında kaldığı için RMS değerleri daha düşük çıkar.

**Biçim:** Dosyalar `assets/sounds/<ID>.<uzantı>`, hepsi 44.1 kHz mono. Döngüler (`dongu: true`) ve 1.2 sn altı sesler FLAC (kayıpsız, dikişsiz ve tam başlangıç için); uzun döngüsüzler MP3 VBR yüksek kalite (LAME V2). Her kayıtta `dosya` (tam yol), `ornek_hizi_hz`, `kanal_sayisi` ve `peak_db`/`rms_db` bulunur. Tek biçim gerekirse `ffmpeg -i X.mp3 X.wav` veya `python scripts/build_library.py --format wav|flac|mp3` (wav için ffmpeg gerekmez; `--mp3q 0-9` MP3 kalitesini, 0 en iyi, ayarlar).

**Miksaj:**
- `onerilen_seviye`, sesin miksteki TEPE seviyesi hedefidir (dBFS). Fader ayarı için hazır `onerilen_fader_db` alanını kullan (hedef aralığın ortası eksi dosyanın `peak_db` değeri); arama çıktısında `fader_db` olarak gelir. Konuşma varsa 4-6 dB daha kısık tut.
- `dongu: true` sesler (yağmur, rüzgâr, pad, drone vb.) dikişsiz döngülenir; zemin olarak önerilen fader ile çal.
- Sahne reçetelerinde bir anda en fazla 3 efekt katmanı kullan.

## Animasyon hattıyla kullanım

Olay günlüğünden (render_video.py biçimi) hazır ses şeridi üretmek için: `python scripts/mix_from_log.py --log video_olaylar.json --total 17.1 --out ./cikti`. `--audio-script` olarak da verilebilir; ayrıntı ve olay eşlemesi `references/animasyon-entegrasyonu.md`.

## Kütüphaneyi genişletme

1. `scripts/synth.py` içine yeni üretici fonksiyon (`g_...`) ekle.
2. `scripts/library.py` içinde `fam(...)` ile yeni aile tanımla: karakter, kullanım, video türleri, sahne anı, mood, yoğunluk, ses tipi, seviye, kaçın, etiketler. Mevcut ailelerin varyantlarını yalnızca sona ekle.
3. `python scripts/build_library.py` çalıştır (tam üretim birkaç dakika sürer; yarıda kalırsa `SFX_CACHE=/tmp/sfx_rows` ortam değişkeniyle aynı komutu tekrar çalıştır, kaldığı yerden devam eder) (ffmpeg gerekir; yoksa `--format wav`). Alt kategorili aileler için `fam(..., alt="...")` kullan, ardından `python scripts/validate_catalog.py`.
4. Yeni ailenin kullanımını gerekiyorsa `references/recipes.md` içine ekle.

Dışarıdan ses eklenecekse yalnızca CC0 veya kendi kaydın olmalı; `lisans` alanına yaz.

## Diğer dosyalar

- `references/animasyon-entegrasyonu.md`: render_video.py olay günlüğünden ses şeridi üreten `scripts/mix_from_log.py` ve olay eşlemesi.
- `references/stem-ve-stereo-rehberi.md`: Besmele açılışı stemleri (katmanlar), stereo geniş sesler ve 24-bit ana kayıt seçeneği.
- `references/uretim-rehberi.md`: Kanal imzası, harf/kelime belirme, nur geçişleri, uzun zeminler (30-60 sn) ve iftar-imsak geri sayımı.
- `references/ahlak-iman-ahiret-rehberi.md`: Ahlak, hadis temaları, iman esasları, ahiret sahneleri ve sahâbe atmosferleri.
- `references/hizli-secim.md`: Video türüne göre hazır başlangıç setleri (önce buraya bak).
- `references/peygamber-cuma-rehberi.md`: Peygamber kıssaları ve Cuma/vaaz.
- `references/genel-video-rehberi.md`: Abone ol, alt yazı, logo, swipe gibi genel video sesleri.
- `references/sure-esma-hac-rehberi.md`: Sure setleri, Esmâü'l-Hüsnâ ve hac/umre.
- `references/ramazan-hat-cocuk-rehberi.md`: Ramazan/bayram, hat/kaligrafi ve çocuk dostu içerik.
- `references/dua-kissa-rehberi.md`: Dua, zikir, vakit girişi ve kıssa sahneleri.
- `references/besmele-rehberi.md`: Besmele (BS) kategorisi ve zaman çizelgeleri.
- `references/islami-tema-rehberi.md`: İslami temalara göre ses seçimi.
- `references/eski-ses-esleme.md`: animasyon-skills içindeki eski sesler ile yeni ID eşlemesi.
- `scripts/validate_catalog.py`: katalog tutarlılık denetimi.
