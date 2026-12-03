from core.voice_pipeline import align_script_to_whisper, clean_for_speech, default_pauses, pick_voice
from core.orchestrator import build_scene_specs, detect_quote_and_source


def ww(items):
    return [{"w": w, "s": s, "e": e} for w, s, e in items]


def test_exact_words_keep_whisper_times_and_pause():
    script = ["Merhaba", "dünya", "nasılsın"]
    whisper = ww([("Merhaba", 0.0, 0.5), ("dünya", 1.5, 2.0), ("nasılsın", 2.0, 2.8)])
    out = align_script_to_whisper(script, whisper, 3.0, 10.0, 2)
    assert [w["w"] for w in out] == script
    assert all(w["c"] == 2 for w in out)
    assert out[0]["s"] == 10.0
    assert out[1]["s"] >= 11.4  # 1.5 sn'lik gerçek duraklama korunur (eşit bölme olsaydı ~10.9 olurdu)
    assert out[-1]["e"] <= 12.81


def test_times_are_monotonic_and_positive_when_counts_differ():
    script = "Beni Hûd sûresi kocattı diye buyurdu".split()
    whisper = ww([("Beni", 0.1, 0.4), ("Hud", 0.5, 0.9), ("suresi", 1.0, 1.6), ("kocatti", 1.7, 2.4)])
    out = align_script_to_whisper(script, whisper, 3.0, 0.0, 0)
    assert len(out) == len(script)
    prev_start = -1
    for w in out:
        assert w["e"] > w["s"] >= prev_start
        prev_start = w["s"]
    assert out[0]["s"] >= 0.1 - 1e-6 and out[-1]["e"] <= 2.4 + 1e-6


def test_fallback_without_whisper_words_spans_line():
    out = align_script_to_whisper(["a", "bb", "ccc"], [], 6.0, 0.0, 0)
    assert out[0]["s"] == 0.0
    assert abs(out[-1]["e"] - 6.0) < 0.01


def test_empty_script():
    assert align_script_to_whisper([], [], 1.0, 0.0, 0) == []


def test_pick_voice_and_pauses():
    assert pick_voice({"gender": "female"}, default="Aoede") == "Aoede"
    assert pick_voice({"gender": "male"}, default="Charon") == "Charon"
    assert pick_voice(None, default="Charon") == "Charon"
    p = default_pauses(6)
    assert p[3] == 0.75 and p[-1] == 1.20 and p[0] == 0.45
    assert default_pauses(0) == []


def test_clean_for_speech_preserves_circumflex_and_expands_honorifics():
    raw = "Efendimiz (s.a.v.) buyurdu ki: 'Dünyanın âhirete göre ömrü azdır.' (Tirmizî) [fısıltı]"
    cleaned = clean_for_speech(raw)
    assert "sallallâhu aleyhi ve sellem" in cleaned
    assert "Tirmizî" in cleaned
    assert "âhirete" in cleaned
    assert "fısıltı" not in cleaned


def test_scene_specs_unique_and_typewriter_quote_detection():
    lines = [
        "Medine sokaklarında güneş batarken...",
        "Efendimiz buyurdu ki: 'Dünyanın ahirete göre ömrü azıcık vakit gibidir.' (Tirmizî)",
        "Öyleyse emrolunduğun gibi dosdoğru ol. (Hûd Sûresi, 112. Âyet)",
        "Gece karanlığı çökerken kandiller yanar.",
    ]
    specs = build_scene_specs(lines, "medine-test")
    assert len(specs) == 4
    # All scenes have distinct environments and palettes
    envs = [s["env"] for s in specs]
    assert len(set(envs)) == 4
    # Scene 1 and 2 have quote/verse typewriter detection
    assert specs[0]["isQuote"] is False
    assert specs[1]["isQuote"] is True
    assert "TİRMİZÎ" in specs[1]["quoteSource"]
    assert specs[2]["isQuote"] is True
    assert "HÛD" in specs[2]["quoteSource"] or "KUR'ÂN" in specs[2]["quoteSource"]


def test_never_reuses_backgrounds_or_visuals_and_fixes_vesveseci_surah_bug():
    # 1. Substring 'cin' inside 'vesvesecinin' must never trigger 'CİN SÛRESİ'
    q_info = detect_quote_and_source(
        "İnsanların kalplerine fısıldayan o sinsi vesvesecinin şerrinden.",
        project_title="Nas Suresi: Vesveseden Huzura",
    )
    assert q_info["isQuote"] is True
    assert "CİN" not in q_info["quoteSource"]
    assert "NÂS" in q_info["quoteSource"]

    # 2. Two consecutive builds with identical lines must never reuse seeds, palettes, or backgrounds
    lines = [
        "Gecenin karanlığında kalbine düşen o sessiz ağırlığı bilir misin?",
        "Kul eûzü birabbin nâs. De ki: Sığınırım insanların Rabbine.",
        "Melikin nâs, İlâhin nâs. İnsanların Melikine, insanların İlahına.",
    ]
    specs_run1 = build_scene_specs(lines, "test-anti-reuse-1", title="Nas Suresi")
    specs_run2 = build_scene_specs(lines, "test-anti-reuse-2", title="Nas Suresi")

    seeds_1 = {s["seed"] for s in specs_run1}
    seeds_2 = {s["seed"] for s in specs_run2}
    assert seeds_1.isdisjoint(seeds_2)

    palettes_1 = {tuple(s["palette"]) for s in specs_run1}
    palettes_2 = {tuple(s["palette"]) for s in specs_run2}
    assert palettes_1.isdisjoint(palettes_2)

    bg_sigs_1 = {(s["skyMode"], s["worldMode"]) for s in specs_run1}
    bg_sigs_2 = {(s["skyMode"], s["worldMode"]) for s in specs_run2}
    assert bg_sigs_1.isdisjoint(bg_sigs_2)


def test_scene_skills_library_12_categories_and_120_plus_templates():
    from core.scene_skills_library import get_skills_catalog_summary
    from core.text_skills_library import text_catalog
    from core.visual_skills_library import visual_catalog

    catalog = get_skills_catalog_summary()
    t_cat = text_catalog()
    v_cat = visual_catalog()

    assert catalog["total_categories"] >= 15
    assert catalog["total_skills"] >= 4000
    assert catalog["total_base_engines"] >= 370
    assert catalog["total_all_engines"] >= 420
    assert v_cat["total_backgrounds"] >= 110
    assert v_cat["total_animations"] >= 150
    assert v_cat["total_transitions"] >= 36
    assert v_cat["total_particle_modes"] >= 28
    assert v_cat["total_camera_modes"] >= 24
    assert t_cat["total_text_skills"] >= 75

    # Kural 1, 2, 3 ve CapCut sınırı testi: 60 saniyelik videoda tam 15 sahne,
    # 15 farklı arkaplan, 15 farklı görsel animasyon, 15 farklı metin animasyonu ve en fazla 2 CapCut!
    lines_60s = [
        "Gecenin sessizliğinde kalbine düşen o soruyu hiç düşündün mü?",
        "De ki: Sığınırım insanların Rabbine, insanların Melikine. (Nâs Sûresi, 1-2)",
        "Efendimiz buyurdu ki: 'Kalpler Allah'ın kudret elindedir.' (Müslim)",
        "Ömür kum saatinden akan altın taneler gibi hızla tükenir.",
        "İki yol vardır: biri karanlık vesvese, diğeri aydınlık huzur.",
        "Rabbim kalplerimize inşirah ve sükûnet nasip eylesin.",
    ]
    specs_60s = build_scene_specs(lines_60s, "skills-60s-test", title="Nâs Sûresi Tefekkürü", duration=60.0)
    assert len(specs_60s) == 15
    assert len({s["backgroundId"] for s in specs_60s}) == 15
    assert len({s["animationId"] for s in specs_60s}) == 15
    assert len({s["textSkillId"] for s in specs_60s}) == 15
    capcut_count = sum(1 for s in specs_60s if s["textCategory"] == "KINETIK")
    assert capcut_count <= 2


def test_director_respects_user_requested_duration_20_seconds():
    import json
    import re
    from core.director_brain import (
        enforce_nexus_video_constraints,
        extract_requested_duration_and_scenes,
    )

    req_sec, req_scenes = extract_requested_duration_and_scenes("Bana 20 saniyelik Nas suresi videosu yap")
    assert req_sec == 20
    assert req_scenes == 5

    # LLM yanlışlıkla 15 satır üretse bile post-processor tam 5 satıra (20 sn) indirir
    fake_llm_reply = (
        "Sayın Yönetmenim, işte kurgumuz:\n"
        "```nexus-video\n"
        + json.dumps(
            {
                "title": "Nas Suresi",
                "slug": "nas-20sn",
                "voice": "0001",
                "lines": [f"Sahne {i} metni" for i in range(1, 16)],
            },
            ensure_ascii=False,
        )
        + "\n```"
    )
    enforced = enforce_nexus_video_constraints(fake_llm_reply, req_sec, req_scenes)
    m = re.search(r"```nexus-video\s*([\s\S]*?)\s*```", enforced)
    assert m is not None
    pkg = json.loads(m.group(1))
    assert len(pkg["lines"]) == 5
    assert pkg["target_duration_sec"] == 20


def test_smart_editor_agent_for_videos_longer_than_one_minute():
    # 76 saniyelik (1 dakikadan uzun) bir video: sadece 10 uzun cümle verilse bile
    # Uzman Kurgu Ajanı her 4-5 saniyede bir en mantıklı nefes/noktalama durağından sahne değiştirir!
    lines_76s = [
        "Gecenin ıssızlığında kalbine düşen o ağırlığı hiç düşündün mü, yoksa geçip gittin mi?",
        "Kul eûzü birabbin nâs, de ki sığınırım insanların Rabbine ve yalnız O'na güvenirim.",
        "Melikin nâs, insanların yegâne hükümdarına, mülkün gerçek sahibine boyun eğerim.",
        "İlâhin nâs, insanların gerçek İlahına, kalplerin yegâne sığınağına yönelirim.",
        "Min şerril vesvâsil hannâs, geri çekilip pusuya yatan o sinsi vesvesecinin şerrinden.",
        "Ellezî yüvesvisü fî sudûrin nâs, insanların göğüslerine durmadan kuruntu fısıldayan.",
        "Minel cinneti ven nâs, gerek cinlerden olsun gerek insanlardan olsun her şerden.",
        "Kalp ancak Allah'ı anmakla huzur bulur, çünkü zikir ruhun en sağlam kalkanıdır.",
        "Ömür kum saatinden akan taneler gibi erirken, hakikat kapısı hâlâ açıktır.",
        "Rabbim gönüllerimize inşirah, adımlarımıza istikamet ve ebedî selâmet nasip eylesin.",
    ]
    # Her cümle ~7.6 saniye sürecek şekilde kelime zaman damgaları oluştur (toplam 76 sn)
    words = []
    t = 0.0
    for c_idx, line in enumerate(lines_76s):
        toks = line.split()
        w_dur = 7.2 / len(toks)
        for k, tok in enumerate(toks):
            gap = 0.25 if tok.endswith(",") else 0.04
            words.append({"w": tok, "s": round(t, 3), "e": round(t + w_dur - gap, 3), "c": c_idx})
            t += w_dur
        t += 0.4  # cümle sonu nefes boşluğu

    specs_long = build_scene_specs(lines_76s, "smart-editor-76s", title="Nâs Sûresi Uzun Tefekkür", words=words, duration=76.0)
    # 76 sn / ~4.45 sn = 16-18 sahne aralığında olmalı (10 cümlede kalmamalı!)
    assert 15 <= len(specs_long) <= 19
    avg_dur = 76.0 / len(specs_long)
    assert 4.0 <= avg_dur <= 5.0
    assert len({s["backgroundId"] for s in specs_long}) == len(specs_long)
    assert len({s["animationId"] for s in specs_long}) == len(specs_long)
    assert len({s["textSkillId"] for s in specs_long}) == len(specs_long)
    assert all("Uzman Kurgu Ajanı" in s.get("editorDecision", "") for s in specs_long)


