# ysu-api

> [English](README.md) | [中文](README.zh-CN.md)

燕山大学统一身份认证（CAS）与教务系统的 FastAPI 第三方 API，是 [`ysu-sdk`](../ysu-sdk) 的
HTTP 封装层。

- 暴露 SDK 的全部 CAS 登录流程（含验证码、SMS / cpdaily MFA）。
- 暴露 SDK 的全部教务查询能力（成绩、统计 / 分布 / 排名、GPA、课表、考试、学籍、培养方案、
  学业完成 / 预警、评教）。

## 设计原则

- **无状态**：服务端不持有任何用户凭据；每次请求通过 `X-CAS-Credential` Header 携带
  Base64 编码的 CAS cookie JSON（即 `CASCredential.to_json()` 的产出），并可附带
  `X-JWXT-Session` Header 传递 jwxt 域 cookie。
- **会话旋转**：每次请求结束后，服务端可能通过响应头回传更新后的
  `X-CAS-Credential` / `X-JWXT-Session`（由 `SessionRotationMiddleware` 实现）。
  客户端应读取并持久化它们，以减少 CAS 往返。
- **错误透传**：SDK 抛出的 `CASError` / `JWXTError` 体系会被映射为带 `code` 字段的
  HTTP 响应（详见「错误模型」），便于客户端按业务码分支处理。
- **写操作仅评教**：与 SDK 一致，唯一会修改服务端状态的接口是 `POST /jwxt/evaluation/submit`。

## 安装

