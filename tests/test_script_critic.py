"""
Çoklu Üslup Anlatım Motoru, Akıllı Yönlendirici, 100 Puanlık Edebî Denetçi,
Canlı Tefsir/Kök Madencisi ve Türkçe Sıra Sayısı Âyet Kilidi Testleri.
"""

from __future__ import annotations

import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient


def test_multi_style_library_auto_router_and_golden_corpus(tmp_path, monkeypatch):
    import core.narration_styles_library as nsl

    assert len(nsl.NARRATION_STYLES) == 7
    ids = {s["id"] for s in nsl.NARRATION_STYLES}
    assert {"hasbihal_gurup", "tefekkur_hikmet", "munacat_seher", "kissadan_hisse", "ayet_tezhip", "kalp_aynasi", "gece_fisiltisi"}.issubset(ids)

    # Akıllı yönlendirici konuya göre doğru üslubu seçmeli
    assert nsl.select_best_narration_style("İnşirâh 5 zorluk darlık sabır", "auto")["style_id"] == "kalp_aynasi"
    assert nsl.select_best_narration_style("Bakara 186 yalnızlık gece yakınlık", "auto")["style_id"] == "gece_fisiltisi"
    assert nsl.select_best_narration_style("Duhâ 3 geciken dua hüzün seher", "auto")["style_id"] == "munacat_seher"
    assert nsl.select_best_narration_style("Zümer 53 tövbe günah utanç rahmet", "auto")["style_id"] == "kissadan_hisse"
    assert nsl.select_best_narration_style("Zâriyât 47 evren galaksi gökyüzü kibir", "auto")["style_id"] == "tefekkur_hikmet"

    # Açık kullanıcı tercihi her zaman korunmalı
    explicit = nsl.select_best_narration_style("Zâriyât 47 evren", explicit_style="munacat_seher")
    assert explicit["style_id"] == "munacat_seher" and explicit["mode"] == "explicit"

    # Altın referans koleksiyonu yüklü olmalı ve 5 kanıtlanmış 30 sn videoyu içermeli
    golden = nsl.load_golden_script_examples(limit=20)
    assert len(golden) >= 5
    prompt_txt = nsl.build_director_style_prompt(nsl.get_narration_style("kalp_aynasi"), topic_text="darlık sabır")
    assert "ALTIN REFERANS RİTİM MODELİ" in prompt_txt
    assert "40-48 kelime" in prompt_txt

    # Yeni altın örnek kaydı izole tmp dosyada çalışmalı
    tmp_golden = tmp_path / "ustalik_ornekleri.json"
    tmp_golden.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(nsl, "GOLDEN_EXAMPLES_FILE", str(tmp_golden))
    saved = nsl.add_golden_script_example(
        "Test Örneği",
        ["Satır bir...", "Satır iki.", "Kısa mühür?"],
        style_id="kalp_aynasi",
        tags=["test"],
    )
    assert saved["style_id"] == "kalp_aynasi"
    assert len(nsl.load_golden_script_examples(limit=10)) == 1


def test_script_critic_scores_golden_high_and_catches_preachy_cliches():
    from core.narration_styles_library import get_narration_style, load_golden_script_examples
    from core.script_critic import evaluate_script_impact

    # 1) Kanıtlanmış 5 altın 30 sn senaryomuzun tamamı >= 90 (USTA ANLATICI) almalı
    golden = [g for g in load_golden_script_examples(limit=10) if g["id"] != "golden_asr_30s"]
    assert len(golden) >= 5
    for g in golden:
        rep = evaluate_script_impact(
            g["lines"],
            topic=g["title"],
            target_duration_sec=30,
            style=get_narration_style(g["style_id"]),
        )
        assert rep["score"] >= 90, f"{g['id']} düşük puan aldı: {rep}"
        assert rep["grade"] == "USTA ANLATICI"
        assert rep["passed"] is True

    # 2) Vaazcı, soyut, klişe ve tekdüze senaryo düşük puan (<70) ve somut öneriler almalı
    weak_lines = [
        "Merhaba değerli izleyiciler bugün sizlere sabır hakkında konuşacağız.",
        "Medine ufuklarında güneş batarken İhlâs sûresi çınlar ve hakikati beyan eder.",
        "Gelin hep birlikte unutmayalım ki istikamet gaflet sermaye tefekkür önemlidir.",
        "Efendimiz buyurdu ki dikkat etmeliyiz ve mutlaka güzel şeyler yapmalıyız.",
        "Özetlemek gerekirse sonuç olarak şunu söyleyebiliriz ki sabır güzeldir.",
    ]
    weak_rep = evaluate_script_impact(
        weak_lines,
        topic="İhlâs Sûresi ve sabır",
        target_duration_sec=30,
        style=get_narration_style("kalp_aynasi"),
    )
    assert weak_rep["score"] < 65
    assert weak_rep["grade"] == "REVİZYON GEREKLİ"
    assert weak_rep["passed"] is False
    assert len(weak_rep["issues"]) >= 4
    assert len(weak_rep["suggestions"]) >= 2


