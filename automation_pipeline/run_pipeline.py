#!/usr/bin/env python3
"""CLI orchestrator that runs all processing stages sequentially."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Tuple

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from change_detector import (
    append_pending_ids,
    compute_talent_signatures,
    diff_signatures,
    load_signatures,
    save_signatures,
    write_pending_ids,
)
from ssm_sync import trigger_ssm_sync

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent
CACHE_DIR = ROOT_DIR / ".cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
CHUNK_SNAPSHOT_PATH = CACHE_DIR / "chunk_hashes.json"
PENDING_FILE = CACHE_DIR / "pending_updates.json"
FAISS_INDEX_FILENAME = "index.faiss"


def resolve_path(path_str: str) -> Path:
    path = Path(path_str)
    if path.is_absolute():
        return path
    return ROOT_DIR / path


def _relative_key(path: Path) -> str:
    try:
        rel = path.relative_to(ROOT_DIR)
    except ValueError:
        rel = path.name
    return rel.as_posix()


def upload_artifacts_to_s3(
    bucket: str,
    env_prefix: str,
    categories: Iterable[Tuple[str, Iterable[Path]]],
    directory_categories: Iterable[Tuple[str, Iterable[Path]]],
) -> tuple[str, int]:
    client = boto3.client("s3")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    env_prefix = (env_prefix or "").strip().strip("/")
    def _base(cat: str) -> str:
        if env_prefix:
            return f"{env_prefix}/{cat}/{timestamp}"
        return f"{cat}/{timestamp}"
    uploaded = 0

    def _upload_file(file_path: Path, key_suffix: str, cat_prefix: str) -> None:
        nonlocal uploaded
        key = f"{cat_prefix}/{key_suffix}"
        try:
            print(f"Uploading {file_path} -> s3://{bucket}/{key}")
            client.upload_file(str(file_path), bucket, key)
            uploaded += 1
        except (BotoCoreError, ClientError) as exc:
            print(f"Failed to upload {file_path}: {exc}")

    for category, file_list in categories:
        base_prefix = _base(category)
        for file_path in file_list:
            if not file_path.exists():
                print(f"Skipping missing artifact: {file_path}")
                continue
            _upload_file(file_path, file_path.name, base_prefix)

    for category, dirs in directory_categories:
        base_prefix = _base(category)
        for directory in dirs:
            if not directory.exists():
                print(f"Skipping missing directory artifact: {directory}")
                continue
            for file_path in directory.rglob("*"):
                if file_path.is_file():
                    rel_key = file_path.relative_to(directory.parent).as_posix()
                    _upload_file(file_path, rel_key, base_prefix)

    if uploaded:
        print(f"Uploaded {uploaded} artifact files to s3://{bucket}/{env_prefix or ''}")
    else:
        print("No artifacts were uploaded to S3.")
    return timestamp, uploaded


def detect_changed_talents(chunk_csv: Path) -> set[str]:
    new_signatures = compute_talent_signatures(chunk_csv)
    previous = load_signatures(CHUNK_SNAPSHOT_PATH)
    changed = diff_signatures(previous, new_signatures)
    save_signatures(CHUNK_SNAPSHOT_PATH, new_signatures)
    return changed


def record_chunk_snapshot(chunk_csv: Path) -> None:
    signatures = compute_talent_signatures(chunk_csv)
    save_signatures(CHUNK_SNAPSHOT_PATH, signatures)


def run_step(name: str, cmd: list[str]) -> None:
    print(f"\n=== {name} ===")
    print("Command:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the document processing pipeline")
    parser.add_argument("--word-dir", default=None, help="Optional Word directory for conversion")
    parser.add_argument("--word-pdf-dir", default="pdf_docs", help="Destination for converted PDFs")
    parser.add_argument("--run-word-stage", action="store_true", help="Force standalone Word->PDF stage")
    parser.add_argument("--page-count-json", default=None)
    parser.add_argument("--resume-dir", default="resume")
    parser.add_argument("--resume-images-dir", default="resume_images")
    parser.add_argument("--resume-csv", default="resume_data.csv")
    parser.add_argument("--feedback-csv", default="evaluation_Evaluation_Table_Details.csv")
    parser.add_argument("--profile-csv", default="evaluation_Interpreter_Profile_Table_Data.csv")
    parser.add_argument("--profile-merged-csv", default="profile_eval_merged_4add.csv")
    parser.add_argument("--resume13-csv", default="resume_13_csv.csv")
    parser.add_argument("--existing-merged-csv", default="translator_6_resume_eval_merged.csv")
    parser.add_argument("--final-output-csv", default="translator_19_resume_eval_merged.csv")
    parser.add_argument("--resume-name-col", default="name")
    parser.add_argument("--eval-name-col", default="Name")
    parser.add_argument("--skip-final-merge", action="store_true", help="Only build profile/eval CSV")
    parser.add_argument("--skip-embedding-stage", action="store_true")
    parser.add_argument("--skip-faiss-build", action="store_true")
    parser.add_argument(
        "--full-faiss-rebuild",
        action="store_true",
        help="Force a full FAISS rebuild instead of incremental updates.",
    )
    parser.add_argument("--interpreter-source-csv", default=None, help="Optional override for chunking input")
    parser.add_argument("--chunk-output-csv", default="interpreter_chunks.csv")
    parser.add_argument("--interpreters-output-csv", default="interpreters.csv")
    parser.add_argument("--industry-median-json", default="industry_project_medians.json")
    parser.add_argument("--interpreters-json", default="interpreters.json")
    parser.add_argument("--chunk-size", type=int, default=30)
    parser.add_argument("--faiss-dir", default="faiss_ollama_index")
    parser.add_argument("--ollama-host", default=os.environ.get("OLLAMA_HOST", "http://54.80.195.41:11434"))
    parser.add_argument("--ollama-model", default=os.environ.get("OLLAMA_MODEL", "bge-m3"))
    parser.add_argument("--ollama-timeout", type=float, default=60.0)
    parser.add_argument("--ollama-max-retries", type=int, default=3)
    parser.add_argument("--artifact-s3-bucket", default=os.environ.get("ARTIFACT_S3_BUCKET"))
    parser.add_argument("--artifact-s3-prefix", default=os.environ.get("ARTIFACT_S3_PREFIX", ""))
    parser.add_argument("--ssm-instance-id", default=os.environ.get("SSM_SYNC_INSTANCE_ID"))
    parser.add_argument("--ssm-command-template", default=os.environ.get("SSM_SYNC_COMMAND"))
    parser.add_argument("--ssm-region", default=os.environ.get("SSM_SYNC_REGION"))
    parser.add_argument("--ssm-document-name", default=os.environ.get("SSM_SYNC_DOCUMENT", "AWS-RunShellScript"))
    parser.add_argument("--ssm-comment", default=os.environ.get("SSM_SYNC_COMMENT", "CommuniLab artifact sync"))
    parser.add_argument("--ssm-working-directory", default=os.environ.get("SSM_SYNC_WORKDIR"))
    parser.add_argument("--ssm-execution-timeout", type=int, default=None)
    parser.add_argument("--ssm-wait", action="store_true")
    parser.add_argument("--ssm-wait-timeout", type=float, default=float(os.environ.get("SSM_SYNC_WAIT_TIMEOUT", "600")))
    parser.add_argument("--ssm-poll-interval", type=float, default=float(os.environ.get("SSM_SYNC_POLL_INTERVAL", "5")))
    parser.add_argument("--ssm-timestamp", default=os.environ.get("SSM_SYNC_TIMESTAMP"))
    args = parser.parse_args()

    python = sys.executable

    if args.run_word_stage and args.word_dir:
        step1 = [
            python,
            str(SCRIPT_DIR / "step1_word_to_pdf.py"),
            "--input-dir",
            args.word_dir,
            "--output-dir",
            args.word_pdf_dir,
        ]
        if args.page_count_json:
            step1 += ["--page-count-json", args.page_count_json]
        run_step("Step 1: Word -> PDF", step1)

    resume_input_dir = args.resume_dir
    if args.word_dir and resume_input_dir == "resume":
        resume_input_dir = args.word_pdf_dir

    step2 = [
        python,
        str(SCRIPT_DIR / "step2_resume_csv.py"),
        "--input-dir",
        resume_input_dir,
        "--output-dir",
        args.resume_images_dir,
        "--csv-output",
        args.resume_csv,
    ]
    # Step 2 has its own Word->PDF helper, but if Step 1 already ran we only
    # need to point it at the converted directory instead of converting again.
    if args.word_dir and not args.run_word_stage:
        step2 += ["--word-dir", args.word_dir]
    if args.word_pdf_dir and args.word_dir:
        step2 += ["--word-pdf-dir", args.word_pdf_dir]
    run_step("Step 2: Resume PDFs -> CSV", step2)

    step3 = [
        python,
        str(SCRIPT_DIR / "step3_profile_eval_merge.py"),
        "--feedback-csv",
        args.feedback_csv,
        "--profile-csv",
        args.profile_csv,
        "--output-csv",
        args.profile_merged_csv,
        "--resume-csv",
        args.resume13_csv,
        "--existing-merged-csv",
        args.existing_merged_csv,
        "--final-output-csv",
        args.final_output_csv,
        "--resume-name-col",
        args.resume_name_col,
        "--eval-name-col",
        args.eval_name_col,
    ]
    if args.skip_final_merge:
        step3.append("--skip-final-merge")
    run_step("Step 3: Evaluation + resume merge", step3)

    if not args.skip_embedding_stage:
        source_csv = args.interpreter_source_csv or args.final_output_csv
        step4 = [
            python,
            str(SCRIPT_DIR / "step4_chunk_and_embed.py"),
            "--source-csv",
            source_csv,
            "--chunk-output",
            args.chunk_output_csv,
            "--interpreters-output",
            args.interpreters_output_csv,
            "--industry-median-json",
            args.industry_median_json,
            "--interpreters-json",
            args.interpreters_json,
            "--chunk-size",
            str(args.chunk_size),
            "--faiss-dir",
            args.faiss_dir,
            "--ollama-host",
            args.ollama_host,
            "--ollama-model",
            args.ollama_model,
            "--ollama-timeout",
            str(args.ollama_timeout),
            "--ollama-max-retries",
            str(args.ollama_max_retries),
        ]
        chunk_csv_path = Path(args.chunk_output_csv)
        if not chunk_csv_path.is_absolute():
            chunk_csv_path = (Path.cwd() / chunk_csv_path).resolve()
        faiss_index_path = Path(args.faiss_dir) / FAISS_INDEX_FILENAME

        def run_full_rebuild() -> None:
            run_step("Step 4: Interpreter chunking + embeddings", step4)
            record_chunk_snapshot(chunk_csv_path)
            write_pending_ids(PENDING_FILE, [])

        if args.skip_faiss_build:
            chunk_cmd = step4 + ["--skip-embeddings"]
            run_step("Step 4: Interpreter chunking (embeddings skipped)", chunk_cmd)
            record_chunk_snapshot(chunk_csv_path)
            print("FAISS build skipped via --skip-faiss-build. No embedding updates were performed.")
        elif args.full_faiss_rebuild:
            run_full_rebuild()
        else:
            chunk_cmd = step4 + ["--skip-embeddings"]
            run_step("Step 4: Interpreter chunking", chunk_cmd)
            changed_ids = detect_changed_talents(chunk_csv_path)
            pending_after = append_pending_ids(PENDING_FILE, changed_ids)
            if not faiss_index_path.exists():
                print("FAISS artifacts not found. Running full rebuild instead of incremental update.")
                run_full_rebuild()
            elif pending_after:
                incremental_cmd = [
                    python,
                    str(SCRIPT_DIR / "incremental_update.py"),
                    "--chunk-csv",
                    args.chunk_output_csv,
                    "--faiss-dir",
                    args.faiss_dir,
                    "--pending-file",
                    str(PENDING_FILE),
                ]
                run_step("Incremental FAISS update", incremental_cmd)
            else:
                print("No talent changes detected; FAISS index is already up to date.")

    upload_timestamp: str | None = None
    if args.artifact_s3_bucket and not args.skip_embedding_stage:
        try:
            structured_files = [
                resolve_path(args.final_output_csv),
                resolve_path(args.resume_csv),
                resolve_path(args.profile_merged_csv),
            ]
            filtering_files = [
                resolve_path(args.chunk_output_csv),
                resolve_path(args.interpreters_output_csv),
                resolve_path(args.interpreters_json),
                resolve_path(args.industry_median_json),
            ]
            directory_categories = [
                ("vector_index", [resolve_path(args.faiss_dir)]),
            ]
            category_files = [
                ("structured", [p for p in structured_files if p.exists()]),
                ("filtering", [p for p in filtering_files if p.exists()]),
                ("meta", [resolve_path("env.list")] if (ROOT_DIR / "env.list").exists() else []),
            ]
            upload_timestamp, _ = upload_artifacts_to_s3(
                bucket=args.artifact_s3_bucket,
                env_prefix=f"{args.artifact_s3_prefix or ''}/prod".strip("/"),
                categories=category_files,
                directory_categories=directory_categories,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"Artifact S3 upload failed: {exc}")

    command_template = args.ssm_command_template
    if args.ssm_instance_id and command_template:
        merge_timestamp = args.ssm_timestamp or upload_timestamp or ""
        try:
            rendered_command = command_template.format(timestamp=merge_timestamp)
        except KeyError as exc:
            raise SystemExit(f"Missing placeholder in SSM command template: {exc}") from exc

        print(f"Triggering SSM sync for instance {args.ssm_instance_id} ...")
        try:
            result = trigger_ssm_sync(
                instance_id=args.ssm_instance_id,
                command=rendered_command,
                document_name=args.ssm_document_name,
                comment=args.ssm_comment,
                region=args.ssm_region,
                working_directory=args.ssm_working_directory,
                execution_timeout=args.ssm_execution_timeout,
                wait=args.ssm_wait,
                wait_timeout=args.ssm_wait_timeout,
                poll_interval=args.ssm_poll_interval,
            )
            print(f"SSM command {result.command_id} dispatched with status {result.status}")
        except Exception as exc:  # noqa: BLE001
            print(f"Failed to invoke SSM sync: {exc}")

    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
