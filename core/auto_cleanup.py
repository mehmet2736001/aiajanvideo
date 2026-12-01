import os
import re
import shutil
import stat
from typing import Any, Dict, FrozenSet, List

# Yalnızca üretimin kendi oluşturduğu geçici dosyalar silinir.
TEMP_DIR_NAMES = ("temp_voice", "temp_audio")
_INFRA_SKIP_DIRS: FrozenSet[str] = frozenset({
    "node_modules",
    "katalog",
    ".git",
    ".venv",
    "venv",
    "__pycache__",
})

# Kilitli #0069 ana ses projesi ve K-40/K-46/K-50 ile mühürlenmiş 4 final suite ASLA silinmez.
PROTECTED_AUDIT_SLUGS: FrozenSet[str] = frozenset({
    "kutlu-dogum-571-1dk",
    "kutlu-dogum-571-1dk-v12",
    "kudus-isra-kursi-audit-v4",
    "asr-mulk-ihlas-audit-v3",
    "yusuf-mizan-dua-audit-v2",
})

_AUDIT_SERIES_RE = re.compile(
    r"^(kutlu-dogum-571-1dk-v\d+|kudus-isra-kursi-audit-v\d+|"
    r"asr-mulk-ihlas-audit-v\d+|yusuf-mizan-dua-audit-v\d+)\Z"
)

LEGACY_TEST_ROOT_FILES: FrozenSet[str] = frozenset({
    "canvas_test_frame.mp4",
    "test_render.mp4",
    "test_hadith_frame.png",
    "test_hook_frame.png",
    "test_hook_frame_v2.png",
    "test_hourglass_frame.png",
    "test_hourglass_frame_fixed.png",
    "test_night_frame.png",
    "test_night_frame_v2.png",
    "test_no_character.png",
    "test_scene_02.png",
    "test_scene_05.png",
    "test_scene_07.png",
    "test_scene_07_v2.png",
    "test_scene_11.png",
    "test_seal_frame.png",
})


def _validate_cleanup_base(target_dir: str) -> str:
    """Temizlik hedeflerini boşluk, null bayt, sürücü/dosya kökü ve ev dizinine karşı doğrular."""
    if not isinstance(target_dir, (str, os.PathLike)):
        raise ValueError("Temizlik için geçerli hedef klasör zorunludur.")
    target_str = os.fspath(target_dir)
    if not target_str or not target_str.strip() or "\x00" in target_str:
        raise ValueError("Temizlik için hedef klasör zorunludur.")
    base = os.path.abspath(target_str)
    home = os.path.abspath(os.path.expanduser("~"))
    is_root = os.path.dirname(base) == base
    is_home = os.path.normcase(base) == os.path.normcase(home)
    if is_root or is_home:
        raise ValueError(f"Güvensiz temizlik hedefi: {base}")
    return base


def _is_link_or_junction(path: str) -> bool:
    """Sembolik bağ veya Windows NTFS kavşak (junction) olup olmadığını kontrol eder."""
    if os.path.islink(path):
        return True
    if os.name == "nt":
        try:
            attrs = getattr(os.lstat(path), "st_file_attributes", 0)
            return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
        except OSError:
            return False
    return False


def _remove_tree_reclaimed_bytes(path: str) -> int:
    """Sembolik bağ veya junction olmayan geçici klasörü kaldırır ve gerçekte silinen baytı döndürür."""
    if _is_link_or_junction(path):
        return 0
    before = _dir_size(path)
    try:
        shutil.rmtree(path, ignore_errors=False)
        return before
    except OSError:
        after = _dir_size(path) if os.path.exists(path) else 0
        return max(0, before - after)


