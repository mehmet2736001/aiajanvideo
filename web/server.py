from datetime import datetime
import os
import shutil
import sys
import threading
import time
import uuid
from collections import deque
from typing import Any, Dict, List, Optional

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import uvicorn
from fastapi import FastAPI, Response, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.director_brain import DirectorBrain
from core.orchestrator import StudioOrchestrator
from core.production_tracker import tracker
from core.turso_client import TursoVoiceClient
from core.utils import (
    BASE_DIR,
    CACHE_PROJECTS_DIR,
    CACHE_STAGE_DIR,
    CACHE_UPLOADS_DIR,
    PUBLIC_DIR as CORE_PUBLIC_DIR,
    InvalidSlugError,
    fold_tr_lower,
    read_json,
    validate_slug,
)

AGENTS_DIR = os.path.join(BASE_DIR, "brain", "agents")
BRAIN_DIR = os.path.join(BASE_DIR, "brain")
PROD_DIR = CACHE_PROJECTS_DIR
PUBLIC_DIR = CORE_PUBLIC_DIR
UPLOADS_DIR = CACHE_UPLOADS_DIR
WEB_DIR = os.path.join(BASE_DIR, "web")
os.makedirs(PROD_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

app = FastAPI(title="Nexus AI Video Studio")

# Yalnızca yerel arayüz (localhost / 127.0.0.1, her port) çağrı yapabilir.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/cache/projeler", StaticFiles(directory=PROD_DIR), name="cache_projeler")
app.mount("/cache/uploads", StaticFiles(directory=UPLOADS_DIR), name="cache_uploads")
if os.path.isdir(PUBLIC_DIR):
    app.mount("/public", StaticFiles(directory=PUBLIC_DIR), name="public")

@app.middleware("http")
async def add_no_cache_headers(request, call_next):
    response = await call_next(request)
    if (
        request.url.path.startswith("/cache")
        or request.url.path.startswith("/public")
        or request.url.path.startswith("/api")
    ):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

orchestrator = StudioOrchestrator()
turso_client = TursoVoiceClient()
director_brain = DirectorBrain()
CURRENT_VOICE = "0069"
_produce_lock = threading.Lock()

# Sunucu tarafı hata günlüğü (arayüzdeki "Sistem Denetimi" paneli için)
ERROR_LOG: deque = deque(maxlen=100)


def log_error(source: str, message: str) -> None:
    ERROR_LOG.append({"time": time.strftime("%H:%M:%S"), "source": source, "message": str(message)[:500]})


def _err(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"status": "error", "message": message, "error": message})


CURRENT_STATE: Dict[str, Any] = {"status": "ready", "pre_render_package": None}


def _load_initial_package() -> Optional[dict]:
    """Geçmişteki son başarılı üretimi (varsa `cache/projeler/` içinden) başlangıç paketi olarak yükler."""
    hist = read_json(os.path.join(BRAIN_DIR, "video_history.json"), [])
    for h in reversed(hist if isinstance(hist, list) else []):
        out = h.get("output_path", "")
        if not out.endswith(".mp4"):
            continue
        slug = os.path.basename(out)[:-4]
        proj_dir = os.path.join(PROD_DIR, slug)
        mp4_path = os.path.join(proj_dir, os.path.basename(out))
        if not os.path.exists(mp4_path):
            direct = os.path.join(BASE_DIR, out)
            if os.path.exists(direct) and os.path.commonpath([os.path.abspath(PROD_DIR), os.path.abspath(direct)]) == os.path.abspath(PROD_DIR):
                mp4_path = direct
            else:
                continue
        script_path = os.path.join(proj_dir, "metin.txt")
        script = ""
        if os.path.exists(script_path):
            with open(script_path, "r", encoding="utf-8") as f:
                script = f.read()
        audio_name = "ses.wav" if os.path.exists(os.path.join(proj_dir, "ses.wav")) else "ses.mp3"
        has_audio = os.path.exists(os.path.join(proj_dir, audio_name))
        return {
            "topic": h.get("title", slug),
            "script": script,
            "scenes_count": len([l for l in script.splitlines() if l.strip()]),
            "audio_url": f"/cache/projeler/{slug}/{audio_name}" if has_audio else None,
            "video_url": f"/cache/projeler/{slug}/{os.path.basename(mp4_path)}",
            "pano_url": f"/cache/projeler/{slug}/pano.jpg" if os.path.exists(os.path.join(proj_dir, "pano.jpg")) else None,
            "quality_score": h.get("quality_score"),
        }
    return None


CURRENT_STATE["pre_render_package"] = _load_initial_package() or {
    "topic": "", "script": "", "scenes_count": 0,
    "audio_url": None, "video_url": None, "pano_url": None, "quality_score": None,
}


# ---------------------------------------------------------------- sayfa & durum
@app.get("/", response_class=HTMLResponse)
def get_index():
    with open(os.path.join(WEB_DIR, "index.html"), "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "node": bool(shutil.which("node")),
        "node_modules": os.path.isdir(os.path.join(BASE_DIR, "node_modules")),
        "gemini_keys": len(director_brain.keys),
    }



