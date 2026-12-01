"""Ortak yardımcılar: slug doğrulama, güvenli yol birleştirme, atomik JSON yazımı."""
import json
import os
import re
import tempfile
import time
from typing import Any

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
CACHE_PROJECTS_DIR = os.path.join(CACHE_DIR, "projeler")
CACHE_UPLOADS_DIR = os.path.join(CACHE_DIR, "uploads")
CACHE_TEST_DIR = os.path.join(CACHE_DIR, "test_ciktilari")
CACHE_TOOLING_DIR = os.path.join(CACHE_DIR, "tooling")
CACHE_STAGE_DIR = os.path.join(CACHE_DIR, "_render_stage")

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}\Z")
_WIN_RESERVED_NAMES = frozenset({
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
})


class InvalidSlugError(ValueError):
    """project_slug güvenli biçimde değil."""


def validate_slug(slug: str) -> str:
    """Yalnızca küçük harf, rakam, '-' ve '_' içeren, 64 karakteri aşmayan slug kabul edilir.

    Boş değer, '.', '..', '/', '\\', satır sonu ve Windows ayrılmış aygıt adları reddedilir.
    """
    if not isinstance(slug, str) or not SLUG_RE.match(slug) or slug in _WIN_RESERVED_NAMES:
        raise InvalidSlugError(
            "project_slug yalnızca küçük harf, rakam, '-' ve '_' içerebilir "
            "(en fazla 64 karakter, harf/rakamla başlamalı ve ayrılmış ad olmamalı)."
        )
    return slug


def safe_join(base: str, *parts: str) -> str:
    """base altında kalmayı garanti eden yol birleştirme (sürücü kökü & büyük/küçük harf güvenli)."""
    try:
        base_str = os.fspath(base)
    except TypeError as exc:
        raise InvalidSlugError("Geçerli taban klasör zorunludur.") from exc
    if not isinstance(base_str, str) or not base_str.strip() or "\x00" in base_str:
        raise InvalidSlugError("Taban klasör boş olamaz ve null bayt içeremez.")

    clean_parts = []
    for p in parts:
        try:
            p_str = os.fspath(p)
        except TypeError as exc:
            raise InvalidSlugError("Yol parçası geçersiz.") from exc
        if not isinstance(p_str, str) or "\x00" in p_str:
            raise InvalidSlugError("Yol içinde geçersiz null bayt karakteri bulunamaz.")
        if os.path.isabs(p_str) or os.path.splitdrive(p_str)[0] or p_str.startswith(("/", "\\")):
            raise InvalidSlugError("Yol parçası mutlak veya kök dizin belirteci içeremez.")
        clean_parts.append(p_str)

    base_abs = os.path.abspath(base_str)
    target = os.path.abspath(os.path.join(base_abs, *clean_parts))
    try:
        inside = (
            os.path.commonpath([os.path.normcase(base_abs), os.path.normcase(target)])
            == os.path.normcase(base_abs)
        )
    except ValueError:
        inside = False
    if not inside:
        raise InvalidSlugError("Yol, izin verilen klasörün dışına çıkıyor.")
    return target


def atomic_write_json(path: str, data: Any) -> None:
    """Yarım yazılmış dosya bırakmamak için geçici dosya + fsync + os.replace kullanır."""
    path_str = os.fspath(path)
    if not isinstance(path_str, str) or not path_str.strip() or "\x00" in path_str:
        raise ValueError("JSON çıktı yolu geçersiz.")
    directory = os.path.dirname(os.path.abspath(path_str))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        last_perm_err: PermissionError | None = None
        for attempt in range(3):
            try:
                os.replace(tmp, path_str)
                last_perm_err = None
                break
            except PermissionError as err:
                last_perm_err = err
                if attempt < 2:
                    time.sleep(0.02)
        if last_perm_err is not None:
            with open(path_str, "w", encoding="utf-8") as direct_f:
                json.dump(data, direct_f, ensure_ascii=False, indent=2)
                direct_f.flush()
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
    except Exception:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise


def read_json(path: str, default: Any) -> Any:
    try:
        path_str = os.fspath(path)
        if not path_str:
            return default
        with open(path_str, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError, TypeError):
        return default


def fold_tr_lower(text: str) -> str:
    """Türkçe İ/I (NFC ve NFD U+0307 dâhil) harflerini birleşik nokta artığı bırakmadan küçük harfe indirger."""
    raw = text if isinstance(text, str) else ("" if text is None else str(text))
    return (
        raw
        .replace("I\u0307", "i")
        .replace("i\u0307", "i")
        .replace("İ", "i")
        .replace("I", "ı")
        .lower()
        .replace("\u0307", "")
    )