def test_turkish_ordinal_verse_detection_and_tefsir_pearls():
    from core.orchestrator import detect_quote_and_source
    from core.tefsir_fihrist_service import extract_storytelling_pearls, extract_storytelling_pearls_for_topic

    q1 = detect_quote_and_source("İnşirâh Sûresi'nin beşinci âyetinde Rabbimiz kolaylığı müjdeler.")
    assert q1["isQuote"] is True and q1["quoteType"] == "verse"
    assert "İNŞİRÂH SÛRESİ · 5" == q1["quoteSource"]

    q2 = detect_quote_and_source("Asr Sûresi üçüncü âyet kurtuluşu gösterir.")
    assert q2["isQuote"] is True and q2["quoteSource"] == "ASR SÛRESİ · 3"

    q3 = detect_quote_and_source("Bakara 186 araya kimseyi koymayan yakınlığı anlatır.")
    assert q3["isQuote"] is True and q3["quoteSource"] == "BAKARA SÛRESİ · 186"

    pearls = extract_storytelling_pearls(94, 5)
    assert pearls["ok"] is True
    assert pearls["surahNo"] == 94 and pearls["ayahNo"] == 5
    assert "promptBlock" in pearls and len(pearls["promptBlock"]) > 30

    topic_pearls = extract_storytelling_pearls_for_topic("Bana İnşirâh Sûresi'nin beşinci âyetinden 30 sn video yap")
    assert topic_pearls is not None and topic_pearls["surahNo"] == 94 and topic_pearls["ayahNo"] == 5


def test_multiblock_echo_pause_after_question_and_short_hammer(tmp_path):
    import core.voice_pipeline as vp

    sr = 24000
    t = np.linspace(0.0, 0.6, int(sr * 0.6), endpoint=False, dtype=np.float32)
    tone = (0.18 * np.sin(2 * np.pi * 115.0 * t)).astype(np.float32)
    pcm = np.round(tone * 32767.0).astype("<i2")

    w0 = tmp_path / "b0.wav"
    w1 = tmp_path / "b1.wav"
    for p in (w0, w1):
        with wave.open(str(p), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())

    entries = [
        {
            "line_idx": 0,
            "phrase_idx": 0,
            "text": "Sessizlik... terk edilmek değildir.",
            "line_entries": [{"line_idx": 0, "text": "Sessizlik... terk edilmek değildir."}],
            "is_sacred_line": False,
            "wav_path": str(w0),
        },
        {
            "line_idx": 1,
            "phrase_idx": 0,
            "text": "Bazen bekleyiş kalbi rahmete hazırlar.",
            "line_entries": [{"line_idx": 1, "text": "Bazen bekleyiş kalbi rahmete hazırlar."}],
            "is_sacred_line": False,
            "wav_path": str(w1),
        },
    ]
    out_wav = tmp_path / "stitched.wav"
    st = vp._stitch_wav_phrases(entries, out_wav, sr=sr, harmonize_acoustics=False)
    assert st["phrase_timings"][0]["pause_after_sec"] == pytest.approx(vp.COHERENT_BLOCK_ECHO_PAUSE_SEC, abs=0.01)


def test_web_api_auto_style_and_script_evaluate_endpoint(tmp_path, monkeypatch):
    import core.director_brain as db
    import core.narration_styles_library as nsl
    from web.server import app

    monkeypatch.setattr(db, "SETTINGS_FILE", str(tmp_path / "settings.json"))
    monkeypatch.setattr(nsl, "CUSTOM_NARRATION_STYLES_FILE", str(tmp_path / "custom_styles.json"))
    client = TestClient(app)

    r_auto = client.post("/api/narration_styles/select", json={"style_id": "auto"})
    assert r_auto.status_code == 200
    assert r_auto.json()["active_style_id"] == "auto"

    r_cat = client.get("/api/narration_styles")
    assert r_cat.status_code == 200
    cat = r_cat.json()
    assert cat["auto_supported"] is True
    assert cat["active_style_id"] == "auto"
    assert cat["builtin_count"] == 7

    r_eval = client.post(
        "/api/script/evaluate",
        json={
            "topic": "Duhâ 3 geciken dualar",
            "target_duration_sec": 30,
            "style_id": "auto",
            "lines": [
                "Duaların geciktiğinde... 'Unutuldum mu?' diye sordun mu hiç?",
                "Karanlık uzayınca, insan şafağı unutur.",
                "Duhâ Sûresi 3. âyet kalbe iner: Rabbin seni bırakmadı ve sana darılmadı.",
                "Sessizlik... terk edilmek değildir.",
                "Bazen bekleyiş, kalbini kaldırabileceği rahmete hazırlar.",
                "Yâ Rabbî... yorgun kalplerimize o şafağın sükûnetini indir.",
            ],
        },
    )
    assert r_eval.status_code == 200
    body = r_eval.json()
    assert body["style_routing"]["style_id"] == "munacat_seher"
    assert body["evaluation"]["score"] >= 90
    assert body["evaluation"]["grade"] == "USTA ANLATICI"
