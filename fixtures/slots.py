import uuid
from datetime import date, timedelta

import allure
import pytest
from playwright.sync_api import expect

from helpers.dates import format_slot_date, today_in_moscow
from pages.slots_page import SlotsPage


@pytest.fixture
def slot_for_timezone_test(available_person_factory):
    skill_name = f"timezone-{uuid.uuid4().hex}"
    prepared = available_person_factory(
        "timezone-owner", [("can_help", skill_name)], timezone_id="Europe/Moscow"
    )
    return {
        "owner": prepared["person"],
        "skill_name": skill_name,
        "slot_date": prepared["slot_date"],
        "slot_id": prepared["slot_id"],
    }


@pytest.fixture
def person_with_multiple_free_slots(available_person_factory):
    unique_id = uuid.uuid4().hex[:8]
    first_day = today_in_moscow() + timedelta(days=2)
    second_day = first_day + timedelta(days=1)
    planned = [
        (first_day.isoformat(), "10:00"),
        (second_day.isoformat(), "10:00"),
        (second_day.isoformat(), "15:00"),
    ]
    prepared = available_person_factory(
        f"multi-{unique_id}",
        [("can_help", f"multi-slots-{unique_id}")],
        slot_date=planned[0][0],
        slot_time=planned[0][1],
    )
    person = prepared["person"]
    slots = SlotsPage(person["page"])
    slots.open()
    created = [{"id": prepared["slot_id"], "date": planned[0][0], "time": planned[0][1]}]

    for slot_date, slot_time in planned[1:]:
        with allure.step(f"Добавить следующий свободный слот участника: {slot_date} {slot_time}"):
            previous_ids = {slot["id"] for slot in created}
            slots.create_slot(slot_date, slot_time)
            expect(slots.slot_cards).to_have_count(len(created) + 1)
            new_ids = set(slots.slot_ids()) - previous_ids
            assert len(new_ids) == 1, "Должен появиться ровно один новый слот"
            slot_id = next(iter(new_ids))
            expect(slots.slot_by_id(slot_id)).to_have_attribute("data-slot-status", "free")
            expected_date = format_slot_date(date.fromisoformat(slot_date))
            expect(slots.slot_by_id(slot_id)).to_contain_text(f", {expected_date}, {slot_time}")
            created.append({"id": slot_id, "date": slot_date, "time": slot_time})

    return {"person": person, "slots": created}
