
from blockchain.wallet import Wallet
from blockchain.merkle import merkle_root

def test_wallet_creation():
    wallet = Wallet()

    assert len(wallet.address) == 64
    print("Wallet created:", wallet.address)


def test_signature():
    wallet = Wallet()
    message = b"Hello Blockchain"

    signature = wallet.sign(message)

    assert Wallet.verify(
        wallet.get_public_key_bytes(),
        message,
        signature
    )

    print("Signature is valid!")


def test_invalid_signature():
    wallet = Wallet()
    message = b"Hello Blockchain"

    signature = wallet.sign(message)

    assert not Wallet.verify(
        wallet.get_public_key_bytes(),
        b"Fake message",
        signature
    )

    print("Invalid signature rejected!")


from blockchain.transaction import Transaction


def test_transaction_creation():
    alice = Wallet()
    bob = Wallet()

    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="0.5",
        nonce=0
    )

    tx.sign(alice)

    assert tx.is_valid()
    print("Transaction created successfully!")


def test_transaction_tampering():
    alice = Wallet()
    bob = Wallet()

    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="0.5",
        nonce=0
    )

    tx.sign(alice)

    # Попытка изменить сумму после подписания
    tx.amount = "1000"

    assert not tx.is_valid()
    print("Tampered transaction rejected!")


def test_wrong_sender():
    alice = Wallet()
    bob = Wallet()

    tx = Transaction(
        sender=bob.address,
        recipient=alice.address,
        amount="5",
        fee="0.1",
        nonce=0
    )

    try:
        tx.sign(alice)
        assert False, "Expected ValueError"
    except ValueError:
        print("Wrong sender rejected!")


from blockchain.mempool import Mempool


def make_transaction(sender, recipient, amount, nonce):
    tx = Transaction(
        sender.address,
        recipient.address,
        amount,
        "0",
        nonce
    )
    tx.sign(sender)
    return tx


def test_mempool_valid_transaction():
    alice, bob = Wallet(), Wallet()
    pool = Mempool()

    tx = make_transaction(alice, bob, "30", 0)

    ok, message = pool.add_transaction(
        tx, lambda address: 100, lambda address: 0
    )

    assert ok
    assert len(pool.transactions) == 1


def test_mempool_insufficient_balance():
    alice, bob = Wallet(), Wallet()
    pool = Mempool()

    tx = make_transaction(alice, bob, "150", 0)

    ok, message = pool.add_transaction(
        tx, lambda address: 100, lambda address: 0
    )

    assert not ok
    assert message == "Insufficient balance"


def test_mempool_duplicate():
    alice, bob = Wallet(), Wallet()
    pool = Mempool()

    tx = make_transaction(alice, bob, "20", 0)

    pool.add_transaction(
        tx, lambda address: 100, lambda address: 0
    )

    ok, message = pool.add_transaction(
        tx, lambda address: 100, lambda address: 0
    )

    assert not ok
    assert message == "Duplicate transaction"


def test_mempool_double_spending():
    alice, bob = Wallet(), Wallet()
    pool = Mempool()

    tx1 = make_transaction(alice, bob, "80", 0)
    tx2 = make_transaction(alice, bob, "50", 1)

    ok1, _ = pool.add_transaction(
        tx1, lambda address: 100, lambda address: 0
    )

    ok2, message = pool.add_transaction(
        tx2, lambda address: 100, lambda address: 0
    )

    assert ok1
    assert not ok2
    assert message == "Insufficient balance"

from blockchain.block import Block
from blockchain.merkle import merkle_root


def test_merkle_even():
    alice, bob = Wallet(), Wallet()

    tx1 = make_transaction(alice, bob, "10", 0)
    tx2 = make_transaction(alice, bob, "20", 1)

    root = merkle_root([tx1, tx2])

    assert len(root) == 64
    assert root == merkle_root([tx1, tx2])


def test_merkle_odd():
    alice, bob = Wallet(), Wallet()

    transactions = [
        make_transaction(alice, bob, str(i + 1), i)
        for i in range(3)
    ]

    root = merkle_root(transactions)

    assert len(root) == 64
    assert root == merkle_root(transactions)


def test_block_mining():
    block = Block(
        index=1,
        previous_hash="0" * 64,
        transactions=[],
        difficulty=2
    )

    block.mine()

    assert block.is_valid()
    assert block.calculate_hash().startswith("00")


def test_block_tampering():
    alice, bob = Wallet(), Wallet()

    tx = make_transaction(alice, bob, "10", 0)

    block = Block(
        index=1,
        previous_hash="0" * 64,
        transactions=[tx],
        difficulty=2
    )

    block.mine()
    assert block.is_valid()

    # Изменяем транзакцию после майнинга
    tx.amount = "999"

    assert not block.is_valid()

