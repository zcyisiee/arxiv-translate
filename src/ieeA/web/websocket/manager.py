"""WebSocket connection manager for real-time translation output."""

import asyncio
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Deque, Dict, List, Optional

from fastapi import WebSocket
from pydantic import BaseModel


class MessageType(str, Enum):
    """WebSocket message types."""

    OUTPUT = "output"
    PROGRESS = "progress"
    ERROR = "error"
    COMPLETE = "complete"


class OutputMessage(BaseModel):
    """Single line of stdout output."""

    type: MessageType = MessageType.OUTPUT
    line: str
    timestamp: str = ""

    def __init__(self, **data):
        if not data.get("timestamp"):
            data["timestamp"] = datetime.now().isoformat()
        super().__init__(**data)


class ProgressMessage(BaseModel):
    """Translation progress update."""

    type: MessageType = MessageType.PROGRESS
    stage: str
    percent: Optional[float] = None
    current: Optional[int] = None
    total: Optional[int] = None
    timestamp: str = ""

    def __init__(self, **data):
        if not data.get("timestamp"):
            data["timestamp"] = datetime.now().isoformat()
        super().__init__(**data)


class ErrorMessage(BaseModel):
    """Error notification."""

    type: MessageType = MessageType.ERROR
    message: str
    details: Optional[str] = None
    timestamp: str = ""

    def __init__(self, **data):
        if not data.get("timestamp"):
            data["timestamp"] = datetime.now().isoformat()
        super().__init__(**data)


class CompleteMessage(BaseModel):
    """Translation completion notification."""

    type: MessageType = MessageType.COMPLETE
    data: Dict[str, Any]
    timestamp: str = ""

    def __init__(self, **data):
        if not data.get("timestamp"):
            data["timestamp"] = datetime.now().isoformat()
        super().__init__(**data)


# Union type for all message types
WSMessage = OutputMessage | ProgressMessage | ErrorMessage | CompleteMessage


@dataclass
class TaskConnection:
    """Holds connections and buffer for a single task."""

    connections: List[WebSocket] = field(default_factory=list)
    buffer: Deque[dict] = field(default_factory=lambda: deque(maxlen=100))
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class ConnectionManager:
    """
    Manages WebSocket connections for translation tasks.

    Features:
    - Multiple clients can subscribe to the same task
    - 100-line buffer for reconnection support
    - Thread-safe operations with asyncio locks
    """

    # Buffer size for reconnection support
    BUFFER_SIZE = 100

    def __init__(self):
        self._tasks: Dict[str, TaskConnection] = defaultdict(TaskConnection)
        self._global_lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, task_id: str) -> None:
        """
        Accept a WebSocket connection and add it to the task's connection list.

        Args:
            websocket: The WebSocket connection to add
            task_id: The translation task ID
        """
        await websocket.accept()

        async with self._global_lock:
            task_conn = self._tasks[task_id]

        async with task_conn.lock:
            task_conn.connections.append(websocket)

            # Send buffered messages to the new connection (for reconnection)
            if task_conn.buffer:
                for msg in task_conn.buffer:
                    try:
                        await websocket.send_json(msg)
                    except Exception:
                        # Connection might have closed during buffer send
                        break

    async def disconnect(self, websocket: WebSocket, task_id: str) -> None:
        """
        Remove a WebSocket connection from the task's connection list.

        Args:
            websocket: The WebSocket connection to remove
            task_id: The translation task ID
        """
        async with self._global_lock:
            if task_id not in self._tasks:
                return
            task_conn = self._tasks[task_id]

        async with task_conn.lock:
            if websocket in task_conn.connections:
                task_conn.connections.remove(websocket)

    async def broadcast(self, task_id: str, message: WSMessage | dict) -> None:
        """
        Broadcast a message to all connections for a task.

        Args:
            task_id: The translation task ID
            message: The message to broadcast (Pydantic model or dict)
        """
        # Convert Pydantic model to dict if needed
        if isinstance(message, BaseModel):
            msg_dict = message.model_dump()
        else:
            msg_dict = message

        async with self._global_lock:
            if task_id not in self._tasks:
                self._tasks[task_id] = TaskConnection()
            task_conn = self._tasks[task_id]

        async with task_conn.lock:
            # Add to buffer (for reconnection support)
            task_conn.buffer.append(msg_dict)

            # Send to all connected clients
            disconnected = []
            for ws in task_conn.connections:
                try:
                    await ws.send_json(msg_dict)
                except Exception:
                    disconnected.append(ws)

            # Clean up disconnected clients
            for ws in disconnected:
                if ws in task_conn.connections:
                    task_conn.connections.remove(ws)

    async def send_output(self, task_id: str, line: str) -> None:
        """Send a single line of output."""
        msg = OutputMessage(line=line)
        await self.broadcast(task_id, msg)

    async def send_progress(
        self,
        task_id: str,
        stage: str,
        percent: Optional[float] = None,
        current: Optional[int] = None,
        total: Optional[int] = None,
    ) -> None:
        """Send a progress update."""
        msg = ProgressMessage(
            stage=stage,
            percent=percent,
            current=current,
            total=total,
        )
        await self.broadcast(task_id, msg)

    async def send_error(
        self, task_id: str, message: str, details: Optional[str] = None
    ) -> None:
        """Send an error notification."""
        msg = ErrorMessage(message=message, details=details)
        await self.broadcast(task_id, msg)

    async def send_complete(self, task_id: str, data: Dict[str, Any]) -> None:
        """Send a completion notification."""
        msg = CompleteMessage(data=data)
        await self.broadcast(task_id, msg)

    async def cleanup_task(self, task_id: str) -> None:
        """
        Clean up all resources for a completed task.

        Call this after a task is fully complete and no more clients are expected.
        """
        async with self._global_lock:
            if task_id in self._tasks:
                task_conn = self._tasks[task_id]
                async with task_conn.lock:
                    # Close all remaining connections
                    for ws in task_conn.connections:
                        try:
                            await ws.close()
                        except Exception:
                            pass
                del self._tasks[task_id]

    def get_connection_count(self, task_id: str) -> int:
        """Get the number of active connections for a task."""
        if task_id not in self._tasks:
            return 0
        return len(self._tasks[task_id].connections)

    def get_active_tasks(self) -> List[str]:
        """Get list of task IDs with active connections."""
        return [
            task_id
            for task_id, task_conn in self._tasks.items()
            if task_conn.connections
        ]

    def create_callback(self, task_id: str) -> Callable[[str], None]:
        """
        Create a synchronous callback function for integration with TranslateService.

        The callback schedules the async broadcast in the event loop.

        Args:
            task_id: The translation task ID

        Returns:
            A callback function that accepts a line of output
        """

        def callback(line: str) -> None:
            # Get the running event loop and schedule the coroutine
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self.send_output(task_id, line))
            except RuntimeError:
                # No running event loop - likely called from sync context
                pass

        return callback


# Global connection manager instance
manager = ConnectionManager()
