import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, UploadFile

from app.models.signature import Signature
from app.repositories.document_repository import DocumentRepository
from app.repositories.certificate_repository import CertificateRepository
from app.services.crypto_engine import CryptoEngine
from app.models.user import User

class SigningService:
    def __init__(self, db: AsyncSession):
        self.doc_repo = DocumentRepository(db)
        self.cert_repo = CertificateRepository(db)

    async def sign_document(self, document_id: int, key_file: UploadFile, user: User, key_password: str = None, padding_mode: str = "PKCS1v15"):
        # Fetch document
        doc = await self.doc_repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Load Private Key
        try:
            key_bytes = await key_file.read()
            private_key = await CryptoEngine.load_private_key(key_bytes, key_password)
        except Exception as e:
            raise HTTPException(status_code=400, detail="Invalid Private Key or Password")
        
        # Cryptographic Signing
        signature_bytes = await CryptoEngine.sign_data(doc.content, private_key, padding_mode)

        # Fetch User's Active Certificate
        cert = await self.cert_repo.get_active_by_user(user.id)

        # Save Signature & Update Status
        new_sig = Signature(
            user_id=user.id,
            document_id=doc.id,
            signature_data=signature_bytes,
            signed_at=datetime.datetime.now(datetime.timezone.utc),
            certificate_id=cert.id if cert else None,
            padding_mode=padding_mode
        )

        await self.doc_repo.add_signature(new_sig)
        await self.doc_repo.mark_as_signed(doc.id)

        return new_sig
    
    async def verify_signature(self, document_id: int):
        doc = await self.doc_repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        
        verification_results = []

        for sig in doc.signatures:
            # Resolve Certificate
            if sig.certificate_id:
                cert = await self.cert_repo.get_by_id(sig.certificate_id)
            else:
                cert = await self.cert_repo.get_active_by_user(sig.user_id)

            if not cert:
                verification_results.append({
                    "status": "INVALID",
                    "reason": "Signer Certificate Not Found"
                })
                continue

            # Verify
            try:
                public_key = await CryptoEngine.get_public_key_from_cert(cert.pem_content)
                is_valid = await CryptoEngine.verify_signature(
                    doc.content, 
                    sig.signature_data, 
                    public_key, 
                    padding_mode=sig.padding_mode
                )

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