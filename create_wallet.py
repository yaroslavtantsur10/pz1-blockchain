from getpass import getpass
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from blockchain.wallet import Wallet


def main():
    password = getpass("Wallet password: ")

    if not password or password != getpass("Confirm password: "):
        raise SystemExit("Passwords do not match or are empty.")

    wallet = Wallet()

    directory = Path(".wallets")
    directory.mkdir(exist_ok=True)

    path = directory / f"{wallet.address}.pem"

    private_key = wallet.private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(
            password.encode("utf-8")
        ),
    )

    with path.open("xb") as file:
        file.write(private_key)

    print("Wallet created")
    print("Address:", wallet.address)
    print("Public key:", wallet.get_public_key_bytes().hex())
    print("Private key file:", path)


if __name__ == "__main__":
    main()
