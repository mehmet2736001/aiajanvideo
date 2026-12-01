import json
import os

import pytest

from core.utils import (
    InvalidSlugError,
    atomic_write_json,
    fold_tr_lower,
    read_json,
    safe_join,
    validate_slug,
)


@pytest.mark.parametrize("slug", ["hud-112", "olum_son_mu", "a", "tefekkur-video-2"])
def test_valid_slugs(slug):
    assert validate_slug(slug) == slug


@pytest.mark.parametrize("slug", ["", ".", "..", "../x", "a/b", "a\\b", "-x", "A", "a b", "x" * 65, None, 5])
def test_invalid_slugs(slug):
    with pytest.raises(InvalidSlugError):
        validate_slug(slug)


def test_safe_join_blocks_escape(tmp_path):
    assert safe_join(str(tmp_path), "ok").startswith(str(tmp_path))
    with pytest.raises(InvalidSlugError):
        safe_join(str(tmp_path), "..", "evil")


def test_atomic_write_and_read(tmp_path):
    p = tmp_path / "d" / "x.json"
    atomic_write_json(str(p), {"a": "ğüş"})
    assert json.loads(p.read_text(encoding="utf-8")) == {"a": "ğüş"}
    assert not [f for f in os.listdir(p.parent) if f.endswith(".tmp")]
    assert read_json(str(tmp_path / "yok.json"), []) == []


def test_k81_utils_hardening_slug_safe_join_and_atomic_json(tmp_path, monkeypatch):
    """K-81: \\Z slug satır sonu & Windows aygıt adları, safe_join mutlak parça kilidi ve retry'lı atomik JSON."""
    for bad_slug in ("abc\n", "hud-112\n", "con", "nul", "aux", "prn", "com1", "lpt9"):
        with pytest.raises(InvalidSlugError):
            validate_slug(bad_slug)

    for bad_base in ("", "   ", "base\x00dir"):
        with pytest.raises(InvalidSlugError):
            safe_join(bad_base, "ok")

    for bad_part in ("/etc/passwd", "\\root\\evil", "file\x00.json"):
        with pytest.raises(InvalidSlugError):
            safe_join(str(tmp_path), bad_part)

    if os.name == "nt":
        assert safe_join("E:\\", "proje") == os.path.abspath("E:\\proje")
        for win_abs in ("C:\\Windows\\win.ini", "E:relative_drive"):
            with pytest.raises(InvalidSlugError):
                safe_join(str(tmp_path), win_abs)

    # Geçici PermissionError sonrası retry başarılı olur ve .tmp artığı kalmaz
    target = tmp_path / "retry" / "data.json"
    real_replace = os.replace
    attempts = {"n": 0}

    def flaky_replace(src, dst):
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise PermissionError("simulated AV lock")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", flaky_replace)
    atomic_write_json(str(target), {"durum": "Nûr", "kod": 81})
    assert attempts["n"] == 2
    assert read_json(str(target), {}) == {"durum": "Nûr", "kod": 81}
    assert read_json(None, {"fallback": True}) == {"fallback": True}
    assert not [f for f in os.listdir(target.parent) if f.endswith(".tmp")]
    assert "\u0307" not in fold_tr_lower("İSLÂM İ\u0307LMİ")
    assert fold_tr_lower("IŞIK İLE İLİM") == "ışık ile ilim"
