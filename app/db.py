from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from . import config


class Base(DeclarativeBase):
    pass


class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    filename: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, index=True)  # AUTO_OK | NEEDS_REVIEW | APPROVED | REJECTED
    vendor: Mapped[str | None] = mapped_column(String, nullable=True)
    invoice_number: Mapped[str | None] = mapped_column(String, nullable=True)
    date: Mapped[str | None] = mapped_column(String, nullable=True)
    subtotal: Mapped[float | None] = mapped_column(Float, nullable=True)
    tax: Mapped[float | None] = mapped_column(Float, nullable=True)
    total: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidences: Mapped[dict] = mapped_column(JSON, default=dict)
    validation: Mapped[list] = mapped_column(JSON, default=list)
    duplicate: Mapped[dict] = mapped_column(JSON, default=dict)
    anomaly: Mapped[dict] = mapped_column(JSON, default=dict)
    reasons: Mapped[list] = mapped_column(JSON, default=list)
    extraction_method: Mapped[str] = mapped_column(String, default="rules")
    file_hash: Mapped[str] = mapped_column(String, index=True)
    image_hash: Mapped[str] = mapped_column(String)
    image_path: Mapped[str] = mapped_column(String)
    ocr_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    def to_dict(self, with_ocr: bool = False) -> dict:
        d = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        d["created_at"] = self.created_at.isoformat() if self.created_at else None
        d["reviewed_at"] = self.reviewed_at.isoformat() if self.reviewed_at else None
        if not with_ocr:
            d.pop("ocr_json", None)
        return d


def make_engine(url: str | None = None):
    url = url or config.DATABASE_URL
    kw = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {}
    eng = create_engine(url, **kw)
    Base.metadata.create_all(eng)
    return eng


def make_session_factory(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)
