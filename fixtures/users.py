import allure
import pytest
from playwright.sync_api import expect

from api.accounts import create_account, delete_account
from config import BASE_URL
from helpers.users import make_user_data


@pytest.fixture
def created_account(api_context):
    user = make_user_data()
    created = False

    try:
        with allure.step("Создать тестовый аккаунт через API"):
            response = create_account(api_context, user)
            created = response.status == 201
            assert created, f"Создание аккаунта: HTTP {response.status}. {response.text()}"

        yield {
            "api_context": api_context,
            "user": user,
        }
    finally:
        if created or any(
            cookie["name"] == "pomidorqa_session"
            for cookie in api_context.storage_state()["cookies"]
        ):
            with allure.step("Удалить тестовый аккаунт через API"):
                response = delete_account(api_context)
                assert response.status == 200, (
                    f"Удаление аккаунта: HTTP {response.status}. {response.text()}"
                )


@pytest.fixture
def registration_user(page):
    user = make_user_data("ui-signup")
    try:
        yield user
    finally:
        if any(cookie["name"] == "pomidorqa_session" for cookie in page.context.cookies()):
            with allure.step("Удалить зарегистрированный через UI аккаунт"):
                response = delete_account(page.context.request)
                assert response.status == 200, (
                    f"Удаление UI-аккаунта: HTTP {response.status}. {response.text()}"
                )


@pytest.fixture
def user_factory(new_context):
    account_attempts = []

    def create_user(role, **context_options):
        user = make_user_data(role)
        context = new_context(**context_options)
        # Учитываем попытку до запроса: сессия может появиться и при неожиданном ответе.
        account = {"context": context, "created": False, "role": role}
        account_attempts.append(account)

        with allure.step(f"Создать пользователя через API: {role}"):
            response = create_account(context.request, user)
            account["created"] = response.status == 201

            assert account["created"], (
                f"Создание пользователя {user['email']}: HTTP {response.status}. {response.text()}"
            )

            page = context.new_page()

        return {
            "user": user,
            "context": context,
            "page": page,
        }

    try:
        yield create_user
    finally:
        errors = []

        for account in account_attempts:
            context = account["context"]
            try:
                if not account["created"] and not any(
                    cookie["name"] == "pomidorqa_session" for cookie in context.cookies()
                ):
                    continue
                with allure.step(
                    f"Удалить подготовленного пользователя через API: {account['role']}"
                ):
                    response = delete_account(context.request)

                    assert response.status == 200, (
                        f"Удаление пользователя: HTTP {response.status}. {response.text()}"
                    )
            except Exception as error:
                errors.append(str(error))

        if errors:
            pytest.fail("Ошибки уборки:\n" + "\n".join(errors))


@pytest.fixture
def logged_in_page(page, created_account, header):
    with allure.step("Подготовить авторизованный браузер из API-сессии"):
        api = created_account["api_context"]
        cookies = api.storage_state()["cookies"]
        page.context.add_cookies(cookies)

        page.goto(f"{BASE_URL}/pomidorqa")
        expect(header.logout_button).to_be_visible()

    return page
