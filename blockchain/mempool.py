
from decimal import Decimal


class Mempool:
    def __init__(self):
        self.transactions = []

    def add_transaction(self, tx, get_balance, get_nonce,
                        confirmed_ids=None):
        # Проверка цифровой подписи
        if not tx.is_valid():
            return False, "Invalid signature or transaction"

        tx_id = tx.calculate_hash()
        confirmed_ids = confirmed_ids or set()

        # Проверка повторной транзакции
        if tx_id in confirmed_ids:
            return False, "Transaction already confirmed"

        if any(t.calculate_hash() == tx_id
               for t in self.transactions):
            return False, "Duplicate transaction"

        # Проверка последовательности nonce
        sender_pending = [
            t for t in self.transactions
            if t.sender == tx.sender
        ]

        expected_nonce = (
            get_nonce(tx.sender) + len(sender_pending)
        )

        if tx.nonce != expected_nonce:
            return False, (
                f"Invalid nonce: expected {expected_nonce}"
            )

        # Проверка доступного баланса
        pending_cost = sum(
            (
                Decimal(t.amount) + Decimal(t.fee)
                for t in sender_pending
            ),
            Decimal("0")
        )

        available = (
            Decimal(str(get_balance(tx.sender)))
            - pending_cost
        )

        required = Decimal(tx.amount) + Decimal(tx.fee)

        if required > available:
            return False, "Insufficient balance"

        self.transactions.append(tx)
        return True, "Transaction added to mempool"

    def remove_transactions(self, transactions):
        ids = {tx.calculate_hash() for tx in transactions}

        self.transactions = [
            tx for tx in self.transactions
            if tx.calculate_hash() not in ids
        ]

    def get_transactions(self):
        return list(self.transactions)
