from pydantic import BaseModel

class RFQLineAttachmentDownloadRequest(BaseModel):
    rfqId: str
    lineNumber: int
    recId: int
    fileName: str