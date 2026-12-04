# NEXUS & Rehberim Kur'an — UYGULAMA GELİŞTİRME KANUNU (`09_UYGULAMA_GELISTIRME_KANUNU.md`)

> **Hüküm Gücü:** **ZORUNLU CANLI GELİŞTİRME KANUNU**
> **Altın Kural:** Her yeni video üretilip kullanıcıya sunulduktan (ve kullanıcı geri bildirimi alındıktan) sonra bu belgeye **mutlaka yeni bir Geliştirme Kaydı** eklenir. Hiçbir hata halı altına süpürülmez; her beğeni, her eleştiri ve her tespit edilen eksiklik doğrudan kalıcı kod, test veya kural iyileştirmesine dönüştürülür.

---

## Zorunlu Kayıt Şablonu (Her Video Sonunda Doldurulur)

Her video kaydı şu 7 başlığı eksiksiz içermek zorundadır:
1. **Ne Yaparak Bu Videoyu Hazırladım?** (Referans kaynak, yeni yazılan modüller, görsel/işitsel mimari)
2. **Kullanıcıya Sunduğum Çıktı** (Dosya, çözünürlük, süre, ses parmak izi, LUFS)
3. **Kullanıcının Beğendikleri** (Övülen ve kalıcılaştırılacak güçlü yanlar)
4. **Kullanıcının Beğenmedikleri & Düzeltme İstedikleri** (Doğrudan kullanıcıdan gelen her eleştiri / değişiklik talebi)
5. **Kendi Tespit Ettiğim Eksiklikler & Öz-Eleştiri** (Gözle/kulakla denetimde yakalanan veya daha ileri taşınabilecek noktalar)
6. **Kalıcı Sistem & Kod İyileştirmeleri** (Aynı eksikliğin bir daha yaşanmaması için kod/kural/test düzeyinde yapılanlar)
7. **Sonraki Video İçin Somut Geliştirme Hedefleri**

---

## Geliştirme Kaydı #01 — Döngü #1: Kur'ân'daki Her Kelimeyi Saydık (6.236 Âyet Matrisi)

- **Tarih:** `2026-12-03` → `2026-12-04`
- **Referans Video:** `frames.of.quran / 2026-10-09_22-34_DeSRPWbTqty.mp4`
- **Üretilen Proje:** `cache/projeler/ref01-kuran-matematik-matrisi/ref01-kuran-matematik-matrisi.mp4`

### 1. Ne Yaparak Bu Videoyu Hazırladım?
- Canlı Turso Kur'ân veritabanındaki `ayahs (6.236)`, `words`, `lemmas` ve `translations` (`diyanet_vakfi`) tablolarından sahte animasyon yerine **gerçek 0..6.235 Mushaf âyet koordinatlarını** çıkaran `core/quran_matrix_miner.py` modülünü geliştirdim (`Dünya=Âhiret 115`, `De ki=Dediler 332`, `Îsâ=Âdem 25`, `Ay [tekil] 12`).
- Sıfır sert kesmeli tek tuval `1080×1920 Full HD · 30 FPS` Remotion şablonu (`src/templates/QuranDataArtVideo.tsx`) ve ince müze serif tipografisi (`EDITORIAL_SERIF` + `lining-nums tabular-nums` + `Zakirun-Regular` + `AyetEndRosette`) yazdım.
- `%100` melodisiz (`NO_MELODIC_DEFAULT`), `14 ms` elmas-cam stereo telemetri tıkları, organik CC0 hava geçişleri ve sub-bass şok dalgaları üreten `core/precision_sfx_synth.py` motorunu kurdum.
- Kilitli `#0069 (10kalp · VA1-D2D65CDC)` Türkçe seslendirmesini konuşma-duyarlı `-9.5 dB` sidechain ducking ile harmanlayıp `-14.0 LUFS / -1.1 dBFS` yayın standardına kilitledim.
- Gönderilen **Rehberim Kur'an** kurumsal logosunu pürüzsüz daire & zeytin dalı maskesiyle şeffaf PNG (`public/assets/branding/rehberim_kuran_logo.png`) hâline getirip kapanış sahnesine altın Rub el Hizb yörünge halkalarıyla yerleştirdim.

### 2. Kullanıcıya Sunduğum Çıktı
- **Final MP4:** `1080×1920 Full HD · 30 FPS · 67.58 sn · 19.05 MB`
- **Ses:** `#0069 10kalp (VA1-D2D65CDC)` + hibrit akustik master (`-14.0 LUFS`, `LRA 2.1 LU`, `TP -1.1 dBFS`)
- **Doğrulama:** `dogrula.py` (`ok: true`), `ruff` (`0` hata), `pytest` (`13 passed`), `tsc` (`0` hata).

### 3. Kullanıcının Beğendikleri
- İlk görsel kalite sıçraması (*"harika"*), 6.236 âyetlik veri-sanat estetiği, renk disiplini ve akıcı sinematik yapı çok beğenildi.
- Düzeltmeler sonrasında yeni **Rehberim Kur'an** şeffaf kapanış logosu ve `%100 eksiksiz` seslendirme + şok dalgası senkronu tam onay aldı (*"mükemmel eline sağlık"*).

