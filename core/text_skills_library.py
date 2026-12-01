"""
NEXUS — METİN (TEXT) ANİMASYON SKILLS KÜTÜPHANESİ
=================================================
7 Ana Kategori ve 75 Bağımsız Metin Animasyon Motoru.
CapCut (KINETIK) kategorisi bir videoda EN FAZLA 2 SAHNEDE kullanılır;
diğer sahneler Kutsal Pencere, Daktilo/Hat, Zarif Sinematik, Editoryal,
Şiirsel Akış ve İnfografik motorlarıyla her sahnede farklı bir tipografi sunar.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from core.utils import fold_tr_lower

TEXT_CATEGORIES: List[Dict[str, str]] = [
    {"id": "KUTSAL_PENCERE", "title": "1. Âyet, Hadis & Kutsal Pencereler", "description": "Âyet-i kerîme, hadîs-i şerîf, buzlu cam levha, parşömen tomarı ve zümrüt kitabe pencereleri."},
    {"id": "YAZIM", "title": "2. Daktilo, Kamış Kalem & El Yazısı", "description": "Mekanik daktilo imleci, hattat kamış kalemi, el yazısı not kâğıdı ve altın varak kazıma yazımı."},
    {"id": "ZARIF", "title": "3. Zarif & Sinematik Minimal Tipografi", "description": "Kutusuz, film estetiğinde yükselerek beliren, bulanıktan netleşen, sinema bantlı veya dalga akışlı metinler."},
    {"id": "EDITORYAL", "title": "4. Belgesel, Dergi & Editoryal Bantlar", "description": "Belgesel alt bant (Lower-Third), dergi kapağı anahtar kelime, karaoke altın çizgi ve kaligrafi şerit."},
    {"id": "SIIRSEL", "title": "5. Şiirsel & Tefekkür Dize Akışı", "description": "Dikey mısra kırılımı, merdiven dize akışı ve nefes senkronlu satır açılışı."},
    {"id": "INFOGRAFIK", "title": "6. İnfografik, Adım & Karşılaştırma Kartları", "description": "01·02·03 basamak kartları, iki sütunlu hakikat karşılaştırması ve zaman ekseni kartı."},
    {"id": "KINETIK", "title": "7. CapCut & Kinetik Vurgu (Videoda Maks. 2 Sahne)", "description": "Dev büyük harf pop-in, sarı fosforlu kutu, harf yağmuru ve mühür darbesi (sıkıcı olmaması için videoda en fazla 2 kez kullanılır)."},
]

# CapCut (KINETIK) bir videoda en fazla 2 sahnede kullanılır!
TEXT_CATEGORY_LIMITS: Dict[str, int] = {
    "KINETIK": 2,
    "INFOGRAFIK": 2,
}

TEXT_SKILLS: List[Dict[str, Any]] = [
    # --- 1. KUTSAL PENCERE (6 MOTOR) ----------------------------------------
    {"id": "txt_ayet_window", "engine": "ayet_window", "category": "KUTSAL_PENCERE", "name": "Tezhipli Âyet-i Kerîme Penceresi",
     "zone": "center", "roles": ["quote"], "tags": ["verse"], "subtitleBar": False, "minWords": 1,
     "variants": [{"frame": "mushaf_gold"}, {"frame": "mihrab_arch"}, {"frame": "emerald_tablet"}, {"frame": "crystal_glass"}],
     "description": "Üst rozet, kelime kelime altın nurla aydınlanan meâl, ilerleme çizgisi ve sûre mührü."},
    {"id": "txt_hadis_window", "engine": "hadis_window", "category": "KUTSAL_PENCERE", "name": "Mühr-ü Şerîf Hadis Penceresi",
     "zone": "center", "roles": ["quote"], "tags": ["hadith"], "subtitleBar": False, "minWords": 1,
     "variants": [{"frame": "medina_arch"}, {"frame": "emerald_tablet"}, {"frame": "mushaf_gold"}],
     "description": "Ravza yeşili ve kehribar çerçeve içinde kelime senkronlu hadis-i şerif ve râvi künyesi."},
    {"id": "txt_glass_card_quote", "engine": "glass_card_quote", "category": "KUTSAL_PENCERE", "name": "Buzlu Cam Hikmet Levhası",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "hadith", "peace"], "subtitleBar": False, "minWords": 1,
     "variants": [{"align": "center"}, {"align": "left"}],
     "description": "Yarı-saydam buzlu cam (glassmorphism) kart üzerinde zarif tırnak işaretli italik serif metin."},
    {"id": "txt_parchment_scroll", "engine": "parchment_scroll", "category": "KUTSAL_PENCERE", "name": "Açılan Kadim Parşömen Tomarı",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "knowledge", "time"], "subtitleBar": False, "minWords": 1,
     "variants": [{"tone": "amber"}, {"tone": "ivory"}],
     "description": "Üst ve alt ahşap ruloları açılarak serilen antik parşömen üzerinde mürekkep metin."},
    {"id": "txt_emerald_kitabe", "engine": "emerald_kitabe", "category": "KUTSAL_PENCERE", "name": "Zümrüt Mermer Kitabe Çerçevesi",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["prayer", "sovereignty", "protection"], "subtitleBar": False, "minWords": 1,
     "variants": [{"border": "double_gold"}, {"border": "arch_top"}],
     "description": "Koyu zümrüt mermer dokulu kitabe içinde altın varaklı kelime aydınlanması."},
    {"id": "txt_floating_arabic_badge", "engine": "floating_arabic_badge", "category": "KUTSAL_PENCERE", "name": "Hilâl & Tuğra Nişanlı Kutsal Madalyon Pencere",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "hadith", "prayer", "protection"], "subtitleBar": False, "minWords": 1,
     "variants": [{"crest": "crescent"}, {"crest": "shamsa"}],
     "description": "Üstünde parlayan hilâl/şemse madalyonu bulunan kubbeli kutsal pencere ve altın kelime takibi."},
    {"id": "txt_ayet_kisa_lacivert", "engine": "ayet_kisa_lacivert", "category": "KUTSAL_PENCERE", "name": "Şablon 1: Lacivert-Altın Köşebentli Âyet Penceresi",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "knowledge", "prayer"], "subtitleBar": False, "minWords": 1,
     "variants": [{"tone": "navy_gold"}, {"tone": "midnight_teal"}],
     "description": "Lacivert zemin, altın L-köşebentli üst Arapça/hat levhası ve alt Türkçe Anlamı penceresi."},
    {"id": "txt_ayet_nur_mihrab", "engine": "ayet_nur_mihrab", "category": "KUTSAL_PENCERE", "name": "Şablon 2: Zümrüt Mihrap Kemeri & Nur Süpürme",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "light", "prayer"], "subtitleBar": False, "minWords": 1,
     "variants": [{"frame": "emerald_mihrab"}, {"frame": "gold_mihrab"}],
     "description": "Zümrüt-altın SVG mihrap kemer çerçevesi içinde sağdan sola nur ışık süpürmesi ve cam meâl levhası."},
    {"id": "txt_ayet_mushaf_kelime", "engine": "ayet_mushaf_kelime", "category": "KUTSAL_PENCERE", "name": "Şablon 3: Mushaf Kâğıdında Kelime-Kelime Sütunlar",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "knowledge"], "subtitleBar": False, "minWords": 1,
     "variants": [{"paper": "cream_mushaf"}, {"paper": "warm_parchment"}],
     "description": "Krem Mushaf kâğıdı, Zakirun hat yazı tipi, sağdan sola kelime-kelime Arapça/Türkçe sütunlar ve altın madalyon."},
    {"id": "txt_ayet_gunun_ayeti", "engine": "ayet_gunun_ayeti", "category": "KUTSAL_PENCERE", "name": "Şablon 4: Modern Zümrüt Rozetli Günün Âyeti Kartı",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "prayer", "peace"], "subtitleBar": False, "minWords": 1,
     "variants": [{"accent": "emerald"}, {"accent": "gold"}],
     "description": "Koyu lacivert modern kart, zümrüt 'Günün Âyeti' hap rozeti, iç kutuda Arapça hat ve sekizgen âyet rozeti."},
    {"id": "txt_ayet_acik_mushaf", "engine": "ayet_acik_mushaf", "category": "KUTSAL_PENCERE", "name": "Şablon 6: Çift Sayfalı Açık Mushaf Kitabı",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "knowledge", "city"], "subtitleBar": False, "minWords": 1,
     "variants": [{"spread": "vertical_spread"}],
     "description": "Maun rahle üzerinde açık iki sayfa Mushaf görünümü: üst sayfada Arapça metin, alt sayfada altın kurdeleli meâl."},
    {"id": "txt_ayet_ebru_levha", "engine": "ayet_ebru_levha", "category": "KUTSAL_PENCERE", "name": "Şablon 7: Canlı Ebru Zeminde Hat Levhası",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "peace", "knowledge"], "subtitleBar": False, "minWords": 1,
     "variants": [{"ink": "burgundy_gold"}],
     "description": "Ebru dalgaları üzerine süslü köşebentli hat levhası, bordo-altın bölücü çizgi ve mürekkep netleşmesi."},
    {"id": "txt_ayet_site_temasi", "engine": "ayet_site_temasi", "category": "KUTSAL_PENCERE", "name": "Şablon 8: Saf Cam Modern Âyet Levhası",
     "zone": "center", "roles": ["quote", "body", "finale"], "tags": ["verse", "sound", "prayer"], "subtitleBar": False, "minWords": 1,
     "variants": [{"ui": "dark_emerald"}],
     "description": "Altında zümrüt nur parıltısı taşıyan buzlu cam kart, sûre-âyet mührü ve Arapça/Türkçe senkron aydınlanma."},

    # --- 2. DAKTİLO, HAT & EL YAZISI (5 MOTOR) ------------------------------
    {"id": "txt_typewriter_mono", "engine": "typewriter_mono", "category": "YAZIM", "name": "Mekanik Daktilo & Işıltılı Dikey İmleç",
     "zone": "center", "roles": ["quote", "body", "hook"], "tags": ["knowledge", "time"], "subtitleBar": False, "minWords": 1,
     "variants": [{"cursor": "block"}, {"cursor": "underscore"}],
     "description": "Kutusuz sahne üzerinde sesle senkronize beliren net daktilo tipografisi ve ince ışıklı dikey çizgi imleci."},
    {"id": "txt_reed_pen", "engine": "reed_pen", "category": "YAZIM", "name": "Hattat Kamış Kalemi & Altın Çizgi",
     "zone": "center", "roles": ["quote", "body"], "tags": ["knowledge", "verse", "prayer"], "subtitleBar": False, "minWords": 1,
     "variants": [{"paper": "dark"}, {"paper": "ahar"}],
     "description": "Kutusuz sinema atmosferinde satır satır akıcı şekilde açılan zarif serif kamış kalem tipografisi."},
    {"id": "txt_handwritten_note", "engine": "handwritten_note", "category": "YAZIM", "name": "Tefekkür Defteri El Yazısı Sayfası",
     "zone": "center", "roles": ["body", "finale"], "tags": ["heart", "peace"], "subtitleBar": False, "minWords": 2,
     "variants": [{"tilt": -1.5}, {"tilt": 1.5}],
     "description": "Kenar çizgili sıcak not sayfasında samimi el yazısı estetiğiyle beliren cümleler."},
    {"id": "txt_gold_etch_script", "engine": "gold_etch_script", "category": "YAZIM", "name": "Işık Hüzmesiyle Kazınan Altın Harfler",
     "zone": "lower", "roles": ["body", "hook", "finale"], "tags": ["light", "sovereignty"], "subtitleBar": False, "minWords": 1,
     "variants": [{"glow": "intense"}, {"glow": "soft"}],
     "description": "Karanlık zemin üzerine parlak bir ışık ucuyla kazınarak beliren altın serif kelimeler."},
    {"id": "txt_ink_wash_brush", "engine": "ink_wash_brush", "category": "YAZIM", "name": "Ebru & Fırça Darbesi Mürekkep Akışı",
     "zone": "lower", "roles": ["body", "quote", "finale"], "tags": ["water", "knowledge", "peace"], "subtitleBar": False, "minWords": 1,
     "variants": [{"ink": "indigo_gold"}, {"ink": "emerald_gold"}],
     "description": "Yumuşak fırça darbesi izi üzerinde mürekkep yayılımıyla netleşen kaligrafik serif kelimeler."},

    # --- 3. ZARİF & SİNEMATİK MİNİMAL (8 MOTOR) -----------------------------
    {"id": "txt_word_fade_rise", "engine": "word_fade_rise", "category": "ZARIF", "name": "Süzülerek Yükselen Sinematik Kelimeler",
     "zone": "lower", "roles": ["quote", "body", "finale", "hook"], "tags": ["peace", "prayer", "light"], "subtitleBar": False, "minWords": 1,
     "variants": [{"font": "serif"}, {"font": "sans"}],
     "description": "Kutusuz; her kelime okunduğu anda aşağıdan yumuşakça yükselerek parlar."},
    {"id": "txt_blur_reveal", "engine": "blur_reveal", "category": "ZARIF", "name": "Buğudan Netliğe Kavuşan Cümle (Blur Reveal)",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["fear", "storm", "light"], "subtitleBar": False, "minWords": 1,
     "variants": [{"spacing": "wide"}, {"spacing": "tight"}],
     "description": "Bulanık (blur) başlayan kelimeler konuşma anında kristal netliğine kavuşur."},
    {"id": "txt_cinematic_letterbox", "engine": "cinematic_letterbox", "category": "ZARIF", "name": "Sinema Perdesi (Letterbox) & Film Altyazısı",
     "zone": "full", "roles": ["quote", "body", "finale", "hook"], "tags": ["night", "journey"], "subtitleBar": False, "minWords": 1,
     "variants": [{"bars": 165}, {"bars": 210}],
     "description": "Üst ve alt sinematik siyah barlar açılır; metin film altyazısı zarafetiyle parlar."},
    {"id": "txt_split_mask_reveal", "engine": "split_mask_reveal", "category": "ZARIF", "name": "Işık Çizgisi Arkasından Açılan Satır",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["door", "journey"], "subtitleBar": False, "minWords": 2,
     "variants": [{"from": "left"}, {"from": "right"}],
     "description": "Yatay altın ışık çizgisinin içinden maskelenerek yükselen zarif tipografi."},
    {"id": "txt_neon_outline", "engine": "neon_outline", "category": "ZARIF", "name": "Kontürden Nurla Dolan Harfler",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["light", "night"], "subtitleBar": False, "minWords": 1,
     "variants": [{"weight": 800}, {"weight": 700}],
     "description": "Henüz okunmamış kelimeler ince altın kontür, okunan kelimeler tam dolu beyaz/altın nur."},
    {"id": "txt_spotlight_focus", "engine": "spotlight_focus", "category": "ZARIF", "name": "Karanlıkta Gezen Odak Hâlesi (Spotlight)",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["fear", "night", "heart"], "subtitleBar": False, "minWords": 2,
     "variants": [{"radius": "medium"}, {"radius": "wide"}],
     "description": "Cümle üzerinde gezen yumuşak bir ışık hâlesi sadece o an okunan kelime grubunu aydınlatır."},
    {"id": "txt_sufi_whirl_fade", "engine": "sufi_whirl_fade", "category": "ZARIF", "name": "Hâle İçinde Dairesel Nefes Tipografisi",
     "zone": "lower", "roles": ["body", "finale", "peace"], "tags": ["peace", "prayer", "heart"], "subtitleBar": False, "minWords": 1,
     "variants": [{"halo": "gold"}, {"halo": "cyan"}],
     "description": "İnce bir nur halkası eşliğinde yumuşak kavisle yerine oturan huzurlu kelimeler."},
    {"id": "txt_whisper_glow_pulse", "engine": "whisper_glow_pulse", "category": "ZARIF", "name": "Kalp Atışı & Fısıltı Nuruyla Beliren Satır",
     "zone": "lower", "roles": ["hook", "body", "finale"], "tags": ["heart", "fear", "peace"], "subtitleBar": False, "minWords": 1,
     "variants": [{"pulse": "calm"}, {"pulse": "deep"}],
     "description": "Kalp ritmiyle uyumlu sıcak bir ışık nabzı içinde aydınlanan içsel tefekkür satırları."},

    # --- 1B. EK KUTSAL PENCERE & KİTABE MOTORLARI (4 MOTOR) -------------------
    {"id": "txt_ayet_gold_foil_tablet", "engine": "ayet_gold_foil_tablet", "category": "KUTSAL_PENCERE", "name": "Altın Varak Kabartma Âyet Levhası",
     "zone": "center", "roles": ["quote"], "tags": ["verse", "sovereignty", "prayer"], "subtitleBar": False, "minWords": 1,
     "variants": [{"foil": "royal_gold"}, {"foil": "antique_bronze"}],
     "description": "Zümrüt-lacivert koyu zemin üzerinde ışıldayan varak yaldızlı kutsal kitabe levhası."},
    {"id": "txt_hadis_green_crescent_card", "engine": "hadis_green_crescent_card", "category": "KUTSAL_PENCERE", "name": "Ravza Yeşili & Hilal Mühürlü Hadis Kartı",
     "zone": "center", "roles": ["quote"], "tags": ["hadith", "peace", "prayer"], "subtitleBar": False, "minWords": 1,
     "variants": [{"border": "crescent"}, {"border": "arch"}],
     "description": "Hilal armalı Ravza yeşili kadife çerçevede hadîs-i şerîf sunumu."},
    {"id": "txt_quote_obsidian_engraving", "engine": "quote_obsidian_engraving", "category": "KUTSAL_PENCERE", "name": "Obsidyen Taşına Kazınmış Hikmet Kitabesi",
     "zone": "center", "roles": ["quote", "finale"], "tags": ["knowledge", "sovereignty", "verse"], "subtitleBar": False, "minWords": 1,
     "variants": [{"glow": "amber"}, {"glow": "silver"}],
     "description": "Cilalı siyah mermer yüzeyine altın harflerle oyulup ışık alan hikmet levhası."},
    {"id": "txt_quote_stained_glass_frame", "engine": "quote_stained_glass_frame", "category": "KUTSAL_PENCERE", "name": "Vitray Kemerli Nur Penceresi",
     "zone": "center", "roles": ["quote", "hook"], "tags": ["light", "prayer", "verse"], "subtitleBar": False, "minWords": 1,
     "variants": [{"prism": "emerald"}, {"prism": "sapphire"}],
     "description": "Üstten vitray ışık süzmesi alan zarif cam kemer pencere çerçevesi."},

    # --- 2B. EK DAKTİLO, HAT & YAZIM MOTORLARI (5 MOTOR) --------------------
    {"id": "txt_calligraphy_ink_reveal", "engine": "calligraphy_ink_reveal", "category": "YAZIM", "name": "Mürekkep Damlasıyla Açılan Hat Satırı",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["knowledge", "verse", "prayer"], "subtitleBar": False, "minWords": 2,
     "variants": [{"ink": "gold"}, {"ink": "ebony"}],
     "description": "Kelimeler mürekkep yayılımı ve yumuşak fırça maskesiyle pürüzsüzce belirir."},
    {"id": "txt_carved_stone_chisel", "engine": "carved_stone_chisel", "category": "YAZIM", "name": "Taş Kitabeye Hakkedilen Harfler",
     "zone": "center", "roles": ["hook", "body", "finale"], "tags": ["city", "time", "sovereignty"], "subtitleBar": False, "minWords": 2,
     "variants": [{"stone": "basalt"}, {"stone": "marble"}],
     "description": "Derin gölgeli keski iziyle tek tek parlayarak sabitlenen anıtsal harfler."},
    {"id": "txt_matrix_noor_decode", "engine": "matrix_noor_decode", "category": "YAZIM", "name": "Nurani Harf Çözülümü (Decode Reveal)",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["knowledge", "light", "time"], "subtitleBar": False, "minWords": 2,
     "variants": [{"mode": "gold"}, {"mode": "cyan"}],
     "description": "Kadim harf kıvılcımlarından arınıp netlik kazanan hikmet kelimeleri."},
    {"id": "txt_telegraph_dispatch", "engine": "telegraph_dispatch", "category": "YAZIM", "name": "Arşiv Telgraf Şeridi & Zaman Damgası",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["city", "time", "fear"], "subtitleBar": False, "minWords": 2,
     "variants": [{"tone": "sepia"}, {"tone": "slate"}],
     "description": "Üstte milisaniyeli arşiv başlığı, altta ritmik belgesel karakter dizilimi."},
    {"id": "txt_scroll_type_ribbon", "engine": "scroll_type_ribbon", "category": "YAZIM", "name": "Sarmaşık Rulo Üzerinde Yürüyen Yazı",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["journey", "knowledge", "peace"], "subtitleBar": False, "minWords": 3,
     "variants": [{"direction": "ltr"}, {"direction": "center"}],
     "description": "Açılan ince yatay rulo kâğıt şeridi boyunca akıcı hat yazımı."},

    # --- 3B. EK ZARİF & SİNEMATİK MİNİMAL TİPOGRAFİ (10 MOTOR) --------------
    {"id": "txt_petal_drift_words", "engine": "petal_drift_words", "category": "ZARIF", "name": "Yaprak Gibi Süzülerek Oturan Kelimeler",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["peace", "growth", "heart"], "subtitleBar": False, "minWords": 2,
     "variants": [{"drift": "gentle"}, {"drift": "airy"}],
     "description": "Her kelime hafif süzülme açısıyla yerine konarken okunan kelime parlar."},
    {"id": "txt_horizon_rise_blur", "engine": "horizon_rise_blur", "category": "ZARIF", "name": "Ufuk Çizgisi Ardından Doğan Tipografi",
     "zone": "lower", "roles": ["hook", "body", "finale"], "tags": ["light", "journey", "peace"], "subtitleBar": False, "minWords": 2,
     "variants": [{"glow": "warm"}, {"glow": "moon"}],
     "description": "İnce parlayan ufuk şeridinin arkasından güneş gibi doğan satırlar."},
    {"id": "txt_letter_spacing_breathe", "engine": "letter_spacing_breathe", "category": "ZARIF", "name": "Genişleyen Nefes Aralıklı Başlık (Kerning Breathe)",
     "zone": "center", "roles": ["hook", "finale"], "tags": ["sovereignty", "peace", "time"], "subtitleBar": False, "minWords": 1,
     "variants": [{"spread": "wide"}, {"spread": "cinema"}],
     "description": "Harf araları sinema afişi gibi ağırça açılıp odaklanan vakur başlık stili."},
    {"id": "txt_glass_prism_refract", "engine": "glass_prism_refract", "category": "ZARIF", "name": "Kristal Prizma Işık Kırılımı Tipografisi",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["light", "knowledge", "freedom"], "subtitleBar": False, "minWords": 2,
     "variants": [{"tint": "prism"}, {"tint": "diamond"}],
     "description": "Saydam cam şeridin arkasından ince altın kırılma çizgisiyle okunan sözler."},
    {"id": "txt_mirror_reflection_text", "engine": "mirror_reflection_text", "category": "ZARIF", "name": "Su Aynası Yansımalı Tefekkür Metni",
     "zone": "center", "roles": ["body", "finale"], "tags": ["water", "peace", "heart"], "subtitleBar": False, "minWords": 2,
     "variants": [{"reflect": "soft"}, {"reflect": "rippled"}],
     "description": "Altında su üzerindeki silik aksini taşıyan dingin tipografi."},
    {"id": "txt_halo_orbit_subtitle", "engine": "halo_orbit_subtitle", "category": "ZARIF", "name": "Altın Hâle Yörüngeli Odak Satırı",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["prayer", "night", "light"], "subtitleBar": False, "minWords": 2,
     "variants": [{"ring": "thin"}, {"ring": "double"}],
     "description": "Okunan kelimenin etrafında ince dönen ışık halkasıyla seçilen vurgu."},
    {"id": "txt_gold_shimmer_sweep", "engine": "gold_shimmer_sweep", "category": "ZARIF", "name": "Altın Varak Işık Süpürmeli Sözler",
     "zone": "lower", "roles": ["hook", "body", "finale"], "tags": ["verse", "sovereignty", "light"], "subtitleBar": False, "minWords": 2,
     "variants": [{"speed": "slow"}, {"speed": "bright"}],
     "description": "Kelimeler üzerinden sürekli akan canlı altın parıltı taraması."},
    {"id": "txt_scale_whisper_focus", "engine": "scale_whisper_focus", "category": "ZARIF", "name": "Yakınlaşan Odak & Fısıltı Büyümesi",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["heart", "peace", "prayer"], "subtitleBar": False, "minWords": 2,
     "variants": [{"zoom": "subtle"}, {"zoom": "deep"}],
     "description": "Aktif kelime nazikçe öne büyürken geçmiş kelimeler sükûnete çekilir."},
    {"id": "txt_curtain_word_drop", "engine": "curtain_word_drop", "category": "ZARIF", "name": "Görünmez Perdeden İnen Vakarlı Kelimeler",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["door", "sovereignty", "knowledge"], "subtitleBar": False, "minWords": 2,
     "variants": [{"dir": "down"}, {"dir": "up"}],
     "description": "Maskelenmiş çerçeveden pürüzsüz kaymayla inip yerleşen kelimeler."},
    {"id": "txt_mist_unveil_serif", "engine": "mist_unveil_serif", "category": "ZARIF", "name": "Sabah Sisi İçinden Süzülen Serif",
     "zone": "center", "roles": ["body", "finale"], "tags": ["peace", "night", "heart"], "subtitleBar": False, "minWords": 2,
     "variants": [{"density": "light"}, {"density": "veil"}],
     "description": "Hafif bulanıklıktan berrak merkeze doğru yavaşça netleşen şiirsel satır."},

    # --- 4. BELGESEL, DERGİ & EDİTORYAL (5 MOTOR) ---------------------------
    {"id": "txt_lower_third", "engine": "lower_third", "category": "EDITORYAL", "name": "Belgesel Alt Bant (Broadcast Lower-Third)",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["knowledge", "city"], "subtitleBar": False, "minWords": 1,
     "variants": [{"side": "left"}, {"side": "right"}],
     "description": "Sol/sağ dikey altın aksan barı, konu başlığı rozeti ve belgesel tipografisi."},
    {"id": "txt_editorial_keyword", "engine": "editorial_keyword", "category": "EDITORYAL", "name": "Dergi Kapağı Serif Anahtar Kelime",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["sovereignty", "knowledge"], "subtitleBar": False, "minWords": 2,
     "variants": [{"style": "outline"}, {"style": "solid"}],
     "description": "Üstte zarif serif anahtar kavram ve sahne numarası, altta tam cümle akışı."},
    {"id": "txt_karaoke_underline", "engine": "karaoke_underline", "category": "EDITORYAL", "name": "Akan Altın Çizgi Takibi (Underline Flow)",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["sound", "prayer"], "subtitleBar": False, "minWords": 2,
     "variants": [{"thickness": 5}, {"thickness": 8}],
     "description": "Okunan kelimenin altında kesintisiz kayan parlak altın vurgu çizgisi."},
    {"id": "txt_calligraphy_ribbon", "engine": "calligraphy_ribbon", "category": "EDITORYAL", "name": "Kemerli Şerit & Kitabe Bandı",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["city", "prayer", "peace"], "subtitleBar": False, "minWords": 2,
     "variants": [{"theme": "gold"}, {"theme": "emerald"}],
     "description": "İnce altın kenarlıklı yatay kitabe şeridi içinde klasik serif metin akışı."},
    {"id": "txt_golden_bracket_frame", "engine": "golden_bracket_frame", "category": "EDITORYAL", "name": "Altın Köşebentli (Bracket) Belgesel Çerçevesi",
     "zone": "lower", "roles": ["body", "hook", "finale"], "tags": ["knowledge", "sovereignty", "city"], "subtitleBar": False, "minWords": 2,
     "variants": [{"corners": "ornate"}, {"corners": "minimal"}],
     "description": "Dört köşesinde zarif altın L-köşebentler açılan sinematik belgesel metin kutusu."},

    # --- 5. ŞİİRSEL & DİZE AKIŞI (3 MOTOR) ----------------------------------
    {"id": "txt_vertical_poem", "engine": "vertical_poem", "category": "SIIRSEL", "name": "Mısra Mısra Açılan Şiir Dizeleri",
     "zone": "center", "roles": ["body", "finale"], "tags": ["heart", "peace", "night"], "subtitleBar": False, "minWords": 4,
     "variants": [{"perLine": 2}, {"perLine": 3}],
     "description": "Cümleyi 2-3 kelimelik şiir mısralarına böler; her mısra sırayla kayarak aydınlanır."},
    {"id": "txt_wave_serif_flow", "engine": "wave_serif_flow", "category": "SIIRSEL", "name": "Dalga Ritminde Nefes Alan Satırlar",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["water", "peace", "sound"], "subtitleBar": False, "minWords": 2,
     "variants": [{"amp": 6}, {"amp": 10}],
     "description": "Kelimelerin su dalgası gibi yumuşak bir faz farkıyla yükselip alçaldığı dingin tipografi."},
    {"id": "txt_dual_horizon_split", "engine": "dual_horizon_split", "category": "SIIRSEL", "name": "Ufuk Çizgisi Üst/Alt İkili Mısra Açılışı",
     "zone": "center", "roles": ["body", "finale", "hook"], "tags": ["journey", "light", "peace"], "subtitleBar": False, "minWords": 4,
     "variants": [{"line": "gold"}, {"line": "emerald"}],
     "description": "Ortadaki ince altın ufuk çizgisinin üstünde ilk mısra, altında ikinci mısra simetrik olarak açılır."},

    # --- 6. İNFOGRAFİK & KARŞILAŞTIRMA (3 MOTOR) ----------------------------
    {"id": "txt_infographic_steps", "engine": "infographic_steps", "category": "INFOGRAFIK", "name": "01 · 02 · 03 Hikmet Basamak Kartları",
     "zone": "center", "roles": ["body"], "tags": ["journey", "knowledge"], "subtitleBar": False, "minWords": 5,
     "variants": [{"numbering": "digits"}, {"numbering": "roman"}],
     "description": "Cümleyi numaralı aşama kartlarına böler; ses ilerledikçe ilgili kart parlar."},
    {"id": "txt_two_column_compare", "engine": "two_column_compare", "category": "INFOGRAFIK", "name": "İki Sütunlu Hakikat Karşılaştırması",
     "zone": "center", "roles": ["body"], "tags": ["justice", "fear", "peace"], "subtitleBar": False, "minWords": 5,
     "variants": [{"divider": "arrow"}, {"divider": "scale"}],
     "description": "Cümlenin ilk yarısını sol kartta, ikinci yarısını sağ kartta karşılaştırmalı olarak açar."},
    {"id": "txt_timeline_milestone", "engine": "timeline_milestone", "category": "INFOGRAFIK", "name": "Zaman Ekseni & Menzil Noktası Kartı",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["time", "journey", "knowledge"], "subtitleBar": False, "minWords": 3,
     "variants": [{"nodes": 3}, {"nodes": 4}],
     "description": "Üstte ışıklı menzil düğümleriyle ilerleyen zaman ekseni ve altında senkronize açıklama metni."},

    # --- 7. CAPCUT & KİNETİK VURGU (2 MOTOR — VİDEODA EN FAZLA 2 KEZ!) -------
    {"id": "txt_capcut_pop", "engine": "capcut_pop", "category": "KINETIK", "name": "CapCut Büyük Harf Kelime Vurgusu",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["fear", "storm"], "subtitleBar": True, "minWords": 2,
     "variants": [{"mode": "pop"}, {"mode": "zoom_punch"}, {"mode": "blur_focus"}],
     "description": "Sadece en çarpıcı 1-2 sahnede okunan kelimeyi büyük harfle yaylandırarak vurgular."},
    # --- 4B. EK BELGESEL & EDİTORYAL MOTORLAR (7 MOTOR) ----------------------
    {"id": "txt_chapter_roman_card", "engine": "chapter_roman_card", "category": "EDITORYAL", "name": "Bölüm Numarası & Kitap Faslı Kartı",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["knowledge", "city", "time"], "subtitleBar": False, "minWords": 2,
     "variants": [{"numeral": "roman"}, {"numeral": "classic"}],
     "description": "Üstte Romen rakamlı fasıl numarası taşıyan aristokrat belgesel kartı."},
    {"id": "txt_magazine_pull_quote", "engine": "magazine_pull_quote", "category": "EDITORYAL", "name": "Prestij Dergi Çift Tırnak Alıntısı",
     "zone": "center", "roles": ["body", "quote", "finale"], "tags": ["knowledge", "justice", "heart"], "subtitleBar": False, "minWords": 3,
     "variants": [{"accent": "gold"}, {"accent": "emerald"}],
     "description": "Dev altın tırnak sembolüyle dengelenmiş yüksek kontrastlı editoryal metin."},
    {"id": "txt_split_badge_ticker", "engine": "split_badge_ticker", "category": "EDITORYAL", "name": "Bölünmüş Başlık Bandı & İlerleme Barı",
     "zone": "lower", "roles": ["body", "hook"], "tags": ["sound", "city", "journey"], "subtitleBar": False, "minWords": 2,
     "variants": [{"align": "left"}, {"align": "center"}],
     "description": "Altında canlı sahne ilerleme çizgisi akan modern belgesel bilgi şeridi."},
    {"id": "txt_doc_footnote_slate", "engine": "doc_footnote_slate", "category": "EDITORYAL", "name": "Arşiv Dipnotu & Koyu Müze Plaketi",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["knowledge", "city", "time"], "subtitleBar": False, "minWords": 2,
     "variants": [{"border": "brass"}, {"border": "ivory"}],
     "description": "Müze eseri etiketi estetiğinde çerçevelenmiş sakin tarihî anlatım kutusu."},
    {"id": "txt_illuminated_drop_cap", "engine": "illuminated_drop_cap", "category": "EDITORYAL", "name": "Tezhipli Dev Baş Harf (Drop-Cap) Kitabesi",
     "zone": "lower", "roles": ["hook", "body", "finale"], "tags": ["verse", "knowledge", "sovereignty"], "subtitleBar": False, "minWords": 3,
     "variants": [{"cap": "gold_square"}, {"cap": "emerald_seal"}],
     "description": "Cümlenin ilk harfini tezhipli bir altın mühür kutusu içinde öne çıkaran klasik stil."},
    {"id": "txt_arch_caption_plaque", "engine": "arch_caption_plaque", "category": "EDITORYAL", "name": "Selçuklu Kemerli Alt Başlık Plaketi",
     "zone": "lower", "roles": ["body", "finale"], "tags": ["city", "prayer", "protection"], "subtitleBar": False, "minWords": 2,
     "variants": [{"tone": "midnight"}, {"tone": "teal"}],
     "description": "Üst ortası hafif sivri kemer taçlı koyu zümrüt/lacivert alt yazı levhası."},
    {"id": "txt_dual_accent_pill_bar", "engine": "dual_accent_pill_bar", "category": "EDITORYAL", "name": "Çift Renkli Vurgu Kapsülü & Başlık",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["justice", "door", "light"], "subtitleBar": False, "minWords": 2,
     "variants": [{"theme": "amber"}, {"theme": "turquoise"}],
     "description": "Anahtar kelimeleri parlayan yumuşak kapsüller içinde yakalayan modern şerit."},

    # --- 5B. EK ŞİİRSEL & DİZE AKIŞI (5 MOTOR) ------------------------------
    {"id": "txt_staircase_verse_cascade", "engine": "staircase_verse_cascade", "category": "SIIRSEL", "name": "Basamaklı Merdiven Mısra Açılışı",
     "zone": "center", "roles": ["body", "finale"], "tags": ["journey", "heart", "peace"], "subtitleBar": False, "minWords": 4,
     "variants": [{"step": "diagonal"}, {"step": "indent"}],
     "description": "Her mısra bir alt basamağa kademeli kayarak yükselen anlam merdiveni kurar."},
    {"id": "txt_pendulum_couplet", "engine": "pendulum_couplet", "category": "SIIRSEL", "name": "Sağ-Sol Sarkaç Ritminde İkili Beyit",
     "zone": "center", "roles": ["body", "finale"], "tags": ["justice", "time", "peace"], "subtitleBar": False, "minWords": 4,
     "variants": [{"balance": "opposite"}, {"balance": "calm"}],
     "description": "İki beyit satırı zıt yönlerden zarifçe gelip merkez ekseninde dengeye oturur."},
    {"id": "txt_centered_halo_stanza", "engine": "centered_halo_stanza", "category": "SIIRSEL", "name": "Sekizgen Madalyon İçi Kısa Kıta",
     "zone": "center", "roles": ["hook", "body", "finale"], "tags": ["prayer", "peace", "verse"], "subtitleBar": False, "minWords": 3,
     "variants": [{"frame": "ornate"}, {"frame": "minimal"}],
     "description": "Dairesel tezhip ışığı önünde dikey hizalanmış nefesli şiir kıtası."},
    {"id": "txt_echo_shadow_couplet", "engine": "echo_shadow_couplet", "category": "SIIRSEL", "name": "Derin Yankılı Çift Katmanlı Dize",
     "zone": "center", "roles": ["body", "finale"], "tags": ["sound", "night", "heart"], "subtitleBar": False, "minWords": 3,
     "variants": [{"echo": "gold"}, {"echo": "silver"}],
     "description": "Arka planda büyük saydam yankı gölgesiyle derinlik kazanan mısra sunumu."},
    {"id": "txt_rising_breath_lines", "engine": "rising_breath_lines", "category": "SIIRSEL", "name": "Seher Vakti Yükselen İnce Dize Akışı",
     "zone": "center", "roles": ["body", "finale"], "tags": ["prayer", "peace", "light"], "subtitleBar": False, "minWords": 3,
     "variants": [{"pace": "serene"}, {"pace": "warm"}],
     "description": "Satırlar arası nefes boşluğuyla ağır ağır yukarı doğru açılan sükûnet dizeleri."},

    # --- 6B. EK İNFOGRAFİK & HİKMET KARTLARI (3 MOTOR) ----------------------
    {"id": "txt_radial_insight_ring", "engine": "radial_insight_ring", "category": "INFOGRAFIK", "name": "Dairesel Kavram Halkası & Merkez Öz",
     "zone": "center", "roles": ["body"], "tags": ["knowledge", "sovereignty", "prayer"], "subtitleBar": False, "minWords": 4,
     "variants": [{"nodes": 4}, {"nodes": 6}],
     "description": "Anahtar kavramları ışıklı bir çember yörüngesinde sırayla parlatan hikmet diyagramı."},
    {"id": "txt_stat_callout_pillar", "engine": "stat_callout_pillar", "category": "INFOGRAFIK", "name": "Sütunlu Vurgu Kartı & Kavram Başlığı",
     "zone": "center", "roles": ["body", "hook"], "tags": ["justice", "time", "city"], "subtitleBar": False, "minWords": 4,
     "variants": [{"columns": 3}, {"columns": 2}],
     "description": "Dikey altın sütun kartlarıyla kelimeleri mimari bir düzenle sıralar."},
    {"id": "txt_cause_effect_bridge", "engine": "cause_effect_bridge", "category": "INFOGRAFIK", "name": "Sebep → Hikmet Geçiş Köprüsü Kartı",
     "zone": "center", "roles": ["body"], "tags": ["knowledge", "door", "freedom"], "subtitleBar": False, "minWords": 4,
     "variants": [{"arrow": "gold"}, {"arrow": "emerald"}],
     "description": "Sol kutudan sağ sonuca altın ışık köprüsüyle bağlanan sebep-hikmet kartı."},

    # --- 7B. EK CAPCUT & KİNETİK VURGU (2 MOTOR — VİDEODA MAKS. 2 KEZ!) ---
    {"id": "txt_capcut_highlighter", "engine": "capcut_highlighter", "category": "KINETIK", "name": "CapCut Fosforlu Vurgu Kutusu",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["fear", "door"], "subtitleBar": True, "minWords": 2,
     "variants": [{"mode": "highlighter"}, {"mode": "stamp_gold"}],
     "description": "Okunan anahtar kelimenin arkasına sarı/altın fosforlu vurgu kutusu çizer."},
    {"id": "txt_capcut_3d_flip", "engine": "capcut_3d_flip", "category": "KINETIK", "name": "CapCut 3D Perspektif Kelime Dönüşü",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["fear", "storm", "sovereignty"], "subtitleBar": True, "minWords": 2,
     "variants": [{"axis": "X"}, {"axis": "Y"}],
     "description": "Okunan anahtar kelimeleri 3 boyutlu yaylı perspektifle ekrana vuran dinamik vurgu."},
    {"id": "txt_capcut_slam_gold", "engine": "capcut_slam_gold", "category": "KINETIK", "name": "CapCut Altın Mühür Darbesi (Gold Slam)",
     "zone": "lower", "roles": ["hook", "body"], "tags": ["sovereignty", "freedom", "door"], "subtitleBar": True, "minWords": 2,
     "variants": [{"flash": "gold"}, {"flash": "crimson"}],
     "description": "Sadece en çarpıcı sahnede okunan kelimeyi tok altın parlama darbesiyle mühürler."},
]


def _copy_text_skill(skill: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(skill)
    if isinstance(out.get("roles"), list):
        out["roles"] = list(out["roles"])
    if isinstance(out.get("tags"), list):
        out["tags"] = list(out["tags"])
    if isinstance(out.get("variants"), list):
        out["variants"] = [dict(v) if isinstance(v, dict) else v for v in out["variants"]]
    return out


def resolve_text_skill(skill_id_or_engine: str) -> Optional[Dict[str, Any]]:
    """Metin animasyonu skill'ini `id` veya `engine` adına göre Türkçe uyumlu arar."""
    norm = fold_tr_lower(skill_id_or_engine).strip()
    if not norm:
        return None
    for s in TEXT_SKILLS:
        if fold_tr_lower(str(s.get("id") or "")) == norm or fold_tr_lower(str(s.get("engine") or "")) == norm:
            return _copy_text_skill(s)
    return None


def text_catalog() -> Dict[str, Any]:
    cats = []
    for c in TEXT_CATEGORIES:
        items = []
        for s in TEXT_SKILLS:
            if s.get("category") == c["id"]:
                item = _copy_text_skill(s)
                item["variantCount"] = len(item.get("variants") or [{}])
                items.append(item)
        cats.append({**c, "count": len(items), "limit": TEXT_CATEGORY_LIMITS.get(c["id"]), "skills": items})
    return {
        "total_text_skills": len(TEXT_SKILLS),
        "text_variants": sum(len(s.get("variants") or [{}]) for s in TEXT_SKILLS),
        "categories": cats,
    }
