import pytest

from app.database.session import SessionLocal


@pytest.fixture
def db():
    """
    Provide a database session for tests.

    Always roll back uncommitted changes and close
    the session after the test.
    """
    session = SessionLocal()

    try:
        yield session
    finally:
        session.rollback()
        session.close()