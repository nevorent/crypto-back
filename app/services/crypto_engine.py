import hashlib
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, utils
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey, generate_private_key

from app.core.concurrency import run_in_thread


class CryptoEngine:

    @staticmethod
    async def generate_key_pair(key_size: int = 2048, public_exponent: int = 65537) -> RSAPrivateKey:
        def _generate():
            return generate_private_key(
                public_exponent=public_exponent,
                key_size=key_size
            )
        return await run_in_thread(_generate)
    

    @staticmethod
    async def load_private_key(pem_bytes: bytes, password: str = None) -> RSAPrivateKey:
        def _load():
            return serialization.load_pem_private_key(
                pem_bytes,
                password=password.encode() if password else None
            )
        return await run_in_thread(_load)
    
    
    @staticmethod
    async def load_public_key(pem_bytes: bytes) -> RSAPublicKey:
        return await run_in_thread(serialization.load_pem_public_key, pem_bytes)
    

    @staticmethod
    def _compute_hash_sync(data: bytes) -> bytes:
        return hashlib.sha256(data).digest()


    @staticmethod
    async def compute_hash(data: bytes) -> bytes:
        return await run_in_thread(CryptoEngine._compute_hash_sync, data)
    

    @staticmethod
    async def sign_data(data: bytes, private_key: RSAPrivateKey, padding_mode: str = "PKCS1v15") -> bytes:
        def _sign():
            hash_bytes = CryptoEngine._compute_hash_sync(data)
        
            if padding_mode == "PSS":
                pad_instance = padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                )
            else:
                pad_instance = padding.PKCS1v15()

            return private_key.sign(
                hash_bytes,
                pad_instance,
                utils.Prehashed(hashes.SHA256())
            )
        return await run_in_thread(_sign)
    

    @staticmethod
    async def verify_signature(data: bytes, signature: bytes, public_key: RSAPublicKey, padding_mode: str = "PKCS1v15"):
        def _verify():
            hash_bytes = CryptoEngine._compute_hash_sync(data)

            if padding_mode == "PSS":
                pad_instance = padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                )
            else:
                pad_instance = padding.PKCS1v15()

            try:
                public_key.verify(
                    signature,
                    hash_bytes,
                    pad_instance,
                    utils.Prehashed(hashes.SHA256())
                )
                return True
            except Exception:
                return False
            
        return await run_in_thread(_verify)
        
        
    @staticmethod
    async def get_public_key_from_cert(cert_pem: str) -> RSAPublicKey:
        def _extract():
            cert = x509.load_pem_x509_certificate(cert_pem.encode())
            return cert.public_key()
        return await run_in_thread(_extract)
    

    @staticmethod
    async def keys_match(private_key: RSAPrivateKey, cert_pem: str) -> bool:
        def _compare():
            # Load Public Key from Cert
            cert = x509.load_pem_x509_certificate(cert_pem.encode())
            pub_key = cert.public_key()
            
            # Extract Numbers
            priv_numbers = private_key.private_numbers().public_numbers
            pub_numbers = pub_key.public_numbers()

            # Compare n and e
            return (priv_numbers.n == pub_numbers.n) and (priv_numbers.e == pub_numbers.e)

        return await run_in_thread(_compare)