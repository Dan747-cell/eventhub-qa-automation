from playwright.sync_api import Page


class EventFilterPage:
    """Page object for the event search and filtering controls."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.search_input = page.get_by_placeholder(
            "Search events, venues…",
            exact=True,
        )
        self.category_select = page.get_by_role("combobox").filter(
            has=page.get_by_role(
                "option",
                name="All Categories",
                exact=True,
            )
        )
        self.city_select = page.get_by_role("combobox").filter(
            has=page.get_by_role(
                "option",
                name="All Cities",
                exact=True,
            )
        )
        self.clear_filters_button = page.get_by_role(
            "button",
            name="Clear filters",
            exact=True,
        )
        self.no_events_heading = page.get_by_role(
            "heading",
            name="No events found",
            exact=True,
        )
        self.no_events_description = page.get_by_text(
            "Try adjusting your filters or search terms to find what you're "
            "looking for.",
            exact=True,
        )

    def open(self, url: str) -> None:
        """Navigate to the event listing page."""
        self.page.goto(url)

    def search_events(self, query: str) -> None:
        """Enter a search term in the event search field."""
        self.search_input.fill(query)

    def select_category(self, category: str) -> None:
        """Select a category using its visible option value."""
        self.category_select.select_option(value=category)

    def select_city(self, city: str) -> None:
        """Select a city using its visible option value."""
        self.city_select.select_option(value=city)

    def clear_filters(self) -> None:
        """Clear the search term and selected filters."""
        self.clear_filters_button.click()
