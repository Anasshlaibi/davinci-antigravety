"""Local DaVinci Resolve Control Panel (FastAPI backend with single-worker Resolve queue)."""

from __future__ import annotations

import json
import re
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core import (  # noqa: E402
    PACING_PRESETS,
    PLATFORM_PRESETS,
    RENDER_PRESETS,
    AudioEngine,
    CancellationToken,
    CreativeBriefSchema,
    DirectorAgent,
    EditorialDirector,
    EditorialStrategySchema,
    FootageIndex,
    FusionTemplateEngine,
    GradeAndRenderEngine,
    ProjectLogger,
    ReferenceAnalyzer,
    ReferenceBreakdownSchema,
    RenderEvaluator,
    ResolveBridge,
    StyleLearner,
    SubtitleEngine,
    TimelineBuilder,
    ensure_within_dir,
    validate_media_path,
)

PROJECTS_DIR = ROOT_DIR / "projects"
STATIC_DIR = Path(__file__).resolve().parent / "static"

PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="DaVinci Antigravity Control Panel", version="2.1.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

bridge = ResolveBridge(state_cache_ttl=1.5)
timeline_builder = TimelineBuilder(bridge)
fusion_engine = FusionTemplateEngine()
grade_engine = GradeAndRenderEngine()
style_learner = StyleLearner(bridge)
subtitle_engine = SubtitleEngine()
audio_engine = AudioEngine()

# Single-worker executor guarantees all heavy Resolve jobs run sequentially without racing.
_JOB_EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="resolve-worker")
# Separate bounded executor for CPU/IO media ingestion so Resolve jobs are never blocked.
_MEDIA_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="media-worker")
_JOBS_LOCK = threading.Lock()
_JOBS: dict[str, dict[str, Any]] = {}
_JOB_CANCEL_TOKENS: dict[str, CancellationToken] = {}
MAX_JOBS = 200