from blockchain.chain import Blockchain


def test_genesis_block():
    chain = Blockchain(difficulty=2)

    assert len(chain.chain) == 1
    assert chain.chain[0].index == 0
    assert chain.is_valid()


def test_add_block():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    block = chain.mine_pending(miner.address)

    assert len(chain.chain) == 2
    assert block.index == 1
    assert chain.is_valid()


def test_blockchain_tampering():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    chain.mine_pending(miner.address)
    chain.mine_pending(miner.address)

    assert chain.is_valid()

    # Подмена ссылки на предыдущий блок
    chain.chain[1].previous_hash = "f" * 64

    assert not chain.is_valid()


def test_initial_balance():
    chain = Blockchain(difficulty=2)
    wallet = Wallet()

    assert chain.get_balance(wallet.address) == 0
    assert chain.get_nonce(wallet.address) == 0

def test_mining_reward():
    chain = Blockchain(difficulty=2)
    alice = Wallet()

    chain.mine_pending(alice.address)

    assert chain.get_balance(alice.address) == 50


def test_real_transfer():
    chain = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()

    # Алиса майнит блок и получает 50 монет
    chain.mine_pending(alice.address)

    # Алиса отправляет Бобу 10 монет
    # и платит комиссию 1 монету
    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="1",
        nonce=0
    )
    tx.sign(alice)

    accepted, message = chain.add_transaction(tx)
    assert accepted, message

    # Боб майнит блок и получает награду + комиссию
    chain.mine_pending(bob.address)

    assert chain.get_balance(alice.address) == 39
    assert chain.get_balance(bob.address) == 61
    assert chain.get_nonce(alice.address) == 1
    assert chain.is_valid()

def test_fake_mining_reward():
    chain = Blockchain(difficulty=2)
    alice = Wallet()

    block = chain.mine_pending(alice.address)

    assert chain.is_valid()

    # Злоумышленник увеличивает награду
    block.reward = "1000000"

    # Даже повторный майнинг не должен помочь
    block.mine()

    assert not chain.is_valid()


def test_blockchain_invalid_nonce():
    chain = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()

    chain.mine_pending(alice.address)

    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="1",
        nonce=5
    )
    tx.sign(alice)

    # Злоумышленник добавляет транзакцию
    # напрямую в блок, минуя мемпул
    block = Block(
        index=1 + len(chain.chain) - 1,
        previous_hash=chain.chain[-1].calculate_hash(),
        transactions=[tx],
        difficulty=2,
        miner_address=bob.address,
        reward="51"
    )

    block.mine()
    chain.chain.append(block)

    assert not chain.is_valid()

import json

import pytest

from blockchain.storage import (
    save_blockchain,
    load_blockchain
)


def test_save_and_load_blockchain(tmp_path):
    chain = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()

    chain.mine_pending(alice.address)

    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="1",
        nonce=0
    )
    tx.sign(alice)

    accepted, message = chain.add_transaction(tx)
    assert accepted, message

    chain.mine_pending(bob.address)

    filename = tmp_path / "blockchain.json"

    save_blockchain(chain, filename)
    restored = load_blockchain(filename)

    assert restored.is_valid()
    assert len(restored.chain) == len(chain.chain)
    assert restored.get_balance(alice.address) == 39
    assert restored.get_balance(bob.address) == 61


def test_reject_corrupted_blockchain_file(tmp_path):
    chain = Blockchain(difficulty=2)
    alice = Wallet()

    chain.mine_pending(alice.address)

    filename = tmp_path / "blockchain.json"
    save_blockchain(chain, filename)

    # Подделываем награду в сохранённом файле
    with open(filename, "r", encoding="utf-8") as file:
        data = json.load(file)

    data["blocks"][1]["reward"] = "1000000"

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file)

    # Повреждённая цепочка не должна загружаться
    with pytest.raises(ValueError):
        load_blockchain(filename)

from blockchain.network import (
    transaction_from_dict,
    block_from_dict
)


def test_network_transaction():
    alice = Wallet()
    bob = Wallet()

    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="1",
        nonce=0
    )
    tx.sign(alice)

    restored = transaction_from_dict(tx.to_dict())

    assert restored.is_valid()
    assert restored.calculate_hash() == tx.calculate_hash()


def test_network_block():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    block = chain.mine_pending(miner.address)

    data = {
        **block.header(),
        "transactions": [
            tx.to_dict()
            for tx in block.transactions
        ]
    }

    restored = block_from_dict(data)

    assert restored.is_valid()
    assert restored.calculate_hash() == block.calculate_hash()

