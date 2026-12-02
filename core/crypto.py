import os
from pathlib import Path

from cryptography.fernet import Fernet


def _path(file_path=None) -> Path:
    return Path(file_path or os.getenv("CAMPWEEK_KEY_PATH", "secret.key"))


def generate_key(file_path=None):
    path = _path(file_path)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return
    with os.fdopen(descriptor, "wb") as key_file:
        key_file.write(Fernet.generate_key())


def load_key(file_path=None):
    return _path(file_path).read_bytes()


def encrypt_message(message, key):
    return Fernet(key).encrypt(message.encode())


def decrypt_message(encrypted_message, key):
    return Fernet(key).decrypt(encrypted_message).decode()