AVAILABLE_SKILLS = [
    {
        "id": "canvas_story",
        "name": "2D Canvas Animasyon",
        "icon": "palette",
        "badge": "2D Canvas",
        "description": "Tek zaman değişkeni (t=0..DUR), Hermite smoothstep, kutsal geometri, daktilo efektli ayet/hadis çerçeveleri ve en az 12-15 sahnelik zengin 2D Canvas kurgusu.",
        "starter_prompt": "2D Canvas Animasyon mimarisiyle; çözünürlükten bağımsız U birimi, Hermite geçişleri, daktilo efektli ayet/hadis çerçeveleri ve en az 12-15 özgün sahne kurgusuyla sarsıcı bir tefekkür senaryosu tasarla."
    },
    {
        "id": "tefekkur",
        "name": "İslami Tefekkür & İlim",
        "icon": "book-open",
        "badge": "Ayet & Hadis",
        "description": "Kur'an-ı Kerim ayetleri, sahih sünnet ve kalbe dokunan derin hikmet dili.",
        "starter_prompt": "Bana Kur'an-ı Kerim'den veya Sahih Sünnet'ten kalbe dokunacak 45-55 saniyelik dikey bir 2D canvas tefekkür videosu tasarla."
    },
    {
        "id": "kanca",
        "name": "Viral Kanca & Ritim",
        "icon": "zap",
        "badge": "0-3 Sn Kilit",
        "description": "İlk 3 saniyede izleyiciyi ekrana kilitleyen, merak ve şok etkisi uyandıran 9:16 akışı.",
        "starter_prompt": "İzleyicinin dikkatini ilk 3 saniyede yakalayacak 3 sarsıcı kanca (hook) cümlesi ve 2D canvas senaryo girişi yaz."
    },
    {
        "id": "dervis_ses",
        "name": "Web Stüdyo & Turso Sesler",
        "icon": "mic",
        "badge": "Web / Turso",
        "description": "Web stüdyosu (`/api/tts/single`) ve Turso Cloud üzerinden birebir işlemsiz 24 kHz WAV seslendirme.",
        "starter_prompt": "Bu video için web ses stüdyosundaki en uygun karakter sesini ve okuma ritmini seç."
    },
    {
        "id": "remotion_tasarim",
        "name": "Remotion Sahne Kurgusu",
        "icon": "clapperboard",
        "badge": "1080x1920 30FPS",
        "description": "Saf SVG, altın oran tipografi ve matematiksel spring geçişleri.",
        "starter_prompt": "Metni 1080x1920 dikey Remotion sahnelerine ayır, her sahnenin tipografisini ve görsel dengesini planla."
    },
    {
        "id": "denetim",
        "name": "48 Kare Görsel Denetim",
        "icon": "shield-check",
        "badge": "Estetik Kalite",
        "description": "Sahne kareleri estetik, boşluk, kontrast ve ritim kalite denetimi.",
        "starter_prompt": "Mevcut sahne akışının kontrast, yazı büyüklükleri ve görsel hiyerarşi kurallarını denetle."
    },
    {
        "id": "hizli_uretim",
        "name": "Tek Tıkla Senaryodan Videoya",
        "icon": "play-circle",
        "badge": "Otomatik Render",
        "description": "Aklındaki fikri doğrudan 1080x1920 MP4 videoya dönüştüren tam otomatik üretim.",
        "starter_prompt": "Konuyu kararlaştırdık; hemen senaryoyu tamamla ve tek tıkla render edilecek nexus-video paketini sun."
    }
]


class SaveSkillRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=300)
    prompt: str = Field(min_length=1, max_length=4000)
    icon: Optional[str] = "sparkles"
    badge: Optional[str] = "Özel Skill"


class SettingsRequest(BaseModel):
    voice: Optional[str] = "dervis"
    voice_name: Optional[str] = "derviş"
    voice_title: Optional[str] = "Derviş (Charon 114 Hz)"
    narration_style: Optional[str] = None
    narration_style_name: Optional[str] = None
    preferred_meal: Optional[str] = None
    cloud_tts_url: Optional[str] = None
    speed: Optional[str] = "-4%"
    pitch: Optional[str] = "-1Hz"
    model: Optional[str] = "gemini-3.5-flash"
    use_character: Optional[bool] = False
    character_image_url: Optional[str] = None
    character_filename: Optional[str] = None
    mix_voice_gain: Optional[float] = Field(default=None, ge=0.2, le=1.6)
    mix_ambient_gain: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    mix_sfx_gain: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    enable_sfx: Optional[bool] = None
    allow_melodic_sfx: Optional[bool] = False


class CharacterToggleRequest(BaseModel):
    use_character: bool = False


@app.post("/api/character/upload")
async def upload_character_image(file: UploadFile = File(...)):
    """K-79: Hanefî fıkhı gereği figüratif karakter yüklemesi kalıcı olarak kilitlidir."""
    _ = file
    return JSONResponse(
        status_code=403,
        content={
            "status": "error",
            "message": "Hanefî fıkhı %100 figürsüzlük kilidi aktif: figür/karakter görseli yüklemesi kapalıdır.",
        },
    )


@app.post("/api/character/remove")
def remove_character_image():
    from core.director_brain import save_settings, load_settings
    curr = load_settings()
    curr["use_character"] = False
    curr["character_image_url"] = None
    curr["character_filename"] = None
    save_settings(curr)
    return {"status": "success", "message": "Karakter görseli kaldırıldı.", "settings": curr}


@app.post("/api/character/toggle")
def toggle_character(req: CharacterToggleRequest):
    """K-79: Hanefî figürsüzlük kilidi nedeniyle `use_character` her zaman False mühürlenir."""
    from core.director_brain import save_settings, load_settings
    _ = req.use_character
    curr = load_settings()
    curr["use_character"] = False
    curr["character_image_url"] = None
    save_settings(curr)
    return {
        "status": "success",
        "use_character": False,
        "hanefi_locked": True,
        "message": "Hanefî fıkhı gereği figürsüz mod kilitlidir.",
        "settings": curr,
    }


@app.get("/api/skills")
def get_skills():
    from core.director_brain import load_custom_skills
    from core.scene_skills_library import get_skills_catalog_summary
    custom = load_custom_skills()
    catalog = get_skills_catalog_summary()
    return {
        "status": "success",
        "skills": AVAILABLE_SKILLS + custom,
        "scene_skills_catalog": catalog,
    }


@app.get("/api/scene_skills")
def get_scene_skills_catalog():
    from core.scene_skills_library import get_skills_catalog_summary
    return {"status": "success", **get_skills_catalog_summary()}


@app.get("/api/text_skills")
def get_text_skills_catalog():
    from core.text_skills_library import text_catalog
    return {"status": "success", **text_catalog()}


@app.get("/api/visual_skills")
def get_visual_skills_catalog():
    from core.visual_skills_library import visual_catalog
    return {"status": "success", **visual_catalog()}


@app.post("/api/skills/save")
def save_skill_api(req: SaveSkillRequest):
    from core.director_brain import save_custom_skill
    saved = save_custom_skill(req.model_dump())
    return {"status": "success", "skill": saved}


@app.delete("/api/skills/{skill_id}")
def delete_skill_api(skill_id: str):
    from core.director_brain import load_custom_skills, CUSTOM_SKILLS_FILE
    from core.utils import atomic_write_json
    skills = [s for s in load_custom_skills() if s.get("id") != skill_id]
    atomic_write_json(CUSTOM_SKILLS_FILE, skills)
    return {"status": "success", "message": "Beceri silindi."}


