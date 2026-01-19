import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import UploadFile

from app.core.extensions import BusinessRuleViolation, EntityNotFound, PermissionDenied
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
            raise EntityNotFound("Document")
        
        if doc.owner_id != user.id:
            raise PermissionDenied("You can only sign documents that you own")
        
        # Fetch Content
        doc_content = await self.doc_repo.get_document_content(document_id)
        if not doc_content:
            raise BusinessRuleViolation("Failed to retrieve document content (Decryption Error)")
        
        # Secure Key Loading
        try:
            key_bytes = await key_file.read()
            private_key = await CryptoEngine.load_private_key(key_bytes, key_password)

            del key_bytes
        except Exception:
            raise BusinessRuleViolation("Invalid private key or password")
        
        # Fetch Active Identity
        active_cert = await self.cert_repo.get_active_by_user(user.id)
        if not active_cert:
            raise BusinessRuleViolation("No active certificate found. Please generate a new identity.")
        
        is_match = await CryptoEngine.keys_match(private_key, active_cert.pem_content)

        if not is_match:
            raise BusinessRuleViolation(
                "The provided Private Key does not match your current Active Certificate."
                "If you regenerated your identity, you must use the new Private Key."
            )

        # Sign
        signature_bytes = await CryptoEngine.sign_data(doc_content, private_key, padding_mode)

        # Explicit Cleanup
        del private_key

        # Save Signature & Update Status
        new_sig = Signature(
            user_id=user.id,
            document_id=doc.id,
            signature_data=signature_bytes,
            signed_at=datetime.datetime.now(datetime.timezone.utc),
            certificate_id=active_cert.id,
            padding_mode=padding_mode
        )

        await self.doc_repo.upsert_signature(new_sig)
        await self.doc_repo.mark_as_signed(doc.id)
    

    async def verify_signature(self, document_id: int, sender_id: int):
        # Fetch Document and Signature
        doc = await self.doc_repo.get_by_id(document_id)

        if not doc:
            raise EntityNotFound("Document")
        
        # Check if Signature exists
        if not doc.signature:
            return {
                "status": "INVALID",
                "reason": "No signature found for this document"
            }
        
        # Check Owner/Sender Match
        if doc.signature.user_id != sender_id:
            return {
                "status": "INVALID",
                "reason": "Signature does not belong to the sender"
            }

        # Get Certificate
        if doc.signature.certificate_id:
            cert = await self.cert_repo.get_by_id(doc.signature.certificate_id)
        else:
            cert = await self.cert_repo.get_active_by_user(sender_id)

        if not cert:
            return {
                "status": "INVALID",
                "reason": "Certificate not found"
            }
        
        # Ensure timezone awareness for comparison
        sig_time = doc.signature.signed_at
        cert_start = cert.valid_from
        cert_end = cert.valid_to

        if sig_time < cert_start:
            return {
                "status": "INVALID", 
                "reason": f"Signature date ({sig_time}) is before Certificate validity start ({cert_start})."
            }
            
        if sig_time > cert_end:
            return {
                "status": "INVALID", 
                "reason": f"Signature date ({sig_time}) is after Certificate expiration ({cert_end})."
            }

        # Verify Math
        try:
            public_key = await CryptoEngine.get_public_key_from_cert(cert.pem_content)
            is_valid = await CryptoEngine.verify_signature(
                await self.doc_repo.get_document_content(document_id), 
                doc.signature.signature_data, 
                public_key, 
                padding_mode=doc.signature.padding_mode
            )

            if is_valid:
                return {"status": "VALID"}
            else:
                return {
                    "status": "INVALID",
                    "reason": "Integrity check failed"
                }
        except Exception as e:
            raise BusinessRuleViolation(f"Error during signature verification: {str(e)}")