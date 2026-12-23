from sqlalchemy import String, Integer, Float, Boolean, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database.db import Base

def now(): return datetime.now(timezone.utc)
class DomainRule(Base):
    __tablename__="domain_rules"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    domain: Mapped[str]=mapped_column(String(253), unique=True, index=True)
    kind: Mapped[str]=mapped_column(String(16), index=True) # block or allow
    category: Mapped[str]=mapped_column(String(32), default="custom")
    source: Mapped[str]=mapped_column(String(128), default="admin")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
class DNSQuery(Base):
    __tablename__="dns_queries"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    domain: Mapped[str]=mapped_column(String(253), index=True)
    qtype: Mapped[str]=mapped_column(String(12), default="A")
    decision: Mapped[str]=mapped_column(String(24))
    reason: Mapped[str]=mapped_column(String(128), default="")
    latency_ms: Mapped[float]=mapped_column(Float, default=0)
    client_id: Mapped[str]=mapped_column(String(64), default="simulated")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
class Event(Base):
    __tablename__="events"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    level: Mapped[str]=mapped_column(String(12), default="INFO")
    message: Mapped[str]=mapped_column(Text)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
