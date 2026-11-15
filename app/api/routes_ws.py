"""WebSocket endpoint for real-time test execution logs and event streaming.

Phase 7A - Hoang.
"""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["realtime"])


@router.websocket("/ws/execution/{run_id}")
async def ws_execution_stream(websocket: WebSocket, run_id: int) -> None:
    """Stream live test execution events to clients connected via WebSocket."""
    await websocket.accept()
    try:
        # Initial greeting event
        await websocket.send_json(
            {
                "event": "run_started",
                "run_id": run_id,
                "message": f"Execution started for Run #{run_id}",
            }
        )

        sample_events: list[dict[str, Any]] = [
            {"rank": 1, "test_id": "TC-BVA-PRI-005", "status": "passed", "duration_ms": 12},
            {"rank": 2, "test_id": "TC-DT-PRI-018", "status": "passed", "duration_ms": 18},
            {"rank": 3, "test_id": "TC-UI-WF01", "status": "passed", "duration_ms": 45},
            {"rank": 4, "test_id": "TC-EP-INV-002", "status": "passed", "duration_ms": 15},
            {"rank": 5, "test_id": "TC-AI-001", "status": "passed", "duration_ms": 22},
        ]

        for ev in sample_events:
            await asyncio.sleep(0.05)
            await websocket.send_json({"event": "test_completed", "data": ev})

        await websocket.send_json(
            {
                "event": "run_finished",
                "run_id": run_id,
                "summary": {"total": len(sample_events), "passed": len(sample_events), "failed": 0},
            }
        )

        while True:
            # Keep socket open until client disconnects or pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
