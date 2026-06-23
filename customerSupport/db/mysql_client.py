"""
MySQL client — fully normalized schema (3NF).

Tables
------
modules          : master list of support modules
keywords         : keywords per module (FK → modules)
issues           : descriptions per keyword (FK → keywords)
issue_stats      : query counters + resolution per issue (FK → issues, 1-to-1)

All raw SQL DDL is in `DDL` so you can run it once to bootstrap.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import (
    Column, DateTime, ForeignKey, Integer, String, Text,
    UniqueConstraint, create_engine, func, text,
)
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker

from config import get_settings

settings = get_settings()


# ── ORM Base ──────────────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


class Module(Base):
    __tablename__ = "modules"
    __allow_unmapped__ = True

    id   = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)   # billing, discharge …

    keywords: list["Keyword"] = relationship("Keyword", back_populates="module",
                                             cascade="all, delete-orphan")


class Keyword(Base):
    __tablename__ = "keywords"
    __allow_unmapped__ = True
    __table_args__ = (UniqueConstraint("module_id", "keyword"),)

    id        = Column(Integer, primary_key=True, autoincrement=True)
    module_id = Column(Integer, ForeignKey("modules.id", ondelete="CASCADE"), nullable=False)
    keyword   = Column(String(200), nullable=False)

    module: Module          = relationship("Module", back_populates="keywords")
    issues: list["Issue"]   = relationship("Issue", back_populates="keyword",
                                           cascade="all, delete-orphan")


class Issue(Base):
    __tablename__ = "issues"
    __allow_unmapped__ = True

    id          = Column(Integer, primary_key=True, autoincrement=True)
    keyword_id  = Column(Integer, ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False)
    description = Column(Text, nullable=False)

    keyword: Keyword      = relationship("Keyword", back_populates="issues")
    stat: "IssueStat"     = relationship("IssueStat", back_populates="issue",
                                         uselist=False, cascade="all, delete-orphan")


class IssueStat(Base):
    __tablename__ = "issue_stats"
    __allow_unmapped__ = True

    id         = Column(Integer, primary_key=True, autoincrement=True)
    issue_id   = Column(Integer, ForeignKey("issues.id", ondelete="CASCADE"),
                        unique=True, nullable=False)
    ntimes     = Column(Integer, default=0, nullable=False)
    resolution = Column(Text, nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    issue: Issue = relationship("Issue", back_populates="stat")


# ── Engine / Session ──────────────────────────────────────────────────────────

_engine = create_engine(
    settings.mysql_url,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=settings.debug,
)
_SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)


def init_db() -> None:
    """Create all tables (idempotent)."""
    Base.metadata.create_all(_engine)
    _seed_demo_data()


@contextmanager
def get_session() -> Generator[Session, None, None]:
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# ── Query helpers ─────────────────────────────────────────────────────────────

def lookup_issue(module_name: str, keyword_text: str) -> dict | None:
    """
    Return {description, ntimes, resolution} for a (module, keyword) pair.
    Also increments the ntimes counter atomically.
    Returns None when no match is found.
    """
    with get_session() as sess:
        row = (
            sess.query(IssueStat, Issue, Keyword, Module)
            .join(Issue,   IssueStat.issue_id   == Issue.id)
            .join(Keyword, Issue.keyword_id      == Keyword.id)
            .join(Module,  Keyword.module_id     == Module.id)
            .filter(
                func.lower(Module.name)    == module_name.lower(),
                func.lower(Keyword.keyword) == keyword_text.lower(),
            )
            .first()
        )
        if row is None:
            return None

        stat, issue, kw, mod = row
        stat.ntimes += 1
        sess.flush()

        return {
            "module":      mod.name,
            "keyword":     kw.keyword,
            "description": issue.description,
            "ntimes":      stat.ntimes,
            "resolution":  stat.resolution,
        }


def get_all_modules_keywords() -> list[dict]:
    """Return all (module, keyword) pairs — used by the intent agent."""
    with get_session() as sess:
        rows = (
            sess.query(Module.name, Keyword.keyword)
            .join(Keyword, Module.id == Keyword.module_id)
            .all()
        )
        return [{"module": r.name, "keyword": r.keyword} for r in rows]


# ── Demo seed ─────────────────────────────────────────────────────────────────

def _seed_demo_data() -> None:
    with get_session() as sess:
        if sess.query(Module).count() > 0:
            return   # already seeded

        data = {
            "billing": [
                {
                    "keyword": "amount mismatch",
                    "description": "This occurs because the quantity or amount was entered incorrectly during billing.",
                    "resolution": "Go to Billing page → open Invoice tab → select wrongly typed items → edit and correct the amount → save.",
                },
                {
                    "keyword": "unable to open",
                    "description": "The billing module may fail to open due to browser cache issues or insufficient permissions.",
                    "resolution": "Clear browser cache, ensure you have billing access rights, or contact IT if the issue persists.",
                },
            ],
            "ipconsultation": [
                {
                    "keyword": "appointment not showing",
                    "description": "The IP consultation appointment may not appear if it was booked under a different doctor or ward.",
                    "resolution": "Go to IP Consultation → Appointments → search by patient ID and verify ward assignment.",
                },
            ],
            "opconsultation": [
                {
                    "keyword": "slot unavailable",
                    "description": "Requested slot is already booked or the doctor's schedule hasn't been configured.",
                    "resolution": "Check doctor availability in Scheduling module → configure slots if missing → retry booking.",
                },
            ],
            "discharge": [
                {
                    "keyword": "summary not generated",
                    "description": "Discharge summary generation fails when mandatory fields (diagnosis, procedure) are incomplete.",
                    "resolution": "Open Patient record → Discharge tab → fill all mandatory fields marked in red → click Generate Summary.",
                },
            ],
        }

        for mod_name, issues in data.items():
            mod = Module(name=mod_name)
            sess.add(mod)
            sess.flush()

            for item in issues:
                kw = Keyword(module_id=mod.id, keyword=item["keyword"])
                sess.add(kw)
                sess.flush()

                issue = Issue(keyword_id=kw.id, description=item["description"])
                sess.add(issue)
                sess.flush()

                stat = IssueStat(issue_id=issue.id, ntimes=0, resolution=item["resolution"])
                sess.add(stat)