from app.auth import hash_password, login


def test_hash_password():
    assert len(hash_password("abc")) == 32


def test_login():
    result = login("alice", "secret")
    print(result)
