import json
from pathlib import Path

import pytest

from core import director_brain as db
from core import orchestrator as orch
from core import quran_verse_service as qvs
from core import studio_rules as sr
from core.utils import fold_tr_lower


@pytest.fixture()
def isolated_rules(tmp_path, monkeypatch):
    rules_json = tmp_path / "studio_rules.json"
    rules_md = tmp_path / "CANLI_KURALLAR.md"
    monkeypatch.setattr(sr, "STUDIO_RULES_FILE", str(rules_json))
    monkeypatch.setattr(sr, "CANLI_KURALLAR_MD_PATH", str(rules_md))
    monkeypatch.setattr(orch, "VISUAL_REGISTRY_PATH", str(tmp_path / "used_visual_registry.json"))
    sr._RULES_CACHE.update({"path": "", "mtime_ns": -1, "data": None})
    return rules_json, rules_md


def test_terminology_rule_turkish_inflection_and_instant_md_sync(isolated_rules):
    rules_json, rules_md = isolated_rules

    sr.add_terminology_rule("tanrı", "ilâh", note="İtikadi terminoloji")
    assert rules_json.exists() and rules_md.exists()

    md_text = rules_md.read_text(encoding="utf-8")
    assert "`tanrı`" in md_text and "`ilâh`" in md_text

    assert sr.apply_terminology_rules("Allah'tan başka tanrı yoktur.") == "Allah'tan başka ilâh yoktur."
    assert sr.apply_terminology_rules("Tanrı değil, tek İlâh.") == "İlâh değil, tek İlâh."
    assert sr.apply_terminology_rules("TANRI KELİMESİ") == "İLÂH KELİMESİ"
    assert sr.apply_terminology_rules("tanrıya ve tanrıyı ve tanrının tanrılar") == "ilâha ve ilâhı ve ilâhın ilâhlar"
    assert sr.apply_terminology_rules("Tanrı'nın rahmeti") == "İlâh'ın rahmeti"
    # İlgisiz alt-kelimeleri bozmamalı
    assert sr.apply_terminology_rules("tanrıça heykeli") == "tanrıça heykeli"


def test_live_rules_bypass_verse_lru_cache_and_apply_to_scene_specs(isolated_rules, monkeypatch):
    qvs.lookup_verse.cache_clear()
    monkeypatch.setenv("NEXUS_OFFLINE_QURAN", "1")
    monkeypatch.setattr(
        qvs,
        "_lookup_verse_cached",
        lambda s, a, preferred_meal="diyanet_vakfi": {
            "surahNo": s,
            "ayahNo": a,
            "surahName": "Bakara Sûresi",
            "sourceLabel": "Bakara Sûresi · 255. Âyet",
            "arabicText": "اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ",
            "arabicWords": [{"arapca": "إِلَٰهَ", "turkce": "tanrı"}],
            "mealler": {"diyanet_vakfi": "Allah, O'ndan başka tanrı yoktur."},
            "primaryMealKey": "diyanet_vakfi",
            "primaryMealSource": "Diyanet Vakfı Meâli",
            "primaryMeal": "Allah, O'ndan başka tanrı yoktur.",
            "tursoMealDiyanet": "Allah, O'ndan başka tanrı yoktur.",
            "tefsirSummary": "Allah'tan başka gerçek tanrı yoktur.",
        },
    )

    # Kural yokken ilk çağrı önbellek simülasyonu
    before = qvs.lookup_verse(2, 255)
    assert "tanrı" in before["primaryMeal"]

    # Anlık kural ekle -> yeniden başlatma/cache temizleme olmadan anında güncellenmeli
    sr.add_terminology_rule("tanrı", "ilâh")
    after = qvs.lookup_verse(2, 255)
    assert "tanrı" not in after["primaryMeal"].lower()
    assert after["primaryMeal"] == "Allah, O'ndan başka ilâh yoktur."
    assert after["mealler"]["diyanet_vakfi"] == "Allah, O'ndan başka ilâh yoktur."
    assert after["arabicWords"][0]["turkce"] == "ilâh"

    enriched = qvs.enrich_scene_quote(
        {"isQuote": True, "quoteType": "verse", "quoteSource": "Bakara 255"},
        "Bakara Suresi 255. ayette tanrı yoktur buyrulur",
    )
    assert "tanrı" not in enriched["primaryMeal"].lower()
    assert "ilâh" in enriched["primaryMeal"]

    specs = orch.build_scene_specs(
        ["Bakara Suresi 255: Allah'tan başka tanrı yoktur.", "Tanrı yerine kalplerde tek hakikat anılır."],
        project_slug="kural-test",
        title="Tanrı Değil Tek İlâh",
        persist_registry=False,
    )
    assert "tanrı" not in fold_tr_lower(specs[0]["primaryMeal"])
    assert "ilâh" in fold_tr_lower(specs[0]["primaryMeal"])
    assert "tanrı" not in fold_tr_lower(specs[1]["sceneCaption"])
    assert "ilâh" in fold_tr_lower(specs[1]["sceneCaption"])


