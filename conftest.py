import re
import time
from pathlib import Path

import allure
import pytest
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from utils.api import RuoYiApi
from utils.config import SETTINGS, api_prefix

SCREENSHOT_DIR = Path(__file__).parent / "screenshots"


def _safe_filename(name: str) -> str:
    """参数化用例名里可能带 : / * 等字符，落盘前替换掉。"""
    return re.sub(r'[\\/:*?"<>|]+', "_", name)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=SETTINGS["headless"])
        yield browser
        time.sleep(1)
        browser.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(
        viewport={"width": 1440, "height": 900},
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
    )
    context.set_default_timeout(SETTINGS["timeout"])
    page = context.new_page()
    yield page
    context.close()


@pytest.fixture
def auth_token(page):
    """接口登录拿 token，不经过登录页。"""
    prefix = api_prefix()
    if not prefix:
        pytest.skip("当前环境未配置后端接口地址")

    response = page.request.post(
        f"{prefix}/login",
        data={
            "username": SETTINGS["username"],
            "password": SETTINGS["password"],
        },
    )

    # 1. HTTP 层
    assert response.status == 200, (
        f"登录接口 HTTP {response.status}：{response.text()[:200]}"
    )

    # 2. 响应体必须是 JSON
    try:
        payload = response.json()
    except Exception as exc:
        raise AssertionError(
            f"登录响应不是 JSON：{response.text()[:200]}"
        ) from exc

    # 3. 业务码：若依失败时 HTTP 仍是 200
    assert payload.get("code") == 200, f"接口登录失败：{payload}"

    # 4. 成功必须带 token
    token = payload.get("token")
    assert token, f"登录响应缺少 token：{payload}"
    return token


@pytest.fixture
def api(page):
    """直接调后端的接口客户端，用 page.request 和浏览器共用上下文。"""
    prefix = api_prefix()
    if not prefix:
        pytest.skip("当前环境未配置后端接口地址")
    return RuoYiApi(page.request, prefix)


@pytest.fixture
def logged_in(page, auth_token):
    """注入 Admin-Token 后直接进首页，跳过 UI 登录。"""
    root = SETTINGS.get("root")
    if not root:
        pytest.skip("当前环境未配置站点根地址")

    cookie = {
        "name": "Admin-Token",
        "value": auth_token,
        "url": root,
        "httpOnly": False,
        "secure": False,
        "sameSite": "Lax",
    }
    # PyCharm 对 add_cookies 的 TypedDict 推断偏严，运行时没有问题
    # noinspection PyTypeChecker
    page.context.add_cookies([cookie])  # type: ignore[arg-type]

    page.goto(f"{root}/index")
    try:
        page.locator(".avatar-container").wait_for(
            state="visible", timeout=SETTINGS["timeout"]
        )
    except PlaywrightTimeoutError as exc:
        raise AssertionError(
            f"注入登录态失败，当前 URL：{page.url}"
        ) from exc

    return page


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page is not None:
            try:
                SCREENSHOT_DIR.mkdir(exist_ok=True)
                path = SCREENSHOT_DIR / f"{_safe_filename(item.name)}.png"
                page.screenshot(path=str(path))
                allure.attach.file(
                    str(path),
                    name="失败截图",
                    attachment_type=allure.attachment_type.PNG,
                )
            except Exception:
                pass
    return report