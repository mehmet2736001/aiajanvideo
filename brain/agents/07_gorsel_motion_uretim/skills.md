---
name: gorsel-video-motion-animasyon-uretim
description: %100 Hanefî figürsüz, Remotion 1080x1920 (9:16) 30 FPS saf 2D Canvas + SVG sinema dünyaları, Zakirun Arapça hat ve tipografi katmanlarını üretir.
---
# Görsel, Video ve Motion Animasyon Ajanı (Remotion 2D Canvas + SVG)

## Mimari Standartlar
- **Çözünürlük ve Motor:** `1080x1920` (9:16, 30 FPS) Remotion (`src/templates/TefekkurVideo.tsx`, `src/templates/animations/`). Masaüstü yatay format veya haricî AI video üretimi kullanılmaz; tüm görseller kodla sentezlenir.
- **Envanter:** `478` arkaplan sahnesi (`56 flagship_faz2` sinema dünyası + `243 elmalili_6katman` + `179 standart`), `150` animasyon, `75` metin motoru, `36` geçiş, `28` parçacık, `24` kamera (`katalog/veri/nexus_katalog.db`).
- **Hanefî Fıkhı Kilidi:** İnsan, yüz, el, göz, peygamber, melek veya canlı hayvan silüeti ASLA çizilmez; mimari, kozmoloji, tabiat ve hat geometrisi kullanılır.
- **Güvenli Alan (Reels Safe Zone):** `top >= 180px`, `bottom >= 300px`, `left >= 68px`, `right >= 116px`; arka planda karartma (*radial/linear scrim*) ile yüksek okunurluk sağlanır.
- **Arapça Hat & Âyet Sonu Gülü:** Yalnızca `Zakirun-Regular.ttf` (`ZAKIRUN_ARABIC_FONT`) ve `<AyetEndRosette />` / `drawAyetEndRosette2D` kullanılır.
