"""
Sinema Yönetmeni, Semantik Sahne Bestecisi, 3-Perdeli Renk Yayı ve Kamera/Geçiş Koreografisi Testleri
(Yükseltme #105, #106, #107 doğrulaması)
"""

from core.orchestrator import (
    _generate_unique_palette,
    _select_cinematic_camera,
    _select_cinematic_particles,
    build_scene_specs,
)
from core.scene_composer import compose_scene_plan, extract_tags


def test_tag_keywords_extract_rich_tefsir_and_siyer_tags():
    tags_safa = extract_tags("Mekke şafağında Safâ ile Merve arasında Kâbe'ye yönelerek sa'y edilir.")
    assert {"mekke", "safa", "merve", "kaaba", "hajj", "dawn"}.issubset(tags_safa)

    tags_tawbah = extract_tags("Tevbe edenler, hallerini ıslah edip hakikati beyan edenler rahmete kavuşur.")
    assert {"repentance", "truth", "mercy"}.issubset(tags_tawbah)

    tags_sabr = extract_tags("Sabır ve namazla yardım dileyenlere şükür ve cennet müjdesi vardır.")
    assert {"patience", "prayer", "gratitude", "paradise", "hope"}.issubset(tags_sabr)


def test_scene_composer_picks_semantic_elmalili_scenes_and_emotional_transitions():
    segments = [
        {"start": 0.0, "end": 4.0, "text": "Mekke şafağında Safâ ile Merve tepeleri arasında Kâbe ufku görünür.", "words": []},
        {"start": 4.0, "end": 8.0, "text": "Bakara Sûresi 160: Ancak tövbe edip ıslah olanları Allah bağışlar.", "words": []},
        {"start": 8.0, "end": 12.0, "text": "Peki kalbin neden hâlâ bu karanlık vesveseden korkuyor?", "words": []},
        {"start": 12.0, "end": 16.0, "text": "Sabır ve şükürle Rabbinin rahmet şafağına kavuş.", "words": []},
    ]
    seg_quotes = [
        {"isQuote": False},
        {"isQuote": True, "quoteType": "verse", "quoteSource": "BAKARA SÛRESİ · 160"},
        {"isQuote": False},
        {"isQuote": False},
    ]
    plan = compose_scene_plan(segments, seg_quotes, {})
    assert len(plan) == 4
    # 1. sahne açılış crossfade ve Safâ-Merve / Mekke temalı 6 katmanlı sahne seçmeli
    assert plan[0]["transition"] == "crossfade"
    assert plan[0]["editorRole"] == "HOOK_OPENING"
    assert plan[0]["background"]["skill"]["id"].startswith("bg_elmalili_")
    # 2. sahne kutsal âyet geçişi sinematik mihrab/altın/yıldız havuzundan olmalı
    assert plan[1]["editorRole"] == "SACRED_QUOTE"
    assert plan[1]["transition"] in {
        "mihrab_arch_reveal", "flash_gold", "octagram_iris", "shimmer_dissolve", "flash_white_nur", "iris_open"
    }
    # 3. sahne soru gerilimi geçişi
    assert plan[2]["editorRole"] == "QUESTION_TENSION"
    assert plan[2]["transition"] in {"vignette_bloom", "blur_in", "depth_drop", "iris_close_reopen", "ink_bleed_reveal"}
    # 4. sahne final mührü
    assert plan[3]["editorRole"] == "FINALE_SEAL"
    assert plan[3]["transition"] in {"flash_white_nur", "flash_gold", "shimmer_dissolve", "vignette_bloom", "crossfade"}


def test_orchestrator_cinematic_camera_never_shakes_sacred_quote():
    for seed in range(100, 125):
        cam = _select_cinematic_camera("SACRED_QUOTE", 2, 10, seed, [], "Bakara Sûresi 156")
        assert cam in {"contemplative_still_breathe", "macro_creep_in", "dolly_push_breathe", "zoom_in"}
        assert cam != "micro_shake_impact"


def test_orchestrator_3act_palette_and_particles_integration():
    used = set()
    p1 = _generate_unique_palette("Gece sessizliğinde tefekkür başlar.", 12345, used, 0, 10, "HOOK_OPENING")
    p2 = _generate_unique_palette("Bakara Sûresi âyeti gönlü aydınlatır.", 12346, used, 4, 10, "SACRED_QUOTE")
    p3 = _generate_unique_palette("Sabah şafağında rahmet kapısı açılır.", 12347, used, 9, 10, "FINALE_SEAL")
    assert len(p1) == 5 and len(p2) == 5 and len(p3) == 5
    assert p1 != p2 and p2 != p3

    pm = _select_cinematic_particles("KOZMOS", ["cosmos", "night"], "DEEP_CONTEMPLATION", 1, 77, [])
    assert isinstance(pm, str) and len(pm) > 0

    specs = build_scene_specs(
        [
            "Yıl 571, Mekke ufuklarında büyük bir şafak doğuyordu.",
            "Bakara Sûresi 158: Safâ ile Merve Allah'ın nişânelerindendir.",
            "Sabırla yürüyen kalpler sonunda rahmet şafağına erer.",
        ],
        project_slug="test-cinema-arc",
        title="Mekke Şafağı ve Safâ Merve",
    )
    assert len(specs) == 3
    assert all(len(s["palette"]) == 5 for s in specs)
    assert specs[1]["cameraMode"] != "micro_shake_impact"


def test_tefsir_cinema_catalog_api_search():
    from fastapi.testclient import TestClient
    from web.server import app

    client = TestClient(app)
    res = client.get("/api/tefsir/cinema-catalog?q=merve&limit=10")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert body["total_elmalili_scenes"] >= 165
    assert any(s["id"] == "bg_elmalili_002_158_safa_merve_seair_seven_shavt_corridor" for s in body["scenes"])


def test_vision_critic_returns_cinematic_metrics():
    import numpy as np
    from core.vision_critic import evaluate_tiles

    tiles = []
    for k in range(48):
        img = np.zeros((64, 36), dtype=np.uint8)
        img[:, :] = (20 + (k * 3) % 80)
        img[10:40, 5:30] = (140 + (k * 5) % 90)
        tiles.append(img)
    res = evaluate_tiles(tiles)
    assert res["score"] >= 90
    assert "metrics" in res
    assert res["metrics"]["cinematic_grade"] in {"SİNEMA USTASI", "YÜKSEK KALİTE"}
    assert res["metrics"]["motion_index"] >= 3.0


def test_visual_catalog_has_zero_orphaned_background_categories():
    from core.scene_skills_library import get_skills_catalog_summary
    from core.visual_skills_library import BACKGROUND_CATEGORIES, BACKGROUND_SKILLS, visual_catalog

    defined_cats = {c["id"] for c in BACKGROUND_CATEGORIES}
    used_cats = {s["category"] for s in BACKGROUND_SKILLS}
    assert used_cats.issubset(defined_cats), f"Tanımsız kategoriler: {used_cats - defined_cats}"

    vc = visual_catalog()
    grouped_total = sum(c["count"] for c in vc["background_categories"])
    assert grouped_total == len(BACKGROUND_SKILLS)
    assert vc["total_elmalili_scenes"] >= 170

    summary = get_skills_catalog_summary()
    assert summary["total_elmalili_scenes"] == vc["total_elmalili_scenes"]


def test_quran_verse_service_matches_bakara_phrases_and_enriches():
    from core.quran_verse_service import enrich_scene_quote, parse_verse_ref

    assert parse_verse_ref("Sabır ve namazla yardım dileyin; Allah sabredenlerle beraberdir.") == (2, 153)
    assert parse_verse_ref("Safâ ile Merve Allah'ın nişânelerindendir.") == (2, 158)
    assert parse_verse_ref("İman edenler ise en çok Allah'ı severler.") == (2, 165)
    assert parse_verse_ref("Yüzlerinizi doğuya ve batıya çevirmeniz erdemlilik değildir.") == (2, 177)
    assert parse_verse_ref("Öldürülenler hakkında kısas size gerekli kılındı.") == (2, 178)

    enriched = enrich_scene_quote(
        {"isQuote": True, "quoteType": "verse", "quoteSource": ""},
        "Safâ ile Merve Allah'ın nişânelerindendir.",
    )
    assert enriched.get("surahNo") == 2 and enriched.get("ayahNo") == 158
    assert str(enriched.get("suggestedBg", "")).startswith("bg_elmalili_002_158_")
    enriched_birr = enrich_scene_quote(
        {"isQuote": True, "quoteType": "verse", "quoteSource": ""},
        "Yüzlerinizi doğuya ve batıya çevirmeniz erdemlilik değildir.",
    )
    assert str(enriched_birr.get("suggestedBg", "")).startswith("bg_elmalili_002_177_")


def test_narration_styles_use_valid_camera_and_particle_ids():
    from core.narration_styles_library import NARRATION_STYLES
    from core.visual_skills_library import CAMERA_MODES, PARTICLE_MODES

    cam_set = set(CAMERA_MODES)
    part_set = set(PARTICLE_MODES)
    for st in NARRATION_STYLES:
        pref_cams = st.get("preferred_camera_modes") or []
        pref_parts = st.get("preferred_particle_modes") or []
        assert pref_cams and all(c in cam_set for c in pref_cams), f"Geçersiz kamera ID: {st['id']} -> {pref_cams}"
        assert pref_parts and all(p in part_set for p in pref_parts), f"Geçersiz parçacık ID: {st['id']} -> {pref_parts}"


def test_acoustic_sfx_choreography_valid_and_role_diverse():
    from pathlib import Path
    from core.orchestrator import _select_scene_sfx

    public_dir = Path(__file__).resolve().parent.parent / "public"
    hook_sfx = _select_scene_sfx(
        "HOOK_OPENING",
        {"engine": "kinetic_focus", "category": "VURGU"},
        {"category": "KOZMOS"},
        {"isQuote": False},
        "fade_black",
        scene_index=0,
        total_scenes=6,
        scene_seed=11,
    )
    quote_sfx = _select_scene_sfx(
        "SACRED_QUOTE",
        {"engine": "ayet_window", "category": "KUTSAL_PENCERE"},
        {"category": "NUR"},
        {"isQuote": True},
        "cross_dissolve",
        scene_index=1,
        total_scenes=6,
        scene_seed=23,
        prev_sfx=hook_sfx,
    )
    mushaf_sfx = _select_scene_sfx(
        "DEEP_CONTEMPLATION",
        {"engine": "ayet_mushaf_kelime", "category": "HAT_KALIGRAFI"},
        {"category": "TARIH"},
        {"isQuote": False},
        "cross_dissolve",
        scene_index=2,
        total_scenes=6,
        scene_seed=37,
        prev_sfx=quote_sfx,
    )
    finale_sfx = _select_scene_sfx(
        "FINALE_SEAL",
        {"engine": "clean_minimal", "category": "ALT_YAZI"},
        {"category": "NUR"},
        {"isQuote": False},
        "fade_black",
        scene_index=5,
        total_scenes=6,
        scene_seed=51,
        prev_sfx=mushaf_sfx,
    )
    chosen = [hook_sfx, quote_sfx, mushaf_sfx, finale_sfx]
    assert all(chosen) and len(set(chosen)) >= 3, f"Roller arası SFX çeşitliliği yetersiz: {chosen}"
    for sfx_rel in chosen:
        assert (public_dir / sfx_rel).is_file(), f"Eksik SFX dosyası: {sfx_rel}"


def test_ambient_music_track_selection_valid():
    from pathlib import Path
    from core.orchestrator import _select_ambient_music_file

    public_dir = Path(__file__).resolve().parent.parent / "public"
    epic = _select_ambient_music_file({"id": "epos_siyer", "name": "Destansı Siyer"}, "Mekke Fethi", ["Kutlu geceydi"])
    mystic = _select_ambient_music_file({"id": "tefekkur", "name": "Derin Tefekkür"}, "Kalp Sükûnu", ["Sessizce düşün"])
    doc = _select_ambient_music_file({"id": "tarih_belgesel", "name": "Tarihî Belgesel"}, "İlim Meclisi", ["İbretle bak"])
    assert epic == "sfx/ambient_epic_cinematic.wav"
    assert mystic == "sfx/ambient_mystic.wav"
    assert doc == "sfx/ambient_documentary.wav"
    for track in (epic, mystic, doc):
        assert (public_dir / track).is_file(), f"Eksik ambient ses yatağı: {track}"


def test_director_never_picks_powerpoint_slide_transitions():
    from core.scene_composer import _select_emotional_transition

    banned = {
        "flip_3d_x", "flip_3d_y", "horizontal_blinds", "vertical_blinds",
        "elastic_snap_zoom", "diamond_iris", "kaleido_twist_in", "swing_door_left",
    }
    used = set()
    prev = None
    roles = ["DEEP_CONTEMPLATION", "SACRED_QUOTE", "QUESTION_TENSION", "FINALE_SEAL"]
    for idx in range(40):
        tr = _select_emotional_transition(
            scene_index=idx + 1,
            total_scenes=45,
            editor_role=roles[idx % len(roles)],
            tags={"wisdom", "light"},
            used_tr=used,
            prev_tr=prev,
        )
        assert tr not in banned, f"PowerPoint geçişi seçildi: {tr}"
        assert tr != prev
        used.add(tr)
        prev = tr


def test_jcut_breath_preroll_cuts_before_speech_onset():
    from core.scene_composer import smart_editor_segment_scenes

    lines = [
        "İlk sahne tefekkürle başlar burada.",
        "İkinci sahne nefes boşluğunun ardından gelir.",
        "Üçüncü sahne kalpte sükûnetle mühürlenir.",
    ]
    words = [
        {"w": "İlk", "s": 0.1, "e": 0.7, "c": 0},
        {"w": "sahne", "s": 0.8, "e": 1.6, "c": 0},
        {"w": "tefekkürle", "s": 1.7, "e": 2.9, "c": 0},
        {"w": "başlar", "s": 3.0, "e": 3.7, "c": 0},
        {"w": "burada.", "s": 3.75, "e": 4.0, "c": 0},
        # 0.60s nefes boşluğu (4.00 -> 4.60)
        {"w": "İkinci", "s": 4.60, "e": 5.3, "c": 1},
        {"w": "sahne", "s": 5.4, "e": 6.2, "c": 1},
        {"w": "nefes", "s": 6.3, "e": 7.1, "c": 1},
        {"w": "boşluğunun", "s": 7.2, "e": 8.0, "c": 1},
        {"w": "ardından", "s": 8.05, "e": 8.4, "c": 1},
        {"w": "gelir.", "s": 8.45, "e": 8.7, "c": 1},
        # 0.55s nefes boşluğu (8.70 -> 9.25)
        {"w": "Üçüncü", "s": 9.25, "e": 10.0, "c": 2},
        {"w": "sahne", "s": 10.1, "e": 11.2, "c": 2},
        {"w": "kalpte", "s": 11.3, "e": 12.1, "c": 2},
        {"w": "sükûnetle", "s": 12.2, "e": 13.0, "c": 2},
        {"w": "mühürlenir.", "s": 13.05, "e": 13.5, "c": 2},
    ]
    segs = smart_editor_segment_scenes(words, lines, duration=14.0)
    assert len(segs) == 3
    # Sahneler kesintisiz uca uca eklenmeli ve J-Cut kesimi sonraki sözün başlamasından önce gelmeli
    assert segs[0]["end"] == segs[1]["start"] < 4.60
    assert segs[0]["end"] >= 4.00
    assert segs[1]["end"] == segs[2]["start"] < 9.25
    assert segs[1]["end"] >= 8.70
    assert segs[0]["line"] == 0 and segs[1]["line"] == 1 and segs[2]["line"] == 2


def test_hanefi_compliance_no_animal_or_human_figure_cards():
    from core.visual_skills_library import ANIMATION_SKILLS

    banned_terms = ("güvercin", "kelebek", "kuş ", "kuşlar", "kanat çırp", "kanat açıp")
    for anim in ANIMATION_SKILLS:
        blob = f"{anim.get('name', '')} {anim.get('description', '')}".lower()
        for term in banned_terms:
            assert term not in blob, f"Hanefî uyumluluğuna aykırı kart metni ({anim['id']}): {term!r}"


def test_sacred_quote_suggested_bg_locks_exact_elmalili_scene():
    from core.orchestrator import build_scene_specs

    lines = [
        "Günün sessizliğinde tefekkür vakti başlar.",
        "Bakara 2:183 buyurur: Sizden öncekilerin üzerine yazıldığı gibi sayılı günlerde oruç yazıldı.",
        "Sabır ve takva ile gönüller huzura erer.",
    ]
    specs = build_scene_specs(lines, project_slug="test-suggested-bg-lock", title="Oruç ve Takva")
    assert len(specs) == 3
    assert specs[1]["backgroundId"] == "bg_elmalili_002_183_siyam_fecr_to_iftar_hilal_takva"


def test_text_skills_no_stale_ui_or_emoji_artifacts():
    from core.text_skills_library import TEXT_SKILLS

    for tx in TEXT_SKILLS:
        blob = f"{tx.get('name', '')} {tx.get('description', '')}"
        assert "Dinle/Sûreyi Oku" not in blob, f"Eski buton metni: {tx['id']}"
        assert "(▌)" not in blob and "(✒)" not in blob, f"Eski emoji/imleç metni: {tx['id']}"


def test_motor_group_1_no_frosted_box_or_carousel_dots():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tsx = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    src = tsx.read_text(encoding="utf-8")
    start = src.index("// MOTOR GRUBU 1:")
    end = src.index("// MOTOR GRUBU 2:")
    section = src[start:end]

    assert "backdropFilter" not in section
    assert "GÜNÜN ÂYETİ" not in section
    assert "[0, 1, 2].map" not in section
    assert "borderRadius: 999" not in section

    lines = [
        "Gönüller derin bir sükûn içinde Rabbine yönelir.",
        "Kullarım sana beni sorduklarında bilsinler ki şüphesiz ben yakınım, dua edenin duasını kabul ederim.",
        "Rüşd ve hidayet yolu aydınlanır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-qarib-2-186", title="Dua ve Yakınlık")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_186_fe_inni_qarib_dua_icabet_whisper_nur"


def test_opening_title_and_letterbox_no_pill_or_hard_box():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tsx = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    src = tsx.read_text(encoding="utf-8")

    lb_start = src.index("// MOTOR GRUBU 5:")
    lb_end = src.index("// MOTOR GRUBU 6:")
    lb_section = src[lb_start:lb_end]
    assert 'borderBottom: `1.5px solid' not in lb_section
    assert 'borderTop: `1.5px solid' not in lb_section

    title_start = src.index("2. Sinematik Açılış Başlığı")
    title_end = src.index("3. Metin (Text) Skills Katmanı")
    title_section = src[title_start:title_end]
    assert "borderRadius: 999" not in title_section

    lines = [
        "Sahur vaktinin derin sükûneti başlar.",
        "Fecrin beyaz ipi siyah ipinden ayırt edilir hale gelinceye kadar yiyin için, sonra orucu geceye kadar tamamlayın.",
        "Mescidlerde sükûn ve takva hâkimdir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-fecr-2-187", title="Fecr ve İmsak")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_187_haytu_abyad_fecri_sadik_hudud_itikaf"


def test_katman_d_palette_adaptive_and_director_sermon_guard():
    from pathlib import Path
    from core.director_brain import find_script_flaws
    from core.orchestrator import build_scene_specs

    tsx = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    src = tsx.read_text(encoding="utf-8")
    d_start = src.index("KATMAN D (Sinema Motoru")
    d_end = src.index("3. Ultra-ince deterministik")
    d_sec = src[d_start:d_end]
    assert "safeGlow" in d_sec and "voiceBloom" in d_sec
    assert "251, 191, 36" not in d_sec

    bad_reply = '```nexus-video\n{"lines": ["Gelin hep birlikte düşünelim.", "İkinci satır.", "Üçüncü satır."]}\n```'
    flaws = find_script_flaws("Helal kazanç", bad_reply, 60, 15, {})
    assert any("gelin hep birlikte" in f.lower() for f in flaws)

    lines = [
        "Oruç terbiyesi kulda helâl hassasiyetini uyandırır.",
        "Mallarınızı aranızda haksızlıkla yemeyin.",
        "Gönüller hak ve rıza çizgisinde huzur bulur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-batil-2-188", title="Haksız Kazançtan Sakınma")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_188_batil_rusvet_ates_mizan_helal_riza"


def test_cinematic_particle_pools_valid_and_2_189_locked():
    from core.orchestrator import _select_cinematic_particles, build_scene_specs
    from core.visual_skills_library import PARTICLE_MODES

    for bg_cat, role, expected_subset in [
        ("KOZMOS", "SACRED_QUOTE", {"sunbeam_motes", "bokeh_spheres", "halo_rings_drift", "diamond_dust", "golden_embers"}),
        ("SU", "DEEP_CONTEMPLATION", {"falling_rain", "wave_spray", "mist_wisps", "rising_bubbles", "gentle_snow"}),
        ("KOZMOS", "DEEP_CONTEMPLATION", {"starlight_twinkle", "shooting_stars", "cosmic_comets", "orbital_dust", "halo_rings_drift"}),
        ("DOGA", "DEEP_CONTEMPLATION", {"rose_petals_drift", "emerald_spores", "autumn_leaves_drift", "nur_fireflies", "sunbeam_motes"}),
        ("MIMARI", "DEEP_CONTEMPLATION", {"golden_embers", "lantern_sparks", "nur_fireflies", "ink_motes", "prism_shards"}),
    ]:
        picked = _select_cinematic_particles(bg_cat, [], role, 1, 777, [])
        assert picked in PARTICLE_MODES
        assert picked in expected_subset

    lines = [
        "Gökyüzündeki vakit işaretleri insanlara düzen sunar.",
        "Sana hilâlleri soruyorlar. Onlar insanlar ve hac için vakit ölçüleridir.",
        "Doğru kapıdan takva ile girenler kurtuluşa erer.",
    ]
    specs = build_scene_specs(lines, project_slug="test-ehille-2-189", title="Hilaller ve Vakitler")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_189_ehille_mevakit_hajj_true_gate"
    assert specs[1]["particleMode"] in {"sunbeam_motes", "bokeh_spheres", "halo_rings_drift", "diamond_dust", "golden_embers"}


def test_sfx_dramatic_transitions_tr_upper_and_2_190_locked():
    from core.orchestrator import _extract_power_words, _extract_scene_caption, _select_scene_sfx, build_scene_specs

    assert _extract_scene_caption("İlim ve hikmet kalbi aydınlatır") == "İLİM · HİKMET"
    assert "İNSAN" in _extract_power_words("İnsan için ölçü ve hakikat")

    sfx = _select_scene_sfx(
        editor_role="DEEP_CONTEMPLATION",
        tx_skill={"engine": "word_fade_rise", "category": "ZARIF"},
        bg_skill={"category": "MEKKE_MEDINE"},
        q_info={"isQuote": False},
        transition_id="mihrab_arch_reveal",
        scene_index=2,
        total_scenes=6,
        scene_seed=101,
    )
    assert sfx in {"sfx/nur_cinlama.wav", "sfx/divine_chime.wav", "sfx/nur_kase.wav"}

    lines = [
        "Emniyet ve adalet sınırları toplumu korur.",
        "Size karşı savaşanlarla siz de Allah yolunda savaşın, fakat aşırılığa sapmayın.",
        "Haddi aşmayan vakar ve sulh hâkim olur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-hudud-2-190", title="Ölçü ve Adalet")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_190_mudafaa_kalkani_la_tatedu_hudud"


def test_extra_text_engines_no_box_pill_or_slide_cards_and_2_191_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tsx = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "textMotionEngines.tsx"
    src = tsx.read_text(encoding="utf-8")

    assert "backdropFilter" not in src
    assert "borderRadius: 999" not in src
    assert "ARŞİV NOTU #" not in src
    assert "01 · SEBEP" not in src
    assert "FASIL " not in src
    assert "toLocaleUpperCase(\"tr-TR\")" in src

    lines = [
        "Harem sınırının kutsiyeti bütün Müslümanlara emândır.",
        "Fitne öldürmekten daha kötüdür. Mescid-i Harâm civarında onlarla savaşmayın.",
        "Mekke ufuklarında sulh ve adalet hüküm sürer.",
    ]
    specs = build_scene_specs(lines, project_slug="test-harem-2-191", title="Mescid-i Harâm Hürmeti")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_191_mescidi_haram_hurmet_fitne_vs_eman"


def test_all_11_categories_particle_routing_and_2_192_locked():
    from core.orchestrator import _select_cinematic_particles, build_scene_specs
    from core.visual_skills_library import PARTICLE_MODES

    for cat, valid_set in [
        ("KOZMOS_DERIN", {"starlight_twinkle", "shooting_stars", "cosmic_comets", "orbital_dust", "halo_rings_drift"}),
        ("MEKKE_MEDINE", {"lantern_sparks", "golden_embers", "sunbeam_motes", "sand_wind_grains", "nur_fireflies"}),
        ("SIYER_MEKAN", {"lantern_sparks", "golden_embers", "sunbeam_motes", "sand_wind_grains", "nur_fireflies"}),
        ("ATMOSFER_SOYUT", {"prism_shards", "rune_glints", "halo_rings_drift", "sunbeam_motes", "bokeh_spheres"}),
    ]:
        picked = _select_cinematic_particles(cat, [], "DEEP_CONTEMPLATION", 2, 555, [])
        assert picked in PARTICLE_MODES and picked in valid_set

    lines = [
        "Tevbe kapısı kalbleri arındırır.",
        "Eğer onlar vazgeçerlerse, artık Allah bağışlayıcıdır, merhametlidir.",
        "Rahmet şafağı karanlık bulutları dağıtır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-gafur-2-192", title="Mağfiret ve Rahmet")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_192_intehev_gafur_rahim_mercy_dawn"


def test_milestone_200_film_color_anchor_camera_nonrepeat_and_2_193_locked():
    from core.orchestrator import _blend_hue_deg, build_scene_specs

    # Dairesel renk tekeri harmanlama (350° ile 10° toplamı 180° değil 0° vermeli)
    blended = _blend_hue_deg(350.0, 10.0, 0.5)
    assert blended < 5.0 or blended > 355.0

    lines = [
        "İnsanlık tarihinin en karanlık ayrılık gölgeleri dağılıyor.",
        "Fitne ortadan kalkıncaya ve din yalnız Allah’ın oluncaya kadar hakikat parlar.",
        "Zalimlerden başkasına saldırmak yoktur, her gönülde sulh ve tevhid doğar.",
        "Gönüller tek kıbleye yönelir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-tevhid-2-193", title="Tevhid ve Sulh")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_193_fitne_kalkar_tevhid_dini_lillah_sulh"
    cams = [sp["cameraMode"] for sp in specs]
    for prev_c, curr_c in zip(cams, cams[1:]):
        assert prev_c != curr_c


def test_segment_words_jcut_dramatic_intensity_and_2_194_locked():
    from core.orchestrator import build_scene_specs
    from core.scene_composer import compute_jcut_cut_time, segment_words_into_scenes

    ws = [
        {"w": "Vakar", "s": 0.2, "e": 0.8, "c": 0},
        {"w": "duruş,", "s": 0.9, "e": 3.5, "c": 0},
        {"w": "ölçü", "s": 4.3, "e": 4.9, "c": 1},
        {"w": "ve", "s": 5.0, "e": 5.3, "c": 1},
        {"w": "sabır.", "s": 5.4, "e": 7.6, "c": 1},
    ]
    segs = segment_words_into_scenes(ws, duration=8.0, sec_per_scene=4.0)
    assert len(segs) == 2
    assert segs[0]["end"] == compute_jcut_cut_time(3.5, 4.3)

    lines = [
        "Zilkâde ayı Mekke yolunda sabır ve vakar mevsimidir.",
        "Haram ayın karşılığı haram aydır; saldırmazlık kurallarına riayet karşılıklıdır.",
        "Allah kendisine saygılı olanların yanındadır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-hurumat-2-194", title="Haram Ay ve Takva")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_194_hurumat_kisas_zilkade_kaza_umresi_takva"
    assert specs[1]["backgroundParams"].get("intensity") == 1.25


