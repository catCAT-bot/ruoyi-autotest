import pytest
import allure
from pages.user_page import UserPage
from utils.config import SETTINGS

pytestmark = pytest.mark.skipif(
    SETTINGS["base_url"].startswith("file:"),
    reason="真实系统用例只在 test 环境运行",
)


def test_open_user_page(logged_in):
    user_page = UserPage(logged_in)
    user_page.open_page()
    user_page.fill_username("admin")


def test_choose_status(logged_in):
    user_page = UserPage(logged_in)
    user_page.open_page()
    user_page.choose_status("停用")


@allure.feature("用户管理")
def test_choose_date_range(logged_in):
    user_page = UserPage(logged_in)
    user_page.open_page()

    user_page.choose_today()
    start, end = user_page.date_range_values()

    assert start, "开始日期是空的"
    assert end, "结束日期是空的"


@allure.feature("用户管理")
def test_search_user_by_name(logged_in):
    """FR-USER-001：按账号查询"""
    user_page = UserPage(logged_in)
    user_page.open_page()

    user_page.fill_username("admin")
    user_page.search()

    assert user_page.row_count() >= 1, "查 admin 应该有结果"
    assert "admin" in user_page.first_row_text()


@allure.feature("用户管理")
def test_filter_disabled_admin_is_empty(logged_in):
    """BR-USER-11：超管不可停用，所以「停用 + admin」必然查不到"""
    user_page = UserPage(logged_in)
    user_page.open_page()

    user_page.fill_username("admin")
    user_page.choose_status("停用")
    user_page.search()

    assert user_page.row_count() == 0
    assert user_page.empty_visible()