@app.get("/api/settings")
def get_settings_api():
    from core.director_brain import load_settings
    return {"status": "success", "settings": load_settings()}


@app.post("/api/settings")
def save_settings_api(req: SettingsRequest):
    from core.director_brain import save_settings, load_settings
    from core.narration_styles_library import get_narration_style
    from core.quran_verse_service import MEAL_COLUMN_TO_EDITION

    curr = load_settings()
    data = req.model_dump(exclude_unset=True)

    if "cloud_tts_url" in data:
        raw_url = data.pop("cloud_tts_url")
        cleaned_url = "" if raw_url is None else str(raw_url).strip().rstrip("/")
        if cleaned_url:
            for suffix in ("/api/v1/automate-tts", "/api/tts/single", "/api/turso/voices", "/api/health"):
                if cleaned_url.endswith(suffix):
                    cleaned_url = cleaned_url[: -len(suffix)].rstrip("/")
            if not (cleaned_url.startswith("http://") or cleaned_url.startswith("https://")):
                return _err(422, "cloud_tts_url geçerli bir http:// veya https:// adresi olmalıdır.")
            curr["cloud_tts_url"] = cleaned_url
            turso_client.cloud_base_url = cleaned_url
            turso_client._voices_cache = None
        else:
            default_cloud = os.environ.get(
                "VOXATELIER_CLOUD_URL",
                "https://aiseslendirmeg-ncel.asliortabakan40.workers.dev",
            ).rstrip("/")
            curr["cloud_tts_url"] = default_cloud
            turso_client.cloud_base_url = default_cloud
            turso_client._voices_cache = None

    if "preferred_meal" in data and data["preferred_meal"] is not None:
        pm = str(data["preferred_meal"]).strip()
        if pm not in MEAL_COLUMN_TO_EDITION:
            return _err(422, f"Geçersiz preferred_meal: {pm}. İzin verilenler: {sorted(MEAL_COLUMN_TO_EDITION)}")
        data["preferred_meal"] = pm

    # K-79: Hanefî figürsüzlük kilidi nedeniyle karakter alanları yazımda da sıfırlanır
    data.pop("use_character", None)
    data.pop("character_image_url", None)
    data.pop("character_filename", None)
    curr.update(data)
    curr["use_character"] = False
    curr["character_image_url"] = None
    curr["character_filename"] = None

    if data.get("narration_style"):
        st_obj = get_narration_style(data["narration_style"])
        curr["narration_style"] = st_obj["id"]
        curr["narration_style_name"] = st_obj["name"]
    if data.get("model"):
        director_brain.prefer_model(str(data["model"]))
    save_settings(curr)
    global CURRENT_VOICE
    if "voice" in curr:
        CURRENT_VOICE = curr["voice"]
    return {"status": "success", "settings": curr}


class SelectNarrationStyleRequest(BaseModel):
    style_id: str = Field(min_length=1, max_length=100)


class CreateNarrationStyleRequest(BaseModel):
    id: Optional[str] = None
    name: str = Field(min_length=2, max_length=100)
    subtitle: Optional[str] = None
    category: Optional[str] = "Özel Üslup"
    description: Optional[str] = None
    target_wpm: Optional[int] = Field(default=90, ge=60, le=160)
    structure_acts: Optional[Any] = None
    punctuation_rules: Optional[str] = None
    sample_lines: Optional[Any] = None
    recommended_voices: Optional[Any] = None
    acoustic_signature: Optional[str] = None
    activate: bool = True


@app.get("/api/narration_styles")
def get_narration_styles_api():
    from core.director_brain import load_settings
    from core.narration_styles_library import narration_catalog
    st = load_settings()
    cat = narration_catalog(active_style_id=st.get("narration_style"))
    return {"status": "success", **cat}


@app.post("/api/narration_styles/select")
def select_narration_style_api(req: SelectNarrationStyleRequest):
    from core.director_brain import load_settings, save_settings
    from core.narration_styles_library import AUTO_NARRATION_STYLE_ID, list_narration_styles
    q = req.style_id.strip().lower()
    if q in (AUTO_NARRATION_STYLE_ID, "otomatik"):
        curr = load_settings()
        curr["narration_style"] = AUTO_NARRATION_STYLE_ID
        curr["narration_style_name"] = "Otomatik (Konuya Göre En İyi Üslup)"
        save_settings(curr)
        return {
            "status": "success",
            "active_style_id": AUTO_NARRATION_STYLE_ID,
            "style": {"id": AUTO_NARRATION_STYLE_ID, "name": curr["narration_style_name"], "code": "AUTO"},
            "settings": curr,
        }
    matched = next(
        (
            s for s in list_narration_styles()
            if str(s.get("id", "")).lower() == q or str(s.get("code", "")).lower() == q
        ),
        None,
    )
    if not matched:
        return _err(404, f"Konuşma üslubu bulunamadı: {req.style_id}")
    curr = load_settings()
    curr["narration_style"] = matched["id"]
    curr["narration_style_name"] = matched["name"]
    save_settings(curr)
    return {"status": "success", "active_style_id": matched["id"], "style": matched, "settings": curr}


class EvaluateScriptRequest(BaseModel):
    lines: List[str]
    topic: str = ""
    target_duration_sec: Optional[int] = None
    style_id: Optional[str] = None


@app.post("/api/script/evaluate")
def evaluate_script_api(req: EvaluateScriptRequest):
    from core.narration_styles_library import select_best_narration_style
    from core.script_critic import evaluate_script_impact
    routing = select_best_narration_style(
        f"{req.topic} {' '.join(req.lines or [])}",
        explicit_style=req.style_id,
    )
    report = evaluate_script_impact(
        req.lines,
        topic=req.topic,
        target_duration_sec=req.target_duration_sec,
        style=routing["style"],
    )
    return {
        "status": "success",
        "evaluation": report,
        "style_routing": {
            "style_id": routing["style_id"],
            "style_name": routing["style"]["name"],
            "mode": routing["mode"],
            "reason": routing["reason"],
        },
    }


@app.post("/api/narration_styles")
def create_narration_style_api(req: CreateNarrationStyleRequest):
    from core.director_brain import load_settings, save_settings
    from core.narration_styles_library import save_custom_narration_style
    try:
        payload = req.model_dump()
        activate = bool(payload.pop("activate", True))
        created = save_custom_narration_style(payload)
        if activate:
            curr = load_settings()
            curr["narration_style"] = created["id"]
            curr["narration_style_name"] = created["name"]
            save_settings(curr)
        return {"status": "success", "style": created, "activated": activate}
    except ValueError as e:
        return _err(422, str(e))


