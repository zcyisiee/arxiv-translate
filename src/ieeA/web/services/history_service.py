"""History service for managing translation task history."""

import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional, List


@dataclass
class TaskSummary:
    """Summary of a translation task."""

    arxiv_id: str
    title: Optional[str]
    authors: Optional[List[str]]
    date: str  # ISO format timestamp from translation_log
    hq_mode: bool
    pdf_exists: bool
    output_path: str


@dataclass
class TaskDetail(TaskSummary):
    """Detailed information about a translation task."""

    abstract: Optional[str]
    arxiv_url: Optional[str]
    source_file: Optional[str]
    timing: Optional[dict]
    chunk_count: int
    batch_count: int
    skipped_count: int


class HistoryService:
    """Service for scanning and managing translation history."""

    def __init__(self, output_dir: Path):
        """Initialize history service.

        Args:
            output_dir: Base output directory containing translation tasks
        """
        self.output_dir = Path(output_dir)

    def _find_latest_log(self, task_dir: Path) -> Optional[Path]:
        """Find the most recent translation_log file in a task directory.

        Args:
            task_dir: Directory to search

        Returns:
            Path to latest log file, or None if not found
        """
        log_files = list(task_dir.glob("translation_log_*.json"))
        if not log_files:
            return None
        # Sort by filename (timestamp in name) descending
        log_files.sort(key=lambda p: p.name, reverse=True)
        return log_files[0]

    def _parse_log_file(self, log_path: Path) -> Optional[dict]:
        """Parse a translation log JSON file.

        Args:
            log_path: Path to the log file

        Returns:
            Parsed JSON data, or None if parsing fails
        """
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

    def _check_pdf_exists(self, task_dir: Path) -> bool:
        """Check if any PDF file exists in the task directory.

        Args:
            task_dir: Directory to check

        Returns:
            True if at least one PDF exists
        """
        return len(list(task_dir.glob("*.pdf"))) > 0

    def _load_paper_metadata(self, task_dir: Path) -> Optional[dict]:
        """Load paper_metadata.json if it exists.

        Args:
            task_dir: Directory to check

        Returns:
            Parsed metadata, or None if not found
        """
        metadata_path = task_dir / "paper_metadata.json"
        if metadata_path.exists():
            try:
                with open(metadata_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return None

    def scan_history(self) -> List[TaskSummary]:
        """Scan output directory for all translation tasks.

        Returns:
            List of TaskSummary objects sorted by date (newest first)
        """
        tasks = []

        if not self.output_dir.exists():
            return tasks

        for task_dir in self.output_dir.iterdir():
            if not task_dir.is_dir():
                continue

            arxiv_id = task_dir.name

            # Try to get metadata from translation_log
            log_path = self._find_latest_log(task_dir)
            log_data = self._parse_log_file(log_path) if log_path else None

            # Also check paper_metadata.json
            paper_metadata = self._load_paper_metadata(task_dir)

            # Extract fields with fallbacks
            if log_data:
                title = log_data.get("title")
                authors = log_data.get("authors")
                date = log_data.get("timestamp", "")
                hq_mode = log_data.get("hq_mode", False)
            elif paper_metadata:
                title = paper_metadata.get("title")
                authors = paper_metadata.get("authors")
                date = paper_metadata.get("timestamp", "")
                hq_mode = paper_metadata.get("hq_mode", False)
            else:
                # Minimal info from directory name only
                title = None
                authors = None
                date = ""
                hq_mode = False

            tasks.append(
                TaskSummary(
                    arxiv_id=arxiv_id,
                    title=title,
                    authors=authors,
                    date=date,
                    hq_mode=hq_mode,
                    pdf_exists=self._check_pdf_exists(task_dir),
                    output_path=str(task_dir),
                )
            )

        # Sort by date descending (newest first)
        tasks.sort(key=lambda t: t.date, reverse=True)
        return tasks

    def get_task_detail(self, arxiv_id: str) -> Optional[TaskDetail]:
        """Get detailed information about a specific task.

        Args:
            arxiv_id: The arXiv ID of the task

        Returns:
            TaskDetail object, or None if task not found
        """
        task_dir = self.output_dir / arxiv_id
        if not task_dir.exists() or not task_dir.is_dir():
            return None

        log_path = self._find_latest_log(task_dir)
        log_data = self._parse_log_file(log_path) if log_path else None
        paper_metadata = self._load_paper_metadata(task_dir)

        # Extract fields with fallbacks
        if log_data:
            title = log_data.get("title")
            authors = log_data.get("authors")
            date = log_data.get("timestamp", "")
            hq_mode = log_data.get("hq_mode", False)
            abstract = log_data.get("abstract")
            arxiv_url = log_data.get("arxiv_url")
            source_file = log_data.get("source_file")
            timing = log_data.get("timing")
            chunk_count = len(log_data.get("chunks", []))
            batch_count = len(log_data.get("batches", []))
            skipped_count = len(log_data.get("skipped", []))
        elif paper_metadata:
            title = paper_metadata.get("title")
            authors = paper_metadata.get("authors")
            date = paper_metadata.get("timestamp", "")
            hq_mode = paper_metadata.get("hq_mode", False)
            abstract = paper_metadata.get("abstract")
            arxiv_url = paper_metadata.get("arxiv_url")
            source_file = None
            timing = None
            chunk_count = 0
            batch_count = 0
            skipped_count = 0
        else:
            # Minimal info
            title = None
            authors = None
            date = ""
            hq_mode = False
            abstract = None
            arxiv_url = None
            source_file = None
            timing = None
            chunk_count = 0
            batch_count = 0
            skipped_count = 0

        return TaskDetail(
            arxiv_id=arxiv_id,
            title=title,
            authors=authors,
            date=date,
            hq_mode=hq_mode,
            pdf_exists=self._check_pdf_exists(task_dir),
            output_path=str(task_dir),
            abstract=abstract,
            arxiv_url=arxiv_url,
            source_file=source_file,
            timing=timing,
            chunk_count=chunk_count,
            batch_count=batch_count,
            skipped_count=skipped_count,
        )

    def delete_task(self, arxiv_id: str) -> bool:
        """Delete a translation task and its directory.

        Args:
            arxiv_id: The arXiv ID of the task to delete

        Returns:
            True if deletion succeeded, False if task not found
        """
        task_dir = self.output_dir / arxiv_id
        if not task_dir.exists() or not task_dir.is_dir():
            return False

        try:
            shutil.rmtree(task_dir)
            return True
        except OSError:
            return False
