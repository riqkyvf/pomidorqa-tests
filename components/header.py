from playwright.sync_api import Page


class Header:
    def __init__(self, page: Page):
        self.page = page
        self.logout_button = page.get_by_test_id("PomidorqaHeader-logout-button")
        self.login_link = page.get_by_test_id("PomidorqaHeader-login-link")

    def logout(self):
        self.logout_button.click()
