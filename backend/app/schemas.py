from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

class ExtractedFieldBase(BaseModel):
    field_name: str
    extracted_value: Optional[str] = None
    corrected_value: Optional[str] = None
    confidence: Optional[float] = None


class ExtractedFieldCreate(ExtractedFieldBase):
    pass


class ExtractedFieldResponse(ExtractedFieldBase):
    id: int
    invoice_id: int

    model_config = ConfigDict(from_attributes=True)


class ValidationResultBase(BaseModel):
    rule: str
    passed: bool
    message: Optional[str] = None


class ValidationResultCreate(ValidationResultBase):
    pass


class ValidationResultResponse(ValidationResultBase):
    id: int
    invoice_id: int

    model_config = ConfigDict(from_attributes=True)


class InvoiceCreate(BaseModel):
    file_path: str
    status: str = "pending"


class InvoiceUpdate(BaseModel):
    status: Optional[str] = None
    is_duplicate: Optional[bool] = None
    duplicate_of: Optional[int] = None
    is_anomaly: Optional[bool] = None
    anomaly_score: Optional[float] = None


class InvoiceResponse(BaseModel):
    id: int
    file_path: str
    uploaded_at: datetime
    status: str
    is_duplicate: bool
    duplicate_of: Optional[int] = None
    is_anomaly: bool
    anomaly_score: Optional[float] = None

    fields: list[ExtractedFieldResponse] = Field(default_factory=list)
    validation_results: list[ValidationResultResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
