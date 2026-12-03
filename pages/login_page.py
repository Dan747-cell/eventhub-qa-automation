import re

from playwright.sync_api import Page


class LoginPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.email_input = page.get_by_label("Email")
        self.password_input = page.get_by_label("Password")
        self.sign_in_button = page.get_by_role("button", name="Sign In")
        self.email_error = page.get_by_text("Enter a valid email", exact=True)
        self.password_error = page.get_by_text(re.compile("at least 6", re.IGNORECASE))
        # The site's toast wrapper has aria-live, but individual messages lack a role.
        self.toast_region = page.locator('[aria-live="polite"]')

    def open(self, url: str) -> None:
        self.page.goto(url)

    def sign_in(self, email: str = "", password: str = "") -> None:
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.sign_in_button.click()
