import pytest

from core.orchestrator import GENERIC_COMPOSITION, GENERIC_ENTRY, resolve_render_target
from core.utils import InvalidSlugError


def test_existing_custom_projects_use_their_own_entry():
    t = resolve_render_target("hud-112")
    assert t["entry"] == "src/hud-112/index.ts" and t["composition"] == "Hud112" and not t["generic"]
    t = resolve_render_target("olum-son-mu")
    assert t["composition"] == "OlumSonMu"


def test_new_slug_uses_generic_template_never_another_project():
    t = resolve_render_target("yepyeni-konu")
    assert t["generic"] and t["entry"] == GENERIC_ENTRY and t["composition"] == GENERIC_COMPOSITION


@pytest.mark.parametrize("bad", ["", "..", "../src", "a/b"])
def test_bad_slug_rejected(bad):
    with pytest.raises(InvalidSlugError):
        resolve_render_target(bad)


def test_k71_remotion_command_windows_path_escaping_and_guards():
    from core.orchestrator import ProductionError, build_remotion_render_command

    cmd = build_remotion_render_command(
        r"C:\Program Files\nodejs\npx.cmd",
        r"src\index.ts",
        "TefekkurVideo",
        r"E:\aiajanvideo\out\kutlu-dogum\kutlu-dogum.mp4",
        r"E:\aiajanvideo\out\kutlu-dogum\props.json",
    )
    assert cmd == [
        "C:/Program Files/nodejs/npx.cmd",
        "remotion",
        "render",
        "src/index.ts",
        "TefekkurVideo",
        "E:/aiajanvideo/out/kutlu-dogum/kutlu-dogum.mp4",
        "--concurrency=2",
        "--timeout=60000",
        "--props=E:/aiajanvideo/out/kutlu-dogum/props.json",
    ]

    for bad_arg in ("", "   ", "bad\x00path", "bad\npath"):
        with pytest.raises(ProductionError):
            build_remotion_render_command("npx", bad_arg, "TefekkurVideo", "out.mp4")

    with pytest.raises(ProductionError):
        build_remotion_render_command("npx", "src/index.ts", "Bad Comp;rm", "out.mp4")

    staged_cmd = build_remotion_render_command(
        "npx",
        "src/index.ts",
        "TefekkurVideo",
        "E:/aiajanvideo/cache/projeler/demo/demo.mp4",
        "E:/aiajanvideo/cache/projeler/demo/props.json",
        public_dir=r"E:\aiajanvideo\cache\_render_stage\demo_1",
    )
    assert "--public-dir=E:/aiajanvideo/cache/_render_stage/demo_1" in staged_cmd


def test_remotion_public_stage_preserves_target_files(tmp_path, monkeypatch):
    from core import orchestrator as orch

    fake_pub = tmp_path / "public"
    (fake_pub / "fonts").mkdir(parents=True)
    (fake_pub / "fonts" / "Zakirun-Regular.ttf").write_bytes(b"FONT")
    fake_proj = tmp_path / "cache" / "projeler" / "deneme"
    fake_proj.mkdir(parents=True)
    (fake_proj / "ses.wav").write_bytes(b"WAV")
    stage_base = tmp_path / "cache" / "_render_stage"

    monkeypatch.setattr(orch, "PUBLIC_DIR", str(fake_pub))
    monkeypatch.setattr(orch, "RENDER_STAGE_DIR", str(stage_base))

    info = orch._prepare_remotion_public_stage(str(fake_proj), "deneme")
    assert info is not None
    stage_dir = tmp_path / "cache" / "_render_stage" / info["dir"].split(chr(92))[-1].split("/")[-1]
    assert (stage_dir / "fonts" / "Zakirun-Regular.ttf").is_file()
    assert (stage_dir / "deneme" / "ses.wav").is_file()

    orch._cleanup_remotion_public_stage(info)
    assert not stage_dir.exists()
    assert (fake_pub / "fonts" / "Zakirun-Regular.ttf").read_bytes() == b"FONT"
    assert (fake_proj / "ses.wav").read_bytes() == b"WAV"


