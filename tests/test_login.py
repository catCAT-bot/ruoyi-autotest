import allure
import pytest

from pages.login_page import LoginPage
from utils.config import SETTINGS, login_url

pytestmark = pytest.mark.skipif(
    SETTINGS["base_url"].startswith("file:"),
    reason="真实系统用例只在 test 环境运行",
)

LOGIN_URL = login_url()
ERROR_TEXT = "用户不存在/密码错误"
LOCK_TEXT = "密码输入错误5次，帐户锁定10分钟"

INVALID_USER = SETTINGS.get("invalid_user", "autotest_err_user")
PLAIN_USER = SETTINGS.get("plain_username")
PLAIN_PASSWORD = SETTINGS.get("plain_password")
LOCK_USER = SETTINGS.get("lock_user")
LOCK_PASSWORD = SETTINGS.get("lock_password")


def _open(page) -> LoginPage:
    login_page = LoginPage(page)
    login_page.open(LOGIN_URL)
    return login_page


def _watch_login_requests(page) -> list:
    """收集 /login 请求，用于判断前端是否真的拦截了。"""
    requests = []
    page.on(
        "request",
        lambda request: requests.append(request)
        if request.method == "POST"
        and request.url.rstrip("/").endswith("/login")
        else None,
    )
    return requests


@allure.feature("登录模块")
@allure.story("FR-AUTH-001 账号密码登录")
def test_login_success(page):
    """A1：正确账号密码 → 进入首页，返回三段式令牌"""
    login_page = _open(page)
    body = login_page.login_with_response(
        SETTINGS["username"], SETTINGS["password"]
    )

    assert body["code"] == 200
    assert "token" in body
    assert len(body["token"].split(".")) == 3, "令牌应为三段式 JWT"
    assert "password" not in body

    login_page.wait_login_success()

    assert login_page.at_home()
    assert login_page.is_logged_in()
    assert login_page.token() == body["token"]


@allure.feature("登录模块")
@pytest.mark.parametrize(
    "username, password",
    [
        pytest.param("a", "admin123", id="账号只有1位"),
        pytest.param("a" * 21, "admin123", id="账号超过20位"),
        pytest.param(INVALID_USER, "x" * 21, id="密码超过20位"),
        pytest.param(INVALID_USER, "wrong-password", id="密码错误"),
        pytest.param("no_such_user_9527", "admin123", id="账号不存在"),
    ],
)
def test_login_invalid_credential(page, username, password):
    """B3/B4/B6/C1/C2：一律「用户不存在/密码错误」，且不进入系统"""
    login_page = _open(page)
    login_page.login(username, password)

    assert login_page.toast_text() == ERROR_TEXT
    assert not login_page.is_logged_in()


@allure.feature("登录模块")
@pytest.mark.parametrize(
    "username, password, expected",
    [
        pytest.param("", "admin123", ["请输入您的账号"], id="账号为空"),
        pytest.param(SETTINGS["username"], "", ["请输入您的密码"], id="密码为空"),
    ],
)
def test_login_empty_input(page, username, password, expected):
    """BR-AUTH-01：为空时前端提示，不发起请求"""
    login_page = _open(page)
    login_requests = _watch_login_requests(page)

    login_page.login(username, password)

    assert login_page.form_errors(len(expected)) == expected
    assert login_requests == []
    assert not login_page.is_logged_in()


@allure.feature("登录模块")
@allure.story("FR-AUTH-002 图形验证码")
def test_login_page_ready(page, api):
    """登录页元素齐全，验证码输入框与 captchaEnabled 一致"""
    login_page = _open(page)

    assert login_page.is_ready()
    assert not login_page.is_logged_in()

    payload = api.captcha().json()
    assert payload["code"] == 200
    # PRD BR-AUTH-11：关闭时登录页不显示验证码输入框
    assert login_page.captcha_visible() is payload["captchaEnabled"]