def test_ayet_panel_skills_and_quran_verse_service():
    import os
    from core.quran_verse_service import enrich_scene_quote, lookup_verse, parse_verse_ref
    from core.text_skills_library import TEXT_SKILLS

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    assert os.path.isfile(os.path.join(base_dir, "public", "fonts", "Zakirun.ttf"))
    assert os.path.isfile(os.path.join(base_dir, "public", "sfx", "nur_cinlama.wav"))

    # Fâtiha 1:1 CSV'den, Nâs 114:1 dahili Mushaf sözlüğünden çözülmeli
    v_fatiha = lookup_verse(1, 1)
    assert v_fatiha is not None
    assert len(v_fatiha["arabicWords"]) == 4
    assert "'" in v_fatiha["arabicWords"][1]["turkce"] or "Allah" in v_fatiha["arabicWords"][1]["turkce"]

    ref_nas = parse_verse_ref("De ki: İnsanların Rabbine sığınırım. (Nâs Sûresi, 1. Âyet)")
    assert ref_nas == (114, 1)
    q_enriched = enrich_scene_quote(
        {"isQuote": True, "quoteType": "verse", "quoteSource": "Nâs Sûresi · 1. Âyet", "quoteBadge": "✦ ÂYET-İ KERÎME ✦"},
        "De ki: İnsanların Rabbine sığınırım.",
        project_title="Nâs Sûresi",
    )
    assert q_enriched.get("surahNo") == 114
    assert q_enriched.get("ayahNo") == 1
    assert len(q_enriched.get("arabicWords", [])) == 4

    ayet_engines = {s["engine"] for s in TEXT_SKILLS if s["engine"].startswith("ayet_")}
    for expected in (
        "ayet_kisa_lacivert",
        "ayet_nur_mihrab",
        "ayet_mushaf_kelime",
        "ayet_gunun_ayeti",
        "ayet_acik_mushaf",
        "ayet_ebru_levha",
        "ayet_site_temasi",
    ):
        assert expected in ayet_engines

    specs = build_scene_specs(
        [
            "Fâtiha'nın sırrını hiç düşündün mü?",
            "De ki: İnsanların Rabbine sığınırım. (Nâs Sûresi, 1. Âyet)",
            "Allah bize her zorlukla beraber bir kolaylık verdi.",
        ],
        "ayet-test",
        title="Nâs Sûresi 114:1",
        duration=12.0,
    )
    quote_specs = [s for s in specs if s.get("isQuote")]
    assert quote_specs
    assert any(s.get("arabicText") and s.get("sfxFile") for s in quote_specs)

    # Arapça metni çözülen âyet sahneleri mutlaka Arapça hatlı ayet_* şablonu almalı
    ihlas_specs = build_scene_specs(
        [
            "İhlâs sûresi Kur'ân'ın üçte birine denktir.",
            "Allah Ahad'dır; hiçbir şeye muhtaç olmayan Samed'dir.",
            "Doğurmamış, doğurulmamış, dengi bulunmayan tek Rab'dir.",
            "Rabbim bizi ihlâs nuruyla mühürlesin.",
        ],
        "ihlas-ayet-panel-test",
        title="İhlâs Sûresi",
        duration=16.0,
    )
    arabic_scenes = [s for s in ihlas_specs if s.get("arabicText")]
    assert len(arabic_scenes) >= 2
    assert all(
        s["layoutMode"].startswith("ayet_") and s["layoutMode"] != "ayet_window"
        for s in arabic_scenes
    )


def test_build_scene_specs_retags_words_across_split_scenes():
    # 3 uzun satır ~26 saniye -> 6 sahneye bölündüğünde kelimelerdeki 'c' sahne indeksleri
    # sadece 0,1,2'de kalmamalı; tüm sahnelere (0..len(specs)-1) eksiksiz dağılmalı!
    sample_lines = [
        "Medine sokaklarında güneş ağır ağır batarken, kalpleri derin bir sükûnet ve özlem kuşatır.",
        "Her taşında, her rüzgârında Asr-ı Saadet'in o eşsiz hatırası ve salat-ü selamların huzuru yankılanır.",
        "İnsan, o mübarek beldede nefes aldıkça dünya telaşının ne kadar geçici olduğunu kalbinin en derininde hisseder.",
    ]
    words = []
    t = 0.0
    for c_idx, line in enumerate(sample_lines):
        toks = line.split()
        step = 8.4 / len(toks)
        for tok in toks:
            words.append({"w": tok, "s": round(t, 3), "e": round(t + step - 0.05, 3), "c": c_idx})
            t += step

    specs = build_scene_specs(sample_lines, "retag-test", title="Medine Sükûneti", words=words, duration=25.8)
    assert len(specs) >= 5
    seen_c = {w["c"] for w in words}
    assert seen_c == set(range(len(specs)))
    # 'c' değerleri zaman sırasıyla monotondur
    c_seq = [w["c"] for w in words]
    assert c_seq == sorted(c_seq)


def test_all_python_engines_have_typescript_renderers():
    import os
    from core.text_skills_library import TEXT_SKILLS
    from core.utils import BASE_DIR
    from core.visual_skills_library import (
        ANIMATION_SKILLS,
        BACKGROUND_SKILLS,
        CAMERA_MODES,
        PARTICLE_MODES,
        TRANSITIONS,
    )

    anim_dir = os.path.join(BASE_DIR, "src", "templates", "animations")
    tv_src = open(os.path.join(BASE_DIR, "src", "templates", "TefekkurVideo.tsx"), encoding="utf-8").read()
    bg_src = open(os.path.join(anim_dir, "backgroundEngines.ts"), encoding="utf-8").read()
    an_src = open(os.path.join(anim_dir, "visualMotionEngines.ts"), encoding="utf-8").read()
    tx_src = open(os.path.join(anim_dir, "textMotionEngines.tsx"), encoding="utf-8").read()
    pt_src = open(os.path.join(anim_dir, "particleEngines.ts"), encoding="utf-8").read()
    ct_src = open(os.path.join(anim_dir, "cameraAndTransitions.ts"), encoding="utf-8").read()

    # Hiçbir kütüphanede mükerrer ID olmamalıdır (kütüphane büyüdükçe >= taban kontrolü korunur)
    assert len({s["id"] for s in BACKGROUND_SKILLS}) == len(BACKGROUND_SKILLS) >= 117
    assert len({s["id"] for s in ANIMATION_SKILLS}) == len(ANIMATION_SKILLS) >= 150
    assert len({s["id"] for s in TEXT_SKILLS}) == len(TEXT_SKILLS) >= 75
    assert len({s["engine"] for s in TEXT_SKILLS}) == len(TEXT_SKILLS) >= 75
    assert len({t["id"] for t in TRANSITIONS}) == len(TRANSITIONS) >= 36
    assert len(set(PARTICLE_MODES)) == len(PARTICLE_MODES) >= 28
    assert len(set(CAMERA_MODES)) == len(CAMERA_MODES) >= 24

    missing_bg = [s["id"] for s in BACKGROUND_SKILLS if f'"{s["id"]}"' not in tv_src and f'{s["id"]}:' not in bg_src]
    missing_an = [s["id"] for s in ANIMATION_SKILLS if f'"{s["id"]}"' not in tv_src and f'case "{s["id"]}"' not in an_src]
    missing_tx = [s["engine"] for s in TEXT_SKILLS if f'"{s["engine"]}"' not in tv_src and f'"{s["engine"]}"' not in tx_src]
    missing_tr = [t["id"] for t in TRANSITIONS if f'case "{t["id"]}"' not in ct_src]
    missing_pt = [p for p in PARTICLE_MODES if f'case "{p}"' not in pt_src]
    missing_cm = [c for c in CAMERA_MODES if f'case "{c}"' not in ct_src]

    assert not missing_bg, f"Renderlanmamış arkaplanlar: {missing_bg}"
    assert not missing_an, f"Renderlanmamış animasyonlar: {missing_an}"
    assert not missing_tx, f"Renderlanmamış text motorları: {missing_tx}"
    assert not missing_tr, f"Renderlanmamış geçişler: {missing_tr}"
    assert not missing_pt, f"Renderlanmamış parçacık modları: {missing_pt}"
    assert not missing_cm, f"Renderlanmamış kamera modları: {missing_cm}"


def test_long_90s_video_unique_engines_and_transitions(tmp_path, monkeypatch):
    import core.orchestrator as orch
    from core.visual_skills_library import CAMERA_MODES, PARTICLE_MODES, TRANSITIONS

    monkeypatch.setattr(orch, "VISUAL_REGISTRY_PATH", str(tmp_path / "used_visual_registry.json"))

    lines = [
        f"Tefekkür sahnesi {i + 1}: zaman ve kâinat nizamında kalbin huzuru büyür."
        for i in range(20)
    ]
    dur = 90.0
    words = []
    t = 0.0
    for idx, line in enumerate(lines):
        for w in line.split():
            words.append({"w": w, "s": round(t, 2), "e": round(t + 0.35, 2), "c": idx})
            t += 0.41
        t = (idx + 1) * (dur / len(lines))

    specs = orch.build_scene_specs(
        lines,
        project_slug="test-long-90s",
        title="Tefekkür 90s Nizamı",
        words=words,
        duration=dur,
    )
    assert len(specs) >= 18
    assert len({s["backgroundId"] for s in specs}) == len(specs)
    assert len({s["animationId"] for s in specs}) == len(specs)
    assert len({s["textSkillId"] for s in specs}) == len(specs)
    assert len({s["transition"] for s in specs}) == len(specs)

    valid_tr = {x["id"] for x in TRANSITIONS}
    valid_pt = set(PARTICLE_MODES)
    valid_cm = set(CAMERA_MODES)
    for sp in specs:
        assert sp["transition"] in valid_tr
        assert sp["particleMode"] in valid_pt
        assert sp["cameraMode"] in valid_cm
    assert sum(1 for sp in specs if sp["textCategory"] == "KINETIK") <= 2
    assert sum(1 for sp in specs if sp["textCategory"] == "INFOGRAFIK") <= 2


def test_voxatelier_verified_audio_bundle_and_ses_bilgisi_checks(tmp_path):
    from core.voice_pipeline import (
        save_verified_audio_bundle,
        verify_ses_bilgisi_json,
    )

    dummy_wav = b"RIFF" + b"\x00" * 120
    good_report = {
        "verified_exact_match": True,
        "status": "VERIFIED_100_EXACT_MATCH",
        "badge_tag": "100_AYNI_SES_ONAYLI",
        "recipe_fingerprint": "VA1-TEST0069",
        "failed_checks": [],
        "executed_parameters": {"model_fallback_occurred": False},
        "voice": {"ses_id": "0069", "display_name": "10kalp"},
    }
    wav_p, json_p, saved = save_verified_audio_bundle(dummy_wav, tmp_path / "ses.wav", good_report)
    assert wav_p.name == "ses__100_AYNI_SES_ONAYLI.wav"
    assert json_p.name == "ses__100_AYNI_SES_ONAYLI.ses_bilgisi.json"
    assert saved["audio_bytes"] == len(dummy_wav)
    ok, msg = verify_ses_bilgisi_json(json_p)
    assert ok is True
    assert "Hatasız ve kusursuz: %100 aynı ses (#0069 10kalp · Parmak İzi: VA1-TEST0069)" in msg

    bad_report = dict(good_report)
    bad_report["verified_exact_match"] = False
    bad_report["status"] = "MISMATCH_DETECTED"
    bad_report["badge_tag"] = "UYUMSUZLUK_UYARISI"
    bad_report["failed_checks"] = ["model_id"]
    bad_report["executed_parameters"] = {"model_fallback_occurred": True}
    bad_wav, bad_json, _ = save_verified_audio_bundle(dummy_wav, tmp_path / "ses2.wav", bad_report)
    assert bad_wav.name == "ses2__UYUMSUZLUK_UYARISI.wav"
    ok_bad, msg_bad = verify_ses_bilgisi_json(bad_json)
    assert ok_bad is False
    assert "TEYİT BAŞARISIZ" in msg_bad


