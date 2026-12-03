import os
import re
import uuid

import pytest
from playwright.sync_api import Page, expect

from pages.event_filter_page import EventFilterPage
from pages.login_page import LoginPage


LOGIN_URL = os.environ.get(
    "LOGIN_URL",
    "https://eventhub.rahulshettyacademy.com/login",
)
EVENTS_URL = os.environ.get(
    "EVENTS_URL",
    "https://eventhub.rahulshettyacademy.com/events",
)


@pytest.fixture(scope="session")
def valid_user() -> dict[str, str]:
    email = os.environ.get("EVENTHUB_LOGIN_EMAIL")
    password = os.environ.get("EVENTHUB_LOGIN_PASSWORD")
    if not email or not password:
        raise pytest.UsageError(
            "Set EVENTHUB_LOGIN_EMAIL and EVENTHUB_LOGIN_PASSWORD "
            "environment variables to run UI tests."
        )
    return {"email": email, "password": password}


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    login = LoginPage(page)
    login.open(LOGIN_URL)
    return login


def test_successful_login(login_page: LoginPage, valid_user: dict[str, str]) -> None:
    login_page.sign_in(valid_user["email"], valid_user["password"])

    expect(login_page.sign_in_button).not_to_be_visible(timeout=10_000)


@pytest.mark.parametrize("failure_case", ["invalid_password", "invalid_email", "empty_fields"])
def test_failed_login_shows_error(
    login_page: LoginPage,
    valid_user: dict[str, str],
    failure_case: str,
) -> None:
    if failure_case == "invalid_password":
        login_page.sign_in(valid_user["email"], "wrong-password-123")
    elif failure_case == "invalid_email":
        login_page.sign_in("not-an-email", valid_user["password"])
        expect(login_page.email_error).to_be_visible()
        return
    else:
        login_page.sign_in()

    if failure_case == "empty_fields":
        expect(login_page.email_error).to_be_visible()
        expect(login_page.password_error).to_be_visible()
    else:
        expect(login_page.toast_region).to_contain_text(
            re.compile(r"\S"),
            timeout=5_000,
        )


@pytest.fixture
def event_filter_page(
    page: Page,
    valid_user: dict[str, str],
) -> EventFilterPage:
    login = LoginPage(page)
    login.open(LOGIN_URL)
    login.sign_in(valid_user["email"], valid_user["password"])
    expect(page).to_have_url(
        "https://eventhub.rahulshettyacademy.com/",
        timeout=15_000,
    )

    event_filters = EventFilterPage(page)
    event_filters.open(EVENTS_URL)
    return event_filters


def test_event_filters_can_be_selected_and_cleared(
    event_filter_page: EventFilterPage,
) -> None:
    event_filter_page.select_category("Conference")
    event_filter_page.select_city("Mumbai")

    expect(event_filter_page.category_select).to_have_value("Conference")
    expect(event_filter_page.city_select).to_have_value("Mumbai")

    event_filter_page.clear_filters()

    expect(event_filter_page.category_select).to_have_value("")
    expect(event_filter_page.city_select).to_have_value("")
    expect(event_filter_page.search_input).to_have_value("")


def test_non_matching_search_shows_empty_state(
    event_filter_page: EventFilterPage,
) -> None:
    query = f"no-match-{uuid.uuid4().hex}"
    event_filter_page.search_events(query)

    expect(event_filter_page.search_input).to_have_value(query)
    expect(event_filter_page.no_events_heading).to_be_visible()
    expect(event_filter_page.no_events_description).to_be_visible()
