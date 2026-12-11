import uuid
from datetime import date, timedelta

import allure
import pytest
from playwright.sync_api import expect

from helpers.dates import today_in_moscow
from pages.profile_page import ProfilePage
from pages.slots_page import SlotsPage


@pytest.fixture
def available_person_factory(user_factory):
    def create_person(
        role,
        skills,
        *,
        profile_data=None,
        slot_date=None,
        slot_time="23:50",
        **context_options,
    ):
        person = user_factory(role, **context_options)
        profile = ProfilePage(person["page"])
        with allure.step(f"Открыть профиль подготовленного участника: {role}"):
            profile.open()

        if profile_data is not None:
            with allure.step("Сохранить данные публикуемого профиля"):
                profile.fill_text_data(
                    profile_data["name"], profile_data["telegram"], profile_data["bio"]
                )
                profile.save()
                person["page"].reload()
                expect(profile.name_input).to_have_value(profile_data["name"])
                expect(profile.telegram_input).to_have_value(profile_data["telegram"])
                expect(profile.about_info_input).to_have_value(profile_data["bio"])

        for skill_type, skill_name in skills:
            with allure.step(f"Добавить навык «{skill_name}» типа {skill_type}"):
                profile.add_skill(skill_name, skill_type)
                expect(profile.saved_skill(skill_name, skill_type)).to_be_visible()

        if slot_date is None:
            slot_date = (today_in_moscow() + timedelta(days=2)).isoformat()
        with allure.step(f"Создать свободный слот участника: {slot_date} {slot_time}"):
            slots = SlotsPage(person["page"])
            slots.open()
            expect(slots.date_input).to_be_visible()
            expect(slots.slot_cards).to_have_count(0)
            slots.create_slot(slot_date, slot_time)
            expect(slots.slot_cards).to_have_count(1)
            expect(slots.slot_cards).to_have_attribute("data-slot-status", "free")
            expect(slots.slot_cards).to_contain_text(slot_time)
            slot_id = slots.slot_cards.get_attribute("data-slot-id")
            assert slot_id, "У подготовленного слота отсутствует ID"

        return {
            "person": person,
            "slot_id": slot_id,
            "slot_date": slot_date,
            "slot_time": slot_time,
        }

    return create_person


@pytest.fixture
def published_profile(available_person_factory):
    unique_id = uuid.uuid4().hex[:8]
    profile_data = {
        "name": f"QA Profile {unique_id}",
        "telegram": f"@qa_{unique_id}",
        "bio": f"Помогаю с автоматизацией тестирования — {unique_id}",
    }
    skills = {"can_help": 'Python "advanced"', "want_to_learn": "SQL"}
    prepared = available_person_factory(
        "profile-owner", list(skills.items()), profile_data=profile_data
    )
    return {"data": profile_data, "skills": skills, "person": prepared["person"]}


@pytest.fixture
def public_profile_with_booked_slot(request, booked_slot):
    host = booked_slot["host"]
    same_day = getattr(request, "param", "different_days") == "same_day"
    free_day = date.fromisoformat(booked_slot["slot_date"])
    if not same_day:
        free_day += timedelta(days=1)
    free_date = free_day.isoformat()
    free_time = "12:10"
    with allure.step("Добавить контрольный свободный слот владельцу с забронированным слотом"):
        slots = SlotsPage(host["page"])
        slots.open()
        slots.create_slot(free_date, free_time)
        expect(slots.slot_cards).to_have_count(2)
        expect(slots.free_slot_cards).to_have_count(1)
        expect(slots.free_slot_cards).to_contain_text(free_time)
        expect(slots.slot_by_id(booked_slot["slot_id"])).to_have_attribute(
            "data-slot-status", "booked"
        )
        free_id = slots.free_slot_cards.get_attribute("data-slot-id")
        assert free_id, "У контрольного свободного слота отсутствует ID"
    return {
        "host": host,
        "person_id": booked_slot["person_id"],
        "booked_slot_id": booked_slot["slot_id"],
        "booked_slot_date": booked_slot["slot_date"],
        "free_slot_id": free_id,
        "free_slot_date": free_date,
        "free_slot_time": free_time,
    }
