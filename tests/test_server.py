import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from core import director_brain as db
from core import narration_styles_library as nsl
from core import orchestrator as orch
from core import studio_rules as sr
from web import server


@pytest.fixture()
def client(tmp_path, monkeypatch):
    tmp_public = tmp_path / "public"
    tmp_public.mkdir()
    tmp_proj = tmp_path / "cache" / "projeler"
    tmp_proj.mkdir(parents=True)
    tmp_uploads = tmp_path / "cache" / "uploads"
    tmp_uploads.mkdir(parents=True)
    monkeypatch.setattr(db, "HISTORY_FILE", str(tmp_path / "director_chat_history.json"))
    monkeypatch.setattr(db, "ARCHIVES_DIR", str(tmp_path / "chat_archives"))
    monkeypatch.setattr(db, "SETTINGS_FILE", str(tmp_path / "user_settings.json"))
    monkeypatch.setattr(db, "CUSTOM_SKILLS_FILE", str(tmp_path / "custom_skills.json"))
    monkeypatch.setattr(nsl, "CUSTOM_NARRATION_STYLES_FILE", str(tmp_path / "custom_narration_styles.json"))
    monkeypatch.setattr(orch, "VISUAL_REGISTRY_PATH", str(tmp_path / "used_visual_registry.json"))
    monkeypatch.setattr(sr, "STUDIO_RULES_FILE", str(tmp_path / "studio_rules.json"))
    monkeypatch.setattr(sr, "CANLI_KURALLAR_MD_PATH", str(tmp_path / "02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md"))
    sr._RULES_CACHE.update({"path": "", "mtime_ns": -1, "data": None})
    monkeypatch.setattr(server, "PUBLIC_DIR", str(tmp_public))
    monkeypatch.setattr(server, "PROD_DIR", str(tmp_proj))
    monkeypatch.setattr(server, "UPLOADS_DIR", str(tmp_uploads))
    orig_chain = list(server.director_brain.model_chain)
    orig_dead = set(server.director_brain._dead_models)
    orig_errors = list(server.ERROR_LOG)
    orig_cloud_url = server.turso_client.cloud_base_url
    orig_voice = server.CURRENT_VOICE
    orig_pkg = dict(server.CURRENT_STATE.get("pre_render_package") or {})
    try:
        yield TestClient(server.app)
    finally:
        server.director_brain.model_chain = orig_chain
        server.director_brain._dead_models = orig_dead
        server.turso_client.cloud_base_url = orig_cloud_url
        server.CURRENT_VOICE = orig_voice
        server.CURRENT_STATE["pre_render_package"] = orig_pkg
        server.ERROR_LOG.clear()
        server.ERROR_LOG.extend(orig_errors)


def test_index_and_health(client):
    assert client.get("/").status_code == 200
    h = client.get("/api/health").json()
    assert h["status"] == "ok" and "ffmpeg" in h


@pytest.mark.parametrize("slug", ["", "..", "../x", "a/b", "A B"])
def test_produce_rejects_bad_slug(client, slug):
    r = client.post("/api/produce", json={"project_slug": slug, "title": "t", "lines": ["a"]})
    assert r.status_code == 422
    assert r.json()["status"] == "error"


def test_produce_validates_body(client):
    assert client.post("/api/produce", json={"project_slug": "ok", "title": "t", "lines": []}).status_code == 422


