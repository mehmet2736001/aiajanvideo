"""
NEXUS — Kur'an Âyeti ve Kelime-Kelime Arapça/Türkçe Veri Servisi
================================================================
E:/Skills/videolar ayet gösterimi içindeki 16-ayet-verisi-turso-csv yapısıyla uyumlu:
  1. Yerel CSV (core/data/quran_words.csv — Fâtiha kelimeleri) + dahili çevrimdışı Mushaf sözlüğü
  2. İsteğe bağlı Turso / libSQL HTTP pipeline (QURAN_TURSO_URL + QURAN_TURSO_TOKEN veya data/turso_quran_secret.json)
  3. Âyet sahnelerini arabicText, arabicWords ([{arapca, turkce}]), surahName, surahNo, ayahNo ile zenginleştirir.
"""

from __future__ import annotations

import csv
import json
import os
import re
import unicodedata
import urllib.request
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple
from core.utils import fold_tr_lower

try:
    import requests as _requests
except ImportError:  # pragma: no cover
    _requests = None

_STDLIB_URLOPEN = urllib.request.urlopen
_TURSO_SESSION: Any = None


def _get_turso_session() -> Any:
    global _TURSO_SESSION
    if _requests is not None and _TURSO_SESSION is None:
        _TURSO_SESSION = _requests.Session()
    return _TURSO_SESSION

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CSV_WORDS_PATH = os.path.join(BASE_DIR, "core", "data", "quran_words.csv")
TURSO_QURAN_SECRET_PATH = os.path.join(BASE_DIR, "data", "turso_quran_secret.json")

# 114 Sûre Adı (Resmî Türkçe / Diyanet imlası — index 1..114)
SURAH_NAMES: List[str] = [
    "",
    "Fâtiha", "Bakara", "Âl-i İmrân", "Nisâ", "Mâide", "En'âm", "A'râf", "Enfâl",
    "Tevbe", "Yûnus", "Hûd", "Yûsuf", "Ra'd", "İbrâhim", "Hicr", "Nahl",
    "İsrâ", "Kehf", "Meryem", "Tâhâ", "Enbiyâ", "Hac", "Mü'minûn", "Nûr",
    "Furkân", "Şuarâ", "Neml", "Kasas", "Ankebût", "Rûm", "Lokmân", "Secde",
    "Ahzâb", "Sebe'", "Fâtır", "Yâsîn", "Sâffât", "Sâd", "Zümer", "Mü'min",
    "Fussilet", "Şûrâ", "Zuhruf", "Duhân", "Câsiye", "Ahkâf", "Muhammed", "Fetih",
    "Hucurât", "Kâf", "Zâriyât", "Tûr", "Necm", "Kamer", "Rahmân", "Vâkıa",
    "Hadîd", "Mücâdele", "Haşr", "Mümtehine", "Saff", "Cum'a", "Münâfikûn", "Teğâbün",
    "Talâk", "Tahrîm", "Mülk", "Kalem", "Hâkka", "Meâric", "Nûh", "Cin",
    "Müzzemmil", "Müddessir", "Kıyâme", "İnsân", "Mürselât", "Nebe'", "Nâziât", "Abese",
    "Tekvîr", "İnfitâr", "Mutaffifîn", "İnşikâk", "Burûc", "Târık", "A'lâ", "Gâşiye",
    "Fecr", "Beled", "Şems", "Leyl", "Duhâ", "İnşirâh", "Tîn", "Alak",
    "Kadir", "Beyyine", "Zilzâl", "Âdiyât", "Kâria", "Tekâsür", "Asr", "Hümeze",
    "Fîl", "Kureyş", "Mâûn", "Kevser", "Kâfirûn", "Nasr", "Tebbet", "İhlâs",
    "Felak", "Nâs",
]


