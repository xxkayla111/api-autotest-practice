# 接口自动化测试练习项目

基于 **pytest + requests** 的接口自动化测试示例，覆盖登录、参数校验、token 鉴权等典型场景。

被测服务是自己用 Flask 搭的接口靶子（部署在云服务器上，由 nginx 反向代理对外提供），
接口带完整的参数校验和 token 鉴权，能真实测出 400 / 401 / 200 等不同响应。

## 技术栈

- Python 3.14
- pytest（用例组织、参数化、fixture、标记）
- requests（发 HTTP 请求）
- pytest-html（生成 HTML 测试报告）

## 项目结构

```
api-test-practice/
├── config.ini          # 环境地址与账号（不提交，见 config.ini.example）
├── config.ini.example  # 配置模板
├── pytest.ini          # pytest 配置：标记声明、报告参数
├── conftest.py         # fixture：读配置、登录拿 token
├── test_api.py         # 测试用例
└── report.html         # 运行后生成（不提交）
```

## 用例覆盖

| 类别 | 用例 | 断言 |
|---|---|---|
| 基础 | 探活 | HTTP 200 + 业务码 0 |
| 登录正例 | 正确账号密码 | 200 + code=0 + token 非空 + 用户名正确 |
| 登录异常（数据驱动 5 组） | 缺密码 / 用户名为空 / 全空 / 密码错 / 用户不存在 | 400+1001 或 401+1002 |
| 鉴权 | 不带 token / 带真 token / 带伪造 token | 401 / 200 / 401 |

断言同时校验 **HTTP 状态码** 和 **响应体业务码**，避免"HTTP 200 但业务失败"的假通过。

## 运行

```bash
# 1. 准备配置
cp config.ini.example config.ini    # 填入自己的地址和账号

# 2. 安装依赖
pip install pytest requests pytest-html

# 3. 跑全部用例
pytest -v

# 4. 只跑冒烟用例
pytest -m smoke -v
```

运行后生成 `report.html`，可直接在浏览器打开查看通过率与每条用例详情。

## 设计要点

- **配置与代码分离**：地址、账号放 `config.ini`，切换环境不改代码
- **fixture 管理登录态**：`scope="session"` 只登录一次，所有用例复用 token
- **数据驱动**：一组参数化覆盖 5 条异常用例
- **用例分类**：`smoke` / `login` / `auth` 三类标记，可按需筛选执行
- **敏感信息不入库**：`config.ini` 加入 `.gitignore`，仓库只留模板