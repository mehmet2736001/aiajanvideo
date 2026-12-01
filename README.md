# NEXUS AI Video Studio

Türkçe, **1080×1920 (9:16, 30 FPS)** %100 Hanefî fıkhına uygun (figürsüz) İslâmî tefekkür, sûre/âyet ve Siyer kısa video üretim stüdyosu + modüler geliştirme platformu.

> **Başlangıç Kılavuzu (Anasayfa):** Lütfen ilk olarak [`00_ONCE_BUNU_OKU.md`](00_ONCE_BUNU_OKU.md) dosyasını açın.
> Tüm sabit kurallar, canlı terminoloji ikameleri (`brain/studio_rules.json`), video üretim reçeteleri ve ZIP teslim protokolü **Anayasa → Kanunlar → Yönetmelikler** hiyerarşisiyle [`yol_haritasi/`](yol_haritasi/) klasöründedir.

## Hızlı Çalıştırma

```powershell
# 1. Web Stüdyosu (http://127.0.0.1:8000 | Windows: BASLAT.bat)
python -m web.server

# 2. Canlı Kural / Yasaklı Kelime Güncelleme (anında etki)
python katalog/araclar/kurallar.py ikame-ekle "tanrı" "ilâh"

# 3. Katalog & Âyet Sorgusu
python katalog/araclar/sorgula.py "Zümer 53"

# 4. Tam Doğrulama
python katalog/araclar/dogrula.py
python -m ruff check core web katalog/araclar tests --select F,E722,ASYNC230
python -m pytest -q
npx tsc --noEmit -p tsconfig.json
```

Kurulum ve örnek yapılandırma dosyaları için bkz: [`yol_haritasi/06_ZIP_PAKETLEME_VE_TESLIM.md`](yol_haritasi/06_ZIP_PAKETLEME_VE_TESLIM.md) & [`yol_haritasi/ornek_yapilandirma/`](yol_haritasi/ornek_yapilandirma/).
