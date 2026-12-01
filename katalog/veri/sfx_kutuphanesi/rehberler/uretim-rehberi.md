# Üretim rehberi: kanal imzası, yazı belirme ve geri sayım (KN, YZ, RB geri-sayim)

Hepsi ritimsiz, melodisiz ve sözsüzdür. Alt kategori dosyaları: `references/kategori/KN/`, `YZ/` ve `RB/geri-sayim.md`.

## Kanal imzası (KN)

Intro ve outro ailelerinde 01 = kısa (3 sn), 02 = orta (5 sn), 03 = uzun (8 sn). Ses logolarında 01 = 1.5 sn, 02 = 2.5 sn, 03 = 3.5 sn.

| Tür | Aile | Örnek ID |
|---|---|---|
| Intro: Nur introsu | `KIN` | `SFX-KN-KIN-02` |
| Intro: Haşmet introsu | `KIH` | `SFX-KN-KIH-02` |
| Intro: Sabah introsu | `KIB` | `SFX-KN-KIB-02` |
| Intro: Gece introsu | `KIG` | `SFX-KN-KIG-02` |
| Intro: Modern introsu | `KIM` | `SFX-KN-KIM-02` |
| Intro: Çocuk introsu | `KIC` | `SFX-KN-KIC-02` |
| Intro: Altın introsu | `KIA` | `SFX-KN-KIA-02` |
| Intro: Sade intro | `KID` | `SFX-KN-KID-02` |
| Outro: Âmin outrosu | `KOA` | `SFX-KN-KOA-02` |
| Outro: Sönüş outrosu | `KOF` | `SFX-KN-KOF-02` |
| Outro: Işık outrosu | `KOI` | `SFX-KN-KOI-02` |
| Outro: Veda outrosu | `KOV` | `SFX-KN-KOV-02` |
| Outro: Teşekkür outrosu | `KOT` | `SFX-KN-KOT-02` |
| Outro: Sessizlik outrosu | `KOS` | `SFX-KN-KOS-02` |
| Ses logosu A | `SGA` | `SFX-KN-SGA-02` |
| Ses logosu B | `SGB` | `SFX-KN-SGB-02` |
| Ses logosu C | `SGC` | `SFX-KN-SGC-02` |
| Ses logosu D | `SGD` | `SFX-KN-SGD-02` |
| Ses logosu E | `SGE` | `SFX-KN-SGE-02` |
| Ses logosu F | `SGF` | `SFX-KN-SGF-02` |

Kanal kimliği için tek bir intro, bir outro ve bir ses logosu seç ve tüm videolarda tutarlı kullan. Önerilen eşleşmeler: Nur introsu `KIN` + Âmin outrosu `KOA`; Gece introsu `KIG` + Işık outrosu `KOI`; Sade intro `KID` + Sönüş outrosu `KOF`.

## Yazı belirme (YZ)

Harf tıkları (`harf`): cam `LCM`, ahşap `LAH`, nokta `LNK`; her ailede 6 perde (01 en alçak, 06 en parlak). Peş peşe harflerde 4-6 farklı perdeyi rastgele karıştır; aynı perdeyi art arda tekrarlama.
Kelime belirme (`kelime`): cam `WRC`, ışık `WRI`, kalem `WRP`; her ailede 4 varyant (kısa-alçaktan uzun-parlağa).

| An | Ses |
|---|---|
| Arapça harf harf yazılır | `SFX-YZ-LCM-01`..`06` rastgele |
| Türkçe kelime kelime belirir | `SFX-YZ-WRC-02`, `SFX-YZ-WRC-03` sırayla |
| Işıklı kelime vurgusu | `SFX-YZ-WRI-02` |
| Kalemle yazılan kelime | `SFX-YZ-WRP-02` |

## İftar ve imsak geri sayımı (RB / geri-sayim)

Cam tınılı `GSC` ve kase tınılı `GSK`; her ailede 01 = 3 sn, 02 = 5 sn, 03 = 10 sn sayım (saniyede bir adım, sonunda çınlama ve kase).

| An | Ses |
|---|---|
| İftara 10 saniye kala | `SFX-RB-GSC-03` veya `SFX-RB-GSK-03` |
| İmsak/vakit girişine 5 saniye | `SFX-RB-GSC-02` |
| Son 3 saniye | `SFX-RB-GSC-01` |

