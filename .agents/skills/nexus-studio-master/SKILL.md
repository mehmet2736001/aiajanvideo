---
name: nexus-studio-master
description: NEXUS AI Video Studio'nun tam mimari, geliştirme, katalog, Turso 5+1 meâl ve Web Stüdyosu ana rehberi. Projeyi ZIP'ten devralan yapay zekâ ajanları veya yeni özellik geliştiren mühendisler tüm modül haritasını, kırmızı çizgileri ve doğrulama kapılarını bu skill üzerinden uygular.
---

# NEXUS AI Video Studio — Ana Sistem & Geliştirme Becerisi

Bu projede bir kod değişikliği yapmadan, yeni özellik eklemeden veya video üretimi başlatmadan önce mutlaka şu hiyerarşiyi kontrol et:
1. `00_ONCE_BUNU_OKU.md` (Anasayfa & temiz klasör haritası)
2. `yol_haritasi/01_ANAYASA_DEGISMEZ_KURALLAR.md` & `02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md` + `brain/studio_rules.json`
3. `yol_haritasi/03..06_*.md` (Yönetmelikler) ve `katalog/KULLANIM_KILAVUZU.md`

## 1. Sistem Haritası

| Katman | Temel Dosyalar | Sorumluluk |
|---|---|---|
| Canlı Kurallar | `core/studio_rules.py`, `katalog/araclar/kurallar.py`, `brain/studio_rules.json`, `yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md` | Yasaklı kelimeler/ikameler + genel editoryal kuralların anlık diske yazımı ve mtime üzerinden sıfır gecikmeli uygulanması |
| Âyet & Meâl | `core/quran_verse_service.py`, `core/tefsir_fihrist_service.py` | Canlı Turso (`words`, `translations`, `tafsirs`) + yerel SQLite fihrist (`kuran_master_fihrist_v2.db`); 6 meâl (`diyanet_vakfi` #1, `kuran_yolu`, `hayrat_nesriyat`, `omer_nasuhi`, `suleyman_ates`, `elmalili`) |
| Ses & Whisper | `core/voice_pipeline.py`, `core/turso_client.py` | Kilitli `#0069 (10kalp · deneme_77 · VA1-D2D65CDC)` 24 kHz WAV sentezi + `faster-whisper` kelime zamanları |
| Akıllı Katalog & SFX | `core/katalog_service.py`, `core/sfx_library_service.py`, `core/sfx_mixer_service.py`, `katalog/veri/nexus_katalog.db` | 2.749 varlık (`478` BG, `150` anim, `75` text, `36` transition, `28` particle, `24` camera, `5` üslup, `1.953` CC0 SFX); 8 zorunlu kural |
| Sahne & Kurgu | `core/orchestrator.py`, `core/scene_composer.py`, `core/cinema_storyboard.py` | 5 Perdeli Film Arkı, `renderer_ailesi` tekrarsız seçimi, 3 katmanlı melodisiz SFX miksi (`cinema_sfx_bed.wav`), `cache/projeler/<slug>/props.json` + Remotion `--public-dir` geçici sahneleme |
| Web & Başyönetmen | `web/server.py`, `web/index.html`, `core/director_brain.py` | FastAPI + saf Web Stüdyosu (`http://127.0.0.1:8000`), canlı sohbet, Katalog & Miks, Meâl & Kanunlar paneli (`/cache/projeler/` sunumu) |
| Remotion Render | `src/templates/TefekkurVideo.tsx`, `src/fonts.ts`, `src/components/AyetEndRosette.tsx`, `src/templates/animations/` | `1080x1920` 30 FPS dikey render; `Zakirun-Regular.ttf` Arapça hat ve `AyetEndRosette` âyet sonu gülü |
| Kalite Denetçisi | `core/vision_critic.py` | 48 karelik `cache/projeler/<slug>/pano.jpg` kontrat denetimi (boş/donmuş kare = 0, kontrast) |

## 2. Değişmez Çekirdek Kilitler

- `%100` Hanefî fıkhı figürsüzlük kilidi (`ONLY_HANEFI_FIGURELESS`): sıfır insan/yüz/el/canlı/yapay karakter.
- Varsayılan melodisiz/enstrümansız CC0 SFX (`NO_MELODIC_DEFAULT`: 1.864 ses, maks 3 katman, `-8 dB` konuşma ducking, `-0.9 dBFS` tavan).
- Kilitli `#0069 (10kalp · deneme_77)` ses profili asla bozulmaz.
- Arapça Kur'ân metinlerinde `Zakirun-Regular.ttf` (`ZAKIRUN_ARABIC_FONT`) ve `<AyetEndRosette />` / `drawAyetEndRosette2D` kullanılır.
- Saf ana uygulama ve `cache/` izolasyonu (`CLEAN_PUBLIC_AND_CACHE_ISOLATION`): `public/` yalnız `fonts/`, `sfx/`, `assets/` içerir; tüm çıktılar `cache/` altındadır.

## 3. Uygulamayı Geliştirme Adımları

1. Görsel dünya (`bg_*`), metin motoru (`txt_*`) veya SFX varlığı eklendiğinde:
   - Görsel varlıklar `src/templates/animations/` + `core/visual_skills_library.py` veya `core/text_skills_library.py` içinde tanımlanır.
   - Yeni eklentiler sonrası kataloğu güncelleyin: `python katalog/araclar/katalog_olustur.py`
2. Web/API değişikliğinde `web/server.py` Pydantic şemaları ile `web/index.html` DOM/JS sözleşmelerini senkronize tutun; tüm kullanıcı girdilerini `_escHtml()` / `_sanitizeMarkdownHtml()` ile temizleyin.
3. Hiçbir değişiklik sonrası şu 4 kapı geçilmeden iş tamamlanmış sayılmaz:
   - `python katalog/araclar/dogrula.py`
   - `python -m ruff check core web katalog/araclar tests --select F,E722,ASYNC230`
   - `python -m pytest -q`
   - `npx tsc --noEmit -p tsconfig.json`
