from fastapi import HTTPException
from fastapi.responses import StreamingResponse
import io

from app.db.base import get_connection
from app.core.config import settings

SCHEMA = settings.DB_SCHEMA
DOCUMENT_TABLE = f"{SCHEMA}.HIQ_VendorPortalDocument"


def fetch_rfq_line_attachment(payload):
    query = f"""
        SELECT TOP 1
            FileName,
            ContentType,
            FileContent
        FROM {DOCUMENT_TABLE} WITH (NOLOCK)
        WHERE DocumentType = 3
          AND UPPER(ReferenceId) = UPPER(?)
          AND ReferenceLineId = ?
          AND SourceRecId = ?
          AND UPPER(FileName) = UPPER(?)
        ORDER BY Id DESC
    """

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            query,
            (
                payload.rfqId,
                payload.lineNumber,
                payload.recId,
                payload.fileName
            )
        )
        row = cursor.fetchone()

    if not row:
        raise HTTPException(
            status_code=404,
            detail="RFQ line attachment not found"
        )

    file_bytes = row.FileContent

    if isinstance(file_bytes, str):
        file_bytes = bytes.fromhex(
            file_bytes.replace("0x", "").replace("0X", "")
        )
    elif isinstance(file_bytes, memoryview):
        file_bytes = bytes(file_bytes)

    file_name = row.FileName or payload.fileName
    content_type = row.ContentType or "application/octet-stream"

    return StreamingResponse(
        io.BytesIO(file_bytes),
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{file_name}"'
        }
    )