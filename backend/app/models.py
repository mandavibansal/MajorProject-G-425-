from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database import Base


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    file_path = Column(String, nullable=False)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    status = Column(String, default="pending")

    is_duplicate = Column(Boolean, default=False)
    duplicate_of = Column(Integer, ForeignKey("invoices.id"), nullable=True)

    is_anomaly = Column(Boolean, default=False)
    anomaly_score = Column(Float, nullable=True)

    fields = relationship(
        "ExtractedField",
        back_populates="invoice",
        cascade="all, delete-orphan"
    )

    validation_results = relationship(
        "ValidationResult",
        back_populates="invoice",
        cascade="all, delete-orphan"
    )


class ExtractedField(Base):
    __tablename__ = "fields"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)

    field_name = Column(String, nullable=False)
    extracted_value = Column(Text, nullable=True)
    corrected_value = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)

    invoice = relationship("Invoice", back_populates="fields")


class ValidationResult(Base):
    __tablename__ = "validation_results"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)

    rule = Column(String, nullable=False)
    passed = Column(Boolean, nullable=False)
    message = Column(Text, nullable=True)

    invoice = relationship("Invoice", back_populates="validation_results")