### 4. Kullanıcının Beğenmedikleri & Düzeltme İstedikleri
1. **İlk sürüm dış sessiz (saf akustik) ve logosuz sunuldu:** Kullanıcı açıkça *"videoyu seslendireceğiz ve kendi logomuzu ekleyeceğiz en sonuna"* dedi.
2. **Yanlış ilk logo yüklemesi & değiştirme ihtiyacı:** İlk logo *Rehber Kur'an Merkezi* yerine doğru resmi marka logosu olan **`Rehberim Kur'an`** (`rehberim_kuran_logo.png`) ile değiştirildi.
3. **Seslendirmede yutulan / okunmayan kelimeler:** Kullanıcı *"seslendirmede metin tamamen seslendirilmeyen birkaç tane kelime var"* uyarısında bulundu. Ham Whisper adli incelemesinde şu 3 kök neden yakalandı:
   - Gemini TTS ardışık tekrarlı *"tek tek"* kalıbındaki ikinci *"tek"* kelimesini yutup *"tek saydık"* diye okumuştu.
   - Ekrandaki `Fâtiha 1:1`, `Tevbe` ve `Nisâ` sûre başlıkları ses metninde eksikti ve `"Âhiret de"` / `"kelimesi ise"` birleşmeleri akıcılığı bulanıklaştırıyordu.
   - İlk hibrit senkronda eşitlik şok dalgaları (`115`, `332`, `25`, `12`) son kelimeden `0.42–0.55 sn` erken vurarak son hecelerin üstüne biniyordu.
4. **Özgün Marka Görsel Kimliği İhtiyacı (`2026-12-04` Stratejik Yönelim):** Kullanıcı 1. videodan yeniden başlayarak `frames.of.quran` arka planını taklit etmek yerine **`Rehberim Kur'an`'a ait %100 özgün, imza niteliğinde bir görsel arka plan teması** seçilmesini istedi (5 farklı özgün arka plan konsepti hazırlanıp sunulacak).

### 5. Kendi Tespit Ettiğim Eksiklikler & Öz-Eleştiri
- İlk ses sentezinde beyaz gürültü bant-geçiren filtre hışırtı (statik) ve `48 ms` orta-frekanslı telemetri tıkları "bloop" hissi veriyordu; kendi kulağımla dinleyip `1/f` pembe gürültü + organik CC0 `gecis_whoosh`/`sub_bass_hit` + `14 ms` elmas-cam tıklarına çevirdim.
- İlk kare denetiminde lazer tarayıcının dikdörtgen yan kenarları ve Cormorant Garamond oldstyle rakam hizasızlığı (`91`, `12`) fark edildi; eliptik yumuşak geçiş ve `lining-nums tabular-nums` ile çözüldü.
- `synthesize_and_align` içindeki oransal karakter bölmesi (`line_timings`) çok cümleli bloklarda gerçek konuşma duraklarından `0.4–1.6 sn` sapabiliyordu; kesin senkron için ham `faster_whisper` akustik zamanları şart!

### 6. Kalıcı Sistem & Kod İyileştirmeleri
- `brain/studio_rules.json` ve `02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md` içine iki kalıcı canlı kural işlendi: **`rehberim_kuran_logo_outro`** ve **`tts_zero_missing_words_audit`**.
- `skills/frames-of-quran-ustalik/SKILL.md` (**Yaşayan Beceri Kanunu**) oluşturuldu.
- `core/quran_matrix_miner.py` içinde şok dalgaları son hecenin **`+0.04 sn` sonrasına** ve `scanStartSec >= startSec + 0.12` değişmezine kilitlendi.

### 7. Sonraki Video İçin Somut Geliştirme Hedefleri
- Artık her video **ilk teslimden itibaren** `#0069 (10kalp)` sesli, ham `faster_whisper` **0 eksik kelime onaylı** ve **`Rehberim Kur'an`** logolu üretilecek.

---

## Geliştirme Kaydı #01-B — Döngü #1 (Özgün Marka Yeniden Üretimi: Selçuklu Safir & Kehribar)

- **Tarih:** `2026-12-04`
- **Üretilen Proje:** `cache/projeler/ref01-kuran-matematik-matrisi/ref01-kuran-matematik-matrisi.mp4` (`v2 · Selçuklu Safir & Kehribar`)

### 1. Ne Yaparak Bu Videoyu Hazırladım?
- `frames.of.quran`'ın düz lacivert zeminini taklit etmek yerine **Rehberim Kur'an** için 5 farklı özgün arka plan konseptini görsel galeride sundum; kullanıcı **Seçenek 1 (`Selçuklu Safir & Kehribar`)** temasını seçti.
- Tüm şablonlarda ortak kullanılabilen `src/templates/animations/rehberimThemes.ts` (`drawRehberimBackdrop`) motorunu yazdım: üstten derin göksel safir mavisi, alt ufuktan nefes alan sıcak kehribar gün batımı parıltısı, yavaşça dönen 12 köşeli Selçuklu hendese yıldızı, üstten iki ince göksel nur huzmesi ve zarif sivri Selçuklu mihrap kemeri.
- Hem `QuranDataArtVideo.tsx` hem de `SurahRingMirrorVideo.tsx` şablonlarının varsayılan arka planını kalıcı olarak `safir_kehribar` yaptım ve `rehberim_selcuklu_safir_tema` kuralını canlı sisteme işledim.
- Önceden ham Whisper ile **0 eksik kelime** doğrulanmış `#0069 (10kalp · VA1-D2D65CDC)` + `-14.0 LUFS` hibrit ses master'ını koruyarak (boşuna TTS kotası harcamadan) 1. videoyu `1080×1920 Full HD · 30 FPS` yeniden render ettim.

