# Stem ve stereo rehberi (ST ve GS kategorileri)

## Stem setleri (ST, 48 ses)

Besmele açılışlarının katmanlara ayrılmış kayıpsız (FLAC) sürümleridir. Her stil için tüm stemler **aynı uzunlukta ve senkrondur**: hepsini zaman çizelgesinde aynı başlangıç noktasına koyup **0 dB'de** topladığında tam açılış çıkar (toplam tepe yaklaşık -1.5 dBFS, kırpma yok). Her stem kendi göreli seviyesini taşır; bu yüzden stemlerin fader'ını sıfırda bırak ve yalnızca bir katmanı kısmak/çıkarmak istediğinde değiştir.

Kullanım fikirleri: kaseyi çıkar ve yalnızca pad ile parıltıyı kullan; parıltıyı kelimelerin belirişiyle eşleşecek şekilde ayrı zamanla; huşu vuruşunu ayet kartından hemen önce yerleştir.

| Stil | Aile | Stemler (ID → katman) |
|---|---|---|
| Nur açılışı | `XNU` | `SFX-ST-XNU-01` pad; `SFX-ST-XNU-02` kase; `SFX-ST-XNU-03` parıltı; `SFX-ST-XNU-04` altın toz |
| Huşu açılışı | `XHU` | `SFX-ST-XHU-01` pad; `SFX-ST-XHU-02` huşu vuruşu; `SFX-ST-XHU-03` kase |
| Sabah açılışı | `XSB` | `SFX-ST-XSB-01` pad; `SFX-ST-XSB-02` parıltı; `SFX-ST-XSB-03` ışık huzmesi |
| Gece açılışı | `XGE` | `SFX-ST-XGE-01` pad; `SFX-ST-XGE-02` yıldızlar; `SFX-ST-XGE-03` kase |
| Haşmet açılışı | `XHS` | `SFX-ST-XHS-01` pad; `SFX-ST-XHS-02` huşu vuruşu; `SFX-ST-XHS-03` kase; `SFX-ST-XHS-04` ışık huzmesi |
| Işık huzmeli açılış | `XIS` | `SFX-ST-XIS-01` ışık huzmesi; `SFX-ST-XIS-02` pad; `SFX-ST-XIS-03` kase; `SFX-ST-XIS-04` parıltı |
| Yıldızlı açılış | `XYI` | `SFX-ST-XYI-01` yıldızlar; `SFX-ST-XYI-02` pad; `SFX-ST-XYI-03` kase |
| Kandil açılışı | `XKA` | `SFX-ST-XKA-01` alev; `SFX-ST-XKA-02` pad; `SFX-ST-XKA-03` çınlama; `SFX-ST-XKA-04` altın toz |
| Sade açılış | `XSA` | `SFX-ST-XSA-01` pad; `SFX-ST-XSA-02` çınlama |
| Mihrap kemer açılışı | `XMI` | `SFX-ST-XMI-01` altın çizgi; `SFX-ST-XMI-02` yükselen ışık; `SFX-ST-XMI-03` kase; `SFX-ST-XMI-04` parıltı |
| Altın açılış | `XAL` | `SFX-ST-XAL-01` altın çizgi; `SFX-ST-XAL-02` pad; `SFX-ST-XAL-03` altın toz; `SFX-ST-XAL-04` kase |
| Zümrüt açılış | `XZU` | `SFX-ST-XZU-01` pad; `SFX-ST-XZU-02` dere; `SFX-ST-XZU-03` parıltı; `SFX-ST-XZU-04` çınlama |
| Cennet açılışı | `XCE` | `SFX-ST-XCE-01` cennet zemini; `SFX-ST-XCE-02` çınlama; `SFX-ST-XCE-03` parıltı |
| Kutsal sessizlik açılışı | `XSE` | `SFX-ST-XSE-01` derin zemin; `SFX-ST-XSE-02` pad; `SFX-ST-XSE-03` kase |

Stemler 5.5 sn'lik **orta** açılış sürümüne karşılık gelir; tam hâli için `SFX-BS-<aile>-02` kullanılır. Kısa ve uzun sürümlerin stemleri yoktur.

## Geniş (stereo) sesler (GS, 8 ses)

Mono kütüphanenin seçili sesleri, faz dağıtımıyla genişletilmiş stereo sürümleriyle. **Mono uyumludur**: stereo dosyayı mono'ya indirince (L+R) orijinal mono ses elde edilir; mono hoparlörde/telefonda ses incelmez. Dosyalar FLAC stereodur (boyutları mono'nun yaklaşık iki katı).

| Ses | ID | Süre |
|---|---|---|
| Nur açılışı (stereo) | `SFX-GS-GNO-01` | 5.5 sn |
| Haşmet açılışı (stereo) | `SFX-GS-GHO-01` | 5.5 sn |
| Cennet açılışı (stereo) | `SFX-GS-GCO-01` | 5.5 sn |
| Işık huzmeli açılış (stereo) | `SFX-GS-GIO-01` | 5.5 sn |
| Nur zemini (stereo, döngü) | `SFX-GS-GBN-01` | 30 sn |
| Huşu zemini (stereo, döngü) | `SFX-GS-GBH-01` | 30 sn |
| Cennet zemini (stereo, döngü) | `SFX-GS-GBC-01` | 30 sn |
| Cami zemini (stereo, döngü) | `SFX-GS-GBU-01` | 30 sn |

Stereo çıkış veren videolarda geniş atmosfer için seç; mono çıkışlı mecralarda (ör. bazı telefon hoparlörleri) mono karşılıklarını (BS ve UZ kategorileri) kullan.

## 24-bit ana kayıt seçeneği

Varsayılan kayıtlar 16-bit'tir (TPDF dither'lı). Tüm kütüphaneyi (veya yalnızca FLAC olanları) 24-bit FLAC ana kayıt olarak üretmek için: `python scripts/build_library.py --bits 24`. 24-bit yalnızca FLAC çıktısında etkilidir (MP3'lerde fark etmez); dosyalar yaklaşık %50 büyür. Üretim birkaç dakika sürer; yarıda kalırsa `SFX_CACHE` ile devam eder (SKILL.md).

## Kurallar

- Stemleri tek başına kullanma; bir stem tek katmandır.
- Aynı stilin stemlerini karıştırırken başka stilin stemleriyle birleştirme; senkron ve seviye yalnızca aynı stilde garantilidir.
- Bir anda en fazla 3 efekt katmanı kuralı stemler için geçerli değildir; bir stem seti tek ses sayılır.
