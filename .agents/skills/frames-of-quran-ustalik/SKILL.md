---
name: frames-of-quran-ustalik
description: >
  NEXUS & Rehberim Kur'an — Yaşayan Beceri Kanunu (Frames of Quran Kalite Döngüleri).
  Her referans video analizi sonunda kazanılan görsel mimari, tipografi, canlı Turso
  veri madenciliği, kare-hassas akustik ses tasarımı, %100 eksiksiz #0069 (10kalp)
  seslendirme ve kalıcı Rehberim Kur'an kurumsal logo kapanışı becerileri burada
  değişmez ustalık kanunu olarak biriktirilir.
---

# Rehberim Kur'an — Yaşayan Beceri Kanunu (`frames-of-quran-ustalik`)

> Bu belge **her döngü sonunda yeni kazanılan becerilerle büyüyen yaşayan ustalık kanunudur**.
> Yeni bir veri-sanat, âyet veya Kur'ân tefekkürü videosu üretmeden önce aşağıdaki tüm
> döngü kanunları eksiksiz uygulanır.

---

## Değişmez Kurumsal Kimlik & Kalite Kilitleri (Tüm Döngüler İçin)

1. **Kalıcı Kurumsal Kapanış Logosu & Özgün Arka Plan Teması (`Rehberim Kur'an` · `Saf Yön C: Canlı Logo Safir-Kehribar`):**
   - Her videonun temel arka planı `src/templates/animations/rehberimThemes.ts` içindeki **`safir_kehribar` (Saf Yön C — Canlı Logo Safir-Kehribar)** minimalist marka evrenidir: ağır kemer, çini kalabalığı ve **merkezdeki gereksiz 12 köşeli usturlap dairesi olmadan** parlak kobalt safir (`#0F3A80 → #165498`) → sıcak gün batımı turuncusu (`#C46224 → #8A3C16`), ince altın kenar çerçevesi (`28px`) ve 4 köşede 8 köşeli yıldız süsleri.
   - Ağır siyah vinyet yasaktır (`vigAlpha <= 0.06`); veri matrisinin okunurluğu yalnızca matris arkasındaki ince buzlu safir odak çerçevesiyle (`drawFrostedMatrixSanctuary`) sağlanır.
   - Her videonun kapanış sahnesinde arka planı temizlenmiş şeffaf PNG logo **`public/assets/branding/rehberim_kuran_logo.png`** kullanılır (`REHBERİM KUR'AN` / `KARE KARE KUR'ÂN-I KERÎM`) ve Saf Yön C arka planı tam canlılıkta kalır.
2. **%100 Eksiksiz `#0069 (10kalp)` Seslendirme + Ham Whisper Denetimi:**
   - Seslendirme daima kilitli reçete **`#0069 (10kalp · deneme_77 · VA1-D2D65CDC)`** ile `coherent_blocks` (`enable_pitch_shift=False`) modunda yapılır.
   - TTS'in yutabileceği ardışık ikilemelerden (*"tek tek"*, *"ayrı ayrı"*) kaçınılır; bunun yerine net, yutulmaz Türkçe ifadeler (*"eksiksiz saydık"*) kullanılır ve ekrandaki metinle **1:1 birebir eşleştirilir**.
   - Ses üretiminden hemen sonra ham (unforced) **`faster_whisper`** transkripsiyonu çalıştırılır ve **0 eksik/yutulan kelime** doğrulanmadan render'a geçilmez.
   - Görsel zaman çizelgesi (ve şok dalgaları) tahmini karakter oranına değil, **gerçek ham Whisper akustik satır başlangıç/bitiş milisaniyelerine** kilitlenir.
   - Şok dalgası / darbe SFX'leri asla son kelimenin üstüne binmez; tam son hecenin bitiminden **`+0.04 sn` sonraki sessiz nefeste** patlar.
3. **Konuşma-Duyarlı Hibrit Akustik Mastering (`-14.0 LUFS`):**
   - `%100` melodisiz (`NO_MELODIC_DEFAULT`). Anlatıcı konuşurken akustik foley `-9.5 dB` (`duck_gain=0.28`) pürüzsüz sidechain zarfıyla geri çekilir; boşluklarda, şok dalgalarında ve logo kapanışında sinematik düzeye açılır.
   - Final MP4 her zaman `1080×1920 Full HD · 30 FPS · H.264 CRF 18 · AAC 48 kHz Stereo · -14.0 LUFS · True Peak <= -1.0 dBTP` standardında teslim edilir.
4. **Görsel ve İşitsel Çift Denetim Zorunluluğu:**
   - Render öncesi kritik kareler (`still`), render sonrası 48 karelik `pano.jpg`, tam çözünürlük `outro_logo_check.png` ve final `ses_hibrit.wav` doğrudan görülüp dinlenmeden teslim edilmez.