def test_anchor_and_truth_glass_volumetric_and_2_195_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    vme = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    src = vme.read_text(encoding="utf-8")

    a_sec = src[src.index('case "anim_anchor_deep_sea"'):src.index('case "anim_lighthouse_rotating_beam"')]
    m_sec = src[src.index('case "anim_magnifying_truth_glass"'):src.index('case "anim_crown_of_wisdom_rays"')]
    assert "drawGlowHalo" in a_sec and "smootherstep" in a_sec
    assert "drawGlowHalo" in m_sec and "ctx.clip()" in m_sec

    lines = [
        "Gaflet duvarları infak ile aşılır.",
        "Allah yolunda harcama yapın; kendi ellerinizle kendinizi tehlikeye atmayın.",
        "Kuşkusuz Allah iyilik edenleri sever.",
    ]
    specs = build_scene_specs(lines, project_slug="test-ihsan-2-195", title="İnfak ve İhsan")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_195_infak_ihsan_tehlikeden_kurtulus_sur_nuru"


def test_camera_breathing_all_modes_and_2_196_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    ct = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "cameraAndTransitions.ts"
    src = ct.read_text(encoding="utf-8")

    still_sec = src[src.index('case "contemplative_still_breathe"'):src.index('case "macro_creep_in"')]
    pull_sec = src[src.index('case "majestic_pullback"'):src.index('default:', src.index('case "majestic_pullback"'))]
    assert "breathX" in still_sec and "breathRot" in still_sec
    assert "breathX" in pull_sec and "breathRot" in pull_sec

    lines = [
        "Mîkâttan beyaz ihramla Beytullah yolculuğu başlar.",
        "Haccı ve umreyi Allah için eksiksiz yerine getirin.",
        "Arafat ve Merve ufukları ihlâs ile aydınlanır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-hac-2-196", title="Hac ve Umre İtmâmı")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_196_hac_umre_ihram_arafat_tavaf_say_itmam"


def test_optical_transitions_no_powerpoint_clip_and_2_197_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    ct = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "cameraAndTransitions.ts"
    src = ct.read_text(encoding="utf-8")

    trans_sec = src[src.index("export function computeSceneTransition"):]
    assert "inset(" not in trans_sec
    assert "polygon(" not in trans_sec
    assert "repeating-linear-gradient" not in trans_sec

    lines = [
        "Şevval, Zilkâde ve Zilhicce ufku aydınlanır.",
        "Hac bilinen aylardadır.",
        "Azık edinin; kuşkusuz azığın en hayırlısı takvâdır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-takva-2-197", title="Bilinen Hac Ayları")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_197_hac_bilinen_aylar_takva_azigi_iki_yolculuk"
    assert specs[2].get("surahNo") == 2 and specs[2].get("ayahNo") == 197


def test_horizon_haze_bridge_optical_vignette_and_2_198_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    src = tv.read_text(encoding="utf-8")

    b_sec = src[src.index("KATMAN B:"):src.index("KATMAN C")]
    d_sec = src[src.index("KATMAN D"):src.index("SceneTextEngineOverlay")]
    assert "Yükseltme #145" in b_sec and "hazeGrad" in b_sec and "bridgeG" in b_sec
    assert "Yükseltme #145" in d_sec and "vigGrad" in d_sec

    lines = [
        "Helâl geçim yolları takvâ ile bereketlenir.",
        "Rabbinizden bir lütuf beklemenizde sizin için bir günah yoktur.",
        "Arafat'tan dalga dalga indiğinizde Meş'ar-i Haram'da Allah'ı zikredin.",
    ]
    specs = build_scene_specs(lines, project_slug="test-arafat-2-198", title="Arafat ve Meşar-i Haram")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_198_arafat_mescari_haram_helal_kazanc_zikir"
    assert specs[2].get("surahNo") == 2 and specs[2].get("ayahNo") == 198


def test_screen_transition_blending_volumetric_motifs_and_2_199_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    tv_src = tv.read_text(encoding="utf-8")
    assert "Yükseltme #146" in tv_src and "mixBlendMode:" in tv_src[tv_src.index("trOut.overlayStyle"):]

    vme = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vme_src = vme.read_text(encoding="utf-8")
    br_sec = vme_src[vme_src.index('case "anim_bridge_arch_build"'):vme_src.index('case "anim_scales_feather_vs_gold"')]
    assert "Yükseltme #146" in br_sec and "isKeystone" in br_sec

    lines = [
        "Humûs kibri Arafat'ta eriyip tevazuya döner.",
        "Sonra insanların dalga dalga ilerlediği yerden siz de ilerleyin.",
        "Allah'tan bağışlanmanızı dileyin; kuşkusuz Allah çok bağışlayandır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-esitlik-2-199", title="Arafat Eşitliği")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_199_arafat_esitlik_humus_istigfar_gafur"
    assert specs[2].get("surahNo") == 2 and specs[2].get("ayahNo") == 199


def test_volumetric_veil_ridge_minaret_and_2_200_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    vme = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    v_src = vme.read_text(encoding="utf-8")

    veil_sec = v_src[v_src.index('case "anim_veiled_truth_reveal"'):v_src.index('case "anim_tear_drop_shimmer"')]
    mtn_sec = v_src[v_src.index('case "anim_mountain_mist_drift"'):v_src.index('case "anim_minaret_rise_light"')]
    min_sec = v_src[v_src.index('case "anim_minaret_rise_light"'):v_src.index('case "anim_roots_mycelium_network"')]
    assert "Yükseltme #147" in veil_sec and "fillRect(" not in veil_sec
    assert "Yükseltme #147" in mtn_sec and "quadraticCurveTo" in mtn_sec
    assert "Yükseltme #147" in min_sec and "arc(" in min_sec

    lines = [
        "Mina vadisinde tekbîr sadaları yankılanır.",
        "Hacca mahsus ibadetlerinizi bitirdiğinizde daha canlı bir şekilde Allah'ı anın.",
        "Ey rabbimiz bize bu dünyada ver diye dua ederler.",
    ]
    specs = build_scene_specs(lines, project_slug="test-mina-2-200", title="Mina Zikri")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_200_mina_zikir_tevhid_dunya_ahiret_ayrimi"
    assert specs[2].get("surahNo") == 2 and specs[2].get("ayahNo") == 200


def test_manuscript_candle_subsurface_shimmer_and_2_201_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    vme = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    v_src = vme.read_text(encoding="utf-8")
    candle_sec = v_src[v_src.index('case "anim_candle_time_marks"'):v_src.index('case "anim_sand_dune_ripple_shift"')]
    scroll_sec = v_src[v_src.index('case "anim_scroll_unfurl_seal"'):v_src.index('case "anim_key_unlock_light_gate"')]
    assert "Yükseltme #148" in candle_sec and "strokeRect(" not in candle_sec
    assert "Yükseltme #148" in scroll_sec and "strokeRect(" not in scroll_sec

    tm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "textMotionEngines.tsx"
    tm_src = tm.read_text(encoding="utf-8")
    shimmer_sec = tm_src[tm_src.index('engine === "gold_shimmer_sweep" && ('):tm_src.index('engine === "mirror_reflection_text" && (')]
    assert "borderRadius: 99" not in shimmer_sec and "height: 1.5" in shimmer_sec

    lines = [
        "Basîret ehli hem başlangıcı hem sonu gözetir.",
        "Bize bu dünyada da iyilik ver, öteki dünyada da iyilik ver; bizi cehennem azabından koru derler.",
        "Hüsnâ nûru iki cihanı kuşatır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-hasene-2-201", title="Dünya ve Ahiret Hasenesi")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_201_dunya_ahiret_hasene_basiret_kalkan"


def test_clepsydra_curled_pages_vocal_breath_and_2_202_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    assert "voiceFocalBreath" in tv.read_text(encoding="utf-8")

    vme = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    v_src = vme.read_text(encoding="utf-8")
    cl_sec = v_src[v_src.index('case "anim_water_clock_clepsydra"'):v_src.index('case "anim_pocket_watch_tourbillon"')]
    cal_sec = v_src[v_src.index('case "anim_calendar_pages_flutter"'):v_src.index('case "anim_candle_time_marks"')]
    assert "Yükseltme #149" in cl_sec and "strokeRect(" not in cl_sec and "ctx.clip()" in cl_sec
    assert "Yükseltme #149" in cal_sec and "strokeRect(" not in cal_sec and "quadraticCurveTo" in cal_sec

    lines = [
        "Niyet ve kesb terazisi iki akışı tartar.",
        "İşte kazandıklarından bir payı olanlar bunlardır; Allah, hesabı çok çabuk görür!",
        "Kalplerdeki samimiyet bir anda görünür.",
    ]
    specs = build_scene_specs(lines, project_slug="test-seriul-hisab-2-202", title="Serîu'l-Hisâb")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_202_kesb_iki_nasib_seriul_hisab_mizan"


def test_elmalili_gap_parser_zellij_star_and_2_203_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs
    from core.tefsir_fihrist_service import get_elmalili_ayah_tefsir, is_fihrist_available

    if is_fihrist_available():
        for a in (203, 204, 205, 206, 207):
            info = get_elmalili_ayah_tefsir(2, a)
            assert info is not None and info["matchedExactHeading"] is True

    vme = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    v_src = vme.read_text(encoding="utf-8")
    zel_sec = v_src[v_src.index('case "anim_zellij_mosaic_assemble"'):v_src.index('case "anim_flower_of_life_unfold"')]
    assert "Yükseltme #150" in zel_sec and "strokeRect(" not in zel_sec

    lines = [
        "Mina çadırlarından tekbîr sedaları yükselir.",
        "Belirlenmiş günlerde Allah'ı zikredin; bilin ki sizler O'nun huzurunda toplanacaksınız!",
        "Teşrîk günleri ihlâs ile tamamlanır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-tesrik-2-203", title="Teşrîk Günleri")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_203_tesrik_gunleri_mina_tekbir_hasir"


def test_particle_mist_halo_sand_wind_and_2_204_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    pe = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "particleEngines.ts"
    p_src = pe.read_text(encoding="utf-8")

    halo_sec = p_src[p_src.index('case "halo_rings_drift":'):p_src.index('case "rising_bubbles":')]
    sand_sec = p_src[p_src.index('case "sand_wind_grains":'):p_src.index('case "prism_shards":')]
    mist_sec = p_src[p_src.index('case "mist_wisps":'):p_src.index('case "sunbeam_motes":')]
    assert "Yükseltme #151" in halo_sec and "createRadialGradient" in halo_sec
    assert "Yükseltme #151" in sand_sec and "fillRect(" not in sand_sec and "quadraticCurveTo" in sand_sec
    assert "Yükseltme #151" in mist_sec and "fillRect(" not in mist_sec

    lines = [
        "Parlak sözler kalp aynasında imtihan edilir.",
        "Dünya hayatı konusundaki sözleri senin hoşuna gider; o kalbinde olana Allah'ı şahit de tutar.",
        "Hakikat nûru gizli perdeleri aşar.",
    ]
    specs = build_scene_specs(lines, project_slug="test-eleddul-hisam-2-204", title="Kalp ve Hakikat")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_204_suslu_soz_riyakarlik_gercek_nur"


def test_orchestral_pause_ducking_ken_burns_breath_and_2_205_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    ct = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "cameraAndTransitions.ts"
    c_src = ct.read_text(encoding="utf-8")
    kb_sec = c_src[c_src.index('case "ken_burns_nw":'):c_src.index('case "dolly_push_breathe":')]
    assert "breathX" in kb_sec and "breathRot" in kb_sec

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    env_sec = t_src[t_src.index("const ambientEnvelope"):t_src.index("return smooth;")]
    assert "Yükseltme #152" in env_sec and "0.55" in env_sec

    lines = [
        "Yeryüzü emaneti merhamet ve hikmetle korunur.",
        "Hâkimiyeti ele aldığında ise ülkede bozgunculuk çıkarıp ürünleri ve nesilleri yok etmeye çalışır; Allah bozgunculuğu sevmez.",
        "Bereketli ekinler ıslâh nûru ile yeşerir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-fesad-2-205", title="Ekin ve İslâh")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_205_fesad_hars_ekini_koruyan_rahmet"


def test_timeline_hairline_arched_sanctuary_gate_and_2_206_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")

    tl_sec = t_src[t_src.index('if (engine === "timeline_milestone")'):t_src.index("// MOTOR GRUBU 4") if "// MOTOR GRUBU 4" in t_src else t_src.index('if (engine === "infographic_steps"')]
    assert "Yükseltme #153" in tl_sec and "borderRadius: 99" not in tl_sec
    door_sec = t_src[t_src.index("leafSlide"):t_src.index('animId === "anim_shield_arrows"')]
    assert "Yükseltme #153" in door_sec and "strokeRect(" not in door_sec

    lines = [
        "İzzet-i nefis gururu kalbi karartır.",
        "Ona Allah'tan kork dense gururu kendisini günaha sürükler; ona cehennem yeter!",
        "Tevâzu nûru kalbi huzura erdirir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-cehman-2-206", title="Gurur ve İkaz")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_206_kibir_izzeti_nefis_cehennem_tevazu"


def test_director_repetition_guard_tapered_sweep_veil_and_2_207_locked():
    import json
    from pathlib import Path
    from core.director_brain import find_script_flaws
    from core.orchestrator import build_scene_specs

    reply = "```nexus-video\n" + json.dumps(
        {"lines": ["Sabırla bekledi.", "Sabırla yürüdü.", "Sabırla sustu.", "Sabırla baktı."]},
        ensure_ascii=False,
    ) + "\n```"
    flaws = find_script_flaws("Suheyb rızâ yolculuğu", reply, 20, 4, {})
    assert any("aynı kelimeyle" in f for f in flaws)

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    sweep_sec = t_src[t_src.index('animId === "anim_calligraphy_sweep_bar"'):t_src.index('animId === "anim_ayet_rosette_glow"')]
    assert "Yükseltme #154" in sweep_sec and "fillRect(" not in sweep_sec

    lines = [
        "Suheyb Medine ufkuna hicret ederken fâni serveti ardında bırakır.",
        "Kendisini Allah'ın hoşnutluğunu kazanmaya adamıştır; Allah kullarına çok şefkatlidir.",
        "Nefs-i râdiye makamı Raûf rızâsıyla taçlanır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-suheyb-2-207", title="Suheyb ve Rızâ")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_207_riza_yolunda_hicret_suheyb_rauf"


def test_complementary_palette_whiplash_camera_and_2_208_locked():
    from core.orchestrator import _generate_unique_palette, _select_cinematic_camera, build_scene_specs

    pal_calm = _generate_unique_palette("İnşirah ve rahmet kalbe huzur verir.", 12345, set(), editor_role="DEEP_CONTEMPLATION")
    assert pal_calm[3] != pal_calm[4]

    cam = _select_cinematic_camera("DEEP_CONTEMPLATION", 2, 6, 42, [], "Yolculuk devam eder", prev_camera="crane_descend")
    assert cam not in {"crane_descend", "crane_ascend"}

    lines = [
        "Güven ve selâmet yurdu tevhid ile kurulur.",
        "Ey iman edenler hep birden barışa girin; sakın şeytanın peşinden gitmeyin.",
        "Huzur revakları bütün gönülleri kuşatır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-silm-2-208", title="Es-Silm Barış Yurdu")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_208_silm_butuncul_baris_islami_huzur"


def test_turkish_caption_stopwords_locale_and_2_209_locked():
    from pathlib import Path
    from core.orchestrator import _extract_scene_caption, _select_ambient_music_file, build_scene_specs

    cap = _extract_scene_caption("İçin işte böylece beyyine ve hikmet parlar.")
    assert "İÇİN" not in cap and "İŞTE" not in cap and "BÖYLECE" not in cap
    assert "BEYYİNE" in cap and "HİKMET" in cap

    amb = _select_ambient_music_file({}, "İbret Sahnesi", ["İbret dolu beyyineler."])
    assert amb == "sfx/ambient_documentary.wav"

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    assert "Yükseltme #156" in tv.read_text(encoding="utf-8")

    lines = [
        "Açık deliller akıl ufkunu aydınlatır.",
        "Size açık seçik kanıtlar geldikten sonra yine de yalpalarsanız bilin ki Allah güç ve hikmet sahibidir.",
        "Hikmet ve izzet nizamı sarsılmaz.",
    ]
    specs = build_scene_specs(lines, project_slug="test-beyyinat-2-209", title="Azîz ve Hakîm")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_209_beyyinat_sonrasi_zellet_aziz_hakim"


def test_cinematic_wind_smoke_quote_preservation_and_2_210_locked():
    import json
    from pathlib import Path
    from core.director_brain import enforce_nexus_video_constraints
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    sand_sec = t_src[t_src.index('animId === "anim_sand_wind_dissipation"'):t_src.index('animId === "anim_lantern_swing"')]
    smoke_sec = t_src[t_src.index('animId === "anim_smoke_dissolve"'):t_src.index('animId === "anim_prayer_beads"')]
    assert "Yükseltme #157" in sand_sec and "createRadialGradient" in sand_sec
    assert "Yükseltme #157" in smoke_sec and "lobe" in smoke_sec

    raw_pkg = {
        "title": "Gamâm ve Rücû",
        "slug": "gamam-rucu",
        "lines": [
            "Açılış kancası kalbi uyandırır.",
            "Ara yorum cümlesi başlar.",
            "Bir başka geçiş cümlesi sürer.",
            '"Bütün işler Allah\'a dönecektir!" (Bakara, 2:210)',
            "Üçüncü geçiş cümlesi akar.",
            "Dördüncü geçiş cümlesi genişler.",
            "Kapanış duası ile mühürlenir.",
        ],
    }
    trimmed = enforce_nexus_video_constraints("```nexus-video\n" + json.dumps(raw_pkg, ensure_ascii=False) + "\n```", 20, 5)
    assert "(Bakara, 2:210)" in trimmed

    lines = [
        "Gökyüzünde beyaz buluttan gölgelikler süzülür.",
        "Onlar ille de Allah'ın ve meleklerin bulutların gölgeleri arasından çıkıp gelmesini ve işin bitirilmesini mi bekliyorlar! Bütün işler Allah'a dönecektir!",
        "Bütün işler tek merkeze rücû eder.",
    ]
    specs = build_scene_specs(lines, project_slug="test-gamam-2-210", title="Gamâm ve Rücû")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_210_gamam_bulut_golgeleri_ve_ilellahi_rucu"


def test_ship_waves_montage_conjunction_orphan_guard_and_2_211_locked():
    from pathlib import Path
    from core.scene_composer import smart_editor_segment_scenes
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    ship_sec = t_src[t_src.index('animId === "anim_ship_waves"'):t_src.index('animId === "anim_tree_growth"')]
    assert "Yükseltme #158" in ship_sec and "billow" in ship_sec

    words = []
    t_cur = 0.0
    sample_tokens = ["Bu", "hayat", "kısadır,", "çünkü", "zaman", "durmadan", "akar", "ve", "kalp", "uyanır."]
    for i, tok in enumerate(sample_tokens):
        words.append({"w": tok, "s": round(t_cur, 2), "e": round(t_cur + 0.65, 2), "c": 0})
        t_cur += 0.72
    segs = smart_editor_segment_scenes(words, [" ".join(sample_tokens)], duration=round(t_cur + 0.1, 2))
    assert all(len(s["words"]) >= 2 for s in segs)

    lines = [
        "Apaçık deliller gönül ufkunu aydınlatır.",
        "İsrailoğullarına sor: Onlara nice apaçık ayet verdik! Kim Allah'ın nimetini kendisine geldikten sonra değiştirirse bilsin ki Allah cezalandırmada çok şiddetlidir.",
        "Takvâ ehli yüce makamda korunur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-tebdil-2-211", title="Apaçık Âyetler")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_211_ayat_beyyinat_tebdil_ve_takva_ustunlugu"


def test_drop_ripples_optical_transition_pool_and_2_212_locked():
    from pathlib import Path
    from core.scene_composer import _select_emotional_transition
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    drop_sec = t_src[t_src.index('animId === "anim_drop_ripples"'):t_src.index('animId === "anim_birds_flock"')]
    assert "Yükseltme #159" in drop_sec and "dropPhase" in drop_sec

    used = {
        "crossfade", "blur_in", "shimmer_dissolve", "vignette_bloom",
        "film_burn_warm", "ink_bleed_reveal", "depth_drop", "iris_open",
        "flash_gold", "flash_white_nur", "flash_emerald",
        "mihrab_arch_reveal", "octagram_iris", "curtain_split",
    }
    tr = _select_emotional_transition(12, 20, "DEEP_CONTEMPLATION", {"faith"}, used, "crossfade")
    assert tr in {"iris_close_reopen", "split_top_bottom"}

    lines = [
        "Fâni debdebenin süsü kalbi aldatamaz.",
        "İnananlarla alay ederek inkara sapanlar dünya hayatının çekiciliğine kapıldılar. Ama Allah'tan korkanlar kıyamet gününde onlardan üstün olacaklardır. Allah dilediğine hesapsız rızık verir.",
        "Takvâ ehli hesapsız rızka kavuşur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-takva-2-212", title="Dünya Zîneti ve Takvâ")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_212_dunya_suslenisi_aldatisi_takva_ustunlugu"


def test_power_words_locale_kaaba_3d_perspective_and_2_213_locked():
    from pathlib import Path
    from core.orchestrator import _extract_power_words, build_scene_specs

    pw = _extract_power_words("İçin işte böylece sırat ve hidâyet doğar.")
    assert "İÇİN" not in pw and "İŞTE" not in pw and "BÖYLECE" not in pw
    assert "SIRAT" in pw and "HİDÂYET" in pw

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    k_sec = t_src[t_src.index('animId === "anim_kaaba_tawaf_orbits"'):t_src.index('animId === "anim_calligraphy_pen_stroke"')]
    assert "Yükseltme #160" in k_sec and "strokeRect" not in k_sec

    lines = [
        "İnsanlar yaratılışta bir tek ümmet idi.",
        "İnsanlar bir tek ümmet idi. Sonra Allah müjdeciler ve uyarıcılar olarak peygamberleri gönderdi; anlaşmazlığa düştükleri konularda insanlar arasında hüküm vermek için gerçeği içeren kitabı indirdi. Allah dilediğini doğru yola iletir.",
        "Hakikat nûru dosdoğru yola ulaştırır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-ummet-2-213", title="Ümmet ve Hidâyet")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_213_ummet_vahide_kitab_bil_haqq_sirat_mustakim"


def test_sanctuary_dome_shield_tension_pacing_and_2_214_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    dome_sec = t_src[t_src.index('animId === "anim_rain_umbrella_shield"'):t_src.index('animId === "anim_infinity_light_loop"')]
    assert "Yükseltme #161" in dome_sec and "dropPhase" in dome_sec

    sc = Path(__file__).resolve().parent.parent / "core" / "scene_composer.py"
    assert "QUESTION_TENSION" in sc.read_text(encoding="utf-8") and "Yükseltme #161" in sc.read_text(encoding="utf-8")

    lines = [
        "İmtihan yolunda sabır ve sebat gerekir.",
        "Yoksa sizden öncekilerin çektikleriyle karşılaşmadan cennete girebileceğinizi mi sandınız? Bilesiniz ki Allah'ın yardımı yakındır.",
        "Sebat eden gönüllere zafer şafağı doğar.",
    ]
    specs = build_scene_specs(lines, project_slug="test-nasr-2-214", title="İmtihan ve Yardım")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_214_imtihan_sarsintisi_ve_nasrullahi_karib"


def test_semantic_word_boundary_no_sonsuz_ocean_infinity_trail_and_2_215_locked():
    from pathlib import Path
    from core.orchestrator import _select_semantic_modes, build_scene_specs

    assert _select_semantic_modes("Sonsuzluk ve kusursuz rahmet parlar.")[0] != "deep_ocean_abyss"
    assert _select_semantic_modes("Su damlası denize kavuşur.")[2] == "mercy_water_drop_ripples"

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    inf_sec = t_src[t_src.index('animId === "anim_infinity_light_loop"'):t_src.index('animId === "anim_constellation_connect"')]
    assert "Yükseltme #162" in inf_sec and "rTail" in inf_sec

    lines = [
        "İnfakta hayır niyeti kalbi arındırır.",
        "Sana ne harcayacaklarını soruyorlar. Harcayacağınız mal ana-baba, yakınlar, öksüzler, yoksullar ve yolcular için olmalıdır. Hayır olarak ne yaparsanız muhakkak ki Allah onu bilir.",
        "Yakından uzağa bereket halkaları genişler.",
    ]
    specs = build_scene_specs(lines, project_slug="test-infak-2-215", title="İnfak Beş Halkası")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_215_infak_bes_halka_el_akreb_ve_alim"


def test_rosette_crescent_arc_mystic_music_caption_and_2_216_locked():
    from pathlib import Path
    from core.orchestrator import _extract_scene_caption, _select_ambient_music_file, build_scene_specs

    cap = _extract_scene_caption("Olarak böylece hikmet ve basîret parlar.")
    assert "OLARAK" not in cap and "HİKMET" in cap

    amb = _select_ambient_music_file({}, "Kuran Hikmeti", ["İnfak ve hikmet kalbi arındırır."])
    assert amb == "sfx/ambient_mystic.wav"

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    ros_sec = t_src[t_src.index('animId === "anim_ayet_rosette_glow"'):t_src.index('if (!renderExtraVisualAnimation') + 850]
    assert "Yükseltme #163" in ros_sec and "strokeRect" not in ros_sec

    lines = [
        "Zâhiri duygu ötesinde ilâhî hikmet vardır.",
        "Hakkınızda hayırlı olduğu halde bir şeyden hoşlanmamış olabilirsiniz. Sizin için kötü olduğu halde bir şeyden hoşlanmış da olabilirsiniz. Yalnız Allah bilir, siz bilmezsiniz.",
        "Yalnız Allah akıbetin hayrını bilir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-hikmet-2-216", title="Hayır ve Şer")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_216_hayir_ser_hikmet_ve_ilahi_ilim"


def test_katman_d_unclipped_glow_sacred_stagger_and_2_217_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    kat_d = t_src[t_src.index("Yükseltmesi #135 + #164"):t_src.index("edgeKiss")]
    assert "fillRect(0, 0, W, H)" in kat_d and "opticalBreath" in kat_d and "H * 0.55" not in kat_d

    tm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "textMotionEngines.tsx"
    tm_src = tm.read_text(encoding="utf-8")
    assert "Yükseltme #138 + #164" in tm_src and "arabicLead" in tm_src

    lines = [
        "Haram ayların hürmeti ve Mescid-i Harâm edebi büyüktür.",
        "Sana haram ayı, onda savaşmayı soruyorlar. Mescid-i Harâm'dan engellemek ve halkını oradan çıkarıp sürmek daha büyük günahtır; fitne de öldürmekten daha ağırdır.",
        "İmanda sebat amelleri korur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-haram-ay-2-217", title="Şehr-i Harâm Hürmeti")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_217_sehr_i_haram_mescidi_haram_ve_sebat"


def test_editorial_tr_uppercase_curved_hourglass_and_2_218_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "textMotionEngines.tsx"
    tm_src = tm.read_text(encoding="utf-8")
    ed_sec = tm_src[tm_src.index("4B. BELGESEL"):tm_src.index("5B. ŞİİRSEL")]
    assert "Yükseltme #165" in ed_sec and 'toLocaleUpperCase("tr-TR")' in ed_sec and "textTransform" not in ed_sec

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    hg_sec = vm_src[vm_src.index('case "anim_hourglass_flip_eternal"'):vm_src.index("3B & 6B. KALP")]
    assert "Yükseltme #165" in hg_sec and "bezierCurveTo" in hg_sec

    lines = [
        "Medine ufkuna hicret eden kalpler rahmete yönelir.",
        "İman edenler, hicret eden ve Allah yolunda savaşanlar; şüphesiz işte bunlar Allah'ın rahmetini umarlar. Allah çok yarlığayıcıdır, sonsuz rahmet sahibidir.",
        "Gafûr ve Rahîm olan Allah rahmetini lûtfeder.",
    ]
    specs = build_scene_specs(lines, project_slug="test-hicret-2-218", title="İman Hicret Rahmet")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_218_iman_hicret_cihad_ve_gafur_rahim_umidi"


