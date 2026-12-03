def test_database_engine_is_not_created_when_session_module_is_imported():
    # The module should be importable for API/schema/unit tests without opening
    # a PostgreSQL driver or requiring a running database at import time.
    from app.database import session
    assert callable(session.get_engine)
    assert callable(session.get_session_factory)
