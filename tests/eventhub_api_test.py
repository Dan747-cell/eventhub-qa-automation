"""EventHub login and registration API tests."""

import json
import os
import uuid
from pathlib import Path
from typing import Any, Iterator

import pytest
import requests
from playwright.sync_api import APIRequestContext, Playwright
from requests import Response


# Shared configuration and request helpers
PROJECT_ROOT = Path(__file__).resolve().parents[1]
REGISTER_DATA_FILE = PROJECT_ROOT / "test_data" / "register_test_data.json"
LOGIN_URL = "https://api.eventhub.rahulshettyacademy.com/api/auth/login"
REGISTER_URL = "https://api.eventhub.rahulshettyacademy.com/api/auth/register"
API_BASE_URL = os.environ.get(
    "EVENTHUB_API_BASE_URL",
    "https://api.eventhub.rahulshettyacademy.com/api",
)
REQUEST_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
}
REQUEST_TIMEOUT = 10

with REGISTER_DATA_FILE.open(encoding="utf-8") as registration_file:
    REGISTER_TEST_DATA: dict[str, Any] = json.load(registration_file)


def post_json(url: str, payload: dict[str, str]) -> Response:
    """Send a JSON POST request using the API test's common settings."""
    return requests.post(
        url,
        headers=REQUEST_HEADERS,
        json=payload,
        timeout=REQUEST_TIMEOUT,
    )


def is_valid_user_id(user_id: object) -> bool:
    """Accept a positive integer ID or a non-empty string ID."""
    return (
        isinstance(user_id, str)
        and bool(user_id.strip())
        or isinstance(user_id, int)
        and not isinstance(user_id, bool)
        and user_id > 0
    )


def build_registration_value(
    value: str,
    login_user: dict[str, str],
    registration_data: dict[str, Any],
    generated_email: str,
) -> str:
    """Resolve data-file references used by registration scenarios."""
    references = {
        "$login_email": login_user["email"],
        "$login_password": login_user["password"],
        "$registration_password": registration_data["valid_registration"][
            "password"
        ],
        "$unique_email": generated_email,
    }
    return references.get(value, value)


# Login API tests
@pytest.fixture(scope="session")
def valid_user() -> dict[str, str]:
    """Load login credentials from the required environment variables."""
    email = os.environ.get("EVENTHUB_LOGIN_EMAIL")
    password = os.environ.get("EVENTHUB_LOGIN_PASSWORD")
    if not email or not password:
        raise pytest.UsageError(
            "Set EVENTHUB_LOGIN_EMAIL and EVENTHUB_LOGIN_PASSWORD "
            "environment variables to run API and UI login tests."
        )
    return {"email": email, "password": password}


def test_successful_api_login(valid_user: dict[str, str]) -> None:
    """Verify valid credentials return a token and matching user details."""
    response = post_json(
        LOGIN_URL,
        {
            "email": valid_user["email"],
            "password": valid_user["password"],
        },
    )

    assert response.status_code == 200
    response_data: dict[str, Any] = response.json()

    assert response_data.get("success") is True
    token = response_data.get("token")
    assert isinstance(token, str) and token.strip()

    user = response_data.get("user")
    assert isinstance(user, dict)
    assert user.get("email") == valid_user["email"]
    assert is_valid_user_id(user.get("id"))


@pytest.fixture
def authenticated_api_request(
    playwright: Playwright,
    valid_user: dict[str, str],
) -> Iterator[APIRequestContext]:
    """Create an authenticated API request context for booking tests."""
    login_request = playwright.request.new_context()
    try:
        login_response = login_request.post(
            f"{API_BASE_URL}/auth/login",
            data=valid_user,
        )
        assert login_response.status == 200, "Expected API login to return 200"
        login_data: dict[str, Any] = login_response.json()
        assert login_data.get("success") is True

        token = login_data.get("token")
        assert isinstance(token, str) and token.strip(), "Expected an API token"
    finally:
        login_request.dispose()

    authenticated_request = playwright.request.new_context(
        extra_http_headers={"Authorization": f"Bearer {token}"}
    )
    try:
        yield authenticated_request
    finally:
        authenticated_request.dispose()


