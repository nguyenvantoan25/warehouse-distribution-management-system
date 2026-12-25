"""Authenticated, scoped invalidation signals. Business data stays in the existing REST APIs."""

import asyncio
import json
import os
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.database import get_db
from app.core.commands import utcnow
from app.modules.auth.access import current_user, ROLE_ACCESS, COOKIE_NAME, token_hash
from app.modules.auth.models import User, AccessSession
from .revisions import visible_revisions

router = APIRouter(prefix="/realtime", tags=["realtime"])
INTERVAL_SECONDS = 2
STREAM_LIFETIME_SECONDS = 120
ALLOWED_ORIGINS = frozenset(origin.strip() for origin in os.getenv(
    'REALTIME_ALLOWED_ORIGINS', 'http://127.0.0.1:5173,http://localhost:5173'
).split(',') if origin.strip())


class RevisionDto(BaseModel):
    revisions: dict[str, str]
    pollAfterSeconds: int = INTERVAL_SECONDS
    checkedAt: str


def checked_snapshot(bind, session_hash):
    # A fresh, short transaction per check: no DB session/pooled connection held while sleeping.
    with Session(bind) as db:
        session = db.get(AccessSession, session_hash)
        if not session or session.expires_at <= utcnow() or session.purpose != 'web':
            raise HTTPException(401, "Phiên đồng bộ đã hết hạn")
        user = db.get(User, session.user_id)
        if not user or not user.active or user.deleted_at is not None:
            raise HTTPException(401, "Tài khoản không còn hoạt động")
        return visible_revisions(db, user)


@router.get("/revision", response_model=RevisionDto)
def revision(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return RevisionDto(revisions=visible_revisions(db, user), checkedAt=datetime.now(timezone.utc).isoformat())


def event(name, data):
    return f"event: {name}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n"


async def stream_events(request, bind, session_hash):
    previous = None
    started = time.monotonic()
    while time.monotonic() - started < STREAM_LIFETIME_SECONDS:
        if await request.is_disconnected():
            return
        try:
            current = await run_in_threadpool(checked_snapshot, bind, session_hash)
        except HTTPException:
            yield event("session-ended", {})
            return
        except Exception:
            # No exception/SQL/connection details on the wire. Client retains data and reconnects.
            yield event("unavailable", {})
            return
        changed = [topic for topic in current if previous is None or current[topic] != previous.get(topic)]
        if previous is None:
            yield event("ready", {"topics": sorted(current)})
        elif changed:
            yield event("change", {"topics": sorted(changed)})
        else:
            yield ": heartbeat\n\n"
        previous = current
        await asyncio.sleep(INTERVAL_SECONDS)
    # Bound stream lifetime; a fresh connection rechecks cookie/session permissions and resyncs.
    yield event("reconnect", {})


@router.get("/events", response_class=StreamingResponse, responses={
    200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}},
})
def events(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role not in ROLE_ACCESS:
        raise HTTPException(403, "Vai trò không được phép đồng bộ")
    bind, session_hash = db.get_bind(), request.state.access_session.token_hash
    db.close()
    return StreamingResponse(
        stream_events(request, bind, session_hash),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-store", "X-Accel-Buffering": "no"},
    )


@router.websocket('/ws')
async def websocket_events(socket: WebSocket, db: Session = Depends(get_db)):
    # Cookie authentication alone is insufficient: prevent cross-site WebSocket hijacking.
    if socket.headers.get('origin') not in ALLOWED_ORIGINS:
        await socket.close(code=1008)
        return
    session_hash = token_hash(socket.cookies.get(COOKIE_NAME, ''))
    session = db.get(AccessSession, session_hash)
    user = db.get(User, session.user_id) if session else None
    if (not session or session.purpose != 'web' or session.expires_at <= utcnow()
            or not user or not user.active or user.deleted_at is not None or user.role not in ROLE_ACCESS):
        await socket.close(code=1008)
        return
    bind = db.get_bind()
    db.close()  # Do not hold a transaction/connection for the WebSocket lifetime.
    await socket.accept()
    previous = None
    try:
        while True:
            try:
                current = await run_in_threadpool(checked_snapshot, bind, session_hash)
            except HTTPException:
                await socket.send_json({'type': 'session-ended'})
                await socket.close(code=1008)
                return
            except Exception:
                await socket.send_json({'type': 'unavailable'})
                await socket.close(code=1011)
                return
            changed = sorted(topic for topic in current if previous is None or current[topic] != previous.get(topic))
            if previous is None:
                await socket.send_json({'type': 'ready', 'topics': sorted(current)})
            elif changed:
                await socket.send_json({'type': 'change', 'topics': changed})
            else:
                await socket.send_json({'type': 'heartbeat'})
            previous = current
            try:
                message = await asyncio.wait_for(socket.receive(), timeout=INTERVAL_SECONDS)
                if message['type'] == 'websocket.disconnect':
                    return
                # Read-only channel: business commands must retain REST/CSRF/idempotency.
                await socket.close(code=1008)
                return
            except asyncio.TimeoutError:
                pass
    except WebSocketDisconnect:
        return
