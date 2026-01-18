import datetime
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

    async def sign_document(self, document_id: int, key_file: UploadFile, user: User, key_password: str = None, padding_mode: str = "PKCS1v15"):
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

        # Update Document Status
        doc.status = "signed"

        stmt = select(Certificate).where(
            Certificate.user_id == user.id,
            Certificate.is_revoked == False
        )
        cert = (await self.db.execute(stmt)).scalars().first()

        new_sig = Signature(
            user_id=user.id,
            document_id=doc.id,
            signature_data=signature_bytes,
            signed_at=datetime.datetime.now(datetime.timezone.utc),
            certificate_id=cert.id if cert else None,
            padding_mode=padding_mode
        )
        self.db.add(new_sig)

        await self.db.commit()
        return new_sig
    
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
            if sig.certificate_id:
                cert = await self.db.get(Certificate, sig.certificate_id)
            else:
                cert_query = select(Certificate).where(
                    Certificate.user_id == sig.user_id,
                    Certificate.is_revoked == False
                ).order_by(Certificate.created_at.desc())

                cert_result = await self.db.execute(cert_query)
                cert = cert_result.scalars().first()

            if not cert:
                verification_results.append({
                    "status": "INVALID",
                    "reason": "Signer Certificate Not Found"
                })
                continue

            # Perform the Math
            try:
                public_key = CryptoEngine.get_public_key_from_cert(cert.pem_content)
                is_valid = CryptoEngine.verify_signature(doc.content, sig.signature_data, public_key, padding_mode=sig.padding_mode)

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