需要 Python ≥ 3.12 与 [`uv`](https://docs.astral.sh/uv/)。
`ysu-sdk` 已在 `pyproject.toml` 中声明为 path 依赖，由 uv 自动解析：

```bash
uv sync
# 或
uv pip install -e .
```

## 启动

```bash
uv run python -m ysu_api.main
```

服务默认监听 `0.0.0.0:11920`，启动后访问 <http://localhost:11920/docs> 查看
Swagger UI，或 <http://localhost:11920/redoc> 查看 ReDoc。

也可以直接用 uvicorn 启动（生产场景推荐）：

```bash
uv run uvicorn ysu_api.main:app --host 0.0.0.0 --port 11920
```

### 环境变量

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `YSU_API_HOST` | `0.0.0.0` | 仅当通过 `python -m ysu_api.main` 启动时生效 |
| `YSU_API_PORT` | `11920` | 同上 |
| `YSU_API_RELOAD` | `0` | 设为 `1` 开启 uvicorn 热重载（开发用） |
| `YSU_API_LOG_LEVEL` | `INFO` | 标准 logging 级别名 |
| `YSU_API_CORS_ORIGINS` | *未设* | 逗号分隔的允许来源；不设则**不**启用 CORS。设为 `*` 会自动关闭 `allow_credentials` 以遵循浏览器策略 |

## 认证流程

API 的两条登录路径完全沿用 SDK 的设计：可以一次性提交，也可以分步走以适配 Web 前端。

### 方式一：一次性登录（`POST /auth/login`）

适合 CLI / 脚本：拿到用户密码与 MFA 验证码后单次完成。

```bash
curl -sX POST http://localhost:11920/auth/login \
  -H 'Content-Type: application/json' \
  -d '{
    "username": "<学号>",
    "password": "<密码>",
    "captcha": "",
    "mfa_code": "<手机验证码>",
    "mfa_method": "cpdaily"
  }'
# → {"credential": "<base64-json>"}
```

若服务端要求验证码而 `captcha` 为空 → 返回 `403 NEED_CAPTCHA`，先调用
`POST /auth/captcha` 拿到 Base64 PNG 后再重试。

若服务端要求 MFA 而 `mfa_code` 为空 → 返回 `403 MFA_REQUIRED`。

### 方式二：分步登录（适合 Web 前端）

适用于无法在同一请求里完成「读取用户密码 → 弹 MFA 输入框 → 再次提交」的场景。

```text
1. POST /auth/captcha          → 必要时拿到图形验证码
2. POST /auth/login/step1      → 提交用户名 / 密码 (/ 验证码)
                                  - authenticated=true → 已得 credential，结束
                                  - needs_mfa=true     → 拿到临时 credential，进入 3
3. POST /auth/login/mfa/request  (Header: X-CAS-Credential)  → 请服务端下发短信
4. POST /auth/login/mfa/submit   (Header: X-CAS-Credential)  → 提交验证码，拿到正式 credential
```

得到的 `credential` 字符串就是后续所有教务接口的认证凭据，请通过
`X-CAS-Credential` Header 携带。也可额外提供 `X-JWXT-Session` Header
（详见下方「会话旋转」）以跳过 CAS `authorize` 冷路径：

```bash
curl -s http://localhost:11920/jwxt/student/info \
  -H "X-CAS-Credential: $CREDENTIAL" \
  -H "X-JWXT-Session: $JWXT_SESSION"
```

客户端应同时持久化两个 Header（如浏览器 `localStorage`），并在**每次**
请求后从响应头读取最新值更新本地存储（详见「会话旋转」）。凭据过期时教务
接口会返回 `401 not authenticated`，重新走登录流程即可。

## API 速览

完整规格见运行后的 `/docs`。下列只列分类与代表性端点。

### 认证 / 凭据 (`/auth`)

| 端点 | 用途 |
| --- | --- |
| `POST /auth/captcha` | 取图形验证码（如服务端需要） |
| `POST /auth/login` | 一次性登录 |
| `POST /auth/login/step1` | 分步登录 - 提交账号密码 |
| `POST /auth/login/mfa/request` | 分步登录 - 请求 MFA 验证码 |
| `POST /auth/login/mfa/submit` | 分步登录 - 提交 MFA 验证码 |
| `GET  /auth/status` | 检查 credential 是否仍有效 |

### 教务系统 (`/jwxt`)

所有 `/jwxt/*` 端点均要求 `X-CAS-Credential` Header，并可选接受
`X-JWXT-Session`（详见「会话旋转」）。

| 端点 | 用途 |
| --- | --- |
| `GET  /jwxt/student/info` | 学生基本信息 |
| `GET  /jwxt/grades` | 成绩查询（分页 / 按学期 / 按课程名过滤） |
| `GET  /jwxt/gpa` | 学分绩点统计 |
| `GET  /jwxt/grades/statistics` | 成绩统计（教学班或课程总体） |
| `GET  /jwxt/grades/distribution` | 成绩分布（按等级分桶） |
| `GET  /jwxt/grades/ranking` | 学生成绩排名 |
| `GET  /jwxt/schedule` | 理论课表 |
| `GET  /jwxt/schedule/experimental` | 实验选课课表 |
| `GET  /jwxt/schedule/unscheduled` | 未排课程列表 |
| `GET  /jwxt/class-periods` | 课表节次配置 |
| `GET  /jwxt/term-calendar` | 学期校历 |
| `GET  /jwxt/current-week` | 当前 / 指定日期所属教学周 |
| `GET  /jwxt/exams` | 考试安排 |
| `GET  /jwxt/training-plan` | 培养方案课程列表 |
| `GET  /jwxt/academic-completion` | 学业完成情况 |
| `GET  /jwxt/academic-warnings` | 学业预警 |
| `GET  /jwxt/evaluation/types` | 评教类型与待评数量 |
| `GET  /jwxt/evaluation/pending` | 指定类型下的待评任务列表 |
| `GET  /jwxt/evaluation/detail` | 评教问卷题目 |
| `POST /jwxt/evaluation/calculate-score` | 答案预检（不写库） |
| `POST /jwxt/evaluation/submit` | 提交答卷（**唯一写接口，不可撤回**） |

成绩统计、分布、排名三个端点共用同一套调度规则：`class_id` 与 `course_code`
**必须二选一**。两者都传或都不传都会按 SDK 行为抛 `JWXTBusinessError` /
`ValueError`（前者会被映射为 422）。

## 会话旋转

请求执行期间，SDK 可能刷新 CAS 域 cookie（如 `happyVoyage`）或 jwxt 域
cookie（`JSESSIONID`、`_WEU`）。为了让客户端同步这些更新，
`SessionRotationMiddleware` 会在**每次**响应中回传最新快照：

| 响应头 | 内容 |
| --- | --- |
| `X-CAS-Credential` | Base64 编码的 `CASCredential.to_json()` |
| `X-JWXT-Session` | Base64 编码的 `JWXTSession.to_json()`（仅非空时） |

客户端**必须**在每次 API 调用后读取这些响应头并覆盖本地存储。即使传了过期
的 `X-JWXT-Session` 也是安全的——服务端会自动降级到冷路径（多一次 CAS
`authorize`），但持久化最新值能显著减少访问 `cer.ysu.edu.cn` 的频次。

当配置了 `YSU_API_CORS_ORIGINS` 时，这两个响应头已加入 `expose_headers`，
浏览器 JS 可以直接读取。

## 错误模型

SDK 异常会被统一映射成下面这套响应（详见 `ysu_api/exc_handlers.py`）：

| HTTP | `code` | 触发条件 |
| ---: | --- | --- |
| 401 | *(none)* | `NotAuthenticatedError` / `LoginFailedError` / `NotLoggedInError`：凭据缺失或失效 |
| 403 | `NEED_CAPTCHA` | 一次性登录时未带验证码 |
| 403 | `MFA_REQUIRED` | 一次性登录时未带 MFA 验证码 |
| 403 | `MFA_FAILED` | MFA 验证码错误 / 过期 |
| 422 | `<EMAP code>` | `JWXTBusinessError`：服务端业务规则拒绝（如「未到评教时间」） |
| 429 | `IP_BLOCKED` | 认证网关临时封禁当前 IP |
| 500 | `CAS_ERROR` | CAS 体系其他未分类异常 |
| 502 | `CAS_PROTOCOL_ERROR` | CAS 响应格式异常 |
| 502 | `JWXT_PROTOCOL_ERROR` | 教务系统响应格式异常（非 JSON / envelope 残缺等） |

响应体形如：

```json
{"detail": "human-readable message", "code": "NEED_CAPTCHA"}
```

`code` 仅在上表中给出时存在；客户端建议优先按 `code` 分支，把 `detail` 留给展示。

## 安全注意事项

- **凭据保护**：`X-CAS-Credential` 与 `X-JWXT-Session` 均等价于活动会话 cookie，
  泄漏后任何人都能以该账号身份调用教务接口。在 HTTPS 传输之外，客户端应像保护
  access token 一样保管它们。
- **默认不开 CORS**：`YSU_API_CORS_ORIGINS` 未设置时不挂载 `CORSMiddleware`。
  浏览器前端部署时再按需配置白名单。
- **凭据 Header 仅在必要时发送**：`/auth/login` 与 `/auth/login/step1` 不读取
  `X-CAS-Credential`，可避免凭据穿过未登录路径。
