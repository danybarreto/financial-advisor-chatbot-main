from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import uuid

from src.db import get_db
from src.models import Conversation, Message, Role
from src.schemas import AskIn
from src.security import current_user_id
from src.agents.hybrid_agent import agent
from src.agents.hybrid_agent import process_sources

router = APIRouter(tags=["chats"])


# ============================================================
# 1. Get all conversations
# ============================================================
@router.get("/", response_model=list[dict])
def get_conversations(
    db: Session = Depends(get_db),
    uid: uuid.UUID = Depends(current_user_id),
):
    conversations = (
        db.query(Conversation)
        .filter_by(user_id=uid)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    return [
        {
            "id": str(c.id),
            "title": c.title,
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        }
        for c in conversations
    ]


# ============================================================
# 2. Create new conversation
# ============================================================
@router.post("/", response_model=dict)
def create_conversation(
    db: Session = Depends(get_db),
    uid: uuid.UUID = Depends(current_user_id),
):
    conv = Conversation(user_id=uid, title="New conversation")
    db.add(conv)
    db.commit()
    db.refresh(conv)

    return {
        "id": str(conv.id),
        "title": conv.title,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
    }


# ============================================================
# 3. Get messages of a conversation
# ============================================================
@router.get("/{cid}/messages", response_model=list[dict])
def get_messages(
    cid: str,
    db: Session = Depends(get_db),
    uid: uuid.UUID = Depends(current_user_id),
):
    conv = db.query(Conversation).filter_by(id=cid, user_id=uid).first()
    if not conv:
        raise HTTPException(404, "Conversation not found")

    msgs = (
        db.query(Message)
        .filter_by(conversation_id=cid)
        .order_by(Message.created_at.asc())
        .all()
    )

    return [
        {
            "id": str(m.id),
            "role": m.role,
            "content": m.content,
            "created_at": m.created_at,
        }
        for m in msgs
    ]


# ============================================================
# 4. Rename conversation
# ============================================================
@router.patch("/{cid}", response_model=dict)
def rename_conversation(
    cid: str,
    body: dict,
    db: Session = Depends(get_db),
    uid: uuid.UUID = Depends(current_user_id),
):
    conv = db.query(Conversation).filter_by(id=cid, user_id=uid).first()
    if not conv:
        raise HTTPException(404, "Conversation not found")

    new_title = body.get("title", "").strip()
    if not new_title:
        raise HTTPException(400, "Invalid title")

    conv.title = new_title
    db.commit()
    db.refresh(conv)

    return {
        "id": str(conv.id),
        "title": conv.title,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
    }


# ============================================================
# 5. Delete conversation
# ============================================================
@router.delete("/{cid}", response_model=dict)
def delete_conversation(
    cid: str,
    db: Session = Depends(get_db),
    uid: uuid.UUID = Depends(current_user_id),
):
    conv = db.query(Conversation).filter_by(id=cid, user_id=uid).first()
    if not conv:
        raise HTTPException(404, "Conversation not found")

    db.delete(conv)
    db.commit()

    return {"status": "deleted", "id": cid}


# ============================================================
# 6. Send message to LangChain agent (MAIN ENDPOINT)
# ============================================================
@router.post("/{cid}/ask", response_model=dict)
async def ask_question(
    cid: str,
    body: AskIn,
    db: Session = Depends(get_db),
    uid: uuid.UUID = Depends(current_user_id),
):
    # 1) Ensure conversation exists
    conv = db.query(Conversation).filter_by(id=cid, user_id=uid).first()
    if not conv:
        raise HTTPException(404, "Conversation not found")

    user_input = body.content.strip()
    if not user_input:
        raise HTTPException(400, "Message cannot be empty")

    # 2) Save the user's message
    user_msg = Message(
        conversation_id=cid,
        role=Role.user,
        content=user_input,
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # ============================================================
    # 3) Build conversation history for memory
    # ============================================================
    past_messages = (
        db.query(Message)
        .filter_by(conversation_id=cid)
        .order_by(Message.created_at.asc())
        .all()
    )

    chat_history = [
        {"role": m.role, "content": m.content}
        for m in past_messages
        if m.id != user_msg.id
    ]

    # ============================================================
    # 4) Invoke the agent with memory + RAG
    # ============================================================
    try:
        result = agent.invoke(
            {
                "input": user_input,
                "chat_history": chat_history,
            }
        )

        # Extract reply
        if isinstance(result, dict):
            if "output" in result:
                assistant_reply = result["output"]
            elif "output_text" in result:
                assistant_reply = result["output_text"]
            else:
                assistant_reply = str(result)

            raw_sources = result.get("sources", [])

        else:
            assistant_reply = str(result)
            raw_sources = []

    except Exception as e:
        import traceback
        print("AGENT ERROR:", repr(e))
        traceback.print_exc()
        assistant_reply = "I'm sorry, an error occurred while processing your request."
        raw_sources = []

    # ============================================================
    # 5) Trim sources before returning to the frontend
    # ============================================================
    processed_sources = process_sources(raw_sources)

    # ============================================================
    # 6) Save assistant message
    # ============================================================
    assistant_msg = Message(
        conversation_id=cid,
        role=Role.assistant,
        content=assistant_reply,
    )

    db.add(assistant_msg)
    db.flush()
    conv.updated_at = assistant_msg.created_at
    db.commit()
    db.refresh(assistant_msg)

    # ============================================================
    # 7) Return cleaned response
    # ============================================================
    return {
        "answer": assistant_reply,
        "sources": processed_sources,
        "message_id": str(assistant_msg.id),
    }