def test_total_work_increases_after_mining():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    initial_work = chain.total_work()

    chain.mine_pending(miner.address)

    assert chain.total_work() > initial_work
    assert chain.total_work() == 256


def test_replace_chain_with_more_work():
    chain_a = Blockchain(difficulty=2)
    chain_b = Blockchain(difficulty=2)

    miner_a = Wallet()
    miner_b = Wallet()

    # Первая ветка содержит один добытый блок.
    chain_a.mine_pending(miner_a.address)

    # Вторая ветка содержит два добытых блока.
    chain_b.mine_pending(miner_b.address)
    chain_b.mine_pending(miner_b.address)

    assert chain_b.total_work() > chain_a.total_work()

    replaced, message = chain_a.replace_chain(
        chain_b.chain
    )

    assert replaced is True
    assert chain_a.is_valid()
    assert chain_a.total_work() == chain_b.total_work()

    assert (
        chain_a.chain[-1].calculate_hash()
        == chain_b.chain[-1].calculate_hash()
    )

def test_orphan_transaction_returns_to_mempool():
    chain_a = Blockchain(difficulty=2)
    chain_b = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()
    miner_b = Wallet()

    # Обе цепочки начинают с одинакового генезис-блока.
    # На первой ветке Alice получает награду за майнинг.
    chain_a.mine_pending(alice.address)

    # Alice создаёт перевод Bob.
    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="1",
        nonce=0
    )
    tx.sign(alice)

    accepted, message = chain_a.add_transaction(tx)
    assert accepted is True

    # Транзакция попадает в блок первой ветки.
    chain_a.mine_pending(alice.address)
    assert tx.calculate_hash() in chain_a.confirmed_transaction_ids()

    # Во второй ветке Alice тоже должна иметь средства,
    # иначе транзакция после реорганизации будет недействительна.
    chain_b.mine_pending(alice.address)

    # Делаем вторую ветку сильнее первой.
    chain_b.mine_pending(miner_b.address)
    chain_b.mine_pending(miner_b.address)

    replaced, message = chain_a.replace_chain(chain_b.chain)

    assert replaced is True
    assert chain_a.is_valid()

    # В новой цепочке транзакция не подтверждена.
    assert tx.calculate_hash() not in chain_a.confirmed_transaction_ids()

    # Но она должна вернуться в мемпул.
    pending_ids = {
        item.calculate_hash()
        for item in chain_a.mempool.get_transactions()
    }

    assert tx.calculate_hash() in pending_ids

def test_difficulty_adjustment_after_five_blocks():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    for _ in range(4):
        chain.mine_pending(miner.address)

    assert chain.expected_difficulty() == 3

    fifth_block = chain.mine_pending(miner.address)

    assert fifth_block.difficulty == 3
    assert chain.is_valid()


def test_reject_wrong_difficulty():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    for _ in range(4):
        chain.mine_pending(miner.address)

    # Пятый блок должен иметь сложность 3,
    # но создаём блок с неправильной сложностью 2.
    invalid_block = Block(
        index=5,
        previous_hash=chain.chain[-1].calculate_hash(),
        transactions=[],
        difficulty=2,
        miner_address=miner.address,
        reward="50"
    )

    invalid_block.mine()
    chain.chain.append(invalid_block)

    assert chain.is_valid() is False

def test_difficulty_adjustment_twice():
    chain = Blockchain(difficulty=1)
    miner = Wallet()

    # Первые четыре блока имеют сложность 1.
    for _ in range(4):
        block = chain.mine_pending(miner.address)
        assert block.difficulty == 1

    # Пятый блок: первая корректировка.
    fifth_block = chain.mine_pending(miner.address)
    assert fifth_block.difficulty == 2

    # Блоки 6–9 сохраняют сложность 2.
    for _ in range(4):
        block = chain.mine_pending(miner.address)
        assert block.difficulty == 2

    # Десятый блок: вторая корректировка.
    tenth_block = chain.mine_pending(miner.address)
    assert tenth_block.difficulty == 3

    # Проверяем всю цепочку целиком.
    assert len(chain.chain) == 11
    assert chain.is_valid() is True

    # Суммарная работа должна учитывать разные сложности.
    expected_work = (
        4 * (16 ** 1)
        + 5 * (16 ** 2)
        + 1 * (16 ** 3)
    )

    assert chain.total_work() == expected_work

