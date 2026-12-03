"""
Konuşma Üslubu Kitaplığı (Narration Styles Library).

Her anlatım tarzı; edebî/dramaturjik akış, kelime bütçesi (WPM), prozodik noktalama,
önerilen ses eşleşmeleri ve görsel atmosfer ipuçlarıyla tanımlanır.
Gelecekte yeni üsluplar doğrudan NARRATION_STYLES listesine veya
`brain/custom_narration_styles.json` üzerinden dinamik olarak eklenebilir.
"""

from __future__ import annotations

import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from core.utils import BASE_DIR, atomic_write_json, fold_tr_lower, read_json

CUSTOM_NARRATION_STYLES_FILE = os.path.join(BASE_DIR, "brain", "custom_narration_styles.json")
GOLDEN_EXAMPLES_FILE = os.path.join(BASE_DIR, "brain", "ustalik_ornekleri.json")
DEFAULT_NARRATION_STYLE_ID = "hasbihal_gurup"
AUTO_NARRATION_STYLE_ID = "auto"


NARRATION_STYLES: List[Dict[str, Any]] = [
    {
        "id": "hasbihal_gurup",
        "code": "USLUP-01",
        "name": "Gurup & Hasbihâl",
        "subtitle": "Sine-Tefekkür · Konu Odaklı Sakin Hasbihâl (İmza Üslup)",
        "category": "Hasbihâl & Tefekkür",
        "icon": "sunset",
        "badge": "İmza Üslup · ~85 WPM",
        "target_wpm": 85,
        "words_per_20s": "20-25 kelime",
        "words_per_60s": "75-90 kelime",
        "wps_min": 0.95,
        "wps_max": 1.85,
        "silence_ratio": "%20 bilinçli nefes ve kalp es'i",
        "recommended_voices": ["0069", "0001"],
        "recommended_voice_labels": "#0069 10kalp · #0001 Derviş",
        "acoustic_signature": (
            "~93 Hz sıcak göğüs baritonu; tazim ve rivayette ~83 Hz'e ağırlaşan vakar inişi, "
            "çekirdek nida kelimesinde ~103 Hz'e yükselen içli kırılma, sonrasında 450-560 ms kalp es'i."
        ),
        "description": (
            "Bağırıp viral kanca telaşı yapmadan, istenen sûrenin/konunun tam kalbinden sakin ve vakur "
            "bir kapı açan; kaynak ve itikat doğruluğunu koruyan, vurucu kelimede üç nokta (...) ile nefes "
            "bırakan, akıcı Türkçe cümlelerle anlamı kalbe indiren ve o konunun özünden doğan 'Rabbim bizi...' "
            "ortak duasıyla mühürleyen anlatım tarzı."
        ),
        "structure_acts": [
            "1. Konunun Canlı Kalbiyle Açılış (0-3sn): Bağırıp 'şok kancası' atma; ancak ASLA 'Medine ufukları / akşam kızıllığı' veya 'X sûresi çınlar' gibi klişeler kullanma! Doğrudan istenen konunun, sûrenin veya insan hâlinin gerçek merkezinden sahici bir ilk cümle kur.",
            "2. Boş Geçişsiz Bağlam (3-8sn): 'Rabbimiz şöyle beyan eder:' diyerek bütün bir sahneyi boş harcama! Konu Kur'ân sûresi ise sûrenin nüzul hikmetini veya özünü tek canlı cümlede ver; Siyer/Hadis ise tam salavat ('Aleyhissalâtü Vesselâm') ile rivayeti bağla.",
            "3. Çekirdek Hakikat & Kelâm Doğruluğu (8-12sn): Merkez âyet veya hakikati dilbilgisi ve akide olarak eksiksiz söyle (örn. Samed = hiçbir şeye muhtaç olmayan, her şeyin kendisine muhtaç olduğu; ASLA 'her şeyin muhtacı' gibi ters anlam kurma!). Vurucu kelimede '...' ile 500 ms nefes ver.",
            "4. Hayata Dokunan Hikmet (12-16sn): Asla yüklemsiz, yarım kalmış isim tamlaması bırakma; o hakikatin insanın inancına ve kalbine nasıl şifa olduğunu berrak bir tam cümleyle tamamla.",
            "5. Konuya Özel 'Biz' Duası Mührü (16-20sn): Doğrudan işlenen sûrenin veya konunun ruhundan doğan samimi bir 'Rabbim bizi...' ortak duasıyla bitir.",
        ],
        "punctuation_rules": (
            "Virgül (,) ile kısa nefes; noktalı virgül (;) veya iki nokta (:) ile anlam beklemesi; "
            "üç nokta (...) ile yalnızca vurucu kelimede 400-600 ms nefes ver. "
            "Yapay edebiyat ('çınlar', 'beyan eder', 'nida eder', 'kalbe nakşeder') yerine duru, içten konuşma Türkçesi kullan. "
            "20 sn için 20-25 kelimeyi aşma."
        ),
        "anti_cliche_rule": (
            "KONU SADAKATİ & DOĞRU TÜRKÇE KANUNU: Aşağıdaki Siyer örneğindeki 'Medine ufuklarında güneş batarken' açılışını "
            "ASLA başka konulara kopyalama. Sûre/âyet anlatırken boş 'şöyle tanıtır/beyan eder' kalıplarına sığınma; "
            "her sahne dolu dolu hakikat taşısın ve itikadî tamlamaları (Ahad/Samed vb.) asla ters kurma."
        ),
        "sample_lines": [
            "Medine ufuklarında güneş batarken,",
            "Efendimiz Aleyhissalâtü Vesselâm ashabına döndü ve buyurdu ki;",
            "İhvânî... kardeşlerimi çok özledim.",
            "Beni görmeden bana iman eden o kardeşlerimi.",
            "Rabbim bizi... onun şefaatine nail eylesin.",
        ],
        "sample_lines_quran": [
            "Ömür su gibi akıp giderken aslında her insan ziyan içindedir,",
            "Asr sûresi... asırların ardından kalbe tek kurtuluşu fısıldar:",
            "Yalnız iman edip salih amel işleyenler bu kayıptan kurtulur,",
            "Birbirine hakkı ve sabrı omuz omuza tavsiye edenler...",
            "Rabbim bizi... vaktini rızasına adayan kullarından eylesin.",
        ],
        "preferred_tags": ["light", "calm", "heart", "silence", "gold", "verse", "lantern"],
        "preferred_camera_modes": ["dolly_push_breathe", "float_up", "pendulum_arc", "ken_burns_ne", "horizon_glide"],
        "preferred_particle_modes": ["golden_embers", "sunbeam_motes", "bokeh_spheres", "nur_fireflies", "halo_rings_drift"],
        "voice_gain": 1.0,
        "sfx_gain": 0.88,
        "ambient_gain": 0.85,
        "is_builtin": True,
    },
    {
        "id": "tefekkur_hikmet",
        "code": "USLUP-02",
        "name": "Kozmik Tefekkür & Hakikat",
        "subtitle": "Belgesel Ritim · Kâinat & İlim Kancası",
        "category": "Tefekkür & İlim",
        "icon": "sparkles",
        "badge": "Klasik · ~110 WPM",
        "target_wpm": 110,
        "words_per_20s": "28-36 kelime",
        "words_per_60s": "95-115 kelime",
        "wps_min": 1.15,
        "wps_max": 2.40,
        "silence_ratio": "%12 net vurgu duraklaması",
        "recommended_voices": ["0001", "0069"],
        "recommended_voice_labels": "#0001 Derviş · #0069 10kalp",
        "acoustic_signature": (
            "Net diksiyonlu hikmet tonu; ilk 3 saniyede merak uyandıran soru vurgusu, "
            "ortada ölçülü ilmi aktarım, finalde kalbe dönen kesin hüküm."
        ),
        "description": (
            "İlk sahnede merak uyandıran güçlü bir tefekkür sorusuyla izleyiciyi tutan, "
            "kâinat nizamı veya ilmî bir hikmet üzerinden âyet/hadis şahitliğine bağlanan akıcı belgesel üslubu."
        ),
        "structure_acts": [
            "1. Merak Kancası: Zihni durduran sade bir tefekkür sorusu veya paradoksla aç.",
            "2. Kâinat Delili: Somut bir tabiat/kozmik/zaman örneğiyle hikmeti görünür kıl.",
            "3. Âyet / Hadis Mührü: Hakikati sahih kaynakla mühürle (ekranda tezhip penceresi açılır).",
            "4. Vicdan Sesi: İzleyiciyi kendi iç dünyasıyla baş başa bırakan kısa kapanış.",
        ],
        "punctuation_rules": "Kısa, net, arı cümleler; gereksiz sıfatları temizle; vurucu kelimeleri cümle sonuna taşı.",
        "sample_lines": [
            "Gökyüzüne her baktığında aslında ne gördüğünü hiç düşündün mü?",
            "Milyarlarca yıldız, tek bir şaşma olmadan yörüngesinde akar.",
            "O yıldızların mevkilerine yemin ederim ki bu büyük bir nizamın eseridir.",
            "Bu düzen tesadüf değil; her zerre Rabbini tesbih eder.",
            "Kalbin de o nizamı duyduğunda gerçek sükûneti bulur.",
        ],
        "preferred_tags": ["cosmos", "stars", "light", "scale", "clock", "geometry", "verse"],
        "preferred_camera_modes": ["zoom_in", "orbit_sway", "pan_right", "dolly_push_breathe", "majestic_pullback"],
        "preferred_particle_modes": ["starlight_twinkle", "cosmic_comets", "shooting_stars", "rune_glints"],
        "voice_gain": 1.0,
        "sfx_gain": 0.94,
        "ambient_gain": 0.90,
        "is_builtin": True,
    },
    {
        "id": "munacat_seher",
        "code": "USLUP-03",
        "name": "Seher Münâcatı & Yakarış",
        "subtitle": "Fısıltılı İç Döküş · Kalp Muhasebesi",
        "category": "Münâcat & Dua",
        "icon": "moon",
        "badge": "Fısıltılı · ~76 WPM",
        "target_wpm": 76,
        "words_per_20s": "20-26 kelime",
        "words_per_60s": "68-82 kelime",
        "wps_min": 0.85,
        "wps_max": 1.65,
        "silence_ratio": "%25 derin teheccüd sükûneti",
        "recommended_voices": ["0069", "0001"],
        "recommended_voice_labels": "#0069 10kalp · Münâcat Sesleri",
        "acoustic_signature": (
            "Alçak, kırılgan ve samimi fısıltı yakınlığı; her dua nidasında uzayan sesli harfler ve uzun nefes araları."
        ),
        "description": (
            "Üçüncü şahıs anlatım yerine doğrudan kalpten Rabbe yönelen; 'Yâ Rabbî...' "
            "ve 'Bizi...' hitaplarıyla seher vaktinin sessizliğinde fısıldanan dua ve itiraf üslubu."
        ),
        "structure_acts": [
            "1. Seher Nidası: Doğrudan 'Yâ Rabbî...' veya 'Ey kalpleri evirip çeviren...' hitabıyla başla.",
            "2. Kalp Hâli / İtiraf: Kulun acziyetini ve sığınma ihtiyacını yalın ifadeyle söyle.",
            "3. İsim / Sıfat Zikri: Rahmet veya Af sıfatına tutunup '...' es'i bırak.",
            "4. Huzurlu Âmin Mührü: Teslimiyet ve sükûnet duasıyla bitir.",
        ],
        "punctuation_rules": "Her dua cümlesini kısa nefes öbeklerine böl; 'Yâ Rabbî...' ve 'Âmin' öncesi '...' kullan.",
        "sample_lines": [
            "Gece herkes uyurken, kalbim yine Senin kapına geldi...",
            "Yâ Rabbî... yorgunluğumuzu da kırgınlığımızı da en iyi Sen bilirsin.",
            "Bizi kendimizle baş başa bırakıp savurma.",
            "Kalplerimize kimsenin sökemeyeceği o derin sekîneti indir...",
            "Affına, rahmetine ve bitmeyen lütfuna sığındık.",
        ],
        "preferred_tags": ["night", "moon", "prayer", "water", "silence", "calm", "heart"],
        "preferred_camera_modes": ["float_up", "dolly_push_breathe", "contemplative_still_breathe", "horizon_glide"],
        "preferred_particle_modes": ["nur_fireflies", "falling_rain", "mist_wisps", "feather_down"],
        "voice_gain": 1.0,
        "sfx_gain": 0.82,
        "ambient_gain": 0.80,
        "is_builtin": True,
    },
    {
        "id": "kissadan_hisse",
        "code": "USLUP-04",
        "name": "Menkıbe & Kıssa Anlatıcısı",
        "subtitle": "Tarihî Sahne · Diyalog & İbret Kırılması",
        "category": "Kıssa & Tarih",
        "icon": "scroll",
        "badge": "Hikâye · ~98 WPM",
        "target_wpm": 98,
        "words_per_20s": "25-32 kelime",
        "words_per_60s": "85-102 kelime",
        "wps_min": 1.05,
        "wps_max": 2.10,
        "silence_ratio": "%16 dramatik sahne boşluğu",
        "recommended_voices": ["0001", "0069"],
        "recommended_voice_labels": "#0001 Derviş · #0069 10kalp",
        "acoustic_signature": (
            "Masalsı olmayan vakur tarih anlatısı; anlatıcı ve alıntı sözler arasında ton/perde ayrımı."
        ),
        "description": (
            "Asr-ı Saadet ve İslam tarihinden bir anı canlı mekân ayrıntısıyla açıp "
            "karşılıklı kısa bir sözle düğümleyen, sonunda tek cümlelik hikmet hissesi veren kıssa üslubu."
        ),
        "structure_acts": [
            "1. Tarihî An / Mekân: Kısa zaman-mekân kurulumu (örn. 'Büyük bir imtihan günüydü...').",
            "2. Kişi ve Hâl: Sahabe veya âlimin duruşunu tek ayrıntıyla ver.",
            "3. Söylenen Söz: Vurucu cümleyi aktar (... buyurdu ki; ...).",
            "4. Kıssadan Hisse: O anın bugünkü kalbimize düşen sessiz sorusu veya duası.",
        ],
        "punctuation_rules": "Alıntı öncesinde mutlaka ';' veya ':' ve nefes arası bırak.",
        "sample_lines": [
            "Sıcak bir Medine öğlesinde mescidin köşesi sessizdi,",
            "Bir sahabî yaklaşıp kalbindeki ağır yükü sordu.",
            "Efendimiz tebessüm edip elini omzuna koydu ve buyurdu ki;",
            "Kişi sevdiğiyle beraberdir... Gönlün kimdeyse yolun oradır.",
            "Rabbim gönlümüzü sevdiklerinin izinden ayırmasın.",
        ],
        "preferred_tags": ["medine", "book", "arch", "history", "lantern", "desert", "calligraphy"],
        "preferred_camera_modes": ["pan_left", "pan_right", "ken_burns_sw", "zoom_out"],
        "preferred_particle_modes": ["sunbeam_motes", "sand_wind_grains", "golden_embers", "rose_petals_drift"],
        "voice_gain": 1.0,
        "sfx_gain": 0.92,
        "ambient_gain": 0.88,
        "is_builtin": True,
    },
    {
        "id": "ayet_tezhip",
        "code": "USLUP-05",
        "name": "Âyet & Hadis Tezhibi",
        "subtitle": "Rahle & Mushaf · Sûre Açılımı ve İnce Şerh",
        "category": "Kur'ân & Sünnet",
        "icon": "book-open",
        "badge": "Mushaf · ~90 WPM",
        "target_wpm": 90,
        "words_per_20s": "24-30 kelime",
        "words_per_60s": "80-95 kelime",
        "wps_min": 1.00,
        "wps_max": 1.95,
        "silence_ratio": "%18 âyet meali öncesi/sonrası hürmet es'i",
        "recommended_voices": ["0001", "0069"],
        "recommended_voice_labels": "#0001 Derviş · #0069 10kalp",
        "acoustic_signature": (
            "Rahle başında ders verir gibi berrak, tane tane ve hürmetli okuyuş; âyet mealinde belirgin yavaşlama."
        ),
        "description": (
            "Bir âyeti veya sahih hadisi merkeze alıp önce kalbi hazırlayan, "
            "ardından kaynağını belirterek meali tane tane okuyan ve günlük hayata ince dokunuşla bağlayan üslup."
        ),
        "structure_acts": [
            "1. Kalp Hazırlığı: İnsanın günlük telaşına veya darlığına tek cümle dokun.",
            "2. Mushaf Açılımı: Âyetin veya sûrenin adını edeple an.",
            "3. Tane Tane Meal: Âyet/hadisi ekleme yapmadan berrak biçimde aktar.",
            "4. Kısa Şerh & Dua: Mealden süzülen tek teselli ve dua mührü.",
        ],
        "punctuation_rules": "Âyet ve kaynak parantezini temiz, anlaşılır ve duraksamalı kurgula.",
        "sample_lines": [
            "Kalbin daraldığında dünya sana hiç bitmeyecekmiş gibi gelir.",
            "Oysa Rabbimiz İnşirah sûresinde bize şu müjdeyi fısıldar;",
            "Muhakkak ki her zorlukla beraber bir kolaylık vardır.",
            "Dikkat et; bir zorluğa tam iki kolaylık sözü verilmiştir...",
            "Rabbim göğsümüzü rahmetiyle genişletsin.",
        ],
        "preferred_tags": ["verse", "book", "arch", "gold", "heart", "light", "calm"],
        "preferred_camera_modes": ["dolly_push_breathe", "pendulum_arc", "macro_creep_in", "contemplative_still_breathe"],
        "preferred_particle_modes": ["bokeh_spheres", "rune_glints", "nur_fireflies", "halo_rings_drift"],
        "voice_gain": 1.0,
        "sfx_gain": 0.85,
        "ambient_gain": 0.82,
        "is_builtin": True,
    },
    {
        "id": "kalp_aynasi",
        "code": "USLUP-06",
        "name": "Kalp Aynası & Kök Hikmeti",
        "subtitle": "Somut İnsan Hâli · Arapça Kök Şimşeği · Kısa Çekiç Ritim",
        "category": "Kalp & Hikmet",
        "icon": "heart",
        "badge": "Yüksek Etki · ~90 WPM",
        "target_wpm": 90,
        "words_per_20s": "22-26 kelime",
        "words_per_30s": "40-48 kelime",
        "words_per_60s": "82-96 kelime",
        "wps_min": 0.95,
        "wps_max": 1.90,
        "silence_ratio": "%20 bilinçli nefes ve çekiç cümle yankısı",
        "recommended_voices": ["0069", "0001"],
        "recommended_voice_labels": "#0069 10kalp · #0001 Derviş",
        "acoustic_signature": (
            "Sıcak ve yakın 'Sen' aynası; somut açılış sorusu, tek kelime/kök aydınlanmasında berrak vurgu, "
            "ardından 3-6 kelimelik kısa çekiç cümlede durgunluk ve zihinde kalan kapanış."
        ),
        "description": (
            "Vaaz vermeden günlük hayatın somut bir darlığına veya anına ayna tutan; Kur'ân'daki tek bir "
            "kelimenin/kökün derin anlamını şimşek gibi açıp kısa bir çekiç cümleyle kalbe indiren ve "
            "izleyiciyi düşündüren vicdan sorusuyla kapatan modern tefekkür üslubu."
        ),
        "structure_acts": [
            "1. Somut İnsan Aynası (0-4sn): Herkesin yaşadığı ama adını koyamadığı bir anla ('Göğsün daraldığında...', 'Ekranı kapatıp...') başla.",
            "2. Kök / Tefsir Şimşeği (4-9sn): Alışılmış bakışı kıran tek bir Kur'ânî kelime/kök inceliği ver ('sonra değil, beraber' gibi).",
            "3. Mushaf Âyet Zirvesi (9-16sn): Sûre/âyet referansıyla temiz, hürmetli âyet aktarımını yap.",
            "4. Kısa Çekiç Cümle (16-20sn): 3-6 kelimelik sarsıcı kısa cümleyle ritmi kır ('Tek bir zorluk... iki kolaylığı yenemez.').",
            "5. Şifa & Vicdan Sorusu Mührü (20-30sn): Öğüt vermeden izleyiciyi kendi kalbiyle baş başa bırakan soru veya dua ile kapat.",
        ],
        "punctuation_rules": (
            "Üç nokta (...) yalnızca kalbin kırıldığı veya duraksadığı anlarda (en fazla 2-3 kez); "
            "uzun tasvirin ardından mutlaka 3-6 kelimelik kısa çekiç cümle kullan. Vaaz kipleri ('yapmalıyız', 'unutmayalım') yasaktır."
        ),
        "anti_cliche_rule": (
            "Soyut kavramları ('hakikat, istikamet, gaflet, sermaye') tek satıra yığma; her videoda en az 1 somut insan görüntüsü "
            "(gece, yastık, ayna, göğüs darlığı, sessiz bekleyiş) ve 1 gerçek kök/tefsir inceliği bulunsun."
        ),
        "sample_lines": [
            "Göğsün daraldığında... bu gece bitmeyecek sanırsın.",
            "Oysa Rabbimiz zorluktan sonra değil, zorlukla beraber der.",
            "İnşirâh Sûresi 5. âyette buyurur: Elbette zorluğun yanında kolaylık vardır.",
            "Tek bir zorluk... iki kolaylığı yenemez.",
            "Çünkü şifa, tam yürüdüğün o darlığın içinde saklıdır.",
            "Bugün... daraldığın yerde hangi kapıyı görmedin?",
        ],
        "preferred_tags": ["heart", "light", "dawn", "door", "patience", "verse", "healing"],
        "preferred_camera_modes": ["dolly_push_breathe", "contemplative_still_breathe", "float_up", "horizon_glide"],
        "preferred_particle_modes": ["golden_embers", "sunbeam_motes", "nur_fireflies", "halo_rings_drift"],
        "voice_gain": 1.0,
        "sfx_gain": 0.84,
        "ambient_gain": 0.80,
        "is_builtin": True,
    },
    {
        "id": "gece_fisiltisi",
        "code": "USLUP-07",
        "name": "Gece Fısıltısı · Yakınlık",
        "subtitle": "Yorgun Kalbe Dost Sesi · Aracısız İlâhî Yakınlık",
        "category": "Yakınlık & Hasbihâl",
        "icon": "moon",
        "badge": "İçli Fısıltı · ~82 WPM",
        "target_wpm": 82,
        "words_per_20s": "20-25 kelime",
        "words_per_30s": "40-46 kelime",
        "words_per_60s": "76-90 kelime",
        "wps_min": 0.88,
        "wps_max": 1.75,
        "silence_ratio": "%24 gece sükûneti ve nefes boşluğu",
        "recommended_voices": ["0069", "0001"],
        "recommended_voice_labels": "#0069 10kalp · Yakın Fısıltı",
        "acoustic_signature": (
            "Mesafesiz, kırık olmayan ama derin şefkatli gece baritonu; alçak nefesli giriş, "
            "âyet anında sessiz huşû ve yumuşak ortak dua bitişi."
        ),
        "description": (
            "Yalnızlık, anlaşılmama ve gece sessizliğinde yorulan kalbin omuz hizasına oturup "
            "fısıltıyla konuşan; Rabbimizin aracısız yakınlığını merkeze alıp samimi bir 'Rabbim bizi...' "
            "duasıyla kalbi dindiren şefkatli anlatım tarzı."
        ),
        "structure_acts": [
            "1. Gece Sırdaşlığı (0-4sn): Herkese anlatılamayan sessiz insan hâlini 1 sade cümlede yakala.",
            "2. İç Fırtına (4-9sn): Dışarıdaki sükût ile içerideki yük arasındaki sessiz tezatı kur.",
            "3. Yakınlık Âyeti (9-16sn): Rabbimizin doğrudan seslenişini (Bakara 186, Kâf 16 vb.) huşûyla ver.",
            "4. Kısa Teselli Mührü (16-21sn): 5-6 kelimelik doğrudan kalbe inen teselli cümlesi ('Fısıltını bile... senden önce O duyar.').",
            "5. Ortak Dua Kapanışı (21-30sn): Yorgun yüzü O'na çeviren sıcak 'Rabbim bizi...' duasıyla bitir.",
        ],
        "punctuation_rules": (
            "Sert ünlemler ve akademik ifadeler kullanma; virgül, noktalı virgül ve ölçülü '...' ile "
            "fısıltı akışı kur. Cümleler kısa ve nefesli olsun."
        ),
        "anti_cliche_rule": (
            "Aşırı ağdalı veya yapay hüzün edebiyatı yapma; gerçek bir dostun gece yarısı fısıldayacağı "
            "yalın ve sahici Türkçe konuş."
        ),
        "sample_lines": [
            "Herkese anlatıp da... kimsenin duyamadığı geceler vardır.",
            "Dil susar; ama kalp içeride fırtına gibi konuşur.",
            "Bakara Sûresi 186. âyette Rabbimiz araya kimseyi koymaz: Ben çok yakınım.",
            "Fısıltını bile... senden önce O duyar.",
            "Yeter ki yorgun yüzünü yalnızca O'na çevir.",
            "Rabbim... bizi yakınlığından bir ân ayırma.",
        ],
        "preferred_tags": ["night", "silence", "prayer", "heart", "calm", "light", "moon"],
        "preferred_camera_modes": ["contemplative_still_breathe", "dolly_push_breathe", "float_up", "horizon_glide"],
        "preferred_particle_modes": ["nur_fireflies", "bokeh_spheres", "mist_wisps", "halo_rings_drift"],
        "voice_gain": 1.0,
        "sfx_gain": 0.80,
        "ambient_gain": 0.78,
        "is_builtin": True,
    },
]


