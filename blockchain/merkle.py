
import hashlib


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def merkle_root(transactions):
    # Пустой список транзакций
    if not transactions:
        return sha256(b"")

    # Хешируем каждую транзакцию
    hashes = [
        tx.calculate_hash()
        for tx in transactions
    ]

    # Объединяем хеши попарно
    while len(hashes) > 1:
        if len(hashes) % 2 != 0:
            hashes.append(hashes[-1])

        new_level = []

        for i in range(0, len(hashes), 2):
            combined = bytes.fromhex(hashes[i]) + bytes.fromhex(hashes[i + 1])
            new_level.append(sha256(combined))

        hashes = new_level

    return hashes[0]
