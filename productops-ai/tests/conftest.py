import pytest

from productops.integrations.local import Fixture
from productops.storage.store import Store


@pytest.fixture
def p():
    return Fixture().fetch()


@pytest.fixture
def db(tmp_path):
    return Store(tmp_path / "demo.db")
