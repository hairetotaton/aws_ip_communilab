# CommuniLab Embedding Automation Service

This branch contains only the code and seed datasets required to run the embedding automation dashboard/pipeline that produces FAISS indexes and CSV exports for the CommuniLab backend.

## Contents
- `app.py`, `templates/`: Flask dashboard that lets you upload resumes/evaluations, trigger the automation pipeline, and download outputs.
- `automation_pipeline/`: Step 1-4 scripts for Word→PDF, resume extraction, evaluation merge, chunking/embedding, incremental FAISS updates, plus watcher/rename utilities.
- `requirements.txt`, `Dockerfile`: containerized runtime (Python 3.10 + Gunicorn) identical to the EC2 deployment.
- `env.list`: sample environment variables (override in production via secrets manager or `.env`).
- CSV outputs (`translator_19_resume_eval_merged.csv`, `interpreter_chunks.csv`, etc.) that the backend consumes, so a fresh checkout already exposes the data files.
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
