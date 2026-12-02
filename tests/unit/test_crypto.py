from core.crypto import decrypt_message, encrypt_message, generate_key, load_key


def test_key_is_persistent_and_private(tmp_path):
    path = tmp_path / "secret.key"
    generate_key(path)
    first = load_key(path)
    generate_key(path)
    assert load_key(path) == first
    assert path.stat().st_mode & 0o777 == 0o600
    assert decrypt_message(encrypt_message("test", first), first) == "test"
