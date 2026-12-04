
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.chat_session import ChatSession
from app.db.models.chat_message import ChatMessage


# --------------------------------------------------
# CHAT SESSION CRUD
# --------------------------------------------------

def create_chat_session(
    db: Session,
    *,
    user_id: int,
) -> ChatSession:
    """Create a new chat session for a user."""

    chat_session = ChatSession(
        user_id=user_id,
    )

    db.add(chat_session)
    db.commit()
    db.refresh(chat_session)

    return chat_session


def get_chat_session(
    db: Session,
    session_id: int,
    user_id: int,
) -> ChatSession | None:
    """Retrieve a chat session belonging to a specific user."""

    statement = select(ChatSession).where(
        ChatSession.id == session_id,
        ChatSession.user_id == user_id,
    )

    return db.scalar(statement)


def get_chat_sessions(
    db: Session,
    user_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[ChatSession]:
    """Retrieve all chat sessions belonging to a user."""

    statement = (
        select(ChatSession)
        .where(ChatSession.user_id == user_id)
        .order_by(ChatSession.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def delete_chat_session(
    db: Session,
    chat_session: ChatSession,
) -> None:
    """Delete a chat session and its associated messages."""

    db.delete(chat_session)
    db.commit()


# --------------------------------------------------
# CHAT MESSAGE CRUD
# --------------------------------------------------

def create_chat_message(
    db: Session,
    *,
    session_id: int,
    question: str,
    answer: str,
    sources: list[dict] | None = None,
) -> ChatMessage:
    """Save a question and its corresponding answer."""

    chat_message = ChatMessage(
        session_id=session_id,
        question=question,
        answer=answer,
        sources=sources or [],
    )

    db.add(chat_message)
    db.commit()
    db.refresh(chat_message)

    return chat_message


def get_chat_message(
    db: Session,
    message_id: int,
) -> ChatMessage | None:
    """Retrieve a chat message by its ID."""

    statement = select(ChatMessage).where(
        ChatMessage.id == message_id
    )

    return db.scalar(statement)


def get_chat_messages(
    db: Session,
    session_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[ChatMessage]:
    """Retrieve messages from a particular chat session."""

    statement = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(
            ChatMessage.created_at.asc(),
            ChatMessage.id.asc(),
        )
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def get_chat_history(
    db: Session,
    session_id: int,
    user_id: int,
) -> list[ChatMessage]:
    """Retrieve chat history after verifying session ownership."""

    chat_session = get_chat_session(
        db,
        session_id=session_id,
        user_id=user_id,
    )

    if chat_session is None:
        return []

    return get_chat_messages(
        db,
        session_id=session_id,
    )
