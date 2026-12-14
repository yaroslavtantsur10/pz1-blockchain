
import requests


class Node:
    def __init__(self, port):
        self.port = port
        self.peers = set()

    def add_peer(self, peer_url):
        peer_url = peer_url.rstrip("/")

        if peer_url != f"http://127.0.0.1:{self.port}":
            self.peers.add(peer_url)

    def get_peers(self):
        return sorted(self.peers)

    def broadcast_transaction(self, transaction):
        results = {}

        for peer in self.peers:
            try:
                response = requests.post(
                    f"{peer}/transactions",
                    json=transaction.to_dict(),
                    timeout=3
                )
                results[peer] = response.status_code
            except requests.RequestException:
                results[peer] = "unreachable"

        return results

    def broadcast_block(self, block):
        block_data = {
            **block.header(),
            "transactions": [
                tx.to_dict()
                for tx in block.transactions
            ]
        }

        results = {}

        for peer in self.peers:
            try:
                response = requests.post(
                    f"{peer}/blocks",
                    json=block_data,
                    timeout=3
                )
                results[peer] = response.status_code
            except requests.RequestException:
                results[peer] = "unreachable"

        return results
