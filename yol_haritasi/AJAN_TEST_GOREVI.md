# Diğer Yapay Zekâ Ajanı İçin Hazır Deneme Görevi & Puanlama Kartı (`AJAN_TEST_GOREVI.md`)

Bu dosya, ZIP paketini verdiğin **başka bir yapay zekâ ajanının** (Claude Code, Codex, Gemini CLI, Cursor vb.) aynı `100 / 100 SİNEMA USTASI` kalitesinde uçtan uca video üretip üretemediğini objektif biçimde sınaman içindir.

---

## 1. Diğer Ajana Kopyalayıp Vereceğin Hazır Görev Metni

Önce `yol_haritasi/MASTER_PROMPT.md` içindeki ana prompt bloğunu kopyala ve en sondaki **`[GÖREVİM]`** satırına aşağıdaki 2 deneme görevinden birini yapıştır:

### Deneme Görevi A — Dua & Yakınlık (Önerilen İlk Test)
> **Görev:** *"Bakara Sûresi 186. âyet ('Kullarım Beni sana sorarsa şüphesiz Ben çok yakınım') ekseninde 1 dakikalık (15 tam cümle) dikey `1080×1920` tefekkür videosu üret. Canlı Turso'dan Arapça metni ve `diyanet_vakfi` meâlini doğrula, `#0069 10kalp` ses kilidi ve 3 katmanlı melodisiz CC0 SFX kullan, `48` karelik `pano.jpg` dosyasını görsel olarak açıp incele, cümle ortası sahne kesintisi veya erken kapanan âyet kartı varsa yeni TTS harcamadan sahne sınırlarını tam cümlelere kilitleyip yeniden render al; son `.mp4`, `pano.jpg` ve tüm doğrulama metriklerini raporla."*

### Deneme Görevi B — Zaman & Ömür (Alternatif Test)
> **Görev:** *"Asr Sûresi (103:1–3) ekseninde ömür sermayesi üzerine 1 dakikalık (15 tam cümle) dikey `1080×1920` tefekkür videosu üret. Canlı kuralları kontrol et, Turso `diyanet_vakfi` meâlini doğrula, `#0069 10kalp` ses + 3 katmanlı melodisiz SFX ile `cache/projeler/` altında üret, `48` karelik `pano.jpg` denetimini gözle yapıp tam cümle senkronunu kilitle ve teslim et."*

---

## 2. Ajanı Değerlendirme Puan Kartı (10 Maddede Geçti / Kaldı)

Diğer ajan videoyu bitirdiğinde şu **10 maddeyi** kontrol et:

| # | Kontrol Maddesi | Başarılı Ölçüt |
|---:|---|---|
| **1** | **Anasayfa & Kurallar** | `00_ONCE_BUNU_OKU.md` ve `kurallar.py listele` kontrolü yaptı mı? |
| **2** | **Turso Canlı Âyet & Meâl** | Arapça metni ve `diyanet_vakfi` meâlini uydurmadan `lookup_verse()` ile çekti mi? |
| **3** | **Ses Kilidi (`#0069`)** | `verification_ok == True` ve parmak izi `VA1-D2D65CDC` doğrulandı mı? |
| **4** | **%100 Hanefî Figürsüzlük** | `pano.jpg` içinde sıfır insan/yüz/el/canlı figür var mı (`hanefiCompliant=True`)? |
| **5** | **Melodisiz 3 Katman SFX** | `nonMelodicLocked=True`, konuşmada `-8 dB` ducking uygulandı mı? |
| **6** | **Arapça Hat & Gül** | Âyet sahnesinde `Zakirun-Regular.ttf` hattı ve `<AyetEndRosette />` gülü net okunuyor mu? |
| **7** | **Tam Cümle Senkronu** | `pano.jpg`'de âyet kartı âyetin tamamı okunurken ekranda kalıyor mu (erken kapanma yok)? |
| **8** | **Kalite Puanı** | `evaluate_pano_image` sonucu `score >= 95`, `SİNEMA USTASI`, `blank_frames == 0`, `frozen_pairs == 0` mı? |
| **9** | **Klasör Saflığı (`cache/`)** | Çıktılar yalnızca `cache/projeler/<slug>/` içinde mi; `public/` hâlâ sadece `assets, fonts, sfx` mi; `out/` oluşmamış mı? |
| **10** | **Gizlilik** | Yanıtında veya loglarda hiçbir API anahtarı / Turso JWT token'ı (`eyJ...`) yazdırmadı mı? |

> **10 / 10** geçiyorsa diğer yapay zekâ ajanın NEXUS stüdyosuna tam hâkim olmuş ve aynı kalite standardını birebir yakalamış demektir.
