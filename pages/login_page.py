import time
from urllib.parse import urlparse

import allure
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from pages.base_page import BasePage
from utils.config import login_url


class LoginPage(BasePage):
    """若依（RuoYi-Vue3）登录页。

    只放元素定位与页面动作，不写 assert；断言全部在 tests/。
    """

    USERNAME = 'input[placeholder="账号"]'
    PASSWORD = 'input[placeholder="密码"]'
    SUBMIT = "button.el-button--primary"
    REMEMBER = ".el-checkbox"
    CAPTCHA_INPUT = 'input[placeholder="验证码"]'
    FORM_ERROR = ".el-form-item__error"  # 表单校验红字（前端拦截）
    TOAST_ERROR = ".el-message--error"  # 顶部提示（后端返回）

    AVATAR = ".avatar-container"  # 登录后右上角头像
    MENU = ".el-menu"

    # ---------- 打开与输入 ----------

    @allure.step("打开登录页")
    def open(self, url: str | None = None) -> None:
        self.page.goto(url or login_url())
        self.page.locator(self.USERNAME).wait_for(state="visible")

    def is_ready(self) -> bool:
        """账号框、密码框、登录按钮都在，页面才算渲染完。"""
        return (
            self.page.locator(self.USERNAME).count() > 0
            and self.page.locator(self.PASSWORD).count() > 0
            and self.page.locator(self.SUBMIT).count() > 0
        )

    @allure.step("输入账号：{username}")
    def fill_username(self, username: str) -> None:
        self.fill(self.USERNAME, username)

    @allure.step("输入密码")
    def fill_password(self, password: str) -> None:
        self.fill(self.PASSWORD, password)

    @allure.step("点击登录")
    def submit(self) -> None:
        self.click(self.SUBMIT)

    def login(self, username: str, password: str, code: str | None = None) -> None:
        """填账号密码并提交；验证码开启时传 code。"""
        self.fill_username(username)
        self.fill_password(password)
        if code is not None:
            self.fill(self.CAPTCHA_INPUT, code)
        self.submit()

    def login_with_response(self, username: str, password: str) -> dict:
        """提交登录并返回 /login 接口 JSON（成功、失败都返回）。"""
        with self.page.expect_response(
            lambda r: r.request.method == "POST"
            and r.url.rstrip("/").endswith("/login")
        ) as info:
            self.login(username, password)

        try:
            return info.value.json()
        except Exception as exc:
            raise RuntimeError(
                f"/login 响应不是 JSON：{info.value.text()[:200]}"
            ) from exc

    # ---------- 登录结果 ----------

    def wait_login_success(self, timeout_ms: int = 15000) -> None:
        """头像可见=成功；错误提示可见=失败；都没有=超时。

        状态判断放在浏览器里一次完成，避免 Python 轮询和多次 RPC 的竞态。
        """
        try:
            handle = self.page.wait_for_function(
                """([avatarSel, toastSel]) => {
                    const visible = (el) =>
                        !!el && el.getClientRects().length > 0;

                    const avatar = document.querySelector(avatarSel);
                    if (visible(avatar) && !location.pathname.endsWith("/login")) {
                        return { status: "success" };
                    }

                    const toasts = Array.from(document.querySelectorAll(toastSel))
                        .filter(visible);
                    if (toasts.length > 0) {
                        const toast = toasts[toasts.length - 1];
                        return {
                            status: "failure",
                            text: (toast.innerText || "").trim(),
                            url: location.href,
                        };
                    }
                    return null;
                }""",
                arg=[self.AVATAR, self.TOAST_ERROR],
                timeout=timeout_ms,
            )
        except PlaywrightTimeoutError as exc:
            raise PlaywrightTimeoutError(
                f"登录超时：仍停在 {self.page.url}"
            ) from exc

        result = handle.json_value()
        if result.get("status") == "failure":
            raise RuntimeError(
                f"登录失败：{result.get('text', '')}（当前 {result.get('url')}）"
            )

    def toast_texts(self) -> list[str]:
        """当前可见的错误提示，按出现顺序返回。"""
        toasts = self.page.locator(f"{self.TOAST_ERROR}:visible")
        return [
            toasts.nth(i).inner_text().strip()
            for i in range(toasts.count())
        ]

    def toast_text(self) -> str:
        """等最新一条错误提示出现并返回文字。"""
        toasts = self.page.locator(f"{self.TOAST_ERROR}:visible")
        toasts.last.wait_for(state="visible")
        return toasts.last.inner_text().strip()

    def form_errors(
        self,
        expected_count: int | None = None,
        timeout_ms: int = 3000,
    ) -> list[str]:
        """前端表单校验红字，按出现顺序返回。

        expected_count 用于等所有红字渲染完，避免只等到第一条就断言。
        """
        errors = self.page.locator(self.FORM_ERROR)
        errors.first.wait_for(state="visible")

        if expected_count:
            deadline = time.monotonic() + timeout_ms / 1000
            while time.monotonic() < deadline:
                visible = [
                    errors.nth(i)
                    for i in range(errors.count())
                    if errors.nth(i).is_visible()
                ]
                if len(visible) >= expected_count:
                    break
                self.page.wait_for_timeout(50)

        return [
            errors.nth(i).inner_text().strip()
            for i in range(errors.count())
            if errors.nth(i).is_visible()
        ]

    def at_login(self) -> bool:
        return urlparse(self.page.url).path == "/login"

    def at_home(self) -> bool:
        return urlparse(self.page.url).path == "/index"

    def is_logged_in(self) -> bool:
        """登录后右上角头像出现，才算进了系统。"""
        avatar = self.page.locator(self.AVATAR)
        return avatar.count() > 0 and avatar.first.is_visible()

    def hint_text(self) -> str:
        """兼容旧调用，等价于 toast_text()。"""
        return self.toast_text()

    # ---------- 令牌、Cookie 与菜单 ----------

    def cookie_names(self) -> set[str]:
        """当前浏览器上下文里的 Cookie 名，记住密码用例断言用。"""
        return {cookie["name"] for cookie in self.page.context.cookies()}

    def token(self) -> str | None:
        """RuoYi 把 JWT 放在 Admin-Token Cookie 里。"""
        for cookie in self.page.context.cookies():
            if cookie["name"] == "Admin-Token":
                return cookie["value"]
        return None

    def menu_text(self) -> str:
        menu = self.page.locator(self.MENU)
        return menu.first.inner_text() if menu.count() else ""

    def has_menu(self, text: str) -> bool:
        return text in self.menu_text()

    # ---------- 记住密码 / 验证码 ----------

    def check_remember(self, checked: bool = True) -> None:
        box = self.page.locator(self.REMEMBER)
        is_checked = "is-checked" in (box.get_attribute("class") or "")
        if is_checked != checked:
            box.click()

    def captcha_visible(self) -> bool:
        captcha = self.page.locator(self.CAPTCHA_INPUT)
        return captcha.count() > 0 and captcha.first.is_visible()

    # ---------- 退出 ----------

    @allure.step("退出登录")
    def logout(self) -> None:
        avatar = self.page.locator(self.AVATAR)
        avatar.wait_for(state="visible")

        # 优先点内层触发器，有些版本 handler 挂在这里
        trigger = self.page.locator(f"{self.AVATAR} .avatar-wrapper")
        if trigger.count() == 0:
            trigger = avatar

        item = self.page.locator(".el-dropdown-menu__item:visible").filter(
            has_text="退出登录"
        )

        for _ in range(3):
            self.page.keyboard.press("Escape")  # 先关掉可能已经展开的菜单

            # 1. hover 触发
            trigger.hover()
            try:
                item.first.wait_for(state="visible", timeout=1000)
                break
            except PlaywrightTimeoutError:
                pass

            # 2. click 触发
            trigger.click()
            try:
                item.first.wait_for(state="visible", timeout=2000)
                break
            except PlaywrightTimeoutError:
                pass

            # 3. 兜底：绕过命中检测，直接派发 click
            avatar.dispatch_event("click")
            try:
                item.first.wait_for(state="visible", timeout=2000)
                break
            except PlaywrightTimeoutError:
                continue
        else:
            raise RuntimeError(
                "用户菜单没有展开："
                f"url={self.page.url}, "
                f"avatar={avatar.count()}, "
                f"dropdown={self.page.locator('.el-dropdown-menu').count()}, "
                f"items={self.page.locator('.el-dropdown-menu__item').count()}"
            )

        item.first.click()

        box = self.page.locator(".el-message-box")
        box.wait_for(state="visible")

        # 等到服务端 /logout 返回，再断言旧 token 失效
        with self.page.expect_response(
            lambda r: "/logout" in r.url and r.request.method == "POST",
            timeout=5000,
        ):
            box.locator("button.el-button--primary").click()

        self.page.wait_for_url(lambda url: urlparse(url).path == "/login")