def _safe_slug(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-").lower()
    if not slug:
        raise HTTPException(status_code=400, detail="Name must contain letters or numbers.")
    return slug


def _default_project_config(name: str) -> dict[str, Any]:
    return {
        "name": name,
        "client_id": "",
        "platform": "instagram_reel",
        "target_bin": "Master",
        "timeline_name": f"{name}_edit",
        "pacing": "fast_reel",
        "script_text": "",
        "fusion_template": "",
        "subtitle_language": "Darija",
        "subtitle_style": "Bold Pop",
        "title_text": "",
        "font": "Kufam",
        "color_hex": "#FF8A16",
        "drx_grade": "",
        "render_preset": "reel_1080x1920_h264",
        "render_name": f"{name}_final",
        "revision_notes": "",
        "shots": [],
    }


class ProjectCreateReq(BaseModel):
    name: str
    client_id: str | None = None


class ClientCreateReq(BaseModel):
    client_name: str
    primary_color: str = "#FF8A16"
    primary_font: str = "Kufam"
    default_drx: str = ""
    platform: str = "instagram_reel"
    subtitle_language: str = "Darija"


class ExecuteReq(BaseModel):
    project_name: str | None = None
    run_assembly: bool = True
    run_fusion: bool = False
    run_grade: bool = False
    run_render: bool = False
    start_render: bool = False
    backup_first: bool = True
    config: dict[str, Any]


class InspirationNotesReq(BaseModel):
    notes: str = ""
    script_draft: str = ""


class DirectorChatReq(BaseModel):
    message: str
    client_id: str | None = None
    current_config: dict[str, Any] | None = None


class MediaIngestReq(BaseModel):
    folder_path: str
    recursive: bool = True
    max_workers: int = 4
    generate_thumbs: bool = True
    generate_contact_sheets: bool = True
    scene_threshold: float = 14.0


class ReferenceAnalyzeReq(BaseModel):
    video_path: str
    scene_threshold: float = 14.0


class CreativeTreatmentReq(BaseModel):
    brief: dict[str, Any]
    client_id: str | None = None
    use_ollama: bool = False


class CreativeApproveReq(BaseModel):
    approved: bool = True
    feedback: str = ""


class EditorialPlanReq(BaseModel):
    timeline_name: str | None = None
    target_bin: str = "Master"
    music_path: str | None = None
    snap_to_beat: bool = False
    fps: float | None = None


class RenderEvaluateReq(BaseModel):
    render_path: str
    expected_duration_sec: float | None = None
    expected_aspect_ratio: str | None = None
    target_lufs: float = -14.0
    expect_audio: bool = True
    revision_cycle: int = 1


class FeedbackRecordReq(BaseModel):
    decision_type: str
    category: str
    preference_key: str
    preference_value: Any
    note: str = ""
    project_name: str = ""
    min_confirmations: int = 2


class PreferencesUpdateReq(BaseModel):
    preferences: list[str] | None = None
    structured_preferences: dict[str, Any] | None = None


def _run_execute_pipeline(req: ExecuteReq, proj_slug: str) -> dict[str, Any]:
    cfg = req.config
    proj_dir = PROJECTS_DIR / proj_slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    TimelineBuilder.save_plan(cfg, proj_dir / "edit-plan.json")

    results: dict[str, Any] = {"project_workspace": proj_slug, "steps": {}}

    if req.run_assembly:
        results["steps"]["assembly"] = timeline_builder.build_from_plan(
            cfg, backup_first=req.backup_first
        )

    dialogue_audio = (
        validate_media_path(cfg["dialogue_audio"], must_exist=False)
        if cfg.get("dialogue_audio")
        else None
    )
    if (dialogue_audio and dialogue_audio.is_file()) or cfg.get("script_text", "").strip():
        srt_path = proj_dir / "subtitles.srt"
        results["steps"]["subtitles"] = subtitle_engine.generate_and_import(
            bridge=bridge if req.run_assembly else None,
            audio_path=dialogue_audio,
            out_path=srt_path,
            model_size=cfg.get("asr_model_size", "small"),
            language=cfg.get("subtitle_language", "Darija"),
            cue_mode=cfg.get("cue_mode", "phrase"),
            subtitle_style=cfg.get("subtitle_style", "Bold Pop"),
            fallback_script=cfg.get("script_text", ""),
            fallback_duration_s=float(cfg.get("duration_s", 30.0)),
            import_to_resolve=bool(req.run_assembly),
            device=cfg.get("asr_device", "cpu"),
            compute_type=cfg.get("asr_compute_type", "int8"),
            use_existing_transcript=bool(cfg.get("use_existing_transcript", False)),
        )

    if dialogue_audio and dialogue_audio.is_file():
        target_lufs = float(cfg.get("target_lufs", -14.0))
        music_path = validate_media_path(cfg["music_path"], must_exist=False) if cfg.get("music_path") else None
        if music_path and music_path.is_file():
            mix_out = proj_dir / "audio" / "ducked_mix.wav"
            mix_res = audio_engine.duck_music_under_dialogue(
                dialogue_audio,
                music_path,
                mix_out,
                target_lufs=target_lufs,
                music_bed_db=float(cfg.get("music_bed_db", -16.0)),
            )
            if req.run_assembly and bridge.resolve is not None:
                mix_res["resolve_import"] = audio_engine.import_audio_to_resolve(
                    bridge, mix_out, track_index=int(cfg.get("mix_track_index") or 2)
                )
            results["steps"]["audio_mix"] = mix_res
        else:
            norm_out = proj_dir / "audio" / "dialogue_norm.wav"
            norm_res = audio_engine.normalize_lufs(dialogue_audio, norm_out, target_lufs=target_lufs)
            norm_res["measured_after"] = audio_engine.measure_lufs(norm_out, target_lufs=target_lufs)
            if req.run_assembly and bridge.resolve is not None:
                norm_res["resolve_import"] = audio_engine.import_audio_to_resolve(
                    bridge, norm_out, track_index=int(cfg.get("mix_track_index") or 2)
                )
            results["steps"]["audio_mix"] = norm_res

    sfx_path = validate_media_path(cfg["sfx_path"], must_exist=False) if cfg.get("sfx_path") else None
    if req.run_assembly and sfx_path and sfx_path.is_file():
        placed_shots = results["steps"].get("assembly", {}).get("shots") or []
        cut_frames = [int(s["start"]) for s in placed_shots[1:] if "start" in s]
        results["steps"]["sfx"] = audio_engine.place_sfx_at_cuts(
            bridge,
            sfx_path,
            cut_frames,
            track_index=int(cfg.get("sfx_track_index") or 3),
        )

    if req.run_fusion and cfg.get("fusion_template"):
        tpl_name = ensure_within_dir(fusion_engine.templates_dir, cfg["fusion_template"]).name
        comp_out = ensure_within_dir(proj_dir, f"custom_{tpl_name}")
        overrides = {
            "title_text": cfg.get("title_text"),
            "font": cfg.get("font"),
            "color_hex": cfg.get("color_hex"),
        }
        results["steps"]["fusion_comp_file"] = fusion_engine.build_customized_comp(
            tpl_name, overrides, comp_out
        )
        results["steps"]["fusion_live"] = fusion_engine.apply_to_live_item(
            bridge,
            tpl_name,
            overrides,
            track_index=int(cfg.get("fusion_track_index") or 1),
            item_index=int(cfg.get("fusion_item_index") or 0),
            clip_name=cfg.get("fusion_clip_name") or None,
            comp_path=comp_out,
        )

    if req.run_grade and cfg.get("drx_grade"):
        results["steps"]["grade"] = grade_engine.apply_drx_grade(
            bridge, cfg["drx_grade"], backup_version=True
        )

    if req.run_render:
        results["steps"]["render"] = grade_engine.queue_render(
            bridge,
            output_dir=proj_dir / "renders",
            custom_name=cfg.get("render_name") or f"{proj_slug}_render",
            preset_key=cfg.get("render_preset") or "reel_1080x1920_h264",
            start_render=req.start_render,
        )

    results["success"] = True
    return results


def _submit_job(
    job_type: str,
    fn: Any,
    *args: Any,
    project_logger: ProjectLogger | None = None,
    executor: ThreadPoolExecutor | None = None,
    cancel_token: CancellationToken | None = None,
) -> dict[str, Any]:
    job_id = uuid.uuid4().hex[:12]
    record: dict[str, Any] = {
        "job_id": job_id,
        "type": job_type,
        "status": "queued",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "progress": None,
        "result": None,
        "error": None,
    }
    with _JOBS_LOCK:
        while len(_JOBS) >= MAX_JOBS:
            oldest = next(iter(_JOBS))
            del _JOBS[oldest]
            _JOB_CANCEL_TOKENS.pop(oldest, None)
        _JOBS[job_id] = record
        if cancel_token is not None:
            _JOB_CANCEL_TOKENS[job_id] = cancel_token

    def _worker() -> None:
        with _JOBS_LOCK:
            _JOBS[job_id]["status"] = "running"
        try:
            res = fn(*args)
            is_cancelled = bool(isinstance(res, dict) and res.get("cancelled"))
            final_status = "cancelled" if is_cancelled else "completed"
            with _JOBS_LOCK:
                _JOBS[job_id]["status"] = final_status
                _JOBS[job_id]["result"] = res
            if project_logger is not None:
                project_logger.log(job_type, status=final_status, job_id=job_id, details={"sync": False})
        except Exception as exc:
            with _JOBS_LOCK:
                _JOBS[job_id]["status"] = "failed"
                _JOBS[job_id]["error"] = str(exc)
            if project_logger is not None:
                project_logger.log(
                    job_type, status="failed", job_id=job_id, details={"error": str(exc), "sync": False}
                )

    (executor or _JOB_EXECUTOR).submit(_worker)
    return {"job_id": job_id, "status": "queued"}


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/state")
def get_state(refresh: bool = False) -> dict[str, Any]:
    projects = [
        p.name for p in sorted(PROJECTS_DIR.iterdir(), key=lambda x: x.name.lower()) if p.is_dir()
    ]
    return {
        "resolve": bridge.get_live_state(force_refresh=refresh),
        "projects": projects,
        "clients": style_learner.list_clients(),
        "comp_templates": fusion_engine.list_templates(),
        "drx_grades": grade_engine.list_drx_grades(),
        "presets": {
            "platforms": PLATFORM_PRESETS,
            "pacing": PACING_PRESETS,
            "renders": RENDER_PRESETS,
        },
    }


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str) -> dict[str, Any]:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
        return dict(job)


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict[str, Any]:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
        tok = _JOB_CANCEL_TOKENS.get(job_id)
        if tok is None:
            return {"job_id": job_id, "cancelled": False, "reason": "job_not_cancellable"}
        tok.cancel()
        return {"job_id": job_id, "cancelled": True, "status": job["status"]}


