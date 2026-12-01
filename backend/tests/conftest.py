import pytest


@pytest.fixture(scope="session")
def models_dir(pytestconfig):
    """Model weights kept in .pytest_cache so they download once, not per run."""
    return pytestconfig.cache.mkdir("models")
