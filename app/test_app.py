from app import get_db_version


def test_import_and_callable():
    assert callable(get_db_version)