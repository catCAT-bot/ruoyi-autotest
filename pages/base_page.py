from playwright.sync_api import Page


class BasePage:
    """所有页面的基类：只放"每个页面都通用"的操作。

    约定：
    - 不出现任何具体页面的元素
    - 永远不写 assert
    """

    # 把 Playwright 的 page 存成成员变量，后续所有操作都通过它执行
    def __init__(self, page: Page):
        self.page = page

    # 打开网址，等价于浏览器地址栏输入后回车
    def open(self, url: str) -> None:
        self.page.goto(url)

    def click(self, selector: str) -> None:
        self.page.locator(selector).click()

    def fill(self, selector: str, value: str) -> None:
        self.page.locator(selector).fill(value)

    def text_of(self, selector: str) -> str:
        return self.page.locator(selector).inner_text()

    def visible(self, selector: str) -> bool:
        return self.page.locator(selector).is_visible()
