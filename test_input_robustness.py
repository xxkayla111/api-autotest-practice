"""输入健壮性用例：服务端面对非法输入时应返回 400 而不是 500。

一条合格的后端接口，遇到"类型不对 / 结构不对 / 格式不对"的请求，
必须给出可预期的 4xx，而不是抛异常返回 500。
500 意味着服务端崩了——这是缺陷，不是正常响应。
"""
import pytest
import requests


# ---------- 类型错误：字段本该是字符串 ----------

@pytest.mark.login
@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"username": "cheng", "password": 123456}, id="password是数字"),
        pytest.param({"username": 123, "password": "123456"}, id="username是数字"),
        pytest.param({"username": ["cheng"], "password": "123456"}, id="username是数组"),
        pytest.param({"username": "cheng", "password": {"a": 1}}, id="password是对象"),
    ],
)
def test_login_field_type_error(base_url, payload):
    """字段类型不对：应返回 400 参数缺失，不能 500"""
    resp = requests.post(f"{base_url}/login", json=payload, timeout=10)
    assert resp.status_code == 400, f"类型错误应返回 400，实际 {resp.status_code}"
    assert resp.json()["code"] == 1001


# ---------- 结构错误：整个 body 不是 JSON 对象 ----------

@pytest.mark.login
def test_login_body_is_array(base_url):
    """body 是数组而不是对象：应返回 400"""
    resp = requests.post(f"{base_url}/login", json=[1, 2, 3], timeout=10)
    assert resp.status_code == 400, f"body 为数组应返回 400，实际 {resp.status_code}"
    assert resp.json()["code"] == 1001


@pytest.mark.login
def test_login_body_is_string(base_url):
    """body 是 JSON 字符串而不是对象：应返回 400"""
    resp = requests.post(f"{base_url}/login", json="hello", timeout=10)
    assert resp.status_code == 400, f"body 为字符串应返回 400，实际 {resp.status_code}"
    assert resp.json()["code"] == 1001


# ---------- 格式错误：不是 JSON ----------

@pytest.mark.login
def test_login_form_encoded(base_url):
    """用表单格式提交（Content-Type 不是 JSON）：应返回 400"""
    resp = requests.post(
        f"{base_url}/login",
        data={"username": "cheng", "password": "123456"},
        timeout=10,
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == 1001


@pytest.mark.login
def test_login_broken_json(base_url):
    """JSON 语法错误：应返回 400"""
    resp = requests.post(
        f"{base_url}/login",
        data="{bad json",
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == 1001


@pytest.mark.login
def test_login_empty_body(base_url):
    """完全不带 body：应返回 400"""
    resp = requests.post(f"{base_url}/login", timeout=10)
    assert resp.status_code == 400
    assert resp.json()["code"] == 1001


@pytest.mark.login
def test_login_null_field(base_url):
    """字段值为 null：应返回 400"""
    resp = requests.post(f"{base_url}/login", json={"username": None, "password": "123456"}, timeout=10)
    assert resp.status_code == 400
    assert resp.json()["code"] == 1001


# ---------- 安全相关：SQL 注入与超长输入 ----------

@pytest.mark.login
@pytest.mark.parametrize(
    "username, password",
    [
        pytest.param("' OR '1'='1", "x", id="SQL注入_单引号"),
        pytest.param("cheng' --", "x", id="SQL注入_注释"),
        pytest.param("a" * 1000, "123456", id="用户名1000字符"),
        pytest.param("cheng", "b" * 1000, id="密码1000字符"),
    ],
)
def test_login_malicious_input(base_url, username, password):
    """注入串和超长输入都不能绕过校验，必须 401；也不允许 500"""
    resp = requests.post(f"{base_url}/login", json={"username": username, "password": password}, timeout=10)
    assert resp.status_code == 401, f"应返回 401，实际 {resp.status_code}"
    assert resp.json()["code"] == 1002


# ---------- 方法错误 ----------

@pytest.mark.login
def test_login_wrong_method(base_url):
    """用 GET 访问只接受 POST 的接口：应返回 405"""
    resp = requests.get(f"{base_url}/login", timeout=10)
    assert resp.status_code == 405