def test_cors_only_for_localhost(client):
    ok = client.options("/api/state", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    bad = client.options("/api/state", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in bad.headers


def test_set_model_moves_to_front(client):
    r = client.post("/api/set_model", json={"model": "model-x"}).json()
    assert r["active_model"] == "model-x"


def test_error_log_roundtrip(client):
    client.post("/api/errors/clear")
    client.post("/api/errors/report", json={"error": {"message": "boom"}})
    assert client.get("/api/errors").json()["errors"][-1]["message"] == "boom"
    client.post("/api/errors/clear")
    assert client.get("/api/errors").json()["errors"] == []


def test_clear_chat_and_cache(client):
    r = client.post("/api/chat/clear", json={"clear_cache": True})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "cleared"
    assert body["cache_cleared"] is True
    assert len(body["history"]) == 1
    assert body["history"][0]["role"] == "model"


def test_settings_updates_cloud_tts_url_and_model(client):
    r = client.post(
        "/api/settings",
        json={"cloud_tts_url": "https://yeni-vox.example.workers.dev/", "model": "gemini-3.5-flash"},
    )
    assert r.status_code == 200
    st = r.json()["settings"]
    assert st["cloud_tts_url"] == "https://yeni-vox.example.workers.dev"
    assert server.turso_client.cloud_base_url == "https://yeni-vox.example.workers.dev"
    assert server.director_brain.model_chain[0] == "gemini-3.5-flash"


def test_katalog_k12_web_endpoints_and_mix_settings(client):
    # 1. Katalog özet & FTS5 arama API'si
    r_stats = client.get("/api/katalog/stats")
    assert r_stats.status_code == 200
    st_json = r_stats.json()
    assert st_json["total_varliklar"] == 2749
    assert st_json["non_melodic_sfx_count"] == 1864
    assert st_json["sure_ayet_eslesmeleri_count"] >= 133

    r_search = client.get("/api/katalog/search", params={"q": "Mekke şafak", "tur": "bg", "limit": 5})
    assert r_search.status_code == 200
    s_json = r_search.json()
    assert s_json["total_returned"] >= 1
    assert any("mecca" in item["id"] or "kaaba" in item["id"] for item in s_json["items"])

    # 2. Tam reçete API'si
    r_rec = client.get("/api/katalog/recipe", params={"q": "Nur Suresi 34. ayet"})
    assert r_rec.status_code == 200
    rec_json = r_rec.json()
    assert rec_json["surah_no"] == 24 and rec_json["ayah_no"] == 34
    assert rec_json["recipe"]["sfx"]["zemin"]["melodisiz_uygun"] == 1

    # 3. Canlı Storyboard ön izleme API'si
    r_sb = client.post(
        "/api/katalog/storyboard_preview",
        json={
            "title": "Kutlu Doğum 571",
            "lines": [
                "571 yılının seherinde Mekke sokakları aydınlandı,",
                "Kâbe-i Muazzama üzerinde rahmet bulutları toplandı,",
                "Kisrâ sarayının burçları sarsılıp ateşi söndü,",
                "Hira mağarasında ilk vahiy nuru indirildi,",
                "Rabbim bizi âlemlere rahmet olan Nebî'ye ümmet eylesin.",
            ],
        },
    )
    assert r_sb.status_code == 200
    sb_json = r_sb.json()
    assert sb_json["scenesCount"] == 5
    assert sb_json["mixPlanSummary"]["nonMelodicVerified"] is True
    assert sb_json["mixPlanSummary"]["maxSimultaneousLayers"] == 3
    assert sb_json["scenes"][0]["viralHook"]["enabled"] is True

    # 4. Ses / Zemin / SFX Denge ayarları kalıcılığı
    r_mix = client.post(
        "/api/settings",
        json={"mix_voice_gain": 1.15, "mix_ambient_gain": 0.75, "mix_sfx_gain": 0.9, "enable_sfx": True},
    )
    assert r_mix.status_code == 200
    mix_st = r_mix.json()["settings"]
    assert mix_st["mix_voice_gain"] == 1.15
    assert mix_st["mix_ambient_gain"] == 0.75
    assert mix_st["mix_sfx_gain"] == 0.9
    assert mix_st["enable_sfx"] is True

    # 5. UI HTML panel kontrolleri
    html = client.get("/").text
    for ui_id in ("settings-tab-katalog", "mix-voice-slider", "katalog-search-input", "previewKatalogStoryboard"):
        assert ui_id in html, f"Web UI icinde eksik K-12 elemani: {ui_id}"


def test_katalog_k35_concurrency_error_resilience_and_xss_esc(client, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import core.katalog_service as ks

    # 1. Eşzamanlı 12 paralel FTS5 & reçete & stats isteği SQLite kilit hatası olmadan dönmeli
    queries = ["Mekke şafak", "İsrâ 17:1", "Âyetü'l-Kürsî", "Asr 103:1", "Mülk 67:3", "İhlâs"]

    def _hit(i):
        q = queries[i % len(queries)]
        if i % 3 == 0:
            return client.get("/api/katalog/stats")
        if i % 3 == 1:
            return client.get("/api/katalog/search", params={"q": q, "limit": 5})
        return client.get("/api/katalog/recipe", params={"q": q})

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_hit, range(12)))
    assert all(r.status_code == 200 and r.json().get("status") == "success" for r in results)

    # 2. Bilinmeyen narration_style ile storyboard preview 500 üretmemeli
    r_unknown = client.post(
        "/api/katalog/storyboard_preview",
        json={"title": "Test", "lines": ["Mekke gecesi sessizdi."], "narration_style": "olmayan_uslub_xyz"},
    )
    assert r_unknown.status_code == 200 and r_unknown.json()["scenesCount"] == 1

    # 3. Veritabanı yokken 500 çökmesi yerine 503 döndürmeli
    monkeypatch.setattr(ks, "DEFAULT_KATALOG_DB_PATH", r"E:\aiajanvideo\katalog\veri\olmayan_db_k35.db")
    r_missing = client.get("/api/katalog/stats")
    assert r_missing.status_code == 503

    # 4. Web UI XSS güvenli HTML kaçış yardımcısı
    html = client.get("/").text
    assert "function _escHtml(" in html and "_escHtml(e.message)" in html


def test_katalog_k51_web_studio_e2e_k37_to_k50_parity_and_cli(client, tmp_path):
    import json
    import re
    import subprocess
    from pathlib import Path

    # 1. Storyboard Preview K-37..K-50 tam kural uyumu (tematik havuz, hadis+ayet dengesi, vurgu temizligi, 6/6 bastirma)
    r_sb = client.post(
        "/api/katalog/storyboard_preview",
        json={
            "title": "Sabır · Mîzân · İcâbet",
            "lines": [
                "Karanlık kuyu ve zindan duvarları ardında sabır sessizce neşet etti.",
                "Yûsuf Sûresi 12:87 buyurur: Allah'ın rahmetinden asla ümit kesmeyin.",
                "Rahmân Sûresi 55:19 buyurur: İki denizi birbirine salıvermiştir, kavuşurlar.",
                "Kıyamet günü hakkaniyet terazisi olan mîzân kurulacaktır.",
                "Bakara Sûresi 2:186 buyurur: Kullarım Beni sana sorarsa Ben çok yakınım.",
                "Efendimiz buyurdu ki: Merhamet etmeyene merhamet olunmaz. (Buhârî)",
            ],
            "narration_style": "tefekkur_hikmet",
        },
    )
    assert r_sb.status_code == 200
    d = r_sb.json()
    assert d["scenesCount"] == 6
    assert d["katalogSummary"]["suppressedFloatingAnimScenes"] == 6
    assert d["mixPlanSummary"]["nonMelodicVerified"] is True
    sc = d["scenes"]
    assert sc[0]["backgroundId"] == "bg_yusuf_eleven_stars_well_light"
    assert sc[2]["backgroundId"] in ("bg_rahman_19_two_seas_coral", "bg_furkan_two_seas_barrier", "bg_fatir_two_seas_pearls_depth")
    assert sc[3]["backgroundId"] in ("bg_elmalili_001_004_maliki_yevmiddin_mizan", "bg_nisa_atom_scale_justice", "bg_fatiha_yevmiddin_horizon")
    assert sc[4]["backgroundId"] == "bg_elmalili_002_186_fe_inni_qarib_dua_icabet_whisper_nur"
    assert sc[5]["isQuote"] is True and sc[5]["quoteType"] == "hadith" and sc[5]["quoteSource"] == "BUHÂRÎ"
    assert all(item["disableFloatingAnim"] is True for item in sc)
    for item in sc:
        v = ((item.get("sfx") or {}).get("vurgu") or {}).get("id", "")
        assert not v.startswith("SFX-SR-")

    # 2. /api/katalog/recipe?q=... ve CLI sorgula.py --json esitligi
    root = Path(__file__).resolve().parent.parent
    for q in ("Mülk Sûresi 67:3 semâların uyumu", "Bakara 2:255 Âyetü'l-Kürsî"):
        r_rec = client.get("/api/katalog/recipe", params={"q": q})
        assert r_rec.status_code == 200
        api_rec = r_rec.json()["recipe"]
        p = subprocess.run(
            ["python", "katalog/araclar/sorgula.py", q, "--json"],
            cwd=str(root), capture_output=True, text=True, encoding="utf-8",
        )
        assert p.returncode == 0
        cli = json.loads(p.stdout)
        assert cli["recipe"]["bg"]["id"] == api_rec["bg"]["id"]
        assert cli["recipe"]["sfx"]["gecis"]["id"] == api_rec["sfx"]["gecis"]["id"]
        assert not cli["recipe"]["sfx"]["vurgu"]["id"].startswith("SFX-SR-")

    # 3. Web Studio inline JS sözdizimi dogrulamasi (node --check)
    html = client.get("/").text
    scripts = [s for s in re.findall(r"<script[^>]*>(.*?)</script>", html, re.S | re.I) if s.strip()]
    assert scripts
    for idx, sc_code in enumerate(scripts):
        js_file = tmp_path / f"ui_{idx}.js"
        js_file.write_text(sc_code, encoding="utf-8")
        chk = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True)
        assert chk.returncode == 0, chk.stderr