@app.delete("/api/narration_styles/{style_id}")
def delete_narration_style_api(style_id: str):
    from core.director_brain import load_settings, save_settings
    from core.narration_styles_library import DEFAULT_NARRATION_STYLE_ID, delete_custom_narration_style, get_narration_style
    if not delete_custom_narration_style(style_id):
        return _err(400, "Yerleşik üsluplar silinemez veya üslup bulunamadı.")
    curr = load_settings()
    if curr.get("narration_style") == style_id:
        fallback = get_narration_style(DEFAULT_NARRATION_STYLE_ID)
        curr["narration_style"] = fallback["id"]
        curr["narration_style_name"] = fallback["name"]
        save_settings(curr)
    return {"status": "success", "deleted_id": style_id}


# ---------------------------------------------------------------- canlı stüdyo kuralları & terminoloji
class TerminologyRuleRequest(BaseModel):
    forbidden: str = Field(min_length=1, max_length=120)
    replacement: str = Field(min_length=1, max_length=120)
    whole_word: bool = True
    apply_to_meals: bool = True
    note: Optional[str] = Field(default="", max_length=300)


class GeneralRuleRequest(BaseModel):
    rule: str = Field(min_length=3, max_length=600)
    title: Optional[str] = Field(default="", max_length=120)
    category: Optional[str] = Field(default="Genel", max_length=60)
    rule_id: Optional[str] = Field(default=None, max_length=80)


@app.get("/api/rules")
def get_studio_rules_api():
    """Canlı stüdyo kurallarını ve yasaklı kelime/terim ikamelerini döndürür."""
    from core.studio_rules import load_studio_rules

    return {"status": "success", **load_studio_rules()}


@app.post("/api/rules/terminology")
def upsert_terminology_rule_api(req: TerminologyRuleRequest):
    """Yasaklı kelime ve ikame terimini diske (`brain/studio_rules.json` + `yol_haritasi/02_KANUNLAR_TERMINOLOJI_VE_SOZLESME.md`) anlık yazar."""
    from core.studio_rules import add_terminology_rule

    try:
        updated = add_terminology_rule(
            req.forbidden,
            req.replacement,
            whole_word=bool(req.whole_word),
            apply_to_meals=bool(req.apply_to_meals),
            note=str(req.note or ""),
        )
        return {"status": "success", **updated}
    except ValueError as e:
        return _err(422, str(e))


@app.delete("/api/rules/terminology")
def delete_terminology_rule_api(forbidden: str):
    """Belirtilen yasaklı kelime kuralını kaldırır ve canlı dosyaları senkronlar."""
    from core.studio_rules import remove_terminology_rule

    updated = remove_terminology_rule(forbidden)
    return {"status": "success", **updated}


@app.post("/api/rules/general")
def upsert_general_rule_api(req: GeneralRuleRequest):
    """Genel stüdyo/editoryal kural ekler ve anlık senkronlar."""
    from core.studio_rules import add_general_rule

    try:
        updated = add_general_rule(
            req.rule,
            title=str(req.title or ""),
            category=str(req.category or "Genel"),
            rule_id=req.rule_id,
        )
        return {"status": "success", **updated}
    except ValueError as e:
        return _err(422, str(e))


@app.delete("/api/rules/general/{rule_id}")
def delete_general_rule_api(rule_id: str):
    """Genel stüdyo kuralını ID ile siler ve canlı dosyaları senkronlar."""
    from core.studio_rules import remove_general_rule

    updated = remove_general_rule(rule_id)
    return {"status": "success", **updated}


@app.get("/api/videos")
def list_videos():
    videos = []
    if os.path.isdir(PROD_DIR):
        for name in sorted(os.listdir(PROD_DIR), reverse=True):
            folder = os.path.join(PROD_DIR, name)
            if os.path.isdir(folder):
                mp4 = os.path.join(folder, f"{name}.mp4")
                if os.path.exists(mp4):
                    stat = os.stat(mp4)
                    props_f = os.path.join(folder, "props.json")
                    props = read_json(props_f, {}) if os.path.exists(props_f) else {}
                    title = props.get("title") or name.replace("-", " ").title()
                    pano_path = os.path.join(folder, "pano.jpg")
                    mtime_tag = int(stat.st_mtime)
                    videos.append({
                        "slug": name,
                        "title": title,
                        "video_url": f"/cache/projeler/{name}/{name}.mp4?v={mtime_tag}",
                        "pano_url": f"/cache/projeler/{name}/pano.jpg?v={mtime_tag}" if os.path.exists(pano_path) else None,
                        "size_mb": round(stat.st_size / (1024 * 1024), 2),
                        "created_at": datetime.fromtimestamp(stat.st_mtime).strftime("%d.%m.%Y %H:%M"),
                        "_mtime": stat.st_mtime,
                    })
        videos.sort(key=lambda v: v.pop("_mtime", 0), reverse=True)
    return {"status": "success", "total": len(videos), "videos": videos}

@app.get("/api/state")
def get_state():
    return CURRENT_STATE


@app.get("/api/key_pool")
def get_key_pool():
    st = director_brain.get_status()
    return {"total_keys": st["total_keys"], "active_keys": st["total_keys"], "models": st["models"]}


@app.get("/api/tefsir/ayah/{ordinal}")
def get_tefsir_ayah_api(ordinal: int):
    from core.tefsir_fihrist_service import get_full_ayah_tefsir_bundle, is_fihrist_available
    if not is_fihrist_available():
        return _err(503, "Yerel Kur'an Master Fihrist veritabanı bulunamadı.")
    bundle = get_full_ayah_tefsir_bundle(ordinal)
    if not bundle:
        return _err(404, f"Âyet bulunamadı (ordinal={ordinal}).")
    return {"status": "success", "ayah": bundle}


@app.get("/api/tefsir/status")
def get_tefsir_progress_api():
    log_path = os.path.join(BASE_DIR, "brain", "tefsir_ayah_by_ayah_log.json")
    data = read_json(log_path, {"completed_ordinal": 0, "next_ordinal": 1, "total_ayahs": 6236, "history": []})
    return {"status": "success", "progress": data}


