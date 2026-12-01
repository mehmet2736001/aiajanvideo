# Sahne reçeteleri (hangi videoda hangi ses, hangi anda)

Yapay zekâ sesi dinleyemez; bu dosya kararı hazır verir. Reçetedeki ID'ler katalogda doğrulanmıştır.
Seviyeler müziksiz/konuşmasız yaklaşık değerlerdir; konuşma varsa efektleri 4-6 dB daha kısık tut.
Aynı efekti art arda kullanma: satırda birden çok ID varsa karıştır.

## 1. Ayet videosu, sakin (Nur Işığı şablonu)

| An | Ses | Not |
|---|---|---|
| Açılış zemini | `SFX-NU-PAD-02` | Çok kısık (-26 dB), sahne boyunca; sonunda `SFX-NU-PAD-04` ile yumuşak bitiş |
| Giriş cümlesi kelime kelime belirir | `SFX-NU-TCK-02`, `SFX-NU-TCK-01`, `SFX-NU-TCK-03`, `SFX-NU-TCK-04` | Her kelimeye sırayla birini ver |
| Üst başlık penceresi iner | `SFX-NU-SFT-02` + `SFX-TN-CHM-04` | Çınlama whoosh'tan 0.2 sn sonra |
| Mihrap kemer çizilir | `SFX-NU-LRS-03` | Süre kemer çizim süresine yakın olsun |
| Nur patlaması | `SFX-TN-BWL-03` + `SFX-NU-SHM-02` | Kase ve parıltı aynı anda |
| Arapça kalem süpürmesi | `SFX-NU-PEN-03` | 3.4 sn, süpürme süresiyle eşle |
| Kelime geçişleri | `SFX-TN-CHM-05`, `SFX-NU-SPK-02` | Her geçişte biri, çok kısık |
| Ayet tamamlandı | `SFX-NU-SHM-03` | Parıltı nabzı |
| Alt Türkçe panel yükselir | `SFX-NU-SFT-04` | |
| Türkçe kelimeler belirir | `SFX-NU-TCK-01`..`04` | |
| Final | `SFX-NU-CLS-02` + `SFX-TN-CHM-08` | |
| Zemin dokusu | `SFX-NU-GDT-03` | Çok kısık, isteğe bağlı |

## 2. Ayet videosu, dramatik (Şimşek + daktilo şablonu)

| An | Ses | Not |
|---|---|---|
| Daktilo tuşları | `SFX-UI-KEY-01`..`05` karışık | -24 dB civarı |
| Boşluk tuşu | `SFX-UI-KEY-06` | |
| Satır sonu zili | `SFX-TN-DNG-03` | |
| Şimşek anı | `SFX-DG-ZPC-01` + `SFX-DG-THN-02` | Çıtırtı ile gürleme aynı anda |
| Büyük vurgu şimşeği | `SFX-DG-THN-08` + `SFX-VU-IMP-02` | |
| Pencere geçişi | `SFX-TR-WHO-05` | |
| Çerçeve enerjilenir | `SFX-SF-HUM-01` + `SFX-SF-ZAP-02` | |
| Fon | `SFX-DG-STO-02` | Çok kısık |
| Final | `SFX-TN-CHM-04` | |

## 3. Dua / zikir / huzur videosu

Zemin `SFX-NU-PAD-03` + isteğe bağlı `SFX-DG-RAN-02` (yağmur) veya `SFX-DG-STM-02` (dere); vurgu için `SFX-TN-BWL-02`; kapanış `SFX-NU-CLS-04`. Ritimli ve keskin sesleri kullanma; `--ses-tipi gurultu,tonal` filtresi melodisiz seçenekler verir.

## 4. Hikâye / kıssa anlatımı

Bölüm geçişi `SFX-TR-PGE-01` veya `SFX-TR-AIR-03`; rüzgâr zemini `SFX-DG-WND-02`; gerilim anı `SFX-KG-DRN-02` + `SFX-VU-STG-03`; duygusal vurgu `SFX-TN-BEL-03`; kapanış `SFX-NU-CLS-03`.

## 5. Kısa video kancası (Shorts/Reels/TikTok, ilk 2 sn)

`SFX-TR-RSR-03` (2 sn riser) bitişinde `SFX-VU-IMP-03`; başlık belirirken `SFX-TR-WHO-05`; madde işaretlerinde `SFX-UI-POP-03`, `SFX-UI-POP-05`; son vurguda `SFX-TN-DNG-03`.

## 6. Logo intro / outro

Intro: `SFX-TR-RVS-02` → `SFX-VU-IMP-02` → `SFX-TN-DNG-06`. Outro: `SFX-TR-DWN-03`, son notada `SFX-TN-CHM-06`.

## 7. Eğitim / ekran kaydı / uygulama tanıtımı

Tıklama `SFX-UI-CLK-02`, `SFX-UI-CLK-03`; yeni pencere `SFX-UI-POP-03`; bildirim `SFX-UI-NTF-02`; doğru `SFX-UI-SCS-02`; yanlış `SFX-UI-ERR-01`; yazı `SFX-UI-TYP-01`; hover `SFX-UI-HOV-02`; ayar `SFX-UI-TGL-01`/`SFX-UI-TGL-02`.

## 8. Komedi / eğlence

Şaşkınlık `SFX-CT-WHL-01`; düşüş `SFX-CT-WHL-02`; kafaya çarpma `SFX-CT-BNK-01`; zıplama `SFX-CT-BNG-01`; zaman donması `SFX-TR-TPS-01`; alkış `SFX-VU-CLP-01`; hata esprisi `SFX-UI-ERR-04`.

## 9. Korku / gerilim

Zemin `SFX-KG-DRN-02` (döngü); kalp atışı `SFX-KG-HRT-02`; kapı çalma `SFX-GN-KNK-03`; gıcırtı `SFX-KG-CRK-02`; jump-scare `SFX-VU-STG-01`; sonrası `SFX-KG-TNN-02` ve `SFX-TR-DWN-03`.

## 10. Haber / bilgi grafiği / uyarı

Başlık `SFX-TR-WHO-02` + `SFX-VU-IMP-04`; uyarı `SFX-UY-WRN-01`; acil `SFX-UY-SRN-01`; sansür `SFX-SF-BIP-04`; veri `SFX-SF-DAT-01`.

## 11. Oyun videosu

Puan `SFX-OY-COI-02`; zıplama `SFX-OY-JMP-01`; toplama `SFX-OY-PCK-01`; hasar `SFX-OY-HRM-01`; seviye `SFX-OY-LVL-01`; kayıp `SFX-OY-GOV-01`; patlama `SFX-OY-EXP-02`.

## 12. Geri sayım / etkinlik

`SFX-UY-CNT-01` (3-2-1), arkada `SFX-GN-CLO-01`, sıfırda `SFX-VU-IMP-05`.

## Kurallar

- Bir sahnede aynı anda en fazla 3 efekt katmanı kullan.
- Konuşma olan yerde efektleri konuşmanın -6 dB altında tut.
- Vuruş (VU) seslerinden önce yaklaşık 1 sn boşluk bırak, riser (TR-RSR) varsa vuruşa tam bitir.
- Uzun kuyruklu sesleri (kase, çan, çınlama) hızlı kurguda üst üste bindirme.
