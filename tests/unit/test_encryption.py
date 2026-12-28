import pytest

from cadran.storage import encryption
from cadran.storage.encryption import HEADER, EncryptionError, decrypt, encrypt

PASSPHRASE = "a synthetic passphrase"


@pytest.fixture(autouse=True)
def _fast_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(encryption, "_COST", {"n": 2**4, "r": 8, "p": 1})


def test_what_is_encrypted_can_be_read_back_and_never_looks_the_same() -> None:
    first, second = encrypt(b"payload", PASSPHRASE), encrypt(b"payload", PASSPHRASE)
    assert decrypt(first, PASSPHRASE) == b"payload"
    assert first != second
    assert b"payload" not in first


def test_an_altered_file_or_a_wrong_passphrase_is_refused() -> None:
    content = encrypt(b"payload", PASSPHRASE)
    with pytest.raises(EncryptionError, match="wrong passphrase or altered"):
        decrypt(content, PASSPHRASE + "x")
    for position in (len(HEADER), len(content) - 1):
        altered = bytearray(content)
        altered[position] ^= 1
        with pytest.raises(EncryptionError, match="wrong passphrase or altered"):
            decrypt(bytes(altered), PASSPHRASE)
    with pytest.raises(EncryptionError, match="not an encrypted"):
        decrypt(b"SQLite format 3", PASSPHRASE)
    with pytest.raises(EncryptionError, match="at least 16"):
        encrypt(b"payload", "short")