def test_katalog_k72_word_alignment_quran_enrichment_and_timeline(tmp_path, monkeypatch):
    import core.orchestrator as orch
    from core.quran_verse_service import enrich_scene_quote, format_canonical_surah_label
    from core.scene_composer import normalize_scene_timeline

    monkeypatch.setattr(orch, "VISUAL_REGISTRY_PATH", str(tmp_path / "used_visual_registry.json"))

    # 1. Örtüşen ve taşan sahne sınırları normalize_scene_timeline ile kesintisiz onarılmalı
    broken_segs = [
        {"start": 0.0, "end": 3.5, "words": [{"w": "ilk", "s": 0.1, "e": 0.8, "c": 0}]},
        {"start": 3.1, "end": 4.9, "words": [{"w": "orta", "s": 3.2, "e": 3.9, "c": 1}]},
        {"start": 4.9, "end": 4.8, "words": [{"w": "son", "s": 4.1, "e": 4.6, "c": 2}]},
    ]
    fixed = normalize_scene_timeline(broken_segs, 4.8)
    assert fixed[0]["start"] == 0.0 and fixed[-1]["end"] == 4.8
    for idx in range(len(fixed)):
        assert fixed[idx]["end"] > fixed[idx]["start"]
        if idx > 0:
            assert fixed[idx]["start"] == fixed[idx - 1]["end"]

    tiny = normalize_scene_timeline([{"start": 0.0}, {"start": 0.5}, {"start": 0.9}, {"start": 1.2}, {"start": 1.5}], 1.0)
    assert tiny[0]["start"] == 0.0 and tiny[-1]["end"] == 1.0
    assert all(tiny[i]["end"] > tiny[i]["start"] for i in range(5))

    # 2. Ara satırı kelimesiz (sessiz) senaryoda kesintisiz startSec/endSec + wordStartIdx..wordEndIdx sınır koruması
    lines_gap = [
        "Mekke semalarında sabah ezanı yankılandı.",
        "",
        "Kalpler rahmet rüzgârıyla sükûnet buldu.",
        "Rabbim gönülleri hakikatten ayırmasın.",
    ]
    words_gap = [
        {"w": "Mekke", "s": 0.1, "e": 0.6, "c": 0},
        {"w": "semalarında", "s": 0.7, "e": 1.5, "c": 0},
        {"w": "sabah", "s": 1.6, "e": 2.2, "c": 0},
        {"w": "ezanı", "s": 2.3, "e": 3.1, "c": 0},
        {"w": "Kalpler", "s": 8.0, "e": 8.6, "c": 2},
        {"w": "rahmet", "s": 8.7, "e": 9.4, "c": 2},
        {"w": "buldu.", "s": 9.5, "e": 10.2, "c": 2},
        {"w": "Rabbim", "s": 12.1, "e": 12.7, "c": 3},
        {"w": "gönülleri", "s": 12.8, "e": 13.7, "c": 3},
        {"w": "ayırmasın.", "s": 13.8, "e": 14.9, "c": 3},
    ]
    specs = orch.build_scene_specs(lines_gap, "k72-gap-test", title="Mekke Seheri", words=words_gap, duration=15.5)
    assert len(specs) == 4
    assert specs[0]["startSec"] == 0.0 and specs[-1]["endSec"] == 15.5
    for idx, sp in enumerate(specs):
        assert sp["endSec"] > sp["startSec"]
        if idx > 0:
            assert sp["startSec"] == specs[idx - 1]["endSec"]
        if sp["wordCount"] > 0:
            assert 0 <= sp["wordStartIdx"] <= sp["wordEndIdx"] < len(words_gap)
        else:
            assert sp["wordStartIdx"] is None and sp["wordEndIdx"] is None

    # 3. Tüm 114 sûre Türkçe büyük harf normalizasyonu (i->İ, ı->I, şapka korunumu)
    assert orch._normalize_surah_label("fil") == "FÎL"
    assert orch._normalize_surah_label("fetih") == "FETİH"
    assert orch._normalize_surah_label("tin") == "TÎN"
    assert orch._normalize_surah_label("kadir") == "KADİR"
    assert format_canonical_surah_label(105) == "FÎL SÛRESİ"

    # 4. Türkçe ekli sûre + (S:A) parantez deseni & eksik âyet numarası başlık yükseltme + hareke koruması
    q_det = orch.detect_quote_and_source("Bakara Sûresi'nde (2:255) Âyetü'l-Kürsî gökleri kuşatır.")
    assert q_det["isQuote"] is True and q_det["quoteType"] == "verse"
    assert q_det["quoteSource"] == "BAKARA SÛRESİ · 255"

    q_incomplete = orch.detect_quote_and_source("Bakara Sûresi'nde kürsî gökleri ve yeri kuşatır.")
    q_up = enrich_scene_quote(q_incomplete, "Bakara Sûresi'nde kürsî gökleri ve yeri kuşatır.")
    assert q_up.get("surahNo") == 2 and q_up.get("ayahNo") == 255
    assert "255" in q_up["quoteSource"]
    assert q_up.get("surahTitle") == "Bakara Sûresi · 255. Âyet"
    assert q_up.get("arabicText") == " ".join(item["arapca"] for item in q_up.get("arabicWords", []))
    assert any("\u064e" <= ch <= "\u0652" for ch in q_up["arabicText"])


def test_katalog_k74_voice_pipeline_0069_integrity_and_offline_safety(tmp_path, monkeypatch):
    import wave
    from pathlib import Path
    import core.voice_pipeline as vp

    # 1. URL normalize & SSRF/geçersiz şema reddi
    assert vp._normalize_cloud_base_url("file:///etc/passwd") == ""
    assert vp._normalize_cloud_base_url("javascript:alert(1)") == ""
    assert vp._normalize_cloud_base_url("https://worker.example.dev/api/v1/automate-tts") == "https://worker.example.dev"
    try:
        vp.VoxAtelierCloudClient(base_url="ftp://invalid-scheme.example")
        assert False, "Geçersiz şema reddedilmeliydi"
    except ValueError:
        pass

    # 2. Çevrimdışı kota kilidi (NEXUS_BLOCK_TTS_NETWORK=1) ağ isteğini engellemeli
    monkeypatch.setenv("NEXUS_BLOCK_TTS_NETWORK", "1")
    assert vp.is_tts_quota_blocked() is True
    client = vp.VoxAtelierCloudClient(base_url="https://worker.example.dev")
    monkeypatch.setattr(client.session, "post", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("Ağ çağrısı yasak")))
    try:
        client._post_json_with_retries(client.automate_tts_url, {"text": "test"})
        assert False, "Ağ kilidi RuntimeError vermeliydi"
    except RuntimeError as exc:
        assert "NEXUS_BLOCK_TTS_NETWORK" in str(exc)

    # 3. clean_for_speech NFD combining dot + şapka + tebcîl genişletmeleri
    raw = "Sahne 1: (fısıltı) İ\u0307hlâs ve Hz. Âişe (r.anhâ) ile Rabbimiz (c.c.) huzurunda [durak] (Tirmizî)."
    cleaned = vp.clean_for_speech(raw)
    assert cleaned.startswith("İhlâs")
    assert "radıyallâhu anhâ" in cleaned
    assert "celle celâlühû" in cleaned
    assert "Tirmizî" in cleaned and "durak" not in cleaned and "fısıltı" not in cleaned

    # 4. _duration .wav dosyasında ffprobe sürecine düşmeden stdlib wave ile kesin süre ölçmeli
    wav_p = tmp_path / "sample_2500ms.wav"
    with wave.open(str(wav_p), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(b"\x00\x00" * 60000)
    monkeypatch.setattr(vp.subprocess, "run", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("ffprobe çağrılmamalı")))
    assert abs(vp._duration(str(wav_p)) - 2.5) < 1e-6

    # 5. Kilitli #0069 (10kalp · VA1-D2D65CDC) WAV SHA-256 doğrulama + offline custom_audio_path izolasyonu
    ok_bad, _ = vp.verify_locked_0069_wav_integrity(wav_p)
    assert ok_bad is False

    root = Path(__file__).resolve().parent.parent
    master_0069 = root / "cache" / "projeler" / "kutlu-dogum-571-1dk-v12" / "ses.wav"
    if master_0069.is_file():
        ok_m, digest = vp.verify_locked_0069_wav_integrity(master_0069)
        assert ok_m is True and digest == vp.LOCKED_VOICE_0069_PROFILE["wav_sha256"]

    monkeypatch.setattr(vp, "_get_whisper", lambda: None)
    proj_dir = tmp_path / "offline_proj"
    res = vp.synthesize_and_align(
        ["Mekke ufuklarında sabah nûru belirdi.", "Rabbim kalpleri sükûnete erdirsin."],
        str(proj_dir),
        voice_id="0069",
        custom_audio_path=str(wav_p),
    )
    assert res["voice_id"] == "0069" and res["voice"] == "10kalp"
    assert abs(res["duration_seconds"] - 2.5) < 1e-6
    assert Path(res["kelimeler_path"]).is_file()
    assert Path(res["audio_path"]).is_file()


def test_katalog_k75_tefekkur_safety_guards_and_ts_python_parity():
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms
    from core.text_skills_library import TEXT_SKILLS
    from core.visual_skills_library import (
        ANIMATION_SKILLS,
        BACKGROUND_SKILLS,
        CAMERA_MODES,
        PARTICLE_MODES,
        TRANSITIONS,
    )

    root = Path(__file__).resolve().parent.parent
    anim_dir = root / "src" / "templates" / "animations"
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    bg_src = (anim_dir / "backgroundEngines.ts").read_text(encoding="utf-8")
    an_src = (anim_dir / "visualMotionEngines.ts").read_text(encoding="utf-8")
    tx_src = (anim_dir / "textMotionEngines.tsx").read_text(encoding="utf-8")
    pt_src = (anim_dir / "particleEngines.ts").read_text(encoding="utf-8")
    ct_src = (anim_dir / "cameraAndTransitions.ts").read_text(encoding="utf-8")

    # 1. TefekkurVideo.tsx sayısal güvenlik & taşma kilitleri
    for marker in (
        "function clampFinite(",
        "function resolveScenePalette(",
        "export function computeDurationFrames(",
        "export function buildScenes(",
        "export const getArabicAyahTypo",
        "safeLen > 380",
        "maxEndForRemaining",
        "const safeFps = clampFinite(fps, 30, 1, 120);",
    ):
        assert marker in tv_src, f"TefekkurVideo.tsx güvenlik belirteci eksik: {marker}"

    # 2. Tam Python <-> TypeScript motor envanteri (478 bg + 150 anim + 75 text + 36 transition + 28 particle + 24 camera)
    assert len(BACKGROUND_SKILLS) == 478
    assert len(ANIMATION_SKILLS) == 150
    assert len(TEXT_SKILLS) == 75
    assert len(TRANSITIONS) == 36
    assert len(PARTICLE_MODES) == 28
    assert len(CAMERA_MODES) == 24

    for s in BACKGROUND_SKILLS:
        assert f'"{s["id"]}"' in tv_src or f'{s["id"]}:' in bg_src
        assert contains_forbidden_figurative_terms(f"{s['id']} {s.get('name', '')}") is None
    for s in ANIMATION_SKILLS:
        assert f'"{s["id"]}"' in tv_src or f'case "{s["id"]}"' in an_src
        assert contains_forbidden_figurative_terms(f"{s['id']} {s.get('name', '')}") is None
    for s in TEXT_SKILLS:
        assert f'"{s["engine"]}"' in tv_src or f'"{s["engine"]}"' in tx_src
    for t in TRANSITIONS:
        assert f'case "{t["id"]}"' in ct_src
    for p in PARTICLE_MODES:
        assert f'case "{p}"' in pt_src
    for c in CAMERA_MODES:
        assert f'case "{c}"' in ct_src


