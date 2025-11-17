#!/usr/bin/env python3
"""CLI orchestrator that runs all processing stages sequentially."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from change_detector import (
    append_pending_ids,
    compute_talent_signatures,
    diff_signatures,
    load_signatures,
    save_signatures,
    write_pending_ids,
)

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent
CACHE_DIR = ROOT_DIR / ".cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
CHUNK_SNAPSHOT_PATH = CACHE_DIR / "chunk_hashes.json"
PENDING_FILE = CACHE_DIR / "pending_updates.json"
FAISS_INDEX_FILENAME = "index.faiss"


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
    parser.add_argument("--chunk-size", type=int, default=30)
    parser.add_argument("--faiss-dir", default="faiss_ollama_index")
    parser.add_argument("--ollama-host", default=os.environ.get("OLLAMA_HOST", "http://54.80.195.41:11434"))
    parser.add_argument("--ollama-model", default=os.environ.get("OLLAMA_MODEL", "bge-m3"))
    parser.add_argument("--ollama-timeout", type=float, default=60.0)
    parser.add_argument("--ollama-max-retries", type=int, default=3)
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

    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
