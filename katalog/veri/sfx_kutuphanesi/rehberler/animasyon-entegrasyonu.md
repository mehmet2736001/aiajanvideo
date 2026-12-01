# Animasyon hattı entegrasyonu (render_video.py ile)

`mix_from_log.py`, animasyon-skills içindeki `make_sounds.py` / `make_sounds_nur.py` yerine kullanılabilen bir ses şeridi üreticisidir. Aynı komut satırını kabul eder ve aynı olay günlüğünü okur; ancak sesleri sentezlemek yerine bu kütüphanedeki hazır, yüksek kaliteli sesleri yerleştirir.

## Kullanım

```bash
python3 scripts/mix_from_log.py --log video_olaylar.json --total 17.1 --out ./cikti
# → cikti/render_mix.wav  (44.1 kHz mono, son 0.8 sn fade-out, tepe -0.9 dBFS)
```

`render_video.py` ile otomatik: `--audio-script <bu-skill>/scripts/mix_from_log.py`. Profil günlükteki olay adlarından otomatik seçilir; elle vermek için `--profil sablon1|sablon2` veya `SFX_PROFIL` ortam değişkeni. Gereksinim: Python 3, numpy, ffmpeg.

## Desteklenen günlük biçimleri

- `render_video.py` günlüğü: `[{"e": "tick", "t": 1.2, "g": 1.0}, ...]`
- `timeline.json`: `{"toplam_sn": 14.2, "olaylar": [{"t": 1.2, "event": "tus"}, ...]}` (Türkçe olay adları takma adlarla eşlenir)

## Olay eşlemesi (`references/olay-esleme.json`)

| Profil | Olay | Ses |
|---|---|---|
| sablon1 (şimşek + daktilo) | `key` / `tus` | `SFX-UI-KEY-01..05` rastgele |
| | `space` / `bosluk` | `SFX-UI-KEY-06` |
| | `ding` | `SFX-TN-DNG-03` |
| | `chime` | `SFX-TN-CHM-04` (g ile ölçeklenir) |
| | `thunder` | `SFX-DG-THN-02` (g ile ölçeklenir) |
| | `crackle` | `SFX-DG-ZPC-01` |
| | `zap` | `SFX-SF-ZAP-01` |
| | `whoosh` | `SFX-TR-WHO-05` |
| | `hum` | `SFX-SF-HUM-01` |
| | `drone_start`/`drone_stop` | `SFX-DG-STO-02` döngüsü (3 sn fade-in) |
| sablon2 (nur) | `swell` | `SFX-NU-PAD-02` |
| | `shimmer` | `SFX-NU-SHM-02` |
| | `pen` (g = süre) | `SFX-NU-PEN-01..04`, süreye en yakın |
| | `bowl` | `SFX-TN-BWL-03` |
| | `tick` / `kelime` | `SFX-NU-TCK-02,01,03,04` sırayla |
| | `rise` | `SFX-NU-LRS-03` |
| | `whoosh` | `SFX-NU-SFT-02` |
| | `chime` | `SFX-TN-CHM-04` |
| | `drone_start`/`drone_stop` | `SFX-BS-ZBD-04` döngüsü |

Başka bir ses kullanmak için `olay-esleme.json` içindeki `ids` listesini değiştir; yeni olay eklemek için profile yeni anahtar yaz (`ids`, `hedef_tepe_db`, istersen `mod`: `rotate`, `random`, `yakin_sure`). `hedef_tepe_db`, sesin miksteki tepe hedefidir; mikser her sesi bu seviyeye getirir ve sonda tüm şeridi -0.9 dBFS tepeye normalize eder.

## Doğrulama

14.2 sn'lik gerçek `timeline.json` (120 olay) ve 12.5 sn'lik bir nur günlüğü (drone, kalem, kelime tıkları dahil) ile denendi: süre doğru, tepe -0.9 dBFS, kuyruk fade-out ile kapanıyor. Sesin kendisini dinleyemediğim için kulakla senkron kontrolü yapılmadı; ilk videoda kendin dinleyip `hedef_tepe_db` değerlerini ince ayarlaman gerekebilir.
