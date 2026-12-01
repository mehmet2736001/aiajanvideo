import os

import pytest

from core.auto_cleanup import (
    PROTECTED_AUDIT_SLUGS,
    clean_superseded_audit_outputs,
    clean_temp_artifacts,
    find_superseded_audit_targets,
)


def test_only_temp_artifacts_removed(tmp_path):
    public = tmp_path / "public"
    (public / "sfx").mkdir(parents=True)
    (public / "sfx" / "pop.wav").write_bytes(b"x" * 10)
    proj = public / "proje"
    (proj / "temp_voice").mkdir(parents=True)
    (proj / "temp_voice" / "line_0.mp3").write_bytes(b"y" * 100)
    (proj / "ses.mp3").write_bytes(b"z")
    (proj / "a.tmp").write_bytes(b"t" * 5)

    cleaned = clean_temp_artifacts(str(proj))

    assert cleaned == 105
    assert not (proj / "temp_voice").exists()
    assert (proj / "ses.mp3").exists()
    assert (public / "sfx" / "pop.wav").exists()  # SFX'e dokunulmaz


def test_wav_files_are_never_deleted(tmp_path):
    (tmp_path / "keep.wav").write_bytes(b"1")
    clean_temp_artifacts(str(tmp_path))
    assert (tmp_path / "keep.wav").exists()


@pytest.mark.parametrize("bad", ["", None, os.sep])
def test_dangerous_targets_rejected(bad):
    with pytest.raises(ValueError):
        clean_temp_artifacts(bad)


def test_k62_protected_slugs_and_superseded_cleanup(tmp_path):
    from pathlib import Path

    # 1) Korumalı #0069, final suite (v12/v4) ve katalog klasörlerine ASLA dokunulmaz
    for prot in PROTECTED_AUDIT_SLUGS:
        (tmp_path / "out" / prot).mkdir(parents=True, exist_ok=True)
        (tmp_path / "out" / prot / f"{prot}.mp4").write_bytes(b"KEEP" * 10)
        (tmp_path / "public" / prot).mkdir(parents=True, exist_ok=True)
        (tmp_path / "public" / prot / "ses.wav").write_bytes(b"WAV" * 10)

    (tmp_path / "katalog" / "temp_voice").mkdir(parents=True, exist_ok=True)
    (tmp_path / "katalog" / "temp_voice" / "k.wav").write_bytes(b"KATALOG")
    assert clean_temp_artifacts(str(tmp_path)) == 0
    assert (tmp_path / "katalog" / "temp_voice" / "k.wav").exists()

    # 2) Superseded v11 + eski test dosyası dry_run=True iken korunur, False iken temizlenir
    sup_out = tmp_path / "out" / "kutlu-dogum-571-1dk-v11"
    sup_out.mkdir(parents=True, exist_ok=True)
    (sup_out / "kutlu-dogum-571-1dk-v11.mp4").write_bytes(b"OLD" * 20)
    legacy_png = tmp_path / "out" / "test_hook_frame.png"
    legacy_png.write_bytes(b"PNG" * 15)

    dry = clean_superseded_audit_outputs(str(tmp_path), dry_run=True)
    assert dry["removedCount"] == 2
    assert sup_out.exists() and legacy_png.exists()

    done = clean_superseded_audit_outputs(str(tmp_path), dry_run=False)
    assert done["removedCount"] == 2
    assert done["reclaimedBytes"] == 105
    assert not sup_out.exists() and not legacy_png.exists()
    for prot in PROTECTED_AUDIT_SLUGS:
        assert (tmp_path / "out" / prot / f"{prot}.mp4").exists()
        assert (tmp_path / "public" / prot / "ses.wav").exists()

    # 3) Canlı E:\aiajanvideo diskinde kök out/ yok, public/ tertemiz ve korumalı #0069 cache/projeler altında olmalı
    live_root = Path(r"E:\aiajanvideo")
    live_inv = clean_superseded_audit_outputs(str(live_root), dry_run=True)
    assert live_inv["removedCount"] == 0
    assert not (live_root / "out").exists()
    assert sorted(p.name for p in (live_root / "public").iterdir()) == ["assets", "fonts", "sfx"]
    assert (live_root / "cache" / "projeler" / "kutlu-dogum-571-1dk" / "ses.wav").is_file()


def test_k81_cleanup_hardening_protects_roots_case_and_protected_slugs(tmp_path):
    """K-81: Boşluk/null/kök hedefler reddedilir; korumalı slug içindeki geçici dosya bile korunur."""
    for bad in ("   ", "dir\x00evil", os.path.expanduser("~"), os.path.abspath(os.sep)):
        with pytest.raises(ValueError):
            clean_temp_artifacts(bad)
        with pytest.raises(ValueError):
            find_superseded_audit_targets(bad)

    if os.name == "nt":
        for drv in ("C:\\", "D:\\", "E:\\"):
            with pytest.raises(ValueError):
                clean_temp_artifacts(drv)

    prot_tmp = tmp_path / "public" / "kutlu-dogum-571-1dk" / "temp_voice"
    prot_tmp.mkdir(parents=True)
    prot_file = prot_tmp / "keep.tmp"
    prot_file.write_bytes(b"KEEP" * 5)

    assert clean_temp_artifacts(str(tmp_path / "public" / "kutlu-dogum-571-1dk")) == 0
    assert prot_file.exists()

    norm_dir = tmp_path / "public" / "normal-proje"
    (norm_dir / "TEMP_VOICE").mkdir(parents=True)
    (norm_dir / "TEMP_VOICE" / "c.mp3").write_bytes(b"C" * 12)
    (norm_dir / "junk.TMP").write_bytes(b"T" * 8)

    # Korumalı slug büyük harfle yazılmışsa bile superseded listesine girmez
    upper_prot = tmp_path / "out" / "KUTLU-DOGUM-571-1DK-V12"
    upper_prot.mkdir(parents=True)
    (upper_prot / "flag.mp4").write_bytes(b"M" * 4)

    reclaimed = clean_temp_artifacts(str(tmp_path))
    assert reclaimed == 20
    assert prot_file.exists()
    assert not (norm_dir / "TEMP_VOICE").exists()
    assert not (norm_dir / "junk.TMP").exists()

    inv = clean_superseded_audit_outputs(str(tmp_path), dry_run=True)
    assert all("kutlu-dogum-571-1dk-v12" not in p.lower() for p in inv["removedPaths"])
