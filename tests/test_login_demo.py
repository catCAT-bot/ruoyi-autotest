import pytest

from pages.demo_login_page import DemoLoginPage
from utils.config import DEMO_DIR, SETTINGS

pytestmark = pytest.mark.skipif(
    not SETTINGS["base_url"].startswith("file:"),
    reason="演示页只在本地 dev 环境运行",
)

LOGIN_URL = (DEMO_DIR / "login.html").as_uri()

CASES = [
    pytest.param("admin", "123456", "登录成功", id="正确账号"),
    pytest.param("admin", "wrong-password", "用户名或密码错误", id="错误密码"),
    pytest.param("", "123456", "用户名或密码错误", id="空用户名"),
]


@pytest.mark.parametrize("username, password, expected", CASES)
def test_demo_login(page, username, password, expected):
    login_page = DemoLoginPage(page)
    login_page.open(LOGIN_URL)
    login_page.login(username, password)

    assert login_page.message() == expected