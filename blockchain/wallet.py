
import hashlib

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives import serialization


class Wallet:
    def __init__(self):
        # Генерация приватного и публичного ключей
        self.private_key = Ed25519PrivateKey.generate()
        self.public_key = self.private_key.public_key()

        # Получение адреса кошелька
        self.address = hashlib.sha256(
            self.get_public_key_bytes()
        ).hexdigest()

    def get_public_key_bytes(self):
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )

    def sign(self, message: bytes) -> bytes:
        # Подписание данных приватным ключом
        return self.private_key.sign(message)

    @staticmethod
    def verify(public_key_bytes, message, signature):
        # Проверка цифровой подписи
        try:
            public_key = Ed25519PublicKey.from_public_bytes(
                public_key_bytes
            )
            public_key.verify(signature, message)
            return True
        except (ValueError, TypeError):
            return False
        except Exception:
            return False