@allure.feature("登录模块")
@allure.story("FR-AUTH-006 / BR-AUTH-17 退出登录")
def test_logout_invalidates_token(page, api):
    """AC-AUTH-09：退出后原令牌再访问返回 401"""
    login_page = _open(page)
    login_page.login(SETTINGS["username"], SETTINGS["password"])
    login_page.wait_login_success()

    token = login_page.token()
    assert token
    assert api.get_info(token).json()["code"] == 200

    login_page.logout()

    assert login_page.at_login()
    assert login_page.token() is None

    response = api.get_info(token)
    assert response.status == 200, "PRD BR-AUTH-16：HTTP 状态码仍为 200"
    assert response.json()["code"] == 401


@allure.feature("登录模块")
@allure.story("BR-AUTH-14 / AC-AUTH-07 同一账号多端在线")
def test_two_sessions_do_not_kick_each_other(browser, page):
    """两个浏览器登录同一账号，互不踢出"""
    login_page = _open(page)
    login_page.login(SETTINGS["username"], SETTINGS["password"])
    login_page.wait_login_success()

    context = browser.new_context(
        viewport={"width": 1440, "height": 900},
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
    )
    context.set_default_timeout(SETTINGS["timeout"])
    second = context.new_page()

    try:
        second_login = _open(second)
        second_login.login(SETTINGS["username"], SETTINGS["password"])
        second_login.wait_login_success()

        assert login_page.is_logged_in()
        assert login_page.has_menu("系统管理")
        assert second_login.is_logged_in()
        assert second_login.has_menu("系统管理")
    finally:
        context.close()


@allure.feature("登录模块")
@allure.story("BR-AUTH-16 未登录返回 401")
def test_api_without_token_returns_401(page, api):
    """AC-AUTH-03：HTTP 200，响应体 code=401"""
    response = api.user_list()

    assert response.status == 200
    payload = response.json()
    assert payload["code"] == 401
    assert "认证失败" in payload["msg"]


@allure.feature("登录模块")
@allure.story("BR-AUTH-16 无权限返回 403")
@pytest.mark.skipif(
    not (PLAIN_USER and PLAIN_PASSWORD),
    reason="当前环境未配置无角色账号 ry",
)
def test_plain_user_has_no_menu_and_gets_403(page, api):
    """PRD 3.1：ry 可登录但无菜单，接口返回 403"""
    login_page = _open(page)

    login_page.login(PLAIN_USER, PLAIN_PASSWORD)
    login_page.wait_login_success()

    assert login_page.at_home()
    assert not login_page.has_menu("系统管理")

    response = api.user_list(login_page.token())
    assert response.status == 200
    assert response.json()["code"] == 403


@allure.feature("登录模块")
@allure.story("BR-AUTH-18 记住密码不保存密码")
@pytest.mark.xfail(
    strict=False,
    reason="PRD BR-AUTH-18 要求只保存账号与勾选状态；实测写入 password Cookie",
)
def test_remember_me_does_not_store_password(page):
    """勾选记住密码后，Cookie 中不应出现密码或其可逆密文"""
    login_page = _open(page)

    login_page.check_remember()
    login_page.login_with_response(SETTINGS["username"], SETTINGS["password"])
    login_page.wait_login_success()

    cookie_names = login_page.cookie_names()
    assert "password" not in cookie_names, f"发现敏感 Cookie：{cookie_names}"


@allure.feature("登录模块")
@allure.story("BR-AUTH-07 / AC-AUTH-05 连续失败锁定")
@pytest.mark.skipif(
    not (LOCK_USER and LOCK_PASSWORD),
    reason="锁定用例需要一次性账号：LOCK_TEST_USER / LOCK_TEST_PASSWORD",
)
def test_locked_after_five_failures(page, api):
    """连续输错 5 次后，第 6 次用正确密码仍被拒绝"""
    probe = api.login(LOCK_USER, LOCK_PASSWORD).json()
    # 账号不存在/密码不对/被停用时，跳过而不是报“锁定提示不对”
    if probe.get("code") != 200 and "锁定" not in probe.get("msg", ""):
        pytest.skip(f"锁定账号不可用：{probe}")

    for _ in range(SETTINGS.get("lock_threshold", 5)):
        response = api.login(LOCK_USER, "wrong-password")
        assert response.json()["code"] == 500

    login_page = _open(page)
    body = login_page.login_with_response(LOCK_USER, LOCK_PASSWORD)

    assert body["code"] == 500
    assert body["msg"] == LOCK_TEXT
    assert login_page.toast_text() == LOCK_TEXT