import os
import pytest

from core.tefsir_fihrist_service import (
    DEFAULT_FIHRIST_DB_PATH,
    get_ayah_by_ordinal,
    get_elmalili_ayah_tefsir,
    get_full_ayah_tefsir_bundle,
    get_kuran_yolu_tefsir,
    get_word_by_word_from_fihrist,
    is_fihrist_available,
    search_kuran_yolu_tefsir,
)
from core.quran_verse_service import lookup_verse


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_kuran_yolu_tefsir_and_word_by_word():
    assert os.path.isfile(DEFAULT_FIHRIST_DB_PATH)
    words = get_word_by_word_from_fihrist(2, 158)
    assert words and len(words) >= 10
    tefsir = get_kuran_yolu_tefsir(2, 158)
    assert tefsir is not None
    assert tefsir["editionId"] == "tr-diyanet-kuran-yolu"
    assert len(tefsir["summary"]) > 40
    assert tefsir["suggestedBg"] == "bg_safa_merve_say_corridor"


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_lookup_verse_uses_fihrist_for_all_6236_ayahs():
    verse = lookup_verse(18, 96)
    assert verse is not None
    assert verse["surahNo"] == 18 and verse["ayahNo"] == 96
    assert len(verse["arabicWords"]) >= 8
    assert "tefsirSummary" in verse and len(verse["tefsirSummary"]) > 30


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_search_kuran_yolu_tefsir_fts():
    hits = search_kuran_yolu_tefsir("sabır", limit=3)
    assert len(hits) >= 1
    assert hits[0]["verseKey"]


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_1():
    meta = get_ayah_by_ordinal(1)
    assert meta is not None
    assert meta["surahNo"] == 1 and meta["ayahNo"] == 1 and meta["verseKey"] == "1:1"
    elm = get_elmalili_ayah_tefsir(1, 1)
    assert elm is not None
    assert elm["matchedExactHeading"] is True
    assert elm["surahTotalChars"] > 100000
    assert "besmele" in elm["excerpt"].lower()
    bundle = get_full_ayah_tefsir_bundle(1)
    assert bundle and bundle["elmalili"] and bundle["kuranYolu"] and len(bundle["words"]) == 4


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_2():
    bundle = get_full_ayah_tefsir_bundle(2)
    assert bundle is not None
    assert bundle["surahNo"] == 1 and bundle["ayahNo"] == 2 and bundle["verseKey"] == "1:2"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert len(bundle["elmalili"]["excerpt"]) > 500
    assert "hamd" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_3():
    bundle = get_full_ayah_tefsir_bundle(3)
    assert bundle is not None
    assert bundle["surahNo"] == 1 and bundle["ayahNo"] == 3 and bundle["verseKey"] == "1:3"
    assert "rahm" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_4():
    bundle = get_full_ayah_tefsir_bundle(4)
    assert bundle is not None
    assert bundle["surahNo"] == 1 and bundle["ayahNo"] == 4 and bundle["verseKey"] == "1:4"
    assert len(bundle["elmalili"]["excerpt"]) > 500
    assert "din" in bundle["elmalili"]["excerpt"].lower() or "hak" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_5():
    bundle = get_full_ayah_tefsir_bundle(5)
    assert bundle is not None
    assert bundle["surahNo"] == 1 and bundle["ayahNo"] == 5 and bundle["verseKey"] == "1:5"
    assert len(bundle["elmalili"]["excerpt"]) > 500
    assert "ibadet" in bundle["elmalili"]["excerpt"].lower() or "kulluk" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_6():
    bundle = get_full_ayah_tefsir_bundle(6)
    assert bundle is not None
    assert bundle["surahNo"] == 1 and bundle["ayahNo"] == 6 and bundle["verseKey"] == "1:6"
    assert len(bundle["elmalili"]["excerpt"]) > 500
    assert "dosdoğru" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_7():
    bundle = get_full_ayah_tefsir_bundle(7)
    assert bundle is not None
    assert bundle["surahNo"] == 1 and bundle["ayahNo"] == 7 and bundle["verseKey"] == "1:7"
    assert len(bundle["elmalili"]["excerpt"]) > 500
    assert "nimetine" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_8():
    bundle = get_full_ayah_tefsir_bundle(8)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 1 and bundle["verseKey"] == "2:1"
    assert bundle["elmalili"]["surahTotalChars"] > 1000000
    assert "elif" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_9():
    bundle = get_full_ayah_tefsir_bundle(9)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 2 and bundle["verseKey"] == "2:2"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert len(bundle["elmalili"]["excerpt"]) > 500
    assert "şüphe" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_10():
    bundle = get_full_ayah_tefsir_bundle(10)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 3 and bundle["verseKey"] == "2:3"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "gayb" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_11():
    bundle = get_full_ayah_tefsir_bundle(11)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 4 and bundle["verseKey"] == "2:4"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "iman" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_12():
    bundle = get_full_ayah_tefsir_bundle(12)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 5 and bundle["verseKey"] == "2:5"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kurtuluşa" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_13():
    bundle = get_full_ayah_tefsir_bundle(13)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 6 and bundle["verseKey"] == "2:6"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "küfür" in bundle["elmalili"]["excerpt"].lower() or "inkâr" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_14():
    bundle = get_full_ayah_tefsir_bundle(14)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 7 and bundle["verseKey"] == "2:7"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "perde" in bundle["elmalili"]["excerpt"].lower() or "mühür" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_15():
    bundle = get_full_ayah_tefsir_bundle(15)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 8 and bundle["verseKey"] == "2:8"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "münafık" in bundle["elmalili"]["excerpt"].lower() or "inandık" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_16():
    bundle = get_full_ayah_tefsir_bundle(16)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 9 and bundle["verseKey"] == "2:9"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "şuur" in bundle["elmalili"]["excerpt"].lower() or "aldat" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_17():
    bundle = get_full_ayah_tefsir_bundle(17)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 10 and bundle["verseKey"] == "2:10"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hastalık" in bundle["elmalili"]["excerpt"].lower() or "maraz" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_18():
    bundle = get_full_ayah_tefsir_bundle(18)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 11 and bundle["verseKey"] == "2:11"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "fesat" in bundle["elmalili"]["excerpt"].lower() and "ıslah" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_19():
    bundle = get_full_ayah_tefsir_bundle(19)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 12 and bundle["verseKey"] == "2:12"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "uyanık" in bundle["elmalili"]["excerpt"].lower() or "fesat" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_20():
    bundle = get_full_ayah_tefsir_bundle(20)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 13 and bundle["verseKey"] == "2:13"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sefeh" in bundle["elmalili"]["excerpt"].lower() or "budala" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_21():
    bundle = get_full_ayah_tefsir_bundle(21)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 14 and bundle["verseKey"] == "2:14"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "şeytan" in bundle["elmalili"]["excerpt"].lower() or "alay" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_22():
    bundle = get_full_ayah_tefsir_bundle(22)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 15 and bundle["verseKey"] == "2:15"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "alay" in bundle["elmalili"]["excerpt"].lower() or "tuğyan" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_23():
    bundle = get_full_ayah_tefsir_bundle(23)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 16 and bundle["verseKey"] == "2:16"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ticaret" in bundle["elmalili"]["excerpt"].lower() and "sermaye" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_24():
    bundle = get_full_ayah_tefsir_bundle(24)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 17 and bundle["verseKey"] == "2:17"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "mesel" in bundle["elmalili"]["excerpt"].lower() and "temsil" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_25():
    bundle = get_full_ayah_tefsir_bundle(25)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 18 and bundle["verseKey"] == "2:18"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sağır" in bundle["elmalili"]["excerpt"].lower() and "dilsiz" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_26():
    bundle = get_full_ayah_tefsir_bundle(26)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 19 and bundle["verseKey"] == "2:19"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yağmur" in bundle["elmalili"]["excerpt"].lower() and "şimşek" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_27():
    bundle = get_full_ayah_tefsir_bundle(27)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 20 and bundle["verseKey"] == "2:20"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kudret" in bundle["elmalili"]["excerpt"].lower() or "kâdir" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_28():
    bundle = get_full_ayah_tefsir_bundle(28)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 21 and bundle["verseKey"] == "2:21"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ibadet" in bundle["elmalili"]["excerpt"].lower() and "kulluk" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_29():
    bundle = get_full_ayah_tefsir_bundle(29)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 22 and bundle["verseKey"] == "2:22"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "döşek" in bundle["elmalili"]["excerpt"].lower() and "bina" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_30():
    bundle = get_full_ayah_tefsir_bundle(30)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 23 and bundle["verseKey"] == "2:23"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sûre" in bundle["elmalili"]["excerpt"].lower() and "şüphe" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_31():
    bundle = get_full_ayah_tefsir_bundle(31)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 24 and bundle["verseKey"] == "2:24"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ateş" in bundle["elmalili"]["excerpt"].lower() and "taş" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_32():
    bundle = get_full_ayah_tefsir_bundle(32)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 25 and bundle["verseKey"] == "2:25"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "cennet" in bundle["elmalili"]["excerpt"].lower() and "müjde" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_33():
    bundle = get_full_ayah_tefsir_bundle(33)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 26 and bundle["verseKey"] == "2:26"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "mesel" in bundle["elmalili"]["excerpt"].lower() and "sinek" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_34():
    bundle = get_full_ayah_tefsir_bundle(34)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 27 and bundle["verseKey"] == "2:27"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "antlaşma" in bundle["elmalili"]["excerpt"].lower() or "misak" in bundle["elmalili"]["excerpt"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_35():
    bundle = get_full_ayah_tefsir_bundle(35)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 28 and bundle["verseKey"] == "2:28"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hayat" in bundle["elmalili"]["excerpt"].lower() and "ölüm" in bundle["elmalili"]["excerpt"].lower()
    assert "dirilt" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_36():
    bundle = get_full_ayah_tefsir_bundle(36)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 29 and bundle["verseKey"] == "2:29"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "mübah" in bundle["elmalili"]["excerpt"].lower() and "yeryüzü" in bundle["elmalili"]["excerpt"].lower()
    assert "yedi gök" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_37():
    bundle = get_full_ayah_tefsir_bundle(37)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 30 and bundle["verseKey"] == "2:30"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hilâfet" in bundle["elmalili"]["excerpt"].lower() and "yeryüzü" in bundle["elmalili"]["excerpt"].lower()
    assert "halife" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_38():
    bundle = get_full_ayah_tefsir_bundle(38)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 31 and bundle["verseKey"] == "2:31"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "isim" in bundle["elmalili"]["excerpt"].lower() and "lisan" in bundle["elmalili"]["excerpt"].lower()
    assert "isimleri" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_39():
    bundle = get_full_ayah_tefsir_bundle(39)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 32 and bundle["verseKey"] == "2:32"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tenzih" in bundle["elmalili"]["excerpt"].lower() and "hakîm" in bundle["elmalili"]["excerpt"].lower()
    assert "tenzih" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_40():
    bundle = get_full_ayah_tefsir_bundle(40)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 33 and bundle["verseKey"] == "2:33"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "gayb" in bundle["elmalili"]["excerpt"].lower() and "isim" in bundle["elmalili"]["excerpt"].lower()
    assert "gizli" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_41():
    bundle = get_full_ayah_tefsir_bundle(41)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 34 and bundle["verseKey"] == "2:34"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "secde" in bundle["elmalili"]["excerpt"].lower() and "tevazu" in bundle["elmalili"]["excerpt"].lower()
    assert "secde" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_42():
    bundle = get_full_ayah_tefsir_bundle(42)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 35 and bundle["verseKey"] == "2:35"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "cennet" in bundle["elmalili"]["excerpt"].lower() and "sınır" in bundle["elmalili"]["excerpt"].lower()
    assert "ağaca" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_43():
    bundle = get_full_ayah_tefsir_bundle(43)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 36 and bundle["verseKey"] == "2:36"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yeryüzü" in bundle["elmalili"]["excerpt"].lower() and "geçici" in bundle["elmalili"]["excerpt"].lower()
    assert "yeryüzünde" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_44():
    bundle = get_full_ayah_tefsir_bundle(44)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 37 and bundle["verseKey"] == "2:37"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kelime" in bundle["elmalili"]["excerpt"].lower() and "tevbe" in bundle["elmalili"]["excerpt"].lower()
    assert "tövbe" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_45():
    bundle = get_full_ayah_tefsir_bundle(45)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 38 and bundle["verseKey"] == "2:38"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hidayet" in bundle["elmalili"]["excerpt"].lower() and "korku" in bundle["elmalili"]["excerpt"].lower()
    assert "rehber" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_46():
    bundle = get_full_ayah_tefsir_bundle(46)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 39 and bundle["verseKey"] == "2:39"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "delil" in bundle["elmalili"]["excerpt"].lower() and "ateş" in bundle["elmalili"]["excerpt"].lower()
    assert "yalan" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_47():
    bundle = get_full_ayah_tefsir_bundle(47)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 40 and bundle["verseKey"] == "2:40"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "nimet" in bundle["elmalili"]["excerpt"].lower() and "ahdi" in bundle["elmalili"]["excerpt"].lower()
    assert "nimetimi" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_48():
    bundle = get_full_ayah_tefsir_bundle(48)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 41 and bundle["verseKey"] == "2:41"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tasdik" in bundle["elmalili"]["excerpt"].lower() and "takva" in bundle["elmalili"]["excerpt"].lower()
    assert "tasdik" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_49():
    bundle = get_full_ayah_tefsir_bundle(49)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 42 and bundle["verseKey"] == "2:42"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert bundle["elmalili"]["excerpt"].startswith("42 ")
    assert "hakkı batıl" in bundle["elmalili"]["excerpt"].lower() and "tecrid" in bundle["elmalili"]["excerpt"].lower()
    assert "gizlemeyin" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_50():
    bundle = get_full_ayah_tefsir_bundle(50)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 43 and bundle["verseKey"] == "2:43"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "namaz" in bundle["elmalili"]["excerpt"].lower() and "rükû" in bundle["elmalili"]["excerpt"].lower()
    assert "zekât" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_51():
    bundle = get_full_ayah_tefsir_bundle(51)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 44 and bundle["verseKey"] == "2:44"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "iyilik" in bundle["elmalili"]["excerpt"].lower() and "çelişki" in bundle["elmalili"]["excerpt"].lower()
    assert "kendinizi unutuyor" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_52():
    bundle = get_full_ayah_tefsir_bundle(52)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 45 and bundle["verseKey"] == "2:45"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sabır" in bundle["elmalili"]["excerpt"].lower() and "namaz" in bundle["elmalili"]["excerpt"].lower()
    assert "huşû" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_53():
    bundle = get_full_ayah_tefsir_bundle(53)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 46 and bundle["verseKey"] == "2:46"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kavuşacaklarını" in bundle["elmalili"]["excerpt"].lower() and "yakîn" in bundle["elmalili"]["excerpt"].lower()
    assert "döneceklerini" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_54():
    bundle = get_full_ayah_tefsir_bundle(54)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 47 and bundle["verseKey"] == "2:47"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "nimet" in bundle["elmalili"]["excerpt"].lower() and "üstün" in bundle["elmalili"]["excerpt"].lower()
    assert "üstün" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_55():
    bundle = get_full_ayah_tefsir_bundle(55)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 48 and bundle["verseKey"] == "2:48"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "şefaat" in bundle["elmalili"]["excerpt"].lower() and "fidye" in bundle["elmalili"]["excerpt"].lower()
    assert "şefaat" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_56():
    bundle = get_full_ayah_tefsir_bundle(56)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 49 and bundle["verseKey"] == "2:49"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "firavun" in bundle["elmalili"]["excerpt"].lower() and "imtihan" in bundle["elmalili"]["excerpt"].lower()
    assert "kurtardık" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_57():
    bundle = get_full_ayah_tefsir_bundle(57)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 50 and bundle["verseKey"] == "2:50"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kulzüm" in bundle["elmalili"]["excerpt"].lower() and "denizi" in bundle["elmalili"]["excerpt"].lower()
    assert "denizi yardık" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_58():
    bundle = get_full_ayah_tefsir_bundle(58)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 51 and bundle["verseKey"] == "2:51"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kırk gece" in bundle["elmalili"]["excerpt"].lower() and "münâcât" in bundle["elmalili"]["excerpt"].lower()
    assert "kırk gece" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_59():
    bundle = get_full_ayah_tefsir_bundle(59)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 52 and bundle["verseKey"] == "2:52"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "afiv" in bundle["elmalili"]["excerpt"].lower() and "şükr" in bundle["elmalili"]["excerpt"].lower()
    assert "affettik" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_60():
    bundle = get_full_ayah_tefsir_bundle(60)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 53 and bundle["verseKey"] == "2:53"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "furkan" in bundle["elmalili"]["excerpt"].lower() and "tevrat" in bundle["elmalili"]["excerpt"].lower()
    assert "hak ile bâtılı" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_61():
    bundle = get_full_ayah_tefsir_bundle(61)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 54 and bundle["verseKey"] == "2:54"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bârî" in bundle["elmalili"]["excerpt"].lower() and "tevbe" in bundle["elmalili"]["excerpt"].lower()
    assert "tövbe" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_62():
    bundle = get_full_ayah_tefsir_bundle(62)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 55 and bundle["verseKey"] == "2:55"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yıldırım" in bundle["elmalili"]["excerpt"].lower() and "titreme" in bundle["elmalili"]["excerpt"].lower()
    assert "yıldırım" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_63():
    bundle = get_full_ayah_tefsir_bundle(63)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 56 and bundle["verseKey"] == "2:56"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "dirilttik" in bundle["elmalili"]["excerpt"].lower() and "gayb" in bundle["elmalili"]["excerpt"].lower()
    assert "dirilttik" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_64():
    bundle = get_full_ayah_tefsir_bundle(64)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 57 and bundle["verseKey"] == "2:57"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bulut" in bundle["elmalili"]["excerpt"].lower() and "kudret helvası" in bundle["elmalili"]["excerpt"].lower()
    assert "bulutlarla" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_65():
    bundle = get_full_ayah_tefsir_bundle(65)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 58 and bundle["verseKey"] == "2:58"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hıtta" in bundle["elmalili"]["excerpt"].lower() and "mağfiret" in bundle["elmalili"]["excerpt"].lower()
    assert "kapıdan eğilerek" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_66():
    bundle = get_full_ayah_tefsir_bundle(66)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 59 and bundle["verseKey"] == "2:59"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sözü değiştirdiler" in bundle["elmalili"]["excerpt"].lower() and "rics" in bundle["elmalili"]["excerpt"].lower()
    assert "başka sözlerle değiştirdiler" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_67():
    bundle = get_full_ayah_tefsir_bundle(67)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 60 and bundle["verseKey"] == "2:60"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "istiskâ" in bundle["elmalili"]["excerpt"].lower() and "on iki pınar" in bundle["elmalili"]["excerpt"].lower()
    assert "on iki göze" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_68():
    bundle = get_full_ayah_tefsir_bundle(68)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 61 and bundle["verseKey"] == "2:61"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hayırlı bir nimeti" in bundle["elmalili"]["excerpt"].lower() and "zillet" in bundle["elmalili"]["excerpt"].lower()
    assert "kötü ile değişmek" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_69():
    bundle = get_full_ayah_tefsir_bundle(69)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 62 and bundle["verseKey"] == "2:62"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "salih amel" in bundle["elmalili"]["excerpt"].lower() and "korku yoktur" in bundle["elmalili"]["excerpt"].lower()
    assert "korku yoktur" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_70():
    bundle = get_full_ayah_tefsir_bundle(70)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 63 and bundle["verseKey"] == "2:63"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tûr" in bundle["elmalili"]["excerpt"].lower() and "mîsak" in bundle["elmalili"]["excerpt"].lower()
    assert "sağlam bir söz" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_71():
    bundle = get_full_ayah_tefsir_bundle(71)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 64 and bundle["verseKey"] == "2:64"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yüz çevirdiniz" in bundle["elmalili"]["excerpt"].lower() and "lütuf ve rahmeti" in bundle["elmalili"]["excerpt"].lower()
    assert "keremi ve rahmeti" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_72():
    bundle = get_full_ayah_tefsir_bundle(72)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 65 and bundle["verseKey"] == "2:65"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "cumartesi" in bundle["elmalili"]["excerpt"].lower() and "yasakları çiğneyen" in bundle["elmalili"]["excerpt"].lower()
    assert "cumartesi günü" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_73():
    bundle = get_full_ayah_tefsir_bundle(73)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 66 and bundle["verseKey"] == "2:66"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ibret-i müessire" in bundle["elmalili"]["excerpt"].lower() and "mev'iza" in bundle["elmalili"]["excerpt"].lower()
    assert "müttakiler için" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_74():
    bundle = get_full_ayah_tefsir_bundle(74)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 67 and bundle["verseKey"] == "2:67"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bakara" in bundle["elmalili"]["excerpt"].lower() and "cahillerden" in bundle["elmalili"]["excerpt"].lower()
    assert "allah’a sığınırım" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_75():
    bundle = get_full_ayah_tefsir_bundle(75)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 68 and bundle["verseKey"] == "2:68"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ikisi ortası" in bundle["elmalili"]["excerpt"].lower() and "emrolunduğunuz" in bundle["elmalili"]["excerpt"].lower()
    assert "ikisinin arası" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_76():
    bundle = get_full_ayah_tefsir_bundle(76)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 69 and bundle["verseKey"] == "2:69"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sarının en parlağı" in bundle["elmalili"]["excerpt"].lower() and "sürur" in bundle["elmalili"]["excerpt"].lower()
    assert "parlak sarı" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_77():
    bundle = get_full_ayah_tefsir_bundle(77)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 70 and bundle["verseKey"] == "2:70"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "müteşabih" in bundle["elmalili"]["excerpt"].lower() and "inşaallah" in bundle["elmalili"]["excerpt"].lower()
    assert "inşallah" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_78():
    bundle = get_full_ayah_tefsir_bundle(78)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 71 and bundle["verseKey"] == "2:71"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "her ayıptan sâlim" in bundle["elmalili"]["excerpt"].lower() and "emanet" in bundle["elmalili"]["excerpt"].lower()
    assert "alacası bulunmayan" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_79():
    bundle = get_full_ayah_tefsir_bundle(79)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 72 and bundle["verseKey"] == "2:72"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tedâra'tüm" in bundle["elmalili"]["excerpt"].lower() and "açığa çıkaracaktı" in bundle["elmalili"]["excerpt"].lower()
    assert "sakladığınızı ortaya" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_80():
    bundle = get_full_ayah_tefsir_bundle(80)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 73 and bundle["verseKey"] == "2:73"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ölüleri böyle diriltir" in bundle["elmalili"]["excerpt"].lower() and "ba'sü ba'delmevt" in bundle["elmalili"]["excerpt"].lower()
    assert "ölüleri diriltir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_81():
    bundle = get_full_ayah_tefsir_bundle(81)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 74 and bundle["verseKey"] == "2:74"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kalbleriniz katılaştı" in bundle["elmalili"]["excerpt"].lower() and "ırmaklar fışkırır" in bundle["elmalili"]["excerpt"].lower()
    assert "kalpleriniz yine katılaştı" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_82():
    bundle = get_full_ayah_tefsir_bundle(82)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 75 and bundle["verseKey"] == "2:75"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tahrif ederlerdi" in bundle["elmalili"]["excerpt"].lower() and "bile bile" in bundle["elmalili"]["excerpt"].lower()
    assert "tahrif" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_83():
    bundle = get_full_ayah_tefsir_bundle(83)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 76 and bundle["verseKey"] == "2:76"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "iman ettik" in bundle["elmalili"]["excerpt"].lower() and "delil" in bundle["elmalili"]["excerpt"].lower()
    assert "aleyhinizde delil" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_84():
    bundle = get_full_ayah_tefsir_bundle(84)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 77 and bundle["verseKey"] == "2:77"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "gizlediklerini" in bundle["elmalili"]["excerpt"].lower() and "açıkladıklarını" in bundle["elmalili"]["excerpt"].lower()
    assert "gizlediklerini de açığa vurduklarını da" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_85():
    bundle = get_full_ayah_tefsir_bundle(85)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 78 and bundle["verseKey"] == "2:78"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "emâniy" in bundle["elmalili"]["excerpt"].lower() and "kuruntu" in bundle["elmalili"]["excerpt"].lower()
    assert "kuruntulardan ibarettir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_86():
    bundle = get_full_ayah_tefsir_bundle(86)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 79 and bundle["verseKey"] == "2:79"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kendi elleriyle" in bundle["elmalili"]["excerpt"].lower() and "dünya menfaati" in bundle["elmalili"]["excerpt"].lower()
    assert "az bir bedel" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_87():
    bundle = get_full_ayah_tefsir_bundle(87)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 80 and bundle["verseKey"] == "2:80"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sayılı birkaç günden" in bundle["elmalili"]["excerpt"].lower() and "kırk gün" in bundle["elmalili"]["excerpt"].lower()
    assert "sayılı birkaç gün" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_88():
    bundle = get_full_ayah_tefsir_bundle(88)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 81 and bundle["verseKey"] == "2:81"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "her tarafından kuşatırsa" in bundle["elmalili"]["excerpt"].lower() and "zerre kadar imanı" in bundle["elmalili"]["excerpt"].lower()
    assert "çepeçevre kuşatırsa" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_89():
    bundle = get_full_ayah_tefsir_bundle(89)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 82 and bundle["verseKey"] == "2:82"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "cennet ashabıdırlar" in bundle["elmalili"]["excerpt"].lower() and "ikinci oluşun tohumu" in bundle["elmalili"]["excerpt"].lower()
    assert "ebedî kalacaklardır" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_90():
    bundle = get_full_ayah_tefsir_bundle(90)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 83 and bundle["verseKey"] == "2:83"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "güzel söz söyleyin" in bundle["kuranYolu"]["summary"].lower() and "ana babaya" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_91():
    bundle = get_full_ayah_tefsir_bundle(91)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 84 and bundle["verseKey"] == "2:84"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kanlarını dökmeyeceğinize" in bundle["kuranYolu"]["summary"].lower() and "yurtlarınızdan çıkarmayacağınıza" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_92():
    bundle = get_full_ayah_tefsir_bundle(92)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 85 and bundle["verseKey"] == "2:85"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kitabın bir kısmına iman" in bundle["elmalili"]["excerpt"].lower() and "fidye" in bundle["elmalili"]["excerpt"].lower()
    assert "kitabın bir kısmına inanıp" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_93():
    bundle = get_full_ayah_tefsir_bundle(93)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 86 and bundle["verseKey"] == "2:86"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ahireti verip" in bundle["elmalili"]["excerpt"].lower() and "hafifletilmez" in bundle["elmalili"]["excerpt"].lower()
    assert "dünya hayatını satın alan" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_94():
    bundle = get_full_ayah_tefsir_bundle(94)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 87 and bundle["verseKey"] == "2:87"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "beyyine" in bundle["elmalili"]["excerpt"].lower() and "meryem oğlu" in bundle["elmalili"]["excerpt"].lower()
    assert "rûhulkudüs" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_95():
    bundle = get_full_ayah_tefsir_bundle(95)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 88 and bundle["verseKey"] == "2:88"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kılıflı" in bundle["elmalili"]["excerpt"].lower() and "rahmetinden uzaklaştırdı" in bundle["elmalili"]["excerpt"].lower()
    assert "kalplerimiz perdelidir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_96():
    bundle = get_full_ayah_tefsir_bundle(96)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 89 and bundle["verseKey"] == "2:89"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "fetih isterlerdi" in bundle["elmalili"]["excerpt"].lower() and "tanıdıkları" in bundle["elmalili"]["excerpt"].lower()
    assert "bilip tanıdıkları" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_97():
    bundle = get_full_ayah_tefsir_bundle(97)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 90 and bundle["verseKey"] == "2:90"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kıskançlık" in bundle["elmalili"]["excerpt"].lower() and "gazap üzerine" in bundle["elmalili"]["excerpt"].lower()
    assert "gazap üstüne gazaba" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_98():
    bundle = get_full_ayah_tefsir_bundle(98)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 91 and bundle["verseKey"] == "2:91"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hedefi haktır" in bundle["elmalili"]["excerpt"].lower() and "nefsaniyet" in bundle["elmalili"]["excerpt"].lower()
    assert "doğrulayıcı olarak" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_99():
    bundle = get_full_ayah_tefsir_bundle(99)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 92 and bundle["verseKey"] == "2:92"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "apaçık belgelerle" in bundle["elmalili"]["excerpt"].lower() and "buzağıya taptınız" in bundle["elmalili"]["excerpt"].lower()
    assert "apaçık mûcizeler" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_100():
    bundle = get_full_ayah_tefsir_bundle(100)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 93 and bundle["verseKey"] == "2:93"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "şemsiye gibi" in bundle["elmalili"]["excerpt"].lower() and "işittik ve isyan ettik" in bundle["elmalili"]["excerpt"].lower()
    assert "sımsıkı sarılın" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_101():
    bundle = get_full_ayah_tefsir_bundle(101)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 94 and bundle["verseKey"] == "2:94"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "dârü'l-karar" in bundle["elmalili"]["excerpt"].lower() and "ahiret yurdu" in bundle["elmalili"]["excerpt"].lower()
    assert "yalnız size ait" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_102():
    bundle = get_full_ayah_tefsir_bundle(102)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 95 and bundle["verseKey"] == "2:95"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "vicdanları duyar" in bundle["elmalili"]["excerpt"].lower() and "bütün zalimleri bilir" in bundle["elmalili"]["excerpt"].lower()
    assert "ölümü temenni etmeyeceklerdir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_103():
    bundle = get_full_ayah_tefsir_bundle(103)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 96 and bundle["verseKey"] == "2:96"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bin sene ömür" in bundle["elmalili"]["excerpt"].lower() and "ameline göre" in bundle["elmalili"]["excerpt"].lower()
    assert "bin sene yaşasın" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_104():
    bundle = get_full_ayah_tefsir_bundle(104)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 97 and bundle["verseKey"] == "2:97"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kalbim uyumaz" in bundle["elmalili"]["excerpt"].lower() and "cebrail" in bundle["elmalili"]["excerpt"].lower()
    assert "hidayet rehberi ve müjdeci" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_105():
    bundle = get_full_ayah_tefsir_bundle(105)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 98 and bundle["verseKey"] == "2:98"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ilmî kesinlik" in bundle["elmalili"]["excerpt"].lower() and "cebraîl" in bundle["elmalili"]["excerpt"].lower()
    assert "cebrâil" in bundle["kuranYolu"]["summary"].lower() and "mîkâil" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_106():
    bundle = get_full_ayah_tefsir_bundle(106)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 99 and bundle["verseKey"] == "2:99"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "eğrisiz büğrüsüz" in bundle["elmalili"]["excerpt"].lower() and "muhkem" in bundle["elmalili"]["excerpt"].lower()
    assert "apaçık âyetler" in bundle["kuranYolu"]["summary"].lower() and "fâsıklar" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_107():
    bundle = get_full_ayah_tefsir_bundle(107)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 100 and bundle["verseKey"] == "2:100"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ahdi bozup" in bundle["elmalili"]["excerpt"].lower() and "antlaşmalarını bozmayı" in bundle["elmalili"]["excerpt"].lower()
    assert "bozup bir kenara" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_108():
    bundle = get_full_ayah_tefsir_bundle(108)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 101 and bundle["verseKey"] == "2:101"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "büsbütün arkalarına" in bundle["elmalili"]["excerpt"].lower() and "yolunu gözleyip" in bundle["elmalili"]["excerpt"].lower()
    assert "arkalarına atıp terk ettiler" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_109():
    bundle = get_full_ayah_tefsir_bundle(109)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 102 and bundle["verseKey"] == "2:102"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "süleyman" in bundle["elmalili"]["excerpt"].lower() and "efsun" in bundle["elmalili"]["excerpt"].lower()
    assert "allah’ın izni olmadıkça" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_110():
    bundle = get_full_ayah_tefsir_bundle(110)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 103 and bundle["verseKey"] == "2:103"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "rahmetinin genişliğine" in bundle["elmalili"]["excerpt"].lower() and "iman etseler" in bundle["elmalili"]["excerpt"].lower()
    assert "sevap daha hayırlı" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_111():
    bundle = get_full_ayah_tefsir_bundle(111)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 104 and bundle["verseKey"] == "2:104"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "seksen sekiz yerde" in bundle["elmalili"]["excerpt"].lower() and "edep öğretimi" in bundle["elmalili"]["excerpt"].lower()
    assert "unzurnâ" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_112():
    bundle = get_full_ayah_tefsir_bundle(112)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 105 and bundle["verseKey"] == "2:105"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sınır yoktur" in bundle["elmalili"]["excerpt"].lower() and "dilediğine tahsis" in bundle["elmalili"]["excerpt"].lower()
    assert "büyük lütuf sahibidir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_113():
    bundle = get_full_ayah_tefsir_bundle(113)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 106 and bundle["verseKey"] == "2:106"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "güneş gölgeyi neshetti" in bundle["elmalili"]["excerpt"].lower() and "tebdil" in bundle["elmalili"]["excerpt"].lower()
    assert "daha iyisini veya benzerini" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_114():
    bundle = get_full_ayah_tefsir_bundle(114)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 107 and bundle["verseKey"] == "2:107"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kâinat o'nun, söz o'nundur" in bundle["elmalili"]["excerpt"].lower() and "mülk o'nun" in bundle["elmalili"]["excerpt"].lower()
    assert "göklerin ve yerin mülkiyet" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_115():
    bundle = get_full_ayah_tefsir_bundle(115)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 108 and bundle["verseKey"] == "2:108"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "şaşkınlık vadilerine" in bundle["elmalili"]["excerpt"].lower() and "düz yolda sapmış" in bundle["elmalili"]["excerpt"].lower()
    assert "dosdoğru yoldan sapmış" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_116():
    bundle = get_full_ayah_tefsir_bundle(116)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 109 and bundle["verseKey"] == "2:109"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sabır ve sükunet" in bundle["elmalili"]["excerpt"].lower() and "hasetten" in bundle["elmalili"]["excerpt"].lower()
    assert "affedin ve hoşgörün" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_117():
    bundle = get_full_ayah_tefsir_bundle(117)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 110 and bundle["verseKey"] == "2:110"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yap iyiliği, at denize" in bundle["elmalili"]["excerpt"].lower() and "hâlik bilir" in bundle["elmalili"]["excerpt"].lower()
    assert "allah katında bulursunuz" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_118():
    bundle = get_full_ayah_tefsir_bundle(118)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 111 and bundle["verseKey"] == "2:111"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kendi kuruntularıdır" in bundle["elmalili"]["excerpt"].lower() and "burhan" in bundle["elmalili"]["excerpt"].lower()
    assert "kesin kanıtınızı getirin" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_119():
    bundle = get_full_ayah_tefsir_bundle(119)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 112 and bundle["verseKey"] == "2:112"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yüz aklığı" in bundle["elmalili"]["excerpt"].lower() and "selamet" in bundle["elmalili"]["excerpt"].lower()
    assert "kendini allah’a teslim ederse" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_120():
    bundle = get_full_ayah_tefsir_bundle(120)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 113 and bundle["verseKey"] == "2:113"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "necran" in bundle["elmalili"]["excerpt"].lower() and "ihtilafları kaldırmak" in bundle["elmalili"]["excerpt"].lower()
    assert "kıyamet günü aralarında hükmünü" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_121():
    bundle = get_full_ayah_tefsir_bundle(121)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 114 and bundle["verseKey"] == "2:114"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kendi yerinden başka" in bundle["elmalili"]["excerpt"].lower() and "bütün mescitler" in bundle["elmalili"]["excerpt"].lower()
    assert "mescidlerinde" in bundle["kuranYolu"]["summary"].lower() and "harap olması" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_122():
    bundle = get_full_ayah_tefsir_bundle(122)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 115 and bundle["verseKey"] == "2:115"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "doğusu ve batısı" in bundle["elmalili"]["excerpt"].lower() and "yeryüzünün her yanı mescit" in bundle["elmalili"]["excerpt"].lower()
    assert "doğu da allah’ındır batı da" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_123():
    bundle = get_full_ayah_tefsir_bundle(123)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 116 and bundle["verseKey"] == "2:116"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yücelerden de yücedir" in bundle["elmalili"]["excerpt"].lower() and "emrine boyun eğmiştir" in bundle["elmalili"]["excerpt"].lower()
    assert "hepsi de o’na boyun eğmişlerdir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_124():
    bundle = get_full_ayah_tefsir_bundle(124)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 117 and bundle["verseKey"] == "2:117"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "örneksiz ve benzersiz" in bundle["elmalili"]["excerpt"].lower() and "nedenselliğin" in bundle["elmalili"]["excerpt"].lower()
    assert "eşsiz-örneksiz yaratıcısıdır" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_125():
    bundle = get_full_ayah_tefsir_bundle(125)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 118 and bundle["verseKey"] == "2:118"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ilm-i yakîn" in bundle["elmalili"]["excerpt"].lower() and "kalbleri birbirine benzemiş" in bundle["elmalili"]["excerpt"].lower()
    assert "kalpleri hep birbirine benziyor" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_126():
    bundle = get_full_ayah_tefsir_bundle(126)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 119 and bundle["verseKey"] == "2:119"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "müjdeci ve korkutucu" in bundle["elmalili"]["excerpt"].lower() and "nâr-ı cahîm" in bundle["elmalili"]["excerpt"].lower()
    assert "müjdeci ve uyarıcı" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_127():
    bundle = get_full_ayah_tefsir_bundle(127)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 120 and bundle["verseKey"] == "2:120"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hidayet allah hidayetidir" in bundle["elmalili"]["excerpt"].lower() and "tutulup gidilen yol" in bundle["elmalili"]["excerpt"].lower()
    assert "asıl doğru yol ancak allah’ın yoludur" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_128():
    bundle = get_full_ayah_tefsir_bundle(128)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 121 and bundle["verseKey"] == "2:121"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hakkıyle tilavet" in bundle["elmalili"]["excerpt"].lower() and "kemal-i hürmet" in bundle["elmalili"]["excerpt"].lower()
    assert "hakkını vererek okumakta olanlar" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_129():
    bundle = get_full_ayah_tefsir_bundle(129)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 122 and bundle["verseKey"] == "2:122"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ilâhî ahdin sorumluluğunu" in bundle["elmalili"]["excerpt"].lower() and "nübüvvet nimetimi" in bundle["elmalili"]["excerpt"].lower()
    assert "geçmişte size verdiğim nimetimi" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_130():
    bundle = get_full_ayah_tefsir_bundle(130)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 123 and bundle["verseKey"] == "2:123"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kimseden fidye kabul edilmiyeceği" in bundle["elmalili"]["excerpt"].lower() and "üçüncü defa olarak hatırlatılıyor" in bundle["elmalili"]["excerpt"].lower()
    assert "kimse başkası için bir şey ödeyemez" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_131():
    bundle = get_full_ayah_tefsir_bundle(131)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 124 and bundle["verseKey"] == "2:124"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "imamet-i kübra" in bundle["elmalili"]["excerpt"].lower() and "kelimeler ile müptela kılmış" in bundle["elmalili"]["excerpt"].lower()
    assert "vaadim zalimleri kapsamaz" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_132():
    bundle = get_full_ayah_tefsir_bundle(132)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 125 and bundle["verseKey"] == "2:125"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "beytullah" in bundle["elmalili"]["excerpt"].lower() and "sevap mahalli" in bundle["elmalili"]["excerpt"].lower()
    assert "namaz kılacak bir yer edinin" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_133():
    bundle = get_full_ayah_tefsir_bundle(133)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 126 and bundle["verseKey"] == "2:126"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ekin ekmeye elverişsiz vadiyi güvenli bir belde yap" in bundle["elmalili"]["excerpt"].lower() and "kedâ tepesine" in bundle["elmalili"]["excerpt"].lower()
    assert "burayı güvenli bir şehir yap" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_134():
    bundle = get_full_ayah_tefsir_bundle(134)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 127 and bundle["verseKey"] == "2:127"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "beyt'in kaidelerini, temellerini yükseltiyordu" in bundle["elmalili"]["excerpt"].lower() and "duamızı işitir, niyetlerimizi bilirsin" in bundle["elmalili"]["excerpt"].lower()
    assert "temellerini yükseltiyordu" in bundle["kuranYolu"]["summary"].lower() and "bizden bunu kabul buyur" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_135():
    bundle = get_full_ayah_tefsir_bundle(135)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 128 and bundle["verseKey"] == "2:128"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yüzü ve özü ile sırf sana yönelmiş" in bundle["elmalili"]["excerpt"].lower() and "bize bir kerre değil, daima merhametle bak" in bundle["elmalili"]["excerpt"].lower()
    assert "soyumuzdan da sana teslim olacak bir ümmet çıkar" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_136():
    bundle = get_full_ayah_tefsir_bundle(136)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 129 and bundle["verseKey"] == "2:129"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "annemin rüyasıyım" in bundle["elmalili"]["excerpt"].lower() and "allahümme salli" in bundle["elmalili"]["excerpt"].lower()
    assert "kitabı ve hikmeti öğretecek, onları arındıracak" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_137():
    bundle = get_full_ayah_tefsir_bundle(137)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 130 and bundle["verseKey"] == "2:130"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "temizlik ve sâfiyet özü olarak" in bundle["elmalili"]["excerpt"].lower() and "imamet-i kübraya" in bundle["elmalili"]["excerpt"].lower()
    assert "onu dünyada seçkin kıldık" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_138():
    bundle = get_full_ayah_tefsir_bundle(138)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 131 and bundle["verseKey"] == "2:131"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hudûs-i âlem" in bundle["elmalili"]["excerpt"].lower() and "yıldızların, ayın ve güneşin batmasından" in bundle["elmalili"]["excerpt"].lower()
    assert "âlemlerin rabbine teslim oldum" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_139():
    bundle = get_full_ayah_tefsir_bundle(139)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 132 and bundle["verseKey"] == "2:132"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "size dinlerin en safını" in bundle["elmalili"]["excerpt"].lower() and "kâmil bir müslüman olarak ölmekten" in bundle["elmalili"]["excerpt"].lower()
    assert "allah sizin için bu dini seçti" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_140():
    bundle = get_full_ayah_tefsir_bundle(140)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 133 and bundle["verseKey"] == "2:133"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bir olan o ilâha ibadet edecek" in bundle["elmalili"]["excerpt"].lower() and "nebiyyen mislî" in bundle["elmalili"]["excerpt"].lower()
    assert "benden sonra kime kulluk edeceksiniz" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_141():
    bundle = get_full_ayah_tefsir_bundle(141)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 134 and bundle["verseKey"] == "2:134"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "herkesin menfaati kendi kazancında" in bundle["elmalili"]["excerpt"].lower() and "kuru bir nesep ve mensubiyet iddiasıyla" in bundle["elmalili"]["excerpt"].lower()
    assert "onlar bir ümmetti gelip geçti" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_142():
    bundle = get_full_ayah_tefsir_bundle(142)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 135 and bundle["verseKey"] == "2:135"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "küfür ve şirkten arınmış, hakka ve tevhide yönelik" in bundle["elmalili"]["excerpt"].lower() and "müşriklerden değildi" in bundle["elmalili"]["excerpt"].lower()
    assert "o, müşriklerden değildi" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_143():
    bundle = get_full_ayah_tefsir_bundle(143)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 136 and bundle["verseKey"] == "2:136"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hiç birini inkar etmeyiz, hepsinin peygamberliğini kabul ederiz" in bundle["elmalili"]["excerpt"].lower() and "en mükemmel bir din ve muhteşem bir ümmettir" in bundle["elmalili"]["excerpt"].lower()
    assert "onlar arasında ayırım yapmayız" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_144():
    bundle = get_full_ayah_tefsir_bundle(144)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 137 and bundle["verseKey"] == "2:137"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "onların şerrine karşı allah sana kâfidir" in bundle["elmalili"]["excerpt"].lower() and "hakka ihlas ile sarılmanın hükmü felah" in bundle["elmalili"]["excerpt"].lower()
    assert "onlara karşı allah sana yeter" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_145():
    bundle = get_full_ayah_tefsir_bundle(145)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 138 and bundle["verseKey"] == "2:138"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "allah boyasına bakınız" in bundle["elmalili"]["excerpt"].lower() and "din fıtrî bir din, iman ilâhî bir iman" in bundle["elmalili"]["excerpt"].lower()
    assert "allah’ın boyasıyla boyandık" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_146():
    bundle = get_full_ayah_tefsir_bundle(146)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 139 and bundle["verseKey"] == "2:139"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "din ve vicdan hürriyetine riayet ederiz" in bundle["elmalili"]["excerpt"].lower() and "amellerimizde ancak o'na ihlas ile hareket ederiz" in bundle["elmalili"]["excerpt"].lower()
    assert "bizim yaptıklarımız bize, sizin yaptıklarınız da size aittir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_147():
    bundle = get_full_ayah_tefsir_bundle(147)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 140 and bundle["verseKey"] == "2:140"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "elbette allah daha iyi bilir" in bundle["elmalili"]["excerpt"].lower() and "doğru olan bir şahitliği yapmayıp, sus pus olmak" in bundle["elmalili"]["excerpt"].lower()
    assert "siz mi daha iyi bilirsiniz, yoksa allah mı?" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_148():
    bundle = get_full_ayah_tefsir_bundle(148)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 141 and bundle["verseKey"] == "2:141"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "herkes ameliyle hesaba çekilecektir" in bundle["elmalili"]["excerpt"].lower() and "bu çalışma ilkesine iyi riayet edin" in bundle["elmalili"]["excerpt"].lower()
    assert "sorguya çekilecek değilsiniz" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_149():
    bundle = get_full_ayah_tefsir_bundle(149)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 142 and bundle["verseKey"] == "2:142"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "namazda dönülen mekana isim ve terim olmuştur" in bundle["elmalili"]["excerpt"].lower() and "doğu da, batı da allah'ındır" in bundle["elmalili"]["excerpt"].lower()
    assert "doğu da batı da allah’ındır" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_150():
    bundle = get_full_ayah_tefsir_bundle(150)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 143 and bundle["verseKey"] == "2:143"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "biz sizi vasat (orta), merkez ve her tarafı denk" in bundle["elmalili"]["excerpt"].lower() and "adil bir şahit ve örnek alınacak kimseler olasınız" in bundle["elmalili"]["excerpt"].lower()
    assert "sizi aşırılıklardan uzak bir ümmet yaptık" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_151():
    bundle = get_full_ayah_tefsir_bundle(151)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 144 and bundle["verseKey"] == "2:144"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "pek memnun olacağın bir kıbleye kesinlikle çevireceğiz" in bundle["elmalili"]["excerpt"].lower() and "tam bir güvenlik hedef tutulduğu için ona" in bundle["elmalili"]["excerpt"].lower()
    assert "yüzünü mescid-i harâm tarafına çevir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_152():
    bundle = get_full_ayah_tefsir_bundle(152)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 145 and bundle["verseKey"] == "2:145"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "her türlü mucize ve delili de getirsen" in bundle["elmalili"]["excerpt"].lower() and "onlar birbirlerinin kıblesine de tabi olmazlar" in bundle["elmalili"]["excerpt"].lower()
    assert "onlar birbirinin kıblesine de uymazlar" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_153():
    bundle = get_full_ayah_tefsir_bundle(153)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 146 and bundle["verseKey"] == "2:146"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tıpkı oğullarını tanıdıkları gibi tanırlar, bilirler" in bundle["elmalili"]["excerpt"].lower() and "gerçeği gizlemeyip açıktan ikrar ve itiraf etmek de lazımdır" in bundle["elmalili"]["excerpt"].lower()
    assert "kendi oğullarını tanıdıkları gibi tanırlar" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_154():
    bundle = get_full_ayah_tefsir_bundle(154)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 147 and bundle["verseKey"] == "2:147"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "o hak emir, rabbindendir" in bundle["elmalili"]["excerpt"].lower() and "kıblesiz bir ümmet olamaz" in bundle["elmalili"]["excerpt"].lower()
    assert "sakın şüpheye düşenlerden olma!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_155():
    bundle = get_full_ayah_tefsir_bundle(155)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 148 and bundle["verseKey"] == "2:148"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tek düzen, tek ümit ve tek hedefli büyük bir cemaat" in bundle["elmalili"]["excerpt"].lower() and "her nerede olursanız olunuz, allah hepinizi bir araya getirir" in bundle["elmalili"]["excerpt"].lower()
    assert "öyleyse hayırlarda yarışın" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_156():
    bundle = get_full_ayah_tefsir_bundle(156)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 149 and bundle["verseKey"] == "2:149"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "herhangi bir beldeden yola çıkarsan" in bundle["elmalili"]["excerpt"].lower() and "gerek ikamet halinde ve gerekse yolculukta olsun" in bundle["elmalili"]["excerpt"].lower()
    assert "allah yaptıklarınızdan habersiz değildir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_157():
    bundle = get_full_ayah_tefsir_bundle(157)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 150 and bundle["verseKey"] == "2:150"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "siz onların hiç birinden korkmayınız da, benden korkunuz" in bundle["elmalili"]["excerpt"].lower() and "asıl nimet, doğru yola ulaşmaktı" in bundle["elmalili"]["excerpt"].lower()
    assert "onlardan korkmayın, benden korkun" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_158():
    bundle = get_full_ayah_tefsir_bundle(158)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 151 and bundle["verseKey"] == "2:151"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bütün filozoflara ders verecek kitap ve hikmet öğretiyor" in bundle["elmalili"]["excerpt"].lower() and "insanlığa ne getirdi" in bundle["elmalili"]["excerpt"].lower()
    assert "size kitabı ve hikmeti öğretiyor" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_159():
    bundle = get_full_ayah_tefsir_bundle(159)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 152 and bundle["verseKey"] == "2:152"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "zerrenin kutsal âleme bir ayna olduğunu görmektir" in bundle["elmalili"]["excerpt"].lower() and "bir muhabbetin, bir olgun aşkın eseridir" in bundle["elmalili"]["excerpt"].lower()
    assert "artık siz beni anın ki ben de sizi anayım" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_160():
    bundle = get_full_ayah_tefsir_bundle(160)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 153 and bundle["verseKey"] == "2:153"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sabır, her başarının başıdır" in bundle["elmalili"]["excerpt"].lower() and "hatta yaşamak, sabretmektir" in bundle["elmalili"]["excerpt"].lower()
    assert "sabır ve namazla yardım dileyin" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_161():
    bundle = get_full_ayah_tefsir_bundle(161)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 154 and bundle["verseKey"] == "2:154"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hem gerçek hayatla diridirler" in bundle["elmalili"]["excerpt"].lower() and "şehitler allah katında diridirler" in bundle["elmalili"]["excerpt"].lower()
    assert "hayır, onlar diridirler, fakat siz bilemezsiniz" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_162():
    bundle = get_full_ayah_tefsir_bundle(162)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 155 and bundle["verseKey"] == "2:155"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "onlar için hiçbir korku yoktur ve onlar üzülmeyeceklerdir" in bundle["elmalili"]["excerpt"].lower() and "böyle bazı sıkıntılarla imtihan edeceğiz" in bundle["elmalili"]["excerpt"].lower()
    assert "sabredenleri müjdele!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_163():
    bundle = get_full_ayah_tefsir_bundle(163)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 156 and bundle["verseKey"] == "2:156"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "biz, her halde allah'ınız ve mutlaka o'na dönüp varacağız." in bundle["elmalili"]["excerpt"].lower() and "lezzetlerin en büyüğü de rıza lezzetidir." in bundle["elmalili"]["excerpt"].lower()
    assert "doğrusu biz allah’a aidiz ve kuşkusuz o’na döneceğiz" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_164():
    bundle = get_full_ayah_tefsir_bundle(164)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 157 and bundle["verseKey"] == "2:157"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "allah'ın salevâtı, bütün günahların bağışlanmasıdır." in bundle["elmalili"]["excerpt"].lower() and "gir iyi kullarımın arasına! gir cennetime." in bundle["elmalili"]["excerpt"].lower()
    assert "rablerinin lütufları ve rahmeti bunlar içindir ve işte doğru yola ulaşmış olanlar da bunlardır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_165():
    bundle = get_full_ayah_tefsir_bundle(165)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 158 and bundle["verseKey"] == "2:158"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "mescid-i haram etrafında bulunan safâ ve merve tepeleri allah'ın alâmetlerindendir." in bundle["elmalili"]["excerpt"].lower() and "allah'ın başladığı ile başlayınız." in bundle["elmalili"]["excerpt"].lower()
    assert "safâ ile merve allah’ın nişânelerindendir" in bundle["kuranYolu"]["summary"].lower()
    assert any(p.get("nameTr") == "Safâ ve Merve Tepeleri" for p in bundle["kuranYolu"].get("places", []))


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_166():
    bundle = get_full_ayah_tefsir_bundle(166)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 159 and bundle["verseKey"] == "2:159"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "din işleriyle ilgili hiçbir bilgi gizlenmemelidir." in bundle["elmalili"]["excerpt"].lower() and "hakka karşı susan dilsiz şeytandır." in bundle["elmalili"]["excerpt"].lower()
    assert "açık delillerle hidayet bilgisini -kitapta onu insanlara apaçık göstermemizden sonra- gizleyenler yok mu" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_167():
    bundle = get_full_ayah_tefsir_bundle(167)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 160 and bundle["verseKey"] == "2:160"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tevbeleri çokça kabul eden ve çok merhamet eden ancak benim." in bundle["elmalili"]["excerpt"].lower() and "her günahın kendine mahsus bir tevbesi ve her çeşit inkarın bir iman tarzı vardır." in bundle["elmalili"]["excerpt"].lower()
    assert "ancak tövbe edenler, kendilerini düzeltenler ve gerçeği açıkça ifade edenler bunun dışındadır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_168():
    bundle = get_full_ayah_tefsir_bundle(168)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 161 and bundle["verseKey"] == "2:161"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "allah'ın indirdiği apaçık delillere, hidayete" in bundle["elmalili"]["excerpt"].lower() and "kur'ân'a iman etmeyip inkarda ısrar eden ve kâfir olarak ölenler" in bundle["elmalili"]["excerpt"].lower()
    assert "gerçekleri inkâr eden ve inkârcılığa saplanmış olarak ölenlere gelince" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_169():
    bundle = get_full_ayah_tefsir_bundle(169)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 162 and bundle["verseKey"] == "2:162"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "onlar bu lanetin içinde ebedî olarak kalırlar." in bundle["elmalili"]["excerpt"].lower() and "siz artık inkar ve anlaşmazlıktan vazgeçip, hepiniz tevhid dairesine giriniz." in bundle["elmalili"]["excerpt"].lower()
    assert "onlar hep lânette kalacaklar; azapları hafifletilmeyecek ve yüzlerine bakılmayacak!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_170():
    bundle = get_full_ayah_tefsir_bundle(170)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 163 and bundle["verseKey"] == "2:163"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hepinizin ibadet ve kulluğuna layık ve buna hakkı olan gerçek ilâhınız, bir tek ilâhtır." in bundle["elmalili"]["excerpt"].lower() and "bütün rahmetler o'nun, en ince merhametler o'nundur." in bundle["elmalili"]["excerpt"].lower()
    assert "mabudunuz tek ilâh olan allah’tır; o’ndan başka ilâh yoktur; o rahmândır, rahîmdir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_171():
    bundle = get_full_ayah_tefsir_bundle(171)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 164 and bundle["verseKey"] == "2:164"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "göklerin ve yerin yaratılması ve buna bağlı yaratılış olayları" in bundle["elmalili"]["excerpt"].lower() and "tabaka tabaka yörüngelere" in bundle["elmalili"]["excerpt"].lower()
    assert "göklerin ve yerin yaratılışında, gece ve gündüzün değişmesinde" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_172():
    bundle = get_full_ayah_tefsir_bundle(172)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 165 and bundle["verseKey"] == "2:165"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sevginin hükmü ise itaattır." in bundle["elmalili"]["excerpt"].lower() and "her insanın tuttuğu yolda hareket başlangıcı onun mabududur." in bundle["elmalili"]["excerpt"].lower()
    assert "bütün kuvvetin allah’a ait olduğunu ve allah’ın azabının çok şiddetli olduğunu anlasalardı!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_173():
    bundle = get_full_ayah_tefsir_bundle(173)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 166 and bundle["verseKey"] == "2:166"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "aralarındaki bütün bağlantı sebepleri kesilir." in bundle["elmalili"]["excerpt"].lower() and "arkalarına düşüp kendilerine tâbi olanlardan uzaklaştıkları" in bundle["elmalili"]["excerpt"].lower()
    assert "aralarındaki bağlar kopmuştur." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_174():
    bundle = get_full_ayah_tefsir_bundle(174)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 167 and bundle["verseKey"] == "2:167"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "büyük hasretler, son derece acı ve faydasız pişmanlıklar halinde gösterecektir." in bundle["elmalili"]["excerpt"].lower() and "bütün sevgisini allah'a olan sevgisinde toplamalıdır." in bundle["elmalili"]["excerpt"].lower()
    assert "ne olurdu, bize ikinci bir fırsat verilseydi" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_175():
    bundle = get_full_ayah_tefsir_bundle(175)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 168 and bundle["verseKey"] == "2:168"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "helali hoş ve tertemiz olarak yiyiniz." in bundle["elmalili"]["excerpt"].lower() and "helalinden kazanınız, haram, pis, şüpheli şeylerden sakınınız." in bundle["elmalili"]["excerpt"].lower()
    assert "yeryüzünde bulunan maddelerin helâl ve temiz olanlarından yiyin" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_176():
    bundle = get_full_ayah_tefsir_bundle(176)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 169 and bundle["verseKey"] == "2:169"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "olgun bir akıl ve temiz bir kalb sahipleri için" in bundle["elmalili"]["excerpt"].lower() and "kendi kendinize bilemeyeceğiniz şeyleri allah'a karşı iftira olarak söylemenizi emreder." in bundle["elmalili"]["excerpt"].lower()
    assert "o size ancak kötülüğü, çirkinliği, allah hakkında bilmediğiniz şeyler söylemenizi buyurur." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_177():
    bundle = get_full_ayah_tefsir_bundle(177)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 170 and bundle["verseKey"] == "2:170"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "allah'ın emrine ve delile dayanan ilim gerçektir." in bundle["elmalili"]["excerpt"].lower() and "zarar kadîm olmaz." in bundle["elmalili"]["excerpt"].lower()
    assert "ya atalarının aklı bir şeye ermemiş, doğru yolu bulamamışlarsa!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_178():
    bundle = get_full_ayah_tefsir_bundle(178)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 171 and bundle["verseKey"] == "2:171"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "duyup dinlediği kuru ses, çıkardığı yine kuru sestir, mânâdan haberi yoktur." in bundle["elmalili"]["excerpt"].lower() and "mânâsız seslerle ıslık, düdük çalar" in bundle["elmalili"]["excerpt"].lower()
    assert "onlar sağır, dilsiz ve kördürler; çünkü onlar düşünmezler." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_179():
    bundle = get_full_ayah_tefsir_bundle(179)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 172 and bundle["verseKey"] == "2:172"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "size kısmet ettiğimiz rızıkların maddi ve manevi temiz olanlarından yiyiniz." in bundle["elmalili"]["excerpt"].lower() and "helalinden yemek bir hak, fakat haramdan kaçınıp allah'a şükretmek bir vazifedir." in bundle["elmalili"]["excerpt"].lower()
    assert "size verdiğimiz rızıkların temiz olanlarından yiyin ve allah’a şükredin; eğer o’na kulluk ediyorsanız." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_180():
    bundle = get_full_ayah_tefsir_bundle(180)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 173 and bundle["verseKey"] == "2:173"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "zaruretler, haram olan şeyleri mübah kılar." in bundle["elmalili"]["excerpt"].lower() and "zaruretler, kendi miktarınca takdir olunur." in bundle["elmalili"]["excerpt"].lower()
    assert "haksızlığa sapmadıkça, sınırı aşmadıkça kendisine günah yoktur." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_181():
    bundle = get_full_ayah_tefsir_bundle(181)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 174 and bundle["verseKey"] == "2:174"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "dünya muradına ermek için allah'ın kitabını veya o kitabın hükümlerini gizleyen" in bundle["elmalili"]["excerpt"].lower() and "allah'-ın kelâmını gizlediklerinden, ahirette rahmet sözünden mahrum kalacaklardır." in bundle["elmalili"]["excerpt"].lower()
    assert "onlar karınlarına ateşten başka bir şey doldurmuyorlar." in bundle["kuranYolu"]["summary"].lower() and "onlar için elem verici bir azap vardır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_182():
    bundle = get_full_ayah_tefsir_bundle(182)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 175 and bundle["verseKey"] == "2:175"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hidayeti sapıklığa, mağfireti azaba satmış" in bundle["elmalili"]["excerpt"].lower() and "dünya zevklerinden birini feda etmeye" in bundle["elmalili"]["excerpt"].lower()
    assert "doğru yol karşılığında sapkınlığı, mağfiret karşılığında azabı satın almış kimselerdir." in bundle["kuranYolu"]["summary"].lower() and "ateşe ne kadar da dayanıklılarmış." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_183():
    bundle = get_full_ayah_tefsir_bundle(183)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 176 and bundle["verseKey"] == "2:176"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kitabını şüphesiz hak ile, hakla ilgili, hakkı söyler olarak indirdi." in bundle["elmalili"]["excerpt"].lower() and "insanlar için haktan başka birleşme yolu ve hakka uymaktan başka mutluluk sebebi yoktur." in bundle["elmalili"]["excerpt"].lower()
    assert "kitabı hak olarak indirmiş olması" in bundle["kuranYolu"]["summary"].lower() and "ayrılıkçılık içine düşmüş bulunmalarıdır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_184():
    bundle = get_full_ayah_tefsir_bundle(184)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 177 and bundle["verseKey"] == "2:177"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yüzlerinizi doğuya ve batıya doğru çevirmeniz, işin aslında istenen erginlik ve hayır değildir." in bundle["elmalili"]["excerpt"].lower() and "müttakiler bunlardır, bu iyilik ve doğruluk sahipleridir." in bundle["elmalili"]["excerpt"].lower()
    assert "yüzlerinizi doğuya ve batıya çevirmeniz erdemlilik değildir." in bundle["kuranYolu"]["summary"].lower() and "işte takvâ sahipleri bunlardır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_185():
    bundle = get_full_ayah_tefsir_bundle(185)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 178 and bundle["verseKey"] == "2:178"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "yaşama hakkındaki eşitliği kurup ilan etti." in bundle["elmalili"]["excerpt"].lower() and "kasden bir insan öldürmenin asıl gereği kısastır." in bundle["elmalili"]["excerpt"].lower()
    assert "ancak her kime, kardeşi tarafından bir şey bağışlanırsa artık ona hakkaniyetle uymalı" in bundle["kuranYolu"]["summary"].lower() and "bu, rabbinizden bir hafifletme, bir rahmettir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_186():
    bundle = get_full_ayah_tefsir_bundle(186)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 179 and bundle["verseKey"] == "2:179"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kısas, hayat hakkının ve canı korumanın gereğidir." in bundle["elmalili"]["excerpt"].lower() and "toplumun yaşama hakkını da güvenceye alma vardır." in bundle["elmalili"]["excerpt"].lower()
    assert "kısasta sizin için hayat vardır, ey akıl sahipleri, umulur ki sakınırsınız." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_187():
    bundle = get_full_ayah_tefsir_bundle(187)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 180 and bundle["verseKey"] == "2:180"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bunun uygulanması ve yerine getirilmesi, müttakiler üzerine bir hak olarak vacib oldu." in bundle["elmalili"]["excerpt"].lower() and "mal sahiplerinin, ana, baba ve yakınlarına meşru bir şekilde ve uygun bir tarzda mal vasiyeti yapması" in bundle["elmalili"]["excerpt"].lower()
    assert "eğer geriye mal bırakıyorsa anasına, babasına ve akrabasına uygun bir vasiyette bulunması" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_188():
    bundle = get_full_ayah_tefsir_bundle(188)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 181 and bundle["verseKey"] == "2:181"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bilinen bir şekilde meşru bir vasiyet yapıldıktan sonra onu değil iptale, değiştirmeye bile kimsenin yetkisi yoktur." in bundle["elmalili"]["excerpt"].lower() and "şüphesiz ki allah her şeyi işitir ve bilir." in bundle["elmalili"]["excerpt"].lower()
    assert "onu işittikten sonra kim değiştirirse günahı, yalnızca onu değiştirene ait olur." in bundle["kuranYolu"]["summary"].lower() and "allah her şeyi işitir, her şeyi bilir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_189():
    bundle = get_full_ayah_tefsir_bundle(189)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 182 and bundle["verseKey"] == "2:182"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "zulmü, adalete çevirmekle aradaki kötülüğü kaldırırsa" in bundle["elmalili"]["excerpt"].lower() and "vasiyette zarar vermek, büyük günahlardandır." in bundle["elmalili"]["excerpt"].lower()
    assert "hakkı çiğnemesinden veya günaha girmesinden korkar da (ilgililerin) aralarını düzeltirse ona bir günah yoktur." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_190():
    bundle = get_full_ayah_tefsir_bundle(190)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 183 and bundle["verseKey"] == "2:183"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "nefs-i emmare, bu cihadla terbiye edilir." in bundle["elmalili"]["excerpt"].lower() and "oruç, öteden beri tatbik edilegelen ilâhî bir kanundur." in bundle["elmalili"]["excerpt"].lower()
    assert "sizden öncekilerin üzerine yazıldığı gibi sakınasınız diye sizin üzerinize de sayılı günlerde oruç yazıldı." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_191():
    bundle = get_full_ayah_tefsir_bundle(191)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 184 and bundle["verseKey"] == "2:184"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "size farz kılınan oruç, sayılı günlerdedir." in bundle["elmalili"]["excerpt"].lower() and "ölçü göstermek ise, dinin ona tanıdığı bir kolaylıktır." in bundle["elmalili"]["excerpt"].lower()
    assert "orucu tutmakta zorlananlar için bir yoksulun (günlük) yiyeceği kadar fidye yeterlidir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_192():
    bundle = get_full_ayah_tefsir_bundle(192)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 185 and bundle["verseKey"] == "2:185"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ramazan ayı da iman edenleri günahlardan yıkayıp kalblerini temizlediği için bu adla anılmıştır." in bundle["elmalili"]["excerpt"].lower() and "hilalin iki görünüşü arasındaki süredir." in bundle["elmalili"]["excerpt"].lower()
    assert "allah sizin için kolaylık istiyor, güçlük çekmenizi istemiyor." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_193():
    bundle = get_full_ayah_tefsir_bundle(193)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 186 and bundle["verseKey"] == "2:186"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "şayet kullarım, sana benden sordularsa, gerçekten ben çok yakınımdır." in bundle["elmalili"]["excerpt"].lower() and "ben, gerçekten yakınım, yani bana dua ettiği vakit, dua edenin duasını kabul ederim" in bundle["elmalili"]["excerpt"].lower()
    assert "kullarım sana beni sorduklarında bilsinler ki şüphesiz ben yakınım, bana dua ettiğinde dua edenin dileğine karşılık veririm." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_194():
    bundle = get_full_ayah_tefsir_bundle(194)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 187 and bundle["verseKey"] == "2:187"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "çünkü onlar sizin elbiseniz, örtünüz, siz de onların elbisesi, örtüsüsünüz." in bundle["elmalili"]["excerpt"].lower() and "siyah iplikten beyaz iplik size seçilinceye kadar" in bundle["elmalili"]["excerpt"].lower()
    assert "fecrin beyaz ipi siyah ipinden sizin için ayırt edilir hale gelinceye kadar yiyin için, sonra orucu geceye kadar tamamlayın." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_195():
    bundle = get_full_ayah_tefsir_bundle(195)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 188 and bundle["verseKey"] == "2:188"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "sakın haksız mal yemeyin." in bundle["elmalili"]["excerpt"].lower() and "hakimlerinizi bozmamış, zulme meydan vermemiş" in bundle["elmalili"]["excerpt"].lower()
    assert "mallarınızı aranızda haksızlıkla yemeyin. bile bile, günaha saparak, insanların mallarından bir kısmını yemeniz için onun bir parçasını yetkililere aktarmayın." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_196():
    bundle = get_full_ayah_tefsir_bundle(196)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 189 and bundle["verseKey"] == "2:189"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert 'hilâlin çoğuludur. hilâl: "ayın insanlara ilk göründüğü sıradaki hâlidir."' in bundle["elmalili"]["excerpt"].lower() and "sen ihramlı olduğun halde kapıdan girdin." in bundle["elmalili"]["excerpt"].lower()
    assert "sana hilâlleri soruyorlar." in bundle["kuranYolu"]["summary"].lower() and "evlere kapılarından gelin;" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_197():
    bundle = get_full_ayah_tefsir_bundle(197)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 190 and bundle["verseKey"] == "2:190"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "fakat savaş âyetleri iki çeşittir:" in bundle["elmalili"]["excerpt"].lower() and "bu âyet ise sadece savaş âyeti değil, savaşmayı emreden âyettir." in bundle["elmalili"]["excerpt"].lower()
    assert "size karşı savaşanlarla siz de allah yolunda savaşın, fakat aşırılığa sapmayın; allah aşırılığa sapanları sevmez." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_198():
    bundle = get_full_ayah_tefsir_bundle(198)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 191 and bundle["verseKey"] == "2:191"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "191-allah yolunda savaş da edin, o kimselerle ki, sizinle fiilen savaşıyor veya savaşacaktır." in bundle["elmalili"]["excerpt"].lower() and "harp ilan etmeyen veya kadın, çocuk, çok yaşlı, manastırdaki rahibler gibi" in bundle["elmalili"]["excerpt"].lower()
    assert "fitne öldürmekten daha kötüdür. mescid-i harâm civarında onlar sizinle savaşmadıkça siz de orada onlarla savaşmayın." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_199():
    bundle = get_full_ayah_tefsir_bundle(199)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 192 and bundle["verseKey"] == "2:192"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "192- eğer onlar küfürden vaz geçerlerse, allah da çok bağışlayıcıdır, çok merhamet edicidir." in bundle["elmalili"]["excerpt"].lower() and '"sizi çıkardıkları yerden, onları çıkarın." kaydının delâletiyle' in bundle["elmalili"]["excerpt"].lower()
    assert "eğer onlar vazgeçerlerse, artık allah bağışlayıcıdır, merhametlidir" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_200():
    bundle = get_full_ayah_tefsir_bundle(200)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 193 and bundle["verseKey"] == "2:193"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "193- onlarla o şekilde savaşın ki, hatta fitne, yani şirk ve ayrılık olmasın da, din hep allah için olsun, yalnız allah'a boyun eğilip, itaat edilsin." in bundle["elmalili"]["excerpt"].lower() and "fitnenin başı olan şirk kalksın." in bundle["elmalili"]["excerpt"].lower()
    assert "fitne ortadan kalkıncaya ve din yalnız allah’ın oluncaya kadar onlarla savaşın; fakat vazgeçerlerse, artık zalimlerden başkasına saldırmak yoktur." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_201():
    bundle = get_full_ayah_tefsir_bundle(201)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 194 and bundle["verseKey"] == "2:194"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "haram ay, haram aya; hürmetler, hürmetlere kısastır." in bundle["elmalili"]["excerpt"].lower() and "bir tecavüze karşı ayniyle karşılık vermek tecavüz değil, tecavüzün cezasıdır." in bundle["elmalili"]["excerpt"].lower()
    assert "haram ayın karşılığı haram aydır; saldırmazlık kurallarına riayet karşılıklıdır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_202():
    bundle = get_full_ayah_tefsir_bundle(202)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 195 and bundle["verseKey"] == "2:195"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "allah yolunda infak da yapın." in bundle["elmalili"]["excerpt"].lower() and "ey müslümanlar! bu âyet biz ensar topluluğu hakkında nazil oldu." in bundle["elmalili"]["excerpt"].lower()
    assert "kendi ellerinizle kendinizi tehlikeye atmayın." in bundle["kuranYolu"]["summary"].lower() and "kuşkusuz allah iyilik edenleri sever." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_203():
    bundle = get_full_ayah_tefsir_bundle(203)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 196 and bundle["verseKey"] == "2:196"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "tahsis edilen bir zamanda, tahsis edilen bir yeri özel bir şekilde ziyarettir" in bundle["elmalili"]["excerpt"].lower() and "birtakım hususlar ki müstehabları ve edepleri ile beraber tafsilatı fıkıh kitaplarındadır." in bundle["elmalili"]["excerpt"].lower()
    assert "haccı ve umreyi allah için eksiksiz yerine getirin; engellenirseniz kolayınıza gelen bir kurban gönderin." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_204():
    bundle = get_full_ayah_tefsir_bundle(204)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 197 and bundle["verseKey"] == "2:197"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hac bilinen aylardır. yani haccın vakti öteden beri insanlar arasında belli olan aylardır." in bundle["elmalili"]["excerpt"].lower() and "bir ahlâkî alıştırma hikmetleri bulunduğu unutulmamalıdır." in bundle["elmalili"]["excerpt"].lower()
    assert "hac bilinen aylardadır. kim o aylarda hacca karar verip niyet ederse" in bundle["kuranYolu"]["summary"].lower() and "azık edinin; kuşkusuz azığın en hayırlısı takvâdır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_205():
    bundle = get_full_ayah_tefsir_bundle(205)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 198 and bundle["verseKey"] == "2:198"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "rabbinizin herhangi bir lütuf ve ihsanını istemenizde size hiçbir vebal ve günah yoktur." in bundle["elmalili"]["excerpt"].lower() and "günah pisliklerinden temizlenerek allah katında cennetlere layık olan güzel manevi bir koku kazanmaları gerçekten arafat dağının özelliklerindendir." in bundle["elmalili"]["excerpt"].lower()
    assert "rabbinizden bir lütuf beklemenizde sizin için bir günah yoktur." in bundle["kuranYolu"]["summary"].lower() and "arafat’tan dalga dalga indiğinizde meş‘ar-i haram’da allah’ı zikredin" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_206():
    bundle = get_full_ayah_tefsir_bundle(206)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 199 and bundle["verseKey"] == "2:199"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "onlarla vakfe yerinde eşitliğe razı olmazlardı." in bundle["elmalili"]["excerpt"].lower() and "hacda herkesin arafat'ta bulunmasına bağlıdır ve arafat'a yetişmeyen, hacca yetişmemiş olur." in bundle["elmalili"]["excerpt"].lower()
    assert "sonra insanların dalga dalga ilerlediği yerden siz de ilerleyin. allah’tan bağışlanmanızı dileyin." in bundle["kuranYolu"]["summary"].lower() and "kuşkusuz allah çok bağışlayandır, çok merhametlidir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_207():
    bundle = get_full_ayah_tefsir_bundle(207)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 200 and bundle["verseKey"] == "2:200"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "araplar, âdetleri üzerine hac ibadetlerini bitirdikten sonra mina'da mescid ile dağ arasındaki yerde dururlar" in bundle["elmalili"]["excerpt"].lower() and "mutlulukların mertebeleri üçtür: ruha ait, bedene ait ve dışarıya ait." in bundle["elmalili"]["excerpt"].lower()
    assert "hacca mahsus ibadetlerinizi bitirdiğinizde de, atalarınızı andığınız gibi, hatta daha canlı bir şekilde allah’ı anın." in bundle["kuranYolu"]["summary"].lower() and "böyle bir kimsenin âhiretten hiç nasibi yoktur." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_208():
    bundle = get_full_ayah_tefsir_bundle(208)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 201 and bundle["verseKey"] == "2:201"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "başlangıçta sevince sebep olan hasenelerin bir çoğu, sonu ve neticesi itibariyle felakete de sebep olabilir." in bundle["elmalili"]["excerpt"].lower() and "ehl-i hakk'ın hâli lezzet, kâli lezzettir bütün. böyle bir hüsnün peşinden koş da mağmûm (kederli) olma hiç." in bundle["elmalili"]["excerpt"].lower()
    assert "bize bu dünyada da iyilik ver, öteki dünyada da iyilik ver; bizi cehennem azabından koru" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_209():
    bundle = get_full_ayah_tefsir_bundle(209)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 202 and bundle["verseKey"] == "2:202"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bunların ikisinin de istek ve dua şekillerine göre kazançlarından bir nasibi vardır." in bundle["elmalili"]["excerpt"].lower() and "allah da hesabı çabuk görendir, bütün bunların hesabını bir anda görebilir." in bundle["elmalili"]["excerpt"].lower() and "her kim ahiret kazancını isterse, onun kazancını artırırız." in bundle["elmalili"]["excerpt"].lower()
    assert "kazandıklarından bir payı olanlar bunlardır. allah, hesabı çok çabuk görür!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_210():
    bundle = get_full_ayah_tefsir_bundle(210)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 203 and bundle["verseKey"] == "2:203"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "203- ve özellikle sayılı günlerde allah'ı tekbirle zikredin. ki, bu günlere teşrik günleri denir." in bundle["elmalili"]["excerpt"].lower() and "bu iki günün birincisine yani \"karar günü\" denir ki bu günde mina'da bulunulur." in bundle["elmalili"]["excerpt"].lower()
    assert "belirlenmiş günlerde allah’ı zikredin." in bundle["kuranYolu"]["summary"].lower() and "bilin ki sizler o’nun huzurunda toplanacaksınız!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_211():
    bundle = get_full_ayah_tefsir_bundle(211)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 204 and bundle["verseKey"] == "2:204"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "kalbindekine allah'ı şahit de tutar" in bundle["elmalili"]["excerpt"].lower() and "halbuki, gerçekte onun düşmanlığı yamandır ve aslında murdar olan kimselerin düşmanlığı pek yaman, pek gaddar olur." in bundle["elmalili"]["excerpt"].lower()
    assert "dünya hayatı konusundaki sözleri senin hoşuna gider; o, hasımların en yamanı olduğu halde kalbinde olana allah’ı şahit de tutar." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_212():
    bundle = get_full_ayah_tefsir_bundle(212)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 205 and bundle["verseKey"] == "2:205"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "205- senden ayrılınca veya bir iş başına gelince, yeryüzünde bozgunculuk çıkarmak ve ekinleri, nesilleri mahvetmek için koşar, dolaşır." in bundle["elmalili"]["excerpt"].lower() and "allah da bozgunculuğu sevmez, fesada razı olmaz." in bundle["elmalili"]["excerpt"].lower()
    assert "hâkimiyeti ele aldığında ise ülkede bozgunculuk çıkarıp ürünleri ve nesilleri yok etmeye çalışır. allah bozgunculuğu sevmez." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_213():
    bundle = get_full_ayah_tefsir_bundle(213)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 206 and bundle["verseKey"] == "2:206"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ona da cehennem yetişir. bu cehennem de ne kötü yataktır." in bundle["elmalili"]["excerpt"].lower() and "cehm, sert ve çirkin olmak; cehman dibi görünmez derin kuyu demektir." in bundle["elmalili"]["excerpt"].lower()
    assert "ona, “allah’tan kork!” dense gururu kendisini günaha sürükler. ona cehennem yeter! orası ne kötü bir yataktır!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_214():
    bundle = get_full_ayah_tefsir_bundle(214)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 207 and bundle["verseKey"] == "2:207"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "o bilir ki mülk kendisinin değil allah'ındır. en üstün gaye mal değil, allah'ın rızasıdır." in bundle["elmalili"]["excerpt"].lower() and "alışverişin kârlı olsun ey suheyb!" in bundle["elmalili"]["excerpt"].lower()
    assert "kendisini allah’ın hoşnutluğunu kazanmaya adamıştır. allah, kullarına çok şefkatlidir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_215():
    bundle = get_full_ayah_tefsir_bundle(215)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 208 and bundle["verseKey"] == "2:208"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hepiniz böyle tam bir teslimiyet ve bütün varlığınızla barış ve selamete giriniz" in bundle["elmalili"]["excerpt"].lower() and "çünkü o şeytan size gizli de gelse her halde açık bir düşmandır." in bundle["elmalili"]["excerpt"].lower() and "herkes, güven ve karşılıklı sevgi, rahatlık ve tam bir huzur içinde vazifeleriyle meşgul olsun" in bundle["elmalili"]["excerpt"].lower()
    assert "ey iman edenler! hep birden barışa girin. sakın şeytanın peşinden gitmeyin; çünkü o, apaçık düşmanınızdır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_216():
    bundle = get_full_ayah_tefsir_bundle(216)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 209 and bundle["verseKey"] == "2:209"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "size beyyineler, aklınızı erdirecek açık deliller geldikten sonra da kusur eder, barışa ve selamete girmekten ayrılırsanız" in bundle["elmalili"]["excerpt"].lower() and "bununla beraber hikmet sahibidir, her hikmeti bilir, yaptığını hikmetle sağlam olarak yapar." in bundle["elmalili"]["excerpt"].lower()
    assert "size açık seçik kanıtlar geldikten sonra yine de yalpalarsanız bilin ki allah güç ve hikmet sahibidir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_217():
    bundle = get_full_ayah_tefsir_bundle(217)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 210 and bundle["verseKey"] == "2:210"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "beyaz buluttan gölgelikler, örtüler, tüller içinde allah'ın ve meleklerin onlara gelivermesine, ve işin bitirilivermesine bakarlar." in bundle["elmalili"]["excerpt"].lower() and "buluttan yağmur umulursa da, beyaz buluttan yağmur yağmayacağı için" in bundle["elmalili"]["excerpt"].lower()
    assert "onlar, ille de allah’ın ve meleklerin, bulutların gölgeleri arasından çıkıp gelmesini ve işin bitirilmesini mi bekliyorlar! bütün işler allah’a dönecektir!" in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_218():
    bundle = get_full_ayah_tefsir_bundle(218)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 211 and bundle["verseKey"] == "2:211"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "biz onlara ne kadar açık âyetler verdik." in bundle["elmalili"]["excerpt"].lower() and "allah'ın onlara cezası da her halde pek şiddetlidir." in bundle["elmalili"]["excerpt"].lower()
    assert "onlara nice apaçık âyet verdik! kim allah’ın nimetini kendisine geldikten sonra değiştirirse bilsin ki allah cezalandırmada çok şiddetlidir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_219():
    bundle = get_full_ayah_tefsir_bundle(219)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 212 and bundle["verseKey"] == "2:212"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "bu gibi bozgunculukları da dünya debdebesine tutkunluklarından dolayı kâfirler yapar; çünkü dünya hayatı, kâfirler için çok süslenmiş" in bundle["elmalili"]["excerpt"].lower() and "ve allah, gerek dünyada ve gerekse ahirette dilediğine hesapsız rızık veri" in bundle["elmalili"]["excerpt"].lower()
    assert "ama allah’tan korkanlar kıyamet gününde onlardan üstün olacaklardır. allah dilediğine hesapsız rızık verir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_220():
    bundle = get_full_ayah_tefsir_bundle(220)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 213 and bundle["verseKey"] == "2:213"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "ve bunlarla birlikte hakka dair kitap da indirdi ki, insanlar arasında görüş ayrılıklarına düştükleri konularda hakim olsun" in bundle["elmalili"]["excerpt"].lower() and "oysa nassın bulunduğu konularda ictihada izin yoktur." in bundle["elmalili"]["excerpt"].lower()
    assert "onlar aracılığı ile anlaşmazlığa düştükleri konularda insanlar arasında hüküm vermek için gerçeği içeren kitabı indirdi." in bundle["kuranYolu"]["summary"].lower() and "allah dilediğini doğru yola iletir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_221():
    bundle = get_full_ayah_tefsir_bundle(221)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 214 and bundle["verseKey"] == "2:214"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert 'sırf iman ile "dâr-ı selâm" (barış yurdu) olan cennete' in bundle["elmalili"]["excerpt"].lower() and "ancak iyi biliniz ki, allah'ın yardımı mutlaka yakındır." in bundle["elmalili"]["excerpt"].lower()
    assert "yoksa sizden öncekilerin çektikleriyle karşılaşmadan cennete girebileceğinizi mi sandınız?" in bundle["kuranYolu"]["summary"].lower() and "bilesiniz ki allah’ın yardımı yakındır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_222():
    bundle = get_full_ayah_tefsir_bundle(222)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 215 and bundle["verseKey"] == "2:215"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "uhud savaşında şehit olan çok yaşlı ve malı çok birisi olan amr b. camuh" in bundle["elmalili"]["excerpt"].lower() and "yakınlık derecesi daha yakından uzağa doğru" in bundle["elmalili"]["excerpt"].lower()
    assert "sana ne harcayacaklarını soruyorlar." in bundle["kuranYolu"]["summary"].lower() and "hayır olarak ne yaparsanız muhakkak ki allah onu bilir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_223():
    bundle = get_full_ayah_tefsir_bundle(223)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 216 and bundle["verseKey"] == "2:216"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "hoşlanıp hoşlanmamak sadece bir duygudur." in bundle["elmalili"]["excerpt"].lower() and "hakk'ın tevhidi ile tam bir barış ortamına gireceksiniz." in bundle["elmalili"]["excerpt"].lower()
    assert "hakkınızda hayırlı olduğu halde bir şeyden hoşlanmamış olabilirsiniz." in bundle["kuranYolu"]["summary"].lower() and "yalnız allah bilir, siz bilmezsiniz." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_224():
    bundle = get_full_ayah_tefsir_bundle(224)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 217 and bundle["verseKey"] == "2:217"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    assert "haram ayları, o haram aylarda savaş etmeyi soruyorlar." in bundle["elmalili"]["excerpt"].lower() and "ben size haram ayda savaşı emretmemiştim." in bundle["elmalili"]["excerpt"].lower()
    assert "sana haram ayı, onda savaşmayı soruyorlar. de ki: onda savaşmak büyük günahtır." in bundle["kuranYolu"]["summary"].lower() and "fitne de öldürmekten daha ağırdır." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_225():
    bundle = get_full_ayah_tefsir_bundle(225)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 218 and bundle["verseKey"] == "2:218"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "allah yolunda hicret edip, cihad edenlere gelince, işte onlar, allah'ın rahmetini umarlar." in ex and "219-" not in ex
    assert "hicret eden ve allah yolunda savaşanlar; şüphesiz işte bunlar allah’ın rahmetini umarlar." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_226():
    bundle = get_full_ayah_tefsir_bundle(226)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 219 and bundle["verseKey"] == "2:219"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "sana şarap içmeyi ve kumar oynamayı, şarabı ve kumarı soruyorlar." in ex and "ebu hanife hazretleri ile beraber sahabe ve tabiinden birçok alimler" in ex
    assert "zararları da faydalarından büyüktür." in bundle["kuranYolu"]["summary"].lower() and "allah sizin için âyetlerini işte böyle açıklıyor ki düşünesiniz." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_227():
    bundle = get_full_ayah_tefsir_bundle(227)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 220 and bundle["verseKey"] == "2:220"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "yetimlerin durumlarını düzeltmek onları ihmal edip bırakıvermekten daha hayırlıdır." in ex and "allah da işleri bozucu olanı ve düzeltici olanı bilir" in ex
    assert "sana yetimleri de soruyorlar. de ki: onların durumlarını iyileştirmek hayırlı bir iştir." in bundle["kuranYolu"]["summary"].lower() and "allah düzelten ile bozanı bilir." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_228():
    bundle = get_full_ayah_tefsir_bundle(228)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 221 and bundle["verseKey"] == "2:221"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "bunun için imansız kadınlarla evlenip de aile kurmaya kalkışmayınız." in ex and "tevhide inandıklarını ileri sürmelerine rağmen" in ex
    assert "onlar insanları ateşe çağırırlar, allah ise izni ile cennete ve bağışlanmaya çağırır, gerektikçe hatırlasınlar diye insanlara âyetlerini açıklar." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_229():
    bundle = get_full_ayah_tefsir_bundle(229)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 222 and bundle["verseKey"] == "2:222"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "222-mahîz:" in ex and "çok çok tövbe edenleri sever." in ex
    assert "allah çok tövbe edenleri sever ve içi dışı temiz olanları sever." in bundle["kuranYolu"]["summary"].lower()


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_230():
    bundle = get_full_ayah_tefsir_bundle(230)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 223 and bundle["verseKey"] == "2:223"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "salih ameller ile hazırlık görünüz." in ex and "siz mutlaka allah'a kavuşacak, o'nun huzuruna çıkacaksınız." in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "kadınlar sizin ekeneğinizdir" in ky and "kendiniz için de önceden hazırlık yapın." in ky and "müminleri müjdele." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_231():
    bundle = get_full_ayah_tefsir_bundle(231)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 224 and bundle["verseKey"] == "2:224"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "224- urda:" in ex and "dargınlıkları barıştırmanıza" in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "yeminlerinizden dolayı allah’ı, iyilik etmeye" in ky and "allah her şeyi işitir ve bilir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_232():
    bundle = get_full_ayah_tefsir_bundle(232)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 225 and bundle["verseKey"] == "2:225"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "yemin-i gamûs" in ex and "lağv yeminlerden, aslında günah olmadıkları için değil" in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "yeminlerinizin kasıtlı olmayanlarından dolayı allah sizi sorumlu kılmaz" in ky and "allah çok bağışlayıcıdır, aceleci değildir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_233():
    bundle = get_full_ayah_tefsir_bundle(233)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 226 and bundle["verseKey"] == "2:226"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "kadınlarından kaçınarak îlâ yapanlar" in ex and "dört ay bir süre vardır." in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "kadınlarından uzaklaşmaya yemin edenler için dört ay beklemek vardır." in ky and "allah çok bağışlayıcıdır, sonsuz rahmet sahibidir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_234():
    bundle = get_full_ayah_tefsir_bundle(234)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 227 and bundle["verseKey"] == "2:227"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "azimet-i talak" in ex and "bâin bir talak" in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "boşamaya karar vermiş olurlarsa" in ky and "şüphe yok ki allah her şeyi işitir ve bilir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_235():
    bundle = get_full_ayah_tefsir_bundle(235)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 228 and bundle["verseKey"] == "2:228"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "228şimdi yemin talâk sonucunu doğurunca" in ex and "hanefi imamları bunu hayız ile tefsir etmişlerdir" in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "boşanan kadınlar kendi başlarına" in ky and "allah izzet ve hikmet sahibidir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_236():
    bundle = get_full_ayah_tefsir_bundle(236)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 229 and bundle["verseKey"] == "2:229"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "talak (boşamak), iki kezdir." in ex and "allah'ın belirlediği sınırlardır." in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "boşama iki keredir." in ky and "ya iyilikle evlilik içinde tutmak veya güzellikle serbest bırakmak gerekir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_237():
    bundle = get_full_ayah_tefsir_bundle(237)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 230 and bundle["verseKey"] == "2:230"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "birinci ve ikinci boşama birer deneme dersidir." in ex and "ilim ehlinedir." in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "bilmek isteyenler için onları açıklamaktadır." in ky and "allah’ın kurallarına riayet edecekleri" in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_238():
    bundle = get_full_ayah_tefsir_bundle(238)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 231 and bundle["verseKey"] == "2:231"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "kendilerine zarar vermek kastıyla tutmaya kalkışmayınız." in ex and "nasihat ve irşad olarak üzerinize indirdiği kitap ve hikmeti" in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "onları zarar vererek haklarını çiğnemek için nikâh altında tutmayın." in ky and "bilin ki allah her şeyi bilmektedir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_239():
    bundle = get_full_ayah_tefsir_bundle(239)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 232 and bundle["verseKey"] == "2:232"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "karşılıklı rıza, hoşnutluk bulunduğu takdirde engel olmayın." in ex and "eski kocalarıyla kendilerini evlendirmelerine" in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "boşayan kocalarıyla yeniden evlenmelerine engel olmayın." in ky and "tam manasıyla bilen allah’tır, siz ise bilmezsiniz." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_240():
    bundle = get_full_ayah_tefsir_bundle(240)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 233 and bundle["verseKey"] == "2:233"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "tam iki sene emzirirler" in ex and "zarara, zararla karşılık vermek yoktur" in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "emzirmeyi tamamlamak isteyen için analar çocuklarını tam iki yıl emzirirler." in ky and "bilin ki allah yaptıklarınızın tamamını görmektedir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_241():
    bundle = get_full_ayah_tefsir_bundle(241)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 234 and bundle["verseKey"] == "2:234"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "kendi başlarına dört ay on gün beklerler" in ex and "biz allah'ın kullarıyız ve gerçekten yine ona döneceğiz." in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "ölenlerin geride bıraktıkları eşleri kendi başlarına (evlenmeksizin) dört ay on gün beklerler." in ky and "allah yaptığınız her şeyden haberdardır." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_242():
    bundle = get_full_ayah_tefsir_bundle(242)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 235 and bundle["verseKey"] == "2:235"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "kinayeli sözler söylemenizde" in ex and "farz olan iddet, sona erinceye kadar nikâh düğümünü pekiştirmeyiniz." in ex or "nikâh düğümünü pekiştirmeyiniz." in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "bu kadınlarla evlenme isteğinizi üstü kapalı bildirmenizde" in ky and "allah çok bağışlayıcıdır, halîmdir." in ky


@pytest.mark.skipif(not is_fihrist_available(), reason="Yerel kuran_master_fihrist_v2.db bulunamadı")
def test_elmalili_single_ayah_ordinal_243():
    bundle = get_full_ayah_tefsir_bundle(243)
    assert bundle is not None
    assert bundle["surahNo"] == 2 and bundle["ayahNo"] == 236 and bundle["verseKey"] == "2:236"
    assert bundle["elmalili"]["matchedExactHeading"] is True
    ex = bundle["elmalili"]["excerpt"].lower()
    assert "külahını satarak bile olsa o kadına bir mal" in ex and "iyilere gerçekten vacibdir." in ex
    ky = bundle["kuranYolu"]["summary"].lower()
    assert "zengin gücü yettiği kadar, eli darda olan da gücü yettiği kadar olmak üzere" in ky and "iyiler için bu bir borçtur." in ky


def test_k77_turso_and_tefsir_offline_cache_resilience(tmp_path, monkeypatch):
    import sqlite3
    from core.tefsir_fihrist_service import (
        KURAN_YOLU_EDITION_ID,
        _sanitize_fts5_query,
        search_kuran_yolu_tefsir,
    )
    import core.turso_client as tc

    # 1. TursoVoiceClient geçersiz URL reddi & Türkçe İ/I-duyarlı arama & bayat önbellek kurtarması
    with pytest.raises(ValueError):
        tc.TursoVoiceClient(cloud_base_url="file:///etc/passwd")

    monkeypatch.setattr(tc, "CREDS_FILE", str(tmp_path / "creds.json"))
    cli = tc.TursoVoiceClient(cloud_base_url="https://example.workers.dev")
    cli._voices_cache = [
        cli._normalize_voice({"ses_id": "0001", "id": "dervis", "display_name": "Derviş", "heart_rating": 2}),
        cli._normalize_voice({"ses_id": "0069", "id": "deneme_77", "display_name": "10kalp", "heart_rating": 3}),
    ]
    cli._voices_ts = 0.0  # TTL dolmuş önbellek

    monkeypatch.setenv("NEXUS_BLOCK_TTS_NETWORK", "1")
    assert cli.get_voice("DERVİŞ")["id"] == "dervis"
    assert cli.get_voice("10KALP")["ses_id"] == "0069"

    # Ağ kapalıyken TTL dolsa bile eldeki önbellekten listeyi güvenli döner; ağ isteği açmaz
    voices_stale = cli.list_voices()
    assert len(voices_stale) == 2

    # Önbellek boşken kilitli #0069 (10kalp · deneme_77) çevrimdışı profilinden çözülür
    cli._voices_cache = None
    fallback_0069 = cli.get_voice("0069")
    assert fallback_0069["ses_id"] == "0069" and fallback_0069["display_name"] == "10kalp"
    with pytest.raises(RuntimeError):
        cli.get_voice("olmayan_ses_999")

    # 2. Tefsir FTS5 combining-dot & FTS5 sözdizimi temizliği + sahte salt-okunur SQLite doğrulaması
    sanitized = _sanitize_fts5_query("Kur'ân: (İ\u0307man) NEAR sabır*")
    assert ":" not in sanitized and "(" not in sanitized and "NEAR" not in sanitized.split()
    assert "İman" in sanitized

    fake_db = tmp_path / "fihrist #sample.db"
    con = sqlite3.connect(str(fake_db))
    con.execute("CREATE TABLE tafsirs (id INTEGER PRIMARY KEY, edition_id TEXT, surah_id INTEGER, ayah_id INTEGER, verse_key TEXT, text TEXT)")
    con.execute("CREATE VIRTUAL TABLE fts_tafsirs USING fts5(edition_id, text)")
    con.execute(
        "INSERT INTO tafsirs VALUES (1, ?, 2, 153, '2:153', 'Ey iman edenler, sabır ve namazla Allah tan yardım isteyin.')",
        (KURAN_YOLU_EDITION_ID,),
    )
    con.execute(
        "INSERT INTO fts_tafsirs (rowid, edition_id, text) VALUES (1, ?, 'Ey iman edenler sabır ve namazla yardım isteyin')",
        (KURAN_YOLU_EDITION_ID,),
    )
    con.commit()
    con.close()

    hits = search_kuran_yolu_tefsir("sabır: (yardım*)", limit=3, db_path=str(fake_db))
    assert len(hits) == 1 and hits[0]["verseKey"] == "2:153"
    assert get_word_by_word_from_fihrist(0, 1, db_path=str(fake_db)) is None
    assert get_kuran_yolu_tefsir(115, 1, db_path=str(fake_db)) is None


































