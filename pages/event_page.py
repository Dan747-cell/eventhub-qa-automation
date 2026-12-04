from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError


EVENTS_URL = "https://eventhub.rahulshettyacademy.com/events"
ADMIN_EVENTS_URL = "https://eventhub.rahulshettyacademy.com/admin/events"


class EventPage:
    """Page object for creating and verifying events."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.add_new_event_button = page.get_by_role(
            "button",
            name="Add New Event",
            exact=True,
        ).first
        self.event_form = page.get_by_test_id("admin-event-form")
        self.title_input = self.event_form.get_by_test_id("event-title-input")
        self.description_input = self.event_form.locator("textarea").first
        self.category_select = self.event_form.locator("#category")
        self.city_input = self.event_form.locator("#city")
        self.venue_input = self.event_form.locator("#venue")
        self.event_datetime_input = self.event_form.locator(
            '[id="event-date-&-time"]'
        )
        self.price_input = self.event_form.locator('[id="price-($)"]')
        self.total_seats_input = self.event_form.locator("#total-seats")
        self.submit_event_button = self.event_form.locator(
            '[data-testid="add-event-btn"]'
        )
        self.event_rows = page.get_by_test_id("event-table-row")

    def goto_admin_events(self) -> None:
        self.page.goto(ADMIN_EVENTS_URL, wait_until="domcontentloaded")
        self.add_new_event_button.or_(self.event_form).first.wait_for(
            state="visible",
            timeout=15_000,
        )

    def goto_public_events(self) -> None:
        self.page.goto(EVENTS_URL)
        self.event_rows.first.wait_for(state="visible")

    def open_new_event_form(self) -> None:
        if self.event_form.is_visible():
            return
        self.add_new_event_button.wait_for(state="visible")
        self.add_new_event_button.click()
        self.event_form.wait_for(state="visible")

    def select_first_available_category(self) -> str:
        options = self.category_select.get_by_role("option").all()
        for option in options:
            value = option.get_attribute("value")
            label = option.inner_text().strip()
            if value and not option.is_disabled():
                self.category_select.select_option(value=value)
                return label
        raise AssertionError("The Category select has no available options.")

    def add_event(
        self,
        *,
        title: str,
        description: str,
        category: str,
        city: str,
        venue: str,
        event_datetime: str,
        price: str,
        total_seats: str,
    ) -> str:
        self.title_input.fill(title)
        self.description_input.fill(description)
        self.category_select.select_option(label=category)
        self.city_input.fill(city)
        self.venue_input.fill(venue)
        self.event_datetime_input.fill(event_datetime)
        self.price_input.fill(price)
        self.total_seats_input.fill(total_seats)
        self.submit_event_button.click()
        try:
            self.event_form.wait_for(state="hidden", timeout=2_000)
        except PlaywrightTimeoutError:
            pass
        return category

    def event_row(self, title: str) -> Locator:
        return self.event_rows.filter(has_text=title).first