def test_k83_skills_library_integrity_copy_isolation_and_full_tag_coverage():
    from core.scene_composer import extract_tags
    from core.scene_skills_library import audit_skills_library_integrity, get_skills_catalog_summary
    from core.text_skills_library import TEXT_SKILLS, resolve_text_skill, text_catalog
    from core.visual_skills_library import (
        PARTICLE_MODES,
        TRANSITIONS,
        resolve_visual_skill,
        variant_combos,
        visual_catalog,
    )

    audit = audit_skills_library_integrity()
    assert audit["ok"] is True
    assert audit["hanefiCompliant"] is True
    assert audit["hanefiViolations"] == []
    assert audit["unmappedTags"] == []
    assert audit["orphanedCategories"] == []
    assert all(v == 0 for v in audit["duplicateIds"].values())
    assert audit["counts"]["backgrounds"] == 478
    assert audit["counts"]["animations"] == 150
    assert audit["counts"]["text_skills"] == 75

    # Yeni TAG_KEYWORDS kapsaması Türkçe İ/I dahil semantik kökleri yakalamalı
    rich = extract_tags("Ramazan şafağında oruç, namaz, ihsan ve tevhid ile Kur'ân tilaveti; âhiret ve tevazu.")
    assert {"ramadan", "fasting", "salah", "ihsan", "tawhid", "quran", "hereafter", "humility"}.issubset(rich)

    # Türkçe normalizasyon & kopya izolasyonu (modül globalleri kirlenmez)
    assert resolve_visual_skill("   ") is None
    bg = resolve_visual_skill("BG_AURORA")
    assert bg is not None and bg["id"] == "bg_aurora"
    bg["tags"].append("__kirli__")
    assert "__kirli__" not in (resolve_visual_skill("bg_aurora") or {}).get("tags", [])

    tx = resolve_text_skill("TXT_AYET_WİNDOW")
    assert tx is not None and tx["engine"] == "ayet_window"
    tx["variants"].append({"frame": "tampered"})
    assert len(TEXT_SKILLS[0]["variants"]) == 4

    vc = visual_catalog()
    vc["transitions"].append({"id": "fake"})
    vc["particle_modes"].append("fake")
    assert len(TRANSITIONS) == 36 and len(PARTICLE_MODES) == 28
    assert variant_combos(None) == [{}]

    tc = text_catalog()
    assert tc["total_text_skills"] == 75
    summary = get_skills_catalog_summary()
    assert summary["hanefi_compliant"] is True
    assert summary["capcut_limit"] == 2


