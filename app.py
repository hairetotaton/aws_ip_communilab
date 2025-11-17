#!/usr/bin/env python3
"""Flask dashboard + automation pipeline orchestrator."""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

ROOT = Path(__file__).resolve().parent
AUTOMATION_DIR = ROOT / "automation_pipeline"
RESUME_DIR = ROOT / "resume"
PDF_DIR = ROOT / "pdf_docs"
UPLOADS_DIR = ROOT / "uploads"
LOG_DIR = ROOT / "logs"
CACHE_DIR = ROOT / ".cache"
STATUS_FILE = CACHE_DIR / "pipeline_status.json"
EVENT_FILE = CACHE_DIR / "upload_events.json"
TALENT_CACHE_FILE = ROOT / "talents_cache.json"
PIPELINE_CMD = [
    "python3",
    str(AUTOMATION_DIR / "run_pipeline.py"),
    "--faiss-dir",
    "faiss_ollama_index",
    "--run-word-stage",
    "--word-dir",
    "resume",
    "--word-pdf-dir",
    "pdf_docs",
]
RENAME_CMD = [
    "python3",
    str(AUTOMATION_DIR / "rename_resumes.py"),
    "--dirs",
    "resume",
    "--mapping",
    "automation_pipeline/evaluation_Interpreter_Profile_Table_Data.csv:Name:Talent_ID:2",
    "--mapping",
    "translator_19_resume_eval_merged.csv:name:Talent_ID",
]

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "communi-lab-secret")
UPLOAD_S3_BUCKET = os.environ.get("UPLOAD_S3_BUCKET")
UPLOAD_S3_PREFIX = os.environ.get("UPLOAD_S3_PREFIX", "")
AWS_REGION = os.environ.get("AWS_DEFAULT_REGION")

RUN_LOCK = threading.Lock()
PIPELINE_THREAD: threading.Thread | None = None


@lru_cache(maxsize=1)
def get_s3_client():
    if not UPLOAD_S3_BUCKET:
        return None
    try:
        if AWS_REGION:
            return boto3.client("s3", region_name=AWS_REGION)
        return boto3.client("s3")
    except Exception as exc:  # noqa: BLE001
        print(f"Failed to init S3 client: {exc}")
        return None


def upload_file_to_s3(local_path: Path, filename: str) -> bool:
    """Upload a local resume file to the configured S3 bucket."""
    if not UPLOAD_S3_BUCKET:
        return False
    client = get_s3_client()
    if client is None:
        return False
    prefix = (UPLOAD_S3_PREFIX or "").strip()
    if prefix and not prefix.endswith("/"):
        prefix = f"{prefix}/"
    key = f"{prefix}{filename}" if prefix else filename
    try:
        client.upload_file(str(local_path), UPLOAD_S3_BUCKET, key)
        record_event(f"S3에 이력서 업로드 완료: {key}", "ok")
        return True
    except (BotoCoreError, ClientError) as exc:
        record_event(f"S3 업로드 실패 ({key}): {exc}", "fail")
        return False


def ensure_dirs() -> None:
    for path in (RESUME_DIR, PDF_DIR, UPLOADS_DIR, LOG_DIR, CACHE_DIR):
        path.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return default


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def record_event(message: str, state: str = "ok") -> None:
    events: List[Dict[str, str]] = load_json(EVENT_FILE, [])
    icon = {
        "ok": "check-circle",
        "fail": "x-circle",
        "pending": "hourglass-split",
    }.get(state, "info-circle")
    events.insert(
        0,
        {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "message": message,
            "state": state,
            "icon": icon,
            "label": state.capitalize(),
        },
    )
    events = events[:20]
    save_json(EVENT_FILE, events)