@app.get("/api/clients")
def list_clients() -> dict[str, Any]:
    return {"clients": style_learner.list_clients()}


@app.post("/api/clients")
def create_client(req: ClientCreateReq) -> dict[str, Any]:
    try:
        profile = style_learner.create_profile(
            req.client_name,
            overrides={
                "brand_colors": {
                    "primary": req.primary_color,
                    "secondary": "#1F2430",
                    "surface": "#171A23",
                    "text": "#FFFFFF",
                },
                "primary_font": req.primary_font,
                "default_drx": req.default_drx,
                "platform": req.platform,
                "target_aspect_ratio": "9:16" if req.platform == "instagram_reel" else "16:9",
                "render_preset": "reel_1080x1920_h264" if req.platform == "instagram_reel" else "youtube_1920x1080_h264",
                "subtitle_language": req.subtitle_language,
            },
        )
        return {"success": True, "profile": profile}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/clients/{client_id}")
def get_client(client_id: str) -> dict[str, Any]:
    try:
        return {"profile": style_learner.get_profile(client_id)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/clients/{client_id}/learn")
def learn_from_active_timeline(client_id: str, project_id: str | None = None) -> dict[str, Any]:
    try:
        metrics = bridge.run_locked(style_learner.analyze_active_timeline)
        notes_path: Path | None = None
        if project_id:
            candidate = PROJECTS_DIR / _safe_slug(project_id) / "EDIT-NOTES.md"
            if candidate.exists():
                notes_path = candidate
        updated = style_learner.merge_into_profile(client_id, metrics, edit_notes_path=notes_path)
        return {"success": True, "metrics": metrics, "profile": updated}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/clients/{client_id}/feedback")
def record_client_feedback(client_id: str, req: FeedbackRecordReq) -> dict[str, Any]:
    try:
        res = style_learner.record_feedback(
            client_id,
            decision_type=req.decision_type,
            category=req.category,
            preference_key=req.preference_key,
            preference_value=req.preference_value,
            note=req.note,
            project_name=req.project_name,
            min_confirmations=req.min_confirmations,
        )
        return {"success": True, **res}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/clients/{client_id}/feedback")
def list_client_feedback(client_id: str, category: str | None = None, limit: int = 50) -> dict[str, Any]:
    return {
        "client_id": client_id,
        "feedback": style_learner.list_feedback(client_id, category=category, limit=limit),
    }


@app.put("/api/clients/{client_id}/preferences")
def update_client_preferences(client_id: str, req: PreferencesUpdateReq) -> dict[str, Any]:
    try:
        profile = style_learner.update_learned_preferences(
            client_id,
            preferences=req.preferences,
            structured_preferences=req.structured_preferences,
        )
        return {"success": True, "profile": profile}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/projects")
def create_project(req: ProjectCreateReq) -> dict[str, Any]:
    slug = _safe_slug(req.name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    plan_path = proj_dir / "edit-plan.json"
    if not plan_path.exists():
        cfg = _default_project_config(slug)
        if req.client_id:
            cfg["client_id"] = req.client_id
        plan_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        cfg = json.loads(plan_path.read_text(encoding="utf-8"))
    return {"name": slug, "path": str(proj_dir), "config": cfg}


@app.get("/api/projects/{name}")
def get_project(name: str) -> dict[str, Any]:
    slug = _safe_slug(name)
    plan_path = PROJECTS_DIR / slug / "edit-plan.json"
    if not plan_path.exists():
        raise HTTPException(status_code=404, detail=f"Project '{slug}' not found.")
    return {"name": slug, "config": json.loads(plan_path.read_text(encoding="utf-8"))}


@app.put("/api/projects/{name}")
def save_project(name: str, config: dict[str, Any]) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    plan_path = proj_dir / "edit-plan.json"
    plan_path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"saved": True, "path": str(plan_path)}


@app.get("/api/projects/{name}/logs")
def get_project_logs(name: str, limit: int = 50) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    if not proj_dir.exists():
        raise HTTPException(status_code=404, detail=f"Project '{slug}' not found.")
    return {"name": slug, "logs": ProjectLogger(proj_dir).read_recent(limit=limit)}


@app.get("/api/resolve/bin-clips")
def get_bin_clips(bin_name: str = "Master") -> dict[str, Any]:
    if not bridge.is_connected():
        return {"connected": False, "bin": bin_name, "clips": []}

    def _fetch() -> dict[str, Any]:
        _, proj, _ = bridge.get_project_and_timeline()
        mp = proj.GetMediaPool()
        root = mp.GetRootFolder()
        target = root
        if bin_name and bin_name.lower() != root.GetName().lower():
            for sub in root.GetSubFolderList() or []:
                if sub.GetName().lower() == bin_name.lower():
                    target = sub
                    break
        clips = []
        for c in target.GetClipList() or []:
            clips.append({
                "name": c.GetName(),
                "type": str(c.GetClipProperty("Type") or ""),
                "fps": str(c.GetClipProperty("FPS") or ""),
                "resolution": str(c.GetClipProperty("Resolution") or ""),
                "duration": str(c.GetClipProperty("Duration") or ""),
            })
        return {"connected": True, "bin": target.GetName(), "clips": clips}

    try:
        return bridge.run_locked(_fetch)
    except Exception as exc:
        return {"connected": False, "bin": bin_name, "clips": [], "error": str(exc)}


@app.get("/api/projects/{name}/transcript")
def get_project_transcript(name: str) -> dict[str, Any]:
    slug = _safe_slug(name)
    t_path = PROJECTS_DIR / slug / "transcript.json"
    if not t_path.exists():
        return {"exists": False, "words": []}
    return {"exists": True, **json.loads(t_path.read_text(encoding="utf-8"))}


@app.put("/api/projects/{name}/transcript")
def save_project_transcript(name: str, payload: dict[str, Any]) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    t_path = proj_dir / "transcript.json"
    t_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"saved": True, "path": str(t_path)}


