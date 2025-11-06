# app/models.py
import datetime
import uuid
from sqlalchemy import (
    Column,
    String,
    DateTime,
    ForeignKey,
    Boolean,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db import Base


class Company(Base):
    __tablename__ = "companies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, index=True, nullable=False)

    # --- API Keys ---
    sandbox_api_key = Column(String, unique=True, index=True, nullable=False)
    sandbox_api_secret = Column(String, nullable=False)

    live_api_key = Column(String, unique=True, index=True, nullable=False)
    live_api_secret = Column(String, nullable=False)

    # --- Timestamps ---
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow,
                        onupdate=datetime.datetime.utcnow, nullable=False)

    # --- Relationships ---
    # users = relationship("User", back_populates="company", cascade="all, delete", lazy="selectin")

    def __repr__(self):
        return f"<Company(name='{self.name}', mode='{self.mode}')>"
