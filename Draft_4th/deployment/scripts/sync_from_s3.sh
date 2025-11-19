#!/usr/bin/env bash
#
# Helper script intended to run on the recommendation-service host.
# Usage:
#   /opt/communi/bin/sync_from_s3.sh 20241007T091200Z
# The timestamp argument should match the folder suffix that run_pipeline.py
# uploads (i.e., snapshots/prod/<category>/<timestamp>/...).

set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <timestamp>" >&2
    exit 1
fi

TIMESTAMP="$1"
BUCKET="${ARTIFACT_S3_BUCKET:-communilab-artifacts-2025}"
BASE_PREFIX="${ARTIFACT_S3_PREFIX:-snapshots}/prod"

STRUCTURED_PREFIX="s3://${BUCKET}/${BASE_PREFIX}/structured/${TIMESTAMP}"
FILTERING_PREFIX="s3://${BUCKET}/${BASE_PREFIX}/filtering/${TIMESTAMP}"
VECTOR_PREFIX="s3://${BUCKET}/${BASE_PREFIX}/vector_index/${TIMESTAMP}"

DATA_DIR="${COMMUNI_DATA_DIR:-/home/ec2-user/communilab/Draft_4th/deployment/backend/api/data}"
VECTOR_DIR="${COMMUNI_VECTOR_DIR:-/home/ec2-user/communilab/Draft_4th/deployment/faiss_ollama_index}"
DOCKER_DIR="${COMMUNI_DOCKER_COMPOSE_DIR:-/home/ec2-user/communilab/Draft_4th/deployment}"
DOCKER_SERVICE="${COMMUNI_DOCKER_SERVICE:-backend}"

log() {
    printf '[sync_from_s3] %s\n' "$*" >&2
}

sync_prefix() {
    local src="$1"
    local dst="$2"
    log "aws s3 sync ${src} ${dst}"
    mkdir -p "${dst}"
    if ! aws s3 sync "${src}/" "${dst}/"; then
        log "ERROR: aws s3 sync failed for ${src}"
        exit 1
    fi
}

log "Starting sync for timestamp=${TIMESTAMP}"
sync_prefix "${STRUCTURED_PREFIX}" "${DATA_DIR}"
sync_prefix "${FILTERING_PREFIX}" "${DATA_DIR}"
sync_prefix "${VECTOR_PREFIX}" "${VECTOR_DIR}"

if [[ "${COMMUNI_RESTART_SERVICE:-1}" == "1" ]]; then
    if command -v docker >/dev/null 2>&1; then
        log "Restarting docker compose service ${DOCKER_SERVICE} (dir=${DOCKER_DIR})"
        if ! (cd "${DOCKER_DIR}" && docker compose restart "${DOCKER_SERVICE}"); then
            log "ERROR: docker compose restart failed"
            exit 1
        fi
    elif command -v systemctl >/dev/null 2>&1; then
        SERVICE_NAME="${COMMUNI_SERVICE_NAME:-communi-backend}"
        log "Restarting systemd service ${SERVICE_NAME}"
        systemctl restart "${SERVICE_NAME}"
    else
        log "Skipping restart (no docker/systemctl available)"
    fi
else
    log "Skipping restart (COMMUNI_RESTART_SERVICE=0)"
fi

log "Sync completed at $(date -Ins)"