def test_coinbase_created_during_mining():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    block = chain.mine_pending(miner.address)

    assert len(block.transactions) == 1

    coinbase = block.transactions[0]

    assert coinbase.is_coinbase()
    assert coinbase.sender == "COINBASE"
    assert coinbase.recipient == miner.address
    assert coinbase.amount == "50"
    assert coinbase.fee == "0"
    assert coinbase.nonce == 1
    assert coinbase.signature is None

    assert chain.get_balance(miner.address) == 50
    assert chain.is_valid()


def test_coinbase_cannot_enter_mempool():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    fake_coinbase = Transaction.create_coinbase(
        recipient=miner.address,
        amount="1000000",
        block_index=1
    )

    accepted, message = chain.add_transaction(
        fake_coinbase
    )

    assert accepted is False
    assert len(chain.mempool.get_transactions()) == 0


def test_block_without_coinbase_is_rejected():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    block = Block(
        index=1,
        previous_hash=chain.chain[-1].calculate_hash(),
        transactions=[],
        difficulty=2,
        miner_address=miner.address,
        reward="50"
    )

    block.mine()
    chain.chain.append(block)

    assert chain.is_valid() is False


def test_fake_coinbase_reward_is_rejected():
    chain = Blockchain(difficulty=2)
    miner = Wallet()

    fake_coinbase = Transaction.create_coinbase(
        recipient=miner.address,
        amount="1000000",
        block_index=1
    )

    block = Block(
        index=1,
        previous_hash=chain.chain[-1].calculate_hash(),
        transactions=[fake_coinbase],
        difficulty=2,
        miner_address=miner.address,
        reward="1000000"
    )

    block.mine()
    chain.chain.append(block)

    assert chain.is_valid() is False

def test_coinbase_includes_transaction_fees():
    chain = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()
    miner = Wallet()

    # Alice получает 50 монет.
    chain.mine_pending(alice.address)

    # Alice отправляет Bob 10 монет
    # и платит комиссию 2 монеты.
    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="2",
        nonce=0
    )

    tx.sign(alice)

    accepted, message = chain.add_transaction(tx)
    assert accepted is True, message

    # Другой майнер добывает блок с переводом.
    block = chain.mine_pending(miner.address)

    assert len(block.transactions) == 2

    coinbase = block.transactions[0]

    # 50 награды + 2 комиссии.
    assert coinbase.is_coinbase()
    assert coinbase.amount == "52"
    assert block.reward == "52"

    # Проверяем балансы.
    assert chain.get_balance(alice.address) == 38
    assert chain.get_balance(bob.address) == 10
    assert chain.get_balance(miner.address) == 52

    assert chain.is_valid() is True

def test_attack_modify_old_transaction():
    chain = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()

    # Alice получает монеты за майнинг.
    chain.mine_pending(alice.address)

    # Создаём настоящий подписанный перевод.
    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="1",
        nonce=0
    )
    tx.sign(alice)

    accepted, message = chain.add_transaction(tx)
    assert accepted is True, message

    # Перевод включается во второй блок.
    chain.mine_pending(alice.address)

    # Создаём ещё один блок, чтобы второй
    # стал историческим.
    chain.mine_pending(alice.address)

    assert chain.is_valid() is True

    # Злоумышленник изменяет сумму в старом блоке.
    old_transaction = chain.chain[2].transactions[1]
    old_transaction.amount = "1000"

    # Подпись, Merkle root и хеш блока
    # больше не соответствуют данным.
    assert old_transaction.is_valid() is False
    assert chain.is_valid() is False


def test_attack_recalculate_old_block_hash():
    from blockchain.merkle import merkle_root

    chain = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()

    # Alice получает 50 монет за майнинг.
    chain.mine_pending(alice.address)

    # Создаём настоящий подписанный перевод.
    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="1",
        nonce=0
    )
    tx.sign(alice)

    accepted, message = chain.add_transaction(tx)
    assert accepted is True, message

    # Блок №2 содержит перевод Alice -> Bob.
    chain.mine_pending(alice.address)

    # Блок №3 ссылается на блок №2.
    chain.mine_pending(alice.address)

    assert chain.is_valid() is True

    old_block = chain.chain[2]
    next_block = chain.chain[3]

    original_hash = old_block.calculate_hash()

    # До атаки связь между блоками правильная.
    assert next_block.previous_hash == original_hash

    # АТАКА: меняем сумму старого перевода.
    old_block.transactions[1].amount = "1000"

    # Пересчитываем корень Меркла.
    old_block.merkle_root = merkle_root(
        old_block.transactions
    )

    # Заново добываем изменённый блок.
    old_block.nonce = 0
    old_block.mine()

    new_hash = old_block.calculate_hash()

    # Изменённый блок имеет корректный
    # Proof-of-Work и корень Меркла.
    assert old_block.is_valid() is True

    # Но его хеш изменился.
    assert new_hash != original_hash

    # Следующий блок всё ещё хранит старый хеш.
    assert next_block.previous_hash == original_hash
    assert next_block.previous_hash != new_hash

    # Поэтому вся цепочка недействительна.
    assert chain.is_valid() is False

