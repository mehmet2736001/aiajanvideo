---
name: karakter-hareketleri
description: 3D Vinil/Clay karakter için insani hareket, duygu, yürüme ve beden dili rejisi. Yürüme (walk/walk_slow), başı iki elle sıkıştırma (clutch_head), göz ovuşturma (rub_eyes), dua (pray_hands), secde (secde) ve hayranlık (look_up_awe) gibi insani aksiyonları kurgular. Kurgu uzmanı senaryo yazarken her sahnenin karakter hareketini belirlemek için kullanır.
---

# Karakter Hareketleri ve İnsani Beden Dili Rejisi (Acting & Kinematics)

Bu beceri; animasyon ve tefekkür videolarında yer alan 3D beyaz vinil karakterin senaryodaki duygu durumuna göre **nasıl davranması gerektiğini** yöneten oyunculuk ve kinematik rehberidir.

Karakter sahnede asla hareketsiz bir kukla gibi durmaz; **senaryo neyi anlatıyorsa bedeniyle o duyguyu yaşar ve eyleme döker.**

---

## 1. İnsani Hareket ve Duygu Durumu Analiz Matrisi

İnsanın içsel psikolojisi ile dışsal bedensel hareketleri arasındaki doğrudan bağ şu kurgu tablosuna göre yönetilir:

| Psikolojik Durum | Sahne Teması | Beden Dili & Fiziksel Eylem | Eylem Kodu (`action`) | Kinematik Detay |
| :--- | :--- | :--- | :--- | :--- |
| **Yolculuk / Arayış** | Sokak, yol, gurbet, ömür | **Dinamik Yürüyüş** | `walk` | Bacaklar $\pm 34^\circ$ salınır, dizler $42^\circ$ bükülür, kollar zıt sallanır, vücut 9px yaylanır, ekranda yol alır. |
| **Dalgınlık / Tefekkür** | Düşünceli yürüyüş, iç muhasebe | **Ağır & Yavaş Yürüyüş** | `walk_slow` | Yavaş adımlar, baş hafif öne eğik, sakin kol salınımı. |
| **Keder / Çaresizlik / Pişmanlık** | Gaflet acısı, geç kalmışlık, iç daralması | **İki Elle Başı Sıkıştırma** | `clutch_head` | İki kol yukarı kalkar, eller şakaklara/başa yapışır, vücut kederle titrer. |
| **Hüzün / Boyun Bükme** | Yalnızlık, acziyet, mahcubiyet | **Boyun Bükme** | `bow_head` | Baş öne $25^\circ$ eğilir, omuzlar düşer, eller iki yanda çaresiz durur. |
| **Uyanış / İdrak** | Sabah gafletinden uyanış, rüya | **Gözleri Ovuşturma** | `rub_eyes` | İki el göz hizasına kalkar, baş hafif döner, doğrulma hissi verilir. |
| **Dehşet / Hakikat Şoku** | Kıyamet alameti, sarsıcı gerçek | **İki Elle Ağzı Kapatma** | `cover_mouth` | İki el dehşetle ağzı kapatır, gözler fal taşı gibi açılır, vücut titrer. |
| **Merak / Yüzleşme** | Perdeyi aralama, kapıyı açma | **Öne Uzanma** | `reach` | Bir kol omuzdan ileri uzanır, el perdeyi/nesneyi aralar, gövde öne yatar. |
| **Hayranlık / Huşu** | Gökyüzü, yıldızlar, kâinat nizamı | **Semaya Bakış & Açık Kollar** | `look_up_awe` | Baş $25^\circ$ semaya kalkar, kollar iki yana hayranlıkla açılır. |
| **Münâcât / Tevekkül** | Yalvarış, affedilme talebi, niyaz | **Semaya Açılan Ellerle Dua** | `pray_hands` | Eller göğüs/yüz hizasında semaya doğru açılır, baş huşuyla yukarı bakar. |
| **Nedâmet / Gözyaşı** | Samimi tövbe, kalp kırıklığı | **Diz Çöküş & Gözyaşı** | `kneel_repentance` | Dizler yere değer, eller göğüste kenetlenir, yanaklardan nur damlaları süzülür. |
| **Nihai Teslimiyet / Vuslat** | Namaz, kulun Allah'a en yakın anı | **Huşu Dolu SECDE** | `secde` | Alın ve eller seccadeye basılıdır, dizler katlıdır, baş üstünde altın Selçuklu nur halesi döner. |
| **Şükür / Kurtuluş** | Aydınlık sabah, felaha eriş | **El Sallama & Tebessüm** | `wave_gratitude` | Sağ kol havaya kalkar, canlı el sallar, yüz güler, keder dağılır. |
| **Sükûnet / Hayatta Olma** | Duraksama, nefes | **Canlı Nefes Alma** | `idle_breathe` | Göğüs ritmik inip kalkar, kollar canlı salınır, gözler kırpılır. |

---

## 2. Kurgu Uzmanı İçin Kurgulama Kuralı

Başyönetmen / Kurgu Uzmanı senaryoyu yazarken **sadece seslendirme metnini yazamaz; her cümlenin arkasındaki karakter hareketini de kurgulamak zorundadır.**

### JSON Formatı (`nexus-video`):
```nexus-video
{
  "title": "Videonun Türkçe Başlığı",
  "slug": "video-slug-metni",
  "voice": "0001",
  "animation_style": "3d_character",
  "lines": [
    "1. sahne metni: Sabah oldu sandın...",
    "2. sahne metni: Perdeyi araladığında...",
    "3. sahne metni: Sokaklara dökülen kalabalıklar...",
    "4. sahne metni: Pişmanlık kor gibi yaktı yüreğini...",
    "5. sahne metni: Gururunu toprağa vurup secdeye var..."
  ],
  "character_actions": [
    "rub_eyes",
    "reach",
    "walk",
    "clutch_head",
    "secde"
  ]
}
```

### Kural:
* `lines` dizisindeki her satır için `character_actions` dizisinde o sahneye karşılık gelen bir eylem kodu yer almalıdır.
* Eğer karakter yolda ilerliyorsa `"walk"`, başını iki eliyle tutuyorsa `"clutch_head"`, secdede ise `"secde"`, dua ediyorsa `"pray_hands"` verilir.