def load_custom_narration_styles() -> List[Dict[str, Any]]:
    data = read_json(CUSTOM_NARRATION_STYLES_FILE, [])
    if not isinstance(data, list):
        return []
    out: List[Dict[str, Any]] = []
    for item in data:
        if isinstance(item, dict) and item.get("id") and item.get("name"):
            norm = dict(item)
            norm["is_builtin"] = False
            out.append(norm)
    return out


def list_narration_styles() -> List[Dict[str, Any]]:
    """Yerleşik kitaplığı ve kullanıcının eklediği özel konuşma üsluplarını birleştirir."""
    custom = load_custom_narration_styles()
    seen = set()
    merged: List[Dict[str, Any]] = []
    for entry in NARRATION_STYLES + custom:
        sid = str(entry.get("id", "")).strip()
        if sid and sid not in seen:
            seen.add(sid)
            merged.append(entry)
    return merged


def validate_style_pacing_and_gains(style: Dict[str, Any]) -> List[str]:
    """Konuşma üslubu hız (`wps_min`/`wps_max`) ve ses/SFX kazanç dengesini denetler."""
    errs: List[str] = []
    wps_min = float(style.get("wps_min") or 0.0)
    wps_max = float(style.get("wps_max") or 0.0)
    if wps_min <= 0.0 or wps_max <= wps_min:
        errs.append(f"invalid_wps_bounds:{wps_min}..{wps_max}")
    voice_gain = float(style.get("voice_gain", 1.0) or 1.0)
    sfx_gain = float(style.get("sfx_gain", 0.90) or 0.90)
    ambient_gain = float(style.get("ambient_gain", 0.85) or 0.85)
    if not (0.70 <= voice_gain <= 1.25):
        errs.append(f"voice_gain_out_of_range:{voice_gain}")
    if not (0.40 <= sfx_gain <= 1.15):
        errs.append(f"sfx_gain_out_of_range:{sfx_gain}")
    if not (0.40 <= ambient_gain <= 1.15):
        errs.append(f"ambient_gain_out_of_range:{ambient_gain}")
    if sfx_gain > voice_gain:
        errs.append(f"sfx_exceeds_voice:{sfx_gain}>{voice_gain}")
    return errs


