from backend.app.services.password_service import (
    hash_password,
    verify_password,
)


def test_hash_password_returns_a_hash():
    password = "SecurePassword123!"

    password_hash = hash_password(password)

    assert password_hash != password
    assert password_hash.startswith("$argon2id$")


def test_verify_password_accepts_correct_password():
    password = "SecurePassword123!"

    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True


def test_verify_password_rejects_incorrect_password():
    password_hash = hash_password("SecurePassword123!")

    assert verify_password("WrongPassword123!", password_hash) is False


def test_same_password_produces_different_hashes():
    password = "SecurePassword123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash) is True
    assert verify_password(password, second_hash) is True