Sayım bittiği anda vakit girişi atmosferine geç (`SFX-DZ-VGA-02` akşam, `SFX-DZ-VGS-02` sabah). Ezan sesi bu kütüphanede yoktur; gerekiyorsa lisanslı kaydını ekle.


## Nur geçişleri (NU, 50 ses)

10 aile × 5 varyant: 01 = 1.0 sn, 02 = 1.6 sn, 03 = 2.2 sn, 04 = 3.0 sn, 05 = 4.0 sn. Kısa sürümler hızlı kesmede, uzun sürümler yavaş ve ağırbaşlı sahne değişiminde.

| Geçiş | Aile | Örnek ID |
|---|---|---|
| Perde açılışı geçişi | `NTA` | `SFX-NU-NTA-03` |
| Işık huzmesi geçişi | `NTB` | `SFX-NU-NTB-03` |
| Altın süpürme geçişi | `NTC` | `SFX-NU-NTC-03` |
| Altın çizgi ve parıltı geçişi | `NTD` | `SFX-NU-NTD-03` |
| Hava ve çınlama geçişi | `NTE` | `SFX-NU-NTE-03` |
| Yıldız geçişi | `NTY` | `SFX-NU-NTY-03` |
| Işık dalgası geçişi | `NTG` | `SFX-NU-NTG-03` |
| Altın toz geçişi | `NTH` | `SFX-NU-NTH-03` |
| Hilal geçişi | `NTI` | `SFX-NU-NTI-03` |
| Kase geçişi | `NTJ` | `SFX-NU-NTJ-03` |

Aynı videoda geçiş seslerini tekrar etmemek için farklı aileleri sırayla kullan (ör. `NTA` → `NTB` → `NTE`). Sert kesmeli hızlı kurguda `-01` veya `-02`, ayetten ayete yavaş geçişte `-04` veya `-05` seç.

## Ek varyantlar (ikinci dilim)

Şu ailelere de sona yeni varyantlar eklendi (eski ID'ler aynı): BS-ZBD (+4), DZ-AYS (+3), TN-DNG (+4), TR-WHO (+6), UI-CLK (+4), UI-POP (+4), VU-IMP (+3), NU-GDT (+3), IS-CLS (+3), IS-NFS (+3).

## Uzun zeminler (UZ, 16 ses)

Her ailede 01 = 30 sn, 02 = 60 sn dikişsiz döngü. Zeminler akor geçişleriyle zamanla evrilir ve seyrek parıltı/kase/kıvılcım olayları içerir; bu yüzden 4-5 sn'lik kısa döngüler gibi tekrarı hissettirmez. Süre videodan kısaysa baştan döngüle.

| Atmosfer | Aile | Örnek ID | Ne için |
|---|---|---|---|
| Huzur | `ZHZ` | `SFX-UZ-ZHZ-02` | Genel, sakin uzun anlatım |
| Nur | `ZNR` | `SFX-UZ-ZNR-02` | Işıklı, kutsal uzun okuma |
| Huşu | `ZHS` | `SFX-UZ-ZHS-02` | Ciddi, derin anlatım |
| Gece | `ZGC` | `SFX-UZ-ZGC-02` | Teheccüd, gece duası |
| Yağmur | `ZYG` | `SFX-UZ-ZYG-02` | Hüzünlü, rahmet temalı |
| Dere | `ZDR` | `SFX-UZ-ZDR-02` | Doğa ve huzur |
| Cami | `ZCM` | `SFX-UZ-ZCM-02` | Cami içi sahneler |
| Cennet | `ZCN` | `SFX-UZ-ZCN-02` | Cennet ve müjde anlatımı |

Önerilen seviye -32 ile -24 dB; okuma varsa daha da kısık tut. Tüm döngülerde kenar fade'i yoktur, dikişsizlik çapraz geçişle sağlanır.

## Mevcut ailelere eklenen varyantlar

Aşağıdaki ailelere yeni varyantlar sona eklendi (eski ID'ler aynı): NU-TCK, TN-GLS, NU-SHM, TN-BWL, TN-CHM, NU-PEN, IS-KRT, IS-HSH, IS-AMN, NU-SFT, NU-LRS, NU-SPK, NU-PAD, TR-AIR. Yeni varyantlar aile listesinde `-NN` sırasının sonunda yer alır.

## Kurallar

- Bir anda en fazla 3 katman.
- Anlatım varsa efektleri en az 8 dB altında tut.
- Harf ve kelime seslerini çok kısık tut; her harfte tekrar ettikleri için sesi yorabilirler.
