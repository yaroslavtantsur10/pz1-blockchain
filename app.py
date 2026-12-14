
import os
import requests
from flask import Flask, jsonify, request

from blockchain.chain import Blockchain
from blockchain.node import Node
from blockchain.network import (
    transaction_from_dict,
    block_from_dict
)
from blockchain.storage import (
    load_blockchain,
    save_blockchain
)


app = Flask(__name__)

PORT = int(os.environ.get("PORT", "5000"))
DATA_FILE = f"data/chain_{PORT}.json"


def create_chain():
    if os.path.exists(DATA_FILE):
        return load_blockchain(DATA_FILE)

    return Blockchain(difficulty=2)


chain = create_chain()
node = Node(PORT)


def block_to_dict(block):
    return {
        **block.header(),
        "transactions": [
            tx.to_dict()
            for tx in block.transactions
        ]
    }


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "MyBlockchain node is running",
        "port": PORT,
        "height": len(chain.chain) - 1,
        "peers": node.get_peers(),
        "status": "success"
    })


@app.route("/chain", methods=["GET"])
def get_chain():
    blocks = []

    for block in chain.chain:
        blocks.append({
            **block_to_dict(block),
            "hash": block.calculate_hash()
        })

    return jsonify({
        "length": len(blocks),
        "valid": chain.is_valid(),
        "blocks": blocks
    })


@app.route("/balance/<address>", methods=["GET"])
def get_balance(address):
    return jsonify({
        "address": address,
        "balance": str(chain.get_balance(address)),
        "nonce": chain.get_nonce(address)
    })


@app.route("/validate", methods=["GET"])
def validate():
    return jsonify({
        "valid": chain.is_valid(),
        "height": len(chain.chain) - 1
    })


@app.route("/peers", methods=["GET"])
def get_peers():
    return jsonify({
        "port": PORT,
        "peers": node.get_peers()
    })


@app.route("/peers", methods=["POST"])
def add_peer():
    data = request.get_json(silent=True) or {}
    peer_url = data.get("url")

    if not isinstance(peer_url, str):
        return jsonify({
            "error": "Peer URL is required"
        }), 400

    allowed_peers = {
        "http://127.0.0.1:5000",
        "http://127.0.0.1:5001",
        "http://127.0.0.1:5002"
    }

    peer_url = peer_url.rstrip("/")

    if peer_url not in allowed_peers:
        return jsonify({
            "error": "Only local demo peers are allowed"
        }), 400

    node.add_peer(peer_url)

    return jsonify({
        "message": "Peer registered",
        "peers": node.get_peers()
    }), 201


@app.route("/transactions", methods=["POST"])
def receive_transaction():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "JSON transaction required"
        }), 400

    try:
        tx = transaction_from_dict(data)

        accepted, message = chain.add_transaction(tx)

        if not accepted:
            return jsonify({
                "error": message
            }), 400

        # Пересылаем только впервые принятую транзакцию
        broadcast = node.broadcast_transaction(tx)

        return jsonify({
            "message": "Transaction accepted",
            "tx_id": tx.calculate_hash(),
            "broadcast": broadcast
        }), 201

    except (KeyError, TypeError, ValueError) as error:
        return jsonify({
            "error": str(error)
        }), 400


@app.route("/blocks", methods=["POST"])
def receive_block():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "JSON block required"
        }), 400

    try:
        block = block_from_dict(data)

        # Проверяем, есть ли уже такой блок в цепочке
        if 0 <= block.index < len(chain.chain):
            existing_block = chain.chain[block.index]

            if (
                existing_block.calculate_hash()
                == block.calculate_hash()
            ):
                return jsonify({
                    "message": "Block already known",
                    "hash": block.calculate_hash()
                }), 200

        # Принимаем только блок,
        # который продолжает текущую цепочку
        if block.index != len(chain.chain):
            return jsonify({
                "error": "Unexpected block index"
            }), 409

        if (
            block.previous_hash
            != chain.chain[-1].calculate_hash()
        ):
            return jsonify({
                "error": "Previous hash mismatch"
            }), 409

        # Временно добавляем блок для полной проверки
        chain.chain.append(block)

        if not chain.is_valid():
            chain.chain.pop()

            return jsonify({
                "error": "Invalid blockchain"
            }), 400

        # Удаляем подтверждённые транзакции из мемпула
        chain.mempool.remove_transactions(
            block.transactions
        )

        # Сохраняем обновлённую цепочку
        save_blockchain(chain, DATA_FILE)

        # Передаём новый блок соседям
        broadcast = node.broadcast_block(block)

        return jsonify({
            "message": "Block accepted",
            "hash": block.calculate_hash(),
            "broadcast": broadcast
        }), 201

    except (KeyError, TypeError, ValueError) as error:
        return jsonify({
            "error": str(error)
        }), 400


@app.route("/mine", methods=["POST"])
def mine():
    data = request.get_json(silent=True) or {}
    miner_address = data.get("miner_address")

    if (
        not isinstance(miner_address, str)
        or len(miner_address) != 64
    ):
        return jsonify({
            "error": "Valid miner_address is required"
        }), 400

    # Майним новый блок
    block = chain.mine_pending(miner_address)

    # Проверяем цепочку после майнинга
    if not chain.is_valid():
        chain.chain.pop()

        return jsonify({
            "error": "Mined block failed validation"
        }), 500

    # Сохраняем цепочку в файл
    save_blockchain(chain, DATA_FILE)

    # Отправляем блок другим узлам
    broadcast = node.broadcast_block(block)

    return jsonify({
        "message": "Block mined successfully",
        "index": block.index,
        "hash": block.calculate_hash(),
        "reward": block.reward,
        "broadcast": broadcast
    }), 201


@app.route("/sync", methods=["POST"])
def synchronize():
    results = {}

    for peer in node.get_peers():
        try:
            response = requests.get(
                f"{peer}/chain",
                timeout=5
            )
            response.raise_for_status()
            data = response.json()

            candidate_blocks = [
                block_from_dict(item)
                for item in data["blocks"]
            ]

            replaced, message = chain.replace_chain(
                candidate_blocks
            )

            results[peer] = message

            if replaced:
                save_blockchain(chain, DATA_FILE)

        except (
            requests.RequestException,
            KeyError,
            TypeError,
            ValueError
        ) as error:
            results[peer] = str(error)

    return jsonify({
        "message": "Synchronization completed",
        "height": len(chain.chain) - 1,
        "total_work": chain.total_work(),
        "results": results
    })

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=PORT,
        debug=False,
        threaded=True
    )
