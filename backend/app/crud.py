from sqlalchemy.orm import Session

from app.models import Invoice, ExtractedField, ValidationResult



def create_invoice(db: Session, file_path: str, status: str = "pending"):
    invoice = Invoice(
        file_path=file_path,
        status=status
    )

    db.add(invoice)
    db.commit()
    db.refresh(invoice)

    return invoice


def get_invoice(db: Session, invoice_id: int):
    return db.query(Invoice).filter(
        Invoice.id == invoice_id
    ).first()


def get_all_invoices(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Invoice).offset(skip).limit(limit).all()


def update_invoice(db: Session, invoice_id: int, update_data: dict):
    invoice = get_invoice(db, invoice_id)

    if invoice is None:
        return None

    for key, value in update_data.items():
        if hasattr(invoice, key) and key not in {"id", "fields", "validation_results"}:
            setattr(invoice, key, value)

    db.commit()
    db.refresh(invoice)

    return invoice


def delete_invoice(db: Session, invoice_id: int):
    invoice = get_invoice(db, invoice_id)

    if invoice is None:
        return False

    db.delete(invoice)
    db.commit()

    return True


# EXTRACTED FIELD OPERATIONS 

def create_extracted_field(
    db: Session,
    invoice_id: int,
    field_name: str,
    extracted_value: str = None,
    confidence: float = None
):
    field = ExtractedField(
        invoice_id=invoice_id,
        field_name=field_name,
        extracted_value=extracted_value,
        confidence=confidence
    )

    db.add(field)
    db.commit()
    db.refresh(field)

    return field


def update_extracted_field(
    db: Session,
    field_id: int,
    corrected_value: str
):
    field = db.query(ExtractedField).filter(
        ExtractedField.id == field_id
    ).first()

    if field is None:
        return None

    field.corrected_value = corrected_value

    db.commit()
    db.refresh(field)

    return field


def create_validation_result(
    db: Session,
    invoice_id: int,
    rule: str,
    passed: bool,
    message: str = None
):
    result = ValidationResult(
        invoice_id=invoice_id,
        rule=rule,
        passed=passed,
        message=message
    )

    db.add(result)
    db.commit()
    db.refresh(result)

    return result


def get_validation_results(db: Session, invoice_id: int):
    return db.query(ValidationResult).filter(
        ValidationResult.invoice_id == invoice_id
    ).all()
