# CommuniLab Embedding Automation Service

This branch contains only the code and seed datasets required to run the embedding automation dashboard/pipeline that produces FAISS indexes and CSV exports for the CommuniLab backend.

## Contents
- `app.py`, `templates/`: Flask dashboard that lets you upload resumes/evaluations, trigger the automation pipeline, and download outputs.
- `automation_pipeline/`: Step 1-4 scripts for Word→PDF, resume extraction, evaluation merge, chunking/embedding, incremental FAISS updates, plus watcher/rename utilities.
- `requirements.txt`, `Dockerfile`: containerized runtime (Python 3.10 + Gunicorn) identical to the EC2 deployment.
- `env.list`: sample environment variables (override in production via secrets manager or `.env`).
- CSV/JSON outputs (`translator_19_resume_eval_merged.csv`, `interpreter_chunks.csv`, `interpreters.csv`, `interpreters.json`, `industry_project_medians.json`, etc.) that the backend consumes, so a fresh checkout already exposes the data files.
- Empty runtime directories (`resume/`, `pdf_docs/`, etc.) prepared with `.gitkeep` so uploads and pipeline outputs land in the expected structure.

The LibreOffice binaries that Step 1 requires are not committed (≈700 MB). Install LibreOffice separately or copy the existing `libreoffice_local/` directory from the EC2 instance before running Step 1.

## Usage
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
FLASK_SECRET_KEY=dev python app.py  # local testing
# or build + run the container
docker build -t communilab-pipeline .
docker run -d --restart unless-stopped --env-file env.list -p 8001:8001 -v $(pwd):/app communilab-pipeline
```

To kick off the automation manually:
```bash
python automation_pipeline/run_pipeline.py --faiss-dir faiss_ollama_index --run-word-stage --word-dir resume --word-pdf-dir pdf_docs
```
Ensure `INFERENCE_PROFILE_ARN`, `OLLAMA_HOST`, and AWS credentials are configured so Bedrock + Ollama requests succeed.

Resume uploads can optionally be mirrored to S3 by setting these environment variables (already included in `env.list`):

- `UPLOAD_S3_BUCKET`: target bucket, e.g. `resume-samples-commuilab-2025`
- `UPLOAD_S3_PREFIX`: optional prefix such as `resumes/`

The Flask service saves every uploaded PDF/Word file locally (under `resume/`) and, when these variables are set, also uploads the same file to the configured S3 location for long-term retention.

Pipeline artifacts can also be synced to S3 automatically after Step 4 finishes. Set these variables so `run_pipeline.py` pushes `translator_19...csv`, `interpreter_chunks.csv`, `interpreters.csv`, `interpreters.json`, `industry_project_medians.json`, and the entire `faiss_ollama_index/` directory to timestamped prefixes:

- `ARTIFACT_S3_BUCKET`: e.g. `communilab-artifacts-2025`
- `ARTIFACT_S3_PREFIX`: optional base prefix such as `snapshots`