def test_attack_fake_digital_signature():
    chain = Blockchain(difficulty=2)

    alice = Wallet()
    attacker = Wallet()

    # Alice получает 50 монет.
    chain.mine_pending(alice.address)

    assert chain.get_balance(alice.address) == 50

    # Злоумышленник пытается отправить себе
    # 20 монет с адреса Alice.
    fake_tx = Transaction(
        sender=alice.address,
        recipient=attacker.address,
        amount="20",
        fee="1",
        nonce=0
    )

    # Злоумышленник использует СВОЙ публичный ключ
    # и СВОЮ подпись, выдавая перевод за перевод Alice.
    fake_tx.public_key = (
        attacker.get_public_key_bytes().hex()
    )

    fake_tx.signature = (
        attacker.sign(fake_tx.serialize()).hex()
    )

    # Подпись математически соответствует ключу
    # злоумышленника, но не адресу Alice.
    assert fake_tx.is_valid() is False

    # Мемпул отклоняет поддельную транзакцию.
    accepted, message = chain.add_transaction(fake_tx)

    assert accepted is False

    # Балансы не изменились.
    assert chain.get_balance(alice.address) == 50
    assert chain.get_balance(attacker.address) == 0

    # Поддельная транзакция не попала в мемпул.
    assert len(chain.mempool.get_transactions()) == 0

    # Блокчейн остаётся действительным.
    assert chain.is_valid() is True

def test_attack_double_spending():
    chain = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()
    charlie = Wallet()

    # Alice получает 50 монет за майнинг.
    chain.mine_pending(alice.address)

    assert chain.get_balance(alice.address) == 50

    # Первый перевод: 40 монет + комиссия 1.
    tx1 = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="40",
        fee="1",
        nonce=0
    )
    tx1.sign(alice)

    accepted1, message1 = chain.add_transaction(tx1)

    assert accepted1 is True, message1

    # Вторая попытка потратить те же средства:
    # ещё 40 монет + комиссия 1.
    tx2 = Transaction(
        sender=alice.address,
        recipient=charlie.address,
        amount="40",
        fee="1",
        nonce=1
    )
    tx2.sign(alice)

    accepted2, message2 = chain.add_transaction(tx2)

    # Мемпул должен отклонить второй перевод,
    # поскольку с учётом первого средств недостаточно.
    assert accepted2 is False

    # В мемпуле остаётся только первый перевод.
    pending = chain.mempool.get_transactions()

    assert len(pending) == 1
    assert pending[0].calculate_hash() == tx1.calculate_hash()

    # Добываем блок с первой транзакцией.
    chain.mine_pending(alice.address)

    # Bob получил 40 монет, Charlie — ничего.
    assert chain.get_balance(bob.address) == 40
    assert chain.get_balance(charlie.address) == 0

    # Вся цепочка остаётся действительной.
    assert chain.is_valid() is True

def test_attack_replay_confirmed_transaction():
    chain = Blockchain(difficulty=2)

    alice = Wallet()
    bob = Wallet()

    # Alice получает 50 монет за майнинг.
    chain.mine_pending(alice.address)

    # Создаём настоящий подписанный перевод.
    tx = Transaction(
        sender=alice.address,
        recipient=bob.address,
        amount="10",
        fee="1",
        nonce=0
    )
    tx.sign(alice)

    # Первая отправка должна пройти успешно.
    accepted1, message1 = chain.add_transaction(tx)

    assert accepted1 is True, message1

    # Майнер подтверждает перевод.
    chain.mine_pending(alice.address)

    assert chain.is_valid() is True
    assert chain.get_balance(bob.address) == 10

    # Проверяем, что транзакция уже подтверждена.
    tx_id = tx.calculate_hash()

    assert tx_id in chain.confirmed_transaction_ids()

    # АТАКА: повторно отправляем ту же транзакцию.
    accepted2, message2 = chain.add_transaction(tx)

    # Повтор должен быть отклонён.
    assert accepted2 is False

    # Транзакция не возвращается в мемпул.
    assert len(chain.mempool.get_transactions()) == 0

    # Bob не получил деньги второй раз.
    assert chain.get_balance(bob.address) == 10

    # Цепочка остаётся действительной.
    assert chain.is_valid() is True
