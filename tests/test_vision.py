import pytest

np = pytest.importorskip("numpy")

from core.vision_critic import evaluate_tiles


def tile(mean, noise=0, seed=0):
    rng = np.random.default_rng(seed)
    base = np.full((40, 24), mean, dtype=np.float32)
    if noise:
        base += rng.normal(0, noise, base.shape)
    return np.clip(base, 0, 255).astype(np.uint8)


def test_healthy_video_scores_high():
    tiles = [tile(60 + i, noise=25, seed=i) for i in range(48)]
    r = evaluate_tiles(tiles)
    assert r["score"] >= 90


def test_black_frames_and_cut_video_are_penalised():
    tiles = [tile(60, 25, i) for i in range(30)] + [tile(0) for _ in range(18)]
    r = evaluate_tiles(tiles)
    assert r["score"] < 80
    assert any("boş" in n or "siyah" in n for n in r["notes"])


def test_first_black_frame_is_allowed_fade_in():
    tiles = [tile(0)] + [tile(60 + i, 25, i) for i in range(47)]
    assert evaluate_tiles(tiles)["score"] >= 90


def test_frozen_video_penalised():
    tiles = [tile(80, 25, 1) for _ in range(48)]
    assert evaluate_tiles(tiles)["score"] < 95


def test_no_tiles():
    assert evaluate_tiles([])["score"] == 0


def test_underlit_and_flat_arc_penalised():
    dark_flat = [tile(8, 12, i) for i in range(48)]
    r = evaluate_tiles(dark_flat)
    assert r["score"] < 90
    assert r["metrics"]["underlit_frames"] >= 40
    assert r["metrics"]["brightness_arc"] < 3.5


def test_k79_hanefi_character_lock_storyboard_and_vision_panos(tmp_path, monkeypatch):
    import json
    from pathlib import Path
    from fastapi.testclient import TestClient
    from core import director_brain as db
    from core.cinema_storyboard import audit_props_timeline_and_storyboard
    from core.vision_critic import evaluate_pano_image
    from web import server

    root = Path(__file__).resolve().parent.parent

    # 1. Aktif TefekkurVideo şablonunda ClayHumanoid kesinlikle yok
    tv_src = (root / "src" / "templates" / "TefekkurVideo.tsx").read_text(encoding="utf-8")
    assert "ClayHumanoid" not in tv_src

    # 2. Ayarlar ve API karakter uçları Hanefî figürsüzlük kilidiyle False/403 zorlamalı
    s_file = tmp_path / "user_settings.json"
    s_file.write_text(
        json.dumps({"use_character": True, "character_image_url": "/public/uploads/characters/bad.png"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(db, "SETTINGS_FILE", str(s_file))
    loaded = db.load_settings()
    assert loaded["use_character"] is False and loaded["character_image_url"] is None

    client = TestClient(server.app)
    r_up = client.post("/api/character/upload", files={"file": ("fig.png", b"\x89PNG\r\n", "image/png")})
    assert r_up.status_code == 403 and "Hanefî" in r_up.json()["message"]
    r_tog = client.post("/api/character/toggle", json={"use_character": True})
    assert r_tog.status_code == 200 and r_tog.json()["use_character"] is False and r_tog.json()["hanefi_locked"] is True

    # 3. Storyboard denetleyicisi characterImageUrl, hanefiCompliant=False ve sahne örtüşmesini yakalamalı
    bad_audit = audit_props_timeline_and_storyboard({
        "useCharacter": False,
        "characterImageUrl": "/public/uploads/characters/evil.png",
        "audioDurationSec": 12.0,
        "katalogSummary": {"hanefiCompliant": False, "nonMelodicLocked": False},
        "sceneSpecs": [
            {"startSec": 0.0, "endSec": 10.0, "actId": "A1", "shotScale": "WIDE", "storyboard": {}},
            {"startSec": 2.0, "endSec": 8.0, "actId": "A2", "shotScale": "MEDIUM", "storyboard": {}},
        ],
    })
    assert bad_audit["ok"] is False
    v_str = " | ".join(bad_audit["violations"])
    assert "characterImageUrl_must_be_none" in v_str
    assert "katalogSummary_hanefiCompliant_false" in v_str
    assert "overlapping_start" in v_str

    # 4. Canlı 4 MP4 suiti storyboard + 48 kare pano sinema & altyazı kontrast denetimi
    for slug in (
        "kutlu-dogum-571-1dk-v12",
        "kudus-isra-kursi-audit-v4",
        "asr-mulk-ihlas-audit-v3",
        "yusuf-mizan-dua-audit-v2",
    ):
        props = json.loads((root / "cache" / "projeler" / slug / "props.json").read_text(encoding="utf-8"))
        assert audit_props_timeline_and_storyboard(props)["ok"] is True
        pano = evaluate_pano_image(str(root / "cache" / "projeler" / slug / "pano.jpg"))
        assert pano["status"] == "success"
        assert pano["score"] >= 95
        assert pano["metrics"]["cinematic_grade"] == "SİNEMA USTASI"
        assert pano["metrics"]["blank_frames"] == 0
        assert pano["metrics"]["subtitle_band_std"] >= 14.0