def test_get_booking_by_id_returns_booking_and_event_details(
    authenticated_api_request: APIRequestContext,
) -> None:
    """Create a booking and verify its details and associated event."""
    configured_booking_id = os.environ.get("EVENTHUB_BOOKING_ID")
    if configured_booking_id:
        try:
            booking_id = int(configured_booking_id)
        except ValueError as error:
            raise pytest.UsageError(
                "EVENTHUB_BOOKING_ID must be a positive integer."
            ) from error
        if booking_id < 1:
            raise pytest.UsageError(
                "EVENTHUB_BOOKING_ID must be a positive integer."
            )
    else:
        events_response = authenticated_api_request.get(
            f"{API_BASE_URL}/events"
        )
        assert events_response.status == 200, (
            "Expected GET /events to return 200"
        )
        events_data: dict[str, Any] = events_response.json()
        assert events_data.get("success") is True
        events = events_data.get("data")
        assert isinstance(events, list), "Expected event data to be a list"

        selected_event = next(
            (
                event
                for event in events
                if isinstance(event, dict)
                and event.get("id") == 285
                and isinstance(event.get("availableSeats"), (int, float))
                and not isinstance(event.get("availableSeats"), bool)
                and event["availableSeats"] > 0
            ),
            None,
        )
        if selected_event is None:
            selected_event = next(
                (
                    event
                    for event in events
                    if isinstance(event, dict)
                    and is_valid_user_id(event.get("id"))
                    and isinstance(event.get("availableSeats"), (int, float))
                    and not isinstance(event.get("availableSeats"), bool)
                    and event["availableSeats"] > 0
                ),
                None,
            )
        if selected_event is None:
            pytest.skip(
                "No events with available seats; set EVENTHUB_BOOKING_ID "
                "to verify an existing booking."
            )

        booking_payload = {
            "eventId": selected_event["id"],
            "customerName": "Gatya János",
            "customerEmail": "gatya@gmail.com",
            "customerPhone": "+35204556789",
            "quantity": 1,
        }
        create_response = authenticated_api_request.post(
            f"{API_BASE_URL}/bookings",
            data=booking_payload,
        )
        assert create_response.status in (200, 201), (
            "Expected POST /bookings to return 200 or 201"
        )
        create_data: dict[str, Any] = create_response.json()
        assert create_data.get("success") is True
        created_booking = create_data.get("data")
        assert isinstance(created_booking, dict), (
            "Expected created booking data to be an object"
        )
        booking_id = created_booking.get("id")
        assert (
            isinstance(booking_id, int)
            and not isinstance(booking_id, bool)
            and booking_id > 0
        ), "Expected created booking to have a positive integer ID"

    response = authenticated_api_request.get(
        f"{API_BASE_URL}/bookings/{booking_id}"
    )
    assert response.status == 200, (
        f"Expected GET /bookings/{booking_id} to return 200"
    )
    response_data: dict[str, Any] = response.json()

    assert response_data.get("success") is True

    booking = response_data.get("data")
    assert isinstance(booking, dict), "Expected response data to be a booking"
    assert booking.get("id") == booking_id
    for field in (
        "eventId",
        "userId",
        "customerName",
        "customerEmail",
        "customerPhone",
        "quantity",
        "totalPrice",
        "status",
        "bookingRef",
        "createdAt",
        "updatedAt",
    ):
        assert field in booking, f"Missing booking field: {field}"

    event = booking.get("event")
    assert isinstance(event, dict), "Expected booking event details"
    for field in (
        "id",
        "title",
        "description",
        "category",
        "venue",
        "city",
        "eventDate",
        "price",
        "totalSeats",
        "availableSeats",
        "imageUrl",
        "isStatic",
        "createdAt",
        "updatedAt",
    ):
        assert field in event, f"Missing event field: {field}"


def test_get_booking_by_nonexistent_id_returns_not_found(
    authenticated_api_request: APIRequestContext,
) -> None:
    """Verify an unknown booking ID returns a not-found response."""
    response = authenticated_api_request.get(
        f"{API_BASE_URL}/bookings/999999"
    )

    assert response.status == 404, (
        "Expected GET /bookings/999999 to return 404"
    )
    response_data: dict[str, Any] = response.json()
    assert response_data.get("success") is False
    assert "error" in response_data