def test_katalog_k52_recipe_cli_thematic_sync_and_ui_badges(client):
    import json
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    cases = [
        ("Rahmân Sûresi 55:19 iki deniz berzah", {"bg_rahman_19_two_seas_coral", "bg_furkan_two_seas_barrier", "bg_fatir_two_seas_pearls_depth"}),
        ("Yûsuf Sûresi 12:87 kuyu sabır", {"bg_yusuf_eleven_stars_well_light"}),
        ("Kıyamet mîzân adalet terazisi", {"bg_elmalili_001_004_maliki_yevmiddin_mizan", "bg_nisa_atom_scale_justice", "bg_fatiha_yevmiddin_horizon"}),
        ("Sevr mağarası 9:40 hicret", {"bg_tevbe_sevr_cave_sekine"}),
        ("Bakara 2:186 kullarım beni çok yakınım", {"bg_elmalili_002_186_fe_inni_qarib_dua_icabet_whisper_nur"}),
    ]
    for q, expected_bgs in cases:
        r_rec = client.get("/api/katalog/recipe", params={"q": q})
        assert r_rec.status_code == 200
        api_bg = r_rec.json()["recipe"]["bg"]["id"]
        assert api_bg in expected_bgs, (q, api_bg, expected_bgs)

        p = subprocess.run(
            ["python", "katalog/araclar/sorgula.py", q, "--json"],
            cwd=str(root), capture_output=True, text=True, encoding="utf-8",
        )
        assert p.returncode == 0
        cli = json.loads(p.stdout)
        assert cli["recipe"]["bg"]["id"] == api_bg
        assert not cli["recipe"]["sfx"]["vurgu"]["id"].startswith("SFX-SR-")

    html = client.get("/").text
    assert "NO_FLOATING_ICON" in html
    assert "sc.quoteSource" in html
    assert "suppressedFloatingAnimScenes" in html


