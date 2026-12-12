# 接口自动化测试练习项目

![API Tests](https://github.com/xxkayla111/api-autotest-practice/actions/workflows/api-test.yml/badge.svg)

基于 **pytest + requests** 的接口自动化测试项目，覆盖登录鉴权、参数健壮性、边界值、越权与幂等；
每次 push 由 **GitHub Actions** 自动运行全部用例并上传 HTML 报告。

被测服务是自己用 Flask 写的接口靶子（部署在云服务器，nginx 反向代理对外），
带完整的参数校验与 token 鉴权，能真实产生 400 / 401 / 403 / 404 / 200 等响应。

## 数据

- 用例数：**64 条**（本地 8 秒，CI 约 36 秒——跨地域网络延迟）
- 测试文件：3 个；发现并修复的真实缺陷：1 个（缺陷记录见归档 DEF-001）

## 技术栈

- Python 3.12+（CI 用 3.12，本地 3.14）
- pytest：参数化、fixture、标记、HTML 报告
- requests：发 HTTP 请求
- pytest-html：HTML 报告
- GitHub Actions：持续集成

## 项目结构

```
api-test-practice/
├── .github/workflows/api-test.yml   # CI 流水线
├── config.ini.example  # 配置模板（真实 config.ini 不入库）
├── pytest.ini          # 标记声明、报告参数
├── conftest.py         # 配置读取 + 探活 + 登录 token fixture
├── requirements.txt    # CI 依赖
├── test_api.py         # 基础用例 10 条
├── test_input_robustness.py  # 输入健壮性 15 条
├── test_design_deep.py       # 边界/越权/幂等 39 条
└── report.html         # 运行后生成（不提交）
```

## 用例覆盖

| 类别 | 条数 | 覆盖点 |
|---|---|---|
| 基础 | 10 | 探活、登录正例、登录异常 5 组数据驱动、token 鉴权 |
| 输入健壮性 | 15 | 字段类型错误、body 结构错误、非 JSON、SQL 注入串、超长输入、错误方法 |
| 边界值 | 16 | 用户名/密码 1~1000 字符逐档、全空格、首尾空格、大小写、emoji、token 边界 |
| 越权 | 8 | 未登录 401、水平越权 403、403 不泄露字段、admin 垂直权限、伪造 token |
| 幂等 | 10 | 兑换码重复提交只生效一次、并发 5 请求不重复发放、码参数边界 |

断言同时校验 **HTTP 状态码** 和 **响应体业务码**，避免"HTTP 200 但业务失败"的假通过。

## 本地运行

```bash
cp config.ini.example config.ini     # 填入地址与账号
pip install -r requirements.txt
pytest -v                            # 全部用例
pytest -m smoke -v                   # 只跑冒烟
```

## CI 运行

push 到 `main` 或提 PR 自动触发；也可在 Actions 页面手动 Run workflow。

流水线步骤：装 Python 3.12 → 装依赖 → `curl` 探活 → 跑 pytest → 上传 `report.html` 制品。
配置通过环境变量注入（`API_BASE_URL` / `API_USERNAME` / `API_PASSWORD`），
所以**同一套用例，本地读 config.ini、CI 读环境变量**，代码零改动。

## 设计要点

- **配置与代码分离**：本地用 `config.ini`（不入库），CI 用环境变量
- **fixture 管理登录态**：`scope="session"` 只登录一次
- **会话级探活**：靶子不可达时 `pytest.exit` 立即停下，给出人话提示，而不是 64 条全红
- **数据驱动**：一组参数化覆盖多档边界/异常
- **幂等验证用前后状态对比**：不看响应码，看余额是否真的只加一次
- **边界测试先定位拦截层**：10000 字符 token 是 nginx 层 400，不是应用缺陷
- **敏感信息不入库**：`config.ini`、`report.html`、`.venv` 均忽略