"""接口自动化测试用例（pytest + requests）

运行方法（在 api-test-practice 目录下）：
    D:\Develop\testing\.venv\Scripts\python.exe -m pytest -v

只跑冒烟用例：
    ... -m smoke

pytest 认哪些是测试用例：
    - 文件名必须 test_ 开头
    - 函数名必须 test_ 开头
    - 用 assert 判断，断言失败这条用例就失败

注意：base_url / account / token 都是 conftest.py 里定义的 fixture，
作为函数参数写进来即可，pytest 会自动注入（不用自己调用）。
"""
import pytest
import requests


# ---------- 1. 基础接口 ----------

@pytest.mark.smoke
def test_ping(base_url):
    """探活：服务活着就返回 pong"""
    resp = requests.get(f"{base_url}/ping", timeout=10)
    assert resp.status_code == 200
    assert resp.json()["code"] == 0


# ---------- 2. 登录：正例 ----------

@pytest.mark.login
def test_login_success(base_url, account):
    """正确账号密码：200 + code=0 + 带 token + 用户名对得上"""
    resp = requests.post(f"{base_url}/login", json=account, timeout=10)
    body = resp.json()

    assert resp.status_code == 200, f"状态码应为 200，实际 {resp.status_code}"
    assert body["code"] == 0, f"业务码应为 0，实际 {body['code']}"
    assert body["data"]["username"] == account["username"]
    assert body["data"]["token"], "token 不能为空"


# ---------- 3. 登录：异常用例（数据驱动） ----------

@pytest.mark.login
@pytest.mark.parametrize(
    "payload, expect_status, expect_code",
    [
        pytest.param({"username": "cheng"}, 400, 1001, id="缺password"),
        pytest.param({"username": "", "password": "123456"}, 400, 1001, id="用户名为空"),
        pytest.param({}, 400, 1001, id="全空"),
        pytest.param({"username": "cheng", "password": "wrong"}, 401, 1002, id="密码错误"),
        pytest.param({"username": "nobody", "password": "123456"}, 401, 1002, id="用户不存在"),
    ],
)
def test_login_invalid(base_url, payload, expect_status, expect_code):
    """参数缺失/为空 → 400+1001；账号或密码错 → 401+1002"""
    resp = requests.post(f"{base_url}/login", json=payload, timeout=10)
    body = resp.json()

    assert resp.status_code == expect_status, f"状态码应为 {expect_status}，实际 {resp.status_code}"
    assert body["code"] == expect_code, f"业务码应为 {expect_code}，实际 {body['code']}"


# ---------- 4. 鉴权 ----------

@pytest.mark.auth
def test_profile_without_token(base_url):
    """不带 token：必须被拒绝（401 + 1003）"""
    resp = requests.get(f"{base_url}/profile", timeout=10)
    assert resp.status_code == 401
    assert resp.json()["code"] == 1003


@pytest.mark.smoke
@pytest.mark.auth
def test_profile_with_token(base_url, token):
    """带真 token：必须返回自己的数据"""
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{base_url}/profile", headers=headers, timeout=10)
    body = resp.json()

    assert resp.status_code == 200
    assert body["code"] == 0
    assert body["data"]["username"] == "cheng"


@pytest.mark.auth
def test_profile_with_wrong_token(base_url):
    """伪造 token：必须被拒绝"""
    headers = {"Authorization": "Bearer fake-token-123456"}
    resp = requests.get(f"{base_url}/profile", headers=headers, timeout=10)
    assert resp.status_code == 401
    assert resp.json()["code"] == 1003
