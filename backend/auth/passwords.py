import bcrypt


def _bytes(plain: str) -> bytes:
    return plain.encode()[:72]  # bcrypt reads 72 bytes and refuses more


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(_bytes(plain), bcrypt.gensalt(rounds=12)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(_bytes(plain), hashed.encode())
