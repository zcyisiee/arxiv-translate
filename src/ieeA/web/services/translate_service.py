"""Translation service - encapsulates the translation pipeline for web API."""

import asyncio
import json
import re
import threading
import uuid
from pathlib import Path
from typing import Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

from ieeA.downloader import ArxivDownloader
from ieeA.parser import LaTeXParser
from ieeA.translator.pipeline import TranslationPipeline
from ieeA.translator import get_sdk_client
from ieeA.compiler import LaTeXCompiler
from ieeA.rules.config import load_config
from ieeA.rules.glossary import load_glossary
from ieeA.rules.examples import load_examples
from ieeA.translator.logger import TranslationLogger


class TaskState(str, Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    PARSING = "parsing"
    TRANSLATING = "translating"
    COMPILING = "compiling"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class TranslationTask:
    task_id: str
    arxiv_id: str
    arxiv_url: str
    status: TaskState = TaskState.PENDING
    progress: float = 0.0
    error: Optional[str] = None
    output_path: Optional[str] = None
    high_quality: bool = False
    model: Optional[str] = None


class TranslateService:
    _instance: Optional["TranslateService"] = None
    _lock = threading.Lock()

    def __new__(cls, output_dir: Path = Path("output")):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, output_dir: Path = Path("output")):
        if self._initialized:
            return
        self.output_dir = Path(output_dir)
        self._current_task: Optional[TranslationTask] = None
        self._task_lock = threading.Lock()
        self._initialized = True

    @staticmethod
    def extract_arxiv_id(arxiv_url: str) -> str:
        patterns = [
            r"arxiv\.org/abs/([0-9]+\.[0-9]+(?:v\d+)?)",
            r"arxiv\.org/pdf/([0-9]+\.[0-9]+(?:v\d+)?)",
            r"^([0-9]+\.[0-9]+(?:v\d+)?)$",
            r"arxiv:([0-9]+\.[0-9]+(?:v\d+)?)",
        ]
        for pattern in patterns:
            match = re.search(pattern, arxiv_url)
            if match:
                arxiv_id = match.group(1)
                if arxiv_id.endswith(".pdf"):
                    arxiv_id = arxiv_id[:-4]
                return arxiv_id.split("v")[0]
        raise ValueError(f"Cannot extract arXiv ID from: {arxiv_url}")

    def check_existing(self, arxiv_url: str) -> dict:
        try:
            arxiv_id = self.extract_arxiv_id(arxiv_url)
        except ValueError as e:
            return {
                "exists": False,
                "arxiv_id": "",
                "pdf_path": None,
                "metadata": None,
                "error": str(e),
            }

        task_dir = self.output_dir / arxiv_id
        if not task_dir.exists():
            return {
                "exists": False,
                "arxiv_id": arxiv_id,
                "pdf_path": None,
                "metadata": None,
            }

        pdf_files = list(task_dir.glob("*.pdf"))
        pdf_path = str(pdf_files[0]) if pdf_files else None

        log_files = sorted(
            task_dir.glob("translation_log_*.json"), key=lambda p: p.name, reverse=True
        )
        metadata = None
        if log_files:
            try:
                with open(log_files[0], "r", encoding="utf-8") as f:
                    metadata = json.load(f)
            except (json.JSONDecodeError, IOError):
                pass

        return {
            "exists": pdf_path is not None or len(log_files) > 0,
            "arxiv_id": arxiv_id,
            "pdf_path": pdf_path,
            "metadata": metadata,
        }

    def start_translation(
        self, arxiv_url: str, high_quality: bool = False, model: Optional[str] = None
    ) -> dict:
        with self._task_lock:
            if self._current_task and self._current_task.status not in (
                TaskState.COMPLETED,
                TaskState.FAILED,
            ):
                return {
                    "error": "A translation task is already running",
                    "current_task_id": self._current_task.task_id,
                    "current_arxiv_id": self._current_task.arxiv_id,
                }

            try:
                arxiv_id = self.extract_arxiv_id(arxiv_url)
            except ValueError as e:
                return {"error": str(e)}

            task_id = str(uuid.uuid4())[:8]
            task = TranslationTask(
                task_id=task_id,
                arxiv_id=arxiv_id,
                arxiv_url=arxiv_url,
                high_quality=high_quality,
                model=model,
            )
            self._current_task = task

        thread = threading.Thread(
            target=self._run_translation, args=(task,), daemon=True
        )
        thread.start()

        return {
            "task_id": task_id,
            "arxiv_id": arxiv_id,
            "status": task.status.value,
        }

    def get_task_status(self, task_id: str) -> Optional[dict]:
        with self._task_lock:
            if not self._current_task or self._current_task.task_id != task_id:
                return None
            task = self._current_task
            return {
                "task_id": task.task_id,
                "arxiv_id": task.arxiv_id,
                "status": task.status.value,
                "progress": task.progress,
                "error": task.error,
                "output_path": task.output_path,
            }

    def _run_translation(self, task: TranslationTask):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._translate_async(task))
        except Exception as e:
            task.status = TaskState.FAILED
            task.error = str(e)
        finally:
            loop.close()

    async def _translate_async(self, task: TranslationTask):
        config = load_config()

        try:
            task.status = TaskState.DOWNLOADING
            downloader = ArxivDownloader()
            download_result = downloader.download(task.arxiv_url, self.output_dir)
            task.output_path = str(self.output_dir / download_result.arxiv_id)

            task.status = TaskState.PARSING
            parser = LaTeXParser(
                extra_protected_envs=config.parser.extra_protected_environments,
                font_config=config.fonts,
            )
            doc = parser.parse_file(str(download_result.main_tex))

            task.status = TaskState.TRANSLATING
            translation_logger = TranslationLogger(
                output_dir=self.output_dir / download_result.arxiv_id,
                verbose=False,
                hq_mode=task.high_quality,
            )
            translation_logger.set_source_file(str(download_result.main_tex))
            translation_logger.start_timing()

            glossary = load_glossary()
            model_name = task.model or config.llm.get_model()
            provider = get_sdk_client(
                config.llm.sdk,
                model=model_name,
                key=config.llm.key,
                endpoint=config.llm.endpoint,
                logger=translation_logger,
                temperature=config.llm.temperature,
            )

            abstract_text = None
            examples = []
            if task.high_quality:
                abstract_text = getattr(doc, "abstract", "") or ""
                examples_path = getattr(config.translation, "examples_path", None)
                examples = (
                    load_examples(examples_path) if examples_path else load_examples()
                )

            pipeline = TranslationPipeline(
                provider=provider,
                glossary=glossary,
                state_file=self.output_dir
                / download_result.arxiv_id
                / "translation_state.json",
                few_shot_examples=examples,
                abstract_context=abstract_text,
                custom_system_prompt=config.translation.custom_system_prompt,
                logger=translation_logger,
                batch_short_threshold=config.translation.batch_short_threshold,
                batch_max_chars=config.translation.batch_max_chars,
            )

            chunk_data = [{"chunk_id": c.id, "content": c.content} for c in doc.chunks]
            total_chunks = len(chunk_data)

            def update_progress(completed: int, total: int):
                task.progress = (completed / total * 0.7) if total > 0 else 0

            translated_chunks = await pipeline.translate_document(
                chunks=chunk_data,
                context="Academic Paper",
                max_concurrent=50,
                progress_callback=update_progress,
            )

            results = [tc.model_dump() for tc in translated_chunks]
            translated_map = {r["chunk_id"]: r["translation"] for r in results}
            translated_tex = doc.reconstruct(translated_map)

            out_file = download_result.main_tex.parent / "main_translated.tex"
            out_file.write_text(translated_tex, encoding="utf-8")
            translation_logger.save()

            task.status = TaskState.COMPILING
            task.progress = 0.8

            compiler = LaTeXCompiler(timeout=config.compilation.timeout)
            latex_source = out_file.read_text(encoding="utf-8")
            pdf_path = (
                self.output_dir
                / download_result.arxiv_id
                / f"{download_result.arxiv_id}.pdf"
            )
            result = compiler.compile(
                latex_source, pdf_path, working_dir=download_result.main_tex.parent
            )

            task.progress = 1.0
            task.status = TaskState.COMPLETED
            if result.success:
                task.output_path = str(result.pdf_path)

        except Exception as e:
            task.status = TaskState.FAILED
            task.error = str(e)