def test_katalog_k61_api_contracts_security_and_error_resilience(client):
    # 1) /api/katalog/stats canlı köprü sayımı (138), audio_mix_defaults ve hanefi_compliant sunmalı
    r_stats = client.get("/api/katalog/stats")
    assert r_stats.status_code == 200
    st = r_stats.json()
    assert st["sure_ayet_eslesmeleri_count"] == 138
    assert st["hanefi_compliant"] is True
    assert st["non_melodic_locked"] is True
    assert st["audio_mix_defaults"]["speech_ducking_db"] == -8.0
    assert st["audio_mix_defaults"]["dramatic_pause_sec"] == 0.40
    assert st["audio_mix_defaults"]["peak_ceiling_dbfs"] == -0.9

    # 2) /api/katalog/search geçersiz tür filtresinde 422 dönmeli
    r_bad_tur = client.get("/api/katalog/search", params={"q": "Mekke", "tur": "gecersiz_tur_k61"})
    assert r_bad_tur.status_code == 422
    assert r_bad_tur.json()["status"] == "error"

    # 3) /api/katalog/storyboard_preview boşluk satırlarında fallback + hanefiCompliant
    r_blank_lines = client.post(
        "/api/katalog/storyboard_preview",
        json={"title": "İSRÂ", "lines": ["   ", ""]},
    )
    assert r_blank_lines.status_code == 200
    sb = r_blank_lines.json()
    assert sb["scenesCount"] == 5
    assert sb["mixPlanSummary"]["hanefiCompliant"] is True
    assert sb["katalogSummary"]["hanefiCompliant"] is True

    # 4) /api/tefsir/cinema-catalog Türkçe combining-dot U+0307 sorgusu ve /api/tefsir/ayah sınır kontrolü
    r_cat_nfd = client.get("/api/tefsir/cinema-catalog", params={"q": "I\u0307SRÂ"})
    assert r_cat_nfd.status_code == 200
    assert r_cat_nfd.json()["matched"] >= 1
    r_ayah_oob = client.get("/api/tefsir/ayah/99999")
    assert r_ayah_oob.status_code in (404, 503)

    # 5) /api/videos sözleşmesi ve /api/produce path traversal / olmayan ses 422 reddi
    r_vids = client.get("/api/videos")
    assert r_vids.status_code == 200
    vids = r_vids.json()
    assert vids["status"] == "success"
    assert isinstance(vids["videos"], list) and vids["total"] == len(vids["videos"])

    r_trav = client.post(
        "/api/produce",
        json={
            "project_slug": "gecerli-slug-k61",
            "title": "Test",
            "lines": ["Mekke şafak"],
            "custom_audio_path": r"C:\Windows\System32\drivers\etc\hosts",
        },
    )
    assert r_trav.status_code == 422
    assert r_trav.json()["status"] == "error"