5. **Video Sonrası Zorunlu Uygulama Geliştirme Kanunu Kaydı (`yol_haritasi/09_UYGULAMA_GELISTIRME_KANUNU.md`):**
   - Her video üretiminden ve her kullanıcı geri bildiriminden sonra `09_UYGULAMA_GELISTIRME_KANUNU.md` dosyasına *"ne yaparak hazırladım, neyi beğendi, neyi beğenmedi, kendi tespit ettiğim eksiklikler, kalıcı sistem iyileştirmeleri ve sonraki video hedefleri"* kaydı eksiksiz işlenir.

---

## Döngü #1 Kazanılan Beceriler — 6.236 Âyet Kur'ân Matrisi & Morfolojik Simetri
> **Referans:** `2026-10-09_22-34_DeSRPWbTqty.mp4` · **Modüller:** `core/quran_matrix_miner.py`, `core/precision_sfx_synth.py`, `src/templates/QuranDataArtVideo.tsx`, `src/fonts.ts`

1. **Gerçek Turso Morfoloji Veri Madenciliği:** `ayahs` (6.236), `words`, `lemmas`, `grammar_details` ve `translations` (`diyanet_vakfi`) tablolarından sahte animasyon yerine **gerçek 0..6.235 Mushaf koordinatlarını** çıkarma (`115=115`, `332=332`, `25=25`, `12`).
2. **Üç Renkli Göksel Disiplin & Sıfır Sert Kesme:** Gece laciverti kadife zemin (`#050C18` → `#10223C`), ilâhî altın (`#E9C97B`) ve buz mavisi (`#95C4F7`) ile tek tuvalde parçacık toplanması → RTL 79×79 matris → eliptik yumuşak kenarlı lazer tarayıcı → kavisli bezier nur kuyruklu yıldızları → 12 yıldızlı saat çemberi → yıldız tozu logo kapanışı.
3. **Müze Tipografisi (`EDITORIAL_SERIF` + `Zakirun-Regular` + `AyetEndRosette`):** `Cormorant Garamond 300/400/500` ile ince editoryal başlık/meâl, tüm sayaç ve sûre rakamlarında **`fontVariantNumeric: 'lining-nums tabular-nums'`** hizalaması, çift renkli (altın/buz-mavisi) kelime vurgulama ve kaynak metodoloji dipnotu.
4. **Kare-Hassas Prosedürel & Organik CC0 Ses Tasarımı:** Beyaz gürültü hışırtısı yerine `1/f` pembe nefes + gerçek CC0 `gecis_whoosh.wav`/`nur_whoosh.wav`/`sub_bass_hit.wav` harmanı, `14 ms` elmas-cam stereo telemetri tıkları ve sub-bass + bronz yankı şok dalgaları.

---

## Döngü #2 Kazanılan Beceriler — Sûre Halka & Ayna Mimarisi (`Chiasmus / Ring Composition`)
> **Referans:** `2026-10-10_06-13_DeTFrkdOSXE.mp4` (Bakara Sûresi 286 Âyet) · **Modüller:** `core/surah_ring_miner.py`, `src/templates/SurahRingMirrorVideo.tsx`, `core/precision_sfx_synth.py`

1. **9 Katmanlı Sûre Ayna Diyagramı & Origami Katlanma Fiziği:** Bir sûrenin âyetlerini renk-kodlu simetrik bölümlere (`A..E..A'`) ayırıp alt yarıyı merkez eksen (`E`) üzerinden perspektif yayıyla yukarı katlayarak (`foldP`) ikizinin üstüne bindirme ve parıltıyla açma.
2. **İç İçe Mimarî Köprü Parantezleri & Gezinen Işık Nabzı:** Diyagramı alt güvenli alana (`dockP`) zarifçe indirip sol kenarda kademeli iç içe çizgi parantezler (`A↔A'`, `B↔B'`, `C↔C'`, `D↔D'`) çizerek üzerinde canlı ışık küresi gezdirme; üstte çift âyet (`Zakirun` + Diyanet Vakfı Meâli) ve aralarında BiDi-temiz **Ortak Kelime / Arapça Kök Köprü Rozeti** (`K-T-B`, `B-L-V`) sunma.
3. **Eliptik Kenarlı Çubuk Işık Halesi (Zero Hard-Edge Aura):** Yatay nokta çubukları ve lazer ışınlarının parıltısını dikdörtgen `fillRect` yerine ölçeklenmiş radyal elips gradyanıyla çizerek sert yan kenar köşelerini %100 yok etme.
4. **Cümle-İçi Alt-An Senkronu (`Sub-Sentence Whisper Sync`):** Yalnızca satır başı/sonu değil, ikiz âyetin tam okunmaya başladığı milisaniyeye (`bridgeSec`), merkez âyet sayısına (`143`) ve nüzûl âyetine (`2:281`) kare-hassas kilitleme + origami hava katlaması (`synth_origami_fold_whoosh`) ve parantez kristal nabzı (`synth_bracket_trace_pulse`) ekleme.