def test_group_highlight_offset_lighthouse_gallery_and_2_219_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "textMotionEngines.tsx"
    tm_src = tm.read_text(encoding="utf-8")
    inf_sec = tm_src[tm_src.index("6B. İNFOGRAFİK"):tm_src.index("7B. CAPCUT")]
    assert "Yükseltme #166" in inf_sec and "idx === groups.length - 1" in inf_sec

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    lh_sec = vm_src[vm_src.index('case "anim_lighthouse_rotating_beam"'):vm_src.index('case "anim_qibla_mihrab_projection"')]
    assert "Yükseltme #166" in lh_sec and "roundRect" in lh_sec

    lines = [
        "Akıl ve tefekkür berraklıkla aydınlanır.",
        "Sana içkiyi ve kumarı soruyorlar. Zararları da faydalarından büyüktür. Allah sizin için âyetlerini işte böyle açıklıyor ki düşünesiniz.",
        "Tefekkür eden gönüller hayra ulaşır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-tefekkur-2-219", title="Akıl ve Tefekkür")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_219_akli_orten_humar_vs_el_afv_tefekkur"


def test_enforce_strips_scene_labels_lightning_wheat_and_2_220_locked():
    import json
    from pathlib import Path
    from core.director_brain import enforce_nexus_video_constraints
    from core.orchestrator import build_scene_specs

    raw_pkg = {
        "title": "Yetim Islahı",
        "slug": "yetim-islahi",
        "lines": [
            "Sahne 1: **Dünya ve âhiret dengesi kurulur.**",
            "1. Yetimleri gözetmek hayırlı bir iştir.",
            "Allah düzelten ile bozanı bilir.",
        ],
    }
    res = enforce_nexus_video_constraints("```nexus-video\n" + json.dumps(raw_pkg, ensure_ascii=False) + "\n```", 12, 3)
    assert "Sahne 1:" not in res and "**" not in res and "1. Yetimleri" not in res

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    assert "Yükseltme #167" in vm_src and "isOlive" in vm_src and "jA" in vm_src

    lines = [
        "Dünya ve âhiret dengesi rahmetle kurulur.",
        "Sana yetimleri de soruyorlar. De ki: Onların durumlarını iyileştirmek hayırlı bir iştir. Allah düzelten ile bozanı bilir.",
        "Kardeşlik hukuku yetimleri himaye eder.",
    ]
    specs = build_scene_specs(lines, project_slug="test-yetim-2-220", title="Yetim Islahı")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_220_dunya_ahiret_yetim_islahi_ve_ihvan"


def test_black_hole_front_back_disk_camera_tr_shake_guard_and_2_221_locked():
    from pathlib import Path
    from core.orchestrator import _select_cinematic_camera, build_scene_specs

    cam = _select_cinematic_camera("QUESTION_TENSION", 1, 6, 42, [], "ŞİDDET ve ateş ikazı.", prev_camera="tilt_shift_rock")
    assert cam != "micro_shake_impact" and cam in {"focus_pull_zoom", "dolly_push_breathe"}

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    bh_sec = vm_src[vm_src.index('case "anim_black_hole_accretion"'):vm_src.index('case "anim_supernova_remnant"')]
    assert "Yükseltme #168" in bh_sec and "Math.PI, Math.PI * 2" in bh_sec and "0, Math.PI" in bh_sec

    lines = [
        "İman ve tevhîd sadakati en yüce değerdir.",
        "İman etmedikleri sürece Allah'a ortak koşan kadınlarla evlenmeyin. Onlar insanları ateşe çağırırlar, Allah ise izni ile cennete ve bağışlanmaya çağırır.",
        "Gönüller cennete ve mağfirete yönelir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-tevhid-2-221", title="Tevhîd ve Mağfiret")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_221_tevhid_iffet_ve_cennete_magfirete_davet"


def test_lunar_clipped_phase_title_tr_uppercase_and_2_222_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    assert "Yükseltme #169" in t_src and 'toLocaleUpperCase("tr-TR")' in t_src

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    lp_sec = vm_src[vm_src.index('case "anim_lunar_phases_cycle"'):vm_src.index('case "anim_comet_tail_arc"')]
    assert "Yükseltme #169" in lp_sec and "ctx.clip()" in lp_sec

    lines = [
        "Fıtrî temizlik ve edeb kalbi arındırır.",
        "Allah çok tövbe edenleri sever ve içi dışı temiz olanları sever.",
        "Tövbe ve tahâret ile gönül berraklaşır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-taharet-2-222", title="Tahâret ve Tövbe")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_222_fitri_temizlik_tevbe_ve_taharet"


def test_hologram_clipped_meridians_editorial_filmic_cat_and_2_223_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    sc = Path(__file__).resolve().parent.parent / "core" / "scene_composer.py"
    sc_src = sc.read_text(encoding="utf-8")
    assert "Yükseltme #170" in sc_src and '{"ZARIF", "SIIRSEL", "YAZIM", "EDITORYAL"}' in sc_src

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    hs_sec = vm_src[vm_src.index('case "anim_hologram_scan_sphere"'):vm_src.index('case "anim_bioluminescent_spores"')]
    assert "Yükseltme #170" in hs_sec and "ctx.clip()" in hs_sec

    lines = [
        "Bereketli hars yuvası sâlih amel hazırlığıdır.",
        "Kadınlar sizin ekeneğinizdir; kendiniz için de önceden hazırlık yapın. Allah'tan sakının ve bilin ki O'na kavuşacaksınız. Müminleri müjdele.",
        "Takvâ ile sâlih amel yetiştiren gönüller likâullâh ile müjdelenir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-hars-2-223", title="Hars ve Likâullâh")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_223_hars_salih_nesil_likai_ilahi_ve_mujde"


def test_bioluminescent_web_aurora_curtain_and_2_224_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    bio_sec = vm_src[vm_src.index('case "anim_bioluminescent_spores"'):vm_src.index('case "anim_fresnel_lens_focus"')]
    aur_sec = vm_src[vm_src.index('case "anim_aurora_ribbon_weave"'):vm_src.index('case "anim_ember_tornado_rise"')]
    assert "Yükseltme #171" in bio_sec and "Math.hypot" in bio_sec
    assert "Yükseltme #171" in aur_sec and "createLinearGradient" in aur_sec

    lines = [
        "Yemin iyilik ve takvânın önüne engel kılınmaz.",
        "Yeminlerinizden dolayı Allah'ı, iyilik etmeye, kötülükten sakınmaya ve insanların arasını düzeltmeye engel kılmayın. Allah her şeyi işitir ve bilir.",
        "Islâh ve birr yolunda hikmetle yürünür.",
    ]
    specs = build_scene_specs(lines, project_slug="test-yemin-islah-2-224", title="Birr ve Islâh")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_224_yemini_iyilige_sed_kilmama_birr_takva_islah"


def test_plasma_multioctave_polarized_clipped_and_2_225_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    pl_sec = vm_src[vm_src.index('case "anim_plasma_arc_discharge"'):vm_src.index('case "anim_polarized_light_cross"')]
    po_sec = vm_src[vm_src.index('case "anim_polarized_light_cross"'):vm_src.index('case "anim_escapement_gear_train"')]
    assert "Yükseltme #172" in pl_sec and "Math.sin(frac * Math.PI)" in pl_sec
    assert "Yükseltme #172" in po_sec and "ctx.clip()" in po_sec

    lines = [
        "Lağv yemin ile kalbin kasıtlı kazancı bir değildir.",
        "Yeminlerinizin kasıtlı olmayanlarından dolayı Allah sizi sorumlu kılmaz, fakat kalplerinizin yöneldiği yeminden sizi sorumlu tutar.",
        "Allah Gafûr ve Halîm olarak tevbeye rahmet açar.",
    ]
    specs = build_scene_specs(lines, project_slug="test-lagv-gamus-2-225", title="Lağv ve Gafûr Halîm")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_225_lagv_kalbin_kazanci_ve_gafur_halim"


def test_camera_entry_envelope_escapement_pendulum_trail_and_2_226_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    ct = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "cameraAndTransitions.ts"
    ct_src = ct.read_text(encoding="utf-8")
    assert "Yükseltme #173" in ct_src and "const rockEnv = Math.sin(p * Math.PI);" in ct_src

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    eg_sec = vm_src[vm_src.index('case "anim_escapement_gear_train"'):vm_src.index('case "anim_pendulum_metronome"')]
    pd_sec = vm_src[vm_src.index('case "anim_pendulum_metronome"'):vm_src.index('case "anim_water_clock_clepsydra"')]
    assert "Yükseltme #173" in eg_sec and "tickSmooth" in eg_sec
    assert "Yükseltme #173" in pd_sec and "for (let tail = 5; tail >= 1; tail--)" in pd_sec

    lines = [
        "Sabır ve mühlet yuvalara sulh kapısı açar.",
        "Kadınlarından uzaklaşmaya yemin edenler için dört ay beklemek vardır. Eğer geri dönerlerse Allah çok bağışlayıcıdır, sonsuz rahmet sahibidir.",
        "Fey ve merhametle gönüller birleşir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-ila-dort-ay-2-226", title="Terabbüs ve Fey")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_226_terabbus_dort_ay_fey_ve_gafur_rahim"


def test_slide_overscan_bleed_fix_orrery_astrolabe_and_2_227_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    ct = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "cameraAndTransitions.ts"
    ct_src = ct.read_text(encoding="utf-8")
    assert "Yükseltme #174" in ct_src and "[1.085, 1]" in ct_src

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    or_sec = vm_src[vm_src.index('case "anim_orrery_clockwork_planets"'):vm_src.index('case "anim_calendar_pages_flutter"')]
    assert "Yükseltme #174" in or_sec and "h < 24" in or_sec

    lines = [
        "Dört ay mühlet tamamlanınca hak sınır belirir.",
        "Boşamaya karar vermiş olurlarsa, şüphe yok ki Allah her şeyi işitir ve bilir.",
        "Semî' ve Alîm olan Rab kalplerin niyetini bilir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-azimet-talak-2-227", title="Azîmet ve Basîret")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_227_azimet_talak_niyeti_ve_semi_alim"


def test_wipe_overscan_bleed_fix_fused_heading_and_2_228_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    ct = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "cameraAndTransitions.ts"
    ct_src = ct.read_text(encoding="utf-8")
    wp_sec = ct_src[ct_src.index('case "wipe_right"'):ct_src.index('case "iris_open"')]
    assert "Yükseltme #144 & #175" in wp_sec and wp_sec.count("[1.085, 1]") >= 2

    ts = Path(__file__).resolve().parent.parent / "core" / "tefsir_fihrist_service.py"
    assert "Yükseltme #175" in ts.read_text(encoding="utf-8")

    lines = [
        "İddet temkini emânet ve ülfet içindir.",
        "Boşanan kadınlar kendi başlarına üç âdet süresince beklerler. Kadınların mâkul ve meşrû ölçülerde ödevlerine denk hakları vardır. Allah izzet ve hikmet sahibidir.",
        "Ma'rûf üzere hakkaniyet aileye huzur getirir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-iddet-maruf-2-228", title="Üç Kurû ve Ma'rûf")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_228_iddet_uc_kuru_ma_ruf_ve_aziz_hakim"


def test_subunity_transition_scale_eliminated_audio_radar_fade_and_2_229_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    ct = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "cameraAndTransitions.ts"
    ct_src = ct.read_text(encoding="utf-8")
    assert "Yükseltme #176" in ct_src and "[1.055, 1]" in ct_src and "[1.048, 1]" in ct_src

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    ar_sec = vm_src[vm_src.index('case "anim_circular_audio_radar"'):vm_src.index('case "anim_ney_flute_soundwaves"')]
    assert "Yükseltme #176" in ar_sec and "createLinearGradient(-248, 0, 248, 0)" in ar_sec

    lines = [
        "İhsân ve emânet nikâh hudûdunun direğidir.",
        "Boşama iki keredir. Her ikisinden sonra ya iyilikle evlilik içinde tutmak veya güzellikle serbest bırakmak gerekir.",
        "Allah'ın hudûdunu aşmayan kalpler selâmet bulur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-talak-ihsan-2-229", title="Ma'rûf ve İhsân")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_229_talak_merretan_imsak_maruf_tesrih_ihsan_hudud"


def test_sculpted_ney_reed_nodes_sync_teardrop_and_2_230_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    nf_sec = vm_src[vm_src.index('case "anim_ney_flute_soundwaves"'):vm_src.index('case "anim_whisper_echo_dissolve"')]
    td_sec = vm_src[vm_src.index('case "anim_tear_drop_shimmer"'):vm_src.index('case "anim_inner_mirror_reflection"')]
    assert "Yükseltme #177" in nf_sec and "for (let nd = 0; nd < 5; nd++)" in nf_sec
    assert "Yükseltme #177" in td_sec and "smootherstep(0.66, 0.96, p)" in td_sec

    lines = [
        "İlâhî sınırlar ilim ehli için açıklanır.",
        "İkinciden sonra koca eşini bir daha boşarsa, bundan sonra kadın başka bir koca ile evlenmedikçe ona helâl olmaz. Bunlar Allah'ın kurallarıdır, bilmek isteyenler için onları açıklamaktadır.",
        "Hudûdullâha riâyet aileye vakar ve selâmet kazandırır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-ucuncu-talak-2-230", title="Hudûd ve İlim")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_230_ucuncu_talak_kesin_hudud_ve_kavm_i_yalemun"


def test_clipped_mirror_sheen_vertical_stream_fade_and_2_231_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    mr_sec = vm_src[vm_src.index('case "anim_inner_mirror_reflection"'):vm_src.index('case "anim_soul_ascension_stream"')]
    ss_sec = vm_src[vm_src.index('case "anim_soul_ascension_stream"'):vm_src.index('case "anim_ink_drop_bloom_paper"')]
    assert "Yükseltme #178" in mr_sec and "ctx.clip()" in mr_sec
    assert "Yükseltme #178" in ss_sec and "createLinearGradient(0, -205, 0, 205)" in ss_sec

    lines = [
        "Ma'rûf üzere iyilikle muâmele ilâhî emirdir.",
        "Onları zarar vererek haklarını çiğnemek için nikâh altında tutmayın. Kitaptan ve hikmetten size öğüt vermek üzere gönderdiklerini dilinizden düşürmeyin. Bilin ki Allah her şeyi bilmektedir.",
        "Kitap ve hikmet ışığında kalpler takvâ bulur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-dirar-kitap-hikmet-2-231", title="Ma'rûf ve Hikmet")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_231_dirar_yasagi_maruf_kitap_hikmet_ve_alim"


def test_qalam_nib_ornate_key_unlock_rays_and_2_232_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    qp_sec = vm_src[vm_src.index('case "anim_reed_pen_bismillah_arc"'):vm_src.index('case "anim_scroll_unfurl_seal"')]
    uk_sec = vm_src[vm_src.index('case "anim_key_unlock_light_gate"'):vm_src.index('case "anim_key_unlock_light_gate"') + 1600]
    assert "Yükseltme #179" in qp_sec and "nibG" in qp_sec
    assert "Yükseltme #179" in uk_sec and "for (let q = 0; q < 4; q++)" in uk_sec

    lines = [
        "Meşrû rızâ önündeki engeller kalkmalıdır.",
        "Kadınları boşadığınızda, onlar da bekleme sürelerini tamamladıklarında boşayan kocalarıyla yeniden evlenmelerine engel olmayın. Tam manasıyla bilen Allah'tır, siz ise bilmezsiniz.",
        "Tezkiyye ve tahâret ile yuvalar huzur bulur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-engel-kaldirma-2-232", title="Rızâ ve Tezkiyye")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_232_izdivac_engeli_kaldirma_tezkir_ezka_ather"


def test_director_tr_opener_streak_crowned_scales_and_2_233_locked():
    from pathlib import Path
    from core.director_brain import find_script_flaws
    from core.orchestrator import build_scene_specs

    flaws = find_script_flaws(
        "Sûre tefsiri",
        '```nexus-video\n{"lines": ["İlk ışık doğar.", "İlk ses duyulur.", "İlk kalp açılır.", "Sonra huzur gelir."]}\n```',
        20,
        4,
        {},
    )
    assert any("Art arda 3 sahne aynı kelimeyle başlıyor" in f for f in flaws)

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    sc_sec = vm_src[vm_src.index('case "anim_scales_feather_vs_gold"'):vm_src.index('case "anim_anchor_deep_sea"')]
    assert "Yükseltme #180" in sc_sec and "const panG = ctx.createLinearGradient" in sc_sec

    lines = [
        "Şefkat ve merhamet yeni neslin koruyucusudur.",
        "Emzirmeyi tamamlamak isteyen için analar çocuklarını tam iki yıl emzirirler. Hiç kimse gücünü aşan bir şeyle yükümlü kılınamaz. Bilin ki Allah yaptıklarınızın tamamını görmektedir.",
        "Teşâvür ve terâdî aileye rahmet bereketi getirir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-havleyn-sefkat-2-233", title="Şefkat ve Teşâvür")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_233_havleyn_merhamet_tesavur_teradi_ve_basir"


def test_motor1_arabic_render_snow_hex_lattice_and_2_234_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    assert "Yükseltme #181" in t_src and "{spec.arabicText && (" in t_src

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    sn_sec = vm_src[vm_src.index('case "anim_snow_crystal_dendrite"'):vm_src.index('case "anim_wheat_stalks_sway"')]
    assert "Yükseltme #181" in sn_sec and "for (const hexR of [48, 92])" in sn_sec

    lines = [
        "Vefa ve sabır iddetin vakur sınırıdır.",
        "İçinizden ölenlerin geride bıraktıkları eşleri kendi başlarına dört ay on gün beklerler. Allah yaptığınız her şeyden haberdardır.",
        "Müddet dolunca ma'rûf üzere sükûnetle yol açılır.",
    ]
    specs = build_scene_specs(lines, project_slug="test-vefat-iddeti-2-234", title="Vefa ve Ma'rûf")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_234_vefat_iddeti_dort_ay_on_gun_vefa_ve_habir"


def test_boxless_mushaf_kelime_living_root_pulses_and_2_235_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    mk_sec = t_src[t_src.index('if (engine === "ayet_mushaf_kelime")'):t_src.index('if (engine === "ayet_mushaf_kelime")') + 1200]
    assert "Yükseltme #182" in mk_sec and "#f8f0de" not in mk_sec

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    rt_sec = vm_src[vm_src.index('case "anim_roots_mycelium_network"'):vm_src.index("default:")]
    assert "Yükseltme #182" in rt_sec and "const fFlow =" in rt_sec

    lines = [
        "Edep ve sabır gönül bağının kalkanıdır.",
        "Bu kadınlarla evlenme isteğinizi üstü kapalı bildirmenizde veya içinizde saklamanızda bir sakınca yoktur. Bekleme emri süresine ulaşmadıkça evlenme akdi yapmaya kalkışmayın.",
        "Gafûr ve Halîm olan Allah içinizdeki niyeti bilir.",
    ]
    specs = build_scene_specs(lines, project_slug="test-tariz-maruf-2-235", title="Edep ve Sabır")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_235_tariz_kavl_i_maruf_ukde_edebi_gafur_halim"


def test_boxless_acik_mushaf_fluked_anchor_and_2_236_locked():
    from pathlib import Path
    from core.orchestrator import build_scene_specs

    tv = Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx"
    t_src = tv.read_text(encoding="utf-8")
    am_sec = t_src[t_src.index('if (engine === "ayet_acik_mushaf")'):t_src.index('if (engine === "ayet_nur_mihrab")')]
    assert "Yükseltme #183" in am_sec and "#faf3e3" not in am_sec

    vm = Path(__file__).resolve().parent.parent / "src" / "templates" / "animations" / "visualMotionEngines.ts"
    vm_src = vm.read_text(encoding="utf-8")
    an_sec = vm_src[vm_src.index('case "anim_anchor_deep_sea"'):vm_src.index('case "anim_lighthouse_rotating_beam"')]
    assert "Yükseltme #183" in an_sec and "side * 124, 52" in an_sec

    lines = [
        "Gönül incitmemek ve ikrâmda bulunmak ihsân gereğidir.",
        "Kadınları boşarsanız, onlarla birleşmemiş ve mehir de belirlememiş olursanız malî bir sorumluluğunuz yoktur. Zengin gücü yettiği kadar, eli darda olan da gücü yettiği kadar olmak üzere onlara mâkul gönül alıcı bir şeyler verin.",
        "Muhsinler için ma'rûf üzere ikrâm yüce bir borçtur.",
    ]
    specs = build_scene_specs(lines, project_slug="test-muta-ihsan-2-236", title="Müt'a ve İhsân")
    assert specs[1]["backgroundId"] == "bg_elmalili_002_236_muta_gonul_alma_musi_muktir_ve_muhsinin"


def test_cinema_task1_siyer_verses_and_in_surah_resolver_never_wrong_ayah_1():
    from core.quran_verse_service import parse_verse_ref
    from core.tefsir_fihrist_service import is_fihrist_available

    # 48-kare Kutlu Doğum panosunda yakalanan 2 kritik yanlış 1. âyet düşmesi artık doğru âyetlere kilitlenmeli
    assert parse_verse_ref("Enbiyâ Sûresi'nde Rabbimiz buyurur: Seni ancak âlemlere rahmet gönderdik.") == (21, 107)
    assert parse_verse_ref("Ahzâb Sûresi'ndeki gibi; o, nur saçan bir kandildir.") == (33, 46)
    assert parse_verse_ref("İhlâs Sûresi 1. âyet: De ki O Allah birdir.") == (112, 1)

    if is_fihrist_available():
        # _TEXT_PHRASE_MAP içinde olmayan bir sûre alıntısında dahi 1. âyet yerine sûre içi gerçek âyet bulunmalı
        assert parse_verse_ref("Yûsuf Sûresi'nde buyurulur: Allah'ın rahmetinden ancak kâfirler topluluğu ümit keser.") == (12, 87)


def test_cinema_task2_no_floating_icons_on_cinema_worlds_and_screen_blend_anti_blowout():
    from pathlib import Path

    tv_src = (Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")

    # 1. Tam-sahne sinema dünyalarında ve merkez âyet kartlarında havada asılı slayt ikonları kapatılmalı
    assert "MINIMAL_ICON_BACKGROUNDS" in tv_src
    assert "AMBIENT_LAYER_B_ANIMS" in tv_src
    assert 'textZone !== "center" && (!isCinemaWorld || AMBIENT_LAYER_B_ANIMS.has(animId))' in tv_src
    assert "if (shouldRenderLayerB)" in tv_src

    # 2. Katman D ve orta-plan ışık köprüsü "lighter" yerine fotoğrafik "screen" harmanlama kullanmalı + merkez perde olmalı
    katman_d = tv_src[tv_src.index("KATMAN D (Sinema Motoru Yükseltmesi #135 + #164 + Sinema Görevi #2)"):]
    katman_d_block = katman_d[:3400]
    assert 'ctx.globalCompositeOperation = "screen";' in katman_d_block
    assert 'ctx.globalCompositeOperation = "lighter";' not in katman_d_block
    assert "centerVeil" in katman_d_block


def test_cinema_task3_siyer_smart_matcher_blocks_mismatched_sea_ships_and_locks_sacred_places():
    from core.orchestrator import build_scene_specs

    lines = [
        "Yıl beş yüz yetmiş bir... Mekke gecesi sessizdi.",
        "Karanlık dünyayı sarmış, kalpler merhameti unutmuştu.",
        "Kâbe'nin taşları, beklenen o kutlu şafağı fısıldıyordu.",
        "Rebîülevvel seherinde, göklerin rengi birden değişti.",
        "Mekke sokaklarından yükselen bir nur, ufukları yardı.",
        "Yetim bir bebek doğdu; insanlığın yetimliği bitti.",
        "Kisrâ'nın sarayı sarsıldı, bin yıllık ateş söndü.",
        "Enbiyâ Sûresi'nde Rabbimiz buyurur: Seni ancak âlemlere rahmet gönderdik.",
        "O, Muhammed Mustafa, Aleyhissalâtü Vesselâm...",
        "Hira'da inecek ilk vahiy, o gece filizlendi.",
        "Mekke'den Medine'ye sönmeyen bir rahmet meşalesi yandı.",
        "Ahzâb Sûresi'ndeki gibi; o, nur saçan bir kandildir.",
        "Rabbim bizi... onun ahlâkıyla yaşayan, şefaatine eren kullarından eylesin.",
    ]
    specs = build_scene_specs(
        lines,
        project_slug="test-cinema-task3-kutlu-571",
        title="Yıl 571 · Kutlu Doğum",
        narration_style="siyer_destani",
    )
    bgs = [s["backgroundId"] for s in specs]

    # 1. Hiçbir sahnede alakasız deniz/gemi/nifak/kısas/hac arka planı gelmemeli
    forbidden_tokens = ("ships", "tawhid_sea", "stormy_sea", "_ocean", "nifak", "kisas", "talak", "tesrik", "zilkade", "covenant")
    for idx, bid in enumerate(bgs):
        assert not any(ft in bid for ft in forbidden_tokens), f"Sahne {idx} alakasiz bg aldi: {bid}"

    # 2. Kâbe, Hira, Medine, Kandil ve Rebîülevvel seheri kendi gerçek dünyalarına kilitlenmeli
    assert any(k in bgs[2] for k in ("kaaba", "fil_1")), f"Kabe sahnesi hatali: {bgs[2]}"
    assert any(k in bgs[3] for k in ("dawn", "fecr", "sunrise", "cloud_sea", "violet_twilight", "bismillah")), f"Seher sahnesi hatali: {bgs[3]}"
    assert any(k in bgs[9] for k in ("hira", "cave")), f"Hira sahnesi hatali: {bgs[9]}"
    assert any(k in bgs[10] for k in ("medina", "green_dome", "quba")), f"Medine sahnesi hatali: {bgs[10]}"
    assert any(k in bgs[11] for k in ("lamp", "candle", "mihrab")), f"Kandil sahnesi hatali: {bgs[11]}"
    # 3. Video içi tekrarsızlık korunmalı
    assert len(set(bgs)) == len(bgs)


def test_cinema_task4_modular_cinema_architecture_and_primitives():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    cinema_dir = root / "src" / "templates" / "animations" / "cinema"
    for fname in ("cinemaPrimitives.ts", "siyerMekke.ts", "kozmos.ts", "dogaSu.ts", "index.ts"):
        assert (cinema_dir / fname).is_file(), f"Eksik sinema modulu: {fname}"

    prim_src = (cinema_dir / "cinemaPrimitives.ts").read_text(encoding="utf-8")
    for sym in ("sceneActs", "drawAtmosphericSky", "drawScreenGlow", "drawVolumetricShaft", "drawStarfield", "tracePointedArch", "drawHorizonRidges", "drawHangingLantern"):
        assert f"export function {sym}" in prim_src
    assert 'globalCompositeOperation = "screen"' in prim_src
    assert 'globalCompositeOperation = "lighter"' not in prim_src

    bg_src = (root / "src" / "templates" / "animations" / "backgroundEngines.ts").read_text(encoding="utf-8")
    assert 'from "./cinema"' in bg_src
    assert "renderModularCinemaWorld(bgId, sc" in bg_src


def test_cinema_task5_three_point_lighting_haze_smoke_and_dof_framing():
    from pathlib import Path

    prim_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "cinemaPrimitives.ts"
    ).read_text(encoding="utf-8")

    for fn in (
        "drawThreePointLighting",
        "drawAtmosphericDepthHaze",
        "drawDriftingDustAndSmoke",
        "drawForegroundFramingSilhouette",
        "drawColorTempGrade",
    ):
        assert f"export function {fn}" in prim_src

    for style in ("arch_frame", "cave_mouth", "palm_fronds", "stone_parapet", "courtyard_columns"):
        assert f'"{style}"' in prim_src
    # Asla neon patlatan "lighter" kullanilmamali
    assert 'globalCompositeOperation = "lighter"' not in prim_src