def test_k76_studio_ui_api_contracts_xss_and_status_sync():
    import re
    from pathlib import Path
    from fastapi.testclient import TestClient
    from core.production_tracker import STEP_STATUS
    from web import server

    root = Path(__file__).resolve().parent.parent
    html_src = (root / "web" / "index.html").read_text(encoding="utf-8")

    # 1. DOM XSS / tırnak kırma önlemleri ve tekil kaçış yardımcı kuralı
    assert "loadKatalogStats()" in html_src[html_src.index("DOMContentLoaded"):html_src.index("DOMContentLoaded") + 400]
    assert "%100 Hanefî Figürsüz · Melodisiz Kilit" in html_src
    assert "onclick=\"openVideoModal('${v.video_url}'" not in html_src
    assert "onclick=\"selectSkill('${s.id}')\"" not in html_src
    assert "onclick=\"toggleCardAudio('${v.id}')\"" not in html_src
    assert "data-url=\"${_escHtml(v.video_url)}\"" in html_src
    assert "data-payload=\"${_escHtml(JSON.stringify(payload))}\"" in html_src
    assert "function escapeHtml(str) {\n      return _escHtml(str);\n    }" in html_src

    # 2. Üretim durumu polling sabitleri backend ProductionTracker durumlarıyla birebir örtüşmeli
    for st_name in STEP_STATUS.values():
        assert st_name in html_src, f"UI polling eksik durum: {st_name}"
    assert "result.detail || result.message || result.error" in html_src

    # 3. index.html içindeki tüm statik /api/... yolları backend FastAPI yönlendirmelerinde kayıtlı olmalı
    registered_paths = {getattr(r, "path", "") for r in server.app.routes}
    static_api_calls = set(re.findall(r"fetch\(\s*['\"](/api/[a-zA-Z0-9_/-]+)", html_src))
    for path in static_api_calls:
        assert path in registered_paths, f"Kayıtsız frontend API yolu: {path}"

    # 4. UI tarafından tüketilen ana JSON sözleşmeleri canlı yanıt vermeli
    client = TestClient(server.app)
    assert client.get("/").status_code == 200
    assert client.get("/api/health").status_code == 200
    r_skills = client.get("/api/skills")
    assert r_skills.status_code == 200
    sk_body = r_skills.json()
    assert isinstance(sk_body.get("skills"), list) and "scene_skills_catalog" in sk_body

    r_sc = client.get("/api/scene_skills")
    assert r_sc.status_code == 200
    sc_body = r_sc.json()
    assert sc_body["visual_library"]["total_backgrounds"] >= 478
    assert sc_body["text_library"]["total_text_skills"] >= 75

    r_ps = client.get("/api/production/status")
    assert r_ps.status_code == 200
    ps_body = r_ps.json()
    assert "status" in ps_body and "progress_percent" in ps_body