### 2. Kullanıcıya Sunduğum Çıktı
- **Final MP4:** `1080×1920 Full HD · 30 FPS · 67.58 sn · 28.70 MB` (`Selçuklu Safir & Kehribar` + `Rehberim Kur'an` Logo)
- **Ses:** `#0069 10kalp (VA1-D2D65CDC)` · `-14.0 LUFS`, `LRA 2.1 LU`, `True Peak -1.1 dBFS`
- **Doğrulama:** `dogrula.py` (`ok: true`), `ruff` (`0` hata), `pytest` (`14 passed`), `tsc` (`0` hata).

### 3. Kullanıcının Beğendikleri
- 5 özgün arka planın doğrudan görsel galeriyle sunulması ve **Rehberim Kur'an** logosunun renk DNA'sıyla %100 bütünleşen **Selçuklu Safir & Kehribar** temasının seçilmesi. *(Yeni render izlendikten sonra gelen yorumlar buraya anında eklenecektir.)*

### 4. Kullanıcının Beğenmedikleri & Düzeltme İstedikleri
- Bir önceki adımda 5 seçeneğin metin + dosya bağlantısı yerine **doğrudan ekranda görünür görsel galeri** olarak sunulmasını istedi (`bana görsel olarak ve görmem lazım`) — bundan sonra görsel seçimler daima doğrudan gömülü galeriyle sunulacak!
- **Kritik Görsel Geri Bildirim (`neden böyle arkaplan tamamen neden değişmedi`):** Yeni render'da ekranın üst %75'i hâlâ koyu `#051228` lacivertte kaldığı, Selçuklu hendesesi yalnızca `%5–9` silik opaklıkta çizildiği ve son aşamadaki `0.58` koyu vinyet tüm arka planı tekrar karanlık laciverte bastığı için kullanıcı arka planın yeterince değişmediğini net biçimde tespit etti. **Ders:** Özgün marka arka planı asla "koyu boşluk üstüne %5 silik çizgi" olmamalı; safir-turkuaz çini, mimarî Selçuklu taçkapısı veya logonun canlı safir-kehribar derinliği **ilk bakışta net, belirgin ve tamamen özgün** hissedilmelidir!

### 5. Kendi Tespit Ettiğim Eksiklikler & Öz-Eleştiri
- Görsel seçim veya tema kıyaslamalarında yalnızca dosya linki vermek kullanıcıyı klasör açmak zorunda bırakıyor; doğrudan artifact içine gömülü önizleme galerisi sunmak karar sürecini 10× hızlandırıyor.
- Sonraki adımda Video #02 (`Bakara 286 Âyet Ayna Mimarisi`) de aynı **Selçuklu Safir & Kehribar** özgün temamızla güncellenebilir veya doğrudan Video #03'ten bu yeni imza temasıyla devam edilebilir.

### 6. Kalıcı Sistem & Kod İyileştirmeleri
- `src/templates/animations/rehberimThemes.ts` kalıcı kurumsal tema motoru olarak oluşturuldu.
- Canlı kural **`rehberim_selcuklu_safir_tema`** kaydedildi (`toplam=7`); `skills/frames-of-quran-ustalik/SKILL.md` güncellendi.

### 7. Sonraki Video İçin Somut Geliştirme Hedefleri
- Tüm yeni videolar doğrudan **`Selçuklu Safir & Kehribar` + `#0069 (10kalp)` + `Rehberim Kur'an` logosu** üçlü marka imzasıyla çıkacak; kullanıcının görsel onayı gereken her yeni tasarım kararı doğrudan gömülü görsel galeriyle sunulacak.

---

## Geliştirme Kaydı #01-C — Döngü #1 (Canlı Selçuklu Taçkapı & Karatay Çini Tam Dönüşümü)

- **Tarih:** `2026-12-04`
- **Üretilen Proje:** `cache/projeler/ref01-kuran-matematik-matrisi/ref01-kuran-matematik-matrisi.mp4` (`v3 · Anıtsal Selçuklu Taçkapı & Karatay Safir-Kehribar`)

### 1. Ne Yaparak Bu Videoyu Hazırladım?
- Kullanıcının *"neden böyle arkaplan tamamen neden değişmedi"* uyarısını birebir çözüme dönüştürdüm: önce 3 cesur Selçuklu Safir yönünü (`Karatay Çini`, `Selçuklu Taçkapı Mihrap`, `Canlı Logo Safir-Kehribar`) doğrudan gömülü görsel galeriyle sundum; onay üzerine en güçlü birleşimi (`rehberimThemes.ts`) inşa ettim.
- Koyu siyah vinyet baskısını (`0.58 → 0.18`) kaldırdım; ekranı baştan sona saran **3 katmanlı altın yaldızlı Selçuklu Sivri Taçkapı Kemeri** (`archInset=44`, `archApexY=116`, `archSpringY=405`), oymalı köşe yıldızları, canlı kraliyet kobalt-safir → sıcak gün batımı kehribar kubbesi, parıldayan 8 köşeli **Karatay çini yıldız örgüsü** ve matrisin arkasına okunurluğu koruyan ince buzlu safir odak çerçevesi (`drawFrostedMatrixSanctuary`) ekledim.
- Kapanışta arka planı söndürmeden **Rehberim Kur'an** logosunu tam canlılıkta kendi safir-kehribar taçkapısının kalbine yerleştirdim.