def test_k71_props_json_contract_and_live_1080x1920_root(tmp_path):
    import json
    from pathlib import Path
    from core.orchestrator import ProductionError, validate_render_props_file

    missing = tmp_path / "missing.json"
    with pytest.raises(ProductionError):
        validate_render_props_file(str(missing), require_generic_contract=True)

    broken = tmp_path / "broken.json"
    broken.write_text("{not-json", encoding="utf-8")
    with pytest.raises(ProductionError):
        validate_render_props_file(str(broken), require_generic_contract=True)

    bad_dur = tmp_path / "bad_dur.json"
    bad_dur.write_text(json.dumps({"slug": "deneme-1", "audioDurationSec": 0}), encoding="utf-8")
    with pytest.raises(ProductionError):
        validate_render_props_file(str(bad_dur), require_generic_contract=False)

    bad_scene = tmp_path / "bad_scene.json"
    bad_scene.write_text(
        json.dumps(
            {
                "slug": "deneme-1",
                "audioDurationSec": 10.0,
                "audioFile": "deneme-1/ses.wav",
                "sceneSpecs": [{"startSec": 4.0, "endSec": 4.0}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ProductionError):
        validate_render_props_file(str(bad_scene), require_generic_contract=True)

    root = Path(__file__).resolve().parent.parent
    live_props = root / "cache" / "projeler" / "kutlu-dogum-571-1dk-v12" / "props.json"
    parsed = validate_render_props_file(str(live_props), require_generic_contract=True)
    assert parsed["slug"] == "kutlu-dogum-571-1dk-v12"
    assert len(parsed["sceneSpecs"]) >= 13

    root_tsx = (root / "src" / "Root.tsx").read_text(encoding="utf-8")
    assert 'id="TefekkurVideo"' in root_tsx
    assert "width={1080}" in root_tsx and "height={1920}" in root_tsx


def test_k71_offline_font_fallback_and_subset_guards():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    fonts_src = (root / "src" / "fonts.ts").read_text(encoding="utf-8")
    nb_src = (root / "src" / "NotebookVideo.tsx").read_text(encoding="utf-8")
    mod_src = (root / "src" / "components" / "effects" / "ModernIslamicScientificScene.tsx").read_text(encoding="utf-8")

    assert "navigator.onLine === false" in fonts_src
    assert "typeof FontFace === 'undefined'" in fonts_src
    assert "OFFLINE_SERIF_FALLBACK" in fonts_src and "OFFLINE_SANS_FALLBACK" in fonts_src
    assert "waitUntilDone?.().catch" in fonts_src

    assert "loadGoogleFontSafe(" in nb_src
    assert "loadFont()" not in nb_src
    assert 'subsets: ["latin", "latin-ext"]' in nb_src
    assert 'subsets: ["arabic", "latin"]' in nb_src

    assert "loadGoogleFontSafe(" in mod_src
    assert 'subsets: ["latin", "latin-ext"]' in mod_src
    assert 'subsets: ["arabic", "latin"]' in mod_src


def test_k71_render_timeout_watchdog_and_error_log_persistence(tmp_path, monkeypatch):
    import json
    import threading
    import core.orchestrator as orch

    props_p = tmp_path / "props.json"
    props_p.write_text(
        json.dumps(
            {
                "slug": "k71-smoke",
                "audioDurationSec": 8.0,
                "audioFile": "k71-smoke/ses.wav",
                "sceneSpecs": [{"startSec": 0.0, "endSec": 8.0}],
            }
        ),
        encoding="utf-8",
    )
    out_mp4 = tmp_path / "k71-smoke.mp4"

    _orig_isdir = orch.os.path.isdir
    monkeypatch.setattr(orch.shutil, "which", lambda *_a, **_kw: "npx")
    monkeypatch.setattr(orch.os.path, "isdir", lambda p: True if str(p).endswith("node_modules") else _orig_isdir(p))

    class _FailStdout:
        def __init__(self, lines):
            self._lines = iter(lines)

        def readline(self):
            return next(self._lines, "")

        def close(self):
            return None

    class _FailProc:
        pid = 999991

        def __init__(self, *_a, **_kw):
            self.stdout = _FailStdout(["Error: GPU crash\n", "Bundle failed at scene 1\n"])
            self._killed = False

        def poll(self):
            return 2

        def wait(self):
            return 2

        def kill(self):
            self._killed = True

    monkeypatch.setattr(orch.subprocess, "Popen", _FailProc)
    with pytest.raises(orch.ProductionError) as fail_exc:
        orch._render("src/index.ts", "TefekkurVideo", str(out_mp4), str(props_p))
    assert "render_error.log" in str(fail_exc.value)
    err_log = tmp_path / "render_error.log"
    assert err_log.is_file()
    err_txt = err_log.read_text(encoding="utf-8")
    assert "status=FAILED" in err_txt and "GPU crash" in err_txt

    # Silent deadlock -> watchdog terminates process cleanly via RENDER_TIMEOUT_SEC
    killed_ev = threading.Event()

    class _HangStdout:
        def readline(self):
            killed_ev.wait(timeout=2.0)
            return ""

        def close(self):
            return None

    class _HangProc:
        pid = 999992

        def __init__(self, *_a, **_kw):
            self.stdout = _HangStdout()

        def poll(self):
            return None if not killed_ev.is_set() else -9

        def wait(self):
            killed_ev.wait(timeout=2.0)
            return -9

        def kill(self):
            killed_ev.set()

    monkeypatch.setattr(orch, "RENDER_TIMEOUT_SEC", 0.12)
    monkeypatch.setattr(orch, "_terminate_render_process", lambda p: killed_ev.set())
    monkeypatch.setattr(orch.subprocess, "Popen", _HangProc)
    with pytest.raises(orch.ProductionError) as to_exc:
        orch._render("src/index.ts", "TefekkurVideo", str(out_mp4), str(props_p))
    assert killed_ev.is_set()
    assert "render_error.log" in str(to_exc.value)
    assert "status=TIMEOUT" in err_log.read_text(encoding="utf-8")

    # Successful retry cleans up stale render_error.log
    class _OkProc:
        pid = 999993

        def __init__(self, *_a, **_kw):
            self.stdout = _FailStdout(["Rendered 240 / 240\n"])

        def poll(self):
            return 0

        def wait(self):
            out_mp4.write_bytes(b"mp4")
            return 0

        def kill(self):
            return None

    monkeypatch.setattr(orch.subprocess, "Popen", _OkProc)
    orch._render("src/index.ts", "TefekkurVideo", str(out_mp4), str(props_p))
    assert not err_log.exists()
