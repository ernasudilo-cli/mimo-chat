"""FastAPI backend — REST API + WebSocket for real-time chat."""

import os
import json
import uuid
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from .database import init_db, Conversation, Message, UsageLog
from .client import MiMoClient, REASONING_MODES

load_dotenv()

# ── Config ──
API_BASE = os.getenv("MIMO_API_BASE", "https://api.xiaomi.com/v1")
API_KEY = os.getenv("MIMO_API_KEY", "")
MODEL = os.getenv("MIMO_MODEL", "mimo-v2.5-pro")

engine = init_db()
mimo = MiMoClient(API_BASE, API_KEY, MODEL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="MiMo Chat", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve frontend ──
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")


@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@app.get("/css/{path:path}")
async def serve_css(path: str):
    return FileResponse(os.path.join(FRONTEND_DIR, "css", path))


@app.get("/js/{path:path}")
async def serve_js(path: str):
    return FileResponse(os.path.join(FRONTEND_DIR, "js", path))


# ── Pydantic models ──
class CreateConversation(BaseModel):
    title: str = "New Chat"
    system_prompt: str = ""
    reasoning_mode: str = "default"
    model: str = "mimo-v2.5-pro"


class UpdateConversation(BaseModel):
    title: str | None = None
    system_prompt: str | None = None
    reasoning_mode: str | None = None
    is_pinned: bool | None = None
    is_archived: bool | None = None


class SendMessage(BaseModel):
    content: str
    reasoning_mode: str | None = None


# ── REST API ──
@app.get("/api/conversations")
def list_conversations(archived: bool = False):
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        convos = db.query(Conversation).filter(
            Conversation.is_archived == archived
        ).order_by(
            Conversation.is_pinned.desc(),
            Conversation.updated_at.desc()
        ).all()
        result = []
        for c in convos:
            last_msg = db.query(Message).filter(
                Message.conversation_id == c.id
            ).order_by(Message.created_at.desc()).first()
            msg_count = db.query(Message).filter(Message.conversation_id == c.id).count()
            result.append({
                "id": c.id,
                "title": c.title,
                "model": c.model,
                "reasoning_mode": c.reasoning_mode,
                "is_pinned": c.is_pinned,
                "is_archived": c.is_archived,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
                "message_count": msg_count,
                "last_message": last_msg.content[:100] if last_msg else None,
            })
        return result
    finally:
        db.close()


@app.post("/api/conversations")
def create_conversation(data: CreateConversation):
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        convo = Conversation(
            id=str(uuid.uuid4()),
            title=data.title,
            model=data.model,
            system_prompt=data.system_prompt,
            reasoning_mode=data.reasoning_mode,
        )
        db.add(convo)
        db.commit()
        return {"id": convo.id, "title": convo.title}
    finally:
        db.close()


@app.get("/api/conversations/{convo_id}")
def get_conversation(convo_id: str):
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        convo = db.query(Conversation).filter(Conversation.id == convo_id).first()
        if not convo:
            raise HTTPException(404, "Conversation not found")
        messages = db.query(Message).filter(
            Message.conversation_id == convo_id
        ).order_by(Message.created_at).all()
        return {
            "id": convo.id,
            "title": convo.title,
            "model": convo.model,
            "system_prompt": convo.system_prompt,
            "reasoning_mode": convo.reasoning_mode,
            "is_pinned": convo.is_pinned,
            "created_at": convo.created_at.isoformat(),
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "reasoning_content": m.reasoning_content,
                    "tokens_used": m.tokens_used,
                    "elapsed_ms": m.elapsed_ms,
                    "created_at": m.created_at.isoformat(),
                }
                for m in messages
            ],
        }
    finally:
        db.close()


@app.patch("/api/conversations/{convo_id}")
def update_conversation(convo_id: str, data: UpdateConversation):
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        convo = db.query(Conversation).filter(Conversation.id == convo_id).first()
        if not convo:
            raise HTTPException(404, "Conversation not found")
        for field, value in data.dict(exclude_unset=True).items():
            setattr(convo, field, value)
        convo.updated_at = datetime.utcnow()
        db.commit()
        return {"ok": True}
    finally:
        db.close()


@app.delete("/api/conversations/{convo_id}")
def delete_conversation(convo_id: str):
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        convo = db.query(Conversation).filter(Conversation.id == convo_id).first()
        if not convo:
            raise HTTPException(404, "Conversation not found")
        db.delete(convo)
        db.commit()
        return {"ok": True}
    finally:
        db.close()


