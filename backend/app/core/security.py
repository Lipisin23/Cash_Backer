import hashlib
from secrets import token_urlsafe

from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

_COMMON_WEAK_PASSWORDS = frozenset({
    "12345678",
    "123456789",
    "1234567890",
    "password",
    "password1",
    "password123",
    "qwerty123",
    "qwertyui",
    "qwertyuiop",
    "11111111",
    "00000000",
    "letmein1",
    "admin123",
    "welcome1",
    "iloveyou",
    "sunshine",
    "princess",
    "football",
    "baseball",
    "superman",
    "trustno1",
    "abc12345",
    "passw0rd",
})


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded_hash: str) -> bool:
    return password_hash.verify(password, encoded_hash)


def validate_password_strength(password: str, email: str | None = None) -> str | None:
    if len(password) < 8:
        return "Пароль должен содержать минимум 8 символов"
    lowered = password.casefold()
    if lowered in _COMMON_WEAK_PASSWORDS:
        return "Пароль слишком простой и распространённый"
    if len(set(password)) <= 2:
        return "Пароль слишком однообразный"
    if password.isdigit():
        return "Пароль не должен состоять только из цифр"
    if email:
        local_part = normalize_email(email).split("@")[0]
        if local_part and len(local_part) >= 4 and (lowered == local_part or local_part in lowered):
            return "Пароль не должен совпадать с email"
    return None


def new_session_token() -> str:
    return token_urlsafe(48)


def hash_session_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