def _norm_tr(text: str) -> str:
    t = fold_tr_lower(text)
    for a, b in (("â", "a"), ("î", "i"), ("û", "u"), ("ê", "e"), ("'", ""), ("’", ""), ("-", " ")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()


def upper_tr_turkish(text: str) -> str:
    """Türkçe `i/i\\u0307 -> İ` ve `ı -> I` kuralını koruyarak büyük harfe çevirir."""
    return (text or "").replace("i\u0307", "İ").replace("i", "İ").replace("ı", "I").upper()


def format_canonical_surah_label(surah_no: int) -> str:
    """1..114 arası sûre numarasını resmî şapkalı büyük Türkçe başlığa çevirir."""
    if not (1 <= int(surah_no) < len(SURAH_NAMES)):
        return "KUR'ÂN-I KERÎM"
    return f"{upper_tr_turkish(SURAH_NAMES[int(surah_no)])} SÛRESİ"


_TAJWEED_TAG_RE = re.compile(r"<[^>]+>")


def strip_tajweed_tags(text: str) -> str:
    """`quran_tajweed` içindeki `<tajweed ...>` etiketlerini kaldırır."""
    return _clean_arabic_text(_TAJWEED_TAG_RE.sub("", str(text or "")))


def _clean_turkish_gloss(raw: str) -> str:
    """Kelime meâlindeki `''` kaçış tırnaklarını ve çoklu ünlem varyantlarını temizler."""
    txt = re.sub(r"\s+", " ", str(raw or "").replace("''", "'")).strip()
    if txt.startswith("EY/HEY/AH "):
        txt = "Ey " + txt[len("EY/HEY/AH "):]
    elif txt == "EY/HEY/AH":
        txt = "Ey"
    return txt


def _clean_arabic_text(text: str) -> str:
    """Arapça Mushaf harekelerini koruyarak zero-width karakter ve çift boşlukları temizler."""
    cleaned = re.sub(r"[\u200b-\u200d\ufeff]", "", str(text or ""))
    cleaned = unicodedata.normalize("NFC", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


# Sûre adı varyasyonları -> surah_id
_SURAH_ALIASES: Dict[str, int] = {}
for _idx, _sname in enumerate(SURAH_NAMES):
    if _idx == 0:
        continue
    _SURAH_ALIASES[_norm_tr(_sname)] = _idx
    _ascii = (
        _norm_tr(_sname)
        .replace("ş", "s").replace("ğ", "g").replace("ü", "u")
        .replace("ö", "o").replace("ç", "c").replace("ı", "i")
    )
    _SURAH_ALIASES[_ascii] = _idx
_SURAH_ALIASES.update({
    "fatiha": 1, "bakara": 2, "al i imran": 3, "ali imran": 3, "rad": 13,
    "kehf": 18, "yasin": 36, "zariyat": 51, "rahman": 55, "mulk": 67,
    "muzzemmil": 73, "duha": 93, "insirah": 94, "alak": 96, "kadir": 97,
    "asr": 103, "kevser": 108, "ihlas": 112, "felak": 113, "nas": 114,
})


# Çevrimdışı meşhur âyetler & kısa sûreler (kelime-kelime Arapça + Türkçe)
BUILTIN_VERSES: Dict[Tuple[int, int], List[Tuple[str, str]]] = {
    # 114. Nâs Sûresi
    (114, 1): [("قُلْ", "De ki:"), ("أَعُوذُ", "Sığınırım"), ("بِرَبِّ", "Rabbine"), ("النَّاسِ", "insanların")],
    (114, 2): [("مَلِكِ", "Melikine (hükümdarına)"), ("النَّاسِ", "insanların")],
    (114, 3): [("إِلَٰهِ", "İlâhına"), ("النَّاسِ", "insanların")],
    (114, 4): [("مِنْ", "Şerrinden"), ("شَرِّ", "kötülüğünden"), ("الْوَسْوَاسِ", "vesvese verenin"), ("الْخَنَّاسِ", "sinsi")],
    (114, 5): [("الَّذِي", "O ki"), ("يُوَسْوِسُ", "vesvese verir"), ("فِي", "içine"), ("صُدُورِ", "göğüslerinin"), ("النَّاسِ", "insanların")],
    (114, 6): [("مِنَ", "Gerek"), ("الْجِنَّةِ", "cinlerden"), ("وَالنَّاسِ", "ve gerek insanlardan")],
    # 113. Felak Sûresi
    (113, 1): [("قُلْ", "De ki:"), ("أَعُوذُ", "Sığınırım"), ("بِرَبِّ", "Rabbine"), ("الْفَلَقِ", "sabahın (felakın)")],
    (113, 2): [("مِنْ", "Şerrinden"), ("شَرِّ", "kötülüğünden"), ("مَا", "şeylerin"), ("خَلَقَ", "yarattığı")],
    (113, 3): [("وَمِنْ", "Ve şerrinden"), ("شَرِّ", "kötülüğünden"), ("غَاسِقٍ", "karanlık gecenin"), ("إِذَا", "zaman"), ("وَقَبَ", "bastırdığı")],
    (113, 4): [("وَمِنْ", "Ve şerrinden"), ("شَرِّ", "kötülüğünden"), ("النَّفَّاثَاتِ", "üfürenlerin"), ("فِي", "içine"), ("الْعُقَدِ", "düğümlere")],
    (113, 5): [("وَمِنْ", "Ve şerrinden"), ("شَرِّ", "kötülüğünden"), ("حَاسِدٍ", "hasetçinin"), ("إِذَا", "zaman"), ("حَسَدَ", "haset ettiği")],
    # 112. İhlâs Sûresi
    (112, 1): [("قُلْ", "De ki:"), ("هُوَ", "O"), ("اللَّهُ", "Allah"), ("أَحَدٌ", "tektir")],
    (112, 2): [("اللَّهُ", "Allah"), ("الصَّمَدُ", "Samed'dir (her şey O'na muhtaçtır)")],
    (112, 3): [("لَمْ", "Doğurmamıştır"), ("يَلِدْ", "doğurmadı"), ("وَلَمْ", "ve"), ("يُولَدْ", "doğurulmamıştır")],
    (112, 4): [("وَلَمْ", "Ve yoktur"), ("يَكُنْ", "olmamıştır"), ("لَهُ", "O'na"), ("كُفُوًا", "denk"), ("أَحَدٌ", "hiçbir kimse")],
    # 108. Kevser Sûresi
    (108, 1): [("إِنَّا", "Şüphesiz biz"), ("أَعْطَيْنَاكَ", "sana verdik"), ("الْكَوْثَرَ", "Kevser'i")],
    (108, 2): [("فَصَلِّ", "O hâlde namaz kıl"), ("لِرَبِّكَ", "Rabbin için"), ("وَانْحَرْ", "ve kurban kes")],
    (108, 3): [("إِنَّ", "Muhakkak ki"), ("شَانِئَكَ", "sana kin besleyen"), ("هُوَ", "ta kendisidir"), ("الْأَبْتَرُ", "soyu kesik olan")],
    # 103. Asr Sûresi
    (103, 1): [("وَالْعَصْرِ", "Asra (zamana) yemin olsun ki")],
    (103, 2): [("إِنَّ", "Şüphesiz"), ("الْإِنْسَانَ", "insan"), ("لَفِي", "gerçekten içindedir"), ("خُسْرٍ", "ziyan")],
    (103, 3): [("إِلَّا", "Ancak müstesna"), ("الَّذِينَ", "o kimseler"), ("آمَنُوا", "iman edip"), ("وَعَمِلُوا", "ve işleyenler"), ("الصَّالِحَاتِ", "salih ameller"), ("وَتَوَاصَوْا", "birbirine tavsiye edenler"), ("بِالْحَقِّ", "hakkı"), ("وَتَوَاصَوْا", "ve tavsiye edenler"), ("بِالصَّبْرِ", "sabrı")],
    # Seçme hikmet âyetleri
    (94, 5): [("فَإِنَّ", "Şüphesiz"), ("مَعَ", "ile beraber"), ("الْعُسْرِ", "zorluk"), ("يُسْرًا", "bir kolaylık vardır")],
    (94, 6): [("إِنَّ", "Muhakkak ki"), ("مَعَ", "ile beraber"), ("الْعُسْرِ", "zorluk"), ("يُسْرًا", "bir kolaylık vardır")],
    (13, 28): [("أَلَا", "Biliniz ki"), ("بِذِكْرِ", "anmakla"), ("اللَّهِ", "Allah'ı"), ("تَطْمَئِنُّ", "huzur bulur"), ("الْقُلُوبُ", "kalpler")],
    (2, 255): [("اللَّهُ", "Allah"), ("لَا", "yoktur"), ("إِلَٰهَ", "ilâh"), ("إِلَّا", "başka"), ("هُوَ", "O'ndan"), ("الْحَيُّ", "Diridir"), ("الْقَيُّومُ", "Kayyûm'dur")],
    (2, 286): [("لَا", "Yüklemez"), ("يُكَلِّفُ", "sorumlu tutmaz"), ("اللَّهُ", "Allah"), ("نَفْسًا", "hiçbir kimseye"), ("إِلَّا", "dışında"), ("وُسْعَهَا", "gücünün")],
    (39, 53): [("لَا", "Kesmeyin"), ("تَقْنَطُوا", "ümidinizi"), ("مِنْ", "-dan"), ("رَحْمَةِ", "rahmetinden"), ("اللَّهِ", "Allah'ın")],
    (73, 4): [("أَوْ", "Yahut"), ("زِدْ", "artır"), ("عَلَيْهِ", "ona"), ("وَرَتِّلِ", "ve ağır ağır oku"), ("الْقُرْآنَ", "Kur'ân'ı"), ("تَرْتِيلًا", "tane tane")],
    (2, 186): [("فَإِنِّي", "Şüphesiz ben"), ("قَرِيبٌ", "çok yakınım"), ("أُجِيبُ", "icabet ederim"), ("دَعْوَةَ", "duasına"), ("الدَّاعِ", "dua edenin")],
}

# Türkçe alıntı cümlesinden sık geçen âyet eşleştirme anahtarları
_TEXT_PHRASE_MAP: List[Tuple[str, Tuple[int, int]]] = [
    ("insanlarin rabbine siginirim", (114, 1)),
    ("insanlarin melikine", (114, 2)),
    ("insanlarin ilahina", (114, 3)),
    ("sinsi vesvese", (114, 4)),
    ("insanlarin goguslerine vesvese", (114, 5)),
    ("cinlerden ve insanlardan", (114, 6)),
    ("sabahin rabbine siginirim", (113, 1)),
    ("haset ettigi zaman", (113, 5)),
    ("de ki o allah birdir", (112, 1)),
    ("o allah birdir", (112, 1)),
    ("o allah tektir", (112, 1)),
    ("allah ahad", (112, 1)),
    ("allah sameddir", (112, 2)),
    ("sameddir", (112, 2)),
    ("hicbir seye muhtac olmayan", (112, 2)),
    ("dogmamis ve dogurmamistir", (112, 3)),
    ("dogmamistir, dogurulmamistir", (112, 3)),
    ("dogmamistir dogurulmamistir", (112, 3)),
    ("dogurmamis, dogurulmamis", (112, 3)),
    ("dogurmamis ve dogurulmamis", (112, 3)),
    ("dogurulmamis", (112, 3)),
    ("esi ve benzeri yoktur", (112, 4)),
    ("dengi bulunmayan", (112, 4)),
    ("hicbir dengi yoktur", (112, 4)),
    ("asra yemin olsun", (103, 1)),
    ("insan gercekten ziyan", (103, 2)),
    ("hakki ve sabri tavsiye", (103, 3)),
    ("zorlukla beraber kolaylik", (94, 5)),
    ("her zorlukla beraber bir kolaylik", (94, 5)),
    ("kalpler ancak allahi anmakla", (13, 28)),
    ("kalpler yalnizca allahin zikriyle", (13, 28)),
    ("allahi anmakla huzur bulur", (13, 28)),
    ("hicbir nefse gucunun ustunde", (2, 286)),
    ("kimseye gucunun yeteceginden fazlasini", (2, 286)),
    ("allahin rahmetinden umit kesmeyin", (39, 53)),
    ("kurani tane tane oku", (73, 4)),
    ("ben kullarima cok yakinim", (2, 186)),
    ("hamd alemlerin rabbi", (1, 2)),
    ("yalniz sana kulluk eder", (1, 5)),
    ("bizi dosdogru yola", (1, 6)),
    # Yükseltme #112: Bakara Tefsir & Siyer meşhur âyet eşleştirme kalıpları
    ("beni anin ki ben de sizi anayim", (2, 152)),
    ("sabir ve namazla yardim dileyin", (2, 153)),
    ("allah sabredenlerle beraberdir", (2, 153)),
    ("sabredenleri mujdele", (2, 155)),
    ("inna lillahi ve inna ileyhi raciun", (2, 156)),
    ("biz allaha aidiz ve kusku", (2, 156)),
    ("safa ile merve allahin", (2, 158)),
    ("mabudunuz tek ilah", (2, 163)),
    ("goklerin ve yerin yaratilisinda", (2, 164)),
    ("iman edenler ise en cok allahi severler", (2, 165)),
    ("butun kuvvetin allaha ait", (2, 165)),
    ("helal ve temiz olanlardan yiyin", (2, 168)),
    ("size verdigimiz riziklarin temiz olanlarindan", (2, 172)),
    ("zaruretler haram olan seyleri", (2, 173)),
    ("kitabi hak olarak indirmis", (2, 176)),
    ("yuzlerinizi doguya ve batiya cevirmeniz", (2, 177)),
    ("oldurulenler hakkinda kisas size", (2, 178)),
    ("kisasta sizin icin hayat", (2, 179)),
    ("sizden oncekilerin uzerine yazildigi gibi", (2, 183)),
    ("sayili gunlerde oruc yazildi", (2, 183)),
    ("orucu tutmakta zorlananlar", (2, 184)),
    ("orucu tutmaniz sizin icin daha hayirlidir", (2, 184)),
    ("kuranin indirildigi ramazan ayidir", (2, 185)),
    ("allah sizin icin kolaylik istiyor", (2, 185)),
    ("kullarim sana beni sorduklarinda", (2, 186)),
    ("suphesiz ben yakinim", (2, 186)),
    ("dua edenin duasini kabul ederim", (2, 186)),
    ("bana dua edince", (2, 186)),
    ("fecrin beyaz ipi siyah ipinden", (2, 187)),
    ("onlar sizin icin elbisedir", (2, 187)),
    ("orucu geceye kadar tamamlayin", (2, 187)),
    ("allahin koydugu sinirlardir", (2, 187)),
    ("mallarinizi aranizda haksizlikla yemeyin", (2, 188)),
    ("birbirinizin mallarini batil", (2, 188)),
    ("insanlarin mallarindan bir kismini", (2, 188)),
    ("sana hilalleri soruyorlar", (2, 189)),
    ("insanlar ve hac icin vakit olculeridir", (2, 189)),
    ("evlere kapilarindan gelin", (2, 189)),
    ("size karsi savasanlarla", (2, 190)),
    ("asiriliga sapmayin allah asiriliga", (2, 190)),
    ("allah haddi asanlari sevmez", (2, 190)),
    ("fitne oldurmekten daha kotudur", (2, 191)),
    ("sizi cikardiklari yerden", (2, 191)),
    ("mescidi haram civarinda", (2, 191)),
    ("eger onlar vazgecerlerse", (2, 192)),
    ("allah bagislayicidir merhametlidir", (2, 192)),
    ("kufurden vazgecerlerse", (2, 192)),
    ("fitne ortadan kalkincaya", (2, 193)),
    ("din yalniz allahin oluncaya kadar", (2, 193)),
    ("zalimlerden baskasina saldirmak yoktur", (2, 193)),
    ("haram ayin karsiligi haram aydir", (2, 194)),
    ("saldirmazlik kurallarina riayet karsiliklidir", (2, 194)),
    ("allah kendisine saygili olanlarin yanindadir", (2, 194)),
    ("allah yolunda harcama yapin", (2, 195)),
    ("kendi ellerinizle kendinizi tehlikeye atmayin", (2, 195)),
    ("iyilik edin kuskusuz allah iyilik edenleri sever", (2, 195)),
    ("hacci ve umreyi allah icin eksiksiz", (2, 196)),
    ("oruc veya sadaka yahut kurban olarak bir fidye", (2, 196)),
    ("allahin cezalandirmasi cok siddetlidir", (2, 196)),
    ("hac bilinen aylardadir", (2, 197)),
    ("azik edinin kuskusuz azigin en hayirlisi takvadir", (2, 197)),
    ("oyleyse bana saygi duyun ey akil sahipleri", (2, 197)),
    ("rabbinizden bir lutuf beklemenizde sizin icin bir gunah yoktur", (2, 198)),
    ("arafattan dalga dalga indiginizde", (2, 198)),
    ("arafat tan dalga dalga indiginizde", (2, 198)),
    ("mesar i haramda allahi zikredin", (2, 198)),
    ("mes ar i haram da allahi zikredin", (2, 198)),
    ("sonra insanlarin dalga dalga ilerledigi yerden siz de ilerleyin", (2, 199)),
    ("allahtan bagislanmanizi dileyin kuskusuz allah cok bagislayandir", (2, 199)),
    ("allah tan bagislanmanizi dileyin kuskusuz allah cok bagislayandir", (2, 199)),
    ("hacca mahsus ibadetlerinizi bitirdiginizde", (2, 200)),
    ("daha canli bir sekilde allahi anin", (2, 200)),
    ("ey rabbimiz bize bu dunyada ver diye dua ederler", (2, 200)),
    ("boyle bir kimsenin ahiretten hic nasibi yoktur", (2, 200)),
    ("bize bu dunyada da iyilik ver oteki dunyada da iyilik ver", (2, 201)),
    ("bizi cehennem azabindan koru derler", (2, 201)),
    ("hem dunyada hasene hem ahirette hasene", (2, 201)),
    ("iste kazandiklarindan bir payi olanlar bunlardir", (2, 202)),
    ("allah hesabi cok cabuk gorur", (2, 202)),
    ("kazanclarindan bir nasibi vardir", (2, 202)),
    ("belirlenmis gunlerde allahi zikredin", (2, 203)),
    ("iki gunde acele edene gunah yoktur", (2, 203)),
    ("bilin ki sizler onun huzurunda toplanacaksiniz", (2, 203)),
    ("sizler o nun huzurunda toplanacaksiniz", (2, 203)),
    ("dunya hayati konusundaki sozleri senin hosuna gider", (2, 204)),
    ("hasimlarin en yamani oldugu halde kalbinde olana", (2, 204)),
    ("kalbindekine allahi sahit de tutar", (2, 204)),
    ("hakimiyeti ele aldiginda ise ulkede bozgunculuk cikarip", (2, 205)),
    ("urunleri ve nesilleri yok etmeye calisir", (2, 205)),
    ("allah bozgunculugu sevmez", (2, 205)),
    ("allahtan kork dense gururu kendisini gunaha surukler", (2, 206)),
    ("allah tan kork dense gururu kendisini gunaha surukler", (2, 206)),
    ("ona cehennem yeter orasi ne kotu bir yataktir", (2, 206)),
    ("kendisini allahin hosnutlugunu kazanmaya adamistir", (2, 207)),
    ("allah kullarina cok sefkatlidir", (2, 207)),
    ("allah riza si icin canini bile verir", (2, 207)),
    ("hep birden barisa girin sakin seytanin pesinden gitmeyin", (2, 208)),
    ("cunku o apacik dusmaninizdir", (2, 208)),
    ("baris ve selamete giriniz kamil bir musluman olunuz", (2, 208)),
    ("size acik secik kanitlar geldikten sonra yine de yalpalarsaniz", (2, 209)),
    ("bilin ki allah guc ve hikmet sahibidir", (2, 209)),
    ("barisa ve selamete girmekten ayrilirsaniz", (2, 209)),
    ("onlar ille de allahin ve meleklerin bulutlarin golgeleri arasindan", (2, 210)),
    ("isin bitirilmesini mi bekliyorlar", (2, 210)),
    ("butun isler allaha donecektir", (2, 210)),
    ("beyaz buluttan golgelikler ortuler tuller icinde", (2, 210)),
    ("israilogullarina sor onlara nice apacik ayet verdik", (2, 211)),
    ("kim allahin nimetini kendisine geldikten sonra degistirirse", (2, 211)),
    ("allah cezalandirmada cok siddetlidir", (2, 211)),
    ("israil ogullarina sor biz onlara ne kadar acik ayetler verdik", (2, 211)),
    ("inananlarla alay ederek inkara sapanlar dunya hayatinin cekiciligine", (2, 212)),
    ("allahtan korkanlar kiyamet gununde onlardan ustun olacaklardir", (2, 212)),
    ("allah diledigine hesapsiz rizik verir", (2, 212)),
    ("dunya debdebesine tutkunluklarindan dolayi kafirler yapar", (2, 212)),
    ("insanlar bir tek ummet idi", (2, 213)),
    ("gercegi iceren kitabi indirdi", (2, 213)),
    ("anlasmazliga dustukleri konularda insanlar arasinda hukum vermek icin", (2, 213)),
    ("allah diledigini dogru yola iletir", (2, 213)),
    ("yoksa sizden oncekilerin cektikleriyle karsilasmadan cennete", (2, 214)),
    ("allahin yardimi ne zaman gelecek demeye basladilar", (2, 214)),
    ("bilesiniz ki allahin yardimi yakindir", (2, 214)),
    ("sizden once gecen ummetlerin durumu sizin basiniza hic gelmeden", (2, 214)),
    ("sana ne harcayacaklarini soruyorlar", (2, 215)),
    ("harcayacaginiz mal ana baba yakinlar oksuzler", (2, 215)),
    ("hayir olarak ne yaparsaniz muhakkak ki allah onu bilir", (2, 215)),
    ("mallarimizi nelere harcayacagiz ve nerelere verecegiz", (2, 215)),
    ("size zor geldigi halde savas uzerinize farz kilindi", (2, 216)),
    ("hakkinizda hayirli oldugu halde bir seyden hoslanmamis olabilirsiniz", (2, 216)),
    ("sizin icin kotu oldugu halde bir seyden hoslanmis da olabilirsiniz", (2, 216)),
    ("yalniz allah bilir siz bilmezsiniz", (2, 216)),
    ("sana haram ayi onda savasmayi soruyorlar", (2, 217)),
    ("mescidi haramdan engellemek halkini oradan cikarip surmek", (2, 217)),
    ("fitne de oldurmekten daha agirdir", (2, 217)),
    ("haram aylari o haram aylarda savas etmeyi soruyorlar", (2, 217)),
    ("iman edenler hicret eden ve allah yolunda savasanlar", (2, 218)),
    ("iste bunlar allahin rahmetini umarlar", (2, 218)),
    ("allah cok yarligayicidir sonsuz rahmet sahibidir", (2, 218)),
    ("allahin rahmetini umarlar allah cok bagislayicidir", (2, 218)),
    ("sana ickiyi ve kumari soruyorlar", (2, 219)),
    ("zararlari da faydalarindan buyuktur", (2, 219)),
    ("sana neyi infak edeceklerini de soruyorlar de ki ihtiyac fazlasini", (2, 219)),
    ("allah sizin icin ayetlerini iste boyle acikliyor ki dusunesiniz", (2, 219)),
    ("sana yetimleri de soruyorlar", (2, 220)),
    ("onlarin durumlarini iyilestirmek hayirli bir istir", (2, 220)),
    ("onlarla icli disli olursaniz zaten onlar sizin kardeslerinizdir", (2, 220)),
    ("allah duzelten ile bozani bilir", (2, 220)),
    ("iman etmedikleri surece allaha ortak kosan kadinlarla evlenmeyin", (2, 221)),
    ("onlar insanlari atese cagirirlar", (2, 221)),
    ("allah ise izni ile cennete ve bagislanmaya cagirir", (2, 221)),
    ("gerektikce hatirlasinlar diye insanlara ayetlerini aciklar", (2, 221)),
    ("allah cok tovbe edenleri sever ve ici disi temiz olanlari sever", (2, 222)),
    ("suphesiz ki allah cok tovbe edenleri de sever", (2, 222)),
    ("çok temizlenenleri de sever", (2, 222)),
    ("temizlenme", (2, 222)),
    ("kadinlar sizin ekeneginizdir", (2, 223)),
    ("kendiniz icin de onceden hazirlik yapin", (2, 223)),
    ("allahtan sakinin ve bilin ki ona kavusacaksiniz", (2, 223)),
    ("muminleri mujdele", (2, 223)),
    ("yeminlerinizden dolayi allahi iyilik etmeye", (2, 224)),
    ("kotulukten sakinmaya ve insanlarin arasini duzeltmeye", (2, 224)),
    ("engel kilmayin", (2, 224)),
    ("allah her seyi isitir ve bilir", (2, 224)),
    ("yeminlerinizin kasitli olmayanlarindan dolayi allah sizi sorumlu kilmaz", (2, 225)),
    ("kalplerinizin yoneldiği yeminden sizi sorumlu tutar", (2, 225)),
    ("kalplerinizin yoneldiği yeminden", (2, 225)),
    ("allah cok bagislayicidir aceleci degildir", (2, 225)),
    ("kadinlarindan uzaklasmaya yemin edenler icin dort ay beklemek vardir", (2, 226)),
    ("dort ay beklemek vardir", (2, 226)),
    ("eger geri donerlerse allah cok bagislayicidir sonsuz rahmet sahibidir", (2, 226)),
    ("bosamaya karar vermis olurlarsa", (2, 227)),
    ("suphe yok ki allah her seyi isitir ve bilir", (2, 227)),
    ("bosanan kadinlar kendi baslarina uc adet suresince beklerler", (2, 228)),
    ("kadinlarin makul ve mesru olculerde odevlerine denk haklari vardir", (2, 228)),
    ("allah izzet ve hikmet sahibidir", (2, 228)),
    ("bosama iki keredir", (2, 229)),
    ("ya iyilikle evlilik icinde tutmak veya guzellikle serbest birakmak gerekir", (2, 229)),
    ("bunlar allahin koydugu kurallardir oyleyse onlaru cignemeyin", (2, 229)),
    ("bunlar allahin koydugu kurallardir oyleyse onlari cignemeyin", (2, 229)),
    ("ikinciden sonra koca esini bir daha bosarsa", (2, 230)),
    ("allahin kurallarina riayet edecekleri kanaatine varirlarsa", (2, 230)),
    ("bunlar allahin kurallaridir bilmek isteyenler icin onlari aciklamaktadir", (2, 230)),
    ("kadinlari bosadiginizda onlar da bekleme surelerini doldurduklarinda", (2, 231)),
    ("onlari zarar vererek haklarini cignemek icin nikah altinda tutmayin", (2, 231)),
    ("kitaptan ve hikmetten size ogut vermek uzere gonderdiklerini", (2, 231)),
    ("bilin ki allah her seyi bilmektedir", (2, 231)),
    ("bosayan kocalariyla yeniden evlenmelerine engel olmayin", (2, 232)),
    ("bunlar sizin icin en iyi ic ve dis temizligi saglayan ogutlerdir", (2, 232)),
    ("tam manasiyla bilen allahtir siz ise bilmezsiniz", (2, 232)),
    ("emzirmeyi tamamlamak isteyen icin analar cocuklarini tam iki yil emzirirler", (2, 233)),
    ("hic kimse gucunu asan bir seyle yukumlu kilinamaz", (2, 233)),
    ("ana baba karsilikli danisarak ve anlasarak cocugu sutten kesmek isterlerse", (2, 233)),
    ("bilin ki allah yaptiklarinizin tamamini gormektedir", (2, 233)),
    ("icinizden olenlerin geride biraktiklari esleri kendi baslarina dort ay on gun beklerler", (2, 234)),
    ("dort ay on gun beklerler", (2, 234)),
    ("allah yaptiginiz her seyden haberdardir", (2, 234)),
    ("bu kadinlarla evlenme isteginizi ustu kapali bildirmenizde", (2, 235)),
    ("fakat mesru soz soylemeniz disinda onlarla gizli sozlesme yapmayin", (2, 235)),
    ("bekleme emri suresine ulasmadikca evlenme akdi yapmaya kalkismayin", (2, 235)),
    ("bilin ki allah icinizde olanlari bilmektedir", (2, 235)),
    ("kadinlari bosarsaniz onlarla birlesmemis ve mehir de belirlememis olursaniz", (2, 236)),
    ("zengin gucu yettigi kadar eli darda olan da gucu yettigi kadar", (2, 236)),
    ("onlara makul gonul alici bir seyler verin iyiler icin bu bir borctur", (2, 236)),
    # Sinema Planı Görev #1: Siyer & Tefekkürde en sık alıntılanan meşhur âyetler (yanlış 1. âyete düşmeyi önler)
    ("seni ancak alemlere rahmet gonderdik", (21, 107)),
    ("seni ancak alemlere rahmet olarak gonderdik", (21, 107)),
    ("alemlere rahmet olarak gonderdik", (21, 107)),
    ("nur sacan bir kandil", (33, 46)),
    ("aydinlatici bir kandil", (33, 46)),
    ("allahin izniyle ona cagiran", (33, 46)),
    ("sahit mujdeci ve uyarici olarak gonderdik", (33, 45)),
    ("allah ve melekleri peygambere salavat getirirler", (33, 56)),
    ("sen elbette yuce bir ahlak uzeresin", (68, 4)),
    ("ustun bir ahlak uzeresin", (68, 4)),
    ("yaratan rabbinin adiyla oku", (96, 1)),
    ("suphesiz zorlukla beraber bir kolaylik vardir", (94, 5)),
    ("her zorlukla beraber bir kolaylik vardir", (94, 5)),
    ("rabbinin fil sahiplerine ne yaptigini gormedin mi", (105, 1)),
    ("rabbin seni terk etmedi ve sana darilmadi", (93, 3)),
    ("suphesiz biz sana kevseri verdik", (108, 1)),
    ("kulunu bir gece mescid i haramdan mescid i aksaya", (17, 1)),
    ("mescidi haramdan mescidi aksaya", (17, 1)),
    ("uzulme cunku allah bizimle beraberdir", (9, 40)),
    ("mahzun olma allah bizimledir", (9, 40)),
    ("allah goklerin ve yerin nurudur", (24, 35)),
    ("allahin rahmetinden umidinizi kesmeyin", (39, 53)),
    ("allahin rahmetinden umit kesmeyin", (39, 53)),
    ("allahin rahmetinden asla umit kesmeyin", (39, 53)),
    ("ey kendi nefisleri aleyhine haddi asan kullarim", (39, 53)),
    ("ey nefisleri aleyhine haddi asan kullarim", (39, 53)),
    ("suphesiz allah butun gunahlari bagislar", (39, 53)),
    ("kalpler ancak allahi anmakla huzur bulur", (13, 28)),
    ("biz ona sah damarindan daha yakiniz", (50, 16)),
    ("allah ondan baska ilah yoktur diridir kayyumdur", (2, 255)),
    ("allah hicbir kimseye gucunun yettiginden baskasini yuklemez", (2, 286)),
    ("kullarim sana beni sordugunda soyle onlara ben cok yakinim", (2, 186)),
]


@lru_cache(maxsize=1)
def _load_csv_words() -> Dict[Tuple[int, int], List[Tuple[str, str]]]:
    verses: Dict[Tuple[int, int], List[Tuple[str, str]]] = {}
    if not os.path.isfile(CSV_WORDS_PATH):
        return verses
    try:
        with open(CSV_WORDS_PATH, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    s_id = int(row.get("surah_id") or 0)
                    a_id = int(row.get("ayah_id") or 0)
                except ValueError:
                    continue
                if s_id <= 0 or a_id <= 0:
                    continue
                ar = (row.get("quran_diyanet") or row.get("quran_uthmani") or "").strip()
                tr = (row.get("text_turkish") or "").replace("''", "'").strip()
                if ar:
                    verses.setdefault((s_id, a_id), []).append((ar, tr))
    except Exception:
        pass
    return verses


def _read_optional_turso_config() -> Tuple[str, str]:
    url = os.environ.get("QURAN_TURSO_URL", "").strip()
    tok = os.environ.get("QURAN_TURSO_TOKEN", "").strip()
    if (not url or not tok) and os.path.isfile(TURSO_QURAN_SECRET_PATH):
        try:
            with open(TURSO_QURAN_SECRET_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            url = url or str(cfg.get("TURSO_URL", "")).strip()
            tok = tok or str(cfg.get("TURSO_TOKEN", "")).strip()
        except Exception:
            pass
    if url.startswith("libsql://"):
        url = "https://" + url[len("libsql://"):]
    return url.rstrip("/"), tok


def _scalar_val(cell: Any) -> str:
    if isinstance(cell, dict):
        v = cell.get("value")
        return "" if v is None else str(v)
    return "" if cell is None else str(cell)


MEAL_COLUMN_TO_EDITION: Dict[str, str] = {
    "diyanet_vakfi": "tr-vakfi",
    "kuran_yolu": "tr-diyanet-yeni",
    "hayrat_nesriyat": "tr-hayrat",
    "omer_nasuhi": "tr-bilmen",
    "suleyman_ates": "tr-ates",
    "elmalili": "tr-elmalili",
}
_EDITION_TO_MEAL_KEY: Dict[str, str] = {v: k for k, v in MEAL_COLUMN_TO_EDITION.items()}
MEAL_DISPLAY_NAMES: Dict[str, str] = {
    "diyanet_vakfi": "Diyanet Vakfı Meâli",
    "kuran_yolu": "Kur'an Yolu / Diyanet Yeni Meâli",
    "hayrat_nesriyat": "Hayrat Neşriyat Meâli",
    "omer_nasuhi": "Ömer Nasuhi Bilmen Meâli",
    "suleyman_ates": "Süleyman Ateş Meâli",
    "elmalili": "Elmalılı Hamdi Yazır Meâli",
}
MEAL_PRIORITY_ORDER: Tuple[str, ...] = (
    "diyanet_vakfi",
    "kuran_yolu",
    "elmalili",
    "hayrat_nesriyat",
    "suleyman_ates",
    "omer_nasuhi",
)


def select_best_meal(
    mealler: Dict[str, str],
    preferred: str = "diyanet_vakfi",
) -> Tuple[str, str, str]:
    """
    AI analizleri ve sahne altyazısı için en uygun Türkçe meâli seçer.
    Öncelik: `diyanet_vakfi` (Diyanet Vakfı) -> `kuran_yolu` -> `elmalili` -> diğerleri.
    Döndürür: `(meal_key, display_name, text)`.
    """
    if not isinstance(mealler, dict):
        return "", "", ""
    order: List[str] = []
    pref = (preferred or "").strip()
    if pref:
        order.append(pref)
    for k in MEAL_PRIORITY_ORDER:
        if k not in order:
            order.append(k)
    for k in order:
        txt = re.sub(r"\s+", " ", str(mealler.get(k) or "")).strip()
        if txt:
            return k, MEAL_DISPLAY_NAMES.get(k, k), txt
    return "", "", ""


def _fetch_rich_from_turso(surah_no: int, ayah_no: int) -> Optional[Dict[str, Any]]:
    """
    Canlı Turso Kur'an veritabanından (`words`, `translations`, `tafsirs`)
    tek `/v2/pipeline` isteğiyle kelime-kelime Arapça/Türkçe, kök, tür, cüz/sayfa
    ve 5+ Türkçe meâl (`diyanet_vakfi`, `kuran_yolu`, `hayrat_nesriyat`, `omer_nasuhi`,
    `suleyman_ates`, `elmalili`) + tefsir verilerini çeker.
    """
    if os.environ.get("NEXUS_OFFLINE_QURAN", "").strip().lower() in ("1", "true", "yes"):
        return None
    url, tok = _read_optional_turso_config()
    if not url or not tok:
        return None
    pipeline_url = url if url.endswith("/v2/pipeline") else f"{url}/v2/pipeline"
    ayet_id = f"{int(surah_no):03d}{int(ayah_no):03d}"

    sql_words = (
        "SELECT COALESCE(NULLIF(quran_diyanet,''), quran_uthmani), text_turkish, root_arabic, lemma, pos_tr, page_no, juz_no, quran_tajweed "
        "FROM words WHERE surah_id = ? AND ayah_id = ? ORDER BY CAST(word_id AS INTEGER)"
    )
    sql_meals = (
        "SELECT edition_id, text FROM translations WHERE ayet_id = ? "
        "AND edition_id IN ('tr-vakfi', 'tr-diyanet-yeni', 'tr-hayrat', 'tr-bilmen', 'tr-ates', 'tr-elmalili')"
    )
    sql_tafsir = (
        "SELECT edition_id, text FROM tafsirs "
        "WHERE ayet_id = ? AND edition_id IN ('tr-diyanet-kuran-yolu', 'tr-elmalili-tam-tefsir') LIMIT 2"
    )
    s_arg = {"type": "integer", "value": str(int(surah_no))}
    a_arg = {"type": "integer", "value": str(int(ayah_no))}
    ayet_arg = {"type": "text", "value": ayet_id}

    body = json.dumps({
        "requests": [
            {"type": "execute", "stmt": {"sql": sql_words, "args": [s_arg, a_arg]}},
            {"type": "execute", "stmt": {"sql": sql_meals, "args": [ayet_arg]}},
            {"type": "execute", "stmt": {"sql": sql_tafsir, "args": [ayet_arg]}},
            {"type": "close"},
        ]
    }).encode("utf-8")
    req = urllib.request.Request(
        pipeline_url,
        data=body,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        # Testlerde urllib.request.urlopen monkeypatch edilirse dogrudan onu kullan;
        # canlida HTTP Keep-Alive icin requests.Session() uzerinden hizli baglanti havuzu kullan.
        sess = _get_turso_session()
        if urllib.request.urlopen is not _STDLIB_URLOPEN or sess is None:
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        else:
            r = sess.post(
                pipeline_url,
                data=body,
                headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                timeout=4.0,
            )
            r.raise_for_status()
            data = r.json()
        results = data.get("results") or []
        w_rows = (((results[0].get("response") or {}).get("result") or {}).get("rows") or []) if len(results) > 0 else []
        m_rows = (((results[1].get("response") or {}).get("result") or {}).get("rows") or []) if len(results) > 1 else []
        t_rows = (((results[2].get("response") or {}).get("result") or {}).get("rows") or []) if len(results) > 2 else []

        rich_words: List[Dict[str, str]] = []
        page_no: Optional[int] = None
        juz_no: Optional[int] = None
        for r in w_rows:
            ar = _clean_arabic_text(_scalar_val(r[0] if len(r) > 0 else ""))
            if not ar:
                continue
            tr = _clean_turkish_gloss(_scalar_val(r[1] if len(r) > 1 else ""))
            kok = _clean_arabic_text(_scalar_val(r[2] if len(r) > 2 else ""))
            lemma = _clean_arabic_text(_scalar_val(r[3] if len(r) > 3 else ""))
            pos_tr = _scalar_val(r[4] if len(r) > 4 else "").strip()
            p_raw = _scalar_val(r[5] if len(r) > 5 else "").strip()
            j_raw = _scalar_val(r[6] if len(r) > 6 else "").strip()
            taj = _scalar_val(r[7] if len(r) > 7 else "").strip()
            if page_no is None and p_raw.isdigit():
                page_no = int(p_raw)
            if juz_no is None and j_raw.isdigit():
                juz_no = int(j_raw)
            w_item: Dict[str, str] = {"arapca": ar, "turkce": tr}
            if kok:
                w_item["kok"] = kok
            if lemma:
                w_item["kokKelime"] = lemma
            if pos_tr:
                w_item["tur"] = pos_tr
            if taj and "<tajweed" in taj:
                w_item["tajweed"] = taj
            rich_words.append(w_item)

        mealler: Dict[str, str] = {}
        for mr in m_rows:
            ed = _scalar_val(mr[0] if len(mr) > 0 else "").strip()
            txt = re.sub(r"\s+", " ", _scalar_val(mr[1] if len(mr) > 1 else "")).strip()
            mkey = _EDITION_TO_MEAL_KEY.get(ed)
            if mkey and txt:
                mealler[mkey] = txt

        if not rich_words and not mealler:
            return None

        primary_key, primary_src, primary_txt = select_best_meal(mealler)
        meal_diyanet = mealler.get("diyanet_vakfi") or mealler.get("kuran_yolu") or primary_txt
        meal_elmalili = mealler.get("elmalili") or ""

        tafsirs_map: Dict[str, str] = {}
        for tr_row in t_rows:
            ed = _scalar_val(tr_row[0] if len(tr_row) > 0 else "").strip()
            tx = _TAJWEED_TAG_RE.sub(" ", _scalar_val(tr_row[1] if len(tr_row) > 1 else ""))
            tx = re.sub(r"\s+", " ", tx).strip()
            if ed and tx:
                tafsirs_map[ed] = tx

        return {
            "ayetId": ayet_id,
            "words": rich_words,
            "pageNo": page_no,
            "juzNo": juz_no,
            "mealler": mealler,
            "primaryMealKey": primary_key,
            "primaryMealSource": primary_src,
            "primaryMeal": primary_txt,
            "mealDiyanet": meal_diyanet,
            "mealElmalili": meal_elmalili,
            "tafsirs": tafsirs_map,
        }
    except Exception:
        return None


def fetch_mealler_from_turso(
    surah_no: int,
    ayah_no: int,
    preferred: str = "diyanet_vakfi",
) -> Optional[Dict[str, Any]]:
    """
    Turso veritabanından tek `ayet_id` (`SSSAAA`, örn. `002255`) için 5+ Türkçe meâli
    (`diyanet_vakfi`, `kuran_yolu`, `hayrat_nesriyat`, `omer_nasuhi`, `suleyman_ates`,
    `elmalili`) çeker ve öncelikli AI referans meâlini seçer.
    """
    rich = _fetch_rich_from_turso(surah_no, ayah_no)
    if not rich or not rich.get("mealler"):
        return None
    mealler = dict(rich["mealler"])
    pk, ps, pt = select_best_meal(mealler, preferred=preferred)
    return {
        "ayetId": rich["ayetId"],
        "surahNo": int(surah_no),
        "ayahNo": int(ayah_no),
        "sourceEngine": "turso_libsql",
        "primaryMealKey": pk,
        "primaryMealSource": ps,
        "primaryMeal": pt,
        "mealler": mealler,
    }


def _fetch_from_turso(surah_no: int, ayah_no: int) -> Optional[List[Tuple[str, str]]]:
    rich = _fetch_rich_from_turso(surah_no, ayah_no)
    if not rich:
        return None
    return [(w["arapca"], w["turkce"]) for w in rich.get("words") or []]


def _norm_ascii_tr(text: str) -> str:
    """Türkçe metni küçük harfli, noktalama-işaretsiz ASCII biçimine indirger."""
    ascii_t = (
        _norm_tr(text)
        .replace("ş", "s")
        .replace("ğ", "g")
        .replace("ü", "u")
        .replace("ö", "o")
        .replace("ç", "c")
        .replace("ı", "i")
    )
    ascii_t = re.sub(r"[^a-z0-9\s]", " ", ascii_t)
    return re.sub(r"\s+", " ", ascii_t).strip()


def match_verse_phrase_ref(text: str) -> Optional[Tuple[int, int]]:
    """Bilinen meâl cümle kalıplarından en uzun (en özgül) eşleşen (sûre_no, âyet_no) döndürür (Yükseltme #174)."""
    norm_ascii = _norm_ascii_tr(text)
    hits = [(key, ref) for key, ref in _TEXT_PHRASE_MAP if key in norm_ascii]
    if not hits:
        return None
    best_key, best_ref = max(hits, key=lambda item: len(item[0]))
    return best_ref if best_key else None


def parse_verse_ref(
    text: str,
    project_title: str = "",
    quote_source: str = "",
) -> Optional[Tuple[int, int]]:
    """Metin, başlık veya kaynak etiketinden (sûre_no, âyet_no) çözer."""
    combined = " ".join(x for x in (quote_source, text, project_title) if x)
    # 1. Açık "Sûre:Âyet" deseni (ör. 114:1, 2:286)
    for src in (quote_source, text, project_title):
        if not src:
            continue
        m = re.search(r"\b(\d{1,3})\s*[:/]\s*(\d{1,3})\b", src)
        if m:
            s_no, a_no = int(m.group(1)), int(m.group(2))
            if 1 <= s_no <= 114 and 1 <= a_no <= 286:
                return (s_no, a_no)

    # 2. Türkçe cümle / meâl eşleşmesi
    phrase_ref = match_verse_phrase_ref(text)
    if phrase_ref:
        return phrase_ref

    # 3. "Nâs Sûresi 1. Âyet" veya "<Sûre Adı> <Sayı>" — Sinema Planı Görev #1: sayı yoksa körü körüne 1. âyete düşme, sûre içi fihristte eşleştir
    norm_ascii = _norm_ascii_tr(text)
    norm_comb = _norm_ascii_tr(combined)
    for alias, s_no in sorted(_SURAH_ALIASES.items(), key=lambda kv: -len(kv[0])):
        if len(alias) < 3:
            continue
        alias_ascii = _norm_ascii_tr(alias)
        if re.search(rf"\b{re.escape(alias_ascii)}\b", norm_comb):
            m_ayah = re.search(rf"\b{re.escape(alias_ascii)}\b[^0-9]{{0,24}}(\d{{1,3}})\b", norm_comb)
            if m_ayah:
                a_no = int(m_ayah.group(1))
            else:
                a_no = 1
                try:
                    from core.tefsir_fihrist_service import find_best_ayah_in_surah
                    inferred = find_best_ayah_in_surah(s_no, text)
                    if inferred:
                        a_no = inferred
                except Exception:
                    pass
            if 1 <= a_no <= 286:
                return (s_no, a_no)

    if "ayetel kursi" in norm_ascii or "ayet el kursi" in norm_ascii:
        return (2, 255)
    return None


@lru_cache(maxsize=2048)
def _lookup_verse_cached(
    surah_no: int,
    ayah_no: int,
    preferred_meal: str = "diyanet_vakfi",
) -> Optional[Dict[str, Any]]:
    """
    Sûre ve âyet numarasına göre öncelikle canlı Turso veritabanından (`words`,
    `translations`, `tafsirs`), ağ/yapılandırma yoksa yerel fihrist/CSV/sözlükten
    Arapça metin, kelime-kelime Türkçe anlamlar + kökler ve meâl/tefsir özeti döndürür.
    """
    if not (1 <= surah_no <= 114 and 1 <= ayah_no <= 286):
        return None

    source_engine = ""
    rich_words: Optional[List[Dict[str, str]]] = None
    turso_bundle = _fetch_rich_from_turso(surah_no, ayah_no)
    if turso_bundle and turso_bundle.get("words"):
        rich_words = turso_bundle["words"]
        source_engine = "turso_libsql"

    words: Optional[List[Tuple[str, str]]] = None
    tefsir_info = None
    offline_mealler: Dict[str, str] = {}
    try:
        from core.tefsir_fihrist_service import (
            get_kuran_yolu_tefsir,
            get_mealler_from_fihrist,
            get_word_by_word_from_fihrist,
        )
        tefsir_info = get_kuran_yolu_tefsir(surah_no, ayah_no, max_chars=420)
        if not turso_bundle or not turso_bundle.get("mealler"):
            offline_mealler = get_mealler_from_fihrist(surah_no, ayah_no)
        if not rich_words:
            words = get_word_by_word_from_fihrist(surah_no, ayah_no)
            if words:
                source_engine = "local_fihrist"
    except Exception:
        tefsir_info = None

    if not rich_words and not words:
        words = _load_csv_words().get((surah_no, ayah_no))
        if words:
            source_engine = "local_csv"
    if not rich_words and not words:
        words = BUILTIN_VERSES.get((surah_no, ayah_no))
        if words:
            source_engine = "builtin"
    if not rich_words and not words:
        return None

    surah_name = SURAH_NAMES[surah_no]
    if rich_words:
        arabic_words = rich_words
        arabic_text = " ".join(w["arapca"] for w in arabic_words if w.get("arapca"))
    else:
        clean_pairs = [
            (_clean_arabic_text(ar), _clean_turkish_gloss(tr))
            for ar, tr in (words or [])
            if _clean_arabic_text(ar)
        ]
        if not clean_pairs:
            return None
        arabic_text = " ".join(ar for ar, _ in clean_pairs)
        arabic_words = [{"arapca": ar, "turkce": tr} for ar, tr in clean_pairs]

    if not arabic_words or not arabic_text:
        return None

    page_label = (
        f" · Sayfa {turso_bundle['pageNo']}"
        if turso_bundle and turso_bundle.get("pageNo")
        else ""
    )
    res: Dict[str, Any] = {
        "surahNo": surah_no,
        "ayahNo": ayah_no,
        "surahName": f"{surah_name} Sûresi",
        "sourceLabel": f"{surah_name} Sûresi · {ayah_no}. Âyet",
        "mushafBadge": f"{surah_name} · {surah_no}:{ayah_no}{page_label}",
        "sourceEngine": source_engine or "turso_libsql",
        "arabicText": arabic_text,
        "arabicWords": arabic_words,
    }
    if turso_bundle:
        res["ayetId"] = turso_bundle.get("ayetId", f"{surah_no:03d}{ayah_no:03d}")
        if turso_bundle.get("pageNo") is not None:
            res["mushafPage"] = turso_bundle["pageNo"]
        if turso_bundle.get("juzNo") is not None:
            res["juzNo"] = turso_bundle["juzNo"]
        if turso_bundle.get("mealler"):
            res["mealler"] = turso_bundle["mealler"]
        if turso_bundle.get("mealDiyanet"):
            res["tursoMealDiyanet"] = turso_bundle["mealDiyanet"]
        if turso_bundle.get("mealElmalili"):
            res["tursoMealElmalili"] = turso_bundle["mealElmalili"]
        turso_ky = (turso_bundle.get("tafsirs") or {}).get("tr-diyanet-kuran-yolu") or ""
        if turso_ky:
            res["tefsirSource"] = "Diyanet Kur'an Yolu Tefsiri (Turso)"
            res["tefsirSummary"] = turso_ky[:420] + ("…" if len(turso_ky) > 420 else "")
    elif offline_mealler:
        res["ayetId"] = f"{surah_no:03d}{ayah_no:03d}"
        res["mealler"] = offline_mealler
        if offline_mealler.get("diyanet_vakfi") or offline_mealler.get("kuran_yolu"):
            res["tursoMealDiyanet"] = offline_mealler.get("diyanet_vakfi") or offline_mealler.get("kuran_yolu", "")
        if offline_mealler.get("elmalili"):
            res["tursoMealElmalili"] = offline_mealler["elmalili"]

    active_mealler = res.get("mealler")
    if isinstance(active_mealler, dict) and active_mealler:
        pk, ps, pt = select_best_meal(active_mealler, preferred=preferred_meal or "diyanet_vakfi")
        if pt:
            res["primaryMealKey"] = pk
            res["primaryMealSource"] = ps
            res["primaryMeal"] = pt
            if not res.get("tefsirSummary") and not tefsir_info:
                res["tefsirSource"] = f"{ps} ({'Turso' if turso_bundle else 'Yerel Fihrist'})"
                res["tefsirSummary"] = pt

    if tefsir_info:
        if not res.get("tefsirSummary"):
            res["tefsirSource"] = tefsir_info.get("editionName", "Diyanet Kur'an Yolu Tefsiri")
            res["tefsirSummary"] = tefsir_info.get("summary", "")
        if tefsir_info.get("places"):
            res["quranPlaces"] = tefsir_info["places"]
        if tefsir_info.get("suggestedBg"):
            res["suggestedBg"] = tefsir_info["suggestedBg"]
    try:
        from core.visual_skills_library import BACKGROUND_SKILLS

        elmalili_prefix = f"bg_elmalili_{surah_no:03d}_{ayah_no:03d}_"
        matched_bg = next((s["id"] for s in BACKGROUND_SKILLS if str(s.get("id", "")).startswith(elmalili_prefix)), None)
        if matched_bg:
            res["suggestedBg"] = matched_bg
    except Exception:
        pass
    return res


def _apply_live_rules_to_verse(verse: Dict[str, Any]) -> Dict[str, Any]:
    """Canlı terminoloji ikamelerini LRU önbelleğini bayatlatmadan ayet verisine anında uygular."""
    from core.studio_rules import apply_terminology_rules

    out = dict(verse)
    if isinstance(out.get("mealler"), dict):
        out["mealler"] = {
            k: apply_terminology_rules(str(v), is_meal=True)
            for k, v in out["mealler"].items()
        }
    for fld in ("primaryMeal", "tursoMealDiyanet", "tursoMealElmalili", "tefsirSummary"):
        if out.get(fld):
            out[fld] = apply_terminology_rules(str(out[fld]), is_meal=True)
    if isinstance(out.get("arabicWords"), list):
        new_words = []
        for w in out["arabicWords"]:
            if isinstance(w, dict):
                wcopy = dict(w)
                if wcopy.get("turkce"):
                    wcopy["turkce"] = apply_terminology_rules(str(wcopy["turkce"]), is_meal=True)
                new_words.append(wcopy)
            else:
                new_words.append(w)
        out["arabicWords"] = new_words
    return out


def lookup_verse(
    surah_no: int,
    ayah_no: int,
    preferred_meal: str = "diyanet_vakfi",
) -> Optional[Dict[str, Any]]:
    """
    Sûre ve âyet numarasına göre öncelikle canlı Turso veritabanından (`words`,
    `translations`, `tafsirs`), ağ/yapılandırma yoksa yerel fihrist/CSV/sözlükten
    Arapça metin, kelime-kelime Türkçe anlamlar + kökler ve canlı terminoloji
    kurallarından geçmiş meâl/tefsir özeti döndürür.
    """
    cached = _lookup_verse_cached(surah_no, ayah_no, preferred_meal)
    if not cached:
        return None
    return _apply_live_rules_to_verse(cached)


lookup_verse.cache_clear = _lookup_verse_cached.cache_clear  # type: ignore[attr-defined]
lookup_verse.cache_info = _lookup_verse_cached.cache_info  # type: ignore[attr-defined]


def enrich_scene_quote(
    quote_info: Dict[str, Any],
    scene_text: str,
    project_title: str = "",
    preferred_meal: str = "diyanet_vakfi",
) -> Dict[str, Any]:
    """
    Sahne quote bilgisine varsa hakiki Arapça metin + kelime-kelime meâl sözlüğü ekler.
    """
    out = dict(quote_info or {})
    if not out.get("isQuote") or out.get("quoteType") != "verse":
        return out
    ref = parse_verse_ref(scene_text, project_title=project_title, quote_source=str(out.get("quoteSource", "")))
    if ref:
        verse = lookup_verse(ref[0], ref[1], preferred_meal=preferred_meal or "diyanet_vakfi")
        if verse:
            out["surahNo"] = verse["surahNo"]
            out["ayahNo"] = verse["ayahNo"]
            out["surahName"] = verse["surahName"]
            out["arabicText"] = verse["arabicText"]
            out["arabicWords"] = verse["arabicWords"]
            if verse.get("sourceEngine"):
                out["verseSourceEngine"] = verse["sourceEngine"]
            if verse.get("mushafPage") is not None:
                out["mushafPage"] = verse["mushafPage"]
            if verse.get("juzNo") is not None:
                out["juzNo"] = verse["juzNo"]
            if verse.get("ayetId"):
                out["ayetId"] = verse["ayetId"]
            if verse.get("mealler"):
                out["mealler"] = verse["mealler"]
            if verse.get("primaryMeal"):
                out["primaryMealKey"] = verse.get("primaryMealKey", "")
                out["primaryMealSource"] = verse.get("primaryMealSource", "")
                out["primaryMeal"] = verse["primaryMeal"]
            if verse.get("tursoMealDiyanet"):
                out["tursoMealDiyanet"] = verse["tursoMealDiyanet"]
            if verse.get("tursoMealElmalili"):
                out["tursoMealElmalili"] = verse["tursoMealElmalili"]
            if verse.get("quranPlaces"):
                out["quranPlaces"] = verse["quranPlaces"]
            if verse.get("tefsirSummary"):
                out["tefsirSummary"] = verse["tefsirSummary"]
                out["tefsirSource"] = verse.get("tefsirSource", "Diyanet Kur'an Yolu Tefsiri")
            if verse.get("suggestedBg"):
                out["suggestedBg"] = verse["suggestedBg"]
            out["surahTitle"] = verse["sourceLabel"]
            cur_source = str(out.get("quoteSource") or "").strip()
            if (
                not cur_source
                or fold_tr_lower(cur_source) == "kur'ân-ı kerîm"
                or fold_tr_lower(cur_source) == "kur'an-ı kerim"
                or not re.search(r"\d", cur_source)
            ):
                out["quoteSource"] = f"{format_canonical_surah_label(verse['surahNo'])} · {verse['ayahNo']}"
    return out
