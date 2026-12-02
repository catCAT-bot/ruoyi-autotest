import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEMO_DIR = BASE_DIR / "data" / "demo"

# 去系统里找一个叫 TEST_ENV 的环境变量；找不到就用 "dev"。
CURRENT_ENV = os.getenv("TEST_ENV", "dev").lower()

ENVIRONMENTS = {
    "dev": {
        "base_url": (DEMO_DIR / "login.html").as_uri(),
        "headless": True,
        "timeout": 5000,
        "username": "admin",
        "password": "123456",
    },
    "test": {
        "base_url": "http://192.168.221.128/login",
        "root": "http://192.168.221.128",
        "headless": False,  # 第一次跑先看得见
        "timeout": 15000,  # 内网虚拟机，给宽一点
        "username": "admin",
        "password": "admin123",
        "invalid_user": "autotest_err_user",
        # PRD 3.1 测试账号矩阵：无角色账号
        "plain_username": "ry",
        "plain_password": "admin123",
        # PRD BR-AUTH-07：连续 5 次密码错误锁定 10 分钟
        "lock_threshold": 5,
        # 锁定用例需要一次性账号；账号需先在用户管理里创建
        "lock_user": os.getenv("LOCK_TEST_USER", "autotest_lock"),
        "lock_password": os.getenv("LOCK_TEST_PASSWORD", "123456"),
    },
    "prod": {
        "base_url": "https://www.example.com/login",
        "headless": True,
        "timeout": 10000,
        "username": "admin",
        "password": "admin123",
    },
}

if CURRENT_ENV not in ENVIRONMENTS:
    raise RuntimeError(f"未知环境 {CURRENT_ENV}，可选：{list(ENVIRONMENTS)}")

SETTINGS = ENVIRONMENTS[CURRENT_ENV]


def login_url() -> str:
    return SETTINGS["base_url"]


def api_prefix() -> str | None:
    """后端接口前缀：test 环境用 root + /prod-api，其它环境返回 None。"""
    root = SETTINGS.get("root")
    return f"{root.rstrip('/')}/prod-api" if root else None