@app.get("/api/tefsir/cinema-catalog")
def get_tefsir_cinema_catalog_api(q: str = "", category: str = "", limit: int = 50):
    """Yükseltme #108: Elmalılı Hak Dini 6-katmanlı 2D sinema sahneleri arama ve canlı katalog API'si."""
    from core.visual_skills_library import BACKGROUND_SKILLS

    log_path = os.path.join(BASE_DIR, "brain", "tefsir_ayah_by_ayah_log.json")
    prog = read_json(log_path, {"completed_ordinal": 0, "next_ordinal": 1, "total_ayahs": 6236})
    elmalili_scenes = [s for s in BACKGROUND_SKILLS if str(s.get("id", "")).startswith("bg_elmalili_")]

    q_norm = fold_tr_lower(q).strip()
    cat_norm = (category or "").upper().strip()
    filtered = []
    for s in elmalili_scenes:
        if cat_norm and str(s.get("category", "")).upper() != cat_norm:
            continue
        if q_norm:
            hay = f"{s.get('id', '')} {s.get('name', '')} {s.get('description', '')} {' '.join(s.get('tags', []))}"
            hay_norm = fold_tr_lower(hay)
            if q_norm not in hay_norm:
                continue
        filtered.append({
            "id": s["id"],
            "name": s["name"],
            "category": s["category"],
            "tags": s.get("tags", []),
            "description": s.get("description", ""),
        })

    cap = max(1, min(300, int(limit or 50)))
    categories = sorted({str(s.get("category", "")) for s in elmalili_scenes if s.get("category")})
    return {
        "status": "success",
        "completed_ordinal": prog.get("completed_ordinal", 0),
        "next_ordinal": prog.get("next_ordinal", 1),
        "total_ayahs": prog.get("total_ayahs", 6236),
        "total_backgrounds": len(BACKGROUND_SKILLS),
        "total_elmalili_scenes": len(elmalili_scenes),
        "matched": len(filtered),
        "categories": categories,
        "scenes": filtered[-cap:][::-1],
    }


class KatalogStoryboardPreviewRequest(BaseModel):
    title: str = Field(default="Kutlu Doğum 571", max_length=300)
    lines: List[str] = Field(default_factory=list, max_length=40)
    narration_style: Optional[str] = None
    allow_melodic: bool = False


_VALID_KATALOG_TURS = {"bg", "anim", "text", "transition", "particle", "camera", "style", "sfx"}


@app.get("/api/katalog/stats")
def get_katalog_stats_api():
    """K-12/K-35/K-61: FTS5 nexus_katalog.db özet sayıları ve değişmez güvenlik kilidi."""
    from core.katalog_service import (
        DEFAULT_AUDIO_MIX_DEFAULTS,
        DEFAULT_KATALOG_DB_PATH,
        VOICE_LOCK_INFO,
        _get_static_catalog,
    )

    try:
        static = _get_static_catalog(DEFAULT_KATALOG_DB_PATH)
    except FileNotFoundError:
        return _err(503, "NEXUS katalog veritabanı henüz hazır değil.")
    meta = static["meta"]
    bridge_cnt = len(static.get("bridge_by_key") or {}) or int(meta.get("sure_ayet_eslesmeleri_count") or 0)
    return {
        "status": "success",
        "meta": meta,
        "total_varliklar": int(meta.get("total_varliklar") or 0),
        "flagship_faz2_count": int(meta.get("flagship_faz2_count") or 0),
        "non_melodic_sfx_count": int(meta.get("non_melodic_sfx_count") or 0),
        "sure_ayet_eslesmeleri_count": bridge_cnt,
        "rules_count": len(static["rules"]),
        "hanefi_compliant": True,
        "non_melodic_locked": True,
        "audio_mix_defaults": dict(DEFAULT_AUDIO_MIX_DEFAULTS),
        "voice_lock": dict(VOICE_LOCK_INFO),
    }


@app.get("/api/katalog/search")
def search_katalog_api(
    q: str = "",
    tur: Optional[str] = None,
    limit: int = 12,
    allow_melodic: bool = False,
):
    """K-12/K-35/K-61: Canlı SQLite FTS5 BM25 + 8 kural skorlamalı katalog arama."""
    from core.katalog_service import search_catalog

    tur_clean = (tur or "").strip().lower() or None
    if tur_clean and tur_clean not in _VALID_KATALOG_TURS:
        return _err(422, f"Geçersiz tür filtresi: {tur}. İzin verilenler: {sorted(_VALID_KATALOG_TURS)}")

    query_str = (q or "").strip() or "Mekke şafak rahmet"
    try:
        res = search_catalog(
            query_str,
            tur=tur_clean,
            limit=max(1, min(50, int(limit or 12))),
            allow_melodic=bool(allow_melodic),
            include_verse_details=False,
        )
    except FileNotFoundError:
        return _err(503, "NEXUS katalog veritabanı bulunamadı.")
    return {"status": "success", **res}


@app.get("/api/katalog/recipe")
def get_katalog_recipe_api(q: str = "", allow_melodic: bool = False, preferred_meal: Optional[str] = None):
    """K-12/K-35: Tek sorguda tam arkaplan + tipografi + kamera + 3-katmanlı melodisiz SFX reçetesi."""
    from core.katalog_service import resolve_production_kit
    from core.quran_verse_service import select_best_meal

    query_str = (q or "").strip() or "Nur Suresi 34. ayet"
    try:
        res = resolve_production_kit(
            query_str,
            limit_per_type=4,
            allow_melodic=bool(allow_melodic),
            include_verse_details=True,
        )
    except FileNotFoundError:
        return _err(503, "NEXUS katalog veritabanı bulunamadı.")
    vinfo = res.get("verse_info")
    if isinstance(vinfo, dict) and isinstance(vinfo.get("mealler"), dict) and preferred_meal:
        vcopy = dict(vinfo)
        pk, ps, pt = select_best_meal(vcopy["mealler"], preferred=preferred_meal)
        if pt:
            vcopy["primaryMealKey"] = pk
            vcopy["primaryMealSource"] = ps
            vcopy["primaryMeal"] = pt
        res = {**res, "verse_info": vcopy}
    return {"status": "success", **res}


