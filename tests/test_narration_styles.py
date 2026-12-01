import json
import pytest

from core import director_brain as db
from core import narration_styles_library as nsl


def test_builtin_narration_styles_include_signature_hasbihal():
    cat = nsl.narration_catalog()
    assert cat["total"] >= 5
    assert cat["default_id"] == "hasbihal_gurup"
    sig = nsl.get_narration_style("hasbihal_gurup")
    assert sig["code"] == "USLUP-01"
    assert sig["target_wpm"] == 85
    assert len(sig["structure_acts"]) == 5
    assert any("İhvânî" in line for line in sig["sample_lines"])


def test_custom_narration_style_save_select_and_delete(tmp_path, monkeypatch):
    monkeypatch.setattr(nsl, "CUSTOM_NARRATION_STYLES_FILE", str(tmp_path / "custom_styles.json"))
    created = nsl.save_custom_narration_style(
        {
            "name": "Seher & Sükût",
            "category": "Özel Tefekkür",
            "target_wpm": 80,
            "description": "Kısa ve derin nefesli gece üslubu",
            "structure_acts": ["1. Sükût", "2. Zikir", "3. Dua"],
            "sample_lines": ["Gece sükûnete erdi...", "Kalbini Rabbine aç."],
        }
    )
    assert created["id"].startswith("custom_")
    assert created["is_builtin"] is False
    assert nsl.get_narration_style(created["id"])["name"] == "Seher & Sükût"
    assert len(nsl.list_narration_styles()) == len(nsl.NARRATION_STYLES) + 1

    # Yerleşik üsluplar silinemez
    assert nsl.delete_custom_narration_style("hasbihal_gurup") is False
    # Özel üslup temizce silinir
    assert nsl.delete_custom_narration_style(created["id"]) is True
    assert len(nsl.list_narration_styles()) == len(nsl.NARRATION_STYLES)


def test_director_injects_active_narration_style_into_prompt(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "HISTORY_FILE", str(tmp_path / "h.json"))
    monkeypatch.setattr(db, "ARCHIVES_DIR", str(tmp_path))
    monkeypatch.setattr(db, "KEYS_FILE", str(tmp_path / "yok.json"))
    monkeypatch.setattr(db, "SETTINGS_FILE", str(tmp_path / "settings.json"))
    monkeypatch.setenv("GEMINI_API_KEYS", "k1")
    monkeypatch.setenv("GEMINI_MODELS", "m1")

    captured = {}

    class Resp:
        status_code = 200

        def json(self):
            payload = {
                "title": "Medine Özlemi",
                "slug": "medine-ozlemi",
                "voice": "0069",
                "lines": [
                    "Medine ufuklarında güneş batarken,",
                    "Efendimiz ashabına döndü;",
                    "İhvânî... kardeşlerimi çok özledim.",
                    "Beni görmeden inanan o kardeşlerimi.",
                    "Rabbim bizi şefaatine nail eylesin.",
                ],
            }
            return {
                "candidates": [
                    {"content": {"parts": [{"text": "```nexus-video\n" + json.dumps(payload, ensure_ascii=False) + "\n```"}]}}
                ]
            }

    def fake_post(url, json=None, headers=None, timeout=None):
        captured["system_instruction"] = json["system_instruction"]["parts"][0]["text"]
        return Resp()

    monkeypatch.setattr(db.requests, "post", fake_post)
    r = db.DirectorBrain().chat("Bana 20 saniyelik hasbihal videosu yaz", narration_style="hasbihal_gurup")
    assert "Gurup & Hasbihâl" in captured["system_instruction"]
    assert "İhvânî..." in captured["system_instruction"]
    assert '"narration_style": "hasbihal_gurup"' in r["reply"]


