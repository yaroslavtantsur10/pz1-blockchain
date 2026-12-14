
import hashlib
import json
import time

from blockchain.merkle import merkle_root


class Block:
    def __init__(
        self,
        index,
        previous_hash,
        transactions,
        difficulty=2,
        timestamp=None,
        nonce=0,
        miner_address=None,
        reward="0"
    ):
        self.index = index
        self.timestamp = (
            int(time.time())
            if timestamp is None
            else timestamp
        )
        self.previous_hash = previous_hash
        self.transactions = transactions
        self.merkle_root = merkle_root(transactions)
        self.difficulty = difficulty
        self.nonce = nonce

        # Адрес майнера и награда за создание блока
        self.miner_address = miner_address
        self.reward = str(reward)

    def header(self):
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root,
            "difficulty": self.difficulty,
            "nonce": self.nonce,
            "miner_address": self.miner_address,
            "reward": self.reward
        }

    def calculate_hash(self):
        encoded = json.dumps(
            self.header(),
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

        return hashlib.sha256(encoded).hexdigest()

    def mine(self):
        target = "0" * self.difficulty

        while not self.calculate_hash().startswith(target):
            self.nonce += 1

        return self.calculate_hash()

    def is_valid(self):
        # Проверка корня дерева Меркла
        if self.merkle_root != merkle_root(self.transactions):
            return False

        # Проверка сложности Proof of Work
        if type(self.difficulty) is not int:
            return False

        if not 1 <= self.difficulty <= 6:
            return False

        # Проверка хеша блока
        return self.calculate_hash().startswith(
            "0" * self.difficulty
        )
