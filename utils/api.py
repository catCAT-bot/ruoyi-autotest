from playwright.sync_api import APIRequestContext, APIResponse


class RuoYiApi:
    """若依后端接口的最小封装：只发请求，不做断言。"""

    def __init__(self, request: APIRequestContext, prefix: str):
        self.request = request
        self.prefix = prefix.rstrip("/")

    def login(self, username: str, password: str) -> APIResponse:
        return self.request.post(
            f"{self.prefix}/login",
            data={"username": username, "password": password},
        )

    def captcha(self) -> APIResponse:
        return self.request.get(f"{self.prefix}/captchaImage")

    def get_info(self, token: str | None = None) -> APIResponse:
        return self._get("/getInfo", token)

    def user_list(self, token: str | None = None, **params) -> APIResponse:
        params.setdefault("pageNum", 1)
        params.setdefault("pageSize", 10)
        return self._get("/system/user/list", token, params)

    def _get(self, path: str, token=None, params=None) -> APIResponse:
        return self.request.get(
            f"{self.prefix}{path}",
            headers=self._headers(token),
            params=params,
        )

    @staticmethod
    def _headers(token: str | None) -> dict:
        return {"Authorization": f"Bearer {token}"} if token else {}