@app.get("/api/conversations/{convo_id}/export")
def export_conversation(convo_id: str, format: str = "markdown"):
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        convo = db.query(Conversation).filter(Conversation.id == convo_id).first()
        if not convo:
            raise HTTPException(404, "Conversation not found")
        messages = db.query(Message).filter(
            Message.conversation_id == convo_id
        ).order_by(Message.created_at).all()

        if format == "json":
            return {
                "title": convo.title,
                "model": convo.model,
                "messages": [
                    {"role": m.role, "content": m.content, "reasoning": m.reasoning_content}
                    for m in messages
                ],
            }

        # Markdown
        lines = [f"# {convo.title}\n", f"Model: {convo.model}\n", "---\n"]
        for m in messages:
            role = "**You**" if m.role == "user" else "**MiMo**"
            lines.append(f"## {role}\n")
            if m.reasoning_content:
                lines.append(f"<details><summary>Reasoning</summary>\n\n{m.reasoning_content}\n\n</details>\n")
            lines.append(f"{m.content}\n")
            lines.append("---\n")
        return JSONResponse(
            content={"markdown": "\n".join(lines)},
            headers={"Content-Disposition": f"attachment; filename={convo.title}.md"},
        )
    finally:
        db.close()


@app.get("/api/stats")
def get_stats():
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy import func
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        total_convos = db.query(Conversation).count()
        total_messages = db.query(Message).count()
        total_tokens = db.query(func.sum(Message.tokens_used)).scalar() or 0
        total_reasoning = db.query(func.sum(Message.reasoning_tokens)).scalar() or 0

        usage = db.query(UsageLog).order_by(UsageLog.created_at.desc()).limit(30).all()
        daily = {}
        for u in usage:
            day = u.created_at.strftime("%Y-%m-%d")
            if day not in daily:
                daily[day] = {"tokens": 0, "requests": 0}
            daily[day]["tokens"] += u.tokens_in + u.tokens_out
            daily[day]["requests"] += 1

        return {
            "total_conversations": total_convos,
            "total_messages": total_messages,
            "total_tokens": total_tokens,
            "total_reasoning_tokens": total_reasoning,
            "daily_usage": daily,
        }
    finally:
        db.close()


@app.get("/api/modes")
def get_modes():
    return {k: v for k, v in REASONING_MODES.items()}


# ── WebSocket for real-time chat ──
@app.websocket("/ws/chat/{convo_id}")
async def websocket_chat(websocket: WebSocket, convo_id: str):
    await websocket.accept()

    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    db = Session()

    convo = db.query(Conversation).filter(Conversation.id == convo_id).first()
    if not convo:
        await websocket.send_json({"type": "error", "content": "Conversation not found"})
        await websocket.close()
        db.close()
        return

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "content": "Invalid JSON"})
                continue

            user_content = data.get("content", "").strip()
            if not user_content:
                continue

            reasoning_mode = data.get("reasoning_mode") or convo.reasoning_mode

            # Save user message
            user_msg = Message(
                conversation_id=convo_id,
                role="user",
                content=user_content,
            )
            db.add(user_msg)
            db.commit()

            # Build messages for API
            history = db.query(Message).filter(
                Message.conversation_id == convo_id
            ).order_by(Message.created_at).all()

            messages = mimo.build_messages(
                user_message=user_content,
                history=[{"role": m.role, "content": m.content} for m in history[:-1]],
                system_prompt=convo.system_prompt,
                reasoning_mode=reasoning_mode,
            )

            # Stream response
            reasoning_parts = []
            answer_parts = []
            done_data = {}

            async for event in mimo.stream_chat(messages):
                if event.type == "reasoning":
                    reasoning_parts.append(event.content)
                    await websocket.send_json({"type": "reasoning", "content": event.content})
                elif event.type == "answer":
                    answer_parts.append(event.content)
                    await websocket.send_json({"type": "answer", "content": event.content})
                elif event.type == "done":
                    done_data = event.data
                    await websocket.send_json({"type": "done", "data": event.data})
                elif event.type == "error":
                    await websocket.send_json({"type": "error", "content": event.content})

            # Save assistant message
            if answer_parts:
                assistant_msg = Message(
                    conversation_id=convo_id,
                    role="assistant",
                    content="".join(answer_parts),
                    reasoning_content="".join(reasoning_parts),
                    tokens_used=done_data.get("tokens_used", 0),
                    reasoning_tokens=done_data.get("reasoning_tokens", 0),
                    elapsed_ms=int(done_data.get("elapsed_ms", 0)),
                )
                db.add(assistant_msg)

                # Log usage
                usage = UsageLog(
                    conversation_id=convo_id,
                    model=convo.model,
                    tokens_in=0,
                    tokens_out=done_data.get("completion_tokens", 0),
                    reasoning_tokens=done_data.get("reasoning_tokens", 0),
                    elapsed_ms=int(done_data.get("elapsed_ms", 0)),
                )
                db.add(usage)

                # Auto-title from first message
                if len(history) <= 1:
                    title = user_content[:50]
                    if len(user_content) > 50:
                        title += "..."
                    convo.title = title

                convo.updated_at = datetime.utcnow()
                db.commit()

    except WebSocketDisconnect:
        pass
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
