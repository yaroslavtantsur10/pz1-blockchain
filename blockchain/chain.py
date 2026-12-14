
from decimal import Decimal, InvalidOperation

from blockchain.block import Block
from blockchain.mempool import Mempool
from blockchain.transaction import Transaction


class Blockchain:
    MINING_REWARD = Decimal("50")

    ADJUSTMENT_INTERVAL = 5
    TARGET_BLOCK_TIME = 10
    MIN_DIFFICULTY = 1
    MAX_DIFFICULTY = 6

    def __init__(self, difficulty=2):
        if type(difficulty) is not int or not (
            self.MIN_DIFFICULTY <= difficulty <= self.MAX_DIFFICULTY
        ):
            raise ValueError("Invalid initial difficulty")

        self.difficulty = difficulty
        self.chain = []
        self.mempool = Mempool()

        genesis = Block(
            index=0,
            previous_hash="0" * 64,
            transactions=[],
            difficulty=difficulty,
            timestamp=0
        )

        genesis.mine()
        self.chain.append(genesis)

    def expected_difficulty(self, previous_blocks=None):
        if previous_blocks is None:
            previous_blocks = self.chain

        next_index = len(previous_blocks)
        previous = previous_blocks[-1]

        # Пересчитываем сложность каждые K блоков.
        if next_index % self.ADJUSTMENT_INTERVAL != 0:
            return previous.difficulty

        # Генезис-блок имеет timestamp=0,
        # поэтому не используем его при измерении времени.
        start_index = max(
            1,
            next_index - self.ADJUSTMENT_INTERVAL
        )

        start_block = previous_blocks[start_index]

        actual_time = (
            previous.timestamp - start_block.timestamp
        )

        intervals = next_index - 1 - start_index

        expected_time = (
            intervals * self.TARGET_BLOCK_TIME
        )

        difficulty = previous.difficulty

        if actual_time < expected_time / 2:
            difficulty += 1
        elif actual_time > expected_time * 2:
            difficulty -= 1

        return max(
            self.MIN_DIFFICULTY,
            min(self.MAX_DIFFICULTY, difficulty)
        )

    def get_balance(self, address):
        balance = Decimal("0")

        for block in self.chain[1:]:
            # Награда учитывается только здесь.
            # Coinbase не обрабатываем как обычный перевод,
            # чтобы не начислить награду дважды.
            if block.miner_address == address:
                balance += Decimal(block.reward)

            for tx in block.transactions:
                if tx.is_coinbase():
                    continue

                if tx.sender == address:
                    balance -= (
                        Decimal(tx.amount)
                        + Decimal(tx.fee)
                    )

                if tx.recipient == address:
                    balance += Decimal(tx.amount)

        return balance

    def get_nonce(self, address):
        count = 0

        for block in self.chain[1:]:
            for tx in block.transactions:
                if tx.is_coinbase():
                    continue

                if tx.sender == address:
                    count += 1

        return count

    def confirmed_transaction_ids(self):
        return {
            tx.calculate_hash()
            for block in self.chain
            for tx in block.transactions
        }

    def add_transaction(self, tx):
        # Coinbase создаётся только при майнинге.
        # Пользователь не может отправить её в мемпул.
        if tx.is_coinbase():
            return False, "Coinbase cannot enter mempool"

        return self.mempool.add_transaction(
            tx,
            self.get_balance,
            self.get_nonce,
            self.confirmed_transaction_ids()
        )

    def mine_pending(self, miner_address):
        pending_transactions = (
            self.mempool.get_transactions()
        )

        total_fees = sum(
            (
                Decimal(tx.fee)
                for tx in pending_transactions
            ),
            Decimal("0")
        )

        reward = self.MINING_REWARD + total_fees
        block_index = len(self.chain)

        # Специальная транзакция награды.
        coinbase = Transaction.create_coinbase(
            recipient=miner_address,
            amount=str(reward),
            block_index=block_index
        )

        # Coinbase всегда первая в блоке.
        transactions = [
            coinbase
        ] + pending_transactions

        previous = self.chain[-1]

        block = Block(
            index=block_index,
            previous_hash=previous.calculate_hash(),
            transactions=transactions,
            difficulty=self.expected_difficulty(),
            miner_address=miner_address,
            reward=str(reward)
        )

        block.mine()
        self.chain.append(block)

        self.mempool.remove_transactions(
            pending_transactions
        )

        return block

    @staticmethod
    def block_work(block):
        # Один дополнительный ноль в hex-хеше
        # означает примерно в 16 раз больше работы.
        return 16 ** block.difficulty

    def total_work(self):
        # Генезис-блок не учитываем.
        return sum(
            self.block_work(block)
            for block in self.chain[1:]
        )

    def replace_chain(self, candidate_blocks):
        if not candidate_blocks:
            return False, "Empty candidate chain"

        candidate = Blockchain(
            difficulty=self.difficulty
        )

        candidate.chain = list(candidate_blocks)

        # Сравниваем генезис-блоки.
        if (
            candidate.chain[0].calculate_hash()
            != self.chain[0].calculate_hash()
        ):
            return False, "Different genesis block"

        # Нельзя принимать невалидную цепочку.
        if not candidate.is_valid():
            return False, "Invalid candidate chain"

        # Выбираем по суммарной работе,
        # а не только по количеству блоков.
        if candidate.total_work() <= self.total_work():
            return False, "Candidate has insufficient work"

        old_blocks = self.chain[1:]
        old_pending = self.mempool.get_transactions()

        self.chain = list(candidate.chain)
        self.mempool = Mempool()

        confirmed_ids = (
            self.confirmed_transaction_ids()
        )

        transactions_to_restore = list(old_pending)

        # Возвращаем транзакции из отброшенных блоков.
        # Coinbase возвращать нельзя.
        for block in old_blocks:
            for tx in block.transactions:
                if tx.is_coinbase():
                    continue

                if tx.calculate_hash() not in confirmed_ids:
                    transactions_to_restore.append(tx)

        # Каждая транзакция снова проходит
        # проверку подписи, баланса и nonce.
        for tx in transactions_to_restore:
            self.add_transaction(tx)

        return True, "Chain replaced successfully"

    def is_valid(self):
        if not self.chain:
            return False

        balances = {}
        nonces = {}
        confirmed_ids = set()

        for i, block in enumerate(self.chain):
            # Проверка хеша, PoW и Merkle root.
            if not block.is_valid():
                return False

            if block.index != i:
                return False

            # Проверка генезис-блока.
            if i == 0:
                if block.difficulty != self.difficulty:
                    return False

                if block.previous_hash != "0" * 64:
                    return False

                if block.timestamp != 0:
                    return False

                if block.transactions:
                    return False

                if block.miner_address is not None:
                    return False

                if block.reward != "0":
                    return False

                continue

            previous = self.chain[i - 1]

            # Проверка связи между блоками.
            if (
                block.previous_hash
                != previous.calculate_hash()
            ):
                return False

            # Проверка корректировки сложности.
            expected = self.expected_difficulty(
                self.chain[:i]
            )

            if block.difficulty != expected:
                return False

            if not isinstance(
                block.miner_address,
                str
            ):
                return False

            if len(block.miner_address) != 64:
                return False

            # Каждый обычный блок обязан иметь
            # ровно одну coinbase-транзакцию.
            coinbase_transactions = [
                tx
                for tx in block.transactions
                if tx.is_coinbase()
            ]

            if len(coinbase_transactions) != 1:
                return False

            # Coinbase обязательно первая.
            coinbase = block.transactions[0]

            if not coinbase.is_coinbase():
                return False

            if not coinbase.is_valid():
                return False

            # Получатель награды — майнер блока.
            if (
                coinbase.recipient
                != block.miner_address
            ):
                return False

            # Coinbase привязана к номеру блока.
            if coinbase.nonce != block.index:
                return False

            total_fees = Decimal("0")

            # Проверяем обычные транзакции.
            for tx in block.transactions[1:]:
                if tx.is_coinbase():
                    return False

                if not tx.is_valid():
                    return False

                tx_id = tx.calculate_hash()

                # Повторно подтверждать транзакцию нельзя.
                if tx_id in confirmed_ids:
                    return False

                confirmed_ids.add(tx_id)

                expected_nonce = nonces.get(
                    tx.sender,
                    0
                )

                if tx.nonce != expected_nonce:
                    return False

                try:
                    amount = Decimal(tx.amount)
                    fee = Decimal(tx.fee)
                except (
                    ValueError,
                    TypeError,
                    InvalidOperation
                ):
                    return False

                required = amount + fee

                sender_balance = balances.get(
                    tx.sender,
                    Decimal("0")
                )

                # Запрещаем тратить больше,
                # чем есть на балансе.
                if sender_balance < required:
                    return False

                balances[tx.sender] = (
                    sender_balance - required
                )

                balances[tx.recipient] = (
                    balances.get(
                        tx.recipient,
                        Decimal("0")
                    ) + amount
                )

                nonces[tx.sender] = (
                    expected_nonce + 1
                )

                total_fees += fee

            # Награда должна быть ровно
            # 50 монет плюс комиссии.
            expected_reward = (
                self.MINING_REWARD + total_fees
            )

            try:
                actual_reward = Decimal(
                    block.reward
                )

                coinbase_amount = Decimal(
                    coinbase.amount
                )
            except (
                ValueError,
                TypeError,
                InvalidOperation
            ):
                return False

            if not actual_reward.is_finite():
                return False

            if not coinbase_amount.is_finite():
                return False

            if actual_reward != expected_reward:
                return False

            if coinbase_amount != expected_reward:
                return False

            # Coinbase тоже должна иметь
            # уникальный идентификатор.
            coinbase_id = coinbase.calculate_hash()

            if coinbase_id in confirmed_ids:
                return False

            confirmed_ids.add(coinbase_id)

            # Начисляем награду майнеру один раз.
            balances[block.miner_address] = (
                balances.get(
                    block.miner_address,
                    Decimal("0")
                ) + expected_reward
            )

        return True
