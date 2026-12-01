# Besmele kategorisi (BS) kullanım rehberi

155 ses, 10 alt kategori. Hepsi ritimsiz, melodisiz ve sözsüzdür. Aramada `--kategori BS --alt <alt>` kullan.
Alt kategori dosyaları: `references/kategori/BS/<alt>.md`, genel liste `references/kategori/BS/_index.md`.

| Alt kategori | Ses | Ne için |
|---|---|---|
| `acilis` | 42 | Besmele açılışı, 14 stil × kısa/orta/uzun |
| `kelime` | 12 | Dört kelimeye eşlik eden seri (cam, kase, ışık) |
| `vurgu` | 15 | Allah lafzı, Rahmân, Rahîm vurguları |
| `gecis` | 12 | Besmeleden ayete / Türkçe anlama / başlığa geçiş |
| `zemin` | 8 | Altta çalan döngülü zeminler |
| `nur-isik` | 12 | Halo, ışık halkası, altın toz |
| `sure-karti` | 9 | Sure başlığı ve ayet numarası kartı |
| `kapanis` | 20 | Âmin, fade-out, son çınlama, veda, ışık sönmesi |
| `kisa` | 10 | Shorts için mini açılış ve mini kapanış |
| `vakit` | 15 | Sabah, gece, Cuma, Ramazan, kandil Besmelesi |

## Açılış stilini seçme (alt kategori `acilis`)

Her stilde 01 = kısa (3.5 sn), 02 = orta (5.5 sn), 03 = uzun (8 sn).

| Video havası | Aile | Örnek ID |
|---|---|---|
| Parlak, ışıklı, sakin (varsayılan) | `ONR` Nur | `SFX-BS-ONR-02` |
| Derin, ciddi, ağırbaşlı | `OHS` Huşu | `SFX-BS-OHS-02` |
| Umutlu, güne başlama | `OSB` Sabah | `SFX-BS-OSB-02` |
| Gece, teheccüd, sakin | `OGC` Gece | `SFX-BS-OGC-02` |
| Görkemli, ağır, sert vuruşsuz | `OHM` Haşmet | `SFX-BS-OHM-02` |
| Gökten inen ışık görseli | `OIS` Işık huzmeli | `SFX-BS-OIS-02` |
| Yıldızlı gökyüzü görseli | `OYL` Yıldızlı | `SFX-BS-OYL-02` |
| Kandil, mum, sıcak | `OKN` Kandil | `SFX-BS-OKN-02` |
| Minimal, kısa, sade | `OSD` Sade | `SFX-BS-OSD-02` |
| Mihrap kemer çizimi | `OMH` Mihrap | `SFX-BS-OMH-02` |
| Altın görsel, zarif ve parlak | `OAL` Altın | `SFX-BS-OAL-02` |
| Yeşil, ferah, dere görseli | `OZM` Zümrüt | `SFX-BS-OZM-02` |
| Cennet temalı, umutlu | `OCT` Cennet | `SFX-BS-OCT-02` |
| En sade ve ağırbaşlı | `OKS` Kutsal sessizlik | `SFX-BS-OKS-02` |

## Zaman çizelgesi 1: klasik Besmele videosu (yaklaşık 15 sn)

| Zaman | Ses | Not |
|---|---|---|
| 0.0 | `SFX-BS-ZBD-04` | Döngü zemini, -30 dB, videonun sonuna kadar |
| 0.0 | `SFX-BS-ONR-02` | Açılış, -20 dB |
| 1.0 | `SFX-BS-SKD-02` | Sure/başlık kartı varsa |
| 2.0 | `SFX-BS-WCM-02` | Dört kelime serisi, kelimeler 0.8 sn arayla belirir |
| 2.8 | `SFX-BS-VAL-02` | Allah lafzı vurgusu (2. kelime), seriyi kullanıyorsan -6 dB düşür |
| 3.6 | `SFX-BS-VRH-03` | Rahmân vurgusu (3. kelime) |
| 4.4 | `SFX-BS-VRM-02` | Rahîm vurgusu (4. kelime) |
| 5.5 | `SFX-BS-TAV-02` | Ayete / Türkçe anlama geçiş |
| Son cümle | `SFX-BS-KAM-02` | Âmin kapanışı |

Kelime serisi (`WCM/WKS/WIS`) ile tek tek vurguları (`VAL/VRH/VRM`) aynı anda tam seviyede kullanma; birini ana, ötekini -6 dB altında tut.

## Zaman çizelgesi 2: kısa video (Shorts/Reels, 15-30 sn)

`SFX-BS-KSA-01` açılış · metin belirirken `SFX-NU-TCK-02` · vurgu `SFX-BS-VRH-02` · kapanış `SFX-BS-KSB-02`. Zemin gerekmez.

## Zaman çizelgesi 3: sure tanıtımı

`SFX-BS-ZBD-03` zemin · `SFX-BS-OMH-02` kemer açılışı · `SFX-BS-SKD-02` sure kartı · `SFX-BS-SAY-02` ayet numarası kartları (her ayette) · `SFX-BS-TIS-02` bölüm geçişi · `SFX-BS-KST-02` kapanış.

## Zaman çizelgesi 4: vakit temalı Besmele

Sabah `SFX-BS-VSB-02` · gece `SFX-BS-VGC-02` · Cuma `SFX-BS-VCM-02` · Ramazan `SFX-BS-VRZ-02` · kandil `SFX-BS-VKD-02`. Kapanış için ilgili vakitle uyumlu `KVD` (veda) veya `KAM` (âmin).

## Işık animasyonlu Besmele

Yazının arkasında ışık patlaması: `SFX-BS-HPT-02`. Genişleyen halka: `SFX-BS-HHL-02`. Yükselen altın toz: `SFX-BS-HTZ-02`. Altın çizgi geçişi: `SFX-BS-TAL-02`. Kalemle yazılma: `SFX-BS-TKL-01` + `SFX-NU-PEN-03`.

## Kapanış seçimi (alt kategori `kapanis`)

Duayla bitiyorsa `KAM` · sessizliğe karışsın istiyorsan `KFD` · tek vurguyla bitsin istiyorsan `KSC` · sıcak veda için `KVD` · ışık sönen görselde `KIS` · parıltılı yerleşme için `KST`.

## Kurallar

- Besmele okunuyorsa/tilavet varsa efektleri okumanın en az 8 dB altında tut.
- Bir anda en fazla 3 katman: zemin + açılış + vurgu ya da kelime serisi.
- Açılış ve kapanışı aynı stil ailesinden seçmek zorunda değilsin ama aynı ruh halinde ol (sabah açılışı + sabah veda gibi).
- Uzun kuyruklu sesleri (açılış 8 sn, kapanış uzun) hızlı kurguda kullanma; kısa sürümleri seç.
