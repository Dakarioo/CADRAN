"""Encryption of a backup file with a passphrase: AES-256-GCM, key derived by scrypt.

An altered file or a wrong passphrase is refused, never half read. The passphrase is stored nowhere: without
it, the backup is lost.
"""

import os

HEADER = b"CADRAN-BACKUP-1\n"
SALT_BYTES, NONCE_BYTES = 16, 12
_COST = {"n": 2**17, "r": 8, "p": 1}
MIN_PASSPHRASE = 16


class EncryptionError(Exception):
    pass


def encrypt(payload: bytes, passphrase: str) -> bytes:
    salt, nonce = os.urandom(SALT_BYTES), os.urandom(NONCE_BYTES)
    aead, _ = _cipher(passphrase, salt)
    sealed: bytes = aead.encrypt(nonce, payload, HEADER)
    return HEADER + salt + nonce + sealed


def decrypt(content: bytes, passphrase: str) -> bytes:
    if not content.startswith(HEADER):
        raise EncryptionError("not an encrypted CADRAN backup")
    body = content[len(HEADER) :]
    salt, nonce, sealed = body[:SALT_BYTES], body[SALT_BYTES:][:NONCE_BYTES], body[SALT_BYTES + NONCE_BYTES :]
    aead, invalid = _cipher(passphrase, salt)
    try:
        payload: bytes = aead.decrypt(nonce, sealed, HEADER)
    except invalid as error:
        raise EncryptionError("wrong passphrase or altered file") from error
    return payload


def _cipher(passphrase: str, salt: bytes):  # type: ignore[no-untyped-def]
    try:
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    except ImportError as error:
        raise EncryptionError("encryption needs the optional dependency: uv sync --extra encryption") from error
    if len(passphrase) < MIN_PASSPHRASE:
        raise EncryptionError(f"the passphrase needs at least {MIN_PASSPHRASE} characters")
    return AESGCM(Scrypt(salt=salt, length=32, **_COST).derive(passphrase.encode())), InvalidTag
