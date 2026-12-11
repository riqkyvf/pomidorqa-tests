import pytest

from config import DEFAULT_PROFILE_TIMEZONE

pytest_plugins = [
    "fixtures.users",
    "fixtures.pages",
    "fixtures.profiles",
    "fixtures.catalog",
    "fixtures.slots",
    "fixtures.bookings",
]


@pytest.fixture
def new_context(new_context):
    def create_context(**context_options):
        context_options.setdefault("timezone_id", DEFAULT_PROFILE_TIMEZONE)
        return new_context(**context_options)

    return create_context


@pytest.fixture
def api_context(playwright):
    api = playwright.request.new_context()

    try:
        yield api
    finally:
        api.dispose()