def clean_temp_artifacts(
    target_dir: str,
    *,
    protected_slugs: FrozenSet[str] = PROTECTED_AUDIT_SLUGS,
) -> int:
    """
    16. Ajan (Mühendis Demir):
    Üretim sonrası `target_dir` içindeki geçici klasörleri (temp_voice, temp_audio) ve *.tmp
    dosyalarını siler. Korumalı #0069 / 4 final suite klasörlerine, node_modules ve katalog
    içeriğine (ör. SFX .wav dosyaları) ASLA dokunmaz.

    Silinen gerçek bayt sayısını döndürür.
    """
    base = _validate_cleanup_base(target_dir)
    if not os.path.isdir(base) or _is_link_or_junction(base):
        return 0

    protected_lower = {s.lower() for s in protected_slugs}
    if os.path.basename(base).lower() in protected_lower or os.path.basename(base).lower() == "katalog":
        return 0

    skip_lower = _INFRA_SKIP_DIRS | protected_lower
    cleaned = 0
    for root, dirs, files in os.walk(base, topdown=True):
        dirs[:] = [
            d for d in dirs
            if d.lower() not in skip_lower and not _is_link_or_junction(os.path.join(root, d))
        ]
        for d in list(dirs):
            if d.lower() in TEMP_DIR_NAMES:
                full = os.path.join(root, d)
                cleaned += _remove_tree_reclaimed_bytes(full)
                dirs.remove(d)
        for fn in files:
            if fn.lower().endswith(".tmp"):
                full = os.path.join(root, fn)
                if os.path.islink(full):
                    continue
                try:
                    sz = os.path.getsize(full)
                    os.remove(full)
                    cleaned += sz
                except OSError:
                    pass
    return cleaned


def find_superseded_audit_targets(
    workspace_dir: str,
    *,
    protected_slugs: FrozenSet[str] = PROTECTED_AUDIT_SLUGS,
) -> Dict[str, Any]:
    """Kilitli #0069 ve 4 final suite'e dokunmadan superseded denetim klasör/karelerini bulur."""
    base = _validate_cleanup_base(workspace_dir)
    targets: List[Dict[str, Any]] = []
    if not os.path.isdir(base):
        return {"targets": targets, "totalBytes": 0, "protectedIntact": True}

    protected_lower = {s.lower() for s in protected_slugs}
    legacy_lower = {f.lower() for f in LEGACY_TEST_ROOT_FILES}

    out_dir = os.path.join(base, "out")
    if os.path.isdir(out_dir):
        for name in sorted(os.listdir(out_dir)):
            full = os.path.join(out_dir, name)
            if os.path.isfile(full) and not os.path.islink(full) and name.lower() in legacy_lower:
                targets.append({"path": full, "kind": "legacy_test_file", "bytes": os.path.getsize(full)})

    for parent_name in ("out", "public", os.path.join("cache", "projeler")):
        pdir = os.path.join(base, parent_name)
        if not os.path.isdir(pdir):
            continue
        for name in sorted(os.listdir(pdir)):
            low = name.lower()
            if low in protected_lower:
                continue
            full = os.path.join(pdir, name)
            if os.path.isdir(full) and not _is_link_or_junction(full) and _AUDIT_SERIES_RE.match(low):
                kind = "superseded_cache_dir" if "cache" in parent_name else f"superseded_{parent_name}_dir"
                targets.append({"path": full, "kind": kind, "bytes": _dir_size(full)})

    return {
        "targets": targets,
        "totalBytes": sum(int(t["bytes"]) for t in targets),
        "protectedIntact": True,
    }


def clean_superseded_audit_outputs(
    workspace_dir: str,
    *,
    dry_run: bool = False,
    protected_slugs: FrozenSet[str] = PROTECTED_AUDIT_SLUGS,
) -> Dict[str, Any]:
    """K-62: Korumalı #0069 ve 4 ana suite'i koruyarak eski denetim çıktılarını temizler."""
    inv = find_superseded_audit_targets(workspace_dir, protected_slugs=protected_slugs)
    reclaimed = 0
    removed: List[str] = []
    for item in inv["targets"]:
        p = item["path"]
        sz = int(item["bytes"])
        if dry_run:
            removed.append(p)
            reclaimed += sz
            continue
        try:
            if _is_link_or_junction(p):
                continue
            if os.path.isfile(p):
                os.remove(p)
                reclaimed += sz
                removed.append(p)
            elif os.path.isdir(p):
                actual = _remove_tree_reclaimed_bytes(p)
                if actual > 0 or not os.path.exists(p):
                    reclaimed += actual
                    removed.append(p)
        except OSError:
            pass
    return {
        "dryRun": bool(dry_run),
        "removedCount": len(removed),
        "removedPaths": removed,
        "reclaimedBytes": reclaimed,
        "protectedSlugs": sorted(protected_slugs),
        "protectedIntact": True,
    }


def _dir_size(path: str) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for fn in files:
            full = os.path.join(root, fn)
            if _is_link_or_junction(full):
                continue
            try:
                total += os.path.getsize(full)
            except OSError:
                pass
    return total