def test_k85_remotion_animation_math_and_text_hardening(tmp_path):
    import json
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(r"E:\aiajanvideo")
    anim_dir = root / "src" / "templates" / "animations"
    math_src = (anim_dir / "mathUtils.ts").read_text(encoding="utf-8")
    cam_src = (anim_dir / "cameraAndTransitions.ts").read_text(encoding="utf-8")
    pt_src = (anim_dir / "particleEngines.ts").read_text(encoding="utf-8")
    tx_src = (anim_dir / "textMotionEngines.tsx").read_text(encoding="utf-8")

    # 1. NaN/Inf/sıfır-FPS ve uzun Arapça/Türkçe güvenlik belirteçleri
    for marker in ("export function finiteOr(", "Number.isFinite(v)", "Math.floor(finiteOr(points, 5))"):
        assert marker in math_src
    for marker in ("const fps = clamp(rawFps, 1, 120);", "Math.max(1, finiteOr(rawDurationFrames, fps))", "finiteOr(directive?.panBiasX"):
        assert marker in cam_src
    for marker in ("if (!ctx || !Array.isArray(rawParticles) || rawParticles.length === 0)", "Math.max(0.8, finiteOr(pt?.r, 2.0))"):
        assert marker in pt_src
    for marker in ('.toLocaleUpperCase("tr-TR")', "arabicText.length > 380", 'overflowWrap: "anywhere"', "const fps = clamp(rawFps, 1, 120);"):
        assert marker in tx_src

    # 2. Gerçek Node.js çalışma zamanı testi: mathUtils.ts NaN/Inf/hex güvenli doğrulaması
    node_bin = shutil.which("node")
    tsc_js = root / "node_modules" / "typescript" / "bin" / "tsc"
    if node_bin and tsc_js.is_file():
        out_dir = tmp_path / "js_math"
        comp = subprocess.run(
            [
                node_bin,
                str(tsc_js),
                str(anim_dir / "mathUtils.ts"),
                "--outDir",
                str(out_dir),
                "--module",
                "commonjs",
                "--target",
                "es2020",
                "--strict",
                "--skipLibCheck",
            ],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert comp.returncode == 0, comp.stdout + "\n" + comp.stderr
        mod_path = json.dumps(str(out_dir / "mathUtils.js"))
        probe = (
            f"const m = require({mod_path});"
            "const assert = (ok, msg) => { if (!ok) throw new Error(msg); };"
            "assert(m.clamp(NaN, 0, 1) === 0, 'clamp NaN');"
            "assert(m.clamp(5, 10, 2) === 5, 'clamp swapped bounds');"
            "assert(Number.isFinite(m.smoothstep(0, 0, NaN)), 'smoothstep NaN');"
            "assert(Number.isFinite(m.smootherstep(0, 1, Infinity)), 'smootherstep Inf');"
            "assert(m.withAlpha('#d4af37', NaN) === 'rgba(212, 175, 55, 0.000)', 'withAlpha NaN');"
            "assert(m.withAlpha('#abc', 0.5) === 'rgba(170, 187, 204, 0.500)', 'withAlpha hex3');"
            "assert(m.withAlpha('#11223388', 0.5) === 'rgba(17, 34, 51, 0.500)', 'withAlpha hex8');"
            "console.log('MATH_OK');"
        )
        run_node = subprocess.run(
            [node_bin, "-e", probe],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert run_node.returncode == 0 and "MATH_OK" in run_node.stdout, run_node.stdout + run_node.stderr


def test_k86_canvas_worlds_motion_and_bg_engines_hardening(tmp_path):
    import json
    import shutil
    import subprocess
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(r"E:\aiajanvideo")
    anim_dir = root / "src" / "templates" / "animations"
    targets = [
        "visualMotionEngines.ts",
        "backgroundEngines.ts",
        "cinema/index.ts",
        "cinema/cinemaPrimitives.ts",
        "cinema/siyerMekke.ts",
        "cinema/kozmos.ts",
        "cinema/dogaSu.ts",
    ]
    texts = {}
    for rel in targets:
        txt = (anim_dir / rel).read_text(encoding="utf-8")
        texts[rel] = txt
        assert contains_forbidden_figurative_terms(txt) is None, f"Hanefî ihlali: {rel}"

    # 1. ctx.save / ctx.restore eşleşmesi ve giriş/yarıçap güvenlik kilitleri
    assert texts["visualMotionEngines.ts"].count("ctx.save(") == texts["visualMotionEngines.ts"].count("ctx.restore(")
    assert texts["backgroundEngines.ts"].count("ctx.save(") == texts["backgroundEngines.ts"].count("ctx.restore(")
    assert "if (!ctx || !animId || !sc) return false;" in texts["visualMotionEngines.ts"]
    assert "const safeSc = sanitizeSceneContext(sc);" in texts["visualMotionEngines.ts"]
    assert "const sr = Math.max(0.5, finiteOr(r, 1));" in texts["visualMotionEngines.ts"]
    assert "if (!ctx || !bgId || !rawSc) return false;" in texts["backgroundEngines.ts"]
    assert "const sc = sanitizeSceneContext(rawSc);" in texts["backgroundEngines.ts"]
    assert "if (!bgId || !sc || !sc.ctx) return false;" in texts["cinema/index.ts"]
    assert "const sOut = Math.max(sIn + 2, finiteOr(outerR, sIn + 2));" in texts["cinema/cinemaPrimitives.ts"]

    # 2. Gerçek Node.js çalışma zamanında sanitizeSceneContext doğrulaması
    node_bin = shutil.which("node")
    tsc_js = root / "node_modules" / "typescript" / "bin" / "tsc"
    if node_bin and tsc_js.is_file():
        out_dir = tmp_path / "js_k86"
        comp = subprocess.run(
            [
                node_bin,
                str(tsc_js),
                str(anim_dir / "mathUtils.ts"),
                "--outDir",
                str(out_dir),
                "--module",
                "commonjs",
                "--target",
                "es2020",
                "--strict",
                "--skipLibCheck",
            ],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert comp.returncode == 0, comp.stdout + "\n" + comp.stderr
        mod_path = json.dumps(str(out_dir / "mathUtils.js"))
        probe = (
            f"const m = require({mod_path});"
            "const assert = (ok, msg) => { if (!ok) throw new Error(msg); };"
            "const s = m.sanitizeSceneContext({ctx:null, W:0, H:NaN, p:2.5, t:-3, seed:NaN, palette:[], cTop:'', cMid:'', cBot:'', cAccent:'', cGlow:'', horizonY:NaN, speakBoost:9, symmetry:0, ringCount:NaN});"
            "assert(s.W === 1 && s.H === 1920, 'dims');"
            "assert(s.p === 1 && s.t === 0 && s.speakBoost === 2, 'clamped');"
            "assert(Number.isFinite(s.seed) && s.symmetry === 1 && s.ringCount === 5, 'ints');"
            "assert(Array.isArray(s.palette) && s.palette.length === 5 && s.cAccent.startsWith('#'), 'palette');"
            "console.log('CTX_OK');"
        )
        run_node = subprocess.run(
            [node_bin, "-e", probe],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert run_node.returncode == 0 and "CTX_OK" in run_node.stdout, run_node.stdout + run_node.stderr


def test_k87_react_subtitles_sceneblock_and_modern_islamic_hardening():
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(r"E:\aiajanvideo")
    sub_src = (root / "src" / "components" / "SubtitlesBar.tsx").read_text(encoding="utf-8")
    blk_src = (root / "src" / "components" / "SceneBlock.tsx").read_text(encoding="utf-8")
    mod_src = (root / "src" / "components" / "effects" / "ModernIslamicScientificScene.tsx").read_text(encoding="utf-8")

    for name, src in (("SubtitlesBar.tsx", sub_src), ("SceneBlock.tsx", blk_src), ("ModernIslamicScientificScene.tsx", mod_src)):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefî ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Türkçe İ/I bozar: {name}"

    assert "const fps = clamp(cfg.fps, 1, 120);" in sub_src
    assert "!Number.isFinite(sub.start) || !Number.isFinite(sub.end)" in sub_src
    assert "word.toLocaleUpperCase('tr-TR')" in sub_src

    assert "finiteOr(rawTotalScenes, 1)" in blk_src
    assert "!animVideo.includes('\\x00') && !animVideo.includes('..')" in blk_src
    assert "/^(https?:|data:|blob:)/i.test(trimmed)" in blk_src
    assert ".toLocaleUpperCase('tr-TR')" in blk_src

    assert "const fps = clamp(useVideoConfig().fps, 1, 120);" in mod_src
    assert r"k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')" in mod_src
    assert "arabicText.length > 380" in mod_src
    assert "overflowWrap: 'anywhere'" in mod_src
    assert "citationHeader.toLocaleUpperCase('tr-TR')" in mod_src


def test_k88_root_notebook_and_islamic_motion_hardening():
    """K-88: Root, NotebookVideo ve IslamicMotionVideo figursiz kilidi, NaN ve Turkce guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    root_src = (root / "src" / "Root.tsx").read_text(encoding="utf-8")
    nb_src = (root / "src" / "NotebookVideo.tsx").read_text(encoding="utf-8")
    mot_src = (root / "src" / "IslamicMotionVideo.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("Root.tsx", root_src),
        ("NotebookVideo.tsx", nb_src),
        ("IslamicMotionVideo.tsx", mot_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefî ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Türkçe İ/I bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"

    assert "sanitizeTefekkurProps" in root_src
    assert "useCharacter: false" in root_src
    assert "sanitizeNotebookProps" in root_src
    assert "delete clean.useCharacter;" in root_src
    assert "return finiteOr(max, 5.0);" in root_src
    assert "Number.isFinite(c.totalFrames)" in root_src

    assert "resolveSafeAudioAsset" in nb_src
    assert "const fps = clamp(rawCfg.fps, 1, 120);" in nb_src
    assert "if (durationInFrames > 95 && f > outroStartFrame)" in nb_src

    assert "resolveSafeMotionAsset" in mot_src
    assert "const fadeEdge = Math.min(12, Math.max(1, Math.floor((sceneDuration - 1) / 3)));" in mot_src
    assert "sc.headline.toLocaleUpperCase('tr-TR')" in mot_src
    assert "String(sc.arabic).length > 380" in mot_src
    assert "overflowWrap: 'anywhere'" in mot_src


def test_k89_quote_matrix_and_balance_scale_hardening():
    """K-89: QuoteSpotlightView, QuranMatrixTable ve IslamicBalanceScale Turkce, NaN ve Hanefi guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    quote_src = (root / "src" / "components" / "QuoteSpotlightView.tsx").read_text(encoding="utf-8")
    matrix_src = (root / "src" / "components" / "effects" / "QuranMatrixTable.tsx").read_text(encoding="utf-8")
    scale_src = (root / "src" / "components" / "effects" / "IslamicBalanceScale.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("QuoteSpotlightView.tsx", quote_src),
        ("QuranMatrixTable.tsx", matrix_src),
        ("IslamicBalanceScale.tsx", scale_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "const fps = clamp(rawFps, 1, 120);" in src
        assert ".toLocaleUpperCase('tr-TR')" in src
        assert "overflowWrap: 'anywhere'" in src

    assert ".toLocaleLowerCase('tr-TR')" in quote_src
    assert "const quoteFontSize = rawText.length > 360 ? 24 : rawText.length > 220 ? 30 : 38;" in quote_src
    assert "safeStartFrame = Math.max(0, finiteOr(startFrame, 10));" in quote_src

    assert "title.toLocaleUpperCase('tr-TR')" in matrix_src
    assert "subtitle.toLocaleUpperCase('tr-TR')" in matrix_src
    assert "extrapolateLeft: 'clamp'" in matrix_src

    assert "safeLeftCount = Math.max(0, Math.round(finiteOr(leftCount, 57)));" in scale_src
    assert "safeRightCount = Math.max(0, Math.round(finiteOr(rightCount, 57)));" in scale_src
    assert "const settleAngle = isBalanced ? 0 : clamp((safeRightCount - safeLeftCount) * 0.25, -8, 8);" in scale_src
    assert "safeLeftCount + safeRightCount" in scale_src


def test_k90_ebced_etymology_and_deep_glow_hardening():
    """K-90: EbcedFlyingCards, EtymologyRootCard ve DeepGlowText Turkce, NaN ve Hanefi guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    ebced_src = (root / "src" / "components" / "effects" / "EbcedFlyingCards.tsx").read_text(encoding="utf-8")
    etym_src = (root / "src" / "components" / "effects" / "EtymologyRootCard.tsx").read_text(encoding="utf-8")
    glow_src = (root / "src" / "components" / "effects" / "DeepGlowText.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("EbcedFlyingCards.tsx", ebced_src),
        ("EtymologyRootCard.tsx", etym_src),
        ("DeepGlowText.tsx", glow_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "const fps = clamp(rawFps, 1, 120);" in src
        assert ".toLocaleUpperCase('tr-TR')" in src
        assert "overflowWrap: 'anywhere'" in src

    assert "const safeScale = clamp(finiteOr(scaleMultiplier, 1.0), 0.1, 3.0);" in ebced_src
    assert "opacity: clamp(resultSpring, 0, 1)" in ebced_src
    assert "opacity: clamp(surahSpring, 0, 1)" in ebced_src

    assert "arabicFontSize = safeArabic.length > 48 ? 34 : safeArabic.length > 24 ? 46 : 68;" in etym_src
    assert "safeDef.length > 180 ? 22 : 28" in etym_src
    assert "extrapolateLeft: 'clamp'" in etym_src

    assert "const safeY = clamp(finiteOr(yPosition, 500), 40, 1720);" in glow_src
    assert "withAlpha(glowColor, 0.67)" in glow_src
    assert r"safeKeyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')" in glow_src
    assert "safeArabic.length > 380 ? '28px'" in glow_src


def test_k91_flowchart_metric_and_triconcept_hardening():
    """K-91: FlowchartView, MetricImpactView ve TriConceptView Turkce, NaN ve Hanefi guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    flow_src = (root / "src" / "components" / "FlowchartView.tsx").read_text(encoding="utf-8")
    metric_src = (root / "src" / "components" / "MetricImpactView.tsx").read_text(encoding="utf-8")
    tri_src = (root / "src" / "components" / "effects" / "TriConceptView.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("FlowchartView.tsx", flow_src),
        ("MetricImpactView.tsx", metric_src),
        ("TriConceptView.tsx", tri_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "const fps = clamp(rawFps, 1, 120);" in src
        assert ".toLocaleUpperCase('tr-TR')" in src
        assert "overflowWrap: 'anywhere'" in src

    assert "if (safeSteps.length === 0) return null;" in flow_src
    assert "safeStartFrame = Math.max(0, finiteOr(startFrame, 10));" in flow_src

    assert "bigNumberSize = bigNumberText.length > 6 ? 64 : bigNumberText.length > 4 ? 82 : 108;" in metric_src
    assert "bigLabelUpper =" in metric_src

    assert "resolveNonFigurativeIcon" in tri_src
    assert "icon: 'eye'" not in tri_src
    assert "withAlpha(cardColor" in tri_src


def test_k92_doppler_globe_and_thermal_hud_hardening():
    """K-92: DopplerExpansionHUD, TectonicGlobeMap ve ThermalMetricGauge Turkce, NaN ve Hanefi guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    dop_src = (root / "src" / "components" / "effects" / "DopplerExpansionHUD.tsx").read_text(encoding="utf-8")
    globe_src = (root / "src" / "components" / "effects" / "TectonicGlobeMap.tsx").read_text(encoding="utf-8")
    therm_src = (root / "src" / "components" / "effects" / "ThermalMetricGauge.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("DopplerExpansionHUD.tsx", dop_src),
        ("TectonicGlobeMap.tsx", globe_src),
        ("ThermalMetricGauge.tsx", therm_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "const fps = clamp(rawFps, 1, 120);" in src
        assert ".toLocaleUpperCase('tr-TR')" in src
        assert "overflowWrap: 'anywhere'" in src
        assert "extrapolateLeft: 'clamp'" in src

    assert "const safeScale = clamp(finiteOr(scaleMultiplier, 1.0), 0.1, 3.0);" in dop_src
    assert "960 * waveStretch" in dop_src

    assert "displayTitle = typeof title === 'string'" in globe_src
    assert "displayLabel = typeof metricLabel === 'string'" in globe_src
    assert "displayNumber.length > 10 ? 34 : 48" in globe_src

    assert "const safeTemp = Math.max(0, finiteOr(currentTemp, 1200));" in therm_src
    assert "{Math.round(safeTemp)}°C (Magma)" in therm_src


def test_k93_hydrothermal_icongrid_and_piechart_hardening():
    """K-93: HydrothermalVentWindow, IconGridExplosion ve ScientificPieChart Turkce, NaN ve Hanefi guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    vent_src = (root / "src" / "components" / "effects" / "HydrothermalVentWindow.tsx").read_text(encoding="utf-8")
    grid_src = (root / "src" / "components" / "effects" / "IconGridExplosion.tsx").read_text(encoding="utf-8")
    pie_src = (root / "src" / "components" / "effects" / "ScientificPieChart.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("HydrothermalVentWindow.tsx", vent_src),
        ("IconGridExplosion.tsx", grid_src),
        ("ScientificPieChart.tsx", pie_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "const fps = clamp(rawFps, 1, 120);" in src
        assert ".toLocaleUpperCase('tr-TR')" in src
        assert "overflowWrap: 'anywhere'" in src

    assert "safeMagma" in vent_src and "safeWater" in vent_src
    assert "extrapolateLeft: 'clamp'" in vent_src

    assert "resolveSafeGridIcon" in grid_src
    assert "safeCount = Math.max(0, Math.min(16, Math.round(finiteOr(itemCount, 12))));" in grid_src
    assert "withAlpha(safeAccent" in grid_src

    assert "const safePct = clamp(finiteOr(primaryPercentage, 80), 0, 100);" in pie_src
    assert "Math.round(100 - safePct)" in pie_src


def test_k94_stardust_strikethrough_and_quote_video_hardening():
    """K-94: StardustConstellation, StrikethroughText ve QuoteVideoFrame Turkce, NaN ve URL guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    star_src = (root / "src" / "components" / "effects" / "StardustConstellation.tsx").read_text(encoding="utf-8")
    strike_src = (root / "src" / "components" / "effects" / "StrikethroughText.tsx").read_text(encoding="utf-8")
    qvid_src = (root / "src" / "components" / "effects" / "QuoteVideoFrame.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("StardustConstellation.tsx", star_src),
        ("StrikethroughText.tsx", strike_src),
        ("QuoteVideoFrame.tsx", qvid_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert ".toLocaleUpperCase('tr-TR')" in src
        assert "overflowWrap: 'anywhere'" in src
        assert "extrapolateLeft: 'clamp'" in src

    assert "const safePrimary = typeof primaryText === 'string' ? primaryText : '';" in star_src
    assert "const fps = clamp(rawFps, 1, 120);" in star_src

    assert "const safeStrikeDuration = Math.max(1, finiteOr(strikeDuration, 20));" in strike_src
    assert "const safeFontSize = clamp(finiteOr(fontSize, 68), 16, 160);" in strike_src

    assert "resolveSafeQuoteVideoSrc" in qvid_src
    assert "const fps = clamp(rawCfg.fps, 1, 120);" in qvid_src
    assert "const trimEndFrame = Math.max(trimStartFrame + 1, Math.round(trimEndSec * fps));" in qvid_src
    assert "volume={clamp(finiteOr(qv.volume ?? 1.0, 1.0), 0, 1)}" in qvid_src


def test_k95_pip_split_video_and_png_overlay_hardening():
    """K-95: PipSplitView, PipVideoOverlay ve PngOverlayLayer medya URL, NaN ve Hanefi guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    split_src = (root / "src" / "components" / "effects" / "PipSplitView.tsx").read_text(encoding="utf-8")
    pvid_src = (root / "src" / "components" / "effects" / "PipVideoOverlay.tsx").read_text(encoding="utf-8")
    png_src = (root / "src" / "components" / "effects" / "PngOverlayLayer.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("PipSplitView.tsx", split_src),
        ("PipVideoOverlay.tsx", pvid_src),
        ("PngOverlayLayer.tsx", png_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "const fps = clamp(rawFps, 1, 120);" in src
        assert "extrapolateLeft: 'clamp'" in src

    assert "resolveSafeSplitAsset" in split_src
    assert ".toLocaleUpperCase('tr-TR')" in split_src
    assert "withAlpha(c.color || '#3b82f6', 0.15)" in split_src

    assert "resolveSafePipMediaSrc" in pvid_src
    assert "volume={pip.muted ? 0 : clamp(finiteOr(pip.volume ?? 1.0, 1.0), 0, 1)}" in pvid_src
    assert "const fadeStart = Math.min(endFrame - 1, Math.max(startFrame, endFrame - 15));" in pvid_src

    assert "resolveSafeOverlayImageSrc" in png_src
    assert "const fadeStart = Math.min(endFrame - 1, Math.max(startFrame, endFrame - 12));" in png_src
    assert "const currentOpacity = clamp(finiteOr(ov.opacity ?? 1.0, 1.0), 0, 1) * fadeIn * fadeOut;" in png_src


def test_k96_card_grid_timeline_and_vs_split_hardening():
    """K-96: CardGrid, TimelineView ve VsSplitView bos/null koruma, tasma ve Hanefi guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    card_src = (root / "src" / "components" / "CardGrid.tsx").read_text(encoding="utf-8")
    tl_src = (root / "src" / "components" / "TimelineView.tsx").read_text(encoding="utf-8")
    vs_src = (root / "src" / "components" / "VsSplitView.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("CardGrid.tsx", card_src),
        ("TimelineView.tsx", tl_src),
        ("VsSplitView.tsx", vs_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "const fps = clamp(rawFps, 1, 120);" in src
        assert "overflowWrap: 'anywhere'" in src

    assert "resolveSafeCardIcon" in card_src
    assert "if (safeCards.length === 0) return null;" in card_src
    assert "withAlpha(borderColor, 0.19)" in card_src
    assert "opacity: clamp(cardSpring, 0, 1)" in card_src

    assert "if (!timeline || typeof timeline !== 'object') return null;" in tl_src
    assert "arabicSize = arabicText.length > 240 ? 32 : arabicText.length > 120 ? 40 : 54;" in tl_src
    assert "unicodeBidi: 'plaintext'" in tl_src

    assert "if (!vsData || typeof vsData !== 'object') return null;" in vs_src
    assert "leftPoints = Array.isArray(vsData.leftPoints)" in vs_src
    assert ".toLocaleUpperCase('tr-TR')" in vs_src


def test_k97_atom_astrolabe_and_earth_shield_hardening():
    """K-97: AtomFe26HoloModel, AstrolabeGoldenMandala ve EarthShieldTelemetryHUD NaN, SVG & Hanefi guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    atom_src = (root / "src" / "components" / "effects" / "AtomFe26HoloModel.tsx").read_text(encoding="utf-8")
    astro_src = (root / "src" / "components" / "effects" / "AstrolabeGoldenMandala.tsx").read_text(encoding="utf-8")
    shield_src = (root / "src" / "components" / "effects" / "EarthShieldTelemetryHUD.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("AtomFe26HoloModel.tsx", atom_src),
        ("AstrolabeGoldenMandala.tsx", astro_src),
        ("EarthShieldTelemetryHUD.tsx", shield_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "Math.max(0, finiteOr(useCurrentFrame(), 0))" in src

    assert "const safeScale = clamp(finiteOr(scaleMultiplier, 1.0), 0.1, 3.0);" in atom_src
    assert "extrapolateLeft: 'clamp'" in atom_src

    assert "const safeSize = clamp(finiteOr(size, 600), 60, 2400);" in astro_src
    assert "const safeOpacity = clamp(finiteOr(opacity, 0.35), 0, 1);" in astro_src

    assert "const safeScale = clamp(finiteOr(scaleMultiplier, 1.0), 0.1, 3.0);" in shield_src
    assert "transform={`translate(390 120) scale(${shieldPulse}) translate(-390 -120)`}" in shield_src
    assert ".toLocaleUpperCase('tr-TR')" in shield_src


def test_k98_broll_polaroid_and_torn_paper_hardening():
    """K-98: BRollOverlay, PolaroidCard ve TornPaperImage medya URL/traversal, boyut ve RTL guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    broll_src = (root / "src" / "components" / "effects" / "BRollOverlay.tsx").read_text(encoding="utf-8")
    pol_src = (root / "src" / "components" / "effects" / "PolaroidCard.tsx").read_text(encoding="utf-8")
    torn_src = (root / "src" / "components" / "effects" / "TornPaperImage.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("BRollOverlay.tsx", broll_src),
        ("PolaroidCard.tsx", pol_src),
        ("TornPaperImage.tsx", torn_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "extrapolateLeft: 'clamp'" in src
        assert "Math.max(0, finiteOr(useCurrentFrame(), 0))" in src

    assert "resolveSafeBrollSrc" in broll_src
    assert "compWidth = Math.max(1, finiteOr(rawCfg.width, 1080));" in broll_src
    assert "safeOpacity = clamp(finiteOr(opacity, 0.8), 0, 1);" in broll_src

    assert "resolveSafePolaroidSrc" in pol_src
    assert "const safeWidth = clamp(finiteOr(width, 560), 80, 1800);" in pol_src
    assert "overflowWrap: 'anywhere'" in pol_src

    assert "resolveSafeTornImageSrc" in torn_src
    assert "const safeWidth = clamp(finiteOr(width, 620), 80, 1800);" in torn_src
    assert "unicodeBidi: 'plaintext'" in torn_src


def test_k99_handdrawn_header_doodle_and_accents_hardening():
    """K-99: HanddrawnHeader, HanddrawnDoodle ve HanddrawnAccents NaN, sure ve tasma guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    hdr_src = (root / "src" / "components" / "HanddrawnHeader.tsx").read_text(encoding="utf-8")
    ddl_src = (root / "src" / "components" / "HanddrawnDoodle.tsx").read_text(encoding="utf-8")
    acc_src = (root / "src" / "components" / "effects" / "HanddrawnAccents.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("HanddrawnHeader.tsx", hdr_src),
        ("HanddrawnDoodle.tsx", ddl_src),
        ("HanddrawnAccents.tsx", acc_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"
        assert "const fps = clamp(rawFps, 1, 120);" in src
        assert "extrapolateLeft: 'clamp'" in src

    assert "safeTitle1.length > 22 ? 56 : 78" in hdr_src
    assert "safeHighlighted.length > 18 ? 52 : 74" in hdr_src
    assert "unicodeBidi: 'plaintext'" in hdr_src

    assert "if (type === 'none') return null;" in ddl_src
    assert "const safeDuration = Math.max(1, finiteOr(durationInFrames, 40));" in ddl_src
    assert "const safeSize = clamp(finiteOr(size, 200), 32, 1200);" in ddl_src

    assert "const safeWidth = clamp(finiteOr(width, 160), 16, 1920);" in acc_src
    assert "const safeHeight = clamp(finiteOr(height, 100), 16, 1920);" in acc_src


def test_k100_parallax_halal_geometry_and_icons_hardening():
    """K-100: ParallaxAtmosphereLayer, HalalSilhouetteRig ve Icons Hanefi figursiz & NaN kilidi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    par_src = (root / "src" / "components" / "effects" / "ParallaxAtmosphereLayer.tsx").read_text(encoding="utf-8")
    rig_src = (root / "src" / "components" / "effects" / "HalalSilhouetteRig.tsx").read_text(encoding="utf-8")
    ico_src = (root / "src" / "components" / "Icons.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("ParallaxAtmosphereLayer.tsx", par_src),
        ("HalalSilhouetteRig.tsx", rig_src),
        ("Icons.tsx", ico_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"

    assert "compWidth = Math.max(1, finiteOr(rawCfg.width, 1080));" in par_src
    assert "safeZoomSpeed = clamp(finiteOr(zoomSpeed, 0.06), -0.5, 0.8);" in par_src
    assert "const signX = panDirection === 'left' ? -1 : panDirection === 'right' ? 1 : 0;" in par_src
    assert "extrapolateLeft: 'clamp'" in par_src

    assert "getSacredGeometryContent" in rig_src
    assert "getSilhouetteContent" not in rig_src
    for forbidden_rig_term in ("Torso & Head", "Raised Hands", "Head grounded", "Striding Legs"):
        assert forbidden_rig_term not in rig_src

    assert "toLocaleLowerCase('tr-TR')" in ico_src
    assert "rawName === 'human' || rawName === 'person' || rawName === 'face'" in ico_src
    assert "Q 50 16 88 50 Q 50 84" not in ico_src
    assert "const safeSize = clamp(finiteOr(size, 64), 8, 1024);" in ico_src


def test_k101_tefekkur_master_template_hardening():
    """K-101: TefekkurVideo.tsx Hanefi figursiz kilidi, NaN/sifir-sure ve SFX/altyazi sertlestirmesi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")

    assert contains_forbidden_figurative_terms(tv_src) is None, "TefekkurVideo.tsx Hanefi ihlali!"
    assert "textTransform: 'uppercase'" not in tv_src
    assert 'textTransform: "uppercase"' not in tv_src
    for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
        assert bad_seq not in tv_src, f"TefekkurVideo.tsx mojibake kalintisi: {bad_seq!r}"

    for marker in (
        "export const HANEFI_NON_FIGURATIVE_LOCK = true as const;",
        "export function sanitizeWordTimings(rawWords: unknown): WordTiming[]",
        "export function resolveSafeStaticAudioPath(rawPath: unknown): string | null",
        "const hanefiNonFigurativeLocked = HANEFI_NON_FIGURATIVE_LOCK;",
        "const hasMasterSfxBed = Boolean(hanefiNonFigurativeLocked && enableSfx && resolvedCinemaSfxBed);",
        "const safeSceneDurFrames = Math.max(",
        "const textExitEnd = Math.max(12, safeSceneDurFrames);",
        "return clampFinite(rawSfxEnv * sfxMixMul, 0, 0, 0.6);",
        'overflowWrap: "anywhere"',
        'unicodeBidi: "plaintext"',
    ):
        assert marker in tv_src, f"TefekkurVideo.tsx K-101 sertlestirme kilidi eksik: {marker}"

    save_cnt = tv_src.count("ctx.save(")
    restore_cnt = tv_src.count("ctx.restore(")
    assert save_cnt >= 84 and save_cnt == restore_cnt, (
        f"TefekkurVideo.tsx ctx.save/restore dengesi bozuldu: {save_cnt} != {restore_cnt}"
    )
    assert "<Img" not in tv_src and "props.useCharacter" not in tv_src


def test_k102_canvas_story_demos_hardening():
    """K-102: canvas-story-demo sablonlari Hanefi figursiz kilidi, save/restore dengesi ve medya/NaN guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    demo_dir = root / "src" / "canvas-story-demo"
    cs_src = (demo_dir / "CanvasStoryVideo.tsx").read_text(encoding="utf-8")
    gd_src = (demo_dir / "GunesDogmadigindaCanvas.tsx").read_text(encoding="utf-8")
    mb_src = (demo_dir / "MedineBatanGunesCanvas.tsx").read_text(encoding="utf-8")

    for name, src in (
        ("CanvasStoryVideo.tsx", cs_src),
        ("GunesDogmadigindaCanvas.tsx", gd_src),
        ("MedineBatanGunesCanvas.tsx", mb_src),
    ):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "ClayHumanoid" not in src, f"Yasak ClayHumanoid kalintisi: {name}"
        assert "textTransform: 'uppercase'" not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        assert 'textTransform: "uppercase"' not in src, f"CSS uppercase Turkce I/i bozar: {name}"
        assert "export const HANEFI_NON_FIGURATIVE_LOCK = true as const;" in src, f"Kilit eksik: {name}"
        sc = src.count("ctx.save(")
        rc = src.count("ctx.restore(")
        assert sc > 0 and sc == rc, f"ctx.save/restore dengesiz ({name}): {sc} != {rc}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"

    assert "toLocaleUpperCase('tr-TR')" in cs_src
    assert "unicodeBidi: 'plaintext'" in cs_src
    assert "<img" not in gd_src and "props.useCharacter" not in gd_src
    assert "toLocaleUpperCase('tr-TR')" in gd_src
    assert "function resolveAssetUrl(url: unknown): string | null" in gd_src
    assert "function resolveAssetUrl(url: unknown): string | null" in mb_src
    assert "Number.isFinite(_rawLast)" in mb_src


def test_k103_hud112_and_olum_son_mu_hardening():
    """K-103: hud-112/Video.tsx ve olum-son-mu/Video.tsx Hanefi kilidi, NaN/FPS, RTL ve medya guvenligi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    hud_src = (root / "src" / "hud-112" / "Video.tsx").read_text(encoding="utf-8")
    osm_src = (root / "src" / "olum-son-mu" / "Video.tsx").read_text(encoding="utf-8")

    for name, src in (("hud-112/Video.tsx", hud_src), ("olum-son-mu/Video.tsx", osm_src)):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert "export const HANEFI_NON_FIGURATIVE_LOCK = true as const;" in src
        assert "function resolveSafeStaticMediaPath(rawPath: unknown): string | null" in src
        assert "const safeSure = Math.max(0.05, finiteOr(sure, 0.8));" in src
        assert "const safeFps = clamp(finiteOr(rawFps, FPS), 1, 120);" in src
        assert "unicodeBidi: 'plaintext'" in src
        assert "overflowWrap: 'anywhere'" in src
        assert "ClayHumanoid" not in src and "<img" not in src and "<Img" not in src
        assert "textTransform: 'uppercase'" not in src
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"

    assert 'direction="rtl"' in hud_src and 'unicodeBidi="plaintext"' in hud_src
    assert "export const sureKare = Math.max(90," in hud_src
    assert "const safeCount = clamp(Math.floor(finiteOr(count, 28)), 0, 200);" in osm_src
    assert "export const sure = Math.max(90," in osm_src


def test_k104_web_studio_hanefi_and_voice_locks():
    """K-104: web/server.py ve web/index.html Hanefi figursiz kilidi, melodisiz SFX ve #0069 korumasi."""
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    srv_src = (root / "web" / "server.py").read_text(encoding="utf-8")
    ui_src = (root / "web" / "index.html").read_text(encoding="utf-8")

    for name, src in (("web/server.py", srv_src), ("web/index.html", ui_src)):
        assert contains_forbidden_figurative_terms(src) is None, f"Hanefi ihlali: {name}"
        assert ".toUpperCase(" not in src, f"Locale-bagimsiz toUpperCase bulundu: {name}"
        for bad_seq in ("\u00c4\u00b0", "\u00c3\u00bc", "\u00c5\u009e", "\u0153H"):
            assert bad_seq not in src, f"Mojibake kalintisi ({bad_seq!r}): {name}"

    assert 'CURRENT_VOICE = "0069"' in srv_src
    assert '"hanefi_locked": True' in srv_src
    assert "allow_melodic: bool = False" in srv_src
    assert "appSettings.use_character = false;" in ui_src
    assert "appSettings.character_image_url = null;" in ui_src
    assert "FİGÜRSÜZ KİLİT" in ui_src
    assert "Karakter kullanımı AÇILDI" not in ui_src


def test_turso_primary_rich_verse_retrieval_and_fallback(monkeypatch):
    """Turso Kur'an veritabanindan kelime-kelime, kok, sayfa/cuz ve meâl cekimi + cevrimdisi yedek."""
    import json
    import io
    import core.quran_verse_service as qvs

    qvs.lookup_verse.cache_clear()
    monkeypatch.setenv("QURAN_TURSO_URL", "libsql://example-db.turso.io")
    monkeypatch.setenv("QURAN_TURSO_TOKEN", "ro-token-test")
    monkeypatch.delenv("NEXUS_OFFLINE_QURAN", raising=False)

    fake_payload = {
        "results": [
            {
                "response": {
                    "result": {
                        "rows": [
                            [
                                {"type": "text", "value": "قُلْ"},
                                {"type": "text", "value": "de ki"},
                                {"type": "text", "value": "قول"},
                                {"type": "text", "value": "قَالَ"},
                                {"type": "text", "value": "Fiil"},
                                {"type": "integer", "value": "464"},
                                {"type": "integer", "value": "24"},
                                {"type": "text", "value": "قُلْ"},
                            ],
                            [
                                {"type": "text", "value": "يَا عِبَادِيَ"},
                                {"type": "text", "value": "EY/HEY/AH kullarım"},
                                {"type": "text", "value": "عبد"},
                                {"type": "text", "value": "عَبْد"},
                                {"type": "text", "value": "İsim"},
                                {"type": "integer", "value": "464"},
                                {"type": "integer", "value": "24"},
                                {"type": "text", "value": "يَ<tajweed class=madda_normal>ـٰ</tajweed>عِبَادِىَ"},
                            ],
                            [
                                {"type": "text", "value": "اللّٰهِ"},
                                {"type": "text", "value": "Allah''ın"},
                                {"type": "text", "value": "اله"},
                                {"type": "text", "value": "ٱللَّه"},
                                {"type": "text", "value": "Özel İsim"},
                                {"type": "integer", "value": "464"},
                                {"type": "integer", "value": "24"},
                                {"type": "text", "value": "ٱللَّهِ"},
                            ],
                        ]
                    }
                }
            },
            {
                "response": {
                    "result": {
                        "rows": [
                            [
                                {"type": "text", "value": "tr-vakfi"},
                                {"type": "text", "value": "De ki: Ey kendi nefisleri aleyhine haddi aşan kullarım!"},
                            ],
                            [
                                {"type": "text", "value": "tr-diyanet-yeni"},
                                {"type": "text", "value": "De ki: Ey kendilerinin aleyhine aşırı giden kullarım!"},
                            ],
                            [
                                {"type": "text", "value": "tr-hayrat"},
                                {"type": "text", "value": "De ki: Ey nefisleri aleyhine israf eden kullarım!"},
                            ],
                            [
                                {"type": "text", "value": "tr-bilmen"},
                                {"type": "text", "value": "De ki: Ey nefisleri üzerine israfta bulunmuş kullarım!"},
                            ],
                            [
                                {"type": "text", "value": "tr-ates"},
                                {"type": "text", "value": "De ki: Ey nefislerine karşı aşırı giden kullarım!"},
                            ],
                            [
                                {"type": "text", "value": "tr-elmalili"},
                                {"type": "text", "value": "Elmalılı meâl örneği"},
                            ],
                        ]
                    }
                }
            },
            {
                "response": {
                    "result": {
                        "rows": []
                    }
                }
            },
        ]
    }

    class _FakeResp:
        def __init__(self, body_bytes: bytes):
            self._bio = io.BytesIO(body_bytes)

        def read(self):
            return self._bio.read()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        qvs.urllib.request,
        "urlopen",
        lambda req, timeout=4.0: _FakeResp(json.dumps(fake_payload).encode("utf-8")),
    )

    verse = qvs.lookup_verse(39, 53)
    assert verse is not None
    assert verse["sourceEngine"] == "turso_libsql"
    assert verse["ayetId"] == "039053"
    assert verse["mushafPage"] == 464
    assert verse["juzNo"] == 24
    assert verse["arabicWords"][1]["turkce"] == "Ey kullarım"
    assert verse["arabicWords"][1]["kok"] == "عبد"
    assert verse["arabicWords"][2]["turkce"] == "Allah'ın"
    assert verse["primaryMealKey"] == "diyanet_vakfi"
    assert "haddi aşan" in verse["primaryMeal"]
    for mk in ("diyanet_vakfi", "kuran_yolu", "hayrat_nesriyat", "omer_nasuhi", "suleyman_ates", "elmalili"):
        assert mk in verse["mealler"]
    mealler_res = qvs.fetch_mealler_from_turso(39, 53, preferred="kuran_yolu")
    assert mealler_res is not None and mealler_res["primaryMealKey"] == "kuran_yolu"
    assert qvs.parse_verse_ref("Allah'ın rahmetinden asla ümit kesmeyin.") == (39, 53)

    # Çevrimdışı modda yerel yedek devreye girmeli (Fâtiha 1:1 / Nâs 114:1)
    qvs.lookup_verse.cache_clear()
    monkeypatch.setenv("NEXUS_OFFLINE_QURAN", "1")
    offline_nas = qvs.lookup_verse(114, 1)
    assert offline_nas is not None
    assert offline_nas["sourceEngine"] in ("local_fihrist", "local_csv", "builtin")
    qvs.lookup_verse.cache_clear()


def test_zakirun_default_font_and_ayet_end_rosette():
    """Zakirun-Regular.ttf varsayilan Arapca font kilidi ve gorsel Ayet Sonu Gulu bileseni."""
    import hashlib
    from pathlib import Path
    from core.katalog_service import contains_forbidden_figurative_terms

    root = Path(__file__).resolve().parent.parent
    z_reg = root / "public" / "fonts" / "Zakirun-Regular.ttf"
    z_main = root / "public" / "fonts" / "Zakirun.ttf"
    assert z_reg.is_file() and z_main.is_file()
    assert hashlib.sha256(z_reg.read_bytes()).hexdigest() == hashlib.sha256(z_main.read_bytes()).hexdigest()

    rosette_src = (root / "src" / "components" / "AyetEndRosette.tsx").read_text(encoding="utf-8")
    fonts_src = (root / "src" / "fonts.ts").read_text(encoding="utf-8")
    root_src = (root / "src" / "Root.tsx").read_text(encoding="utf-8")
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    tme_src = (root / "src" / "templates" / "animations" / "textMotionEngines.tsx").read_text(encoding="utf-8")

    assert contains_forbidden_figurative_terms(rosette_src) is None
    assert "export const AyetEndRosette" in rosette_src
    assert "export function drawAyetEndRosette2D" in rosette_src
    assert "strokeDasharray=\"2.2 4.1\"" in rosette_src
    assert "ZAKIRUN_ARABIC_FONT" in fonts_src and "'Zakirun', 'Zakirun-Regular'" in fonts_src
    assert "fonts/Zakirun-Regular.ttf" in root_src and "fonts/Zakirun-Regular.ttf" in tv_src
    assert "ZAKIRUN_ARABIC_FONT" in tv_src and "<AyetEndRosette" in tv_src
    assert "ZAKIRUN_ARABIC_FONT" in tme_src and "<AyetEndRosette" in tme_src
    assert "'Amiri', 'Scheherazade New'" not in tv_src
    assert '"Amiri", "Scheherazade New"' not in tme_src


def test_phrase_grouped_tts_splitting_stitching_and_exact_sentence_alignment(tmp_path, monkeypatch):
    """Cümle/nefes grubu bazlı (5–10 kelime) TTS bölme, 24 kHz kayıpsız WAV birleştirme ve sahne kilidi."""
    import json
    import wave
    from pathlib import Path
    import numpy as np
    import core.voice_pipeline as vp
    from core.orchestrator import build_scene_specs

    # 1. Kısa cümle bölünmez; uzun âyet cümlesi yalnızca doğal duraktan (`:`) bölünür (`57.` bozulmaz)
    short_line = "Bir gün... saatler senin için duracak."
    assert vp.split_line_into_tts_phrases(short_line) == [short_line]

    long_ayah = "Ankebût Sûresi 57. âyette Rabbimiz buyurur: Her can ölümü tadacaktır, sonunda Bize döndürüleceksiniz."
    parts = vp.split_line_into_tts_phrases(long_ayah)
    assert len(parts) == 2
    assert parts[0] == "Ankebût Sûresi 57. âyette Rabbimiz buyurur:"
    assert parts[1] == "Her can ölümü tadacaktır, sonunda Bize döndürüleceksiniz."
    assert all(3 <= len(p.split()) <= 10 for p in parts)

    # 1B. Bütünlüklü anlatı bloğu gruplaması (<=50 kelime = 1 pürüzsüz blok; 60 sn / ~90 kelime = 2 dengeli blok)
    asr_6 = [
        "Ömür, avuçlarımızdan sessizce süzülen bir kumdur.",
        "Asr Sûresi 1. âyette Rabbimiz zamana yemin eder.",
        "Asr Sûresi 2. âyet hakikati bildirir: İnsan gerçekten ziyan içindedir.",
        "Gaflete dalan kalp, eşsiz sermayesini tüketir.",
        "Asr Sûresi 3. âyet kurtuluşu müjdeler: İman, salih amel, hak ve sabır.",
        "Geçen her ân, ya şahidimiz ya kaybımızdır.",
    ]
    blocks_30s = vp.group_lines_into_coherent_blocks(asr_6)
    assert len(blocks_30s) == 1 and blocks_30s[0]["word_count"] == 49

    long_12 = asr_6 + asr_6  # 98 kelime (~60 sn) -> 2 dengeli blok (49w + 49w)
    blocks_60s = vp.group_lines_into_coherent_blocks(long_12)
    assert len(blocks_60s) == 2
    assert blocks_60s[0]["word_count"] == 49 and blocks_60s[1]["word_count"] == 49
    assert [e["line_idx"] for e in blocks_60s[0]["line_entries"]] == [0, 1, 2, 3, 4, 5]
    assert [e["line_idx"] for e in blocks_60s[1]["line_entries"]] == [6, 7, 8, 9, 10, 11]

    # 1C. Bloklar arası şeffaf akustik EQ & RMS eşitlemesi (varsayılan pitch_ratio=1.0 -> sıfır rubberband metalikliği!)
    sr_h = 24000
    t_h = np.linspace(0.0, 1.2, int(sr_h * 1.2), endpoint=False, dtype=np.float32)
    b0 = (0.18 * np.sin(2 * np.pi * 114.0 * t_h) + 0.09 * np.sin(2 * np.pi * 228.0 * t_h) + 0.04 * np.sin(2 * np.pi * 342.0 * t_h)).astype(np.float32)
    b1 = (0.11 * np.sin(2 * np.pi * 116.0 * t_h) + 0.06 * np.sin(2 * np.pi * 232.0 * t_h) + 0.05 * np.sin(2 * np.pi * 1800.0 * t_h)).astype(np.float32)
    _harm_pcms, h_rep = vp.harmonize_audio_blocks_acoustics([b0, b1], sr=sr_h, target_pitch_hz=112.0)
    assert len(_harm_pcms) == 2
    assert h_rep["applied"] is True
    assert all(adj["pitch_ratio"] == 1.0 for adj in h_rep["adjustments"])
    rms_after_0 = h_rep["after"][0]["active_rms_db"]
    rms_after_1 = h_rep["after"][1]["active_rms_db"]
    assert abs(rms_after_0 - rms_after_1) <= 0.6, f"RMS eşitleme yetersiz: {rms_after_0} vs {rms_after_1}"

    # 1D. Doğal sıcak oda nefesi (room-tone) — ek yerinde mutlak dijital sıfır vakumu bırakmamalı
    rt = vp._generate_warm_room_tone(int(sr_h * 0.4), sr=sr_h, level_db=-60.0)
    rt_rms_db = 20.0 * float(np.log10(max(1e-12, float(np.sqrt(np.mean(rt * rt))))))
    assert -63.0 <= rt_rms_db <= -57.0 and float(np.max(np.abs(rt))) < 0.01

    # 2. 10 ms fade + aşırı ölü sessizlik kırpma + 24 kHz kayıpsız birleştirme + per-block & per-phrase hizalama
    calls = []

    def _fake_synth(text, target_wav, voice_meta, label="", max_retries=3, timeout_sec=None, write_info_json=False):
        calls.append(text)
        sr = 24000
        # Başta 0.25s sessizlik + 1.0s 118 Hz harmonik ses + sonda 0.25s sessizlik -> kırpma + akustik ölçüm test edilir
        t = np.linspace(0.0, 1.0, sr, endpoint=False, dtype=np.float32)
        f0 = 115.0 if len(calls) % 2 == 1 else 126.0
        tone = (0.18 * np.sin(2.0 * np.pi * f0 * t) + 0.08 * np.sin(2.0 * np.pi * (2.0 * f0) * t)).astype(np.float32)
        pad = np.zeros(int(sr * 0.25), dtype=np.float32)
        sig = np.concatenate([pad, tone, pad])
        pcm = np.round(sig * 32767.0).astype("<i2")
        Path(target_wav).parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(target_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())
        return {
            "ok": True,
            "endpoint": "/api/v1/automate-tts",
            "wav_path": str(target_wav),
            "wav_bytes": Path(target_wav).stat().st_size,
            "verification_ok": True,
            "recipe_fingerprint": "VA1-D2D65CDC",
            "badge_tag": "100_AYNI_SES_ONAYLI",
            "voice_verification": {
                "verified_exact_match": True,
                "recipe_fingerprint": "VA1-D2D65CDC",
                "expected_locked_recipe": {"target_pitch_hz": 107},
            },
        }

    monkeypatch.setattr(vp, "resolve_voice_from_turso", lambda _id: dict(vp.LOCKED_VOICE_0069_PROFILE))
    monkeypatch.setattr(vp, "_synthesize_chunk_from_site", _fake_synth)
    monkeypatch.setattr(vp, "_get_whisper", lambda: None)

    # 2A. Varsayılan coherent_blocks modu: 12 satır (98 kelime) -> 2 dengeli blok + şeffaf EQ/RMS eşitleme + tam 12 satır hizalama
    res_blk = vp.synthesize_and_align(long_12, str(tmp_path / "proj_blk"), voice_id="0069", phrase_mode=True, max_workers=1)
    assert res_blk["tts_mode"] == "coherent_blocks"
    assert res_blk["phrase_count"] == 2
    assert len(calls) == 2
    assert res_blk["verification_ok"] is True
    assert res_blk["acoustic_harmonization"]["applied"] is True
    words_blk = json.loads(Path(res_blk["kelimeler_path"]).read_text(encoding="utf-8"))
    assert sorted({w["c"] for w in words_blk}) == list(range(12))
    assert len(res_blk["line_timings"]) == 12

    # 2B. İsteğe bağlı per_phrase modu geriye dönük uyumluluğu
    calls.clear()
    test_lines = [short_line, long_ayah, "Rabbim... bizleri huzuruna imanla varan kullarından eyle."]
    res = vp.synthesize_and_align(
        test_lines,
        str(tmp_path / "proj"),
        voice_id="0069",
        phrase_mode=True,
        grouping_mode="per_phrase",
        max_workers=2,
    )

    assert res["tts_mode"] == "phrase_grouped"
    assert res["phrase_count"] == 4  # 1 + 2 + 1
    assert len(calls) == 4
    assert res["verification_ok"] is True
    assert res["recipe_fingerprint"] == "VA1-D2D65CDC"
    assert res["badge_tag"] == "100_AYNI_SES_ONAYLI"
    assert Path(res["audio_path"]).is_file()
    assert Path(res["verified_wav_path"]).is_file()
    assert Path(res["verified_info_json_path"]).is_file()
    # Baş/son 0.25s ölü sessizlikler kırpılmış olmalı (4 x ~1.065s + pauses ≈ 5.5s, 4 x 1.5s + pauses > 7.2s olmamalı)
    assert 4.5 <= res["duration_seconds"] <= 6.5

    words = json.loads(Path(res["kelimeler_path"]).read_text(encoding="utf-8"))
    assert [w["c"] for w in words[: len(short_line.split())]] == [0] * len(short_line.split())
    assert sorted({w["c"] for w in words}) == [0, 1, 2]
    assert len(res["line_timings"]) == 3

    # 3. 15 tam cümleli >60.5 sn videoda build_scene_specs cümle ortasından kesmeden 15 sahneyi korumalı
    lines_15 = [f"Test sahnesi numara {i + 1} kalbe sükûnet verir." for i in range(15)]
    lines_15[5] = long_ayah
    synth_words = []
    cur_t = 0.0
    for ci, ln in enumerate(lines_15):
        toks = ln.split()
        step = 4.1 / len(toks)
        for tok in toks:
            synth_words.append({"w": tok, "s": round(cur_t, 3), "e": round(cur_t + step * 0.88, 3), "c": ci})
            cur_t += step
        cur_t += 0.30
    specs = build_scene_specs(
        lines_15,
        project_slug="phrase-lock-15-scenes",
        title="Her Can Ölümü Tadacaktır · Ankebût 57",
        words=synth_words,
        duration=round(cur_t, 2),
        persist_registry=False,
    )
    assert len(specs) == 15
    assert specs[5]["isQuote"] is True and specs[5]["quoteType"] == "verse" and specs[5]["ayahNo"] == 57


def test_sparse_cinema_sfx_never_plays_continuously(tmp_path):
    """Arka plan SFX sesleri video boyunca aralıksız çalmaz; yalnızca doğru yerde ve zamanda nefes alır."""
    from core.orchestrator import build_scene_specs
    from core.sfx_mixer_service import build_3layer_mix_plan, render_3layer_master_sfx_wav

    lines = [
        "Ömür, avuçlarımızdan sessizce süzülen bir kumdur.",
        "Asr Sûresi 1. âyette Rabbimiz zamana yemin eder.",
        "Asr Sûresi 2. âyet hakikati bildirir: İnsan gerçekten ziyan içindedir.",
        "Gaflete dalan kalp, eşsiz sermayesini tüketir.",
        "Asr Sûresi 3. âyet kurtuluşu müjdeler: İman, salih amel, hak ve sabır.",
        "Geçen her ân, ya şahidimiz ya kaybımızdır.",
    ]
    words = []
    t = 0.25
    for ci, ln in enumerate(lines):
        toks = ln.split()
        step = 4.6 / max(1, len(toks))
        for tok in toks:
            words.append({"w": tok, "s": round(t, 3), "e": round(t + step * 0.85, 3), "c": ci})
            t += step
        t += 0.65
    dur = round(t + 0.5, 2)

    specs = build_scene_specs(
        lines,
        project_slug="sparse-sfx-test",
        title="Asr Sûresi",
        words=words,
        duration=dur,
        persist_registry=False,
    )
    plan = build_3layer_mix_plan(specs, title="Asr Sûresi", non_melodic_only=True)
    assert plan["nonMelodicVerified"] is True
    # 6 sahnede yalnızca açılış + kapanış atmosfer adacığı (orta gövde saf sessizlik)
    assert len(plan["bedSegments"]) == 2
    assert len(plan["gecisCues"]) <= 4
    assert len(plan["vurguCues"]) <= 3
    assert all(c["maxDurSec"] <= 1.3 for c in plan["gecisCues"])
    assert all(c["maxDurSec"] <= 1.7 for c in plan["vurguCues"])

    out_wav = tmp_path / "sparse_cinema_sfx.wav"
    res = render_3layer_master_sfx_wav(
        specs,
        words=words,
        total_duration_sec=dur,
        output_wav_path=str(out_wav),
        title="Asr Sûresi",
        non_melodic_only=True,
    )
    assert res["ok"] is True
    m = res["metrics"]
    assert m["bedCoverageRatio"] <= 0.45
    assert m["sfxActiveCoverageRatio"] <= 0.50
    assert m["measuredSpeechDuckingDb"] is not None and m["measuredSpeechDuckingDb"] <= -8.0


