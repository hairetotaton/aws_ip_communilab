#!/usr/bin/env bash
#
# Helper script intended to run on the recommendation-service host.
# Usage:
#   /opt/communi/bin/sync_from_s3.sh 20241007T091200Z
# The timestamp argument should match the folder suffix that run_pipeline.py
# uploads (i.e., snapshots/prod/<category>/<timestamp>/...).

set -euo pipefail

TIMESTAMP="${1:-latest}"
BUCKET="${ARTIFACT_S3_BUCKET:-communilab-artifacts-2025}"
BASE_PREFIX="${ARTIFACT_S3_PREFIX:-snapshots}/prod"

STRUCTURED_PREFIX="s3://${BUCKET}/${BASE_PREFIX}/structured/${TIMESTAMP}"
FILTERING_PREFIX="s3://${BUCKET}/${BASE_PREFIX}/filtering/${TIMESTAMP}"
VECTOR_PREFIX="s3://${BUCKET}/${BASE_PREFIX}/vector_index/${TIMESTAMP}"

DATA_DIR="${COMMUNI_DATA_DIR:-/app/backend/api/data}"
VECTOR_DIR="${COMMUNI_VECTOR_DIR:-/app/backend/api/python/faiss_ollama_index}"

log() {
    printf '[sync_from_s3] %s\n' "$*" >&2
}

sync_prefix() {
    local src="$1"
    local dst="$2"
    log "aws s3 sync ${src} ${dst}"
    aws s3 sync "${src}/" "${dst}/"
}

log "Starting sync for timestamp=${TIMESTAMP}"
sync_prefix "${STRUCTURED_PREFIX}" "${DATA_DIR}"
sync_prefix "${FILTERING_PREFIX}" "${DATA_DIR}"
sync_prefix "${VECTOR_PREFIX}" "${VECTOR_DIR}"

if command -v systemctl >/dev/null 2>&1 && [[ "${COMMUNI_RESTART_SERVICE:-1}" == "1" ]]; then
    SERVICE_NAME="${COMMUNI_SERVICE_NAME:-communi-backend}"
    log "Restarting service ${SERVICE_NAME}"
    systemctl restart "${SERVICE_NAME}"
else
    log "Skipping service restart (COMMUNI_RESTART_SERVICE set to 0 or systemctl missing)"
fi

log "Sync completed at $(date -Ins)"
