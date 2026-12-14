
from blockchain.block import Block
from blockchain.transaction import Transaction


def transaction_from_dict(data):
    return Transaction(
        sender=data["sender"],
        recipient=data["recipient"],
        amount=data["amount"],
        fee=data["fee"],
        nonce=data["nonce"],
        public_key=data["public_key"],
        signature=data["signature"]
    )


def block_from_dict(data):
    transactions = [
        transaction_from_dict(item)
        for item in data["transactions"]
    ]

    block = Block(
        index=data["index"],
        previous_hash=data["previous_hash"],
        transactions=transactions,
        difficulty=data["difficulty"],
        timestamp=data["timestamp"],
        nonce=data["nonce"],
        miner_address=data["miner_address"],
        reward=data["reward"]
    )

    # Не доверяем корню Меркла из сети
    if block.merkle_root != data["merkle_root"]:
        raise ValueError("Invalid Merkle root")

    if not block.is_valid():
        raise ValueError("Invalid block")

    return block
