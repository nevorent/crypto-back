from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, UploadFile
from app.models.document import Document
from app.models.signature import Signature
from app.models.user import User
from app.services.crypto_engine import CryptoEngine

class SigningService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def sign_document(self, document_id: int, key_file: UploadFile, user: User, key_password: str = None):
        # Fetch document
        doc = await self.db.get(Document, document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Load the Private Key
        try:
            key_bytes = await key_file.read()
            private_key = CryptoEngine.load_private_key(key_bytes, key_password)
        except Exception as e:
            raise HTTPException(status_code=400, detail="Invalid Private Key or Password")
        
        # Perform Cryptographic Signing
        signature_bytes = CryptoEngine.sign_data(doc.content, private_key)

        # Save Signature to DB
        db_signature = Signature(
            document_id=document_id,
            user_id=user.id,
            signature_data=signature_bytes
        )
        self.db.add(db_signature)

        # Update Document Status
        doc.status = "signed"

        await self.db.commit()
        return db_signature