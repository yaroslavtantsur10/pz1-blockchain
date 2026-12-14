
import json
from pathlib import Path

from blockchain.block import Block
from blockchain.chain import Blockchain
from blockchain.transaction import Transaction


def save_blockchain(chain, filename):
    data = {
        "difficulty": chain.difficulty,
        "blocks": []
    }

    for block in chain.chain:
        block_data = {
            "index": block.index,
            "timestamp": block.timestamp,
            "previous_hash": block.previous_hash,
            "difficulty": block.difficulty,
            "nonce": block.nonce,
            "merkle_root": block.merkle_root,
            "miner_address": block.miner_address,
            "reward": block.reward,
            "transactions": [
                tx.to_dict()
                for tx in block.transactions
            ]
        }

        data["blocks"].append(block_data)

    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def load_blockchain(filename):
    with open(filename, "r", encoding="utf-8") as file:
        data = json.load(file)

    chain = Blockchain(difficulty=data["difficulty"])
    loaded_blocks = []

    for item in data["blocks"]:
        transactions = [
            Transaction(
                sender=tx["sender"],
                recipient=tx["recipient"],
                amount=tx["amount"],
                fee=tx["fee"],
                nonce=tx["nonce"],
                public_key=tx["public_key"],
                signature=tx["signature"]
            )
            for tx in item["transactions"]
        ]

        block = Block(
            index=item["index"],
            previous_hash=item["previous_hash"],
            transactions=transactions,
            difficulty=item["difficulty"],
            timestamp=item["timestamp"],
            nonce=item["nonce"],
            miner_address=item["miner_address"],
            reward=item["reward"]
        )

        # Проверяем, что сохранённый корень Меркла
        # совпадает с вычисленным
        if block.merkle_root != item["merkle_root"]:
            raise ValueError("Invalid Merkle root in saved file")

        loaded_blocks.append(block)

    chain.chain = loaded_blocks

    # Нельзя принимать повреждённую цепочку
    if not chain.is_valid():
        raise ValueError("Invalid blockchain data")

    return chain