@app.get("/api/projects/{name}/inspiration")
def get_project_inspiration(name: str) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    return {"name": slug, **DirectorAgent.load_state(proj_dir)}


@app.put("/api/projects/{name}/inspiration")
def save_project_inspiration(name: str, req: InspirationNotesReq) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    return {"name": slug, **DirectorAgent.save_notes(proj_dir, req.notes, req.script_draft)}


@app.post("/api/projects/{name}/inspiration/refs")
async def upload_project_ref_image(name: str, file: UploadFile = File(...)) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Reference image exceeds 15 MB limit.")
    try:
        saved = DirectorAgent.save_reference_image(proj_dir, file.filename or "ref.png", content)
        return {"success": True, **saved}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/projects/{name}/inspiration/refs/{filename}")
def get_project_ref_image(name: str, filename: str) -> FileResponse:
    slug = _safe_slug(name)
    safe_fn = Path(filename).name
    img_path = PROJECTS_DIR / slug / "inspiration" / "refs" / safe_fn
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Reference image not found.")
    return FileResponse(str(img_path))


@app.post("/api/projects/{name}/agent/chat")
def director_agent_chat(name: str, req: DirectorChatReq) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    profile = None
    if req.client_id:
        try:
            profile = style_learner.get_profile(req.client_id)
        except FileNotFoundError:
            profile = None
    tpl_names = [t["name"] for t in fusion_engine.list_templates()]
    drx_names = [d["name"] if isinstance(d, dict) else str(d) for d in grade_engine.list_drx_grades()]
    try:
        return DirectorAgent.chat(
            proj_dir,
            req.message,
            client_profile=profile,
            current_config=req.current_config,
            available_templates=tpl_names,
            available_drx=drx_names,
            resolve_state=bridge.get_live_state(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/projects/{name}/media/ingest")
def ingest_project_media(name: str, req: MediaIngestReq, sync: bool = False) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    folder = Path(req.folder_path).expanduser().resolve()
    if not folder.exists() or not folder.is_dir():
        raise HTTPException(status_code=400, detail=f"Media folder not found: {folder}")

    index = FootageIndex(proj_dir / "media_index")
    logger = ProjectLogger(proj_dir)

    if sync:
        try:
            res = index.ingest_folder(
                folder,
                recursive=req.recursive,
                max_workers=req.max_workers,
                generate_thumbs=req.generate_thumbs,
                generate_contact_sheets=req.generate_contact_sheets,
                scene_threshold=req.scene_threshold,
            )
            logger.log("media_ingest", status="completed", details={"sync": True, "total_files": res["total_files"]})
            return res
        except Exception as exc:
            logger.log("media_ingest", status="failed", details={"sync": True, "error": str(exc)})
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    tok = CancellationToken()
    job_holder: dict[str, str] = {}

    def _run_ingest() -> dict[str, Any]:
        def _progress(prog: dict[str, Any]) -> None:
            jid = job_holder.get("job_id")
            if jid:
                with _JOBS_LOCK:
                    if jid in _JOBS:
                        _JOBS[jid]["progress"] = prog

        return index.ingest_folder(
            folder,
            recursive=req.recursive,
            max_workers=req.max_workers,
            generate_thumbs=req.generate_thumbs,
            generate_contact_sheets=req.generate_contact_sheets,
            scene_threshold=req.scene_threshold,
            cancel_token=tok,
            progress_cb=_progress,
        )

    job = _submit_job(
        "media_ingest",
        _run_ingest,
        project_logger=logger,
        executor=_MEDIA_EXECUTOR,
        cancel_token=tok,
    )
    job_holder["job_id"] = job["job_id"]
    logger.log("media_ingest", status="queued", job_id=job["job_id"], details={"folder": str(folder)})
    return job


@app.get("/api/projects/{name}/media/search")
def search_project_media(
    name: str,
    q: str | None = None,
    media_kind: str | None = None,
    aspect_ratio: str | None = None,
    has_audio: bool | None = None,
    min_duration: float | None = None,
    max_duration: float | None = None,
    min_sharpness: float | None = None,
    exclude_flags: str | None = None,
    limit: int = 25,
) -> dict[str, Any]:
    slug = _safe_slug(name)
    index_dir = PROJECTS_DIR / slug / "media_index"
    if not (index_dir / "catalog.sqlite").exists():
        return {"name": slug, "count": 0, "results": []}
    index = FootageIndex(index_dir)
    excl = [f.strip() for f in (exclude_flags or "").split(",") if f.strip()]
    results = index.search(
        query=q,
        media_kind=media_kind,
        aspect_ratio=aspect_ratio,
        has_audio=has_audio,
        min_duration=min_duration,
        max_duration=max_duration,
        min_sharpness=min_sharpness,
        exclude_flags=excl or None,
        limit=limit,
    )
    return {"name": slug, "count": len(results), "results": results}


@app.get("/api/projects/{name}/media/report")
def get_project_media_report(name: str) -> dict[str, Any]:
    slug = _safe_slug(name)
    index_dir = PROJECTS_DIR / slug / "media_index"
    if not (index_dir / "catalog.sqlite").exists():
        return {"name": slug, "indexed": False, "total_assets": 0, "total_segments": 0}
    index = FootageIndex(index_dir)
    return {"name": slug, "indexed": True, **index.get_report()}


@app.post("/api/projects/{name}/creative/reference")
def analyze_project_reference(name: str, req: ReferenceAnalyzeReq) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    cache_dir = proj_dir / "creative" / "refs_cache"
    try:
        breakdown = ReferenceAnalyzer.analyze_reference_video(
            Path(req.video_path),
            cache_dir=cache_dir,
            scene_threshold=req.scene_threshold,
        )
        ProjectLogger(proj_dir).log(
            "reference_analyze",
            status="completed",
            details={"source": breakdown.source_name, "shots": breakdown.shot_count},
        )
        return {"success": True, "reference": breakdown.model_dump()}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/projects/{name}/creative/treatment")
def generate_project_treatment(name: str, req: CreativeTreatmentReq) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)

    profile = None
    if req.client_id:
        try:
            profile = style_learner.get_profile(req.client_id)
        except FileNotFoundError:
            profile = None

    index_dir = proj_dir / "media_index"
    footage_report = (
        FootageIndex(index_dir).get_report()
        if (index_dir / "catalog.sqlite").is_file()
        else None
    )

    # Load any previously analyzed reference breakdowns for this project
    pkg_existing = DirectorAgent.load_creative_package(proj_dir)
    refs = [
        ReferenceBreakdownSchema.model_validate(r)
        for r in (pkg_existing.get("references") or [])
    ]

    try:
        brief = DirectorAgent.build_creative_brief(
            req.brief,
            client_profile=profile,
            footage_report=footage_report,
        )
        treatment = DirectorAgent.generate_treatment(
            proj_dir,
            brief,
            footage_report=footage_report,
            reference_breakdowns=refs,
            client_profile=profile,
            use_ollama=req.use_ollama,
        )
        strategy = DirectorAgent.generate_editorial_strategy(
            proj_dir,
            brief,
            treatment,
            reference_breakdowns=refs,
        )
        ProjectLogger(proj_dir).log(
            "creative_treatment",
            status="completed",
            details={"working_title": treatment.working_title, "beats": len(strategy.beats)},
        )
        return {
            "success": True,
            "brief": brief.model_dump(),
            "treatment": treatment.model_dump(),
            "editorial_strategy": strategy.model_dump(),
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/projects/{name}/creative")
def get_project_creative(name: str) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    return {"name": slug, **DirectorAgent.load_creative_package(proj_dir)}


@app.post("/api/projects/{name}/creative/approve")
def approve_project_creative(name: str, req: CreativeApproveReq) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    if not proj_dir.exists():
        raise HTTPException(status_code=404, detail=f"Project '{slug}' not found.")
    res = DirectorAgent.approve_creative_package(
        proj_dir, approved=req.approved, feedback=req.feedback
    )
    ProjectLogger(proj_dir).log(
        "creative_approval",
        status=res["approval_status"],
        details={"feedback": req.feedback},
    )
    return {"success": True, **res}


@app.post("/api/projects/{name}/editorial/plan")
def generate_editorial_plan(name: str, req: EditorialPlanReq) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    index_dir = proj_dir / "media_index"
    if not (index_dir / "catalog.sqlite").is_file():
        raise HTTPException(status_code=400, detail="No indexed footage found. Run media ingest first.")

    pkg = DirectorAgent.load_creative_package(proj_dir)
    if not pkg.get("editorial_strategy"):
        raise HTTPException(status_code=400, detail="No editorial strategy found. Generate creative treatment first.")

    strategy = EditorialStrategySchema.model_validate(pkg["editorial_strategy"])
    brief = CreativeBriefSchema.model_validate(pkg["brief"]) if pkg.get("brief") else None
    index = FootageIndex(index_dir)

    res = EditorialDirector.build_edit_plan(
        proj_dir,
        index,
        strategy,
        brief=brief,
        timeline_name=req.timeline_name,
        target_bin=req.target_bin,
        music_path=req.music_path,
        snap_to_beat=req.snap_to_beat,
        fps=req.fps,
    )
    ProjectLogger(proj_dir).log(
        "editorial_plan",
        status="completed" if res["validation"]["valid"] else "invalid",
        details={"shots": res["validation"]["shot_count"], "overall_score": res["quality_report"]["overall_score"]},
    )
    return {"success": res["validation"]["valid"], **res}


@app.post("/api/projects/{name}/render/evaluate")
def evaluate_project_render(name: str, req: RenderEvaluateReq) -> dict[str, Any]:
    slug = _safe_slug(name)
    proj_dir = PROJECTS_DIR / slug
    qc_dir = proj_dir / "renders" / "qc"
    try:
        report = RenderEvaluator.evaluate_render(
            Path(req.render_path),
            out_dir=qc_dir,
            expected_duration_sec=req.expected_duration_sec,
            expected_aspect_ratio=req.expected_aspect_ratio,
            target_lufs=req.target_lufs,
            expect_audio=req.expect_audio,
            revision_cycle=req.revision_cycle,
        )
        ProjectLogger(proj_dir).log(
            "render_evaluate",
            status="passed" if report["passed"] else "issues_found",
            details={
                "errors": report["objective_error_count"],
                "warnings": report["warning_count"],
                "cycle": req.revision_cycle,
            },
        )
        return {"success": True, "report": report}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/resolve/backup")
def backup_timeline() -> dict[str, Any]:
    try:
        return bridge.backup_active_timeline()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/resolve/execute")
def execute_in_resolve(req: ExecuteReq, sync: bool = False) -> dict[str, Any]:
    proj_slug = _safe_slug(req.project_name or req.config.get("name") or "default-session")
    logger = ProjectLogger(PROJECTS_DIR / proj_slug)
    if sync:
        try:
            res = _run_execute_pipeline(req, proj_slug)
            logger.log("resolve_execute", status="completed", details={"sync": True})
            return res
        except Exception as exc:
            logger.log("resolve_execute", status="failed", details={"error": str(exc), "sync": True})
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    job = _submit_job("resolve_execute", _run_execute_pipeline, req, proj_slug, project_logger=logger)
    logger.log("resolve_execute", status="queued", job_id=job.get("job_id"), details={"sync": False})
    return job


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.server:app", host="127.0.0.1", port=8765, reload=False)