def test_cinema_task6_four_act_flow_and_inter_scene_color_continuity_bridge():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    prim_src = (
        root / "src" / "templates" / "animations" / "cinema" / "cinemaPrimitives.ts"
    ).read_text(encoding="utf-8")
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")

    for fn in ("inferPaletteWarmth", "computeContinuityBridge", "drawCinemaContinuityOverlay"):
        assert f"export function {fn}" in prim_src
    assert 'globalCompositeOperation = "lighter"' not in prim_src

    assert 'from "./animations/cinema"' in tv_src and "drawCinemaContinuityOverlay" in tv_src
    assert "drawCinemaContinuityOverlay(ctx, W, H, p, prevPalette, spec.palette, nextPalette, isCenterText);" in tv_src
    assert "prevPalette={idx > 0 ? sceneSpecs[idx - 1]?.palette : undefined}" in tv_src
    assert "nextPalette={idx < scenes.length - 1 ? sceneSpecs[idx + 1]?.palette : undefined}" in tv_src


def test_cinema_task7_handcrafted_mecca_571_streets_world():
    from pathlib import Path

    sm_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "siyerMekke.ts"
    ).read_text(encoding="utf-8")

    assert '"bg_mecca_571_dawn_streets"' in sm_src
    assert '"bg_ibrahim_barren_valley_mecca"' in sm_src
    for fn in (
        "drawAtmosphericSky",
        "drawStarfield",
        "drawHorizonRidges",
        "drawAtmosphericDepthHaze",
        "drawVolumetricShaft",
        "drawHangingLantern",
        "drawThreePointLighting",
        "drawDriftingDustAndSmoke",
        "drawForegroundFramingSilhouette",
        "drawColorTempGrade",
    ):
        assert fn in sm_src
    # Neon patlatan lighter blend kullanilmamali
    assert 'globalCompositeOperation = "lighter"' not in sm_src


def test_cinema_task8_handcrafted_kaaba_3d_sanctuary_world():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    sm_src = (root / "src" / "templates" / "animations" / "cinema" / "siyerMekke.ts").read_text(encoding="utf-8")
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")

    for bid in (
        "bg_kaaba_courtyard",
        "bg_kaaba_sacred_sanctuary",
        "bg_fil_1_kaaba_protected_571",
        "bg_bakara_kaaba_foundations_rise",
        "bg_maide_kaaba_qiyam_pillar",
    ):
        assert f'"{bid}"' in sm_src

    assert "function renderKaabaSanctuary3D" in sm_src
    assert "drawPerspectiveBand" in sm_src
    assert "courtyard_columns" in sm_src
    assert 'globalCompositeOperation = "lighter"' not in sm_src
    assert "if (renderModularCinemaWorld(bgId, sc))" in tv_src


def test_cinema_task9_handcrafted_hira_cave_and_nur_mountain_world():
    from pathlib import Path

    sm_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "siyerMekke.ts"
    ).read_text(encoding="utf-8")

    for bid in ("bg_alak_1_hira_iqra_first_revelation", "bg_hira_cave_horizon", "bg_cave_light"):
        assert f'"{bid}"' in sm_src
    assert "function renderHiraCaveNurMountain" in sm_src
    assert '"cave_mouth"' in sm_src
    assert "farKaabaX" in sm_src
    assert 'globalCompositeOperation = "lighter"' not in sm_src


def test_cinema_task10_handcrafted_medina_green_dome_world():
    from pathlib import Path

    sm_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "siyerMekke.ts"
    ).read_text(encoding="utf-8")

    for bid in (
        "bg_medina_green_dome_dawn",
        "bg_prophets_green_dome",
        "bg_tevbe_quba_mosque_dawn",
        "bg_medina_alley",
    ):
        assert f'"{bid}"' in sm_src
    assert "function renderMedinaGreenDome" in sm_src
    assert '"palm_fronds"' in sm_src
    assert "palmPositions" in sm_src
    assert 'globalCompositeOperation = "lighter"' not in sm_src


def test_cinema_task11_handcrafted_kisra_palace_extinguished_fire_world():
    from pathlib import Path
    from core.scene_composer import resolve_place_theme_pool

    sm_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "siyerMekke.ts"
    ).read_text(encoding="utf-8")

    assert '"bg_kisra_palace_extinguished_fire"' in sm_src
    assert "function renderKisraPalaceExtinguishedFire" in sm_src
    assert '"extinguished_fire_smoke"' in sm_src
    assert "battlementCount = 14" in sm_src
    assert 'globalCompositeOperation = "lighter"' not in sm_src

    pool = resolve_place_theme_pool("Kisrâ'nın sarayı sarsıldı, bin yıllık ateş söndü.")
    assert pool and pool[0] == "bg_kisra_palace_extinguished_fire"


def test_cinema_task13_v3_pano_audit_fixes_mecca_visibility_family_uniqueness_no_sky_ripples_and_subtitle_contrast():
    from pathlib import Path
    from core.orchestrator import build_scene_specs
    from core.scene_composer import visual_renderer_family

    root = Path(__file__).resolve().parent.parent
    sm_src = (root / "src" / "templates" / "animations" / "cinema" / "siyerMekke.ts").read_text(encoding="utf-8")
    kz_src = (root / "src" / "templates" / "animations" / "cinema" / "kozmos.ts").read_text(encoding="utf-8")
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    tx_src = (root / "src" / "templates" / "animations" / "textMotionEngines.tsx").read_text(encoding="utf-8")

    # 1. Mekke 571 sokaklarinda arch_frame yerine stone_parapet + ozgun Medine sokagi
    assert "function renderMedinaLanternAlley" in sm_src
    assert '"stone_parapet"' in sm_src
    # 2. Dikey perde gorunumlu 3 eski arka plan gercek ufuklu gokyuzu/bulut sinemasina yukseltildi
    for bid in ("bg_cloud_sea", "bg_violet_twilight_cirrus", "bg_velvet_noir_vignette"):
        assert f'"{bid}"' in kz_src
    assert "function renderDawnCloudHorizon" in kz_src
    # 3. Gokyuzunde havada asili anim_drop_ripples kapatildi + pasif altyazi kontrast tabani yukseltildi
    amb_sec = tv_src[tv_src.index("AMBIENT_LAYER_B_ANIMS"):tv_src.index("AMBIENT_LAYER_B_ANIMS") + 420]
    assert "anim_drop_ripples" not in amb_sec
    assert "rgba(248,250,252,0.78)" in tv_src
    assert "rgba(241,245,249,0.76)" in tx_src

    # 4. Ayni videoda ayni visual_renderer_family (ornegin 2x kaaba_3d veya 2x medina_dome) tekrar etmemeli
    lines = [
        "Yıl beş yüz yetmiş bir... Mekke gecesi sessizdi.",
        "Karanlık dünyayı sarmış, kalpler merhameti unutmuştu.",
        "Kâbe'nin taşları, beklenen o kutlu şafağı fısıldıyordu.",
        "Rebîülevvel seherinde, göklerin rengi birden değişti.",
        "Mekke sokaklarından yükselen bir nur, ufukları yardı.",
        "Yetim bir bebek doğdu; insanlığın yetimliği bitti.",
        "Kisrâ'nın sarayı sarsıldı, bin yıllık ateş söndü.",
        "Enbiyâ Sûresi'nde Rabbimiz buyurur: Seni ancak âlemlere rahmet gönderdik.",
        "O, Muhammed Mustafa, Aleyhissalâtü Vesselâm...",
        "Hira'da inecek ilk vahiy, o gece filizlendi.",
        "Mekke'den Medine'ye sönmeyen bir rahmet meşalesi yandı.",
        "Ahzâb Sûresi'ndeki gibi; o, nur saçan bir kandildir.",
        "Rabbim bizi... onun ahlâkıyla yaşayan, şefaatine eren kullarından eylesin.",
    ]
    specs = build_scene_specs(lines, project_slug="test-task13-family-uniq", title="Kutlu Doğum", narration_style="siyer_destani")
    fams = [visual_renderer_family(s["backgroundId"]) for s in specs]
    assert fams.count("kaaba_3d") <= 1, f"kaaba_3d tekrar etti: {fams}"
    assert fams.count("medina_dome") <= 1, f"medina_dome tekrar etti: {fams}"


def test_cinema_task14_handcrafted_hicret_desert_sevr_world():
    from pathlib import Path

    ds_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "dogaSu.ts"
    ).read_text(encoding="utf-8")

    for bid in ("bg_desert_dunes", "bg_desert_camp", "bg_sandstorm_golden_dunes", "bg_canyon_stars"):
        assert f'"{bid}"' in ds_src
    assert "function renderHicretDesertSevr" in ds_src
    assert '"desert_dust"' in ds_src
    assert '"cave_mouth"' in ds_src
    assert 'globalCompositeOperation = "lighter"' not in ds_src


def test_cinema_task15_handcrafted_stormy_sea_and_lighthouse_world():
    from pathlib import Path

    ds_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "dogaSu.ts"
    ).read_text(encoding="utf-8")

    for bid in (
        "bg_stormy_sea_lighthouse",
        "bg_coastal_lighthouse",
        "bg_ocean_moon",
        "bg_nur_40_abyss_stacked_waves",
        "bg_hud_noah_ark_cudi_dawn",
    ):
        assert f'"{bid}"' in ds_src
    assert "function renderStormySeaLighthouse" in ds_src
    assert "sailBillow" in ds_src
    assert "sweepAng" in ds_src
    assert 'globalCompositeOperation = "lighter"' not in ds_src


def test_cinema_task16_handcrafted_deep_cosmos_and_milkyway_world():
    from pathlib import Path

    kz_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "kozmos.ts"
    ).read_text(encoding="utf-8")

    for bid in (
        "bg_milkyway",
        "bg_nebula",
        "bg_red_supergiant_nebula",
        "bg_fatiha_alemin_cosmos",
        "bg_bakara_gayb_starfield",
        "bg_polar_star_trails",
    ):
        assert f'"{bid}"' in kz_src
    assert "function renderDeepCosmosMilkyWay" in kz_src
    assert "dustLane" in kz_src
    assert "nebCenters" in kz_src
    assert 'globalCompositeOperation = "lighter"' not in kz_src


def test_cinema_task17_handcrafted_paradise_valley_and_crystal_river_world():
    from pathlib import Path

    ds_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "dogaSu.ts"
    ).read_text(encoding="utf-8")

    for bid in (
        "bg_fatiha_rahmet_valley",
        "bg_sunrise_valley",
        "bg_olive_grove_dawn",
        "bg_forest_cypress",
        "bg_oasis_palm_starlight",
        "bg_bamboo_zen_stream",
    ):
        assert f'"{bid}"' in ds_src
    assert "function renderParadiseValleyRiver" in ds_src
    assert "drawCypress" in ds_src
    assert "drawOliveTree" in ds_src
    assert "riverCenterPts" in ds_src
    assert 'globalCompositeOperation = "lighter"' not in ds_src


def test_cinema_task18_handcrafted_calligraphy_scholar_desk_world():
    from pathlib import Path

    kz_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "kozmos.ts"
    ).read_text(encoding="utf-8")

    for bid in (
        "bg_scriptorium_parchment_desk",
        "bg_mushaf_parchment",
        "bg_ottoman_calligraphy_hall",
        "bg_library",
        "bg_warm_parchment_night",
        "bg_bakara_kitab_light_vault",
    ):
        assert f'"{bid}"' in kz_src
    assert "function renderCalligraphyScholarDesk" in kz_src
    assert "rahleX" in kz_src
    assert "inkX" in kz_src
    assert 'globalCompositeOperation = "lighter"' not in kz_src


def test_cinema_task19_handcrafted_quds_and_aqsa_world():
    from pathlib import Path

    sm_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "siyerMekke.ts"
    ).read_text(encoding="utf-8")

    for bid in (
        "bg_aqsa_courtyard_twilight",
        "bg_jerusalem_golden_rock_dawn",
        "bg_isra_haram_to_aqsa_night",
    ):
        assert f'"{bid}"' in sm_src
    assert "function renderQudsAqsaIsra" in sm_src
    assert "stepCount = 10" in sm_src
    assert "drawFacet" in sm_src
    assert 'globalCompositeOperation = "lighter"' not in sm_src


def test_cinema_task20_handcrafted_mizan_and_eternity_horizon_world():
    from pathlib import Path

    kz_src = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "templates"
        / "animations"
        / "cinema"
        / "kozmos.ts"
    ).read_text(encoding="utf-8")

    for bid in (
        "bg_fatiha_yevmiddin_horizon",
        "bg_sirat_mustakim_lightpath",
        "bg_nisa_nuran_mubina_radiance",
        "bg_horizon_infinity_mirror",
        "bg_mirror_salt_flats",
    ):
        assert f'"{bid}"' in kz_src
    assert "function renderMizanHorizon" in kz_src
    assert "partGap" in kz_src
    assert "mirrorG" in kz_src
    assert 'globalCompositeOperation = "lighter"' not in kz_src


def test_cinema_task21_storyboard_five_act_arc_and_shot_scale_continuity():
    from core.orchestrator import build_scene_specs

    lines = [
        "Yıl beş yüz yetmiş bir... Mekke gecesi sessizdi.",
        "Karanlık dünyayı sarmış, kalpler merhameti unutmuştu.",
        "Kâbe'nin taşları, beklenen o kutlu şafağı fısıldıyordu.",
        "Rebîülevvel seherinde, göklerin rengi birden değişti.",
        "Mekke sokaklarından yükselen bir nur, ufukları yardı.",
        "Yetim bir bebek doğdu; insanlığın yetimliği bitti.",
        "Kisrâ'nın sarayı sarsıldı, bin yıllık ateş söndü.",
        "Enbiyâ Sûresi'nde Rabbimiz buyurur: Seni ancak âlemlere rahmet gönderdik.",
        "O, Muhammed Mustafa, Aleyhissalâtü Vesselâm...",
        "Hira'da inecek ilk vahiy, o gece filizlendi.",
        "Mekke'den Medine'ye sönmeyen bir rahmet meşalesi yandı.",
        "Ahzâb Sûresi'ndeki gibi; o, nur saçan bir kandildir.",
        "Rabbim bizi... onun ahlâkıyla yaşayan, şefaatine eren kullarından eylesin.",
    ]
    specs = build_scene_specs(lines, project_slug="test-task21-storyboard", title="Yıl 571 · Kutlu Doğum", narration_style="siyer_destani")
    assert len(specs) == 13
    # 5-perdeli sinema film arkı açılıştan finale tüm perdeleri kapsamalı
    acts = [s["actId"] for s in specs]
    assert acts[0] == "ACT_1_HOOK"
    assert acts[-1] == "ACT_5_SEAL_SERENITY"
    assert {"ACT_1_HOOK", "ACT_2_RISING_WORLD", "ACT_3_TURN_REVELATION", "ACT_4_CLIMAX_AWE", "ACT_5_SEAL_SERENITY"}.issubset(set(acts))
    # Açılış geniş plan, final sükûnet geniş planı, ardışık sahnelerde aynı çekim ölçeği tekrarı yok
    scales = [s["shotScale"] for s in specs]
    assert scales[0] == "WIDE_ESTABLISHING"
    assert scales[-1] == "WIDE_SERENE_HOLD"
    for i in range(1, len(scales)):
        assert scales[i] != scales[i - 1], f"Ardisik ayni cekim olcegi tekrari: {i-1}->{i} ({scales[i]})"
    # Kutsal âyet sahnelerinde 0.40 sn dramatik sessizlik bayrağı ve gece->şafak renk sıcaklığı eğrisi
    assert specs[0]["colorTempTarget"] < specs[-1]["colorTempTarget"]
    quote_specs = [s for s in specs if s.get("isQuote")]
    assert quote_specs and all(s.get("dramaticPauseBefore") and s.get("pauseDurationSec") == 0.40 for s in quote_specs)
    assert all("cameraDirective" in s["storyboard"] and s["storyboard"]["continuityNote"] for s in specs)


def test_cinema_task22_three_layer_25d_depth_parallax_and_emotion_camera():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    ct_src = (root / "src" / "templates" / "animations" / "cameraAndTransitions.ts").read_text(encoding="utf-8")
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")

    assert "export interface ThreeLayerParallaxRig" in ct_src
    assert "export function computeThreeLayerParallaxCamera" in ct_src
    assert "quoteDamp" in ct_src
    assert "actLiftY" in ct_src and '"ACT_4_CLIMAX_AWE"' in ct_src
    assert "const camRig = computeThreeLayerParallaxCamera(" in tv_src
    assert "spec.actId" in tv_src
    assert "camRig.far.panX" in tv_src
    assert "camRig.near.panX" in tv_src


