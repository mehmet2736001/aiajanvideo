# 08 — YÖNETMELİK: Çoklu Üslup Anlatım & Senaryo Sanatı Kılavuzu

> **Seviye 3 (Editoryal & Dramaturji):** Bu belge, NEXUS AI Video Studio'nun tek bir kalıba sıkışmadan her konuya en uygun duygusal tonu nasıl seçtiğini, canlı Turso/Fihrist tefsir ve Arapça kök incilerini senaryoya nasıl işlediğini ve **100 puanlık edebî denetçi (`core/script_critic.py`)** kapısını açıklar.
>
> **İlgili Kod & Veri:** [`core/narration_styles_library.py`](../core/narration_styles_library.py) · [`core/script_critic.py`](../core/script_critic.py) · [`core/tefsir_fihrist_service.py`](../core/tefsir_fihrist_service.py) · [`brain/ustalik_ornekleri.json`](../brain/ustalik_ornekleri.json)

---

## 1. Çoklu Üslup Paleti & Akıllı Yönlendirici (`select_best_narration_style`)

Kanal tek bir tona kilitlenmez; `narration_style="auto"` seçildiğinde konu metninin duygusal çekirdeğine göre 7 yerleşik üsluptan en güçlüsü otomatik seçilir (kullanıcı dilediğinde herhangi birini açıkça seçebilir):

| Kod | Üslup ID | Ne Zaman Seçilir? | 30 Sn Bütçe |
|---|---|---|---|
| `USLUP-01` | `hasbihal_gurup` | Genel tefekkür, ömür, zaman, vakur hasbihâl | `40–48` kelime |
| `USLUP-02` | `tefekkur_hikmet` | Kâinat, yıldızlar, evren, nizam, kibir/hayret | `42–50` kelime |
| `USLUP-03` | `munacat_seher` | Geciken dualar, hüzün, bekleyiş, teheccüd yakarışı | `38–46` kelime |
| `USLUP-04` | `kissadan_hisse` | Tövbe/utanç yüzleşmesi, rahmet kapısı, Siyer/Asr-ı Saadet | `42–48` kelime |
| `USLUP-05` | `ayet_tezhip` | Doğrudan Mushaf âyet ve hadis şerhi | `40–48` kelime |
| `USLUP-06` | `kalp_aynasi` | Günlük darlık, sabır, imtihan + Arapça kök şimşeği | `40–48` kelime |
| `USLUP-07` | `gece_fisiltisi` | Yalnızlık, anlaşılmama, aracısız ilâhî yakınlık | `40–46` kelime |

---

## 2. Etkileyici Anlatımın 5 Evrensel İlkesi

Üslup ne olursa olsun insanın kalbine dokunan her senaryo şu 5 zanaat ilkesini taşır:

1. **Somut İnsan Aynası (`0–4 sn`):** Ders verir gibi soyut tanımlar yerine izleyicinin kendi yaşadığı bir anla başla (*"Göğsün daraldığında..."*, *"Herkese anlatıp da kimsenin duyamadığı geceler..."*, *"Aynaya bakıp 'Çok geç kaldım' dediğin oldu mu?"*).
2. **Canlı Tefsir & Arapça Kök İncisi (`extract_storytelling_pearls`):** Sûre/âyet geçen her talepte Turso/Fihrist veritabanından kelime-kelime Arapça kök ve Elmalılı/Kur'an Yolu hikmeti otomatik çekilir; akademik özet değil tek bir *"meğer bu kelime bunu anlatıyormuş"* ışığı cümleye işlenir.
3. **Kısa Çekiç Cümle Ritim Kontrastı:** Akıcı `8–12` kelimelik cümlelerin arasına mutlaka `3–6` kelimelik sarsıcı kısa bir cümle koy (*"Sessizlik... terk edilmek değildir."*, *"Tek bir zorluk... iki kolaylığı yenemez."*).
4. **Vaaz ve Klişeden Uzaklık:** *"Yapmalıyız, unutmayalım, kıymetli kardeşlerim, çınlar, beyan eder, Medine ufuklarında"* (Siyer dışı) ifadeleri yasaktır; üstten vaaz yerine omuz hizasından *"sen / biz"* samimiyeti kurulur.
5. **Doğal Türkçe Sıra Sayısı & Yankı Nefesi:** `orchestrator.py` artık *"beşinci âyet / üçüncü âyet / Bakara 186"* biçimlerini de Mushaf kartına (`Zakirun-Regular` + `<AyetEndRosette />`) bağlar; çoklu bloklu (60+ sn) videolarda soru (`?`) veya kısa çekiç cümle (`<=5` kelime) sonrası `0,50 sn` sıcak oda nefesi bırakılır.

---

## 3. 100 Puanlık Edebî Denetçi (`core/script_critic.py`)

Her senaryo TTS kotası harcanmadan önce `evaluate_script_impact()` (ve Web API `POST /api/script/evaluate`) üzerinden **5 × 20 = 100** puanla denetlenir:

- **İlk 3 Sn Kanca (`0–20`)**
- **Somutluk & Vaazdan Uzaklık (`0–20`)**
- **Ritim Kontrastı & Kısa Çekiç Cümle (`0–20`)**
- **Prozodi, Nefes & Kelime Bütçesi (`0–20`)**
- **İtikat, Kur'ânî Hassasiyet, Tekrarsızlık & Kapanış Mührü (`0–20`)**

`director_brain.py` taslağı `< 88` puan alırsa yalnızca tespit edilen somut eksikleri hedef alarak tek turda otomatik cilalar (`>= 90`: **`USTA ANLATICI`**).

---

## 4. Altın Referans Koleksiyonu (`brain/ustalik_ornekleri.json`)

Canlı olarak test edilip `100/100 SİNEMA USTASI` alan 5 farklı 30 sn üslup örneğimiz (`İnşirâh 5`, `Bakara 186`, `Zümer 53`, `Zâriyât 47`, `Duhâ 3`) ve `Asr Sûresi` örneği `brain/ustalik_ornekleri.json` içinde saklanır. Beğenilen yeni senaryolar `add_golden_script_example()` ile koleksiyona eklenerek sistemin edebî hafızası sürekli zenginleştirilir.
