# 若依 UI 自动化测试

pytest + Playwright，页面对象（`pages/`）与测试用例（`tests/`）分离。

## 一、环境要求

| 依赖 | 用途 |
|---|---|
| Python 3.12 | 由 uv 自动管理，无需手动安装 |
| JDK 17 | 生成 Allure 报告 |
| Node.js | 安装 `allure` 命令行 |

## 二、首次安装

```powershell
uv sync
uv run playwright install chromium
npm i -g allure-commandline
```

## 三、日常运行

| 命令 | 说明 |
|---|---|
| `.\run.ps1` | dev 环境（本地演示页） |
| `.\run.ps1 -Env test` | 测试环境（若依 192.168.221.128） |
| `uv run pytest tests/test_user.py -v` | 只跑用户管理 |
| `uv run pytest -k 登录 -v` | 按用例名筛选 |
| `allure open allure-report` | 打开最近一次报告 |

## 四、目录说明

```text
├─ conftest.py        浏览器 fixture + 失败截图钩子
├─ pages/             页面对象：元素定位与操作，禁止写 assert
├─ tests/             测试用例：数据与断言，禁止写定位器
├─ utils/config.py    环境配置（地址、开关、账号）
├─ data/demo/         本地演示页（离线练习用）
├─ run.ps1            统一运行入口
└─ allure-report/     运行产物，不提交
```

## 五、环境与账号

全部在 `utils/config.py` 的 `ENVIRONMENTS` 里，每个环境一组参数：
`base_url`、`root`、`headless`、`timeout`、`username`、`password`。

切换环境只改 `TEST_ENV` 环境变量（`run.ps1 -Env` 已封装）。

## 六、新增一条用例

1. `pages/` 里建或补页面类（元素 + 操作）；
2. `tests/` 里写用例（调方法 + 断言）；
3. 跑 `uv run pytest tests/xxx.py -v`。

## 七、已知限制（重要）

1. **禁止用 `page.goto` 直接访问内部页面**。这套系统的登录态不持久，
   整页加载会掉登录，必须像用户一样点菜单进入。
2. **选择器必须唯一**。写进代码前先在浏览器 Console 验证：
   `document.querySelectorAll('选择器').length` 必须为 1。
3. **表格断言要等渲染**。`UserPage.search()` 已内置行数稳定等待，新页面照抄。