@app.post("/api/katalog/storyboard_preview")
def preview_katalog_storyboard_api(req: KatalogStoryboardPreviewRequest):
    """K-12: Sıfır TTS/API harcamasıyla canlı 5-perdeli storyboard + 3-katman SFX miks ön izlemesi."""
    from core.director_brain import load_settings
    from core.orchestrator import build_katalog_summary, build_scene_specs
    from core.sfx_mixer_service import build_3layer_mix_plan

    lines = [ln.strip() for ln in (req.lines or []) if ln and ln.strip()]
    if not lines:
        lines = [
            "Mekke ufuklarında şafak sökerken yıl beş yüz yetmiş birdi,",
            "Kâbe-i Muazzama üzerinde rahmet bulutları toplandı,",
            "O gece Medâin'de Kisrâ sarayı sarsıldı ve bin yıllık ateş söndü,",
            "Hira'da ilk vahiy nuru kalplere indirildi,",
            "Rabbim bizi âlemlere rahmet olan Nebî'nin ümmetinden eylesin.",
        ]

    st_dict = None
    if req.narration_style:
        from core.narration_styles_library import get_narration_style
        try:
            st_dict = get_narration_style(req.narration_style)
        except Exception:
            st_dict = None

    active_meal = str(load_settings().get("preferred_meal") or "diyanet_vakfi")
    try:
        specs = build_scene_specs(
            lines,
            project_slug="preview-storyboard",
            title=req.title,
            narration_style=st_dict,
            preferred_meal=active_meal,
            persist_registry=False,
        )
    except FileNotFoundError:
        return _err(503, "NEXUS katalog veritabanı bulunamadı.")
    mix_plan = build_3layer_mix_plan(
        specs,
        title=req.title,
        narration_style_id=str((st_dict or {}).get("id") or ""),
        non_melodic_only=not bool(req.allow_melodic),
    )
    summary = build_katalog_summary(specs)
    scenes_out = []
    for sp in specs:
        sfx = sp.get("katalogSfxLayers") or {}
        scenes_out.append({
            "sceneIndex": sp.get("sceneIndex"),
            "startSec": sp.get("startSec"),
            "endSec": sp.get("endSec"),
            "caption": sp.get("sceneCaption"),
            "actId": sp.get("actId"),
            "actLabel": sp.get("actLabel"),
            "shotScale": sp.get("shotScale"),
            "shotScaleLabel": sp.get("shotScaleLabel"),
            "viralHook": sp.get("viralHook"),
            "rhythmEpoch": sp.get("rhythmEpoch"),
            "visualRhythmChange": bool(sp.get("visualRhythmChange", False)),
            "dramaticPauseBefore": bool(sp.get("dramaticPauseBefore", False)),
            "isQuote": bool(sp.get("isQuote", False)),
            "quoteType": sp.get("quoteType"),
            "quoteSource": sp.get("quoteSource", ""),
            "disableFloatingAnim": bool(sp.get("disableFloatingAnim", False)),
            "backgroundId": sp.get("backgroundId"),
            "backgroundName": sp.get("backgroundName"),
            "rendererFamily": (sp.get("katalogMatchInfo") or {}).get("rendererFamily", ""),
            "textSkillId": sp.get("textSkillId"),
            "textZone": sp.get("textZone"),
            "cameraMode": sp.get("cameraMode"),
            "transition": sp.get("transition"),
            "particleMode": sp.get("particleMode"),
            "sfx": {
                role: (
                    {
                        "id": sfx[role]["id"],
                        "ad": sfx[role].get("ad", ""),
                        "ses_tipi": sfx[role].get("ses_tipi", ""),
                        "fader_db": sfx[role].get("onerilen_fader_db", -18.0),
                    }
                    if isinstance(sfx.get(role), dict)
                    else None
                )
                for role in ("zemin", "gecis", "vurgu")
            },
        })

    return {
        "status": "success",
        "title": req.title,
        "scenesCount": len(scenes_out),
        "katalogSummary": summary,
        "mixPlanSummary": {
            "hanefiCompliant": bool(summary.get("hanefiCompliant", True)),
            "nonMelodicVerified": mix_plan["nonMelodicVerified"],
            "maxSimultaneousLayers": mix_plan["maxSimultaneousLayers"],
            "speechDuckingDb": mix_plan["speechDuckingDb"],
            "dramaticPauseSec": mix_plan["dramaticPauseSec"],
            "peakCeilingDbfs": mix_plan["peakCeilingDbfs"],
            "silenceWindowsCount": len(mix_plan["silenceWindows"]),
            "bedSegmentsCount": len(mix_plan["bedSegments"]),
            "gecisCuesCount": len(mix_plan["gecisCues"]),
            "vurguCuesCount": len(mix_plan["vurguCues"]),
            "voiceLock": mix_plan["voiceLock"],
        },
        "scenes": scenes_out,
    }


@app.get("/api/agents")
def list_agents():
    agents = []
    if os.path.isdir(AGENTS_DIR):
        for folder in sorted(os.listdir(AGENTS_DIR)):
            data = read_json(os.path.join(AGENTS_DIR, folder, "memory.json"), None)
            if data is not None:
                agents.append(data)
    return {"total": len(agents), "agents": agents}


# ---------------------------------------------------------------- ses kütüphanesi
@app.get("/api/audio_library")
def get_audio_library(refresh: bool = False):
    try:
        voices = turso_client.list_voices(force_refresh=refresh)
        return {"total": len(voices), "active_voice_id": CURRENT_VOICE, "voices": voices}
    except Exception as e:
        log_error("audio_library", e)
        return {"total": 0, "active_voice_id": CURRENT_VOICE, "voices": [], "error": str(e)}


@app.get("/api/audio_sample/{voice_id}")
def get_audio_sample(voice_id: str):
    try:
        raw, mime = turso_client.get_sample_audio(voice_id)
        if not raw:
            return _err(404, "Örnek ses bulunamadı")
        return Response(content=raw, media_type=mime or "audio/wav")
    except Exception as e:
        log_error("audio_sample", e)
        return _err(500, str(e))


@app.post("/api/voices/{voice_id}/favorite")
def toggle_voice_favorite(voice_id: str):
    try:
        return {"status": "success", "voice_id": voice_id, "is_favorite": turso_client.toggle_favorite(voice_id)}
    except Exception as e:
        log_error("favorite", e)
        return _err(500, str(e))


class SelectVoiceRequest(BaseModel):
    voice_id: str = Field(min_length=1, max_length=100)


