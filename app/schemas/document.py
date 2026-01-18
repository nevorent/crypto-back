from pydantic import BaseModel

class DocumentInfo(BaseModel):
    id: int
    filename: str
    status: str

    class Config:
        from_attributes = True

class DocumentInfoOut(DocumentInfo):
    created_at: str

    class Config:
        from_attributes = True

class DocumentOut(DocumentInfoOut):
    mime_type: str

    class Config:
        from_attributes = True