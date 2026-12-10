from typing import List
from io import BytesIO
from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File
from app.models.schemas import (
    ImportPreviewResponse,
    ImportConfirmRequest,
    ImportConfirmResponse,
    TransactionCreate,
    TransactionSource,
    TransactionStatus
)
from app.services.data_store import db
from app.services.statement_parser import StatementParser
from app.api.deps import get_current_user

router = APIRouter(prefix="/import", tags=["Statement Import"])

@router.post("/preview", response_model=ImportPreviewResponse)
async def preview_statement(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Parse CSV/TXT, XLSX Excel, text-based PDF, or DOCX bank statements.
    Scanned/image-only PDFs require OCR and are rejected with a helpful message.
    """
    filename = (file.filename or "").lower()
    extension = filename.rsplit(".", 1)[-1] if "." in filename else ""
    if extension not in {"csv", "txt", "xlsx", "pdf", "docx"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supported formats: CSV, TXT, XLSX, text-based PDF, and DOCX."
        )

    content_bytes = await file.read()
    if not content_bytes:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(content_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File is too large. Maximum size is 10 MB.")

    user_id = current_user["uid"]
    contacts = db.get_contacts(user_id)
    transactions = db.get_transactions(user_id)

    try:
        if extension == "pdf":
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(content_bytes))
            extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
            if not extracted.strip():
                raise HTTPException(
                    status_code=422,
                    detail="This PDF contains no selectable text. Scanned PDFs need OCR; please export a text-based statement or CSV."
                )
            preview = StatementParser.parse_statement_text(extracted, contacts, transactions)
        elif extension == "xlsx":
            preview = StatementParser.parse_xlsx_bytes(content_bytes, contacts, transactions)
        elif extension == "docx":
            from docx import Document
            document = Document(BytesIO(content_bytes))
            paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
            table_lines = []
            for table in document.tables:
                for row in table.rows:
                    table_lines.append(",".join(cell.text.replace(",", " ") for cell in row.cells))
            extracted = "\n".join(paragraphs + table_lines)
            if not extracted.strip():
                raise HTTPException(status_code=422, detail="No readable text was found in this Word document.")
            preview = StatementParser.parse_statement_text(extracted, contacts, transactions)
        else:
            csv_text = content_bytes.decode("utf-8-sig", errors="replace")
            preview = StatementParser.parse_csv_content(csv_text, contacts, transactions)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not read this {extension.upper()} file: {str(exc)}")

    return preview

@router.post("/confirm", response_model=ImportConfirmResponse)
def confirm_import(
    payload: ImportConfirmRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Confirm and commit reviewed statement transactions into the user's ledger.
    """
    user_id = current_user["uid"]
    created_items = []

    for item in payload.transactions:
        # Validate contact exists or fallback
        contact = db.get_contact(user_id, item.contact_id)
        if not contact:
            continue

        created = db.create_transaction(user_id, TransactionCreate(
            contact_id=item.contact_id,
            amount=item.amount,
            direction=item.direction,
            classification=item.classification,
            payment_method=item.payment_method,
            reference_id=item.reference_id,
            transaction_date=item.transaction_date,
            description=item.description,
            source=TransactionSource.STATEMENT_IMPORT,
            status=TransactionStatus.CONFIRMED,
            confidence=1.0
        ))
        created_items.append(created)

    return ImportConfirmResponse(
        imported_count=len(created_items),
        created_transactions=created_items
    )
