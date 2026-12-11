# PomidorQA — автотесты на Python

[![CI](https://github.com/riqkyvf/my-tests/actions/workflows/tests.yml/badge.svg)](https://github.com/riqkyvf/my-tests/actions/workflows/tests.yml)

Функциональные автотесты для [PomidorQA](https://aiqa.su/pomidorqa), сервиса поиска
собеседников по навыкам и бронирования 25-минутных встреч для QA- и IT-специалистов.

**Стек:** Python 3.14 · pytest · синхронный Playwright · Allure · Ruff.

Набор включает **78 случаев с учётом параметризации**. Из них 77 выполняются через UI
в Chromium, один проверяет выдачу сессионной cookie тестовым API. GitHub Actions
запускает smoke-набор, а Allure показывает шаги и результаты.

## Бизнес-риски и покрытие

| Риск | Что проверяют тесты |
| --- | --- |
| Два участника бронируют один слот | Автоматизирована гонка за слот. Два гостя отправляют подтверждения без ожидания первого результата. У победителя и ведущего появляется одна общая встреча, у второго гостя — отказ и отсутствие встречи. [Тест гонки](tests/test_booking_race.py#L14) |
| Бронируется соседний слот или стороны видят разные встречи | Из трёх слотов на две даты бронируется выбранный. У обеих сторон совпадают ID встречи, дата и время. Остальные слоты остаются свободными. [Выбор слота](tests/test_booking.py#L155) |
| Встречу отменяют слишком поздно или слот остаётся занятым | Для обеих ролей отмена запрещена за 60 и 115 минут и разрешена за 125 минут. После разрешённой отмены тот же слот может забронировать третий участник. [Ограничение отмены](tests/test_booking_cancellation.py#L91), [повторная бронь](tests/test_booking_cancellation.py#L16) |
| Участник ориентируется на неверную дату или время | При смене пояса владельца 23:50 в Москве отображается как 04:50 следующего дня в Иркутске, в том числе у зрителей с другими поясами браузера. [Переход даты](tests/test_slot_page.py#L70) |
| Каталог предлагает недоступного или неподходящего собеседника | Участник только с занятыми слотами скрыт. Поиск учитывает «могу помочь» и исключает совпадение только по «хочу разобрать». [Видимость в каталоге](tests/test_catalog_page.py#L96), [поиск по навыку](tests/test_catalog_page.py#L17) |
| Пользователь получает доступ к чужим встречам или бронирует без входа | В списках видны только свои ближайшие и отменённые встречи. Неавторизованному посетителю при попытке бронирования предлагается войти, слот остаётся свободным. [Списки встреч](tests/test_meetings_page.py#L12), [бронь без входа](tests/test_public_profile.py#L14) |

Фикстуры создают уникальные аккаунты через API и удаляют их после теста. У каждого
участника свой браузерный контекст. Навык, слот и бронь создаются через интерфейс.

Точная граница отмены `2:00:00` требует управления временем сервера.
[Полная матрица покрытия](docs/coverage_matrix.md).

## Установка и запуск

**Окружение:** Python 3.14, Windows, PowerShell.
Команды выполняются из корня проекта.

Подготовка окружения:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

**Smoke** — три сценария: UI-регистрация, вход и бронирование с проверкой встречи
у обеих сторон:

```powershell
.\.venv\Scripts\python.exe -m pytest -m smoke
```

**Полный прогон** — все 78 тестовых случаев:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Оба режима используют Chromium без видимого окна.

## Устройство проекта

```text
tests/              Сценарии, проверки и шаги Allure
fixtures/           Фикстуры по разделам, фабрики данных и очистка
pages/              Локаторы страниц и действия пользователя (Page Objects)
components/         Общие компоненты интерфейса
api/                Создание и удаление аккаунтов через Playwright APIRequestContext
helpers/            Генерация пользователей и работа с датами
conftest.py         Контексты браузера и API, подключение модулей фикстур
config.py           Адреса, таймауты и часовой пояс по умолчанию
pytest.ini          Настройки pytest и маркер smoke
pyproject.toml      Настройки Ruff
docs/
  requirements.md      Требования к продукту
  coverage_matrix.md   Покрытие требований автотестами
  architecture.md      Архитектура и подготовка данных
  ci.md                CI, отчёты и диагностика
```

Устройство фикстур, авторизации и ожиданий описано
в [docs/architecture.md](docs/architecture.md).

## Allure-отчёт

Для генерации отчёта используется Node.js 24 с npm/npx.

```powershell
.\.venv\Scripts\python.exe -m pytest --alluredir=allure-results --clean-alluredir
npx.cmd --yes allure@3.21.0 awesome allure-results --single-file --output allure-report --group-by feature --report-language ru
Start-Process .\allure-report\index.html
```

Отчёт содержит результаты тестов и шаги сценариев, подготовки и очистки данных.
Флаг `--clean-alluredir` очищает результаты предыдущего запуска.

## Качество кода и CI

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

[GitHub Actions](https://github.com/riqkyvf/my-tests/actions/workflows/tests.yml)
проверяет Ruff и запускает smoke-набор при push и pull request в `main`.
При ручном запуске **Run workflow** доступны `smoke` — три основных сценария
(регистрация, вход и бронирование) и `full` — полный набор из 78 случаев.
Окружение CI: Ubuntu 24.04, Python 3.14 и Chromium.

CI сохраняет результаты и HTML Allure в **Artifacts** на семь дней.
Для разбора неуспешных попыток доступны trace и скриншоты.
Режимы запуска, повторы и артефакты описаны в [docs/ci.md](docs/ci.md).

## Документация

- [Требования к продукту](docs/requirements.md)
- [Матрица покрытия со ссылками на тесты](docs/coverage_matrix.md)
- [Архитектура и подготовка данных](docs/architecture.md)
- [CI и отчёты](docs/ci.md)
