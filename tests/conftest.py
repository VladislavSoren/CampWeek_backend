"""Старые тесты БД включаются только с отдельным адресом тестовой базы."""

import os
from pathlib import Path

url = os.getenv("CAMPWEEK_TEST_DATABASE_URL")
if url:
    os.environ["DB_URL"] = url


def pytest_ignore_collect(collection_path, config):
    return "test_unit" in Path(collection_path).parts and not url