def test_build_scene_specs_carries_narration_style(tmp_path, monkeypatch):
    import core.orchestrator as orch

    monkeypatch.setattr(orch, "VISUAL_REGISTRY_PATH", str(tmp_path / "reg.json"))
    specs = orch.build_scene_specs(
        ["Medine ufuklarında güneş batarken,", "Rabbim bizi onun şefaatine nail eylesin."],
        "style-prop-test",
        title="Medine Hasbihâli",
        duration=8.0,
        narration_style="hasbihal_gurup",
    )
    assert len(specs) == 2
    assert all(s["narrationStyleId"] == "hasbihal_gurup" for s in specs)


def test_server_narration_styles_endpoints(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from web import server

    monkeypatch.setattr(db, "SETTINGS_FILE", str(tmp_path / "settings.json"))
    monkeypatch.setattr(nsl, "CUSTOM_NARRATION_STYLES_FILE", str(tmp_path / "custom_styles.json"))
    client = TestClient(server.app)

    r_list = client.get("/api/narration_styles")
    assert r_list.status_code == 200
    body = r_list.json()
    assert body["total"] >= 5
    assert body["active_style_id"] == "hasbihal_gurup"

    r_sel = client.post("/api/narration_styles/select", json={"style_id": "munacat_seher"})
    assert r_sel.status_code == 200
    assert r_sel.json()["active_style_id"] == "munacat_seher"
    assert client.get("/api/settings").json()["settings"]["narration_style"] == "munacat_seher"

    r_bad = client.post("/api/narration_styles/select", json={"style_id": "olmayan_uslup"})
    assert r_bad.status_code == 404

    r_create = client.post(
        "/api/narration_styles",
        json={"name": "Deneme Üslup", "target_wpm": 88, "description": "Test", "activate": True},
    )
    assert r_create.status_code == 200
    new_id = r_create.json()["style"]["id"]
    assert client.get("/api/settings").json()["settings"]["narration_style"] == new_id

    r_del = client.delete(f"/api/narration_styles/{new_id}")
    assert r_del.status_code == 200
    assert client.get("/api/settings").json()["settings"]["narration_style"] == "hasbihal_gurup"


def test_director_prompt_prevents_medine_cliche_and_keeps_summary_concise():
    style = nsl.get_narration_style("hasbihal_gurup")
    style_prompt = nsl.build_director_style_prompt(style)
    assert "KONU SADAKATİ" in style_prompt
    assert "kopyalama" in style_prompt.lower()
    assert style.get("sample_lines_quran")
    assert len(db._build_skills_summary_for_director()) < 800
    assert "ASLA" in db.DIRECTOR_SYSTEM_INSTRUCTION and "Medine ufuklarında" in db.DIRECTOR_SYSTEM_INSTRUCTION
    assert "Efendimiz buyurdu ki" in db.DIRECTOR_SYSTEM_INSTRUCTION


def test_find_script_flaws_catches_cliches_bad_theology_and_preserves_siyer():
    style = nsl.get_narration_style("hasbihal_gurup")
    bad_reply = '```nexus-video\n' + json.dumps({
        "title": "İhlâs",
        "lines": [
            "Medine ufuklarında akşam kızıllığı belirirken,",
            "Rabbimiz kat'î hakikati şöyle beyan eder:",
            "İhlâs sûresi kalplerde çınlar:",
            "O hiçbir şeye muhtaç olmayan, her şeyin muhtacı Samad.",
            "Rabbim bizi... affetsin."
        ]
    }, ensure_ascii=False) + '\n```'
    flaws = db.find_script_flaws("İhlâs Sûresi 20 saniye video", bad_reply, 20, 5, style)
    assert any("Medine ufukları" in f for f in flaws)
    assert any("çınlar" in f for f in flaws)
    assert any("muhtacı" in f for f in flaws)

    siyer_reply = '```nexus-video\n' + json.dumps({
        "title": "İhvânî",
        "lines": [
            "Medine ufuklarında güneş batarken,",
            "Efendimiz Aleyhissalâtü Vesselâm ashabına buyurdu ki;",
            "İhvânî... kardeşlerimi çok özledim.",
            "Beni görmeden inanan o kardeşlerimi.",
            "Rabbim bizi... şefaatine nail eylesin."
        ]
    }, ensure_ascii=False) + '\n```'
    assert db.find_script_flaws("İhvânî hadisi üzerine 20 saniye Siyer videosu", siyer_reply, 20, 5, style) == []

    stiff_reply = '```nexus-video\n' + json.dumps({
        "title": "İhlâs Sûresi",
        "slug": "ihlas-suresi-20sn-tefekkür",
        "lines": [
            "Varlık Tek Olan'a muhtaçken kalpler hep O'nu arar,",
            "İhlâs sûresi tevhid hakikatini kalbe nakşeder:",
            "Allah Ahad'dır; hiçbir şeye muhtaç olmayan Samed'dir.",
            "Doğurmamış, doğurulmamış, dengi bulunmayan biricik Rab'dir.",
            "Rabbim bizi ihlâsla O'na bağlanan kullarından eylesin."
        ]
    }, ensure_ascii=False) + '\n```'
    stiff_flaws = db.find_script_flaws("İhlâs Sûresi 20 saniye video", stiff_reply, 20, 5, style)
    assert any("nakşeder" in f for f in stiff_flaws)
    assert any("kelime bütçesi" in f for f in stiff_flaws)

    enforced = db.enforce_nexus_video_constraints(stiff_reply, 20, 5, style_id="hasbihal_gurup")
    assert '"slug": "ihlas-suresi-20sn-tefekkur"' in enforced


def test_k73_styles_pacing_gain_balance_and_director_hanefi_gate(tmp_path, monkeypatch):
    from core.katalog_service import contains_forbidden_figurative_terms

    monkeypatch.setattr(nsl, "CUSTOM_NARRATION_STYLES_FILE", str(tmp_path / "custom_styles.json"))

    assert nsl.get_narration_style("GURUP & HASBİHÂL")["id"] == "hasbihal_gurup"
    for style in nsl.list_narration_styles():
        assert nsl.validate_style_pacing_and_gains(style) == []
        blob = " ".join(
            [str(style.get("description") or ""), *(style.get("sample_lines") or []), *(style.get("sample_lines_quran") or [])]
        )
        assert contains_forbidden_figurative_terms(blob) is None

    custom = nsl.save_custom_narration_style(
        {"name": "Şükür & İhlâs", "target_wpm": 86, "voice_gain": 1.0, "sfx_gain": 1.9}
    )
    assert "custom_sukur" in custom["id"]
    assert custom["sfx_gain"] <= custom["voice_gain"]
    assert nsl.validate_style_pacing_and_gains(custom) == []

    fig_reply = '```nexus-video\n' + json.dumps({
        "title": "Deneme",
        "lines": [
            "Gökyüzü açılırken insan figürü belirir.",
            "Burada cartoon_eyes çizimi parlar.",
            "Rabbim bizi doğruluktan ayırmasın.",
        ],
    }, ensure_ascii=False) + '\n```'
    fig_flaws = db.find_script_flaws("Sabır üzerine 12 saniyelik video", fig_reply, 12, 3, nsl.get_narration_style("hasbihal_gurup"))
    assert any("Hanefî" in f for f in fig_flaws)

    fast_lines = ["Hikmet ve sabır kalbi aydınlatan sekiz kelimelik derin bir nurdur."] * 15
    fast_reply = '```nexus-video\n' + json.dumps({"title": "Hızlı Akış", "lines": fast_lines}, ensure_ascii=False) + '\n```'
    fast_flaws = db.find_script_flaws("Sabır 60 saniye video", fast_reply, 60, 15, nsl.get_narration_style("munacat_seher"))
    assert any("kelime bütçesi" in f for f in fast_flaws)
    assert "Hanefî Fıkhı" in db.DIRECTOR_SYSTEM_INSTRUCTION
