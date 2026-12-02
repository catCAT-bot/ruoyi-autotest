import allure

from pages.base_page import BasePage


class UserPage(BasePage):
    """系统管理 > 用户管理（PRD 5.1 / FR-USER-001）"""

    USERNAME_INPUT = 'input[placeholder="请输入用户名称"]'
    STATUS_TEXT = "用户状态"
    OPTION = ".el-select-dropdown__item:visible"
    DATE_INPUT = ".el-range-input"
    TODAY_CELL = ".el-date-range-picker .el-date-table td.today"
    SEARCH_BTN = "button:has-text('搜索')"
    ROW = ".el-table:visible .el-table__body tbody tr.el-table__row"
    EMPTY_TEXT = ".el-table__empty-text:visible"

    @allure.step("从首页进入用户管理")
    def open_page(self) -> None:
        self.page.locator(".el-sub-menu__title").filter(has_text="系统管理").click()
        self.page.locator(".el-menu-item:visible").filter(has_text="用户管理").first.click()
        self.page.locator(self.USERNAME_INPUT).wait_for(state="visible")

    @allure.step("输入用户名称：{keyword}")
    def fill_username(self, keyword: str) -> None:
        self.fill(self.USERNAME_INPUT, keyword)

    @allure.step("选择用户状态：{text}")
    def choose_status(self, text: str) -> None:
        self.page.get_by_text(self.STATUS_TEXT, exact=True).click()
        self.page.locator(self.OPTION).filter(has_text=text).click()
        self.page.keyboard.press("Escape")

    @allure.step("创建时间选择今天")
    def choose_today(self) -> None:
        self.page.locator(self.DATE_INPUT).first.click()  # 打开日历面板
        self.page.locator(self.TODAY_CELL).first.click()  # 选开始
        self.page.locator(self.TODAY_CELL).first.click()  # 选结束

    def date_range_values(self) -> tuple[str, str]:
        inputs = self.page.locator(self.DATE_INPUT)
        return inputs.nth(0).input_value(), inputs.nth(1).input_value()

    @allure.step("点击搜索")
    def search(self) -> None:
        with self.page.expect_response(lambda r: "user/list" in r.url):
            self.click(self.SEARCH_BTN)
        self._wait_table_stable()

    def _wait_table_stable(self) -> None:
        """等行数连续两次采样一致，说明表格已经重渲染完"""
        last = -1
        for _ in range(50):
            current = self.row_count()
            if current == last:
                return
            last = current
            self.page.wait_for_timeout(100)

    def row_count(self) -> int:
        return self.page.locator(self.ROW).count()

    def first_row_text(self) -> str:
        return self.page.locator(self.ROW).first.inner_text()

    def empty_visible(self) -> bool:
        return self.page.locator(self.EMPTY_TEXT).is_visible()
