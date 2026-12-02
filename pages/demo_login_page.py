from pages.base_page import BasePage


class DemoLoginPage(BasePage):
    """本地演示登录页（data/demo/login.html）"""

    USERNAME = "#username"
    PASSWORD = "#password"
    SUBMIT = "#submit"
    MESSAGE = "#msg"

    def login(self, username: str, password: str) -> None:
        self.fill(self.USERNAME, username)
        self.fill(self.PASSWORD, password)
        self.click(self.SUBMIT)

    def message(self) -> str:
        return self.text_of(self.MESSAGE)