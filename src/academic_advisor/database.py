from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import JSON, DateTime, Index, Integer, String, Text, UniqueConstraint, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from academic_advisor.config import get_settings
from academic_advisor.memory_schemas import Conversation, Milestone, UserPreferences


class Base(DeclarativeBase):
    pass


class ConversationRecord(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        UniqueConstraint("user_id", "turn_id", name="uq_conversations_user_turn"),
        Index("ix_conversations_user_timestamp", "user_id", "timestamp"),
    )

    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    turn_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    role: Mapped[str] = mapped_column(String, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class UserPreferenceRecord(Base):
    __tablename__ = "user_preferences"

    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    preferences: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class MilestoneRecord(Base):
    __tablename__ = "milestones"
    __table_args__ = (Index("ix_milestones_user_status", "user_id", "status"),)

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    milestone_id: Mapped[str] = mapped_column(String, primary_key=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    date_achieved: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DatabaseManager:
    def __init__(self) -> None:
        self.settings = get_settings()
        database_url = f"sqlite:///{Path(self.settings.db_path).expanduser().resolve().as_posix()}"
        self.engine = create_engine(database_url, future=True)
        self.session_factory = sessionmaker(bind=self.engine, autoflush=False, autocommit=False, expire_on_commit=False)
        Base.metadata.create_all(self.engine)

    def _session(self) -> Session:
        return self.session_factory()

    def write_conversation(self, conversation: Conversation) -> str:
        with self._session() as session:
            record = session.scalar(
                select(ConversationRecord).where(
                    ConversationRecord.user_id == conversation.user_id,
                    ConversationRecord.turn_id == conversation.turn_id,
                )
            )
            if record is None:
                record = ConversationRecord(**conversation.model_dump())
                session.add(record)
            else:
                record.role = conversation.role
                record.content = conversation.content
                record.timestamp = conversation.timestamp
            session.commit()
        return f"conversation:{conversation.user_id}:{conversation.turn_id}"

    def write_preferences(self, preferences: UserPreferences) -> str:
        with self._session() as session:
            record = session.get(UserPreferenceRecord, preferences.user_id)
            if record is None:
                record = UserPreferenceRecord(user_id=preferences.user_id, preferences=preferences.preferences)
                session.add(record)
            else:
                record.preferences = preferences.preferences
            session.commit()
        return f"preference:{preferences.user_id}"

    def write_milestone(self, milestone: Milestone) -> str:
        with self._session() as session:
            record = session.scalar(
                select(MilestoneRecord).where(MilestoneRecord.milestone_id == milestone.milestone_id)
            )
            if record is None:
                record = MilestoneRecord(**milestone.model_dump())
                session.add(record)
            else:
                record.user_id = milestone.user_id
                record.description = milestone.description
                record.status = milestone.status
                record.date_achieved = milestone.date_achieved
            session.commit()
        return f"milestone:{milestone.milestone_id}"

    def get_last_turns(self, user_id: str, n: int) -> list[Conversation]:
        with self._session() as session:
            records = session.scalars(
                select(ConversationRecord)
                .where(ConversationRecord.user_id == user_id)
                .order_by(ConversationRecord.timestamp.desc(), ConversationRecord.turn_id.desc())
                .limit(n)
            ).all()
            conversations: list[Conversation] = []
            for record in reversed(records):
                conversations.append(
                    Conversation(
                        user_id=record.user_id,
                        turn_id=record.turn_id,
                        role=record.role,
                        content=record.content,
                        timestamp=record.timestamp,
                    )
                )
            return conversations

    def get_preferences(self, user_id: str) -> UserPreferences | None:
        with self._session() as session:
            record = session.get(UserPreferenceRecord, user_id)
            if record is None:
                return None
            return UserPreferences(user_id=record.user_id, preferences=record.preferences)

    def get_milestones(self, user_id: str) -> list[Milestone]:
        with self._session() as session:
            records = session.scalars(
                select(MilestoneRecord).where(MilestoneRecord.user_id == user_id).order_by(MilestoneRecord.date_achieved.desc())
            ).all()
            milestones: list[Milestone] = []
            for record in records:
                milestones.append(
                    Milestone(
                        user_id=record.user_id,
                        milestone_id=record.milestone_id,
                        description=record.description,
                        status=record.status,
                        date_achieved=record.date_achieved,
                    )
                )
            return milestones


@lru_cache(maxsize=1)
def get_database_manager() -> DatabaseManager:
    return DatabaseManager()
