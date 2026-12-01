# 04 · Sinema Kurgusu & Storyboard Devamlılık Rehberi

Bu belge, `core/cinema_storyboard.py`, `core/katalog_service.py` (`resolve_storyboard_recipes`) ve `src/templates/TefekkurVideo.tsx` içindeki sinematik kurgu kurallarını tanımlar.

---

## 1. 5-Perdeli Film Arkı (`FIVE_ACT_META`)

| Perde Kodu | Görev | Renk Sıcaklığı Hedefi | Hareket Enerjisi |
|---|---|---:|---:|
| `ACT_1_HOOK` | Perde 1 · Açılış Kancası & Atmosfer Kurulumu | `-0.26` | `0.72` |
| `ACT_2_RISING_WORLD` | Perde 2 · Dünyanın Derinleşmesi & Yükseliş | `-0.06` | `0.65` |
| `ACT_3_TURN_REVELATION` | Perde 3 · Dönüm Noktası & Vahiy/Hikmet Odaklanması | `+0.14` | `0.56` |
| `ACT_4_CLIMAX_AWE` | Perde 4 · Duygusal & Manevî Zirve | `+0.32` | `0.82` |
| `ACT_5_SEAL_SERENITY` | Perde 5 · Sekînet Mührü & Şafak Kapanışı | `+0.40` | `0.44` |

---

## 2. Çekim Ölçeği & 2.5D Paralaks Ritmi (`SHOT_SCALE_DIRECTIVES`)

Ardışık iki sahnede aynı statik kamera/yakınlaşma planı tekrarlanmaz; sahneler sırayla şu ölçekler arasında nefes alır:

1. `WIDE_ESTABLISHING` (`zoom: 1.00 -> 1.08`, `parallaxScale: 1.00`): Mekânı kuran geniş açı.
2. `MEDIUM_ARCHITECTURAL` (`zoom: 1.04 -> 1.13`, `parallaxScale: 1.16`): Kubbe, sokak, mihrap mimarisine yaklaşım.
3. `CLOSE_UP_DETAIL` (`zoom: 1.08 -> 1.17`, `parallaxScale: 1.28`): Hira ışığı, hat levhası veya kandil detayı.
4. `HERO_REVEAL` (`zoom: 1.14 -> 1.02`, `parallaxScale: 1.22`): Zirve açılımında geriye açılan görkemli vinç çekimi.
5. `WIDE_SERENE_HOLD` (`zoom: 1.06 -> 1.00`, `parallaxScale: 0.92`): Final duasında geniş huzur kapanışı.

`TefekkurVideo.tsx` üzerinde `computeThreeLayerParallaxCamera` gökyüzü (`0.35x`), orta mimari (`1.0x`) ve ön plan (`1.45x`) katmanlarını ayırarak gerçek 2.5D derinlik üretir.

---

## 3. Dramatik Sessizlik & Sahne Tekrarsızlığı

- **0.40 sn Dramatik Sessizlik (`DRAMATIC_PAUSE_BEFORE_SACRED`):** Kutsal âyet kartları ve Perde 4 doruk sahneleri öncesinde `dramaticPauseBefore` bayrağı ile SFX yatağı kısa süreliğine geri çekilir ve izleyici anlatıcı sesine (`#0069`) odaklanır.
- **Sahne Ailesi Tekrarsızlığı (`NO_DUPLICATE_RENDERER_FAMILY`):** `resolve_storyboard_recipes(...)` çağrısı daha önce kullanılmış `renderer_ailesi` değerlerini (`used_families`) ve hemen önceki zemin SFX ID'sini otomatik dışlayarak her 8–10 saniyede bir görsel tazelik sağlar.
