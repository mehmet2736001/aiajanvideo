"""
Döngü #1 — Kur'ân 6.236 Âyet Matrisi & Kare-Hassas Prosedürel Ses Testleri
"""

from __future__ import annotations

import os
import wave

import numpy as np

from core.precision_sfx_synth import (
    SAMPLE_RATE,
    mix_narrated_hybrid_soundtrack,
    synthesize_data_art_soundtrack,
)
from core.quran_matrix_miner import (
    MATRIX_COLS,
    SURAH_AYAH_COUNTS,
    TOTAL_QURAN_VERSES,
    build_quran_harmony_blueprint,
    mushaf_index_to_rtl_grid,
    sync_blueprint_to_narration,
    verse_to_mushaf_index,
)


def test_surah_counts_and_mushaf_rtl_mapping():
    assert len(SURAH_AYAH_COUNTS) == 114
    assert TOTAL_QURAN_VERSES == 6236
    # Fâtiha 1:1 -> index 0 -> sağ üst köşe (col=78, row=0)
    assert verse_to_mushaf_index(1, 1) == 0
    assert mushaf_index_to_rtl_grid(0) == (MATRIX_COLS - 1, 0)
    # Bakara 2:1 -> index 7
    assert verse_to_mushaf_index(2, 1) == 7
    # Nâs 114:6 -> son âyet index 6235
    assert verse_to_mushaf_index(114, 6) == 6235


def test_offline_harmony_blueprint_exact_counts():
    bp = build_quran_harmony_blueprint(slug="test-matris", use_live_turso=False)
    assert bp["totalVerses"] == 6236
    assert bp["themeId"] == "safir_kehribar"
    assert bp["audioMode"] == "acoustic_pure"
    tl = bp["timeline"]
    assert len(tl["pairs"]) == 3

    expected = [(115, 115), (332, 332), (25, 25)]
    for pair, (exp_l, exp_r) in zip(tl["pairs"], expected):
        assert pair["left"]["count"] == exp_l
        assert pair["right"]["count"] == exp_r
        assert len(pair["left"]["verseIndices"]) == exp_l
        assert len(pair["right"]["verseIndices"]) == exp_r
        assert all(0 <= idx < 6236 for idx in pair["left"]["verseIndices"])
        assert all(0 <= idx < 6236 for idx in pair["right"]["verseIndices"])

    # Şehr = 12 (tekil ay)
    assert tl["orbital"]["count"] == 12
    assert len(tl["orbital"]["verseIndices"]) == 12
    # 3 anıtsal âyet delili eksiksiz
    assert tl["pairs"][2]["proofAyah"]["surahNo"] == 3
    assert tl["pairs"][2]["proofAyah"]["ayahNo"] == 59
    assert tl["orbital"]["proofAyah"]["surahNo"] == 9
    assert tl["orbital"]["proofAyah"]["ayahNo"] == 36
    assert tl["climax"]["proofAyah"]["surahNo"] == 4
    assert tl["climax"]["proofAyah"]["ayahNo"] == 82


def test_precision_sfx_synthesizer_produces_clean_stereo_master(tmp_path):
    bp = build_quran_harmony_blueprint(slug="test-sfx", use_live_turso=False)
    # Hızlı birim testi için kısa 8 saniyelik bir zaman çizelgesi
    bp["timeline"]["totalDurationSec"] = 8.0
    bp["timeline"]["pairs"] = bp["timeline"]["pairs"][:1]
    bp["timeline"]["pairs"][0]["startSec"] = 2.0
    bp["timeline"]["pairs"][0]["scanStartSec"] = 2.2
    bp["timeline"]["pairs"][0]["scanEndSec"] = 4.5
    bp["timeline"]["pairs"][0]["impactSec"] = 4.7
    bp["timeline"]["pairs"][0]["endSec"] = 7.5
    bp["timeline"]["orbital"] = {}
    bp["timeline"]["climax"] = {}
    bp["timeline"]["outro"] = {"lockSec": 6.5}

    out_wav = os.path.join(str(tmp_path), "precision_test.wav")
    rep = synthesize_data_art_soundtrack(bp, out_wav, target_lufs=-14.2, seed=42)

    assert rep["non_melodic_compliant"] is True
    assert os.path.isfile(out_wav)
    with wave.open(out_wav, "rb") as wf:
        assert wf.getnchannels() == 2
        assert wf.getframerate() == SAMPLE_RATE
        n_frames = wf.getnframes()
        dur = n_frames / wf.getframerate()
        assert 7.8 <= dur <= 8.2
        pcm = np.frombuffer(wf.readframes(n_frames), dtype=np.int16).astype(np.float32) / 32768.0
        peak = float(np.max(np.abs(pcm)))
        rms = float(np.sqrt(np.mean(pcm**2)))
        assert peak <= 0.995, f"Ses kırpılıyor (clipping): peak={peak}"
        assert rms > 0.01, f"Ses çok sessiz: rms={rms}"