def test_cinema_task23_cinematic_sfx_library_ducking_and_04s_dramatic_silence(tmp_path):
    import wave
    from pathlib import Path
    from core.orchestrator import build_scene_specs
    from core.sfx_library_service import (
        ALLOWED_NON_MELODIC_TYPES,
        build_cinematic_audio_plan,
        is_sfx_library_available,
        render_cinema_sfx_bed_wav,
    )

    lines = [
        "Yıl beş yüz yetmiş bir... Mekke gecesi sessizdi.",
        "Kisrâ'nın sarayı sarsıldı, bin yıllık ateş söndü.",
        "Enbiyâ Sûresi'nde Rabbimiz buyurur: Seni ancak âlemlere rahmet gönderdik.",
        "Rabbim bizi onun ahlâkıyla yaşayan kullarından eylesin.",
    ]
    specs = build_scene_specs(lines, project_slug="test-task23-audio", title="Yıl 571 · Kutlu Doğum", narration_style="siyer_destani")
    plan = build_cinematic_audio_plan(specs, title="Yıl 571 · Kutlu Doğum", narration_style_id="siyer_destani", non_melodic_only=True)

    # 1. Kritik âyet öncesinde 0.40 sn dramatik sessizlik penceresi üretilmeli
    assert plan["silenceWindows"] and all(sw["durationSec"] == 0.40 for sw in plan["silenceWindows"])

    # 2. 1.953 seslik kütüphane mevcutsa seçilen tüm sesler %100 melodisiz (gurultu/tonal) ve gerçek stereo WAV üretilebilir olmalı
    if is_sfx_library_available():
        assert plan["ambientBed"] is not None
        assert plan["ambientBed"]["sesTipi"] in ALLOWED_NON_MELODIC_TYPES
        assert len(plan["cues"]) == len(specs)
        assert all(c["sesTipi"] in ALLOWED_NON_MELODIC_TYPES for c in plan["cues"])
        out_wav = tmp_path / "cinema_sfx_bed.wav"
        res_path = render_cinema_sfx_bed_wav(
            plan,
            words=[{"w": "Mekke", "s": 0.4, "e": 1.2}, {"w": "rahmet", "s": 8.4, "e": 9.2}],
            total_duration_sec=16.0,
            output_wav_path=str(out_wav),
        )
        assert res_path and out_wav.is_file()
        with wave.open(str(out_wav), "rb") as wf:
            assert wf.getnchannels() == 2
            assert wf.getframerate() == 44100
            assert wf.getnframes() >= 44100 * 15

    tv_src = (Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    assert "cinemaSfxBedFile" in tv_src
    assert "sp?.dramaticPauseBefore" in tv_src
    assert "audioMix?.ambientGain" in tv_src


def test_katalog_k01_schema_and_taxonomy_ready():
    import json
    import sqlite3
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    schema_p = root / "katalog" / "sema" / "katalog_schema.sql"
    tax_p = root / "katalog" / "sema" / "etiket_taksonomisi.json"
    assert schema_p.is_file() and tax_p.is_file()

    # Şema bellek içi SQLite + FTS5 veritabanında hatasız derlenmeli
    conn = sqlite3.connect(":memory:")
    conn.executescript(schema_p.read_text(encoding="utf-8"))
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    for tbl in ("varliklar", "ses_detaylari", "etiketler", "varlik_etiketleri", "sure_ayet_eslesmeleri", "kurallar", "varlik_iliskileri", "varliklar_fts"):
        assert tbl in tables, f"Eksik tablo: {tbl}"
    conn.close()

    tax = json.loads(tax_p.read_text(encoding="utf-8"))
    rule_codes = {r["kod"] for r in tax["zorunlu_kurallar"]}
    assert {"ONLY_HANEFI_FIGURELESS", "NO_MELODIC_DEFAULT", "VOICE_0069_IMMUTABLE", "MAX_3_SFX_LAYERS"}.issubset(rule_codes)
    assert len(tax["sfx_kategori_klasor_haritasi"]) == 34


def test_katalog_k02_organized_1953_sfx_archive_and_manifest():
    import json
    from pathlib import Path
    from core.sfx_library_service import resolve_sfx_entry

    root = Path(__file__).resolve().parent.parent
    sfx_root = root / "katalog" / "veri" / "sfx_kutuphanesi"
    manifest_p = sfx_root / "manifest.json"
    assert manifest_p.is_file()

    m = json.loads(manifest_p.read_text(encoding="utf-8"))
    assert m["total_sounds"] == 1953
    assert m["missing_sounds"] == 0
    assert m["category_folder_count"] == 34
    assert m["non_melodic_count"] == 1864
    assert m["guides_count"] >= 100

    # Proje içi düzenli klasörden doğrudan çözülmeli (melodik olan engellenmeli)
    entry = resolve_sfx_entry("SFX-UZ-ZNR-02", non_melodic_only=True)
    assert entry is not None
    assert "katalog" in entry["abs_path"] and Path(entry["abs_path"]).is_file()
    melodic_sample = next((x["id"] for x in m["items"] if x.get("ses_tipi") == "melodik"), None)
    if melodic_sample:
        assert resolve_sfx_entry(melodic_sample, non_melodic_only=True) is None


def test_katalog_k03_etl_builds_nexus_katalog_db_and_fts5_search(tmp_path):
    import sqlite3
    from katalog.araclar.katalog_olustur import build_nexus_katalog_db, norm_ascii

    db_path = tmp_path / "nexus_katalog_test.db"
    summary = build_nexus_katalog_db(db_path)

    # 1. Tam 2.751 varlık (478 bg + 150 anim + 75 text + 36 tr + 28 pt + 24 cam + 7 style + 1.953 sfx) eksiksiz yüklenmeli
    assert summary["total_varliklar"] == 2751
    assert summary["counts_by_tur"] == {
        "bg": 478,
        "anim": 150,
        "text": 75,
        "transition": 36,
        "particle": 28,
        "camera": 24,
        "style": 7,
        "sfx": 1953,
    }
    assert summary["ses_detaylari_count"] == 1953
    assert summary["kurallar_count"] >= 8
    assert db_path.is_file()

    # 2. SQLite + FTS5 sorgusu diyakritikli ve normalizeli aramalarda doğru varlıkları bulmalı
    conn = sqlite3.connect(str(db_path))
    try:
        cnt = conn.execute("SELECT COUNT(*) FROM varliklar").fetchone()[0]
        assert cnt == 2751
        flagship_cnt = conn.execute("SELECT COUNT(*) FROM varliklar WHERE kalite_sinifi='flagship_faz2'").fetchone()[0]
        assert flagship_cnt >= 50

        hits_mekke = [
            r[0]
            for r in conn.execute(
                "SELECT varlik_id FROM varliklar_fts WHERE varliklar_fts MATCH ? LIMIT 25",
                (norm_ascii("mekke"),),
            ).fetchall()
        ]
        assert "bg_mecca_571_dawn_streets" in hits_mekke

        hits_kisra = [
            r[0]
            for r in conn.execute(
                "SELECT varlik_id FROM varliklar_fts WHERE varliklar_fts MATCH ? LIMIT 25",
                (norm_ascii("Kisrâ"),),
            ).fetchall()
        ]
        assert "bg_kisra_palace_extinguished_fire" in hits_kisra

        non_melodic_loops = conn.execute(
            "SELECT COUNT(*) FROM ses_detaylari WHERE ses_tipi IN ('gurultu','tonal') AND dongu=1"
        ).fetchone()[0]
        assert non_melodic_loops >= 90
    finally:
        conn.close()


def test_katalog_k04_integrity_validator_and_tagging_rules_doc():
    from pathlib import Path
    from katalog.araclar.dogrula import validate_nexus_katalog_db

    root = Path(__file__).resolve().parent.parent
    doc_p = root / "katalog" / "ETIKETLEME_KURALLARI.md"
    assert doc_p.is_file()
    doc_txt = doc_p.read_text(encoding="utf-8")
    for rule in ("ONLY_HANEFI_FIGURELESS", "NO_MELODIC_DEFAULT", "VOICE_0069_IMMUTABLE", "NO_DUPLICATE_RENDERER_FAMILY"):
        assert rule in doc_txt

    res = validate_nexus_katalog_db()
    assert res["ok"] is True, f"Katalog dogrulama hatalari: {res['errors']}"
    assert res["checks"]["sqlite_integrity"] == "ok"
    assert res["checks"]["sfx_files_verified"] == 1953
    assert res["checks"]["fts_sync_count"] == 2751
    assert all(cnt > 0 for cnt in res["checks"]["fts_smoke_hits"].values())


def test_katalog_k05_114_surah_and_famous_ayah_siyer_bridge():
    import json
    import sqlite3
    from katalog.araclar.katalog_olustur import DEFAULT_DB_PATH

    con = sqlite3.connect(str(DEFAULT_DB_PATH))
    try:
        cnt_114 = con.execute(
            "SELECT COUNT(DISTINCT sure_no) FROM sure_ayet_eslesmeleri WHERE sure_no BETWEEN 1 AND 114 AND ayet_no IS NULL"
        ).fetchone()[0]
        assert cnt_114 == 114

        total_rows = con.execute("SELECT COUNT(*) FROM sure_ayet_eslesmeleri").fetchone()[0]
        assert total_rows >= 133

        # Enbiyâ 21:107, Alak 96:1 ve Siyer 571 doğrudan el emeği flagship arkaplan + melodisiz 3-katman ses içermeli
        row_21_107 = con.execute(
            "SELECT oncelikli_bg_ids, oncelikli_sfx_zemin, oncelikli_sfx_gecis, oncelikli_sfx_vurgu "
            "FROM sure_ayet_eslesmeleri WHERE sure_no=21 AND ayet_no=107"
        ).fetchone()
        assert row_21_107 is not None
        assert "bg_nisa_nuran_mubina_radiance" in json.loads(row_21_107[0])
        assert "SFX-SR-ENB-01" in json.loads(row_21_107[2])

        row_96_1 = con.execute(
            "SELECT oncelikli_bg_ids, oncelikli_sfx_gecis FROM sure_ayet_eslesmeleri WHERE sure_no=96 AND ayet_no=1"
        ).fetchone()
        assert row_96_1 is not None
        assert "bg_alak_1_hira_iqra_first_revelation" in json.loads(row_96_1[0])
        assert "SFX-SR-ALK-01" in json.loads(row_96_1[1])

        row_571 = con.execute(
            "SELECT oncelikli_bg_ids, oncelikli_sfx_zemin FROM sure_ayet_eslesmeleri WHERE sure_no=0 AND ayet_no=571"
        ).fetchone()
        assert row_571 is not None and "bg_mecca_571_dawn_streets" in json.loads(row_571[0])
    finally:
        con.close()


def test_katalog_k06_fts5_search_and_production_kit_solver():
    import json
    import subprocess
    import sys
    from pathlib import Path
    from core.katalog_service import resolve_production_kit, resolve_storyboard_recipes, search_catalog

    # 1. Nûr Sûresi 34. Âyet tam üretim reçetesi (ikinci çağrı warm cache < 25 ms katalog)
    _ = resolve_production_kit("Nur Suresi 34. ayet", include_verse_details=False)
    nur34 = resolve_production_kit("Nur Suresi 34. ayet", include_verse_details=True)
    assert nur34["ok"] is True
    assert nur34["surah_no"] == 24 and nur34["ayah_no"] == 34
    assert nur34["water_context"] is False
    assert nur34["voice_lock"]["ses_id"] == "0069"
    assert nur34["catalog_query_ms"] < 60.0

    rec34 = nur34["recipe"]
    assert rec34["bg"] is not None
    assert rec34["bg"]["kategori"] != "SU"
    assert rec34["bg"]["kalite_sinifi"] == "flagship_faz2"
    assert rec34["anim"] is None and "NO_FLOATING_ICON_ON_CINEMA_WORLD" in rec34["anim_suppressed_reason"]
    assert rec34["text"]["kategori"] == "KUTSAL_PENCERE"
    assert rec34["sfx"]["gecis"]["id"].startswith("SFX-SR-NRS-")
    for layer_key in ("zemin", "gecis", "vurgu"):
        sfx_item = rec34["sfx"][layer_key]
        assert sfx_item is not None
        assert sfx_item["melodisiz_uygun"] == 1
        assert sfx_item["sfx_detay"]["ses_tipi"] in ("gurultu", "tonal")
        assert sfx_item["eksiksiz_mi"] is True

    # 2. Nûr 24:40 su bağlamında SU dünyasına izin verilmeli
    nur40 = resolve_production_kit("Nur 24:40 engin deniz dalgalari", include_verse_details=False)
    assert nur40["water_context"] is True
    assert nur40["recipe"]["bg"]["id"] == "bg_nur_40_abyss_stacked_waves"

    # 3. 571 Mekke & Siyer olayında başka sûre SR jeneriği yerine Siyer geçişi seçilmeli
    siyer571 = resolve_production_kit("571 Mekke safagi Kutlu Dogum", include_verse_details=False)
    assert siyer571["recipe"]["bg"]["id"] == "bg_mecca_571_dawn_streets"
    assert not siyer571["recipe"]["sfx"]["gecis"]["id"].startswith("SFX-SR-")

    # 4. Varsayılan arama 0 melodik döndürür; allow_melodic=True açılınca gerçek melodik (SFX-UI-NTF-02) listelenir
    sfx_strict = search_catalog("SFX-UI-NTF-02 iki notali bildirim", tur="sfx", limit=20, allow_melodic=False)
    assert all(it["sfx_detay"]["ses_tipi"] in ("gurultu", "tonal") for it in sfx_strict["items"])
    assert not any(it["id"] == "SFX-UI-NTF-02" for it in sfx_strict["items"])
    sfx_open = search_catalog("SFX-UI-NTF-02", tur="sfx", limit=10, allow_melodic=True)
    assert any(it["id"] == "SFX-UI-NTF-02" and it["sfx_detay"]["ses_tipi"] == "melodik" for it in sfx_open["items"])

    # 5. Çoklu sahne reçetesi renderer_ailesi tekrar etmez
    multi = resolve_storyboard_recipes(
        ["571 Mekke safagi", "Kabe korumasi", "Hira ilk vahiy", "Kisra sarayi sarsintisi", "Medine Yesil Kubbe"],
        topic="Kutlu Dogum",
    )
    fams = [m["recipe"]["bg"]["renderer_ailesi"] for m in multi]
    assert len(fams) == len(set(fams)), f"Tekrar eden aile bulundu: {fams}"

    # 6. CLI `katalog/araclar/sorgula.py --json`
    root = Path(__file__).resolve().parent.parent
    proc = subprocess.run(
        [sys.executable, str(root / "katalog" / "araclar" / "sorgula.py"), "Nur Suresi 34. ayet", "--json", "--hizli"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    cli_json = json.loads(proc.stdout)
    assert cli_json["ok"] is True and cli_json["surah_no"] == 24 and cli_json["ayah_no"] == 34


def test_katalog_k07_master_guides_and_five_specialist_docs():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    expected_docs = {
        root / "katalog" / "README.md": ["2.749", "1.953", "ONLY_HANEFI_FIGURELESS", "VOICE_0069_IMMUTABLE"],
        root / "katalog" / "KULLANIM_KILAVUZU.md": ["resolve_production_kit", "search_catalog", "resolve_storyboard_recipes", "sorgula.py"],
        root / "katalog" / "rehberler" / "01_gorsel_dunyalar_rehberi.md": ["flagship_faz2", "siyerMekke.ts", "kozmos.ts", "dogaSu.ts", "screen"],
        root / "katalog" / "rehberler" / "02_ses_kutuphanesi_rehberi.md": ["1.864", "MAX_3_SFX_LAYERS", "SR_sure_setleri", "UZ_uzun_zeminler", "-0.9 dBFS"],
        root / "katalog" / "rehberler" / "03_kuran_tefsir_baglanti_rehberi.md": ["sure_ayet_eslesmeleri", "133", "24:34", "24:40", "kuran_master_fihrist_v2.db"],
        root / "katalog" / "rehberler" / "04_kurgu_storyboard_rehberi.md": ["FIVE_ACT_META", "SHOT_SCALE_DIRECTIVES", "0.40 sn", "NO_DUPLICATE_RENDERER_FAMILY"],
        root / "katalog" / "rehberler" / "05_tipografi_ve_kamera_rehberi.md": ["textMotionEngines.tsx", "tr_zoom_in", "cam_zoom_in", "runtime_id", "contemplative_still_breathe"],
    }
    for doc_path, required_terms in expected_docs.items():
        assert doc_path.is_file(), f"Eksik K-07 dokumani: {doc_path}"
        content = doc_path.read_text(encoding="utf-8")
        assert len(content) >= 600
        for term in required_terms:
            assert term in content, f"{doc_path.name} icinde eksik anahtar terim: {term}"


def test_katalog_k08_scene_composer_and_orchestrator_fts5_integration():
    from pathlib import Path
    from core.orchestrator import build_katalog_summary, build_scene_specs
    from core.scene_composer import visual_renderer_family

    lines = [
        "Mekke ufuklarında şafak sökerken yıl beş yüz yetmiş birdi,",
        "Kâbe-i Muazzama üzerinde rahmet bulutları toplandı,",
        "O gece Medâin'de Kisrâ sarayı sarsıldı ve bin yıllık ateş söndü,",
        "Hira'da ilk vahiy nuru kalplere indirildi,",
        "Rabbim bizi âlemlere rahmet olan Nebî'nin ümmetinden eylesin.",
    ]
    specs = build_scene_specs(lines, "test-k08-siyer", title="Kutlu Doğum 571")
    assert len(specs) == 5

    families = [visual_renderer_family(s["backgroundId"]) for s in specs]
    assert len(families) == len(set(families)), f"Tekrar eden aile: {families}"
    assert "bg_kisra_palace_extinguished_fire" in [s["backgroundId"] for s in specs]

    gecis_ids = []
    vurgu_ids = []
    for sp in specs:
        km = sp.get("katalogMatchInfo") or {}
        assert km.get("selectedBgId")
        assert km.get("waterContext") is False
        assert sp.get("backgroundCategory") != "SU"
        sfx = sp.get("katalogSfxLayers") or {}
        for rk in ("zemin", "gecis", "vurgu"):
            item = sfx.get(rk)
            assert item is not None, f"Eksik SFX katmani: {rk}"
            assert item["melodisiz_uygun"] == 1
            assert item["ses_tipi"] in ("gurultu", "tonal")
            assert Path(item["disk_yolu"]).is_file()
        gecis_ids.append(sfx["gecis"]["id"])
        vurgu_ids.append(sfx["vurgu"]["id"])

    # Ardışık sahnelerde geçiş/vurgu tekrarlanmamalı
    assert len(set(gecis_ids)) >= 4, f"Gecis tekrari fazla: {gecis_ids}"
    assert len(set(vurgu_ids)) >= 4, f"Vurgu tekrari fazla: {vurgu_ids}"

    summary = build_katalog_summary(specs)
    assert summary["engine"] == "sqlite_fts5_k08"
    assert summary["katalogMatchedScenes"] == 5
    assert summary["nonMelodicLocked"] is True
    assert "0069" in summary["voiceLock"]
    assert "NO_MELODIC_DEFAULT" in summary["rulesApplied"]


def test_katalog_k09_3layer_stereo_sfx_mixer_and_ducking(tmp_path):
    import hashlib
    import wave
    from core.orchestrator import build_scene_specs
    from core.sfx_mixer_service import build_3layer_mix_plan, render_3layer_master_sfx_wav

    lines = [
        "Mekke ufuklarında şafak sökerken yıl beş yüz yetmiş birdi,",
        "Kâbe-i Muazzama üzerinde rahmet bulutları toplandı,",
        "O gece Medâin'de Kisrâ sarayı sarsıldı ve bin yıllık ateş söndü,",
        "Hira'da ilk vahiy nuru kalplere indirildi,",
        "Rabbim bizi âlemlere rahmet olan Nebî'nin ümmetinden eylesin.",
    ]
    # Konuşma aralıklarıyla kelimeler (konuşma dışı nefes + dramatik sessizlik kıyaslanabilsin diye)
    words = [
        {"w": "Mekke", "s": 0.4, "e": 1.1},
        {"w": "ufuklarında", "s": 1.15, "e": 2.1},
        {"w": "Kâbe", "s": 4.2, "e": 5.6},
        {"w": "Kisrâ", "s": 8.4, "e": 9.8},
        {"w": "Hira", "s": 12.6, "e": 14.0},
        {"w": "Rabbim", "s": 16.5, "e": 18.4},
    ]
    specs = build_scene_specs(lines, "test-k09-sfx", title="Kutlu Doğum 571", words=words, duration=20.0)
    # Perde 4 / sahne 3 öncesi dramatik sessizliği garanti et
    specs[2]["dramaticPauseBefore"] = True
    specs[2]["pauseDurationSec"] = 0.40

    # Kilitli anlatıcı #0069 bayt-dokunulmazlık probu (geçici sahte dosya SHA-256 doğrulaması)
    fake_0069 = tmp_path / "narrator_0069_probe.wav"
    with wave.open(str(fake_0069), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(b"\x10\x00" * 4410)
    sha_before = hashlib.sha256(fake_0069.read_bytes()).hexdigest()

    # Melodik öğenin asla kabul edilmediğini doğrula
    plan = build_3layer_mix_plan(specs, title="Kutlu Doğum 571", non_melodic_only=True)
    assert plan["nonMelodicVerified"] is True
    assert plan["maxSimultaneousLayers"] == 3
    assert len(plan["silenceWindows"]) >= 1
    assert any(abs(sw["durationSec"] - 0.40) < 0.05 for sw in plan["silenceWindows"])

    out_wav = tmp_path / "cinema_sfx_master_k09.wav"
    res = render_3layer_master_sfx_wav(
        specs,
        words=words,
        total_duration_sec=20.0,
        output_wav_path=str(out_wav),
        title="Kutlu Doğum 571",
        narrator_wav_path=str(fake_0069),
        non_melodic_only=True,
    )
    assert res["ok"] is True
    assert out_wav.is_file() and out_wav.stat().st_size > 100_000
    assert res["channels"] == 2
    assert res["narratorUntouched"] is True
    assert hashlib.sha256(fake_0069.read_bytes()).hexdigest() == sha_before

    m = res["metrics"]
    assert m["nonMelodicVerified"] is True
    assert m["maxSimultaneousLayers"] == 3
    assert m["gecisCuesPlaced"] >= 3
    assert m["vurguCuesPlaced"] >= 2
    assert m["withinCeiling"] is True and m["peakDbfs"] <= -0.89
    assert m["measuredSpeechDuckingDb"] is not None and m["measuredSpeechDuckingDb"] <= -8.0
    assert m["silenceMinGain"] is not None and m["silenceMinGain"] <= 0.15


def test_katalog_k08_compose_scene_plan_and_katalog_recipe_matrix():
    from core.orchestrator import build_scene_specs
    from core.scene_composer import compose_scene_plan

    lines = [
        "571 yılının seherinde Mekke sokakları derin bir bekleyiş içindedir.",
        "Kâbe-i Muazzama'nın temelleri üzerine sabahın ilk nuru doğar.",
        "Hira mağarasında İkra emriyle insanlığa yeni bir sayfa açılır.",
        "Medine'de Kubbe-i Hadrâ etrafında rahmet ve sekînet yayılır.",
    ]
    segments = [
        {"start": float(i * 4), "end": float((i + 1) * 4), "text": txt, "words": [{"w": w, "s": i * 4.0, "e": i * 4.0 + 0.3, "c": i} for w in txt.split()]}
        for i, txt in enumerate(lines)
    ]
    seg_quotes = [{"isQuote": i == 2, "quoteType": "verse" if i == 2 else None} for i in range(len(lines))]
    plan = compose_scene_plan(segments, seg_quotes, {}, topic="571 Kutlu Doğum")
    assert len(plan) == 4
    for p in plan:
        assert "katalogRecipe" in p
        kr = p["katalogRecipe"]
        assert kr is not None
        assert kr["bgId"]
        assert all(s["melodisiz_uygun"] == 1 for s in kr["sfxLayers"].values() if s)

    specs = build_scene_specs(lines, project_slug="test_k08_katalog", title="571 Kutlu Doğum")
    assert len(specs) == 4
    fams = [sp["katalogMatchInfo"]["rendererFamily"] for sp in specs if sp.get("katalogMatchInfo")]
    assert len(fams) == len(specs)
    assert len(set(fams)) == len(fams), f"Aynı renderer ailesi tekrarladı: {fams}"
    for sp in specs:
        assert "katalogSfxLayers" in sp
        layers = sp["katalogSfxLayers"]
        assert layers.get("zemin") and layers.get("gecis") and layers.get("vurgu")
        for role in ("zemin", "gecis", "vurgu"):
            assert layers[role]["melodisiz_uygun"] == 1
            assert layers[role]["ses_tipi"] in ("gurultu", "tonal")


def test_katalog_k10_orchestrator_and_tsx_master_sfx_sync(tmp_path):
    import hashlib
    import wave
    from pathlib import Path
    from core.orchestrator import build_master_sfx_props_bundle, build_scene_specs

    lines = [
        "571 seherinde Mekke sokaklarına nûr doğarken,",
        "Kâbe-i Muazzama üzerinde sekînet tecellî etti,",
        "Kisrâ sarayının burçları o gece sarsılıp ateşi söndü,",
        "Rabbim bizi Rahmet Peygamberinin yolundan ayırmasın.",
    ]
    words = [
        {"w": "Mekke", "s": 0.4, "e": 1.2},
        {"w": "Kâbe", "s": 4.3, "e": 5.3},
        {"w": "Kisrâ", "s": 8.4, "e": 9.4},
        {"w": "Rabbim", "s": 12.4, "e": 13.6},
    ]
    specs = build_scene_specs(lines, "test-k10-sync", title="Kutlu Doğum 571", words=words, duration=16.0)
    specs[2]["dramaticPauseBefore"] = True
    specs[2]["pauseDurationSec"] = 0.40

    narrator_probe = tmp_path / "narrator_0069.wav"
    with wave.open(str(narrator_probe), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(b"\x12\x00" * 4410)
    sha_before = hashlib.sha256(narrator_probe.read_bytes()).hexdigest()

    bundle = build_master_sfx_props_bundle(
        specs,
        words=words,
        duration=16.0,
        project_slug="test-k10-sync",
        public_project_dir=str(tmp_path),
        title="Kutlu Doğum 571",
        narration_style_id="siyer_destani",
        narrator_wav_path=str(narrator_probe),
        enable_sfx=True,
    )
    assert bundle["cinemaSfxBedFile"] == "test-k10-sync/cinema_sfx_bed.wav"
    assert (tmp_path / "cinema_sfx_bed.wav").is_file()
    meta = bundle["masterSfxMeta"]
    assert meta["mode"] == "master_3layer_stereo_k10"
    assert meta["nonMelodicVerified"] is True
    assert meta["maxSimultaneousLayers"] == 3
    assert meta["narratorUntouched"] is True
    assert "0069" in meta["voiceLock"]
    assert meta["peakDbfs"] is not None and meta["peakDbfs"] <= -0.89
    assert meta["measuredSpeechDuckingDb"] is not None and meta["measuredSpeechDuckingDb"] <= -8.0
    assert hashlib.sha256(narrator_probe.read_bytes()).hexdigest() == sha_before

    # Disabled fallback doğrulaması
    disabled_bundle = build_master_sfx_props_bundle(
        specs, words=words, duration=16.0, project_slug="test-k10-sync",
        public_project_dir=str(tmp_path), enable_sfx=False,
    )
    assert disabled_bundle["cinemaSfxBedFile"] == ""
    assert disabled_bundle["masterSfxMeta"]["mode"] == "disabled"

    # Remotion TefekkurVideo.tsx tek parça master şerit + çakışmasızlık bağlantısı
    tsx_src = (Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    for token in ("masterSfxMeta?:", "katalogSummary?:", "voiceMixMul", "hasMasterSfxBed", "!hasMasterSfxBed"):
        assert token in tsx_src, f"TefekkurVideo.tsx icinde eksik K-10 baglantisi: {token}"


def test_katalog_k11_viral_hook_8_10s_rhythm_and_reels_safe_zones():
    import re
    from pathlib import Path
    from core.cinema_storyboard import apply_cinema_storyboard

    # 14 sahneli ~58 sn tam video simülasyonu
    specs = [
        {
            "sceneIndex": i,
            "startSec": round(i * 4.15, 2),
            "endSec": round((i + 1) * 4.15, 2),
            "backgroundId": f"bg_test_{i}",
            "backgroundName": f"Mekân {i}",
            "editorRole": "HOOK_OPENING" if i == 0 else ("FINALE_SEAL" if i == 13 else "DEEP_CONTEMPLATION"),
            "isQuote": i in (6, 10),
        }
        for i in range(14)
    ]
    apply_cinema_storyboard(specs, title="Kutlu Doğum 571")

    # 1. İlk 0-3 sn viral kanca
    assert specs[0]["viralHook"] == {
        "enabled": True,
        "windowSec": [0.0, 3.0],
        "hookType": "optical_horizon_reveal",
    }
    assert all(sp["viralHook"] is None for sp in specs[1:])

    # 2. Her 8-10 sn'de görsel ritim değişimi
    rhythm_times = [sp["startSec"] for sp in specs if sp.get("visualRhythmChange")]
    assert len(rhythm_times) >= 5, f"8-10sn ritim vurusu yetersiz: {rhythm_times}"
    prev_t = 0.0
    for rt in rhythm_times:
        assert 8.0 <= (rt - prev_t) <= 12.5, f"Ritim araligi bozuldu: {rt} - {prev_t}"
        prev_t = rt

    # 3. Reels/Shorts/TikTok güvenli alan sözleşmesi (eski bottom: 112..205 veya top: 82 olmamalı)
    tsx_src = (Path(__file__).resolve().parent.parent / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    assert "REELS_SAFE_ZONE" in tsx_src
    assert "bottomPx: 300" in tsx_src
    assert "topPx: 180" in tsx_src
    assert "rightPx: 116" in tsx_src
    for forbidden in ("bottom: 112,", "bottom: 168,", "bottom: 196,", "bottom: 198,", "bottom: 200,", "bottom: 205,", "top: 82,"):
        assert not re.search(rf"\b{re.escape(forbidden)}", tsx_src), f"Guvenli alan disi kalinti bulundu: {forbidden}"


def test_katalog_k13_nur_24_34_live_end_to_end_audit(tmp_path):
    from core.katalog_service import resolve_production_kit
    from core.orchestrator import build_katalog_summary, build_master_sfx_props_bundle, build_scene_specs
    from core.scene_composer import visual_renderer_family

    # 1. Tekil Nûr Sûresi 24:34 sorgusu
    kit = resolve_production_kit("Nur Suresi 34. ayet", include_verse_details=True)
    assert kit["surah_no"] == 24 and kit["ayah_no"] == 34
    assert kit["water_context"] is False
    assert kit["recipe"]["bg"]["kalite_sinifi"] == "flagship_faz2"
    assert kit["recipe"]["bg"]["kategori"] != "SU"
    assert kit["recipe"]["sfx"]["gecis"]["id"].startswith("SFX-SR-NRS-")

    # 2. Çok sahneli Nûr 24:34 üretim paketi + 3-katmanlı miksaj denetimi (sıfır API/TTS kotası)
    nur34_lines = [
        "Andolsun ki size gerçeği apaçık bildiren âyetler indirdik,",
        "Nûr Sûresi otuz dördüncü âyette Rabbimiz bize seslenir:",
        "Sizden önce gelip geçen ümmetlerden ibretli misaller verdik,",
        "Takvâ sahipleri için dosdoğru bir öğüt ve hidâyet kaynağı kıldık,",
        "Rabbim kalbimizi Nûr'unun ışığıyla ve Kur'ân'ın öğüdüyle diriltsin.",
    ]
    words = []
    t = 0.40
    for ci, ln in enumerate(nur34_lines):
        for tok in ln.split():
            words.append({"w": tok, "s": round(t, 2), "e": round(t + 0.32, 2), "c": ci})
            t += 0.36
        t += 0.45
    total_dur = round(t + 0.5, 2)

    specs = build_scene_specs(
        nur34_lines,
        "audit-nur-24-34",
        title="Nûr Sûresi 24:34 · Apaçık Âyetler",
        words=words,
        duration=total_dur,
    )
    assert len(specs) == 5

    # Renderer ailesi tekrarsız + asla başka sûreye ait SFX-SR-* sızmamalı
    fams = [visual_renderer_family(sp["backgroundId"]) for sp in specs]
    assert len(fams) == len(set(fams)), f"Aile tekrari: {fams}"
    for sp in specs:
        assert sp["backgroundCategory"] != "SU"
        sfx = sp.get("katalogSfxLayers") or {}
        zemin = sfx.get("zemin") or {}
        gecis = sfx.get("gecis") or {}
        vurgu = sfx.get("vurgu") or {}
        assert zemin["dongu"] is True or zemin["sure_sn"] >= 8.0 or zemin["id"].startswith("SFX-UZ-")
        assert all(item["melodisiz_uygun"] == 1 for item in (zemin, gecis, vurgu) if item)
        for item in (zemin, gecis, vurgu):
            if item and item["id"].startswith("SFX-SR-"):
                assert item["id"].startswith("SFX-SR-NRS-"), f"Yanlis sure SR jenerigi: {item['id']}"

    bundle = build_master_sfx_props_bundle(
        specs,
        words=words,
        duration=total_dur,
        project_slug="audit-nur-24-34",
        public_project_dir=str(tmp_path),
        title="Nûr Sûresi 24:34",
        narration_style_id="ayet_tezhip",
        enable_sfx=True,
    )
    meta = bundle["masterSfxMeta"]
    assert (tmp_path / "cinema_sfx_bed.wav").is_file()
    assert meta["mode"] == "master_3layer_stereo_k10"
    assert meta["nonMelodicVerified"] is True
    assert meta["peakDbfs"] is not None and meta["peakDbfs"] <= -0.89
    assert meta["measuredSpeechDuckingDb"] is not None and meta["measuredSpeechDuckingDb"] <= -8.0

    summary = build_katalog_summary(specs)
    assert summary["nonMelodicLocked"] is True
    assert summary["katalogMatchedScenes"] == 5


def test_katalog_k16_siyer_no_false_surah_sfx_and_mecca_medina_guard():
    from core.katalog_service import resolve_production_kit
    from core.orchestrator import build_scene_specs

    # 1. 'bir nur' ve 'Muhammed Mustafa' geçen Siyer cümleleri sahte Nûr/Muhammed Sûresi jeneriği (SFX-SR-*) tetiklememeli
    kit_mekke_nur = resolve_production_kit("Mekke sokaklarından yükselen bir nur, ufukları yardı.", include_verse_details=False)
    assert kit_mekke_nur["surah_no"] is None
    assert not kit_mekke_nur["recipe"]["sfx"]["gecis"]["id"].startswith("SFX-SR-")
    assert not kit_mekke_nur["recipe"]["bg"]["id"].startswith("bg_medina_")

    kit_muhammed = resolve_production_kit("O, Muhammed Mustafa, Aleyhissalâtü Vesselâm...", include_verse_details=False)
    assert kit_muhammed["surah_no"] is None
    assert not kit_muhammed["recipe"]["sfx"]["gecis"]["id"].startswith("SFX-SR-")

    # 2. Açık sûre geçen cümleler ise gerçek SR jeneriğini korumalı
    kit_ahzab = resolve_production_kit("Ahzâb Sûresi'ndeki gibi; o, nur saçan bir kandildir.", include_verse_details=False)
    assert kit_ahzab["surah_no"] == 33
    assert kit_ahzab["recipe"]["sfx"]["gecis"]["id"].startswith("SFX-SR-AHZ-")

    # 3. Kutlu Doğum akışında 'Mekke sokaklarından...' sahnesine asla bg_medina_alley seçilmemeli
    specs = build_scene_specs(
        [
            "Yıl beş yüz yetmiş bir... Mekke gecesi sessizdi.",
            "Kâbe'nin taşları, beklenen o kutlu şafağı fısıldıyordu.",
            "Mekke sokaklarından yükselen bir nur, ufukları yardı.",
            "Mekke'den Medine'ye sönmeyen bir rahmet meşalesi yandı.",
        ],
        "test-k16-guard",
        title="Kutlu Doğum 571",
    )
    assert specs[2]["backgroundId"] == "bg_mecca_571_dawn_streets"
    assert not specs[2]["backgroundId"].startswith("bg_medina_")

    from core.scene_composer import resolve_place_theme_pool
    mekke_pool = resolve_place_theme_pool("Mekke sokaklarından yükselen bir nur, ufukları yardı.")
    assert "bg_medina_alley" not in mekke_pool
    assert mekke_pool[0] == "bg_mecca_571_dawn_streets"


def test_katalog_k19_isra_17_1_and_bakara_2_255_kursi_audit(tmp_path):
    from core.katalog_service import resolve_production_kit
    from core.orchestrator import build_katalog_summary, build_master_sfx_props_bundle, build_scene_specs

    # 1. İsrâ 17:1 (Kudüs Mescid-i Aksâ)
    kit_isra = resolve_production_kit("İsrâ Sûresi 1. ayet Kudüs Mescid-i Aksâ", include_verse_details=True)
    assert kit_isra["surah_no"] == 17 and kit_isra["ayah_no"] == 1
    assert kit_isra["recipe"]["bg"]["id"] in ("bg_isra_haram_to_aqsa_night", "bg_aqsa_courtyard_twilight", "bg_jerusalem_golden_rock_dawn")
    assert kit_isra["recipe"]["sfx"]["gecis"]["id"].startswith("SFX-SR-ISR-")
    assert len(kit_isra["verse_info"]["arabicWords"]) >= 15

    # 2. Âyetü'l-Kürsî (2:255 yazılı veya yazılı olmadan tam tanınsın + zemin her zaman uzun döngü olsun)
    kit_kursi_txt = resolve_production_kit("Âyetü'l-Kürsî meali azamet", include_verse_details=True)
    assert kit_kursi_txt["surah_no"] == 2 and kit_kursi_txt["ayah_no"] == 255
    assert kit_kursi_txt["recipe"]["sfx"]["gecis"]["id"].startswith("SFX-SR-AKR-")
    zemin_k = kit_kursi_txt["recipe"]["sfx"]["zemin"]
    assert zemin_k["sfx_detay"]["dongu"] is True or zemin_k["sfx_detay"]["sure_sn"] >= 12.0

    # 3. Çok sahneli Kudüs / İsrâ videosunda Medine Yeşil Kubbesi sızmamalı
    isra_lines = [
        "Bir gece kulunu Mescid-i Harâm'dan Mescid-i Aksâ'ya yürüten Rabbimiz münezzehtir,",
        "İsrâ Sûresi birinci âyette Kudüs ve Kubbetü's-Sahra bereketle anılır,",
        "O kutlu beldenin çevresini nûr ve hikmetle mübarek kıldık,",
        "Rabbim gönüllerimizi Mescid-i Aksâ'nın sekînetiyle huzura erdirsin.",
    ]
    words = []
    t = 0.4
    for ci, ln in enumerate(isra_lines):
        for tok in ln.split():
            words.append({"w": tok, "s": round(t, 2), "e": round(t + 0.32, 2), "c": ci})
            t += 0.36
        t += 0.45
    specs = build_scene_specs(isra_lines, "audit-k19-isra", title="İsrâ 17:1 · Kudüs", words=words, duration=round(t + 0.5, 2))
    assert not any(sp["backgroundId"].startswith("bg_medina_") or sp["backgroundId"] == "bg_prophets_green_dome" for sp in specs)
    bundle = build_master_sfx_props_bundle(
        specs, words=words, duration=round(t + 0.5, 2),
        project_slug="audit-k19-isra", public_project_dir=str(tmp_path),
        title="İsrâ 17:1 · Kudüs", enable_sfx=True,
    )
    meta = bundle["masterSfxMeta"]
    assert meta["nonMelodicVerified"] is True
    assert meta["measuredSpeechDuckingDb"] is not None and meta["measuredSpeechDuckingDb"] <= -8.0
    assert build_katalog_summary(specs)["nonMelodicLocked"] is True


def test_katalog_k21_highlight_and_typography_contrast_protection():
    from pathlib import Path
    import re

    root = Path(r"E:\aiajanvideo")
    tsx = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    tr_pos = tsx.find("{trOut.overlayStyle ? (")
    text_pos = tsx.find("<SceneTextEngineOverlay")
    assert 0 < tr_pos < text_pos, "Optik gecis flasi metin/altyazi katmaninin altinda kalmali"
    assert "rgba(3, 7, 16, 0.56)" in tsx and "centerVeil" in tsx

    cam_ts = (root / "src" / "templates" / "animations" / "cameraAndTransitions.ts").read_text(encoding="utf-8")
    for kind, cap in (("flash_gold", 0.40), ("flash_white_nur", 0.40), ("flash_emerald", 0.40)):
        blk = cam_ts.split(f'case "{kind}":')[1].split("break;")[0]
        nums = [float(m.group(1)) for m in re.finditer(r"clamp\([^,]+,\s*0,\s*(0\.\d+)\)", blk)]
        assert nums and max(nums) <= cap

    be_ts = (root / "src" / "templates" / "animations" / "backgroundEngines.ts").read_text(encoding="utf-8")
    mishkat = be_ts.split('case "mishkat_crystal_lamp":')[1].split("break;")[0]
    assert 'wallWash.addColorStop(0, withAlpha("#fef3c7"' in mishkat
    assert 'withAlpha("#ffffff", 0.42 + nurBloom * 0.45)' not in mishkat


def test_katalog_k23_zemin_rotation_and_uz_drone_continuity():
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_katalog_summary, build_scene_specs

    lines = [
        "Yıl beş yüz yetmiş bir... Mekke gecesi sessizdi.",
        "Karanlık dünyayı sarmış, kalpler merhameti unutmuştu.",
        "Kâbe'nin taşları, beklenen o kutlu şafağı fısıldıyordu.",
        "Rebîülevvel seherinde, göklerin rengi birden değişti.",
        "Mekke sokaklarından yükselen bir nur, ufukları yardı.",
        "Yetim bir bebek doğdu; insanlığın yetimliği bitti.",
        "Kisrâ'nın sarayı sarsıldı, bin yıllık ateş söndü.",
        "Enbiyâ Sûresi'nde Rabbimiz buyurur: Seni ancak âlemlere rahmet gönderdik.",
        "O, Muhammed Mustafa, Aleyhissalâtü Vesselâm...",
        "Hira'da inecek ilk vahiy, o gece filizlendi.",
        "Mekke'den Medine'ye sönmeyen bir rahmet meşalesi yandı.",
        "Ahzâb Sûresi'ndeki gibi; o, nur saçan bir kandildir.",
        "Rabbim bizi... onun ahlâkıyla yaşayan kullarından eylesin.",
    ]
    words = []
    t = 0.35
    for ci, ln in enumerate(lines):
        for tok in ln.split():
            words.append({"w": tok, "s": round(t, 2), "e": round(t + 0.32, 2), "c": ci})
            t += 0.35
        t += 0.45
    specs = build_scene_specs(
        lines,
        "audit-k23-zemin",
        title="Yıl 571 · Kutlu Doğum",
        words=words,
        duration=round(t + 0.5, 2),
        narration_style=get_narration_style("siyer_destani"),
    )
    zemins = [sp["katalogSfxLayers"]["zemin"] for sp in specs]
    z_ids = [z["id"] for z in zemins]
    assert len(set(z_ids)) >= 10
    assert all(z_ids[i] != z_ids[i + 1] for i in range(len(z_ids) - 1))
    assert all(z["sure_sn"] >= 12.0 or z["id"].startswith("SFX-UZ-") for z in zemins)
    assert build_katalog_summary(specs)["uniqueSfxIdsCount"] >= 35


def test_katalog_k25_rms_equalization_and_vad_ducking(tmp_path):
    import hashlib
    import wave
    import numpy as np
    from core.sfx_mixer_service import render_3layer_master_sfx_wav
    from core.scene_composer import compose_scene_plan

    # Aralıksız (0.0 gap) kelime zaman damgaları olsa bile gerçek anlatıcı WAV nefes boşluklarını tanı
    narr_wav = tmp_path / "narrator_mock.wav"
    sr = 16000
    dur_s = 12.0
    t_arr = np.linspace(0.0, dur_s, int(dur_s * sr), endpoint=False, dtype=np.float32)
    voice = 0.28 * np.sin(2.0 * np.pi * 220.0 * t_arr).astype(np.float32)
    # İlk ve ikinci ara 1.2 sn gerçek nefes boşluğu bırak
    voice[int(2.4 * sr) : int(3.6 * sr)] = 0.0
    voice[int(7.2 * sr) : int(8.6 * sr)] = 0.0
    pcm = np.clip(voice * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(narr_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    sha_before = hashlib.sha256(narr_wav.read_bytes()).hexdigest()

    segs = [
        {"text": "Mekke ufuklarında şafak sökerken.", "startSec": 0.0, "endSec": 4.0},
        {"text": "Hira mağarasında ilk nur yükseldi.", "startSec": 4.0, "endSec": 8.0},
        {"text": "Medine gönülleri rahmetle buluştu.", "startSec": 8.0, "endSec": 12.0},
    ]
    quotes = [{"isQuote": False}, {"isQuote": True, "quoteType": "verse"}, {"isQuote": False}]
    plan = compose_scene_plan(segs, quotes, {"recent_bg": [], "recent_anim": [], "recent_text": []}, narration_style={"id": "siyer_destani"})
    specs = []
    for idx, p in enumerate(plan):
        specs.append({
            "sceneIndex": idx,
            "startSec": idx * 4.0,
            "endSec": (idx + 1) * 4.0,
            "dramaticPauseBefore": idx == 1,
            "isQuote": bool(quotes[idx].get("isQuote")),
            "actId": "ACT_3_TURN_REVELATION" if idx == 1 else "ACT_2_RISING_WORLD",
            "katalogSfxLayers": (p.get("katalogRecipe") or {}).get("sfxLayers") or {},
        })
    # Kelimeler aralıksız [0.0 -> 11.9] yayılsın (0-gap simülasyonu)
    cont_words = [
        {"w": f"kelime{k}", "s": round(k * 0.98, 2), "e": round((k + 1) * 0.98, 2), "c": k // 4}
        for k in range(12)
    ]
    res = render_3layer_master_sfx_wav(
        specs, cont_words, dur_s, str(tmp_path / "out_sfx.wav"),
        narrator_wav_path=str(narr_wav),
    )
    assert res["ok"] is True
    assert hashlib.sha256(narr_wav.read_bytes()).hexdigest() == sha_before
    assert res["metrics"]["measuredSpeechDuckingDb"] is not None
    assert res["metrics"]["measuredSpeechDuckingDb"] <= -8.0
    assert res["metrics"]["withinCeiling"] is True


def test_katalog_k28_quds_three_compositions_no_fil571_leak_and_isra_17_1_quote():
    from pathlib import Path
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_scene_specs, detect_quote_and_source

    sm_src = (Path(r"E:\aiajanvideo") / "src" / "templates" / "animations" / "cinema" / "siyerMekke.ts").read_text(encoding="utf-8")
    assert "function drawAqsaAblaqArchColonnade" in sm_src
    assert "KOMPOZİSYON 1 (`isra_night`)" in sm_src
    assert "KOMPOZİSYON 2 (`golden_dawn`)" in sm_src
    assert "KOMPOZİSYON 3 (`aqsa_twilight`)" in sm_src

    q_isra = detect_quote_and_source("İsrâ Sûresi 17:1 buyurur: Çevresini mübarek kıldığımız Mescid-i Aksâ'ya...")
    assert q_isra["isQuote"] is True and q_isra["quoteSource"] == "İSRÂ SÛRESİ · 1"

    lines = [
        "Bir gece kulunu Mescid-i Harâm'dan Mescid-i Aksâ'ya yürüten Rabbimiz münezzehtir.",
        "İsrâ Sûresi 1. ayette Kudüs ve Kubbetü's-Sahra şafağı bereketle anılır.",
        "İsrâ Sûresi 17:1 buyurur: Çevresini mübarek kıldığımız Mescid-i Aksâ'ya...",
        "Âyetü'l-Kürsî Bakara 2:255 azametinde: O, Hayy ve Kayyûm olan Allah'tır.",
        "Göklerde ve yerde ne varsa hepsi O'nun mülkü ve rahmeti altındadır.",
        "Rabbim gönüllerimizi Mescid-i Aksâ'nın sekîneti ve Kur'ân nûruyla aydınlatsın.",
    ]
    words = []
    cur = 0.4
    for ci, ln in enumerate(lines):
        for tok in ln.split():
            words.append({"w": tok, "s": round(cur, 2), "e": round(cur + 0.30, 2), "c": ci})
            cur += 0.34
        cur += 0.50
    specs = build_scene_specs(
        lines, "audit-k28-unittest", title="İsrâ 17:1 · Kudüs & Âyetü'l-Kürsî",
        words=words, duration=round(cur + 0.6, 2), narration_style=get_narration_style("ayet_tezhip"),
    )
    assert specs[2]["isQuote"] is True and specs[2]["quoteSource"] == "İSRÂ SÛRESİ · 1" and specs[2].get("arabicText")
    assert specs[3]["isQuote"] is True and specs[3]["quoteSource"] == "BAKARA SÛRESİ · 255" and specs[3].get("arabicText")
    assert specs[3]["backgroundId"] in {"bg_bakara_ayetel_kursi_throne_cosmos", "bg_fatiha_alemin_cosmos", "bg_nisa_nuran_mubina_radiance", "bg_cosmic_orbit", "bg_stars_timeflow"}
    assert not specs[5]["backgroundId"].startswith(("bg_fil_1_", "bg_kaaba_", "bg_medina_"))


def test_katalog_k29_long_arabic_rtl_fluent_typography():
    from pathlib import Path

    tsx = (Path(r"E:\aiajanvideo") / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    assert "const getArabicAyahTypo" in tsx
    assert "isLongArabicAyah" in tsx
    assert "!isLongArabicAyah && spec.arabicWords" in tsx
    assert tsx.count("getArabicAyahTypo(") >= 2
    assert 'unicodeBidi: "plaintext"' in tsx


def test_katalog_k30_multi_genre_10_surahs_and_web_studio_audit(tmp_path):
    from fastapi.testclient import TestClient
    from core.orchestrator import build_katalog_summary, build_master_sfx_props_bundle, build_scene_specs
    from web.server import app

    cases = [
        ("Fatiha 1:1", ["Fâtiha Sûresi 1:1 besmele ile başlar.", "Rahmân ve Rahîm olan Allah'a hamdolsun.", "Âlemlerin Rabbi bize sırat-ı müstakimi göstersin."], "SFX-SR-FTH-"),
        ("Rahman 55:13", ["Rahmân Sûresi gökleri ve yeri dengeyle kurdu.", "Rahmân Sûresi 55:13 buyurur: Rabbinizin hangi nimetlerini yalanlarsınız?", "Her iki doğunun Rabbi nimetleriyle kuşatır."], "SFX-SR-RHM-"),
        ("Yasin 36:58", ["Yâsîn Sûresi kalbin derinliklerine seslenir.", "Yâsîn Sûresi 36:58 buyurur: Çok merhametli Rab'den selâm vardır.", "Sonsuz hikmet sahibi Kur'ân karanlığı aydınlatır."], "SFX-SR-YSN-"),
        ("Kehf 18:10", ["Kehf Sûresi 18:10 mağara ehlinin duasıdır.", "Rabbimiz katından bize rahmet ver ve doğruluk nasip et.", "Zamanın ötesinde mağara sükûneti tefekküre çağırır."], "SFX-SR-KHF-"),
        ("Hadis Buhari", ["Hadis-i şerif gönülleri yumuşatan rahmet pınarıdır.", "Efendimiz buyurdu ki: Merhamet etmeyene merhamet olunmaz. (Buhârî)", "Kalplerimizde merhamet ve şefkat daim olsun."], "SFX-BS-"),
    ]
    for title, lines, expected_sr_prefix in cases:
        words = []
        cur = 0.4
        for ci, ln in enumerate(lines):
            for tok in ln.split():
                words.append({"w": tok, "s": round(cur, 2), "e": round(cur + 0.30, 2), "c": ci})
                cur += 0.34
            cur += 0.55
        dur = round(cur + 0.6, 2)
        slug = "k30-" + title.lower().replace(" ", "-").replace(":", "-")
        specs = build_scene_specs(lines, slug, title=title, words=words, duration=dur)
        bundle = build_master_sfx_props_bundle(specs, words=words, duration=dur, project_slug=slug, public_project_dir=str(tmp_path / slug), title=title, enable_sfx=True)
        meta = bundle["masterSfxMeta"]
        assert meta["nonMelodicVerified"] is True
        assert meta["measuredSpeechDuckingDb"] is not None and meta["measuredSpeechDuckingDb"] <= -8.0
        assert build_katalog_summary(specs)["resolvedSfxCount"] == 9
        assert any(((s.get("katalogSfxLayers") or {}).get("gecis") or {}).get("id", "").startswith(expected_sr_prefix) for s in specs)
        assert any(s.get("isQuote") for s in specs)

    client = TestClient(app)
    assert client.get("/api/katalog/stats").status_code == 200
    assert client.get("/api/katalog/search?q=kudus&limit=5").status_code == 200
    assert client.get("/api/katalog/recipe?q=Isra+17:1").status_code == 200
    assert client.post("/api/katalog/storyboard_preview", json={"lines": ["Kudüs İsrâ 17:1.", "Âyetü'l-Kürsî Bakara 2:255."], "title": "Test"}).status_code == 200


def test_katalog_k31_narrow_elmalili_filter_and_asr_ihlas_mulk_purity():
    from core.orchestrator import build_scene_specs

    asr_specs = build_scene_specs(
        ["Asr Sûresi 103:1 zamanın kıymetine dikkat çeker.", "Andolsun asra ki, insan gerçekten ziyandadır."],
        "k31-asr", title="Asr 103:1", duration=10.0,
    )
    assert asr_specs[0]["backgroundId"] == "bg_asr_1_flowing_time_horizon"
    assert not any(tok in s["backgroundId"] for s in asr_specs for tok in ("tahrif", "ketm", "lagv", "dirar", "talak", "taqlid"))

    ihlas_specs = build_scene_specs(
        ["İhlâs Sûresi 112:1 tevhidin saf özüdür.", "De ki: O Allah birdir, Samed'dir, hiçbir şeye muhtaç değildir."],
        "k31-ihlas", title="İhlâs 112:1", duration=10.0,
    )
    assert ihlas_specs[0]["backgroundId"] == "bg_ihlas_1_tawhid_pure_unity"
    assert "taqlid" not in ihlas_specs[1]["backgroundId"]

    mulk_specs = build_scene_specs(
        ["Mülk Sûresi 67:3 yedi göğü tabaka tabaka yaratan Allah'ı anlatır."],
        "k31-mulk", title="Mülk 67:3", duration=6.0,
    )
    assert mulk_specs[0]["backgroundId"] in {"bg_zariyat_47_expanding_cosmos", "bg_fatiha_alemin_cosmos", "bg_enam_ibrahim_star_moon_sun", "bg_fussilet_53_horizons_soul"}


def test_katalog_k33_kisra_guard_and_quds_serenity_backup():
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_scene_specs

    lines = [
        "Bir gece kulunu Mescid-i Harâm'dan Mescid-i Aksâ'ya yürüten Rabbimiz münezzehtir.",
        "İsrâ Sûresi 1. ayette Kudüs ve Kubbetü's-Sahra şafağı bereketle anılır.",
        "İsrâ Sûresi 17:1 buyurur: Çevresini mübarek kıldığımız Mescid-i Aksâ'ya...",
        "Âyetü'l-Kürsî Bakara 2:255 azametinde: O, Hayy ve Kayyûm olan Allah'tır.",
        "Göklerde ve yerde ne varsa hepsi O'nun mülkü ve rahmeti altındadır.",
        "Rabbim gönüllerimizi Mescid-i Aksâ'nın sekîneti ve Kur'ân nûruyla aydınlatsın.",
    ]
    specs = build_scene_specs(
        lines, "audit-k33-quds", title="İsrâ 17:1 · Kudüs & Âyetü'l-Kürsî",
        duration=24.0, narration_style=get_narration_style("ayet_tezhip"),
    )
    assert specs[5]["backgroundId"] not in ("bg_kisra_palace_extinguished_fire", "bg_volcanic_obsidian_mist")
    assert specs[5]["backgroundId"] in {"bg_mosque_skyline", "bg_rum_sekine_tranquil_horizon", "bg_nisa_nuran_mubina_radiance", "bg_aqsa_courtyard_twilight", "bg_jerusalem_golden_rock_dawn", "bg_isra_haram_to_aqsa_night"}


def test_katalog_k37_no_sr_duplicate_in_vurgu_layer():
    from core.katalog_service import resolve_production_kit

    for prompt, sr_prefix in (
        ("Mülk Sûresi 67:3 semâların uyumunu anlatır", "SFX-SR-MLK-"),
        ("İhlâs Sûresi 112:1 tevhid nuru", "SFX-SR-IHL-"),
        ("Âyetü'l-Kürsî Bakara 2:255 azamet", "SFX-SR-AKR-"),
        ("İsrâ Sûresi 17:1 Kudüs Mescid-i Aksâ", "SFX-SR-ISR-"),
        ("Asr Sûresi 103:1 zaman ve salih amel", "SFX-SR-ASU-"),
    ):
        kit = resolve_production_kit(prompt)
        sfx = kit["recipe"]["sfx"]
        assert sfx["gecis"]["id"].startswith(sr_prefix)
        assert not sfx["vurgu"]["id"].startswith("SFX-SR-"), f"{prompt} vurgu katmaninda ikinci SR jenerigi secilmemeli: {sfx['vurgu']['id']}"
        assert not sfx["vurgu"]["id"].startswith("SFX-UZ-")
        assert sfx["zemin"]["id"] != sfx["gecis"]["id"] != sfx["vurgu"]["id"]


def test_katalog_k39_quote_badges_and_hadith_selection():
    from pathlib import Path
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_scene_specs

    lines = [
        "Asr Sûresi 103:1 zamanın kıymetine dikkat çeker: Andolsun ikindi vaktine.",
        "Mülk Sûresi 67:3 buyurur: Yedi göğü tabaka tabaka tam uyumla yaratan O'dur.",
        "Gözünü semâya çevir, Rahmân'ın yaratışında en ufak bir çatlak görebilir misin?",
        "İhlâs Sûresi 112:1 tevhidin saf özüdür: De ki, O Allah birdir, Samed'dir.",
        "Efendimiz buyurdu ki: Merhamet etmeyene merhamet olunmaz. (Buhârî)",
        "Rabbimiz ömrümüzü ihlas, tefekkür ve salih amellerle bereketlendirsin.",
    ]
    specs = build_scene_specs(
        lines, "audit-k39-hadith-badges", title="Asr 103:1 · Mülk 67:3 · İhlâs",
        duration=25.0, narration_style=get_narration_style("tefekkur_hikmet"),
    )
    assert specs[0]["isQuote"] is True and specs[0]["quoteSource"] == "ASR SÛRESİ · 1"
    assert specs[1]["isQuote"] is True and specs[1]["quoteSource"] == "MÜLK SÛRESİ · 3"
    assert specs[3]["isQuote"] is True and specs[3]["quoteSource"] == "İHLÂS SÛRESİ · 1"
    # Açık hadis alıntısı (Buhârî) 3 ayetle birlikte korunmalı ve hadis tipografi motorunu almalı
    assert specs[4]["isQuote"] is True
    assert specs[4]["quoteType"] == "hadith"
    assert specs[4]["quoteSource"] == "BUHÂRÎ"
    assert specs[4]["layoutMode"] in ("hadis_green_crescent_card", "hadis_window", "glass_card_quote", "parchment_scroll")

    root = Path(__file__).resolve().parent.parent
    tme_src = (root / "src" / "templates" / "animations" / "textMotionEngines.tsx").read_text(encoding="utf-8")
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    assert "export function formatSacredQuoteHeaders" in tme_src
    assert "HADÎS-İ ŞERÎF ·" in tme_src
    assert "formatSacredQuoteHeaders(" in tv_src
    assert not (root / "public" / "asr-mulk-ihlas-audit-v1").exists()
    assert not (root / "out" / "asr-mulk-ihlas-audit-v1").exists()


def test_katalog_k41_font_subset_lock_and_render_timeout():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    fonts_src = (root / "src" / "fonts.ts").read_text(encoding="utf-8")
    mod_src = (root / "src" / "components" / "effects" / "ModernIslamicScientificScene.tsx").read_text(encoding="utf-8")
    orch_src = (root / "core" / "orchestrator.py").read_text(encoding="utf-8")

    assert 'subsets: ["latin", "latin-ext"]' in fonts_src
    assert "loadCinzel()" not in fonts_src and "loadCormorant()" not in fonts_src
    assert 'subsets: ["latin", "latin-ext"]' in mod_src
    assert 'subsets: ["arabic", "latin"]' in mod_src
    assert '"--timeout=60000"' in orch_src
    assert not (root / "public" / "asr-mulk-ihlas-audit-v2").exists()
    assert not (root / "out" / "asr-mulk-ihlas-audit-v2").exists()


def test_katalog_k43_hira_mishkat_scrim_contrast_and_v9_cleanup():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    bg_src = (root / "src" / "templates" / "animations" / "backgroundEngines.ts").read_text(encoding="utf-8")
    tme_src = (root / "src" / "templates" / "animations" / "textMotionEngines.tsx").read_text(encoding="utf-8")
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")

    assert 'withAlpha("#ffffff", 0.26 + dawnReveal * 0.34)' in bg_src
    assert "withAlpha(colB, 0.14 + dawnReveal * 0.14)" in bg_src
    assert 'glassGrad.addColorStop(0, "rgba(255,255,255,0.56)")' in bg_src
    assert "rgba(4, 8, 18, 0.58) 0%, rgba(4, 8, 18, 0.26)" in tme_src
    assert "rgba(3, 16, 14, 0.68) 0%, rgba(3, 16, 14, 0.32)" in tv_src
    assert not (root / "public" / "kutlu-dogum-571-1dk-v9").exists()
    assert not (root / "out" / "kutlu-dogum-571-1dk-v9").exists()


def test_katalog_k45_aurora_removed_and_13_of_13_floating_anim_suppressed():
    from pathlib import Path
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_katalog_summary, build_scene_specs

    root = Path(__file__).resolve().parent.parent
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    amb_sec = tv_src[tv_src.index("AMBIENT_LAYER_B_ANIMS"):tv_src.index("AMBIENT_LAYER_B_ANIMS") + 320]
    assert "anim_aurora_ribbon_weave" not in amb_sec

    lines = [
        "Yıl beş yüz yetmiş bir... Mekke gecesi sessizdi.",
        "Karanlık dünyayı sarmış, kalpler merhameti unutmuştu.",
        "Kâbe'nin taşları, beklenen o kutlu şafağı fısıldıyordu.",
        "Rebîülevvel seherinde, göklerin rengi birden değişti.",
        "Mekke sokaklarından yükselen bir nur, ufukları yardı.",
        "Yetim bir bebek doğdu; insanlığın yetimliği bitti.",
        "Kisrâ'nın sarayı sarsıldı, bin yıllık ateş söndü.",
        "Enbiyâ Sûresi'nde Rabbimiz buyurur: Seni ancak âlemlere rahmet gönderdik.",
        "O, Muhammed Mustafa, Aleyhissalâtü Vesselâm...",
        "Hira'da inecek ilk vahiy, o gece filizlendi.",
        "Mekke'den Medine'ye sönmeyen bir rahmet meşalesi yandı.",
        "Ahzâb Sûresi'ndeki gibi; o, nur saçan bir kandildir.",
        "Rabbim bizi... onun ahlâkıyla yaşayan, şefaatine eren kullarından eylesin.",
    ]
    specs = build_scene_specs(
        lines, project_slug="audit-k45-floating-lock", title="Yıl 571 · Kutlu Doğum",
        duration=58.0, narration_style=get_narration_style("siyer_destani"),
    )
    summary = build_katalog_summary(specs)
    assert len(specs) >= 13
    assert summary["suppressedFloatingAnimScenes"] == len(specs)
    assert all(sp.get("disableFloatingAnim") is True for sp in specs)
    assert not (root / "public" / "kutlu-dogum-571-1dk-v10").exists()
    assert not (root / "out" / "kutlu-dogum-571-1dk-v10").exists()


def test_katalog_k47_5_theme_pipeline_matrix_and_v11_cleanup(tmp_path):
    import wave
    from pathlib import Path
    import numpy as np
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_katalog_summary, build_master_sfx_props_bundle, build_scene_specs

    def _make_wav(path: Path, words: list[dict], dur: float):
        sr = 24000
        n = int(round(dur * sr))
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        carrier = (0.08 * np.sin(2.0 * np.pi * 200.0 * t)).astype(np.float32)
        mask = np.zeros(n, dtype=np.float32)
        for w in words:
            s_i = max(0, min(n, int(round(float(w["s"]) * sr))))
            e_i = max(s_i, min(n, int(round(float(w["e"]) * sr))))
            mask[s_i:e_i] = 1.0
        pcm = np.clip(carrier * mask * 32767.0, -32768, 32767).astype(np.int16)
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())

    themes = [
        ("sevr_hicret", "Hicret Yolunda Sevr", "siyer_destani", [
            "Mekke'den Medine'ye uzanan hicret yolunda çöller sessizdi.",
            "Sevr mağarasının karanlığında yalnızca tevekkül vardı.",
            "Tevbe Sûresi 9:40 buyurur: Korkma, şüphesiz Allah bizimle beraberdir.",
            "Kızgın kum fırtınaları içinde ilahî emniyet sarmıştı.",
        ]),
        ("rahman_deniz", "Rahmân 55:19 İki Deniz", "ayet_tezhip", [
            "Rahmân Sûresi 55:19 buyurur: İki denizi birbirine salıvermiştir, kavuşurlar.",
            "Aralarında bir berzah vardır, birbirinin sınırını aşmazlar.",
            "Okyanusların derinliklerinde dahi kusursuz bir denge tecelli eder.",
            "Öyleyse Rabbinizin hangi nimetlerini yalanlayabilirsiniz?",
        ]),
        ("mizan_zumer", "Mîzân ve Kıyamet Tartısı", "kiyamet_mizan", [
            "A'râf ve Zümer Sûresi gönülleri dirilten ilahî hesap gerçeğini hatırlatır.",
            "Kıyamet günü adâlet terazisi olan mîzân kurulacaktır.",
            "Zerre kadar hayır da şer de o gün karşılık bulacaktır.",
            "Rabbim hesabımızı kolay eyleyip kalplerimize sekînet lütfe.",
        ]),
        ("yusuf_sabir", "Yûsuf Sûresi Sabır Nuru", "kissalar_ibret", [
            "Karanlık kuyu ve zindan duvarları ardında sabır neşet etti.",
            "Yûsuf Sûresi 12:87 buyurur: Allah'ın rahmetinden ümit kesmeyin.",
            "Sabrın ardından göklerin rahmet kapıları bir bir aralandı.",
            "Her imtihan, kalbi olgunlaştıran bir hikmet mektebidir.",
        ]),
        ("dua_munacat", "Seher Vakti Münâcât", "dua_munacat", [
            "Seher vaktinde eller semâya değil gönüller Rabbine yönelir.",
            "Bakara Sûresi 2:186 buyurur: Kullarım Beni sana sorarsa Ben çok yakınım.",
            "Dua edenin yakarışına rahmetle icabet eden Rab ne yücedir.",
            "Gönlümüzü affınla, huzurunla ve ihlâsla doldur Allah'ım.",
        ]),
    ]

    for slug, title, style_id, lines in themes:
        words, cur = [], 0.45
        for ci, ln in enumerate(lines):
            for tok in ln.split():
                words.append({"w": tok, "s": round(cur, 2), "e": round(cur + 0.30, 2), "c": ci})
                cur += 0.33
            cur += 0.55
        dur = round(cur + 0.6, 2)
        pdir = tmp_path / slug
        pdir.mkdir(parents=True, exist_ok=True)
        wav = pdir / "aud.wav"
        _make_wav(wav, words, dur)
        specs = build_scene_specs(
            lines, f"audit-{slug}", title=title, words=words, duration=dur,
            narration_style=get_narration_style(style_id),
        )
        summary = build_katalog_summary(specs)
        bundle = build_master_sfx_props_bundle(
            specs, words=words, duration=dur, project_slug=f"audit-{slug}",
            public_project_dir=str(pdir), title=title, narration_style_id=style_id,
            narrator_wav_path=str(wav), enable_sfx=True,
        )
        assert summary["suppressedFloatingAnimScenes"] == len(specs)
        assert summary["nonMelodicLocked"] is True
        assert summary["uniqueSfxIdsCount"] == summary["resolvedSfxCount"] == 12
        assert bundle["masterSfxMeta"]["measuredSpeechDuckingDb"] <= -8.0
        for sp in specs:
            vurgu = ((sp.get("katalogSfxLayers") or {}).get("vurgu") or {}).get("id", "")
            assert not vurgu.startswith("SFX-SR-")
        if slug == "sevr_hicret":
            for sp in specs:
                assert not any(k in sp["backgroundId"] for k in ("ship", "ocean", "sea", "wave"))

    root = Path(__file__).resolve().parent.parent
    assert not (root / "public" / "kutlu-dogum-571-1dk-v11").exists()
    assert not (root / "out" / "kutlu-dogum-571-1dk-v11").exists()


def test_katalog_k49_yusuf_rahman_mizan_dua_thematic_pools():
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_scene_specs

    lines = [
        "Karanlık kuyu ve zindan duvarları ardında sabır sessizce neşet etti.",
        "Yûsuf Sûresi 12:87 buyurur: Allah'ın rahmetinden asla ümit kesmeyin.",
        "Rahmân Sûresi 55:19 buyurur: İki denizi birbirine salıvermiştir, kavuşurlar.",
        "Kıyamet günü hakkaniyet terazisi olan mîzân kurulacaktır.",
        "Bakara Sûresi 2:186 buyurur: Kullarım Beni sana sorarsa Ben çok yakınım.",
        "Sevr mağarasında Tevbe 9:40 emniyeti gönüllere sekînet indirdi.",
    ]
    specs = build_scene_specs(
        lines, project_slug="audit-k49-thematic-pools", title="Sabır · İki Deniz · Mîzân",
        duration=24.0, narration_style=get_narration_style("kissalar_ibret"),
    )
    assert specs[0]["backgroundId"] == "bg_yusuf_eleven_stars_well_light"
    assert specs[1]["isQuote"] is True and specs[1]["quoteSource"] == "YÛSUF SÛRESİ · 87"
    assert specs[2]["backgroundId"] in ("bg_rahman_19_two_seas_coral", "bg_furkan_two_seas_barrier", "bg_fatir_two_seas_pearls_depth")
    assert specs[3]["backgroundId"] in ("bg_elmalili_001_004_maliki_yevmiddin_mizan", "bg_nisa_atom_scale_justice", "bg_fatiha_yevmiddin_horizon")
    assert specs[4]["backgroundId"] == "bg_elmalili_002_186_fe_inni_qarib_dua_icabet_whisper_nur"
    assert specs[5]["backgroundId"] == "bg_tevbe_sevr_cave_sekine"
    assert len({sp["backgroundId"] for sp in specs}) == len(specs)


def test_katalog_k53_locked_0069_integrity_and_disk_hygiene():
    import hashlib
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    wav = root / "cache" / "projeler" / "kutlu-dogum-571-1dk" / "ses__100_AYNI_SES_ONAYLI.wav"
    if wav.is_file():
        assert hashlib.sha256(wav.read_bytes()).hexdigest() == "02e1702cd111bc47a157d22847ff8a5f4816290a3bfb23649c007a23ed173c0d"
    for stale in (
        "kudus-isra-kursi-audit-v3",
        "kutlu-dogum-571-1dk-v2",
        "kutlu-dogum-571-1dk-v3",
    ):
        assert not (root / "public" / stale).exists()
        assert not (root / "out" / stale).exists()


def test_katalog_k54_bridge_persistence_in_sqlite():
    import json
    import sqlite3
    from pathlib import Path

    db_path = Path(__file__).resolve().parent.parent / "katalog" / "veri" / "nexus_katalog.db"
    con = sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)
    try:
        expected = {
            (1, 4): "bg_elmalili_001_004_maliki_yevmiddin_mizan",
            (2, 186): "bg_elmalili_002_186_fe_inni_qarib_dua_icabet_whisper_nur",
            (2, 255): "bg_bakara_ayetel_kursi_throne_cosmos",
            (9, 40): "bg_tevbe_sevr_cave_sekine",
            (12, 87): "bg_yusuf_eleven_stars_well_light",
            (55, 19): "bg_rahman_19_two_seas_coral",
            (67, 3): "bg_zariyat_47_expanding_cosmos",
            (103, 1): "bg_asr_1_flowing_time_horizon",
            (112, 1): "bg_ihlas_1_tawhid_pure_unity",
        }
        for (sno, ano), bg_first in expected.items():
            row = con.execute(
                "SELECT oncelikli_bg_ids, oncelikli_sfx_vurgu FROM sure_ayet_eslesmeleri WHERE sure_no=? AND ayet_no=?",
                (sno, ano),
            ).fetchone()
            assert row is not None, f"Eksik bridge satiri: {sno}:{ano}"
            bgs = json.loads(row[0])
            vurgus = json.loads(row[1])
            assert bgs[0] == bg_first, (sno, ano, bgs)
            assert vurgus and not any(v.startswith("SFX-SR-") for v in vurgus), (sno, ano, vurgus)
    finally:
        con.close()


def test_katalog_k55_scratch_rebuild_idempotence_and_parity(tmp_path):
    import sqlite3
    from pathlib import Path
    from katalog.araclar.katalog_olustur import build_nexus_katalog_db
    from katalog.araclar.dogrula import validate_nexus_katalog_db

    tmp_db = tmp_path / "scratch_katalog.db"
    build_res = build_nexus_katalog_db(tmp_db)
    val_res = validate_nexus_katalog_db(tmp_db)

    assert val_res["ok"] is True
    assert not val_res["errors"]
    assert not val_res["warnings"]
    assert build_res["total_varliklar"] == 2751
    assert build_res["ses_detaylari_count"] == 1953
    assert build_res["sure_ayet_bridge"]["total_rows"] >= 138
    assert build_res["sure_ayet_bridge"]["surah_rows"] == 114

    live_db = Path(__file__).resolve().parent.parent / "katalog" / "veri" / "nexus_katalog.db"
    c_tmp = sqlite3.connect(str(tmp_db))
    c_live = sqlite3.connect(f"{live_db.as_uri()}?mode=ro", uri=True)
    try:
        for tbl in ("varliklar", "ses_detaylari", "etiketler", "varlik_etiketleri", "sure_ayet_eslesmeleri", "kurallar", "varlik_iliskileri"):
            assert c_tmp.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0] == c_live.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    finally:
        c_tmp.close()
        c_live.close()


def test_katalog_k56_turkish_combining_dot_normalization_everywhere():
    from core.director_brain import DirectorBrain, extract_requested_duration_and_scenes
    from core.orchestrator import _compute_film_anchor_hue, infer_character_action
    from core.quran_verse_service import _norm_tr as qvs_norm_tr
    from core.tefsir_fihrist_service import _norm_ascii_fihrist
    from core.utils import fold_tr_lower

    assert "\u0307" not in fold_tr_lower("İSRÂ İHLÂS İLİM I\u0307MAN IRMAK")
    assert fold_tr_lower("İSRÂ I\u0307MAN") == "isrâ iman"
    assert fold_tr_lower("IRMAK") == "ırmak"
    assert qvs_norm_tr("I\u0307SRÂ") == "isra"
    assert _norm_ascii_fihrist("I\u0307HLÂS") == "ihlas"

    # Büyük İ ile başlayan başlıklarda anchor hue ve wardrobe hatalı fallback'e düşmemeli
    assert _compute_film_anchor_hue("İSLÂM İLMİ", ["Mekke ufuklarında şafak"]) == 26.0
    assert _compute_film_anchor_hue("ŞİFA VE İHSÂN", ["Kalbe rahmet ve şifa"]) == 178.0
    assert infer_character_action("İÇTEN DUA VE İLAHİ NİYAZ") == "pray_hands"
    assert extract_requested_duration_and_scenes("YARIM DAKİKA") == (30, 8)
    brain = DirectorBrain.__new__(DirectorBrain)
    assert brain._detect_wardrobe("İMAN VE İSLÂM TEFEKKÜRÜ") == "İslami Tefekkür & İlim"


def test_katalog_k57_sfx_mixer_edge_cases_and_non_0069_scenarios(tmp_path):
    import hashlib
    import wave
    import numpy as np
    from core.sfx_mixer_service import (
        _merge_speech_spans,
        build_3layer_mix_plan,
        render_3layer_master_sfx_wav,
    )

    # 1) Boş specs güvenli çıkış + negatif kelime zamanları güvenli kırpma
    assert _merge_speech_spans([{"w": "Rab", "s": -0.35, "e": 0.25}]) == [(0.0, 0.25)]
    empty_res = render_3layer_master_sfx_wav([], [], 2.0, str(tmp_path / "empty.wav"))
    assert empty_res["ok"] is False
    assert empty_res["narratorUntouched"] is True

    # 2) Ardışık aynı gecis tekrarını kırma & explicit pauseDurationSec=0.0 korunumu
    dup_gecis = {"id": "SFX-NU-SFT-02", "ses_tipi": "gurultu", "melodisiz_uygun": 1}
    dup_specs = [
        {
            "sceneIndex": i,
            "startSec": i * 3.0,
            "endSec": (i + 1) * 3.0,
            "dramaticPauseBefore": i == 1,
            "pauseDurationSec": 0.0 if i == 1 else None,
            "katalogSfxLayers": {"gecis": dup_gecis},
        }
        for i in range(3)
    ]
    dup_plan = build_3layer_mix_plan(dup_specs, non_melodic_only=True)
    assert dup_plan["nonMelodicVerified"] is True
    assert dup_plan["silenceWindows"] == []  # explicit 0.0 ezilmemeli
    g_ids = [c["sfxId"] for c in dup_plan["gecisCues"]]
    assert len(g_ids) == 3 and g_ids[0] != g_ids[1] and g_ids[1] != g_ids[2]

    # 3) Aşırı kısa (0.6s) klip master fade çakışmasız ve tavan içinde
    short_spec = [{"sceneIndex": 0, "startSec": 0.0, "endSec": 0.6, "isQuote": True}]
    short_res = render_3layer_master_sfx_wav(
        short_spec,
        words=[{"w": "Nur", "s": -0.1, "e": 0.25}],
        total_duration_sec=0.6,
        output_wav_path=str(tmp_path / "short_06s.wav"),
    )
    assert short_res["ok"] is True
    assert abs(short_res["durationSec"] - 0.6) < 0.01
    assert short_res["metrics"]["withinCeiling"] is True
    assert short_res["metrics"]["peakDbfs"] <= -0.89

    # 4) Tam sessiz WAV çökmemeli + #0069 dışı Bakara/Nûr 24 kHz çok perdeli anlatıcı senaryosu
    silent_wav = tmp_path / "silent.wav"
    with wave.open(str(silent_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 16000)
    silent_res = render_3layer_master_sfx_wav(
        [{"sceneIndex": 0, "startSec": 0.0, "endSec": 2.0}],
        words=[],
        total_duration_sec=2.0,
        output_wav_path=str(tmp_path / "out_silent.wav"),
        narrator_wav_path=str(silent_wav),
    )
    assert silent_res["ok"] is True
    assert silent_res["metrics"]["speechCoverageRatio"] == 0.0

    sr_n = 24000
    dur_n = 14.0
    t_arr = np.linspace(0.0, dur_n, int(dur_n * sr_n), endpoint=False, dtype=np.float32)
    voice = 0.25 * np.sin(2.0 * np.pi * 195.0 * t_arr).astype(np.float32)
    voice[: int(0.8 * sr_n)] = 0.0
    voice[int(3.6 * sr_n) : int(5.0 * sr_n)] = 0.0
    voice[int(9.2 * sr_n) : int(10.6 * sr_n)] = 0.0
    alt_wav = tmp_path / "alt_narrator_bakara.wav"
    with wave.open(str(alt_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr_n)
        wf.writeframes(np.clip(voice * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sha_alt = hashlib.sha256(alt_wav.read_bytes()).hexdigest()

    long_specs = [
        {"sceneIndex": 0, "startSec": 0.0, "endSec": 4.0, "actId": "ACT_1_HOOK"},
        {
            "sceneIndex": 1,
            "startSec": 4.0,
            "endSec": 9.0,
            "dramaticPauseBefore": True,
            "pauseDurationSec": 0.40,
            "isQuote": True,
            "actId": "ACT_3_TURN_REVELATION",
        },
        {
            "sceneIndex": 2,
            "startSec": 9.0,
            "endSec": 14.0,
            "dramaticPauseBefore": True,
            "pauseDurationSec": 0.40,
            "actId": "ACT_5_SEAL_SERENITY",
        },
    ]
    res_alt = render_3layer_master_sfx_wav(
        long_specs,
        words=[],
        total_duration_sec=dur_n,
        output_wav_path=str(tmp_path / "alt_mix.wav"),
        narrator_wav_path=str(alt_wav),
        non_melodic_only=True,
    )
    assert res_alt["ok"] is True
    assert res_alt["narratorUntouched"] is True
    assert hashlib.sha256(alt_wav.read_bytes()).hexdigest() == sha_alt
    m = res_alt["metrics"]
    assert m["nonMelodicVerified"] is True
    assert m["silenceWindowsCount"] == 2
    assert m["silenceMinGain"] is not None and m["silenceMinGain"] <= 0.15
    assert m["appliedEnvelopeDuckingDb"] is not None and m["appliedEnvelopeDuckingDb"] <= -8.0
    assert m["measuredSpeechDuckingDb"] is not None and m["measuredSpeechDuckingDb"] <= -8.0
    assert m["withinCeiling"] is True and m["peakDbfs"] <= -0.89
    assert 0.3 < m["speechCoverageRatio"] < 0.95


def test_katalog_k58_hanefi_and_non_melodic_security_gate():
    from pathlib import Path
    from core.katalog_service import (
        audit_plan_hanefi_and_non_melodic_compliance,
        contains_forbidden_figurative_terms,
    )
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_katalog_summary, build_scene_specs
    from katalog.araclar.dogrula import validate_nexus_katalog_db

    # 1) Legacy prompt modülünde eski clay humanoid / karikatür göz artığı kalmamalı
    producer_src = (Path(r"E:\aiajanvideo") / "core" / "auto_gemini_producer.py").read_text(encoding="utf-8")
    assert "humanoid" not in producer_src.lower()
    assert "vinyl clay" not in producer_src.lower()
    assert "cartoon eyes" not in producer_src.lower()
    assert "Hanefî" in producer_src and "figureless" in producer_src

    # 2) DB doğrulayıcı: 2.749 varlık içeriği sıfır figüratif ihlal + clean audit
    db_res = validate_nexus_katalog_db()
    assert db_res["ok"] is True
    assert db_res["checks"]["hanefi_content_audit"] == "clean"

    # 3) False-positive yokluğu (meşru ayet ID/adı geçmeli) & yasaklı terim yakalama
    assert contains_forbidden_figurative_terms("bg_elmalili_002_178_qisas_human_equality_afw_mercy") is None
    assert contains_forbidden_figurative_terms("kudus mihrabinda kusursuz nizam") is None
    assert contains_forbidden_figurative_terms("white vinyl clay figure") is not None
    assert contains_forbidden_figurative_terms("stylized humanoid walking") is not None

    # 4) Gerçek pipeline özeti temiz + yapay melodik/figüratif sızıntılar anında yakalanmalı
    lines = [
        "Mekke ufuklarında şafak sökerken Kâbe etrafı sükûnet içindeydi.",
        "Hira nuru gönülleri aydınlattı, rahmet bulutları rahmet indirdi.",
    ]
    specs = build_scene_specs(
        lines,
        "audit-k58-clean",
        title="Kutlu Doğum",
        words=[],
        duration=8.0,
        narration_style=get_narration_style("siyer_destani"),
    )
    clean_sum = build_katalog_summary(specs)
    assert clean_sum["hanefiCompliant"] is True
    assert clean_sum["nonMelodicLocked"] is True
    assert clean_sum["complianceViolations"] == []

    # melodisiz_uygun anahtarı gizlenmiş gerçek melodik ID (`SFX-UI-NTF-02`) dahi DB üzerinden yakalanmalı
    tampered = [dict(specs[0]), dict(specs[1])]
    tampered[0] = {
        **tampered[0],
        "katalogSfxLayers": {
            **(tampered[0].get("katalogSfxLayers") or {}),
            "vurgu": {"id": "SFX-UI-NTF-02"},
        },
        "visualPrompt": "stylized humanoid with cartoon eyes",
    }
    bad_audit = audit_plan_hanefi_and_non_melodic_compliance(tampered)
    assert bad_audit["nonMelodicLocked"] is False
    assert bad_audit["hanefiCompliant"] is False
    assert any("db_melodic_sfx" in v for v in bad_audit["violations"])
    assert any("figurative_prompt" in v for v in bad_audit["violations"])

    bad_sum = build_katalog_summary(tampered)
    assert bad_sum["nonMelodicLocked"] is False
    assert bad_sum["hanefiCompliant"] is False


def test_katalog_k59_vision_critic_storyboard_and_4_suite_props():
    import json
    from pathlib import Path
    import numpy as np
    from core.cinema_storyboard import (
        apply_cinema_storyboard,
        audit_props_timeline_and_storyboard,
    )
    from core.katalog_service import audit_plan_hanefi_and_non_melodic_compliance
    from core.vision_critic import evaluate_pano_image, evaluate_tiles

    # 1) Storyboard fallback: bgTheme / katalogMatchInfo.bgTitle ile doğru continuityNote + startSec=0.0
    mini_specs = [
        {"sceneIndex": 0, "startSec": 0.0, "endSec": 3.5, "bgTheme": "bg_hira_dawn", "katalogMatchInfo": {"bgTitle": "Hira Şafağı"}},
        {"sceneIndex": 1, "startSec": 3.5, "endSec": 7.5, "bgTheme": "bg_kaaba_night", "katalogMatchInfo": {"bgTitle": "Kâbe Sekîneti"}},
    ]
    apply_cinema_storyboard(mini_specs, title="Deneme")
    assert "Hira Şafağı" in mini_specs[0]["storyboard"]["continuityNote"]
    assert "Kâbe Sekîneti" in mini_specs[1]["storyboard"]["continuityNote"]
    assert "Sinema Mekânı" not in mini_specs[1]["storyboard"]["continuityNote"]

    # 2) Vision Critic: boş array dayanıklılığı & alt yazı bandı kontrast metrikleri
    assert evaluate_tiles([np.empty((0, 0), dtype=np.uint8)])["score"] == 0
    synth = []
    for k in range(48):
        frame = np.full((64, 36), 30 + (k % 30), dtype=np.uint8)
        frame[42:, :] = 22 + (k * 7) % 140
        frame[48:58, 6:30] = 215
        synth.append(frame)
    sv = evaluate_tiles(synth)
    assert sv["score"] >= 90
    assert "subtitle_band_mean" in sv["metrics"] and "subtitle_band_std" in sv["metrics"]
    assert sv["metrics"]["subtitle_band_std"] > 20.0
    assert 0.0 <= sv["metrics"]["dark_ratio"] <= 1.0 and 0.0 <= sv["metrics"]["bright_ratio"] <= 1.0

    # 3) Canlı 4 final MP4 suite için props.json + 48-kare pano tutarlılık denetimi
    root = Path(r"E:\aiajanvideo")
    suites = (
        "kutlu-dogum-571-1dk-v12",
        "kudus-isra-kursi-audit-v4",
        "asr-mulk-ihlas-audit-v3",
        "yusuf-mizan-dua-audit-v2",
    )
    for slug in suites:
        props_p = root / "cache" / "projeler" / slug / "props.json"
        pano_p = root / "cache" / "projeler" / slug / "pano.jpg"
        assert props_p.is_file(), f"Eksik props.json: {props_p}"
        assert pano_p.is_file(), f"Eksik pano.jpg: {pano_p}"

        props = json.loads(props_p.read_text(encoding="utf-8"))
        tl = audit_props_timeline_and_storyboard(props)
        assert tl["ok"] is True, f"{slug} timeline ihlali: {tl['violations']}"

        comp = audit_plan_hanefi_and_non_melodic_compliance(props["sceneSpecs"])
        assert comp["hanefiCompliant"] is True, f"{slug} hanefi ihlali: {comp['violations']}"
        assert comp["nonMelodicLocked"] is True, f"{slug} melodik ihlali: {comp['violations']}"

        vp = evaluate_pano_image(str(pano_p))
        assert vp["status"] == "success"
        assert vp["score"] >= 95, f"{slug} düşük pano skoru: {vp}"
        assert vp["frames_checked"] >= 44
        assert vp["metrics"]["blank_frames"] == 0
        assert vp["metrics"]["overexposed_frames"] == 0
        assert vp["metrics"]["subtitle_band_std"] >= 10.0


def test_katalog_k60_studio_integrity_and_quality_report_v2():
    from pathlib import Path
    from fastapi.testclient import TestClient
    from web.server import app

    root = Path(r"E:\aiajanvideo")
    client = TestClient(app)

    res = client.post(
        "/api/katalog/storyboard_preview",
        json={
            "title": "Kutlu Doğum 571",
            "lines": [
                "Mekke ufuklarında şafak sökerken Kâbe etrafı huzurla doldu.",
                "Hira'da İkra emriyle insanlığa hikmet kapısı açıldı.",
                "Bakara Sûresi 2:255 Âyetü'l-Kürsî gökleri ve yeri kuşatır.",
            ],
            "narration_style": "siyer_destani",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert body["katalogSummary"]["hanefiCompliant"] is True
    assert body["katalogSummary"]["nonMelodicLocked"] is True
    assert body["katalogSummary"]["complianceViolations"] == []
    assert body["mixPlanSummary"]["nonMelodicVerified"] is True

    html_src = (root / "web" / "index.html").read_text(encoding="utf-8")
    assert "hanefiCompliant" in html_src and "FİGÜRSÜZ OK" in html_src

    report_p = Path(
        r"C:\Users\xd\.gemini\antigravity\brain\40eeb9b3-ce04-4902-a14b-2d1fc63937e4\nexus_katalog_kalite_raporu.md"
    )
    report_txt = report_p.read_text(encoding="utf-8")
    for token in (
        "K-01..K-60",
        "138",
        "hanefi_content_audit",
        "kutlu-dogum-571-1dk-v12",
        "yusuf-mizan-dua-audit-v2",
        "subtitle_band_std",
        "51 / 120",
    ):
        assert token in report_txt, f"Rapor v2 içinde eksik bölüm: {token}"


def test_katalog_k63_remotion_strict_template_typescript_hygiene():
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(r"E:\aiajanvideo")
    tsx_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    assert "hanefiCompliant?: boolean;" in tsx_src
    assert "nonMelodicLocked?: boolean;" in tsx_src
    assert "REELS_SAFE_ZONE = {" in tsx_src

    npx_bin = shutil.which("npx")
    assert npx_bin, "npx bulunamadı"
    # Standart tsc sıfır hata dönmeli + src/templates altında 0 strict unused yerel/parametre kalmalı
    p_std = subprocess.run([npx_bin, "tsc", "--noEmit"], cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert p_std.returncode == 0, p_std.stdout + "\n" + p_std.stderr

    p_strict = subprocess.run(
        [npx_bin, "tsc", "--noEmit", "--noUnusedLocals", "--noUnusedParameters"],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    template_lines = [ln for ln in (p_strict.stdout + "\n" + p_strict.stderr).splitlines() if "src/templates/" in ln]
    assert template_lines == [], f"src/templates altında strict TS uyarısı: {template_lines}"


def test_katalog_k64_full_repo_strict_typescript_lock():
    import json
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(r"E:\aiajanvideo")
    tsconfig = json.loads((root / "tsconfig.json").read_text(encoding="utf-8"))
    opts = tsconfig.get("compilerOptions") or {}
    assert opts.get("strict") is True
    assert opts.get("noUnusedLocals") is True
    assert opts.get("noUnusedParameters") is True

    npx_bin = shutil.which("npx")
    assert npx_bin, "npx bulunamadı"
    p_full = subprocess.run(
        [npx_bin, "tsc", "--noEmit"],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert p_full.returncode == 0, p_full.stdout + "\n" + p_full.stderr


def test_katalog_k65_python_static_ast_and_ruff_zero_errors():
    import ast
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(r"E:\aiajanvideo")
    py_files = sorted(
        list((root / "core").glob("*.py"))
        + list((root / "web").glob("*.py"))
        + list((root / "katalog" / "araclar").glob("*.py"))
    )
    assert len(py_files) >= 25

    for fp in py_files:
        tree = ast.parse(fp.read_text(encoding="utf-8"), filename=str(fp))
        for node in ast.walk(tree):
            assert not (isinstance(node, ast.ExceptHandler) and node.type is None), f"Bare except: {fp}:{node.lineno}"
            if isinstance(node, ast.Dict):
                str_keys = [k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
                assert len(str_keys) == len(set(str_keys)), f"Duplicate dict key: {fp}:{node.lineno}"

    ruff_bin = shutil.which("ruff")
    if ruff_bin:
        p = subprocess.run(
            [ruff_bin, "check", "core", "web", "katalog/araclar", "--select", "F,E722"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert p.returncode == 0, p.stdout + "\n" + p.stderr


def test_katalog_k66_all_114_surahs_and_p95_latency():
    import sqlite3
    import time
    from core.katalog_service import (
        DEFAULT_KATALOG_DB_PATH,
        audit_plan_hanefi_and_non_melodic_compliance,
        resolve_production_kit,
        search_catalog,
    )

    conn = sqlite3.connect(DEFAULT_KATALOG_DB_PATH)
    surahs = conn.execute(
        "SELECT sure_no, sure_adi, tema_ozeti FROM sure_ayet_eslesmeleri WHERE ayet_no IS NULL ORDER BY sure_no"
    ).fetchall()
    specials = conn.execute(
        "SELECT sure_no, ayet_no, sure_adi, tema_ozeti FROM sure_ayet_eslesmeleri WHERE ayet_no IS NOT NULL ORDER BY sure_no, ayet_no"
    ).fetchall()
    conn.close()
    assert len(surahs) == 114
    assert len(specials) == 24

    # Önbellekleri ısıt
    for s_no, s_adi, tema in surahs:
        resolve_production_kit(f"{s_adi} Suresi {tema or ''}".strip())

    kit_ms = []
    cat_ms = []
    sr_ms = []
    specs_for_audit = []

    for s_no, s_adi, tema in surahs:
        q = f"{s_adi} Suresi {tema or ''}".strip()
        t0 = time.perf_counter()
        kit = resolve_production_kit(q)
        kit_ms.append((time.perf_counter() - t0) * 1000.0)
        cat_ms.append(float(kit["catalog_query_ms"]))

        t1 = time.perf_counter()
        sr = search_catalog(q, limit=6)
        sr_ms.append((time.perf_counter() - t1) * 1000.0)
        assert sr["total_returned"] >= 1

        rec = kit["recipe"]
        bg = rec.get("bg")
        sfx = rec.get("sfx") or {}
        assert bg and bg.get("id") and int(bg.get("hanefi_figursiz", 0)) == 1, (s_no, s_adi, bg)
        for role in ("zemin", "gecis", "vurgu"):
            it = sfx.get(role)
            st = ((it or {}).get("sfx_detay") or {}).get("ses_tipi")
            assert it and it.get("id") and int(it.get("melodisiz_uygun", 0)) == 1 and st in ("gurultu", "tonal"), (
                s_no,
                s_adi,
                role,
                it,
            )
        specs_for_audit.append({"katalogMatchInfo": {"selectedBgId": bg["id"]}, "katalogSfxLayers": sfx})

    for s_no, a_no, s_adi, tema in specials:
        q = f"{s_adi} Suresi {s_no}:{a_no} {tema or ''}".strip()
        kit = resolve_production_kit(q)
        rec = kit["recipe"]
        assert rec.get("bg") and all((rec.get("sfx") or {}).get(r) for r in ("zemin", "gecis", "vurgu"))

    audit = audit_plan_hanefi_and_non_melodic_compliance(specs_for_audit)
    assert audit["hanefiCompliant"] is True and audit["nonMelodicLocked"] is True and audit["violations"] == []

    kit_ms.sort()
    cat_ms.sort()
    sr_ms.sort()
    p50_kit = kit_ms[len(kit_ms) // 2]
    p95_kit = kit_ms[int(len(kit_ms) * 0.95)]
    p95_cat = cat_ms[int(len(cat_ms) * 0.95)]
    p95_sr = sr_ms[int(len(sr_ms) * 0.95)]
    assert p50_kit < 14.0, f"p50_kit cok yuksek: {p50_kit:.2f} ms"
    assert p95_cat < 20.0, f"p95_cat cok yuksek: {p95_cat:.2f} ms"
    assert p95_sr < 20.0, f"p95_sr cok yuksek: {p95_sr:.2f} ms"
    assert p95_kit < 24.0, f"p95_kit cok yuksek: {p95_kit:.2f} ms"


def test_katalog_k67_tests_ruff_clean_and_utils_edge_cases(tmp_path):
    import os
    import shutil
    import subprocess
    from pathlib import Path
    import pytest
    from core.utils import InvalidSlugError, atomic_write_json, read_json, safe_join

    # 1) Tüm repo Python kod + test dosyaları ruff F/E722 sıfır hata
    ruff_bin = shutil.which("ruff")
    if ruff_bin:
        p = subprocess.run(
            [ruff_bin, "check", "core", "web", "katalog/araclar", "tests", "--select", "F,E722"],
            cwd=r"E:\aiajanvideo",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert p.returncode == 0, p.stdout + "\n" + p.stderr

    # 2) safe_join Windows sürücü kökü, null bayt ve traversal koruması
    if os.name == "nt":
        assert safe_join("E:\\", "proje") == os.path.abspath("E:\\proje")
    good = safe_join(str(tmp_path), "alt_klasor", "dosya.json")
    assert good.endswith(os.path.join("alt_klasor", "dosya.json"))
    with pytest.raises(InvalidSlugError):
        safe_join(str(tmp_path), "..", "disari")
    with pytest.raises(InvalidSlugError):
        safe_join(str(tmp_path), "kötü\x00.json")

    # 3) read_json UTF-8 BOM + atomic_write_json Unicode bütünlüğü
    bom_p = Path(tmp_path) / "bom.json"
    bom_p.write_bytes(b"\xef\xbb\xbf" + '{"baslik": "Nûr"}'.encode("utf-8"))
    assert read_json(str(bom_p), {}) == {"baslik": "Nûr"}

    uni_p = Path(tmp_path) / "nested" / "arabic_tr.json"
    payload = {"title": "İsrâ · Kudüs", "arabic": "سُبْحَانَ الَّذِي أَسْرَىٰ"}
    atomic_write_json(str(uni_p), payload)
    assert read_json(str(uni_p), {}) == payload


def test_katalog_k68_15scene_sfx_diversity_and_ffmpeg_ebur128_mix(tmp_path):
    import hashlib
    import re
    import subprocess
    import wave
    import numpy as np
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import (
        build_katalog_summary,
        build_master_sfx_props_bundle,
        build_scene_specs,
    )
    from core.sfx_library_service import build_cinematic_audio_plan, render_cinema_sfx_bed_wav

    lines = [
        "Mekke ufuklarında şafak sökerken yıl beş yüz yetmiş birdi,",
        "Kâbe-i Muazzama üzerinde rahmet bulutları sessizce toplandı,",
        "O gece Medâin'de Kisrâ sarayı sarsıldı ve bin yıllık ateş söndü,",
        "Sâve gölünün suları bir anda çekilip kurak vadiye döndü,",
        "Âmine Hatun'un hanesine göklerden secde eden nur indi,",
        "Alak Sûresi 96:1 buyurur: Yaratan Rabbinin adıyla oku!",
        "Hira mağarasında ilk vahiy kalplere sükûnet ve hikmet getirdi,",
        "Karanlık cahiliye gecesi ilâhî hakikatle aydınlığa kavuştu,",
        "Sevr mağarasında Tevbe Sûresi 9:40 ile emniyet ve tevekkül yükseldi,",
        "Medine ufuklarında Kubbe-i Hadrâ gölgesinde kardeşlik kuruldu,",
        "Enbiyâ Sûresi 21:107 buyurur: Biz seni ancak âlemlere rahmet olarak gönderdik.",
        "Bakara Sûresi 2:255 Âyetü'l-Kürsî azameti gökleri ve yeri kuşatır,",
        "Yetimin, mazlumun ve garibin kalbine merhamet eli değil ilâhî şefkat dokundu,",
        "Efendimiz buyurdu ki: Merhamet etmeyene merhamet olunmaz. (Buhârî)",
        "Rabbim bizi Sünnet-i Seniyye nûrundan bir an bile ayırmasın.",
    ]
    words, cur = [], 0.35
    for ci, ln in enumerate(lines):
        for tok in ln.split():
            words.append({"w": tok, "s": round(cur, 2), "e": round(cur + 0.28, 2), "c": ci})
            cur += 0.31
        cur += 0.55
    dur = round(cur + 0.5, 2)

    specs = build_scene_specs(
        lines,
        "audit-k68-15scene",
        title="Kutlu Siyer 60s",
        words=words,
        duration=dur,
        narration_style=get_narration_style("siyer_destani"),
    )
    summary = build_katalog_summary(specs)
    assert summary["totalScenes"] == 15
    assert summary["suppressedFloatingAnimScenes"] == 15
    assert summary["hanefiCompliant"] is True
    assert summary["nonMelodicLocked"] is True
    assert summary["resolvedSfxCount"] == 45
    assert summary["uniqueSfxIdsCount"] == 45  # 15 zemin + 15 gecis + 15 vurgu hepsi eşsiz

    n = int(round(dur * 24000))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    mask = np.zeros(n, dtype=np.float32)
    for w in words:
        mask[max(0, int(w["s"] * 24000)) : min(n, int(w["e"] * 24000))] = 1.0
    narr = tmp_path / "narr_15scene.wav"
    with wave.open(str(narr), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(
            np.clip(0.14 * np.sin(2.0 * np.pi * 190.0 * t) * mask * 32767.0, -32768, 32767)
            .astype(np.int16)
            .tobytes()
        )
    narr_sha = hashlib.sha256(narr.read_bytes()).hexdigest()

    bundle = build_master_sfx_props_bundle(
        specs,
        words=words,
        duration=dur,
        project_slug="audit-k68-15scene",
        public_project_dir=str(tmp_path),
        title="Kutlu Siyer 60s",
        narration_style_id="siyer_destani",
        narrator_wav_path=str(narr),
        enable_sfx=True,
    )
    assert hashlib.sha256(narr.read_bytes()).hexdigest() == narr_sha
    m = bundle["masterSfxMeta"]
    assert m["nonMelodicVerified"] is True
    assert m["narratorUntouched"] is True
    assert m["measuredSpeechDuckingDb"] is not None and m["measuredSpeechDuckingDb"] <= -8.0
    assert m["peakDbfs"] <= -0.89
    assert m["silenceWindowsCount"] >= 3

    bed = tmp_path / "cinema_sfx_bed.wav"
    final_mix = tmp_path / "final_60s_mix.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(narr), "-i", str(bed),
            "-filter_complex",
            "[0:a]aresample=44100,aformat=channel_layouts=stereo,volume=1.0[v];"
            "[1:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.85[s];"
            "[v][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=-1.0dB:level=disabled[out]",
            "-map", "[out]", "-t", str(dur), str(final_mix),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    eb = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(final_mix), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    lufs_vals = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", eb.stderr)
    tp_vals = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", eb.stderr)
    assert lufs_vals and -30.0 <= float(lufs_vals[-1]) <= -10.0, eb.stderr[-500:]
    assert tp_vals and float(tp_vals[-1]) <= -0.9, eb.stderr[-500:]

    # Yedek cinema_bed short/negatif timestamp kenar durumu
    short_plan = build_cinematic_audio_plan(specs[:2], title="Kisa", non_melodic_only=True)
    fb_wav = tmp_path / "fb_short.wav"
    out_fb = render_cinema_sfx_bed_wav(short_plan, [{"w": "Nur", "s": -0.2, "e": 0.3}], 1.2, str(fb_wav))
    assert out_fb and fb_wav.is_file() and fb_wav.stat().st_size > 10_000


def test_katalog_k69_15_of_15_unique_renderer_families_stress():
    from core.narration_styles_library import get_narration_style
    from core.orchestrator import build_katalog_summary, build_scene_specs
    from core.scene_composer import visual_renderer_family

    # 1) Ardışık Alak 96:1 + Hira dahil 15 sahneli Siyer filminde 15/15 benzersiz rendererFamily
    lines_15 = [
        "Mekke ufuklarında şafak sökerken yıl beş yüz yetmiş birdi,",
        "Kâbe-i Muazzama üzerinde rahmet bulutları sessizce toplandı,",
        "O gece Medâin'de Kisrâ sarayı sarsıldı ve bin yıllık ateş söndü,",
        "Sâve gölünün suları bir anda çekilip kurak vadiye döndü,",
        "Âmine Hatun'un hanesine göklerden secde eden nur indi,",
        "Alak Sûresi 96:1 buyurur: Yaratan Rabbinin adıyla oku!",
        "Hira mağarasında ilk vahiy kalplere sükûnet ve hikmet getirdi,",
        "Karanlık cahiliye gecesi ilâhî hakikatle aydınlığa kavuştu,",
        "Sevr mağarasında Tevbe Sûresi 9:40 ile emniyet ve tevekkül yükseldi,",
        "Medine ufuklarında Kubbe-i Hadrâ gölgesinde kardeşlik kuruldu,",
        "Enbiyâ Sûresi 21:107 buyurur: Biz seni ancak âlemlere rahmet olarak gönderdik.",
        "Bakara Sûresi 2:255 Âyetü'l-Kürsî azameti gökleri ve yeri kuşatır,",
        "Yetimin, mazlumun ve garibin kalbine ilâhî şefkat dokundu,",
        "Efendimiz buyurdu ki: Merhamet etmeyene merhamet olunmaz. (Buhârî)",
        "Rabbim bizi Sünnet-i Seniyye nûrundan bir an bile ayırmasın.",
    ]
    specs_15 = build_scene_specs(
        lines_15,
        "audit-k69-15scene",
        title="Kutlu Siyer 60s",
        words=[],
        duration=60.0,
        narration_style=get_narration_style("siyer_destani"),
    )
    sm_15 = build_katalog_summary(specs_15)
    assert len(sm_15["uniqueRendererFamilies"]) == 15
    assert len({visual_renderer_family(sp["backgroundId"]) for sp in specs_15}) == 15

    # 2) Aşırı stres: arka arkaya Hira + Hira + Alak + Kâbe + Kâbe + Kâbe tekrarlı senaryoda bile 6/6 benzersiz aile
    stress_lines = [
        "Hira mağarasında sükûnet içinde bekleyiş sürüyordu.",
        "Alak Sûresi 96:1 buyurur: Yaratan Rabbinin adıyla oku!",
        "Hira ufuklarından ilk vahiy nûru gönüllere yayıldı.",
        "Kâbe-i Muazzama üzerinde beyaz bulutlar dolaştı.",
        "Kâbe avlusunda kalpler tevhid ile çarptı.",
        "Beytullah Kâbe ufukları sabah nûruyla parladı.",
    ]
    specs_st = build_scene_specs(
        stress_lines,
        "audit-k69-stress",
        title="Hira ve Kâbe Stres",
        words=[],
        duration=24.0,
        narration_style=get_narration_style("siyer_destani"),
    )
    fams_st = [visual_renderer_family(sp["backgroundId"]) for sp in specs_st]
    assert len(set(fams_st)) == 6, f"Aile tekrari olustu: {fams_st}"


def test_katalog_k70_quality_report_v3_and_milestone_integrity():
    import json
    from pathlib import Path
    from core.utils import atomic_write_json

    assert callable(atomic_write_json)

    report_txt = Path(
        r"C:\Users\xd\.gemini\antigravity\brain\40eeb9b3-ce04-4902-a14b-2d1fc63937e4\nexus_katalog_kalite_raporu.md"
    ).read_text(encoding="utf-8")
    for token in (
        "K-01..K-70",
        "K-01..K-60",
        "51 / 120",
        "65 / 120",
        "43` MP4",
        "8.19 ms",
        "15 / 15` benzersiz",
        "45 / 45",
        "hanefi_content_audit",
    ):
        assert token in report_txt, f"Rapor v3 içinde eksik token: {token}"

    root = Path(r"E:\aiajanvideo")
    tsconfig = json.loads((root / "tsconfig.json").read_text(encoding="utf-8"))
    assert tsconfig["compilerOptions"]["noUnusedLocals"] is True
    assert tsconfig["compilerOptions"]["noUnusedParameters"] is True
    for slug in (
        "kutlu-dogum-571-1dk-v12",
        "kudus-isra-kursi-audit-v4",
        "asr-mulk-ihlas-audit-v3",
        "yusuf-mizan-dua-audit-v2",
    ):
        assert (root / "cache" / "projeler" / slug / f"{slug}.mp4").is_file()
        assert (root / "cache" / "projeler" / slug / "props.json").is_file()
        assert (root / "cache" / "projeler" / slug / "pano.jpg").is_file()


def test_katalog_k78_tooling_read_only_validation_and_violation_detection(tmp_path):
    import shutil
    import sqlite3
    from pathlib import Path
    from katalog.araclar.dogrula import validate_nexus_katalog_db
    from katalog.araclar.katalog_olustur import DEFAULT_DB_PATH

    # 1. Canlı DB salt-okunur doğrulama + byte/mtime değişmezliği
    before_stat = DEFAULT_DB_PATH.stat()
    res = validate_nexus_katalog_db(DEFAULT_DB_PATH)
    after_stat = DEFAULT_DB_PATH.stat()

    assert res["ok"] is True, f"dogrula hataları: {res['errors']}"
    assert res["checks"]["hanefi_content_audit"] == "clean"
    assert res["checks"]["non_melodic_sfx_count"] == 1864
    assert res["checks"]["melodic_sfx_count"] == 89
    assert res["checks"]["sure_114_covered"] == 114
    assert res["checks"]["sure_ayet_bridge_rows"] >= 138
    assert res["checks"]["flagship_faz2_count"] >= 56
    assert before_stat.st_size == after_stat.st_size

    # Eksik DB yolu dosya oluşturmadan temiz reddedilmeli
    missing_res = validate_nexus_katalog_db(tmp_path / "yok.db")
    assert missing_res["ok"] is False and missing_res["errors"]
    assert not (tmp_path / "yok.db").exists()

    # 2. Sahte kopya üzerinde Hanefî ihlali, fader taşması ve bozuk köprü JSON yakalama
    sabotage_db = tmp_path / "sabotage.db"
    shutil.copy2(DEFAULT_DB_PATH, sabotage_db)
    con = sqlite3.connect(str(sabotage_db))
    try:
        cur1 = con.execute(
            "UPDATE varliklar SET ad = 'humanoid face_mesh' WHERE rowid = (SELECT rowid FROM varliklar WHERE tur = 'bg' LIMIT 1)"
        )
        cur2 = con.execute("UPDATE ses_detaylari SET onerilen_fader_db = 99.0 WHERE rowid = (SELECT rowid FROM ses_detaylari LIMIT 1)")
        cur3 = con.execute("UPDATE sure_ayet_eslesmeleri SET oncelikli_bg_ids = '{bad-json' WHERE rowid = (SELECT rowid FROM sure_ayet_eslesmeleri LIMIT 1)")
        assert cur1.rowcount == 1 and cur2.rowcount == 1 and cur3.rowcount == 1
        con.commit()
    finally:
        con.close()

    bad_res = validate_nexus_katalog_db(sabotage_db)
    assert bad_res["ok"] is False
    assert bad_res["checks"]["hanefi_content_audit"].startswith("violations:")
    joined_errs = " | ".join(bad_res["errors"])
    assert "fader_db=99.0" in joined_errs
    assert "bozuk JSON" in joined_errs

    # 3. Katalog CLI araç modülleri var ve sözdizimi sağlam
    for tool_name in ("dogrula.py", "katalog_olustur.py", "ses_kutuphanesini_yerlestir.py", "sorgula.py", "sure_koprusu_olustur.py"):
        assert (Path(r"E:\aiajanvideo\katalog\araclar") / tool_name).is_file()


def test_katalog_k80_quality_report_v4_and_80_milestone_integrity():
    import json
    from pathlib import Path

    report_txt = Path(
        r"C:\Users\xd\.gemini\antigravity\brain\40eeb9b3-ce04-4902-a14b-2d1fc63937e4\nexus_katalog_kalite_raporu.md"
    ).read_text(encoding="utf-8")
    for token in (
        "K-01..K-80",
        "K-71..K-79",
        "76 / 120",
        "43` MP4",
        "459.40 MiB",
        "normalize_scene_timeline",
        "validate_render_props_file",
        "loadGoogleFontSafe",
        "LOCKED_VOICE_0069_PROFILE",
        "clampFinite",
        "_sanitize_fts5_query",
        "non_melodic_sfx_count",
        "/api/character/upload",
        "SİNEMA USTASI",
        "hanefi_content_audit",
    ):
        assert token in report_txt, f"Rapor v4 içinde eksik token: {token}"

    root = Path(r"E:\aiajanvideo")
    plan = json.loads((root / "brain" / "katalog_master_plan.json").read_text(encoding="utf-8"))
    assert len(plan["completed_task_ids"]) >= 79
    for slug in (
        "kutlu-dogum-571-1dk-v12",
        "kudus-isra-kursi-audit-v4",
        "asr-mulk-ihlas-audit-v3",
        "yusuf-mizan-dua-audit-v2",
    ):
        assert (root / "cache" / "projeler" / slug / f"{slug}.mp4").is_file()
        assert (root / "cache" / "projeler" / slug / "props.json").is_file()
        assert (root / "cache" / "projeler" / slug / "pano.jpg").is_file()


def test_katalog_k82_sfx_library_and_mixer_hardening(tmp_path, monkeypatch):
    import json
    import pytest
    from core.sfx_library_service import (
        _load_catalog_index,
        build_cinematic_audio_plan,
        resolve_sfx_entry,
    )
    from core.sfx_mixer_service import (
        _merge_speech_spans,
        _resolve_valid_non_melodic_sfx,
        build_3layer_mix_plan,
        render_3layer_master_sfx_wav,
    )

    # 1) Path traversal / boş ID / melodik engeli + bozuk manifest kurtarma
    assert resolve_sfx_entry("", non_melodic_only=True) is None
    assert resolve_sfx_entry("SFX\x00EVIL", non_melodic_only=True) is None
    assert _resolve_valid_non_melodic_sfx(
        {"id": "BAD-TRAV", "ses_tipi": "tonal", "melodisiz_uygun": 1, "dosya_yolu": "../../Windows/win.ini"},
        non_melodic_only=True,
    ) is None
    assert _resolve_valid_non_melodic_sfx(
        {"id": "MEL-01", "ses_tipi": "melodik", "melodisiz_uygun": 0, "absPath": str(tmp_path / "x.wav")},
        non_melodic_only=True,
    ) is None

    bad_lib = tmp_path / "bad_sfx_lib"
    bad_lib.mkdir()
    (bad_lib / "manifest.json").write_text("{BROKEN JSON", encoding="utf-8")
    outside_wav = tmp_path / "escape.wav"
    outside_wav.write_bytes(b"RIFF" + b"\x00" * 40)
    trav_lib = tmp_path / "trav_sfx_lib"
    trav_lib.mkdir()
    (trav_lib / "manifest.json").write_text(
        json.dumps({"items": [{"id": "SFX-TRAV-01", "ses_tipi": "tonal", "melodisiz_uygun": 1, "dosya": "../escape.wav"}]}),
        encoding="utf-8",
    )
    try:
        _load_catalog_index.cache_clear()
        monkeypatch.setenv("NEXUS_SFX_LIBRARY_DIR", str(bad_lib))
        assert _load_catalog_index(str(bad_lib)) == {}

        _load_catalog_index.cache_clear()
        monkeypatch.setenv("NEXUS_SFX_LIBRARY_DIR", str(trav_lib))
        assert resolve_sfx_entry("SFX-TRAV-01", non_melodic_only=True) is None
    finally:
        monkeypatch.delenv("NEXUS_SFX_LIBRARY_DIR", raising=False)
        _load_catalog_index.cache_clear()

    # 2) NaN/Inf zaman damgası süzme ve aşırı miks parametrelerini güvenli sınıra kilitleme
    spans = _merge_speech_spans([
        {"w": "bozuk", "s": float("nan"), "e": 1.0},
        {"w": "sonsuz", "s": 1.0, "e": float("inf")},
        {"w": "hak", "s": 0.5, "e": 1.4},
    ])
    assert spans == [(0.5, 1.4)]

    cin_plan = build_cinematic_audio_plan(
        [{"startSec": float("nan"), "dramaticPauseBefore": True, "pauseDurationSec": float("nan"), "isQuote": True}],
        title="İ\u0307SLÂM VE KÂİNAT",
        non_melodic_only=True,
    )
    assert cin_plan["nonMelodicOnly"] is True

    mix_plan = build_3layer_mix_plan(
        [{"sceneIndex": 0, "startSec": float("nan"), "endSec": -3.0, "dramaticPauseBefore": True, "pauseDurationSec": 99.0}],
        speech_ducking_db=float("nan"),
        dramatic_pause_sec=float("inf"),
        peak_ceiling_dbfs=float("nan"),
        non_melodic_only=True,
    )
    assert mix_plan["speechDuckingDb"] <= -8.0
    assert mix_plan["peakCeilingDbfs"] <= -0.9
    assert mix_plan["dramaticPauseSec"] >= 0.0

    # 3) Anlatıcı / korumalı #0069 WAV üzerine yazım sert biçimde reddedilir
    narr_probe = tmp_path / "narr_probe.wav"
    narr_probe.write_bytes(b"RIFF" + b"\x00" * 44)
    with pytest.raises(ValueError):
        render_3layer_master_sfx_wav([], [], 2.0, str(narr_probe), narrator_wav_path=str(narr_probe))
    with pytest.raises(ValueError):
        render_3layer_master_sfx_wav([], [], 2.0, str(tmp_path / "ses__100_AYNI_SES_ONAYLI.wav"))
    with pytest.raises(ValueError):
        render_3layer_master_sfx_wav([], [], 2.0, str(tmp_path / "kutlu-dogum-571-1dk" / "ses.wav"))
    with pytest.raises(ValueError):
        render_3layer_master_sfx_wav([], [], 2.0, "bad\x00out.wav")


def test_katalog_k84_service_and_sorgula_cli_hardening(tmp_path):
    import json
    import sqlite3
    import subprocess
    import sys
    from pathlib import Path
    import pytest
    from core.katalog_service import (
        DEFAULT_KATALOG_DB_PATH,
        _build_fts_match,
        _connect_ro,
        _safe_json_loads,
        audit_plan_hanefi_and_non_melodic_compliance,
        norm_ascii,
        resolve_production_kit,
        search_catalog,
    )

    # 1) Türkçe NFD İ\u0307 katlaması, bozuk JSON & FTS5 kaçış güvenliği
    assert norm_ascii("İ\u0307SLÂM VE HİZMET") == "islam ve hizmet"
    assert _safe_json_loads("{bozuk", {"ok": 0}) == {"ok": 0}
    fts_expr = _build_fts_match(['Mekke" OR', "AND", "NOT", "ra*hmet"])
    assert "AND" not in fts_expr and "*" * 2 not in fts_expr

    with pytest.raises(ValueError):
        _connect_ro("   ")
    with pytest.raises(ValueError):
        _connect_ro("bad\x00path.db")
    with pytest.raises(FileNotFoundError):
        _connect_ro(str(tmp_path / "missing.db"))
    assert not (tmp_path / "missing.db").exists()

    ro_conn = _connect_ro(DEFAULT_KATALOG_DB_PATH)
    try:
        with pytest.raises(sqlite3.OperationalError):
            ro_conn.execute("CREATE TABLE _bad (x INT)")
    finally:
        ro_conn.close()

    # 2) LRU cache izolasyonu + limit sınırlama + Hanefî/karakter URL engeli
    sr_clamped = search_catalog("mekke", limit="999", include_verse_details=False)
    assert sr_clamped["ok"] is True and sr_clamped["total_returned"] <= 200

    kit1 = resolve_production_kit("571 Mekke şafağı", include_verse_details=False)
    if kit1["bridge_matches"]:
        kit1["bridge_matches"][0]["oncelikli_bg_ids"].append("__tamper__")
        kit2 = resolve_production_kit("571 Mekke şafağı", include_verse_details=False)
        assert "__tamper__" not in kit2["bridge_matches"][0]["oncelikli_bg_ids"]

    bad_char_audit = audit_plan_hanefi_and_non_melodic_compliance([
        {"sceneIndex": 0, "useCharacter": True, "characterImageUrl": "/static/bad.png"},
        {"sceneIndex": 1, "katalogSfxLayers": {"zemin": {"id": "SFX-X", "melodisiz_uygun": "bad"}}},
    ])
    assert bad_char_audit["hanefiCompliant"] is False
    assert bad_char_audit["nonMelodicLocked"] is False

    # 3) CLI sorgula.py doğrulama testleri
    cli = str(Path(r"E:\aiajanvideo") / "katalog" / "araclar" / "sorgula.py")
    for args in (
        ["   ", "--json"],
        ["mekke", "--tur", "gecersiz_tur", "--json"],
        ["mekke", "--db", str(tmp_path / "no_db.sqlite"), "--json"],
    ):
        proc = subprocess.run(
            [sys.executable, cli, *args],
            cwd=r"E:\aiajanvideo",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert proc.returncode == 2
        payload = json.loads(proc.stdout)
        assert payload["ok"] is False and payload["error"]
