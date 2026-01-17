from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey

class CryptoEngine:
    @staticmethod
    def load_private_key(pem_bytes: bytes, password: str = None) -> RSAPrivateKey:
        return serialization.load_pem_private_key(
            pem_bytes,
            password=password.encode() if password else None
        )
    
    @staticmethod
    def load_public_key(pem_bytes: bytes) -> RSAPublicKey:
        return serialization.load_pem_public_key(pem_bytes)
    
    @staticmethod
    def compute_hash(data: bytes) -> bytes:
        digest = hashes.Hash(hashes.SHA256())
        digest.update(data)
        return digest.finalize()
    
    @staticmethod
    def sign_data(data: bytes, private_key: RSAPrivateKey) -> bytes:
        # Compute hash
        hash_bytes = CryptoEngine.compute_hash(data)

        # Sign Hash
        signature = private_key.sign(
            hash_bytes,
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        return signature
    
    @staticmethod
    def verify_signature(data: bytes, signature: bytes, public_key: RSAPublicKey) -> bool:
        hash_bytes = CryptoEngine.compute_hash(data)
        try:
            public_key.verify(
                signature,
                hash_bytes,
                padding.PKCS1v15(),
                hashes.SHA256()
            )
            return True
        except Exception:
            return False
        
    @staticmethod
    def get_public_key_from_cert(cert_pem: str) -> RSAPublicKey:
        cert = x509.load_pem_x509_certificate(cert_pem.encode(), default_backend())
        return cert.public_key()