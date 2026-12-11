import pytest

from components.header import Header
from config import BASE_URL
from pages.catalog_page import CatalogPage
from pages.login_page import LoginPage
from pages.meetings_page import MeetingsPage
from pages.profile_page import ProfilePage
from pages.register_page import RegisterPage
from pages.slots_page import SlotsPage


@pytest.fixture
def login_page(page):
    return LoginPage(page)


@pytest.fixture
def register_page(page):
    return RegisterPage(page)


@pytest.fixture
def catalog_page(page):
    return CatalogPage(page)


@pytest.fixture
def profile_page(page):
    return ProfilePage(page)


@pytest.fixture
def slots_page(page):
    return SlotsPage(page)


@pytest.fixture
def header(page):
    return Header(page)


@pytest.fixture(
    params=[
        (ProfilePage, "/pomidorqa/profile", "name_input"),
        (SlotsPage, "/pomidorqa/profile/slots", "date_input"),
        (MeetingsPage, "/pomidorqa/bookings", "upcoming"),
    ],
    ids=["profile", "slots", "meetings"],
)
def protected_page(request, page):
    page_class, path, content_attribute = request.param
    view = page_class(page)
    return view, f"{BASE_URL}{path}", getattr(view, content_attribute)