def update_status(state: str, trigger: str | None = None, log: str = "") -> None:
    status = load_json(
        STATUS_FILE,
        {
            "state": "idle",
            "last_run": None,
            "trigger": "",
            "log": "",
            "steps": [],
        },
    )
    status["state"] = state
    if trigger is not None:
        status["trigger"] = trigger
    if state in {"success", "failed"}:
        status["last_run"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if log:
        status["log"] = log
    save_json(STATUS_FILE, status)


def run_pipeline(trigger: str) -> None:
    if RUN_LOCK.locked():
        return
    with RUN_LOCK:
        update_status("running", trigger=trigger)
        record_event(f"Pipeline started ({trigger})", "pending")
        log_lines: List[str] = []
        process = subprocess.Popen(
            PIPELINE_CMD,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=str(ROOT),
        )
        assert process.stdout is not None
        for line in process.stdout:
            log_lines.append(line)
            if len(log_lines) > 200:
                log_lines.pop(0)
        return_code = process.wait()
        log_text = "".join(log_lines)
        if return_code == 0:
            update_status("success", log=log_text)
            record_event("Pipeline finished successfully", "ok")
        else:
            update_status("failed", log=log_text)
            record_event("Pipeline failed. Check logs.", "fail")


def launch_pipeline(trigger: str) -> None:
    global PIPELINE_THREAD
    if RUN_LOCK.locked():
        flash("Pipeline is already running.", "error")
        return
    PIPELINE_THREAD = threading.Thread(target=run_pipeline, args=(trigger,), daemon=True)
    PIPELINE_THREAD.start()
    flash("Pipeline started.", "success")


def rename_resumes() -> None:
    cmd = RENAME_CMD + ["--fallback-prefix", "TMP"]
    subprocess.run(cmd, check=True, cwd=str(ROOT))


def load_manual_talents() -> List[Dict[str, str]]:
    """Return manually added talents stored in the local cache."""
    data = load_json(TALENT_CACHE_FILE, [])
    if isinstance(data, dict):
        manual = data.get("manual", [])
    else:
        manual = data
    results: List[Dict[str, str]] = []
    for entry in manual:
        talent_id = str(
            entry.get("id")
            or entry.get("talent_id")
            or entry.get("Talent_ID")
            or ""
        ).strip()
        name = str(entry.get("name") or entry.get("Name") or "").strip()
        if talent_id and name:
            results.append({"id": talent_id, "name": name, "source": "manual"})
    return results


def save_manual_talents(records: List[Dict[str, str]]) -> None:
    payload = [{"id": r["id"], "name": r["name"]} for r in records if r.get("id") and r.get("name")]
    save_json(TALENT_CACHE_FILE, payload)


def get_talents() -> List[Dict[str, str]]:
    manual = load_manual_talents()
    try:
        import pandas as pd

        profile = pd.read_csv(
            AUTOMATION_DIR / "evaluation_Interpreter_Profile_Table_Data.csv",
            skiprows=2,
        )
        rows = [
            {"id": str(row["Talent_ID"]).strip(), "name": str(row["Name"]).strip(), "source": "profile"}
            for _, row in profile.iterrows()
            if str(row.get("Talent_ID", "")).startswith("TAL")
        ]
    except Exception:
        rows = [
            {"id": "TAL-001", "name": "김호숙", "source": "seed"},
            {"id": "TAL-002", "name": "김태호", "source": "seed"},
            {"id": "TAL-005", "name": "김인환", "source": "seed"},
            {"id": "TAL-006", "name": "김혜성", "source": "seed"},
        ]
    dedup: Dict[str, Dict[str, str]] = {}
    for row in rows:
        talent_id = str(row.get("id", "")).strip()
        name = str(row.get("name", "")).strip()
        if not talent_id or not name:
            continue
        dedup[talent_id.lower()] = {"id": talent_id, "name": name, "source": row.get("source", "profile")}
    for entry in manual:
        tid = entry.get("id", "").strip()
        name = entry.get("name", "").strip()
        if not tid or not name:
            continue
        dedup[tid.lower()] = entry
    return sorted(dedup.values(), key=lambda r: r["id"])


def build_status_context() -> Dict[str, Any]:
    data = load_json(
        STATUS_FILE,
        {
            "state": "idle",
            "last_run": None,
            "trigger": "",
            "log": "",
        },
    )
    state = data.get("state", "idle")
    steps = [
        {"label": "Step 1", "state": "complete"},
        {"label": "Step 2", "state": "complete"},
        {"label": "Step 3", "state": "complete"},
        {"label": "Step 4", "state": "complete"},
    ]
    if state == "running":
        steps[-1]["state"] = "running"
    elif state == "failed":
        steps[-1]["state"] = "fail"
    data["steps"] = steps
    return data


def get_outputs() -> List[Dict[str, str]]:
    """Return metadata for downloadable output files."""
    output_files = [
        "translator_19_resume_eval_merged.csv",
        "interpreter_chunks.csv",
        "interpreters.csv",
        "interpreters.json",
        "industry_project_medians.json",
        "faiss_ollama_index/manifest.json",
    ]
    results = []
    for f in output_files:
        path = ROOT / f
        if path.exists():
            results.append({"label": path.name if "/" not in f else f, "path": f})
    return results


@app.route("/")
def index():
    ensure_dirs()
    raw_outputs = get_outputs()
    talents = get_talents()
    manual_talents = [t for t in talents if t.get("source") == "manual"]
    events = load_json(EVENT_FILE, [])
    failure_events = [event for event in events if event.get("state") == "fail"]
    dashboard_stats = [
        {"label": "Talents", "value": len(talents)},
        {"label": "Manual Adds", "value": len(manual_talents)},
        {"label": "Outputs Ready", "value": len(raw_outputs)},
        {"label": "Open Issues", "value": len(failure_events)},
    ]
    context = {
        "talents": talents,
        "manual_talents": manual_talents,
        "status": build_status_context(),
        "events": events,
        "failure_events": failure_events,
        "dashboard_stats": dashboard_stats,
        "outputs": [
            {
                "label": o["label"],
                "href": url_for("download_file", filename=o["path"]),
            }
            for o in raw_outputs
        ],
    }
    return render_template("dashboard.html", **context)


@app.route("/download/<path:filename>")
def download_file(filename: str):
    """Safely download a file from the project root."""
    safe_path = Path(filename).resolve()
    # Prevent path traversal attacks
    if ROOT not in safe_path.parents:
        return "Not Found", 404
    
    if not safe_path.exists():
         return "Not Found", 404

    return send_file(safe_path, as_attachment=True)


@app.route("/upload/resume", methods=["POST"])
def upload_resume():
    ensure_dirs()
    talent_id = request.form.get("talent_id")
    resume_file = request.files.get("resume_file")
    if not talent_id or not resume_file:
        flash("Talent and resume file are required.", "error")
        return redirect(url_for("index"))
    filename = f"{talent_id}_{int(time.time())}_{resume_file.filename}"
    dest = RESUME_DIR / filename
    resume_file.save(dest)
    upload_file_to_s3(dest, filename)
    record_event(f"Uploaded resume for {talent_id}", "ok")
    try:
        rename_resumes()
    except subprocess.CalledProcessError as exc:
        flash(f"Rename step failed: {exc}", "error")
    launch_pipeline(f"Resume upload ({talent_id})")
    return redirect(url_for("index"))


@app.route("/upload/evaluation", methods=["POST"])
def upload_evaluation():
    ensure_dirs()
    feedback = request.files.get("feedback_csv")
    profile = request.files.get("profile_csv")
    if not feedback or not profile:
        flash("Both evaluation CSV files are required.", "error")
        return redirect(url_for("index"))
    feedback.save(AUTOMATION_DIR / "evaluation_Evaluation_Table_Details.csv")
    profile.save(AUTOMATION_DIR / "evaluation_Interpreter_Profile_Table_Data.csv")
    record_event("Uploaded evaluation CSVs", "ok")
    launch_pipeline("Evaluation CSV upload")
    return redirect(url_for("index"))


@app.route("/talents/add", methods=["POST"])
def add_talent():
    talent_id = (request.form.get("new_talent_id") or "").strip()
    name = (request.form.get("new_talent_name") or "").strip()
    if not talent_id or not name:
        flash("Talent ID와 이름을 모두 입력해주세요.", "error")
        return redirect(url_for("index"))

    normalized_id = talent_id.upper()
    normalized_name = " ".join(name.split())
    existing_ids = {t["id"].lower() for t in get_talents()}
    if normalized_id.lower() in existing_ids:
        flash(f"{normalized_id}는 이미 존재합니다.", "error")
        return redirect(url_for("index"))

    manual = load_manual_talents()
    manual.append({"id": normalized_id, "name": normalized_name, "source": "manual"})
    save_manual_talents(manual)
    record_event(f"New interpreter added: {normalized_id} ({normalized_name})", "ok")
    flash(f"{normalized_id} ({normalized_name}) 추가 완료.", "success")
    return redirect(url_for("index"))


@app.route("/pipeline/run", methods=["POST"])
def run_pipeline_now():
    launch_pipeline("Manual trigger")
    return redirect(url_for("index"))


@app.route("/logs")
def view_logs():
    status = load_json(STATUS_FILE, {})
    log_text = status.get("log", "No logs yet.")
    path = CACHE_DIR / "last_pipeline.log"
    path.write_text(log_text or "")
    return send_file(
        path,
        mimetype="text/plain",
        as_attachment=True,
        download_name="pipeline.log",
    )


ensure_dirs()  # guarantee required dirs exist when imported by gunicorn


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), debug=True)
