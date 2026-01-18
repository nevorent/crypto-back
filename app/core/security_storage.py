import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings


class StorageCipher:
    def __init__(self):
        key_hex = getattr(settings, "STORAGE_MASTER_KEY", None)
        if not key_hex:
            self.master_key = AESGCM.generate_key(bit_length=256)
        else:
            self.master_key = bytes.fromhex(key_hex)
            
        self.aesgcm = AESGCM(self.master_key)


    def encrypt(self, data: bytes) -> bytes:
        nonce = os.urandom(12)
        ciphertext = self.aesgcm.encrypt(nonce, data, None)
        return nonce + ciphertext


    def decrypt(self, encrypted_data: bytes) -> bytes:
        if len(encrypted_data) < 28:
            raise ValueError("Data too short to be valid ciphertext")
            
        nonce = encrypted_data[:12]
        ciphertext = encrypted_data[12:]
        return self.aesgcm.decrypt(nonce, ciphertext, None)

storage_cipher = StorageCipher()