def test_sync_blueprint_and_narrated_hybrid_mix(tmp_path):
    bp = build_quran_harmony_blueprint(slug="test-hibrit", use_live_turso=False)
    assert bp["timeline"]["outro"]["brandLogo"] == "assets/branding/rehberim_kuran_logo.png"
    assert bp["timeline"]["outro"]["brandTitle"] == "REHBERİM KUR'AN"

    fake_timings = [
        {"line_idx": i, "start": i * 3.0, "end": (i + 1) * 3.0 - 0.1}
        for i in range(9)
    ]
    synced = sync_blueprint_to_narration(
        bp,
        fake_timings,
        lead_in_sec=0.35,
        outro_duration_sec=4.0,
        audio_file="ses_hibrit.wav",
    )
    assert synced["audioMode"] == "narrated_hybrid"
    assert synced["audioFile"] == "ses_hibrit.wav"
    tl = synced["timeline"]
    assert tl["pairs"][0]["impactSec"] > tl["pairs"][0]["scanStartSec"]
    assert tl["outro"]["endSec"] == tl["totalDurationSec"]
    assert tl["outro"]["lockSec"] > tl["climax"]["dissolveStartSec"]

    # Kısa sentetik ses dosyasıyla hibrit miks testi
    voice_wav = os.path.join(str(tmp_path), "voice_test.wav")
    t = np.linspace(0.0, 2.0, 48000 * 2, endpoint=False)
    tone = (np.sin(2.0 * np.pi * 165.0 * t) * 0.25 * 32767.0).astype(np.int16)
    with wave.open(voice_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(tone.tobytes())

    synced["timeline"]["totalDurationSec"] = 5.0
    synced["timeline"]["pairs"] = []
    synced["timeline"]["orbital"] = {}
    synced["timeline"]["climax"] = {}
    synced["timeline"]["outro"] = {"lockSec": 3.5}
    out_wav = os.path.join(str(tmp_path), "hybrid_out.wav")
    rep = mix_narrated_hybrid_soundtrack(synced, voice_wav, out_wav, lead_in_sec=0.35)
    assert rep["audio_mode"] == "narrated_hybrid"
    assert rep["non_melodic_compliant"] is True
    assert os.path.isfile(out_wav)


def test_baqarah_ring_mirror_blueprint_and_hybrid_audio(tmp_path):
    from core.precision_sfx_synth import mix_ring_narrated_hybrid_soundtrack
    from core.surah_ring_miner import (
        BAQARAH_RING_SECTIONS,
        build_baqarah_ring_blueprint,
        sync_ring_blueprint_to_narration,
    )

    assert len(BAQARAH_RING_SECTIONS) == 9
    assert sum(s["verseCount"] for s in BAQARAH_RING_SECTIONS) == 286

    bp = build_baqarah_ring_blueprint(slug="test-bakara-ayna", use_live_turso=False)
    assert bp["totalVerses"] == 286
    assert bp["timeline"]["outro"]["brandLogo"] == "assets/branding/rehberim_kuran_logo.png"
    assert bp["timeline"]["outro"]["brandTitle"] == "REHBERİM KUR'AN"
    assert len(bp["timeline"]["comparisons"]) == 4

    fake_timings = [{"line_idx": i, "start": i * 4.0, "end": (i + 1) * 4.0 - 0.2} for i in range(10)]
    synced = sync_ring_blueprint_to_narration(
        bp, fake_timings, lead_in_sec=0.35, outro_duration_sec=4.0, audio_file="ses_hibrit.wav"
    )
    assert synced["audioMode"] == "narrated_hybrid"
    assert synced["timeline"]["outro"]["endSec"] == synced["timeline"]["totalDurationSec"]

    voice_wav = os.path.join(str(tmp_path), "ring_voice.wav")
    t = np.linspace(0.0, 2.0, 48000 * 2, endpoint=False)
    tone = (np.sin(2.0 * np.pi * 155.0 * t) * 0.25 * 32767.0).astype(np.int16)
    with wave.open(voice_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(tone.tobytes())

    synced["timeline"]["totalDurationSec"] = 5.0
    synced["timeline"]["comparisons"] = []
    synced["timeline"]["centerAxis"] = {}
    synced["timeline"]["revelationSpan"] = {}
    synced["timeline"]["climax"] = {}
    synced["timeline"]["outro"] = {"startSec": 3.0, "lockSec": 3.6}
    out_wav = os.path.join(str(tmp_path), "ring_hybrid.wav")
    rep = mix_ring_narrated_hybrid_soundtrack(synced, voice_wav, out_wav, lead_in_sec=0.35)
    assert rep["non_melodic_compliant"] is True
    assert os.path.isfile(out_wav)


def test_quran_miracle_db_surah_spans_and_integrity_guard():
    import pytest

    from core.quran_miracle_db import (
        CANONICAL_SURAH_NAMES_TR,
        fetch_verified_miracle_word,
        get_all_surah_spans,
        has_local_corpus,
        query_letter_frequencies,
        verify_miracle_claim,
    )
    from core.voice_pipeline import _normalize_tr_audit_token, audit_tts_completeness_whisper

    assert callable(audit_tts_completeness_whisper)
    assert _normalize_tr_audit_token("Kur'ân'daki") == "kurandaki"
    assert _normalize_tr_audit_token("Âhiret,") == "ahiret"

    spans = get_all_surah_spans()
    assert len(spans) == 114
    assert len(CANONICAL_SURAH_NAMES_TR) == 114
    assert spans[0] == {
        "surahId": 1,
        "surahName": "Fâtiha",
        "ayahCount": 7,
        "startIndex": 0,
        "endIndex": 6,
    }
    assert spans[1] == {
        "surahId": 2,
        "surahName": "Bakara",
        "ayahCount": 286,
        "startIndex": 7,
        "endIndex": 292,
    }
    assert spans[113]["startIndex"] == 6230
    assert spans[113]["endIndex"] == 6235

    # İlmi Doğrulama Kalkanı (Scientific Integrity Guard) yanlış sayımı durdurmalı!
    dummy_occs = [{"surahId": 1, "surahName": "Fâtiha", "ayahId": i} for i in range(1, 8)]
    ok_cert = verify_miracle_claim("fatiha_7", dummy_occs, expected_count=7, strict=True)
    assert ok_cert["verified"] is True
    with pytest.raises(ValueError):
        verify_miracle_claim("wrong_count", dummy_occs, expected_count=8, strict=True)

    # Yerel külliyat aynası varsa tüm 7 klasik mucizeyi ve harf sayısını %100 doğrula
    if has_local_corpus():
        for key, exp in (
            ("dunya", 115),
            ("akhira", 115),
            ("qul", 332),
            ("qalu", 332),
            ("isa", 25),
            ("adam", 25),
            ("shahr_singular", 12),
        ):
            occs, cert, src = fetch_verified_miracle_word(key, allow_remote_turso=False, strict=True)
            assert src == "local_sqlite_master"
            assert cert["verified"] is True
            assert len(occs) == exp
            assert occs[0]["seq"] == 1
            assert occs[-1]["seq"] == exp
        letters = query_letter_frequencies()
        assert letters["totalLetters"] >= 330000


def test_sequential_compass_blueprint_windows_and_calibration():
    bp = build_quran_harmony_blueprint(slug="test-pusula-v5", use_live_turso=False)
    assert bp["compassDirection"] == "rtl"
    assert bp["enableCalibrationZoom"] is True

    cal = bp["timeline"]["calibration"]
    assert (
        cal["fatihaClickStartSec"]
        < cal["fatihaClickEndSec"]
        < cal["fatihaBoxLockSec"]
        < cal["bakaraDot8Sec"]
        < cal["bakaraPolygonSec"]
        < cal["allSurahsSweepStartSec"]
    )

    for pair in bp["timeline"]["pairs"]:
        assert pair["leftScanStartSec"] < pair["leftScanEndSec"]
        assert pair["leftScanEndSec"] <= pair["rightScanStartSec"]
        assert pair["rightScanStartSec"] < pair["rightScanEndSec"]
        assert pair["rightScanEndSec"] < pair["impactSec"]
        assert len(pair["left"]["occurrences"]) == pair["left"]["count"]
        assert len(pair["right"]["occurrences"]) == pair["right"]["count"]
        # İlk geçişlerde sûre ve âyet kimliği eksiksiz bulunmalı
        first_l = pair["left"]["occurrences"][0]
        assert 1 <= first_l["surahId"] <= 114
        assert first_l["surahName"]
        assert first_l["ayahId"] >= 1

    assert len(bp["timeline"]["orbital"]["occurrences"]) == 12
