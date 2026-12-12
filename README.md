# Any Router 多账号自动签到

[![GitHub Actions](https://github.com/millylee/anyrouter-check-in/workflows/PR%20Quality%20Checks/badge.svg)](https://github.com/millylee/anyrouter-check-in/actions)
[![codecov](https://codecov.io/gh/millylee/anyrouter-check-in/branch/main/graph/badge.svg)](https://codecov.io/gh/millylee/anyrouter-check-in)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/millylee/anyrouter-check-in/main.svg)](https://results.pre-commit.ci/latest/github/millylee/anyrouter-check-in/main)
[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/downloads/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![License](https://img.shields.io/github/license/millylee/anyrouter-check-in)](LICENSE)

多平台多账号自动签到，理论上支持所有 NewAPI、OneAPI 平台，目前内置支持 Any Router 与 Agent Router，其它可根据文档进行摸索配置。

推荐搭配使用[Auo](https://github.com/millylee/auo)，支持任意 Claude Code Token 切换的工具。

**维护开源不易，如果本项目帮助到了你，请帮忙点个 Star，谢谢!**

用于 Claude Code 中转站 Any Router 网站多账号每日签到，每次签到可获得 $25 额度，[点击这里注册](https://anyrouter.top/sign-up?aff=7jlC)。

## 功能特性

- ✅ 多平台（兼容 NewAPI 与 OneAPI）
- ✅ 单个/多账号自动签到
- ✅ 账号密码登录（适配新版 new-api 的 JWT 认证）
- ✅ 多种机器人通知（可选）
- ✅ 绕过 WAF 限制

## 使用方法

### 1. Fork 本仓库

点击右上角的 "Fork" 按钮，将本仓库 fork 到你的账户。

### 2. 准备账号信息

AnyRouter 使用**账号密码**登录，只需准备好每个账号的登录用户名（或邮箱）和密码，脚本会自动完成绕过 WAF、登录和签到。

### 3. 设置 GitHub Environment Secret

1. 在你 fork 的仓库中，点击 "Settings" 选项卡
2. 在左侧菜单中找到 "Environments" -> "New environment"
3. 新建一个名为 `production` 的环境
4. 点击新建的 `production` 环境进入环境配置页
5. 点击 "Add environment secret" 创建 secret：
   - Name: `ANYROUTER_ACCOUNTS`
   - Value: 你的多账号配置数据

### 4. 多账号配置格式

支持单个与多个账号配置，可选 `name` 和 `provider` 字段：

```json
[
  {
    "name": "我的主账号",
    "username": "your_username",
    "password": "your_password"
  },
  {
    "name": "备用账号",
    "username": "another_username",
    "password": "another_password"
  }
]
```

**字段说明**：

- `username` (必需)：登录用户名或邮箱
- `password` (必需)：登录密码
- `provider` (可选)：指定使用的服务商，默认为 `anyrouter`
- `name` (可选)：自定义账号显示名称，用于通知和日志中标识账号

**默认值说明**：

- 如果未提供 `provider` 字段，默认使用 `anyrouter`
- 如果未提供 `name` 字段，会使用 `Account 1`、`Account 2` 等默认名称
- `anyrouter` 与 `agentrouter` 配置已内置，无需填写

> 密码只应保存在 GitHub Secret 或本地 `.env`（已被 `.gitignore` 忽略）中，切勿提交到仓库。

### 5. 启用 GitHub Actions

1. 在你的仓库中，点击 "Actions" 选项卡
2. 如果提示启用 Actions，请点击启用
3. 找到 "AnyRouter 自动签到" workflow
4. 点击 "Enable workflow"

### 6. 测试运行

你可以手动触发一次签到来测试：

1. 在 "Actions" 选项卡中，点击 "AnyRouter 自动签到"
2. 点击 "Run workflow" 按钮
3. 确认运行

![运行结果](./assets/check-in.png)

## 执行时间

默认每 6 小时运行一次，时间已错开整点。可以自行编辑 `.github/workflows/checkin.yml` 中的 `cron`，提交到仓库的默认分支后生效：

```yaml
on:
  schedule:
    - cron: '17 */6 * * *'
  workflow_dispatch:
```

cron 的五个字段依次为：`分 时 日 月 星期`，这里使用 **UTC 时间**。北京时间／台北时间是 UTC+8。

| 希望的执行时间 | cron 表达式 | UTC+8 对应时间 |
| --- | --- | --- |
| 每 6 小时（默认） | `17 */6 * * *` | 每天 02:17、08:17、14:17、20:17 |
| 每 3 小时 | `17 */3 * * *` | 每天 02:17、05:17、08:17、11:17、14:17、17:17、20:17、23:17 |
| 每 2 小时 | `17 */2 * * *` | 每个偶数小时的第 17 分钟 |
| 每天 08:17 | `17 0 * * *` | 每天 08:17 |
| 每天 08:17、20:17 | `17 0,12 * * *` | 每天 08:17、20:17 |

- GitHub Actions 的 `schedule.cron` 不能直接读取 Secrets 或 Variables；修改周期需要编辑工作流文件。
- GitHub 定时任务可能延迟，负载高时也可能丢弃，无法保证每隔固定小时准时执行。错开整点只能减少高峰影响。
- 签到按站点的自然日计算，每天可领取一次；同一天重复执行并收到明确的“已签到”消息时视为成功。
- 可以随时在 Actions 页面选择 `Run workflow` 手动执行。只在默认分支启用的定时任务才会运行。
- 如果需要更可靠的固定时间，请在持续开机的电脑或服务器上使用 Windows 任务计划程序／系统 cron 执行 `uv run --frozen checkin.py`；本脚本运行一次就退出，不会自行常驻。

### 签到重试与稳定性

无需额外配置即可启用以下改进：

- 网络超时、连接错误与 HTTP 408、425、429、500、502、503、504 最多尝试 3 次，支持 `Retry-After` 等待时间（最多 60 秒）。
- 单个账号遇到临时网络／服务端错误时重新获取 WAF cookies、登录并签到，默认最多尝试 3 次，间隔 15、30 秒；成功账号立即结束本次处理。
- 登录返回非 JSON 页面、错误的响应结构、明确的账号密码错误或 HTTP 400／401／403／404／405／422 时直接报告该账号失败，不再重复等待；不会掩盖其他账号的失败。
- WAF 页面加载后继续等待必需 cookies 就绪，并保留站点签发的其他 cookies，避免丢失额外验证信息。
- 日志实时显示处理进度与每次尝试耗时；多个账号依次处理时，可直接看到当前失败原因。
- 登录与后续 API 使用一致的浏览器请求头，不再声明客户端未安装解码器的压缩格式。
- 非 JSON 页面不会再因为包含 `success` 被误判成功；自动签到必须成功获取用户信息才能确认。
- 有账号在重试后仍失败时，Actions 会标为失败并保留通知，便于发现漏签；手动和定时任务串行执行。

可在 `Settings → Environments → production → Environment variables` 或仓库 `Settings → Secrets and variables → Actions → Variables` 中添加：

| Variable | 默认值 | 可用范围 | 说明 |
| --- | --- | --- | --- |
| `CHECKIN_MAX_ATTEMPTS` | `3` | `1`～`5` | 每个账号完整流程的最大尝试次数，包含首次执行 |
| `CHECKIN_RETRY_DELAY` | `15` | `0`～`120` | 账号重试的初始等待秒数，之后按倍数增加，最多 120 秒 |

本地运行时可在 `.env` 中设置同名变量。密码错误、人机验证或接口变更需要修正配置／适配站点，重试不能保证解决。

## 注意事项

- 可以在 Actions 页面查看详细的运行日志
- 仅所有账号均成功时任务才显示成功；部分失败会在其他账号处理完成后以失败状态退出
- 公开仓库 60 天内没有任何活动时，GitHub 会自动停用定时任务，收到提醒邮件后点击重新启用即可

## 自定义 Provider 配置（可选）

默认情况下，`anyrouter`、`agentrouter` 已内置配置，无需额外设置。如果你需要使用其他服务商，可以通过环境变量 `PROVIDERS` 配置：

### 基础配置（仅域名）

大多数情况下，只需提供 `domain` 即可，其他路径会自动使用默认值：

```json
{
  "customrouter": {
    "domain": "https://custom.example.com"
  }
}
```

### 完整配置（自定义路径）

如果服务商使用了不同的 API 路径、请求头或需要 WAF 绕过，可以额外指定：

```json
{
  "customrouter": {
    "domain": "https://custom.example.com",
    "login_path": "/login",
    "login_api_path": "/api/user/login",
    "sign_in_path": "/api/user/checkin",
    "user_info_path": "/api/user/self",
    "bypass_method": "waf_cookies",
    "waf_cookie_names": ["acw_tc", "cdn_sec_tc", "acw_sc__v2"]
  }
}
```

### 在 GitHub Actions 中配置

1. 进入你的仓库 Settings -> Environments -> production
2. 添加新的 secret：
   - Name: `PROVIDERS`
   - Value: 你的 provider 配置（JSON 格式）

**字段说明**：

- `domain` (必需)：服务商的域名
- `login_path` (可选)：登录页面路径，默认为 `/login`（仅在 `bypass_method` 为 `"waf_cookies"` 时用于获取 WAF cookies）
- `login_api_path` (可选)：账号密码登录 API 路径，默认为 `/api/user/login`
- `sign_in_path` (可选)：签到 API 路径，默认为 `/api/user/sign_in`，新版 new-api 为 `/api/user/checkin`；设为 `null` 表示无需调用签到接口（查询用户信息时自动完成签到）
- `user_info_path` (可选)：用户信息 API 路径，默认为 `/api/user/self`
- `api_user_key` (可选)：用户 ID 请求头名称，默认为 `new-api-user`（仅旧版 new-api 需要，登录后自动填入）
- `bypass_method` (可选)：WAF 绕过方法
  - `"waf_cookies"`：使用 Playwright 打开浏览器获取 WAF cookies 后再执行签到
  - 不设置或 `null`：不获取 WAF cookies，直接请求（适合无 WAF 保护的网站）
- `waf_cookie_names` (可选)：绕过 WAF 所需 cookie 的名称列表，`bypass_method` 为 `waf_cookies` 时必须设置

**内置配置说明**：

- `anyrouter`：
  - `bypass_method: "waf_cookies"`，`waf_cookie_names: ["acw_tc", "cdn_sec_tc", "acw_sc__v2"]`
  - `sign_in_path: "/api/user/checkin"`
- `agentrouter`：
  - `bypass_method: "waf_cookies"`，`waf_cookie_names: ["acw_tc"]`
  - `sign_in_path: null`（查询用户信息时自动完成签到）

**重要提示**：

- `PROVIDERS` 是可选的，不配置则使用内置的 `anyrouter` 和 `agentrouter`
- 自定义的 provider 配置会覆盖同名的默认配置

## 开启通知

脚本支持多种通知方式，可以通过配置以下环境变量开启，如果 `webhook` 有要求安全设置，例如钉钉，可以在新建机器人时选择自定义关键词，填写 `AnyRouter`。

### 邮箱通知(STMP)

- `EMAIL_USER`: 发件人邮箱地址/STMP 登录地址
- `EMAIL_PASS`: 发件人邮箱密码/授权码
- `EMAIL_SENDER`: 邮件显示的发件人地址(可选，默认: EMAIL_USER)
- `CUSTOM_SMTP_SERVER`: 自定义发件人 SMTP 服务器(可选)
- `EMAIL_TO`: 收件人邮箱地址

### 钉钉机器人

- `DINGDING_WEBHOOK`: 钉钉机器人的 Webhook 地址

### 飞书机器人

- `FEISHU_WEBHOOK`: 飞书机器人的 Webhook 地址

### 企业微信机器人

- `WEIXIN_WEBHOOK`: 企业微信机器人的 Webhook 地址

### PushPlus 推送

- `PUSHPLUS_TOKEN`: PushPlus 的 Token

### Server 酱

- `SERVERPUSHKEY`: Server 酱的 SendKey

### Telegram Bot

- `TELEGRAM_BOT_TOKEN`: Telegram Bot 的 Token
- `TELEGRAM_CHAT_ID`: Telegram Chat ID

### Gotify 推送

- `GOTIFY_URL`: Gotify 服务的 URL 地址（例如: https://your-gotify-server/message）
- `GOTIFY_TOKEN`: Gotify 应用的访问令牌
- `GOTIFY_PRIORITY`: Gotify 消息优先级 (1-10, 默认为 9)

### Bark 推送

- `BARK_KEY`: Bark 应用的 Key（APP 打开时即可看到）
- `BARK_SERVER`: 自建 Bark 服务器地址 (可选，默认: https://api.day.app)

配置步骤：

1. 在仓库的 Settings -> Environments -> production -> Environment secrets 中添加上述环境变量
2. 每个通知方式都是独立的，可以只配置你需要的推送方式
3. 如果某个通知方式配置不正确或未配置，脚本会自动跳过该通知方式

## 故障排除

如果签到失败，请检查：

1. 账号配置格式是否正确（必须是 JSON 数组）
2. 账号密码是否正确（可在浏览器中手动登录验证）
3. 报 401 `invalid access token`：检查账号是否采用 `username` + `password` 格式、登录返回的认证信息与 Provider 接口配置是否匹配
4. 站点是否开启了人机验证（Turnstile），开启后账号密码登录会失败
5. 网站是否更改了登录或签到接口
6. 查看 Actions 运行日志获取详细错误信息
7. Actions 没有生成运行记录：检查工作流是否启用、修改是否已提交到默认分支；这是调度问题，脚本内重试无法补发未触发的任务
8. 工作流在等待审批：检查 `production` 环境是否设置了必需审核者，定时无人值守运行需要相应的环境策略
9. 仍缺少 WAF cookies：确认站点当前使用的 cookie 名称是否与 Provider 配置一致；不要为了隐藏失败随意删减必需 cookie

## 本地开发环境设置

如果你需要在本地测试或开发，请按照以下步骤设置：

```bash
# 安装所有依赖
uv sync --dev

# 安装 Playwright 浏览器
uv run playwright install chromium

# 创建 .env 文件并配置（注意：JSON 必须是单行格式）
# 示例：
# ANYROUTER_ACCOUNTS=[{"name":"账号1","username":"your_username","password":"your_password"}]
# PROVIDERS={"agentrouter":{"domain":"https://agentrouter.org"}}

# 运行签到脚本
uv run checkin.py
```

## 测试

```bash
uv sync --dev

# 安装 Playwright 浏览器
uv run playwright install chromium

# 运行测试
uv run pytest tests/

# 查看测试覆盖率
uv run pytest tests/ --cov=. --cov-report=html
```

## 贡献指南

欢迎贡献代码！在提交 Pull Request 之前，请阅读[贡献指南](CONTRIBUTING.md)。

### 代码质量

本项目使用以下工具确保代码质量：

- **Ruff**: 代码风格检查和格式化
- **MyPy**: 静态类型检查
- **Bandit**: 安全漏洞扫描
- **Pytest**: 自动化测试
- **pre-commit**: Git 提交前自动检查

所有 Pull Request 会自动运行以下检查：

- ✅ 代码风格检查（Ruff Lint & Format）
- ✅ 类型检查（MyPy）
- ✅ 安全扫描（Bandit）
- ✅ 测试运行（Pytest）
- ✅ 测试覆盖率报告（Codecov）

### 本地开发

```bash
# 安装开发依赖
uv sync --dev

# 安装 pre-commit 钩子
uv run pre-commit install

# 运行代码检查
uv run ruff check .
uv run ruff format .
uv run mypy .
uv run bandit -r . -c pyproject.toml

# 运行测试
uv run pytest tests/ --cov=.
```

## 免责声明

本脚本仅用于学习和研究目的，使用前请确保遵守相关网站的使用条款.
