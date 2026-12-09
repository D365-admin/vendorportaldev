from fastapi import APIRouter

from app.schemas.rfqfileattachment import RFQLineAttachmentDownloadRequest
from app.services.rfqattchment_service import fetch_rfq_line_attachment

router = APIRouter(
    prefix="/rfq",
    tags=["RFQ Attachments"]
)


@router.post("/line/attachment/download")
def download_rfq_line_attachment(payload: RFQLineAttachmentDownloadRequest):
    return fetch_rfq_line_attachment(payload)