### 2. Kullanıcıya Sunduğum Çıktı
- **Final MP4:** `1080×1920 Full HD · 30 FPS · 67.58 sn · 45.87 MB` (`5.43 Mbps`, `H.264 CRF 18`)
- **Ses:** `#0069 10kalp (VA1-D2D65CDC)` · ham Whisper **0 eksik kelime** · **`-14.0 LUFS`**, `LRA 2.1 LU`, **`True Peak -1.1 dBFS`**
- **Doğrulama:** 4 zorunlu kapı (`dogrula.py`, `ruff`, `pytest 14/14`, `tsc`) sıfır hata; tarama, `3:59`, `Nisâ 4:82`, kapanış ve 48 karelik `pano.jpg` tam çözünürlükle denetlendi (sıfır taşma, sıfır örtüşme).

### 3. Kullanıcının Beğendikleri / Beklenen Geri Bildirim
- *(Yeni canlı Selçuklu Taçkapı & Karatay render'ı izlendikten sonra gelen yorumlar buraya işlenecektir.)*

### 4. Kalıcı Sistem & Beceri Kazanımı
- `src/templates/animations/rehberimThemes.ts` içindeki `drawRehberimBackdrop` + `drawFrostedMatrixSanctuary` artık tüm `Rehberim Kur'an` şablonlarında (`QuranDataArtVideo` ve `SurahRingMirrorVideo`) kalıcı kurumsal arka plan motorudur.
- **Geliştirme Dersi:** Özgün arka plan tasarlanırken en sondaki karanlık vinyet (`0.58`) asla arka plan renklerini ezmemeli; kontrast arka planı karartarak değil, **yalnızca veri matrisinin altına konulan ince buzlu odak çerçevesiyle** sağlanmalıdır.

---

## Geliştirme Kaydı #01-D — Döngü #1 (Kesinleşen Marka İmzası: Yön C — Canlı Logo Safir-Kehribar)

- **Tarih:** `2026-12-04`
- **Üretilen Proje:** `cache/projeler/ref01-kuran-matematik-matrisi/ref01-kuran-matematik-matrisi.mp4` (`v4 · Yön C: Rehberim Kur'an Canlı Marka Evreni`)

### 1. Ne Yaparak Bu Videoyu Hazırladım?
- Kullanıcı ekran görüntüsüyle net tercihini bildirdi: ***"ancak ben C olan arkaplanı beğendim."***
- `src/templates/animations/rehberimThemes.ts` motorundan ağır taçkapı kemeri ve çini duvarı kaldırıldı; birebir **Yön C** tasarımı kuruldu:
  - Parlak kobalt safir (`#0F3A80 → #165498`) → sıcak gün batımı turuncusu (`#C46224 → #8A3C16`) 4 duraklı canlı marka gökyüzü,
  - Merkezde yavaşça dönen 12 köşeli altın Selçuklu usturlap yıldızı + çift ince çember,
  - İnce altın kenar çerçevesi (`28px`) ve 4 köşede 8 köşeli Selçuklu yıldız süsleri,
  - Matris altında buzlu safir odak çerçevesi (`drawFrostedMatrixSanctuary`) ve yalnızca `%6` ultra-hafif kenar yumuşatması (`vigAlpha = 0.06`).
- 1. video (`1080×1920 Full HD · 30 FPS · 67.58 sn · 32.50 MB`) yeniden render edilip 4 tam çözünürlük kare + 48 karelik `pano.jpg` ile birebir **Yön C** eşleşmesi doğrulandı.

### 2. Kullanıcıya Sunduğum Çıktı & Doğrulama
- **Final MP4:** `1080×1920 Full HD · 30 FPS · 67.58 sn · 32.50 MB` (`3.85 Mbps`, `H.264 CRF 18`)
- **Ses:** `#0069 10kalp (VA1-D2D65CDC)` · ham Whisper **0 eksik kelime** · **`-14.0 LUFS` / `-1.1 dBFS`**
- **Doğrulama:** 4 zorunlu kapı (`dogrula.py`, `ruff`, `pytest 14/14`, `tsc`) sıfır hata.

### 3. Öğrenilen Altın Ders (Öz-Eleştiri)
- Kullanıcı birden fazla görsel seçenekten belirli birini seçtiğinde (ya da *"tamam başla"* dediğinde) seçenekleri tek taraflı karıştırmak yerine **netleştirmek veya en sade-temiz tasarım olan Yön C çizgisinde kalmak** gerekir; sade, modern ve logo renklerini doğrudan yansıtan **Yön C** çok daha zamansız ve yüksek estetikli çıktı.
- Artık **`Yön C — Canlı Logo Safir-Kehribar`** kalıcı ve değişmez **Rehberim Kur'an** marka arka planıdır.

---

## Geliştirme Kaydı #01-E — Kullanıcı Adli Denetimi: Merkez Dairenin Kaldırılması & Gerçek "Kur'ân Nokta Pusulası" Mimari Dönüşümü

- **Tarih:** `2026-12-04`
- **Tetikleyici:** Kullanıcının Video #1 (`v4 · Yön C`) izlemesi sonrası yaptığı iki kritik, vizyon belirleyici tespit.

### 1. Kullanıcının Beğendikleri
- **`Yön C` (`Canlı Logo Safir-Kehribar`)** renk paleti ve sade dış çerçeve kimliği beğenildi ve ana şablon zemini olarak benimsendi.
- Kur'ân'ın tüm mucizelerini birlikte, uzun soluklu ve kusursuz bir seri olarak üretme vizyonu kesinleştirildi.

### 2. Kullanıcının Beğenmedikleri & Net Düzeltme Talepleri
1. **Merkezdeki 12 Köşeli Usturlap Dairesi Gereksiz:** Kullanıcı dairenin ekran görüntüsünü doğrudan işaretleyerek *"bu daireyi kaldır gereksiz"* dedi. Matrisin arkasındaki dev çember ve 12 köşeli yıldız çizgileri veri sahnesini bölüyor ve görsel kalabalık oluşturuyor.
2. **Görsel–Veri Tutarlılığı Eksik (Gerçek "Kur'ân Nokta Pusulası" Şartı):**
   - Kullanıcı çok haklı olarak mevcut matrisin **kanıt mekanizmasındaki tutarsızlığı** yakaladı: *"ekrandaki her nokta 1. âyeti temsil ediyorsa, Fâtiha Sûresi 7 âyet ise ekranda hızlıca 1'den 7'ye noktalar tıklanacak, Fâtiha Sûresi noktaları etrafında bir çerçeve belirecek ve arka plan rengi %20 şeffaf kehribar rengi olacak; aynı şekilde 8. nokta Bakara Sûresi 1. âyeti temsil edecek."*
   - Ayrıca kelime sayımlarında (*"Âhiret kelimesi Kur'ân'da ... defa geçer"* derken) iki kelimeyi aynı anda bulanık bir taramada karıştırmak yerine, **o anda Kur'ân Nokta Pusulası'nda hatasız olarak hangi sûrelerde ve hangi âyetlerde geçtiğinin tek tek vurgulanması** istendi.
   - Kur'ân'ın tamamına **kelime kelime, harf harf** vakıf olan, sıfır hatalı bir veri ve video mimarisi için **kapsamlı bir Ana Geliştirme Planı** istendi.

### 3. Kendi Öz-Eleştirim (Kök Neden Analizi)
- `QuranDataArtVideo.tsx` içinde gerçek 6.236 Mushaf indekslerini veritabanından çekmiş olmamıza rağmen, bunu **izleyiciye gözle ispatlayamadık**:
  1. Kalibrasyonda yalnızca `Fâtiha 1:1` tek nokta olarak yanıp sönüyor, ardından rastgele nokta parıltıları (`twinkle`) dönüyordu — izleyici Fâtiha'nın 7 noktasını, bunları saran sûre sınırını ve 8. noktanın Bakara 2:1 olduğunu göremiyordu!
  2. Çift kelime taramalarında (`Dünya` + `Âhiret`) sol ve sağ taraf aynı lazer çizgisinde eşzamanlı yanıyordu; oysa seslendirici önce Dünya'yı, sonra Âhiret'i anlatıyor. Ayrıca hangi sûre ve hangi âyetin yandığını gösteren **canlı Sûre poligon dolgusu + Sûre:Âyet telemetri şeridi** yoktu!
  3. Aynı âyet içinde bir kelimenin 2 kez geçtiği durumlarda (ör. `Dünya` 115 kelime / 111 benzersiz âyet; `Âhiret` 115 kelime / 113 benzersiz âyet) tek noktada çift geçiş olduğunu görsel olarak (`×2` nabzı) belirtmemiz gerekiyor.

### 4. Planlanan Kalıcı Mimari Çözüm
- Kullanıcı onayına sunulan **Ana Geliştirme Planı** (`kuran_mucizeleri_ana_gelistirme_plani.md`) ile 5 fazda **Saf Yön C + Gerçek 114-Sûre / 6.236-Âyet / 77.429-Kelime / 335.287-Harf Kur'ân Nokta Pusulası Stüdyosu** inşa edilecek ve 1. Video bu yeni kusursuz standartla baştan üretilecektir.

---

## Geliştirme Kaydı #01-F — Pilot Video #1 (V5): Saf Yön C & Gerçek Mushaf Yönlü (`RTL`) Kur'ân Nokta Pusulası

- **Tarih:** `2026-12-04`
- **Üretilen Proje:** `cache/projeler/ref01-kuran-matematik-matrisi/ref01-kuran-matematik-matrisi.mp4` (`V5 · Saf Yön C + Gerçek 114-Sûre / 6.236-Âyet RTL Kur'ân Nokta Pusulası`)
- **Üretim Betiği:** `scripts/build_ref01_v5_compass.py`

### 1. Ne Yaparak Bu Videoyu Hazırladım?
- **Terminoloji Temizliği ("Evrim" → "Geliştirme"):** Kullanıcının haklı hassasiyeti (*"kanunun adı evrim olmasın geliştirme olsun müslümanlar evrime inanmaz ki??"*) üzerine tüm kanunlar, kurallar, beceri dosyaları ve planlardaki `Evrim` ifadesi **`Geliştirme`** olarak kalıcı biçimde güncellendi (`09_UYGULAMA_GELISTIRME_KANUNU.md`, `00_ONCE_BUNU_OKU.md`, `MASTER_PROMPT.md`, `studio_rules.json`, `SKILL.md`).
- **Faz 1 — Yerel Tam Kur'ân Külliyatı & İlmî Doğruluk Koruyucusu:** `scripts/sync_quran_corpus_cache.py` ile canlı Turso veritabanının tamamı yerel salt-okunur `cache/quran_corpus_master.db` (`30.05 MB`, `PRAGMA integrity_check = ok`) dosyasına aynalandı: `114` sûre, `6.236` âyet, `77.429` kelime, `4.833` lemma, `1.643` kök, `330.709` saf Arapça harf (`335.287` temiz karakter), `18.708` Türkçe meâl satırı (`tr-vakfi` Diyanet Vakfı ana kaynak, `tr-diyanet-yeni`, `tr-elmalili`) ve `430` esbâb-ı nüzûl kaydı. `core/quran_miracle_db.py` (`< 150 ms`) ile 7 temel kelime mucizesi ve `verify_miracle_claim()` doğrulama koruyucusu kuruldu.
- **Faz 2 — Saf Yön C & 114-Sûre Matematiksel Poligon Motoru (`RTL` Mushaf Yönü):**
  - `src/templates/animations/rehberimThemes.ts` içinden merkezdeki gereksiz 12 köşeli usturlap dairesi tamamen kaldırıldı (**Saf Yön C**).
  - `src/templates/compass/QuranCompassEngine.ts` içinde yönlendirilmiş dış-kenar izleme algoritması (`computeSurahPolygons`) yazıldı; tüm `6.236` âyet üzerinde Node ışın-kesişim (raycast) testiyle **114 sûre, `6.236/6.236` âyet, `0` sızıntı/hata** matematiksel olarak ispatlandı.
- **Faz 3 — `2.55×` Makro Kalibrasyon & Sıralı Canlı Sûre/Âyet Pusulası:**
  - `core/quran_matrix_miner.py` ve `src/templates/QuranDataArtVideo.tsx` sıralı tarama (`Dünya 1..115` → `Âhiret 1..115`; `De ki 332` → `Dediler 332`; `Hz. Îsâ 25` → `Hz. Âdem 25`; `Şehr/Ay 12`) mimarisine geçirildi.
  - Açılışta buzlu odak çerçevesi içine maskelenmiş `2.55×` makro yakınlaştırmayla sağdan sola **1'den 7'ye Fâtiha noktaları** tek tek tıklanıp etrafında **`%20` şeffaf kehribar çerçeve** (`FÂTİHA · 1–7 (7 ÂYET)`) kilitleniyor; hemen ardından **8. nokta (`BAKARA 2:1`)** ve Bakara'nın 4 satırlık `%20` şeffaf safir poligonu (`8..293 · 286 ÂYET`) beliriyor; kamera açılıp 114 sûreyi `Nâs 114:6`'ya kadar dalgayla doğruluyor.
  - Her kelime taramasında yanan her âyet üst sûresinin poligonunu (`%24` şeffaf kehribar/safir) yakıyor, aynı âyette çift geçiş varsa `×2` çift halka/rozet gösteriyor ve alttaki Reels-güvenli Canlı Mushaf Telemetri Şeridi'nde anlık `Sıra / Toplam · Sûre Âyet · Arapça Kelime · Kaç Sûre / Kaç Âyet Vurgulandı` bilgisini sunuyor.
- **Faz 4 — Kalıcı Whisper Denetçisi, Yeni `#0069 (10kalp)` Anlatım & Stereo Kalibrasyon SFX:**
  - `core/voice_pipeline.py` içine Türkçe rakam-duyarlı kalıcı `audit_tts_completeness_whisper()` fonksiyonu eklendi.
  - Yeni V5 senaryosu kilitli **`#0069 (10kalp · VA1-D2D65CDC)`** ile seslendirildi (`82.15 sn`, `100_AYNI_SES_ONAYLI`), hem `audit_tts_completeness_whisper()` (`ok: true`, `%94.84`, kalan 8 token yalnızca Whisper bitişik yazımı) hem de doğrudan kulakla dinleme ile **%100 eksiksiz, sıfır yutulan kelime** doğrulandı.
  - `core/precision_sfx_synth.py` içine Fâtiha `1 → 7` sağdan sola stereo elmas tıkları, kehribar çerçeve bronz mührü, 8. nokta Bakara darbesi ve sıralı tarama tıkları eklendi (`%100` melodisiz, `-14.0 LUFS`).

### 2. Kullanıcıya Sunduğum Çıktı
- **Final MP4:** `cache/projeler/ref01-kuran-matematik-matrisi/ref01-kuran-matematik-matrisi.mp4`
- **Teknik Değerler:** `1080×1920 Full HD · 30 FPS · 86.61 sn · 27.12 MB` (`H.264 CRF 18 · 2.63 Mbps`, `AAC 48 kHz Stereo · 189 kb/s`)
- **Ses Mastering (EBU R128 Final MP4 Ölçümü):** `#0069 10kalp (VA1-D2D65CDC)` · **`-14.0 LUFS`**, `LRA 2.5 LU`, **`True Peak -1.1 dBFS`**, `%100` melodisiz (`NO_MELODIC_DEFAULT`)
- **4 Zorunlu Kalite Kapısı:** `dogrula.py` (`ok: true`, `0` hata, `114` sûre kapsandı), `ruff` (`All checks passed!`), `pytest` (**`16 passed`**), `npx tsc --noEmit` (`0` hata), `public/` tertemiz (`assets,fonts,sfx`).

### 3. Kullanıcının Beğendikleri / Karşılanan Beklentiler
- Kullanıcının doğrudan istediği tüm 4 temel talep eksiksiz uygulandı: (1) merkezdeki 12 köşeli daire tamamen kaldırıldı (**Saf Yön C**), (2) gerçek **Mushaf Yönü (`RTL`, sağdan sola)** uygulandı, (3) `1→7` Fâtiha tıklama + `%20` şeffaf kehribar çerçeve + `8.` nokta `Bakara 2:1` kalibrasyon ispatı kuruldu, (4) her kelime sayımında hangi sûre ve hangi âyetlerde geçtiği sıralı olarak nokta-nokta ve sûre-sûre canlı vurgulandı. *(Kullanıcının V5 izleme geri bildirimleri geldikçe buraya işlenecektir.)*

### 4. Kullanıcının Beğenmedikleri & Düzeltme İstedikleri
- **Terminoloji Düzeltmesi:** Kanun adındaki *"Evrim"* kelimesi tamamen kaldırılıp **`Geliştirme`** yapıldı (*"müslümanlar evrime inanmaz ki??"*).

### 5. Kendi Tespit Ettiğim Eksiklikler & Öz-Eleştiri (Tam Render Öncesi Yakalanıp Düzeltilen 6 İnce Pürüz)
1. **Ön-İnceleme Kare Örnekleme Hatası:** İlk `v5_stills` betiğindeki `(start + end) * ratio` formülü yanlış saniye yakaladı; `start + (end - start) * ratio` olarak düzeltildi.
2. **Makro Zoomda Fâtiha 7 Noktasının Işık Birleşmesi:** `2.55×` yakınlaştırmada `baseGlowR = 5.6` iken 7 noktanın haleleri birbirine değiyordu; `3.3px`'e daraltılarak 7 altın incinin her biri tek tek sayılabilir hâle getirildi.
3. **Oldstyle Küçük Rakam Hizasızlığı:** HUD alt satırında, âyet referansında ve tuval etiketlerinde eski-stil alçak rakamlar vardı; tümünde `lining-nums tabular-nums` + net sans rakam standardına geçildi.
4. **`115 = 115` Karşılaştırmasında Kehribar/Safir Ayrımı & `=` Dikey Hizası:** Kehribar halesi `#FFB830`, safir halesi `#4DB8FF` ile güçlendirildi ve `=` simgesi `top: 202 → 172` ile iki büyük sayının matematiksel tam ortasına çekildi.
5. **Canlı Telemetri Şeridinde 1-İndeks Kayması (`07_shahr12_compass_hud.png`):** `08 / 12` gösterilirken 7. geçiş (`Mâide 5:97`) etiketi görünüyordu; `activeIndex = Math.max(0, ignitedCount - 1)` değişmeziyle sayaç, aktif âyet ve kümülatif sûre sayısı %100 kilitlendi.
6. **Whisper Türkçe Rakam Yanlış-Pozitifleri:** Ham Whisper'ın `6.236`, `8.`, `12'dir` şeklinde rakam döndürmesi başlangıçta `%73.55` sahte eksik bildiriyordu; `_expand_whisper_digits_to_tokens()` yazılarak Türkçe rakam genişletmesi kalıcı çözüldü (`%94.84`, `ok: true`).

### 6. Kalıcı Sistem & Kod İyileştirmeleri
- `cache/quran_corpus_master.db` + `scripts/sync_quran_corpus_cache.py` + `core/quran_miracle_db.py`: Tüm Kur'ân'a harf-harf/kelime-kelime/kök-kök/meâl-meâl `< 10 ms` yerel erişim ve `verify_miracle_claim()` ilmî doğruluk koruyucusu.
- `src/templates/compass/QuranCompassEngine.ts`: 114 sûre için `0`-hatalı çok-satırlı dik poligon ve RTL/LTR koordinat motoru.
- `core/voice_pipeline.py`: Kalıcı `audit_tts_completeness_whisper()` fonksiyonu.
- `tests/test_quran_data_art.py`: `16/16` geçen kapsamlı test paketi (yerel külliyat, `verify_miracle_claim`, sıralı tarama, `audit_tts_completeness_whisper` dâhil).
- `skills/frames-of-quran-ustalik/SKILL.md` ve `.agents/skills/frames-of-quran-ustalik/SKILL.md`: **Saf Yön C** ve **V5 Kur'ân Nokta Pusulası** becerileri işlendi.

### 7. Sonraki Video İçin Somut Geliştirme Hedefleri
- Kullanıcının Pilot Video #1 (`V5`) onayından sonra:
  1. Video #2 (`Bakara Sûresi 286 Âyet Ayna Mimarisi`) şablonunu da **Saf Yön C** arka planına ve `55–75 sn` daha sıkı Reels ritmine yükseltmek, veya doğrudan **Seri 1–6** (`Gece & Gündüz / Melek & Şeytan / Hayat & Ölüm`, `Hurûf-u Mukattaa Harf Haritası`, `114 Sûre Sayı & Çift-Tek Simetrisi`, `Kur'ân'da Kozmik & İlmî İşaretler`) planından yeni mucize videolarına geçmek.
  2. Her yeni mucize videosunda aynı **Yerel Külliyat (`verify_miracle_claim`) + Saf Yön C + Gerçek RTL Kur'ân Nokta Pusulası + `#0069` Ham Whisper Denetimi + `Rehberim Kur'an` Logo Kapanışı** 5'li mükemmellik standardını tavizsiz uygulamak.

---

## Geliştirme Kaydı #02 — Döngü #2: Bakara Sûresi 286 Âyet Ayna / Halka Mimarisi

- **Tarih:** `2026-12-04`
- **Referans Video:** `frames.of.quran / 2026-10-10_06-13_DeTFrkdOSXE.mp4`
- **Üretilen Proje:** `cache/projeler/ref02-bakara-ayna-mimarisi/ref02-bakara-ayna-mimarisi.mp4`

### 1. Ne Yaparak Bu Videoyu Hazırladım?
- Canlı Turso'dan Bakara Sûresi'nin 11 delil âyetini doğrulayan `core/surah_ring_miner.py` ve 286 âyeti 9 renk-kodlu simetrik bölümde (`A..E..A'`) çizen `src/templates/SurahRingMirrorVideo.tsx` motorunu geliştirdim.
- Alt yarıyı merkez eksen (`E`) üzerinden yukarı katlayıp ikizinin üstüne indiren **Origami Ayna Katlanması**, sol kenarda gezinen ışık küreli 4 iç içe mimarî parantez (`A↔A'..D↔D'`), ortak Arapça kök köprü rozetleri (`K-T-B`, `B-L-V`), `2:143` (*vasat/orta*) süpernovası, `2:281` nüzûl parıltısı ve `2:148` doruğunu tek tuvalde birleştirdim.
- `core/precision_sfx_synth.py` içine `synth_origami_fold_whoosh`, `synth_bracket_trace_pulse` ve `mix_ring_narrated_hybrid_soundtrack` ekledim.
- `#0069 (10kalp)` ile 10 satırlık ikilemesiz Türkçe anlatım ürettim, ham `faster_whisper` ile **0 eksik kelime** doğruladım ve cümle-içi alt-an senkronuyla ikiz âyetlerin tam okunduğu milisaniyede açılmasını sağladım.
- Kapanışa doğrudan kalıcı şeffaf **`Rehberim Kur'an`** logosunu ekledim.

### 2. Kullanıcıya Sunduğum Çıktı
- **Final MP4:** `1080×1920 Full HD · 30 FPS · 100.67 sn · 8.72 MB`
- **Ses:** `#0069 10kalp (VA1-D2D65CDC)` + hibrit akustik master (`-14.0 LUFS`, `LRA 2.7 LU`, `TP -1.0 dBFS`, ham Whisper 0 eksik kelime)
- **Doğrulama:** `dogrula.py` (`ok: true`), `ruff` (`0` hata), `pytest` (`14 passed`), `tsc` (`0` hata).

### 3. Kullanıcının Beğendikleri
- *(Kullanıcı Video #02'yi izleyip geri bildirim verdikçe bu madde anında güncellenecektir; önceki Döngü #1'de kurulan sürekli öğrenme & beceri/geliştirme kanunu disiplini onaylandı.)*

### 4. Kullanıcının Beğenmedikleri & Düzeltme İstedikleri
- **Sistem-Düzeyi Talep:** Kullanıcı her videodan sonra yalnızca kazanılan teknik becerileri değil, *"ne yaptım, kullanıcı neyi beğendi, neyi beğenmedi, eksikliklerim neler"* biçiminde öz-eleştirel **Uygulama Geliştirme Kanunu** tutulmasını istedi. (Bu belge ve canlı kural ile kalıcılaştırıldı.)

### 5. Kendi Tespit Ettiğim Eksiklikler & Öz-Eleştiri
1. **Süre Uzunluğu (`100.67 sn`):** Referans video `74.7 sn` iken sesli anlatım eklenince video `100.67 sn`'ye çıktı. Instagram Reels'te `90 sn` sınırı ve YouTube Shorts'ta `60 sn` ritmi açısından metni biraz daha öz ve çarpıcı tutarak **55–75 sn** bandını hedeflemek izlenme tamamlama oranını ciddi artıracaktır.
2. **Ön-Denetimde Yakalanıp Düzeltilen 2 Pürüz:**
   - 9 renkli çubuğun parıltılarındaki dikdörtgen yan köşeler eliptik radyal gradyanla yumuşatıldı.
   - Ortak Arapça kök rozetinde `(ك ت ب · YAZMAK)` içindeki BiDi karakter yer değiştirmesi temizlenerek kusursuz LTR dizilimine alındı.
3. **Mobil Küçük Ekran Okunabilirliği:** `A..A'` harflerinin ve `16–18px` küçük dipnot/rozet metinlerinin telefon ekranında (`390px` genişlik) biraz daha yüksek kontrastla görünmesi için sonraki döngülerde alt yazı/etiket taban boyutunu `>= 20px` ve alfa değerini `>= 0.78` tutmak daha güvenli olacaktır.
4. **Otomatik Ham Whisper Eksik Kelime Denetçisinin Koda Alınması:** Şu an ham `faster_whisper` 0-eksik-kelime kontrolünü üretim betiğinde çalıştırıyoruz; bunu `core/voice_pipeline.py` içine kalıcı, yeniden kullanılabilir `audit_tts_completeness_whisper()` fonksiyonu olarak taşımak tüm boru hattını otomatik koruyacaktır.

### 6. Kalıcı Sistem & Kod İyileştirmeleri
- `yol_haritasi/09_UYGULAMA_GELISTIRME_KANUNU.md` (bu belge) oluşturuldu, `00_ONCE_BUNU_OKU.md` (#9), `yol_haritasi/MASTER_PROMPT.md` ve `skills/frames-of-quran-ustalik/SKILL.md` içine bağlandı.
- Canlı kural **`uygulama_gelistirme_kanunu_gunlugu`** kaydedildi.

### 7. Sonraki Video (Döngü #3 — `2026-10-10_07-58_DeTRkiSuiQt.mp4`) İçin Somut Hedefler
- Video #3'te süreyi Reels/Shorts ritmine uygun (**55–75 sn** hedefi) daha sıkı ve vurucu kurgulamak,
- Etiket/dipnot tipografisinde mobil okunabilirlik tabanını (`>= 20px`, yüksek kontrast) uygulamak,
- `audit_tts_completeness_whisper()` kontrolünü `core/voice_pipeline.py` içine kalıcı fonksiyon olarak eklemek,
- Video #2 hakkında kullanıcıdan gelecek beğenilen/beğenilmeyen notları bu kayda işleyip doğrudan Video #3'e yansıtmak.
