def test_database_session_fixture(db):
    assert db is not None
    assert db.is_active