---
name: nexus-live-rules
description: Kullanıcı "videolarda asla X kelimesini kullanma, Y kullan" dediğinde veya genel bir üslup/fıkıh/prodüksiyon kuralı eklediğinde brain/studio_rules.json, yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md ve canlı boru hattını anlık güncelleyen kural ve terminoloji yönetimi becerisi.
---

# NEXUS Canlı Kural ve Terminoloji Güncelleme Becerisi

Kullanıcı stüdyo kurallarında, kelime tercihlerinde veya itikat/üslup ilkelerinde kalıcı bir değişiklik istediğinde (örneğin *"Bundan sonra videolarda asla 'tanrı' kelimesini kullanma, yerine 'ilâh' kullan"*) **yalnızca sohbet yanıtı verip bırakma — değişikliği diske anında işle**.

## 1. Hızlı Güncelleme (Tek Komut)

### Yasaklı Kelime / İkame Ekleme
```powershell
python katalog/araclar/kurallar.py ikame-ekle "tanrı" "ilâh" --not "Kullanıcı terminoloji tercihi"
```
- Varsayılan olarak hem tam kelimeyi hem Türkçe çekimli hâllerini (`Tanrı` -> `İlâh`, `tanrıya` -> `ilâha`, `tanrıyı` -> `ilâhı`, `tanrı'nın` -> `ilâh'ın`, `TANRI` -> `İLÂH`) büyük/küçük harf duyarıyla değiştirir; `"tanrıça"` gibi alakasız türevleri bozmaz.
- Yalnızca anlatım satırlarına uygulayıp Kur'ân meâline dokunmamak gerekiyorsa `--meale-uygulama` bayrağı eklenir.
- Alt dize eşleşmesi gerekiyorsa `--alt-dize` bayrağı eklenir.

### Yasaklı Kelime / İkame Silme
```powershell
python katalog/araclar/kurallar.py ikame-sil "tanrı"
```

### Genel Kural Ekleme veya Silme
```powershell
python katalog/araclar/kurallar.py kural-ekle "Kısa sahne kapanışlarında dua ifadesi yer alsın." --baslik "Dua Kapanışı" --kategori "Kurgu"
python katalog/araclar/kurallar.py kural-sil "<rule_id>"
```

### Aktif Kuralları Listeleme / Eşitleme
```powershell
python katalog/araclar/kurallar.py listele
python katalog/araclar/kurallar.py esitle
```

## 2. Anlık Etki Zinciri (Nereye Yansır?)

`kurallar.py` veya Web Stüdyosu (**Kurallar** sekmesi) ya da `/api/rules/*` uç noktaları çağrıldığı anda:
1. **`brain/studio_rules.json`** atomik olarak güncellenir.
2. **`yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md`** otomatik yeniden üretilir; böylece sonraki herhangi bir AI ajanı kuralları ilk bakışta görür.
3. **`core/director_brain.py`** her sohbet turunda `build_rules_prompt_block()` çağırıp güncel kuralları Gemini istemine koyar ve taslakta yakalarsa otomatik düzeltir.
4. **`core/quran_verse_service.py`** LRU önbelleğini bayatlatmadan dönen `mealler`, `primaryMeal`, `tursoMeal*`, `tefsirSummary` ve kelime Türkçe anlamlarını anında süzer.
5. **`core/orchestrator.py`** `title`, `lines` (TTS seslendirme metni dâhil) ve sahne başlıklarını render öncesi süzgeçten geçirir.

## 3. Doğrulama

Kural güncellendikten sonra çalıştır:
```powershell
python katalog/araclar/kurallar.py listele
python -m pytest tests/test_studio_rules.py -q
```