@app.post("/api/voices/select")
def select_voice(req: SelectVoiceRequest):
    from core.director_brain import load_settings, save_settings

    global CURRENT_VOICE
    CURRENT_VOICE = req.voice_id
    curr = load_settings()
    curr["voice"] = req.voice_id
    save_settings(curr)
    return {"status": "success", "active_voice_id": CURRENT_VOICE}


# ---------------------------------------------------------------- model & hata günlüğü
class SetModelRequest(BaseModel):
    model: str = Field(min_length=1, max_length=100)


@app.post("/api/set_model")
def set_model(req: SetModelRequest):
    ok = director_brain.prefer_model(req.model)
    return {"status": "success" if ok else "unchanged", "model": req.model, "active_model": director_brain.model_chain[0]}


@app.get("/api/errors")
def get_errors():
    return {"errors": list(ERROR_LOG)}


class ReportErrorRequest(BaseModel):
    error: Optional[Dict[str, Any]] = None


@app.post("/api/errors/report")
def report_error(req: ReportErrorRequest):
    if req.error:
        log_error("arayüz", req.error.get("message", req.error))
    return {"status": "reported"}


@app.post("/api/errors/clear")
def clear_errors():
    ERROR_LOG.clear()
    return {"status": "cleared"}


# ---------------------------------------------------------------- senaryo & hafıza
class UpdateScriptRequest(BaseModel):
    script: str = Field(max_length=20000)


@app.post("/api/update_script")
def update_script(req: UpdateScriptRequest):
    CURRENT_STATE["pre_render_package"]["script"] = req.script
    return {"status": "success"}


class PrepareMaterialsRequest(BaseModel):
    topic: str = Field(default="", max_length=300)
    style: Optional[str] = "Karma"
    voice_id: Optional[str] = None
    animation_style: Optional[str] = "2d_canvas"
    ambience_id: Optional[str] = None


@app.post("/api/prepare_materials")
def prepare_materials(req: PrepareMaterialsRequest):
    """Konuyu ve (varsa) sesi kaydeder. Senaryoyu Başyönetmen sohbetinden alın."""
    global CURRENT_VOICE
    if req.voice_id:
        CURRENT_VOICE = req.voice_id
    pkg = CURRENT_STATE["pre_render_package"]
    topic = req.topic.strip() or pkg.get("topic", "")
    pkg["topic"] = topic
    return {"status": "success", "message": f"«{topic}» konusu kaydedildi.", "package": pkg}


@app.get("/api/memory")
def get_memory():
    return read_json(os.path.join(BRAIN_DIR, "experience_memory.json"), {})


@app.get("/api/history")
def get_history():
    return read_json(os.path.join(BRAIN_DIR, "video_history.json"), [])