@pytest.mark.parametrize(
    ("email", "password", "expected_status", "expected_error"),
    [
        ("valid_user", "wrong-password", 400, "Invalid email or password"),
        ("unknown_user", "valid_password", 400, "Invalid email or password"),
    ],
)
def test_failed_api_login(
    valid_user: dict[str, str],
    email: str,
    password: str,
    expected_status: int,
    expected_error: str,
) -> None:
    """Verify invalid credentials return the observed status and error."""
    # Actual behavior differs from the documented response:
    # 400 / "Invalid email or password" vs. 400 / "Invalid credentials"
    # and 404 / "User not found".
    email_value = (
        valid_user["email"]
        if email == "valid_user"
        else "unknown.user@example.com"
    )
    password_value = (
        valid_user["password"]
        if password == "valid_password"
        else "wrong-password"
    )

    response = post_json(
        LOGIN_URL,
        {"email": email_value, "password": password_value},
    )

    assert response.status_code == expected_status
    response_data: dict[str, Any] = response.json()
    assert response_data.get("success") is False
    assert response_data.get("error") == expected_error


# Registration API tests
@pytest.fixture(scope="session")
def registration_data() -> dict[str, Any]:
    """Load registration inputs and negative cases from the test data file."""
    return REGISTER_TEST_DATA


def test_successful_api_registration(
    registration_data: dict[str, Any],
) -> None:
    """Register a uniquely addressed user and verify the created account."""
    registration = registration_data["valid_registration"]
    generated_email = registration["email_template"].format(
        unique=uuid.uuid4().hex[:10]
    )
    response = post_json(
        REGISTER_URL,
        {
            "email": generated_email,
            "password": registration["password"],
        },
    )

    assert response.status_code == 201
    data: dict[str, Any] = response.json()

    assert data.get("success") is True
    token = data.get("token")
    assert isinstance(token, str) and len(token) > 0

    user = data.get("user")
    assert isinstance(user, dict)
    assert user.get("email") == generated_email
    assert is_valid_user_id(user.get("id"))


@pytest.mark.parametrize(
    "case",
    REGISTER_TEST_DATA["negative_cases"],
    ids=[case["name"] for case in REGISTER_TEST_DATA["negative_cases"]],
)
def test_failed_api_registration(
    case: dict[str, str],
    valid_user: dict[str, str],
    registration_data: dict[str, Any],
) -> None:
    """Verify invalid payloads return structured registration errors."""
    generated_email = registration_data["valid_registration"][
        "email_template"
    ].format(unique=uuid.uuid4().hex[:10])
    payload = {
        field: build_registration_value(
            case[field],
            valid_user,
            registration_data,
            generated_email,
        )
        for field in ("email", "password")
    }

    response = post_json(REGISTER_URL, payload)

    assert response.status_code == 400
    data: dict[str, Any] = response.json()
    assert data.get("success") is False

    error = data.get("error")
    assert isinstance(error, str) and error.strip()
    details = data.get("details")
    assert isinstance(details, list)
    for detail in details:
        assert isinstance(detail, dict)
        assert isinstance(detail.get("field"), str) and detail["field"].strip()
        message = detail.get("message")
        assert isinstance(message, str) and message.strip()


def test_get_events_returns_successful_paginated_response() -> None:
    """Register a temporary user, then verify the authenticated events response."""
    registration = REGISTER_TEST_DATA["valid_registration"]
    generated_email = registration["email_template"].format(
        unique=uuid.uuid4().hex[:10]
    )
    registration_response = post_json(
        REGISTER_URL,
        {
            "email": generated_email,
            "password": registration["password"],
        },
    )

    assert registration_response.status_code == 201
    registration_data: dict[str, Any] = registration_response.json()
    token = registration_data.get("token")
    assert isinstance(token, str) and token.strip()

    response = requests.get(
        "https://api.eventhub.rahulshettyacademy.com/api/events",
        params={"page": 1, "limit": 10},
        headers={
            **REQUEST_HEADERS,
            "Authorization": f"Bearer {token}",
        },
        timeout=REQUEST_TIMEOUT,
    )

    assert response.status_code == 200
    response_data: dict[str, Any] = response.json()

    assert response_data.get("success") is True

    events = response_data.get("data")
    assert isinstance(events, list)
    for event in events:
        assert isinstance(event, dict)
        for field in (
            "id",
            "title",
            "category",
            "city",
            "price",
            "totalSeats",
            "availableSeats",
        ):
            assert field in event

    pagination = response_data.get("pagination")
    assert isinstance(pagination, dict)
    for field in ("total", "page", "limit", "totalPages"):
        assert field in pagination