---

## Döngü #1 (V5) Kazanılan Beceriler — Saf Yön C & Gerçek Mushaf Yönlü (`RTL`) Kur'ân Nokta Pusulası
> **Proje:** Pilot Video #1 (`V5 · Kur'ân Nokta Pusulası`) · **Modüller:** `scripts/sync_quran_corpus_cache.py`, `core/quran_miracle_db.py`, `src/templates/compass/QuranCompassEngine.ts`, `src/templates/QuranDataArtVideo.tsx`, `core/voice_pipeline.py` (`audit_tts_completeness_whisper`)

1. **Yerel Tam Kur'ân Külliyatı & İlmî Doğruluk Koruyucusu (`< 10 ms`):** `cache/quran_corpus_master.db` (30 MB salt-okunur yerel SQLite aynası) içinde `114` sûre, `6.236` âyet, `77.429` kelime, `4.833` lemma, `1.643` Arapça kök, `330.709` saf Arapça harf (`335.287` temiz karakter), 3 Türkçe meâl (`tr-vakfi` Diyanet Vakfı ana kaynak, `tr-diyanet-yeni`, `tr-elmalili`) ve `430` esbâb-ı nüzûl kaydı yerel tutulur. `core/quran_miracle_db.py` içindeki `verify_miracle_claim()` ile hiçbir sayı/sûre/âyet iddiası doğrulanmadan ekrana çıkamaz.
2. **Matematiksel 114-Sûre Çok-Satırlı Dik Poligon Motoru (`RTL` Mushaf Yönü):** `QuranCompassEngine.ts` içindeki yönlendirilmiş dış-kenar izleme algoritması (`computeSurahPolygons`) ile her bir sûre (`Fâtiha 1–7`, `Bakara 8–293`, ..., `Nâs 6.231–6.236`) `79×79` ızgarada **sıfır sızıntı ve sıfır eksik nokta** (`6.236 / 6.236` doğrulama, `0` hata) ile tam çevrelenir. Çok satıra taşan sûreler kesintisiz dik poligon, satır sonundan taşan kısa sûreler temiz ayrık poligon olarak `%20–24` şeffaf kehribar/safir dolguyla çizilir.
3. **Buzlu Odak Çerçevesi İçi `2.55×` Makro Kalibrasyon İspatı:** İzleyiciye pusula kanunu gözle ispatlanır: sağdan sola `1 → 7` (`Fâtiha`) noktaları tek tek tıklanıp parlar → etrafında `%20` şeffaf kehribar çerçeve (`FÂTİHA · 1–7 (7 ÂYET)`) kilitlenir → hemen ardından `8.` nokta (`BAKARA 2:1`) ve Bakara'nın 4 satırlık `%20` şeffaf safir poligonu (`8..293 · 286 ÂYET`) vurgulanır → kamera pürüzsüzce açılıp 114 sûreyi `Nâs 114:6`'ya kadar domino dalgasıyla tarar. Makro zoom `clipRoundedRect` ile odak çerçevesinin içinde mikroskop penceresi gibi maskelenir; yakınlaştırmada nokta halesi daraltılarak (`3.3px`) 7 noktanın tek tek sayılabilirliği korunur.
4. **Sıralı (Sequential) Sûre & Âyet Canlı İspatı + `activeIndex` Değişmezi:** Çift kelimeler asla tek taramada bulanıklaştırılmaz; önce 1. kelime (`Dünya 1..115`, `De ki 332`, `Hz. Îsâ 25`) ardından 2. kelime (`Âhiret 1..115`, `Dediler 332`, `Hz. Âdem 25`) anlatıcıyla birebir sıralı taranır. Yanan her âyet üst sûre poligonunu aydınlatır, aynı âyette birden fazla geçiş varsa `×2` çift halka/rozet gösterir ve Reels-güvenli (`top: 1412`, alt boşluk `>= 380px`) Canlı Mushaf Telemetri Şeridi (`063 / 115 · İSRÂ 17:45 · 15 Sûre · 62 Âyet Vurgulandı`) ile anlık ispatlanır. Sayaç ile aktif âyet etiketi arasında 1 indeks kayma olmaması için `activeIndex = Math.max(0, ignitedCount - 1)` değişmezi zorunludur.
5. **Kalıcı Türkçe Rakam-Duyarlı Ham Whisper Denetçisi (`core/voice_pipeline.py`):** `audit_tts_completeness_whisper()` fonksiyonu, ham `faster_whisper` çıktısındaki Türkçe rakam/ek formlarını (`6.236`, `8.`, `12'dir`) konuşma kelimelerine genişleterek yanlış-pozitif üretmeden yutulan tek bir kelimeyi bile yakalar ve tüm boru hatlarını kalıcı korur.