def test_paket1_2_3_fixes_settings_purge_turso_creds_and_ui_safety(client, tmp_path, monkeypatch):
    import json
    from pathlib import Path
    import core.turso_client as tc

    # 1. /api/settings geçersiz cloud_tts_url ve geçersiz preferred_meal'i 422 ile reddetmeli, Hanefi kilidini yazarken korumalı
    bad_url = client.post("/api/settings", json={"cloud_tts_url": "ftp://evil.example"})
    assert bad_url.status_code == 422
    bad_meal = client.post("/api/settings", json={"preferred_meal": "olmayan_meal"})
    assert bad_meal.status_code == 422

    ok_set = client.post(
        "/api/settings",
        json={"use_character": True, "preferred_meal": "kuran_yolu", "cloud_tts_url": ""},
    )
    assert ok_set.status_code == 200
    st_saved = ok_set.json()["settings"]
    assert st_saved["use_character"] is False
    assert st_saved["preferred_meal"] == "kuran_yolu"
    assert st_saved["cloud_tts_url"].startswith("https://")
    saved_disk = json.loads(Path(db.SETTINGS_FILE).read_text(encoding="utf-8"))
    assert saved_disk["use_character"] is False

    # 2. /api/voices/select ayarı diske kalıcı kaydetmeli
    r_sel = client.post("/api/voices/select", json={"voice_id": "deneme_77"})
    assert r_sel.status_code == 200
    assert json.loads(Path(db.SETTINGS_FILE).read_text(encoding="utf-8"))["voice"] == "deneme_77"

    # 3. _purge_studio_caches tracker.busy iken .tmp dosyalarını veya state'i silmemeli
    tmp_artifact = Path(server.PUBLIC_DIR) / "render.tmp"
    tmp_artifact.write_text("inflight", encoding="utf-8")
    server.CURRENT_STATE["pre_render_package"]["topic"] = "Aktif Proje"
    with monkeypatch.context() as mp:
        mp.setattr(server.tracker, "status", "REMOTION_RENDERING")
        purged_busy = server._purge_studio_caches()
    assert purged_busy == 0 and tmp_artifact.exists()
    assert server.CURRENT_STATE["pre_render_package"]["topic"] == "Aktif Proje"

    # 4. /api/katalog/storyboard_preview salt-okunur kalmalı (VISUAL_REGISTRY_PATH yaratmamalı/değiştirmemeli)
    reg_file = Path(orch.VISUAL_REGISTRY_PATH)
    assert not reg_file.exists()
    r_pv = client.post("/api/katalog/storyboard_preview", json={"lines": ["Zümer 53 rahmet ayeti.", "Allah bağışlayıcıdır."]})
    assert r_pv.status_code == 200
    assert not reg_file.exists()

    # 5. TursoVoiceClient bozuk kimlik dosyasını varsayılanla ezmemeli
    corrupt_creds = tmp_path / "corrupt_creds.json"
    corrupt_creds.write_text("{BOZUK JSON", encoding="utf-8")
    monkeypatch.setattr(tc, "CREDS_FILE", str(corrupt_creds))
    _cli = tc.TursoVoiceClient(cloud_base_url="https://example.workers.dev")
    assert corrupt_creds.read_text(encoding="utf-8") == "{BOZUK JSON"

    # 6. Web arayüzü sözleşme ve XSS düzeltmeleri + AyetEndRosette Doğu Arapça rakam desteği
    root = Path(__file__).resolve().parent.parent
    html_src = (root / "web" / "index.html").read_text(encoding="utf-8")
    assert 'id="skills-list"' in html_src
    assert 'id="katalog-meal-select"' in html_src
    assert 'id="modal-setting-meal"' in html_src
    assert "_sanitizeMarkdownHtml" in html_src
    assert "_foldTrLower" in html_src
    assert "/api/key_pool" in html_src
    assert "/api/chat/new" in html_src
    assert "selectStyleCategory('${escapeHtml(c)}')" not in html_src

    rosette_src = (root / "src" / "components" / "AyetEndRosette.tsx").read_text(encoding="utf-8")
    assert "normalizeLocalizedDigits" in rosette_src
    hud_src = (root / "src" / "hud-112" / "Video.tsx").read_text(encoding="utf-8")
    assert "ZAKIRUN_ARABIC_FONT" in hud_src and "AyetEndRosette" in hud_src
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    assert "ses.wav" in tv_src and "resolveAyahNumber" in tv_src and "primaryMealSource" in tv_src

    # 7. Canlı Kurallar API uç noktaları ve Saf 4 Sekmeli Zen Web UI doğrulaması
    assert 'id="settings-tab-rules"' in html_src and 'id="rules-terminology-list"' in html_src
    assert 'id="tab-btn-character"' not in html_src
    assert 'id="settings-tab-character"' not in html_src
    assert "HANEFÎ FİGÜRSÜZ KİLİT" in html_src
    r_rules = client.get("/api/rules")
    assert r_rules.status_code == 200 and r_rules.json()["status"] == "success"
    r_add_term = client.post(
        "/api/rules/terminology",
        json={"forbidden": "tanrı", "replacement": "ilâh", "apply_to_meals": True},
    )
    assert r_add_term.status_code == 200
    assert any(t["forbidden"] == "tanrı" and t["replacement"] == "ilâh" for t in r_add_term.json()["terminology_replacements"])
    assert "ilâh" in Path(sr.CANLI_KURALLAR_MD_PATH).read_text(encoding="utf-8")
    r_del_term = client.delete("/api/rules/terminology", params={"forbidden": "tanrı"})
    assert r_del_term.status_code == 200
    assert not r_del_term.json()["terminology_replacements"]

