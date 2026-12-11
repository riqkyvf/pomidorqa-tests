import uuid
from datetime import timedelta

import allure
import pytest
from playwright.sync_api import expect

from config import REQUEST_TIMEOUT_MS
from helpers.dates import MOSCOW_TIMEZONE, now_in_moscow
from pages.catalog_page import CatalogPage
from pages.meetings_page import MeetingsPage
from pages.person_page import PersonPage
from pages.slots_page import SlotsPage


@pytest.fixture
def booked_slot_factory(available_person_factory, user_factory):
    def create_booked_slot(*, starts_at=None, guest=None):
        skill_name = f"cancel-{uuid.uuid4().hex}"
        slot_options = {}
        if starts_at is not None:
            assert starts_at.tzinfo is not None, "Дата начала должна содержать часовой пояс"
            starts_at = starts_at.astimezone(MOSCOW_TIMEZONE).replace(second=0, microsecond=0)
            slot_options = {
                "slot_date": starts_at.date().isoformat(),
                "slot_time": starts_at.strftime("%H:%M"),
            }
        with allure.step("Подготовить ведущего со свободным слотом"):
            prepared = available_person_factory(
                "cancel-host", [("can_help", skill_name)], **slot_options
            )
        host = prepared["person"]
        if guest is None:
            guest = user_factory("cancel-guest")

        with allure.step("Открыть профиль ведущего из каталога гостя"):
            catalog = CatalogPage(guest["page"])
            catalog.open()
            host_card = catalog.card_by_skill(skill_name)
            expect(host_card).to_have_count(1)
            person_id = host_card.get_attribute("data-person-id")
            assert person_id, "У карточки участника отсутствует ID"
            catalog.open_person(host_card)

        with allure.step("Забронировать подготовленный слот гостем"):
            person = PersonPage(guest["page"])
            person.select_slot(prepared["slot_date"], prepared["slot_time"])
            expect(person.booking_slot_id).to_have_value(prepared["slot_id"])
            success_message = person.confirm_booking_and_close()
            assert "Забронировано!" in success_message

        return {
            "host": host,
            "guest": guest,
            "person_id": person_id,
            "slot_id": prepared["slot_id"],
            "slot_date": prepared["slot_date"],
            "slot_time": prepared["slot_time"],
            "starts_at": starts_at,
        }

    return create_booked_slot


@pytest.fixture
def booked_slot(booked_slot_factory):
    return booked_slot_factory()


@pytest.fixture
def booked_meeting_factory(booked_slot_factory):
    def create_meeting(*, starts_at=None, guest=None):
        prepared = booked_slot_factory(starts_at=starts_at, guest=guest)
        host = prepared["host"]
        guest = prepared["guest"]

        with allure.step("Получить ID подготовленной встречи у гостя"):
            meetings = MeetingsPage(guest["page"])
            meetings.open()
            meeting = meetings.meeting_with(host["user"]["name"])
            expect(meeting).to_have_count(1)
            booking_id = meeting.get_attribute("data-booking-id")
            assert booking_id, "У подготовленной встречи отсутствует ID"

        with allure.step("Проверить booked у исходного слота ведущего"):
            slots = SlotsPage(host["page"])
            slots.open()
            expect(slots.slot_by_id(prepared["slot_id"])).to_have_attribute(
                "data-slot-status", "booked"
            )
        return {**prepared, "booking_id": booking_id}

    return create_meeting


@pytest.fixture
def booked_meeting(booked_meeting_factory):
    return booked_meeting_factory()


@pytest.fixture
def meetings_in_both_roles(booked_meeting_factory):
    with allure.step("Подготовить встречу общего участника в роли ведущего"):
        as_host = booked_meeting_factory()
    participant = as_host["host"]
    with allure.step("Подготовить встречу общего участника в роли гостя"):
        as_guest = booked_meeting_factory(
            guest=participant, starts_at=now_in_moscow() + timedelta(days=3)
        )
    return {"participant": participant, "as_host": as_host, "as_guest": as_guest}


@pytest.fixture
def mixed_meetings(booked_meeting_factory):
    groups = []
    for pair_number in range(1, 3):
        with allure.step(f"Подготовить исходную встречу пары {pair_number}"):
            prepared = booked_meeting_factory()
        host = prepared["host"]
        guest = prepared["guest"]
        with allure.step(f"Подготовить отменённую встречу пары {pair_number}"):
            meetings = MeetingsPage(guest["page"])
            meetings.open()
            meetings.cancel_meeting(prepared["booking_id"])
            expect(meetings.past_by_id(prepared["booking_id"])).to_contain_text("отменено")

        # Повторная бронь создаёт новую ближайшую встречу у той же пары участников.
        with allure.step(f"Подготовить ближайшую встречу пары {pair_number} повторной бронью"):
            person = PersonPage(guest["page"])
            person.open(prepared["person_id"])
            person.select_slot(prepared["slot_date"], prepared["slot_time"])
            expect(person.booking_slot_id).to_have_value(prepared["slot_id"])
            success_message = person.confirm_booking_and_close()
            assert "Забронировано!" in success_message
            meetings.open()
            meeting = meetings.meeting_with(host["user"]["name"])
            expect(meeting).to_have_count(1)
            upcoming_id = meeting.get_attribute("data-booking-id")
            assert upcoming_id, "У повторной встречи отсутствует ID"
            assert upcoming_id != prepared["booking_id"], "Повторная бронь должна иметь новый ID"
        groups.append(
            {
                "host": host,
                "guest": guest,
                "upcoming_id": upcoming_id,
                "cancelled_id": prepared["booking_id"],
            }
        )
    return groups


@pytest.fixture
def meeting_for_cancellation_deadline(request, booked_meeting_factory):
    starts_at = now_in_moscow() + timedelta(minutes=request.param)
    return booked_meeting_factory(starts_at=starts_at)


@pytest.fixture
def booking_race_participants(catalog_candidate_with_slot, user_factory):
    return {
        "slot": catalog_candidate_with_slot,
        "guests": [user_factory("race-first"), user_factory("race-second")],
    }


@pytest.fixture
def confirm_bookings_together():
    def confirm(person_pages):
        pending_routes = []
        registered_routes = []

        def hold_booking_request(route):
            if route.request.method == "POST":
                pending_routes.append(route)
            else:
                route.continue_()

        try:
            for person in person_pages:
                url = person.page.url
                person.page.route(url, hold_booking_request)
                registered_routes.append((person.page, url))

            for person in person_pages:
                url = person.page.url
                with person.page.expect_request(
                    lambda request, target=url: request.url == target and request.method == "POST",
                    timeout=REQUEST_TIMEOUT_MS,
                ):
                    person.confirm_booking()
                expect(person.booking_submit_button).to_be_disabled()

            assert len(pending_routes) == len(person_pages), (
                "Не все участники отправили запрос бронирования"
            )
            while pending_routes:
                route = pending_routes.pop(0)
                route.continue_()
        finally:
            for route in pending_routes:
                route.abort()
            for page, url in registered_routes:
                page.unroute(url, hold_booking_request)

    return confirm
