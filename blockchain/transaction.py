
import hashlib
import json
from decimal import Decimal, InvalidOperation

from blockchain.wallet import Wallet


class Transaction:
    COINBASE_SENDER = "COINBASE"

    def __init__(
        self,
        sender,
        recipient,
        amount,
        fee,
        nonce,
        public_key=None,
        signature=None
    ):
        self.sender = sender
        self.recipient = recipient
        self.amount = str(amount)
        self.fee = str(fee)
        self.nonce = nonce
        self.public_key = public_key
        self.signature = signature

    @classmethod
    def create_coinbase(cls, recipient, amount, block_index):
        return cls(
            sender=cls.COINBASE_SENDER,
            recipient=recipient,
            amount=amount,
            fee="0",
            nonce=block_index,
            public_key=None,
            signature=None
        )

    def is_coinbase(self):
        return self.sender == self.COINBASE_SENDER

    def to_dict(self, include_signature=True):
        data = {
            "sender": self.sender,
            "recipient": self.recipient,
            "amount": self.amount,
            "fee": self.fee,
            "nonce": self.nonce,
            "public_key": self.public_key,
        }

        if include_signature:
            data["signature"] = self.signature

        return data

    def serialize(self):
        # Детерминированная сериализация.
        return json.dumps(
            self.to_dict(include_signature=False),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False
        ).encode("utf-8")

    def calculate_hash(self):
        return hashlib.sha256(
            self.serialize()
        ).hexdigest()

    def sign(self, wallet):
        if self.is_coinbase():
            raise ValueError(
                "Coinbase transactions cannot be signed"
            )

        if self.sender != wallet.address:
            raise ValueError(
                "Wallet does not match sender"
            )

        self.public_key = (
            wallet.get_public_key_bytes().hex()
        )

        self.signature = (
            wallet.sign(self.serialize()).hex()
        )

    def is_valid(self):
        try:
            amount = Decimal(self.amount)
            fee = Decimal(self.fee)

            if not amount.is_finite() or amount <= 0:
                return False

            if not fee.is_finite() or fee < 0:
                return False

            if type(self.nonce) is not int or self.nonce < 0:
                return False

            if (
                not isinstance(self.recipient, str)
                or not self.recipient
            ):
                return False

            # Coinbase не имеет подписи.
            # Проверка суммы награды и номера блока
            # будет выполняться в Blockchain.is_valid().
            if self.is_coinbase():
                return (
                    fee == 0
                    and self.public_key is None
                    and self.signature is None
                )

            if not self.public_key or not self.signature:
                return False

            public_key = bytes.fromhex(self.public_key)
            signature = bytes.fromhex(self.signature)

            address = hashlib.sha256(
                public_key
            ).hexdigest()

            if address != self.sender:
                return False

            return Wallet.verify(
                public_key,
                self.serialize(),
                signature
            )

        except (
            ValueError,
            TypeError,
            InvalidOperation
        ):
            return False
