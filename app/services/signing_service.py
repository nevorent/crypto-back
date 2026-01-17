from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, UploadFile
from app.models.document import Document
from app.models.signature import Signature
from app.models.user import User
from app.models.pki import Certificate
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
    
    async def verify_signature(self, document_id: int):
        # Fetch Document with its Signatures
        query = select(Document).options(selectinload(Document.signatures)).where(Document.id == document_id)
        result = await self.db.execute(query)
        doc = result.scalars().first()

        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        
        verification_results = []

        # Iterate through all signatures found on this doc
        for sig in doc.signatures:
            # Find the Public Certificate of the signer
            cert_query = select(Certificate).where(
                Certificate.user_id == sig.user_id,
                Certificate.is_revoked == False
            ).order_by(Certificate.created_at.desc())

            cert_result = await self.db.execute(cert_query)
            cert = cert_result.scalars().first()

            if not cert:
                verification_results.append({
                    "signed_by": f"User ID {sig.user_id}",
                    "status": "INVALID",
                    "reason": "No public certificate found for signer"
                })
                continue

            # Perform the Math
            try:
                public_key = CryptoEngine.get_public_key_from_cert(cert.pem_content)
                is_valid = CryptoEngine.verify_signature(doc.content, sig.signature_data, public_key)

                status_str = "VALID" if is_valid else "INVALID"
                reason = "Signature Verified" if is_valid else "Integrity Check Failed"
            except Exception as e:
                status_str = "ERROR"
                reason = str(e)

            verification_results.append({
                "signed_by": cert.subject,
                "signed_at": sig.signed_at,
                "status": status_str,
                "reason": reason
            })

        return verification_results