def get_narration_style(identifier: Optional[str] = None) -> Dict[str, Any]:
    """id, code veya name ile konuşma üslubunu getirir; bulunamazsa varsayılanı döner."""
    styles = list_narration_styles()
    if identifier:
        q = fold_tr_lower(str(identifier).strip())
        for s in styles:
            if (
                fold_tr_lower(str(s.get("id", ""))) == q
                or fold_tr_lower(str(s.get("code", ""))) == q
                or fold_tr_lower(str(s.get("name", ""))) == q
            ):
                return s
    for s in styles:
        if s.get("id") == DEFAULT_NARRATION_STYLE_ID:
            return s
    return styles[0]


def save_custom_narration_style(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Yeni bir konuşma üslubunu kitaplığa kalıcı olarak ekler veya günceller."""
    name = str(raw.get("name") or "").strip()
    if not name:
        raise ValueError("Konuşma üslubu adı boş olamaz.")

    raw_id = str(raw.get("id") or "").strip()
    if not raw_id:
        tr_slug_map = str.maketrans("çğıöşüâîû", "cgiosuaiu")
        slug = re.sub(r"[^a-z0-9]+", "_", fold_tr_lower(name).translate(tr_slug_map)).strip("_") or "ozel_uslup"
        raw_id = f"custom_{slug[:36]}_{datetime.now().strftime('%H%M%S')}"

    if any(s["id"] == raw_id for s in NARRATION_STYLES):
        raise ValueError(f"Yerleşik üslup kimliği üzerine yazılamaz: {raw_id}")

    custom = load_custom_narration_styles()
    custom_num = len(NARRATION_STYLES) + len(custom) + 1
    wpm = int(raw.get("target_wpm") or 90)
    wpm = max(60, min(160, wpm))
    w20_lo = max(16, int(round(wpm * 0.27)))
    w20_hi = max(w20_lo + 4, int(round(wpm * 0.35)))
    w60_lo = max(55, int(round(wpm * 0.85)))
    w60_hi = max(w60_lo + 10, int(round(wpm * 1.05)))

    voice_gain = round(min(1.25, max(0.75, float(raw.get("voice_gain", 1.0) or 1.0))), 2)
    sfx_gain = round(min(voice_gain, max(0.45, float(raw.get("sfx_gain", 0.90) or 0.90))), 2)
    ambient_gain = round(min(voice_gain, max(0.40, float(raw.get("ambient_gain", 0.85) or 0.85))), 2)

    acts = raw.get("structure_acts")
    if isinstance(acts, str):
        acts = [line.strip() for line in acts.splitlines() if line.strip()]
    if not isinstance(acts, list) or not acts:
        acts = [
            "1. Açılış Tonu: Mekân, hâl veya odak cümlesiyle dingin giriş.",
            "2. Ana Mesaj & Es: Vurucu cümle ve anlam durakları (...).",
            "3. Kalp Mührü: İzleyiciyi içine alan dua veya hikmet kapanışı.",
        ]

    sample_lines = raw.get("sample_lines")
    if isinstance(sample_lines, str):
        sample_lines = [line.strip() for line in sample_lines.splitlines() if line.strip()]
    if not isinstance(sample_lines, list):
        sample_lines = []

    rec_voices = raw.get("recommended_voices") or ["0069", "0001"]
    if isinstance(rec_voices, str):
        rec_voices = [v.strip() for v in rec_voices.split(",") if v.strip()]

    entry: Dict[str, Any] = {
        "id": raw_id,
        "code": str(raw.get("code") or f"USLUP-{custom_num:02d}"),
        "name": name,
        "subtitle": str(raw.get("subtitle") or "Özel Anlatım Üslubu"),
        "category": str(raw.get("category") or "Özel Üslup"),
        "icon": str(raw.get("icon") or "feather"),
        "badge": str(raw.get("badge") or f"Özel · ~{wpm} WPM"),
        "target_wpm": wpm,
        "words_per_20s": str(raw.get("words_per_20s") or f"{w20_lo}-{w20_hi} kelime"),
        "words_per_60s": str(raw.get("words_per_60s") or f"{w60_lo}-{w60_hi} kelime"),
        "wps_min": round((wpm / 60.0) * 0.72, 2),
        "wps_max": round((wpm / 60.0) * 1.32, 2),
        "silence_ratio": str(raw.get("silence_ratio") or "%18 doğal nefes arası"),
        "recommended_voices": rec_voices,
        "recommended_voice_labels": str(raw.get("recommended_voice_labels") or ", ".join(rec_voices)),
        "acoustic_signature": str(raw.get("acoustic_signature") or f"~{wpm} WPM dengeli stüdyo anlatımı."),
        "description": str(raw.get("description") or name),
        "structure_acts": acts,
        "punctuation_rules": str(
            raw.get("punctuation_rules")
            or "Virgül ve '...' ile nefes araları koru; cümleleri kısa öbeklere böl."
        ),
        "sample_lines": sample_lines,
        "preferred_tags": list(raw.get("preferred_tags") or ["calm", "light", "heart"]),
        "preferred_camera_modes": list(raw.get("preferred_camera_modes") or ["dolly_push_breathe", "float_up"]),
        "preferred_particle_modes": list(raw.get("preferred_particle_modes") or ["golden_embers", "sunbeam_motes"]),
        "voice_gain": voice_gain,
        "sfx_gain": sfx_gain,
        "ambient_gain": ambient_gain,
        "is_builtin": False,
    }

    custom = [s for s in custom if s.get("id") != raw_id]
    custom.append(entry)
    atomic_write_json(CUSTOM_NARRATION_STYLES_FILE, custom)
    return entry


def delete_custom_narration_style(style_id: str) -> bool:
    if any(s["id"] == style_id for s in NARRATION_STYLES):
        return False
    custom = load_custom_narration_styles()
    kept = [s for s in custom if s.get("id") != style_id]
    if len(kept) == len(custom):
        return False
    atomic_write_json(CUSTOM_NARRATION_STYLES_FILE, kept)
    return True


_STYLE_ROUTING_KEYWORDS: List[tuple] = [
    (
        "kalp_aynasi",
        "Darlık, sabır ve günlük imtihan teması -> Somut ayna + kök hikmeti + kısa çekiç ritim.",
        (
            "inşirah", "insirah", "darlık", "daral", "zorluk", "kolaylık", "sabır", "imtihan",
            "sınav", "şifa", "sıkıntı", "tüken", "kaygı", "stres", "ekran", "yorgun", "nefes",
        ),
    ),
    (
        "gece_fisiltisi",
        "Yalnızlık, yakınlık ve iç döküş teması -> Aracısız sıcak gece fısıltısı.",
        (
            "bakara 186", "kaf 16", "kâf 16", "yakınlık", "yakınım", "şah damarı", "yalnız",
            "anlaşılm", "fısıltı", "gece", "kimse duym", "sırdaş", "dert",
        ),
    ),
    (
        "munacat_seher",
        "Dua, hüzün, bekleyiş ve seher yakarışı -> En derin şefkatli münâcat tonu.",
        (
            "duha", "duhâ", "münacat", "münâcat", "yakarış", "teheccüd", "seher", "geciken dua",
            "unutuldum", "bırakmadı", "terk etmedi", "ağla", "hüzün", "yâ rabb", "ya rab",
        ),
    ),
    (
        "kissadan_hisse",
        "Rahmet, tövbe, yüzleşme veya Asr-ı Saadet kıssası -> Sahne içi duygusal dönüş.",
        (
            "zümer 53", "zumer 53", "tövbe", "günah", "utanç", "geç kaldım", "affet", "rahmetinden",
            "kıssa", "menkıbe", "sahabe", "medine", "siyer", "efendimiz", "peygamber", "hicret",
            "hira", "bedir", "uhud", "kâbe", "kabe", "hz.", "hazreti",
        ),
    ),
    (
        "tefekkur_hikmet",
        "Kâinat, gökyüzü, bilim ve nizam teması -> Belgesel hayret ve vakar.",
        (
            "zariyat", "zâriyât", "mülk", "mulk", "evren", "gökyüzü", "gök", "yıldız", "galaksi",
            "kâinat", "kainat", "gezegen", "atom", "zerre", "nizam", "kozmik", "yörünge", "kibir",
        ),
    ),
    (
        "ayet_tezhip",
        "Doğrudan âyet meâli ve rahle şerhi talebi -> Tane tane Mushaf tezhibi.",
        (
            "ayetel kürsi", "âyetel kürsî", "bakara 255", "fatiha", "fâtiha", "ihlas", "ihlâs",
            "felak", "nas ", "nâs ", "hadis şerhi", "meâl", "meal", "tefsir",
        ),
    ),
]


def select_best_narration_style(
    topic_text: str,
    explicit_style: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Çoklu üslup yönlendiricisi:
    - Kullanıcı açıkça bir üslup seçtiyse (`explicit_style` dolu ve `'auto'` değilse) onu korur.
    - `'auto'` veya boş ise konu metninin duygusal çekirdeğine göre en etkili üslubu seçer.
    """
    exp = str(explicit_style or "").strip()
    if exp and fold_tr_lower(exp) not in (AUTO_NARRATION_STYLE_ID, "otomatik"):
        st = get_narration_style(exp)
        return {
            "style_id": st["id"],
            "style": st,
            "mode": "explicit",
            "reason": f"Kullanıcı tercihi: {st['name']}",
        }

    folded = fold_tr_lower(topic_text or "")
    best_id = DEFAULT_NARRATION_STYLE_ID
    best_score = 0
    best_reason = "Genel tefekkür / zaman teması -> Dengeli imza üslup (Gurup & Hasbihâl)."

    for sid, reason, keywords in _STYLE_ROUTING_KEYWORDS:
        score = sum(2 if " " in kw else 1 for kw in keywords if kw in folded)
        if score > best_score:
            best_score = score
            best_id = sid
            best_reason = reason

    st = get_narration_style(best_id)
    return {
        "style_id": st["id"],
        "style": st,
        "mode": "auto",
        "reason": best_reason,
    }


def load_golden_script_examples(
    style_id: Optional[str] = None,
    *,
    topic_text: Optional[str] = None,
    limit: int = 2,
) -> List[Dict[str, Any]]:
    """`brain/ustalik_ornekleri.json` içindeki kanıtlanmış yüksek etkili referans senaryolarını yükler."""
    raw = read_json(GOLDEN_EXAMPLES_FILE, [])
    if not isinstance(raw, list):
        return []
    valid = [x for x in raw if isinstance(x, dict) and isinstance(x.get("lines"), list) and x["lines"]]
    if not valid:
        return []

    sid_q = fold_tr_lower(str(style_id or "").strip())
    topic_q = fold_tr_lower(str(topic_text or "").strip())

    def _score(item: Dict[str, Any]) -> int:
        sc = 0
        if sid_q and fold_tr_lower(str(item.get("style_id") or "")) == sid_q:
            sc += 5
        if topic_q:
            for tag in item.get("tags") or []:
                if fold_tr_lower(str(tag)) in topic_q:
                    sc += 2
        return sc

    ranked = sorted(valid, key=_score, reverse=True)
    if sid_q:
        exact = [x for x in ranked if fold_tr_lower(str(x.get("style_id") or "")) == sid_q]
        if exact:
            return exact[: max(1, int(limit))]
    return ranked[: max(1, int(limit))]


def add_golden_script_example(
    title: str,
    lines: List[str],
    *,
    style_id: str = DEFAULT_NARRATION_STYLE_ID,
    duration_target_sec: int = 30,
    category: str = "İslami Tefekkür",
    tags: Optional[List[str]] = None,
    why_it_works: str = "",
) -> Dict[str, Any]:
    """Kullanıcının beğendiği bir senaryoyu Altın Referans Koleksiyonu'na (`brain/ustalik_ornekleri.json`) ekler."""
    clean_lines = [str(ln).strip() for ln in (lines or []) if str(ln).strip()]
    if len(clean_lines) < 3:
        raise ValueError("Altın referans senaryo en az 3 satır içermelidir.")
    existing = load_golden_script_examples(limit=200)
    tr_map = str.maketrans("çğıöşüâîû", "cgiosuaiu")
    slug = re.sub(r"[^a-z0-9]+", "_", fold_tr_lower(title).translate(tr_map)).strip("_")[:32] or "ornek"
    entry: Dict[str, Any] = {
        "id": f"golden_{slug}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "style_id": get_narration_style(style_id)["id"],
        "title": str(title).strip(),
        "duration_target_sec": int(duration_target_sec or 30),
        "category": str(category or "İslami Tefekkür").strip(),
        "tags": [str(t).strip() for t in (tags or []) if str(t).strip()],
        "why_it_works": str(why_it_works or "Kullanıcı onaylı yüksek etkili anlatım örneği.").strip(),
        "lines": clean_lines,
    }
    existing.append(entry)
    atomic_write_json(GOLDEN_EXAMPLES_FILE, existing)
    return entry


def build_director_style_prompt(style: Dict[str, Any], *, topic_text: Optional[str] = None) -> str:
    """Başyönetmen Selim Bey sistem yönergesi için seçili konuşma üslubu ve altın referans direktifini üretir."""
    acts_text = "\n".join(f"  * {a}" for a in (style.get("structure_acts") or []))
    sample = "\n".join(f'    "{line}"' for line in (style.get("sample_lines") or []))
    sample_quran = "\n".join(f'    "{line}"' for line in (style.get("sample_lines_quran") or []))
    anti_cliche = str(style.get("anti_cliche_rule") or "").strip()
    anti_block = f"\n- KONU SADAKATİ & KLİŞE YASAĞI: {anti_cliche}" if anti_cliche else ""
    sample_block = ""
    if sample:
        label = "ÖRNEK RİTİM 1 (Siyer Konusu)" if sample_quran else "ÖRNEK RİTİM VE ÜSLUP KALIBI"
        sample_block += f"\n  {label}:\n{sample}"
    if sample_quran:
        sample_block += f"\n  ÖRNEK RİTİM 2 (Sûre / Tefekkür Konusu — 'Medine ufukları' OLMADAN doğrudan konudan giriş):\n{sample_quran}"

    golden_block = ""
    golden_hits = load_golden_script_examples(style_id=style.get("id"), topic_text=topic_text, limit=1)
    if golden_hits:
        g = golden_hits[0]
        g_lines = "\n".join(f'    "{ln}"' for ln in g.get("lines", []))
        golden_block = (
            f"\n- ALTIN REFERANS RİTİM MODELİ ({g.get('title')} — cümleleri KOPYALAMA, yalnızca ritim kontrastını ve duygusal derinliği örnek al):\n"
            f"  Neden Etkiliyor: {g.get('why_it_works', '')}\n{g_lines}"
        )

    return (
        f"Seçili Konuşma Üslubu: [{style.get('code')}] {style.get('name')} ({style.get('category')})\n"
        f"- Amaç & Ton: {style.get('description')}\n"
        f"- Hedef Okuma Hızı ve Kelime Bütçesi: ~{style.get('target_wpm', 90)} kelime/dk "
        f"(20 sn video için {style.get('words_per_20s', '22-26 kelime')}; "
        f"30 sn video için {style.get('words_per_30s', '40-48 kelime')}; "
        f"60 sn video için {style.get('words_per_60s', '80-95 kelime')} — kelime yoğunluğunu asla boğma, "
        f"{style.get('silence_ratio', 'doğal nefes esleri')} korunsun).\n"
        f"- Önerilen Stüdyo Sesleri: {style.get('recommended_voice_labels', '#0069 10kalp')}\n"
        f"- Perde ve Akustik Yönlendirme: {style.get('acoustic_signature')}\n"
        f"- Prozodik Noktalama: {style.get('punctuation_rules')}{anti_block}\n"
        f"- Sahne / Perde Akışı:\n{acts_text}"
        f"{sample_block}{golden_block}"
    )


def narration_catalog(active_style_id: Optional[str] = None) -> Dict[str, Any]:
    styles = list_narration_styles()
    cats: List[str] = []
    for s in styles:
        cat = str(s.get("category") or "Genel")
        if cat not in cats:
            cats.append(cat)
    is_auto = fold_tr_lower(str(active_style_id or "").strip()) in (AUTO_NARRATION_STYLE_ID, "otomatik")
    active = get_narration_style(None if is_auto else active_style_id)
    return {
        "total": len(styles),
        "builtin_count": len(NARRATION_STYLES),
        "custom_count": len(styles) - len(NARRATION_STYLES),
        "default_id": DEFAULT_NARRATION_STYLE_ID,
        "auto_supported": True,
        "active_style_id": AUTO_NARRATION_STYLE_ID if is_auto else active["id"],
        "active_style": active,
        "categories": cats,
        "styles": styles,
        "golden_examples_count": len(load_golden_script_examples(limit=200)),
    }
