import datetime
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.pki import Certificate
from app.models.user import User

class CertificateService:
    def __init__(self, db: AsyncSession):
        self.db = db

    def generate_key_pair(self, key_size: int = 2048, public_exponent: int = 65537):
        if key_size not in [1024, 2048, 4096]:
            raise ValueError("Invalid key size. Allowed: 1024, 2048, 4096")
        
        if public_exponent < 3:
            raise ValueError("Public exponent too small.")

        private_key = rsa.generate_private_key(
            public_exponent=public_exponent,
            key_size=key_size
        )
        return private_key
    
    def create_self_signed_cert(self, private_key, username: str, email: str) -> str:
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, username),
            x509.NameAttribute(NameOID.EMAIL_ADDRESS, email),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"SecureDoc Simulated CA"),
            x509.NameAttribute(NameOID.COUNTRY_NAME, u"RO"),
        ])

        cert = x509.CertificateBuilder().subject_name(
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
            # Valid for 1 year
            datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=365)
        ).sign(private_key, hashes.SHA256())
        
        # Return PEM string
        return cert.public_bytes(serialization.Encoding.PEM).decode('utf-8')
    
    async def create_identity_for_user(self, user: User, key_size: int = 2048, public_exponent: int = 65537) -> dict:
        # Generate key pair
        private_key = self.generate_key_pair(key_size=key_size, public_exponent=public_exponent)

        # Generate Certificate
        cert_pem = self.create_self_signed_cert(private_key, user.username, user.email)

        # Serialize Private Key
        private_key_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ).decode('utf-8')

        # Save Public Certificate to DB
        cert_obj = x509.load_pem_x509_certificate(cert_pem.encode('utf-8'))

        db_cert = Certificate(
            user_id=user.id,
            serial_number=str(cert_obj.serial_number),
            subject=user.username,
            issuer="SecureDoc Simulated CA",
            pem_content=cert_pem,
            valid_from=cert_obj.not_valid_before,
            valid_to=cert_obj.not_valid_after,
            is_revoked=False
        )
        self.db.add(db_cert)
        await self.db.commit()
        await self.db.refresh(db_cert)

        return {
            "private_key": private_key_pem,
            "certificate": cert_pem
        }
