import uuid

import allure
import pytest
from playwright.sync_api import expect

from pages.profile_page import ProfilePage


@pytest.fixture
def searchable_people(available_person_factory):
    unique_id = uuid.uuid4().hex
    skill_name = f"search-{unique_id}"
    matching = available_person_factory(f"search-match-{unique_id[:8]}", [("can_help", skill_name)])
    other = available_person_factory(
        f"search-other-{unique_id[:8]}",
        [("can_help", f"other-{unique_id}"), ("want_to_learn", skill_name)],
    )
    return {
        "skill_name": skill_name,
        "matching_name": matching["person"]["user"]["name"],
        "other_name": other["person"]["user"]["name"],
    }


@pytest.fixture
def catalog_candidate(user_factory):
    unique_id = uuid.uuid4().hex[:8]
    participant = user_factory(f"candidate-{unique_id}")
    skill_name = f"catalog-{unique_id}"
    with allure.step("Добавить навык кандидату каталога без свободных слотов"):
        profile = ProfilePage(participant["page"])
        profile.open()
        profile.add_skill(skill_name, "can_help")
        expect(profile.saved_skill(skill_name, "can_help")).to_be_visible()
    return participant


@pytest.fixture
def catalog_control(available_person_factory):
    unique_id = uuid.uuid4().hex[:8]
    prepared = available_person_factory(
        f"control-{unique_id}", [("can_help", f"catalog-control-{unique_id}")]
    )
    return prepared["person"]


@pytest.fixture
def catalog_candidate_with_slot(available_person_factory):
    unique_id = uuid.uuid4().hex[:8]
    return available_person_factory(
        f"candidate-{unique_id}", [("can_help", f"catalog-{unique_id}")]
    )