def test_director_brain_enforces_live_rules_and_parses_nexus_update_rule(isolated_rules):
    sr.add_terminology_rule("tanrı", "ilâh")
    prompt_block = sr.build_rules_prompt_block()
    assert "tanrı" in prompt_block and "ilâh" in prompt_block

    raw_reply = (
        "Harika!\n"
        "```nexus-video\n"
        + json.dumps(
            {
                "title": "Tanrı Yerine İlâh",
                "slug": "tanri-test",
                "lines": [
                    "Göklerde ve yerde O'ndan başka tanrı yoktur.",
                    "Kalpler yalnızca O'nun zikriyle mutmain olur.",
                    "Her nefes rahmetin sessiz bir şahididir.",
                ],
            },
            ensure_ascii=False,
        )
        + "\n```"
    )
    flaws = db.find_script_flaws("Tevhid konusu", raw_reply, None, 15, {"id": "hasbihal_gurup"})
    assert any("tanrı" in fl and "ilâh" in fl for fl in flaws)

    cleaned = db.enforce_nexus_video_constraints(raw_reply, None, 15)
    assert "tanrı" not in cleaned.lower()
    assert "ilâh" in cleaned.lower()


def test_zip_portability_docs_examples_and_ai_skills_complete():
    root = Path(__file__).resolve().parent.parent
    required_paths = [
        "00_ONCE_BUNU_OKU.md",
        "README.md",
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        "pyproject.toml",
        "yol_haritasi/01_ANAYASA_DEGISMEZ_KURALLAR.md",
        "yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md",
        "yol_haritasi/03_YONETMELIK_VIDEO_URETIMI.md",
        "yol_haritasi/04_YONETMELIK_GELISTIRME_MIMARI.md",
        "yol_haritasi/05_YONETMELIK_ARAYUZ_TASARIMI.md",
        "yol_haritasi/06_ZIP_PAKETLEME_VE_TESLIM.md",
        "yol_haritasi/ornek_yapilandirma/api_keys.example.json",
        "yol_haritasi/ornek_yapilandirma/turso_credentials.example.json",
        "yol_haritasi/ornek_yapilandirma/turso_quran_secret.example.json",
        "brain/studio_rules.json",
        "katalog/araclar/kurallar.py",
        "core/studio_rules.py",
    ]
    for rel in required_paths:
        assert (root / rel).is_file(), f"Eksik ZIP/ajan belgesi: {rel}"

    # Kök dizinde out/ veya dağınık docs/ bulunmamalı; public/ yalnız çekirdek varlıkları içermeli
    assert not (root / "out").exists()
    assert not (root / "docs").exists()
    assert sorted(p.name for p in (root / "public").iterdir()) == ["assets", "fonts", "sfx"]

    # Örnek şablonlarda gerçek token sızıntısı olmamalı
    cfg_dir = root / "yol_haritasi" / "ornek_yapilandirma"
    t_ex = json.loads((cfg_dir / "turso_credentials.example.json").read_text(encoding="utf-8"))
    assert "ORNEK" in t_ex["org_slug"] and "eyJ" not in json.dumps(t_ex)
    q_ex = json.loads((cfg_dir / "turso_quran_secret.example.json").read_text(encoding="utf-8"))
    assert "ORNEK" in q_ex["TURSO_URL"] and "eyJ" not in json.dumps(q_ex)

    # Skills her iki klasörde de (.agents/skills ve skills) mevcut ve senkron olmalı
    for sk in ("nexus-studio-master", "nexus-live-rules", "nexus-video-production", "canvas-story-animation"):
        a = (root / "skills" / sk / "SKILL.md").read_text(encoding="utf-8")
        b = (root / ".agents" / "skills" / sk / "SKILL.md").read_text(encoding="utf-8")
        assert a == b and len(a) > 200, f"Skill senkron değil veya eksik: {sk}"

    # Eski çelişen Adobe/Premiere/Firefly/1920x1080 artıkları temizlenmiş olmalı
    for agent_doc in (
        root / "brain" / "agents" / "01_basyonetmen" / "SKILL.md",
        root / "brain" / "agents" / "01_basyonetmen" / "skills.md",
        root / "brain" / "agents" / "07_gorsel_motion_uretim" / "SKILL.md",
        root / "brain" / "agents" / "07_gorsel_motion_uretim" / "skills.md",
    ):
        txt = agent_doc.read_text(encoding="utf-8")
        for stale in ("Adobe Premiere", "After Effects", "Adobe Firefly", "1920x1080"):
            assert stale not in txt, f"Eski çelişki kalıntısı ({stale}) in {agent_doc}"
