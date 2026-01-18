import datetime
from typing import Tuple
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pki import Certificate
from app.models.user import User
from app.repositories.certificate_repository import CertificateRepository
from app.schemas.pki import PKIResponse
from app.services.crypto_engine import CryptoEngine
from app.core.concurrency import run_in_thread


class CertificateService:
    def __init__(self, db: AsyncSession):
        self.cert_repo = CertificateRepository(db)
    

    def _build_self_signed_sync(self, private_key, username: str, email: str) -> Tuple[x509.Certificate, str]:
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, username),
            x509.NameAttribute(NameOID.EMAIL_ADDRESS, email),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"SecureDoc Simulated CA"),
            x509.NameAttribute(NameOID.COUNTRY_NAME, u"RO"),
        ])

        cert_obj = x509.CertificateBuilder().subject_name(
            subject
        ).issuer_name(
            issuer
        ).public_key(
            private_key.public_key()
        ).serial_number(
            x509.random_serial_number()
        ).not_valid_before(
            datetime.datetime.now(datetime.timezone.utc)
        ).not_valid_after(
            datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=365)
        ).sign(private_key, hashes.SHA256())
        
        cert_pem = cert_obj.public_bytes(serialization.Encoding.PEM).decode('utf-8')

        return cert_obj, cert_pem
    

    async def create_identity_for_user(self, user: User, key_size: int = 2048, public_exponent: int = 65537, key_password: str = None) -> PKIResponse:
        # Key Generation
        private_key = await CryptoEngine.generate_key_pair(key_size, public_exponent)

        # Certificate Construction
        cert_obj, cert_pem = await run_in_thread(
            self._build_self_signed_sync, 
            private_key, 
            user.username, 
            user.email
        )

        # Private Key Serialization
        private_key_pem = await run_in_thread(
            private_key.private_bytes,
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(key_password.encode()) if key_password else serialization.NoEncryption()
        )
        private_key_pem_str = private_key_pem.decode('utf-8')

        # Save to DB
        db_cert = Certificate(
            user_id=user.id,
            serial_number=str(cert_obj.serial_number),
            subject=user.username,
            issuer="SecureDoc Simulated CA",
            pem_content=cert_pem,
            valid_from=cert_obj.not_valid_before_utc,
            valid_to=cert_obj.not_valid_after_utc,
            is_revoked=False
        )
        await self.cert_repo.create(db_cert)

        return PKIResponse(
            private_key=private_key_pem_str,
            certificate=cert_pem
        )
