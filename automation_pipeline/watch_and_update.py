#!/usr/bin/env python3
"""Watch resume-related directories and rerun the pipeline automatically."""

from __future__ import annotations

import argparse
import logging
import shlex
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Iterable, Sequence

try:
    from watchdog.events import FileSystemEvent, FileSystemEventHandler
    from watchdog.observers import Observer
except ImportError as exc:  # pragma: no cover - dependency hint
    raise SystemExit(
        "watchdog is required for watch_and_update.py. Install it via 'pip install watchdog'."
    ) from exc

ROOT = Path(__file__).resolve().parent.parent
RUN_PIPELINE = ROOT / "automation_pipeline" / "run_pipeline.py"


class PipelineScheduler:
    """Debounces file events and runs the pipeline command."""

    def __init__(self, command: Sequence[str], settle_seconds: float, min_interval: float, workdir: Path) -> None:
        self.command = list(command)
        self.settle_seconds = settle_seconds
        self.min_interval = min_interval
        self.workdir = workdir
        self._lock = threading.Lock()
        self._last_event = 0.0
        self._last_run = 0.0
        self._running = False
        self._stop = threading.Event()
        self._worker = threading.Thread(target=self._loop, daemon=True)
        self._worker.start()

    def notify(self, path: Path) -> None:
        now = time.time()
        with self._lock:
            self._last_event = now
        logging.info("Change detected: %s", path)

    def stop(self) -> None:
        self._stop.set()
        self._worker.join()

    def _loop(self) -> None:
        while not self._stop.is_set():
            time.sleep(0.5)
            with self._lock:
                last_event = self._last_event
                last_run = self._last_run
                running = self._running
            if last_event == 0:
                continue
            since_event = time.time() - last_event
            if since_event < self.settle_seconds:
                continue
            if running:
                continue
            if last_run and (time.time() - last_run) < self.min_interval:
                continue
            with self._lock:
                if self._running:
                    continue
                self._running = True
                self._last_event = 0.0
            try:
                self._run_once()
            finally:
                with self._lock:
                    self._running = False
                    self._last_run = time.time()

    def _run_once(self) -> None:
        cmd_display = " ".join(shlex.quote(part) for part in self.command)
        logging.info("Running pipeline command: %s", cmd_display)
        start = time.time()
        try:
            subprocess.run(self.command, cwd=self.workdir, check=True)
        except subprocess.CalledProcessError as exc:
            logging.error("Pipeline command failed with exit code %s", exc.returncode)
        else:
            logging.info("Pipeline completed in %.1fs", time.time() - start)


class ResumeEventHandler(FileSystemEventHandler):
    def __init__(self, scheduler: PipelineScheduler, extensions: set[str]) -> None:
        super().__init__()
        self.scheduler = scheduler
        self.extensions = extensions

    def on_any_event(self, event: FileSystemEvent) -> None:  # noqa: D401
        if event.is_directory:
            return
        candidate = getattr(event, "dest_path", None) or event.src_path
        path = Path(candidate)
        if self.extensions and path.suffix.lower() not in self.extensions:
            return
        self.scheduler.notify(path)


def parse_ext_list(value: str | None) -> set[str]:
    if not value:
        return set()
    return {item.strip().lower() if item.strip().startswith(".") else f".{item.strip().lower()}" for item in value.split(",") if item.strip()}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Watch directories and rerun the pipeline (including vector index build)")
    parser.add_argument(
        "--watch",
        action="append",
        help="Directory to watch. Defaults to resume/, word_docs/, and structured/ if not provided.",
    )
    parser.add_argument(
        "--extensions",
        default=".pdf,.doc,.docx,.csv,.json",
        help="Comma-separated list of file extensions that trigger the pipeline.",
    )
    parser.add_argument("--settle-seconds", type=float, default=15.0, help="Idle time before a run starts.")
    parser.add_argument("--min-interval", type=float, default=120.0, help="Minimum seconds between runs.")
    parser.add_argument(
        "--command",
        default=None,
        help="Custom pipeline command. Defaults to 'python automation_pipeline/run_pipeline.py'.",
    )
    parser.add_argument(
        "--pipeline-arg",
        action="append",
        default=[],
        help="Extra argument appended to the pipeline command (can be repeated).",
    )
    parser.add_argument("--log-file", default=None, help="Optional path to append watcher logs.")
    return parser.parse_args()


def build_command(args: argparse.Namespace) -> Sequence[str]:
    if args.command:
        parts = shlex.split(args.command)
    else:
        parts = [sys.executable, str(RUN_PIPELINE)]
    return parts + list(args.pipeline_arg)


def resolve_watch_paths(paths: Iterable[str] | None) -> list[Path]:
    resolved: list[Path] = []
    defaults = [ROOT / "resume", ROOT / "word_docs", ROOT / "structured"]
    candidates = list(paths) if paths else []
    if not candidates:
        resolved = defaults
    else:
        for item in candidates:
            resolved.append((ROOT / item).resolve())
    for path in resolved:
        path.mkdir(parents=True, exist_ok=True)
    return resolved


def configure_logging(log_file: str | None) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=handlers,
    )


def main() -> None:
    args = parse_args()
    configure_logging(args.log_file)
    command = build_command(args)
    extensions = parse_ext_list(args.extensions)
    watch_paths = resolve_watch_paths(args.watch)

    logging.info("Watching directories: %s", ", ".join(str(path) for path in watch_paths))
    logging.info("Trigger extensions: %s", ", ".join(sorted(extensions)) if extensions else "<all>")

    scheduler = PipelineScheduler(command, args.settle_seconds, args.min_interval, ROOT)
    handler = ResumeEventHandler(scheduler, extensions)
    observer = Observer()
    for path in watch_paths:
        observer.schedule(handler, str(path), recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("Stopping watcher...")
    finally:
        observer.stop()
        observer.join()
        scheduler.stop()


if __name__ == "__main__":
    main()