# ---------------------------------------------------------------- Başyönetmen sohbeti
class ChatMessage(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    channel_id: Optional[str] = None
    history: Optional[List[Dict[str, Any]]] = None
    model: Optional[str] = None
    skill: Optional[str] = None
    narration_style: Optional[str] = None


@app.post("/api/chat/message")
def handle_chat(msg: ChatMessage):
    if msg.model:
        director_brain.prefer_model(msg.model)
    result = director_brain.chat(msg.message, skill=msg.skill, narration_style=msg.narration_style)
    if "error" in result:
        return _err(400, result["error"])
    if result.get("degraded"):
        log_error("chat", result["reply"][:200])
    if result.get("suggested_topic"):
        CURRENT_STATE["pre_render_package"]["topic"] = result["suggested_topic"]
    return {
        "status": "success",
        "reply": result["reply"],
        "sender": result["sender"],
        "model_used": result["model_used"],
        "active_wardrobe": result["active_wardrobe"],
        "total_turns": result["total_turns"],
        "suggested_topic": result.get("suggested_topic"),
        "tracker_status": tracker.get_status(),
        "package": CURRENT_STATE.get("pre_render_package"),
    }


@app.get("/api/chat/history")
def get_chat_history():
    return {"status": "success", "history": director_brain.get_history(), "director_status": director_brain.get_status()}


class ClearChatRequest(BaseModel):
    clear_cache: bool = True


def _purge_studio_caches() -> int:
    """Geçici ses parçalarını, yarım kalan render paketlerini ve hata önbelleğini temizler."""
    purged = 0
    ERROR_LOG.clear()
    if tracker.busy:
        return purged

    CURRENT_STATE["pre_render_package"] = {
        "topic": "",
        "script": "",
        "scenes_count": 0,
        "audio_url": None,
        "video_url": None,
        "quality_score": None,
        "quality_notes": [],
    }
    tracker.reset()

    # cache/projeler ve testte/dışta kalmış geçici WAV / concat / tmp önbellek dosyalarını temizle
    for base_scan in (PROD_DIR, UPLOADS_DIR, PUBLIC_DIR):
        if not base_scan or not os.path.isdir(base_scan):
            continue
        for root_dir, _dirs, files in os.walk(base_scan):
            for fname in files:
                if (
                    fname.startswith("std_line_")
                    or fname in ("concat_list.txt", "ses_raw.wav")
                    or fname.endswith(".tmp")
                ):
                    try:
                        os.remove(os.path.join(root_dir, fname))
                        purged += 1
                    except OSError:
                        pass
    if os.path.isdir(CACHE_STAGE_DIR):
        from core.orchestrator import _cleanup_remotion_public_stage
        for d in list(os.listdir(CACHE_STAGE_DIR)):
            stage_sub = os.path.join(CACHE_STAGE_DIR, d)
            if os.path.isdir(stage_sub):
                recs = []
                for item in os.listdir(stage_sub):
                    p = os.path.join(stage_sub, item)
                    recs.append((p, "symlink" if os.path.islink(p) else ("junction" if os.path.isdir(p) else "file")))
                _cleanup_remotion_public_stage({"dir": stage_sub, "records": recs})
    return purged


@app.post("/api/chat/new")
def new_chat_session():
    _purge_studio_caches()
    return director_brain.new_session()


@app.post("/api/chat/clear")
@app.delete("/api/chat/history")
def clear_chat_history(req: Optional[ClearChatRequest] = None):
    do_cache = True if req is None else bool(req.clear_cache)
    purged = 0
    if do_cache:
        purged = _purge_studio_caches()
    res = director_brain.clear_history(clear_archives=do_cache)
    res["cache_cleared"] = do_cache
    res["purged_files"] = purged + res.get("removed_archives", 0)
    if do_cache:
        res["message"] = "Sohbet geçmişi ve tüm stüdyo önbelleği tamamen temizlendi."
    return res


@app.get("/api/director/status")
def get_director_status():
    return director_brain.get_status()


# ---------------------------------------------------------------- üretim
@app.get("/api/production/status")
def get_production_status():
    return tracker.get_status()


@app.post("/api/production/reset")
def reset_production_status():
    if tracker.busy:
        return _err(409, "Devam eden bir üretim var; bitmeden sıfırlanamaz.")
    tracker.reset()
    return {"status": "reset", "tracker": tracker.get_status()}


class ProduceRequest(BaseModel):
    project_slug: str
    title: str = Field(min_length=1, max_length=200)
    lines: List[str] = Field(min_length=1, max_length=60)
    category: Optional[str] = "İslami Tefekkür"
    voice_id: Optional[str] = None
    narration_style: Optional[str] = None
    preferred_meal: Optional[str] = None
    animation_style: Optional[str] = "2d_canvas"
    character_actions: Optional[List[str]] = None
    scene_types: Optional[List[str]] = None
    custom_audio_path: Optional[str] = None
    enable_sfx: Optional[bool] = None


_MAX_UPLOAD_AUDIO_BYTES = 50 * 1024 * 1024


@app.post("/api/upload_audio")
def upload_site_audio(file: UploadFile = File(...)):
    """Siteden indirilen orijinal .wav/.mp3 ses dosyasını işlemeksizin kaydeder."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".wav", ".mp3", ".m4a", ".ogg"):
        return _err(422, "Desteklenmeyen ses biçimi. Lütfen .wav veya .mp3 yükleyin.")
    upload_dir = UPLOADS_DIR
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = f"site_audio_{int(time.time())}_{uuid.uuid4().hex[:6]}{ext}"
    dest = os.path.join(upload_dir, safe_name)
    written = 0
    with open(dest, "wb") as out:
        while True:
            chunk = file.file.read(65536)
            if not chunk:
                break
            written += len(chunk)
            if written > _MAX_UPLOAD_AUDIO_BYTES:
                out.close()
                try:
                    os.remove(dest)
                except OSError:
                    pass
                return _err(413, "Ses dosyası çok büyük (en fazla 50 MB).")
            out.write(chunk)
    return {"status": "success", "audio_path": dest, "audio_url": f"/cache/uploads/{safe_name}"}


@app.post("/api/produce")
def produce_video(req: ProduceRequest):
    """Üretimi yürütür ve bitince sonucu döndürür. İlerleme için /api/production/status sorgulanır."""
    try:
        validate_slug(req.project_slug)
    except InvalidSlugError as e:
        return _err(422, str(e))

    resolved_audio_path: Optional[str] = None
    if req.custom_audio_path:
        cand_audio = os.path.realpath(req.custom_audio_path)
        base_real = os.path.realpath(BASE_DIR)
        ext = os.path.splitext(cand_audio)[1].lower()
        try:
            in_workspace = os.path.commonpath([base_real, cand_audio]) == base_real
        except ValueError:
            in_workspace = False
        if not in_workspace or ext not in (".wav", ".mp3", ".m4a", ".ogg", ".flac") or not os.path.isfile(cand_audio):
            return _err(422, "Geçersiz veya bulunamayan custom_audio_path.")
        resolved_audio_path = cand_audio

    if not _produce_lock.acquire(blocking=False):
        return _err(409, "Başka bir video üretimi sürüyor. Bitmesini bekleyin.")
    try:
        from core.director_brain import load_settings
        st = load_settings()
        chosen_voice = req.voice_id or st.get("voice") or CURRENT_VOICE
        chosen_style = req.narration_style or st.get("narration_style")
        chosen_meal = req.preferred_meal or st.get("preferred_meal") or "diyanet_vakfi"
        req_enable_sfx = req.enable_sfx if "enable_sfx" in req.model_fields_set and req.enable_sfx is not None else bool(st.get("enable_sfx", False))
        result = orchestrator.produce_video_from_lines(
            project_slug=req.project_slug,
            title=req.title,
            lines=req.lines,
            category=req.category,
            voice_id=chosen_voice,
            animation_style=req.animation_style or "2d_canvas",
            character_actions=req.character_actions,
            scene_types=req.scene_types,
            custom_audio_path=resolved_audio_path,
            enable_sfx=req_enable_sfx,
            narration_style=chosen_style,
            preferred_meal=chosen_meal,
        )
    finally:
        _produce_lock.release()

    if result.get("status") != "success":
        msg = result.get("error", "Üretim başarısız")
        log_error("produce", msg)
        return _err(500, msg)

    slug = req.project_slug
    ts_tag = int(time.time())
    pkg = {
        "topic": req.title,
        "script": "\n".join(req.lines),
        "scenes_count": len(req.lines),
        "audio_url": result.get("audio_url") or f"/cache/projeler/{slug}/ses.wav?v={ts_tag}",
        "video_url": f"/cache/projeler/{slug}/{slug}.mp4?v={ts_tag}",
        "pano_url": f"/cache/projeler/{slug}/pano.jpg?v={ts_tag}",
        "quality_score": result.get("score"),
        "quality_notes": result.get("notes", []),
        "verification_ok": result.get("verification_ok"),
        "verification_message": result.get("verification_message"),
        "recipe_fingerprint": result.get("recipe_fingerprint"),
        "badge_tag": result.get("badge_tag"),
    }
    CURRENT_STATE["pre_render_package"] = pkg
    result.update(package=pkg, video_url=pkg["video_url"], pano_url=pkg["pano_url"], audio_url=pkg["audio_url"])
    return result


@app.post("/api/approve_and_render")
def approve_and_render():
    """Mevcut paketin hazır olup olmadığını bildirir (render /api/produce ile yapılır)."""
    pkg = CURRENT_STATE.get("pre_render_package") or {}
    if not pkg.get("video_url"):
        return _err(409, "Henüz üretilmiş bir video yok. Önce /api/produce ile üretin.")
    return {"status": "success", "message": "Video hazır.", "package": pkg}


if __name__ == "__main__":
    print("[NEXUS] AI Video Studio: http://127.0.0.1:8000")
    uvicorn.run("web.server:app", host="127.0.0.1", port=8000, reload=False)
