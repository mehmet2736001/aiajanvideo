# 05 — YÖNETMELİK: Saf & Sade Web Stüdyosu Arayüzü (`web/`)

> **Seviye 3 (Arayüz):** Bu belge FastAPI sunucusunun (`web/server.py`) ve tek sayfalık arayüzün (`web/index.html`) sade, Zen odaklı sözleşmesini tanımlar.

---

## 1. Arayüz Tasarım İlkeleri
1. **Sıfır Ölü Kontrol:** Hanefî %100 figürsüzlük kilidi arka uçta zaten değişmez olduğu için, ayarlar modalında devre dışı kalmış *"Karakter & Görsel Yükle"* sekmesi gösterilmez. Yerine salt bilgi veren temiz bir **`HANEFÎ %100 FİGÜRSÜZ KİLİT`** rozeti bulunur.
2. **Temiz Giriş Deneyimi:** Sağda/solda kafa karıştıran sahte mod karmaşası olmadan doğrudan senaryo fikri yazma, üslup/ses seçme, önizleme ve tek tık üretim sunulur.
3. **4 Saf Ayar Sekmesi (`web/index.html`):**
   - **Ses Stüdyosu (`voices`):** `#0069 (10kalp)` kilitli profil vurgusu + arama + tempo/model/bulut TTS ayarı.
   - **Üslup & Meâl (`styles`):** Konuşma üslubu seçici/ekleyici + Turso 5+1 varsayılan meâl seçici (`diyanet_vakfi`, `kuran_yolu`, `hayrat_nesriyat`, `omer_nasuhi`, `suleyman_ates`, `elmalili`).
   - **Katalog & Miks (`katalog`):** FTS5 varlık arama, tek tık Turso 5+1 meâl karşılaştırmalı reçete, Storyboard ön izleme ve 3-katmanlı melodisiz SFX miks sürgüleri.
   - **Kanunlar (`rules`):** Anlık yasaklı kelime / terim ikamesi (`tanrı -> ilâh`) + genel editoryal kural ekleme/silme (`yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md` anında güncellenir) + değişmez Anayasa kilitleri görüntüleme.

---

## 2. Statik Dosya & API Sunum Sözleşmesi (`web/server.py`)
- **`/public`** → Salt okunur çekirdek varlıklar (`fonts/`, `sfx/`, `assets/`).
- **`/cache/projeler`** → Üretilen videolar (`<slug>/<slug>.mp4`), 48 karelik panolar (`<slug>/pano.jpg`), sesler (`<slug>/ses.wav`).
- **`/cache/uploads`** → Kullanıcı tarafından yüklenen özel ses dosyaları.
- API'ler her zaman XSS güvenli işlenir (`_escHtml()`, `_sanitizeMarkdownHtml()`), CORS yalnızca `localhost` / `127.0.0.1` ile sınırlıdır ve `brain/studio_rules.json` değişiklikleri yeniden başlatma gerektirmeden yansır.
