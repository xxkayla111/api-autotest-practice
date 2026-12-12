"""测试设计深度：边界值、越权、幂等。

这三类是接口测试里最能拉开差距的部分：
  边界值  —— 验证"刚好合法/刚好非法"的两端
  越权    —— 水平越权(A看B)、垂直越权(普通用户干管理员的事)
  幂等    —— 同一次业务操作重复提交，结果必须一致
"""
import pytest
import requests
from concurrent.futures import ThreadPoolExecutor


# ============================================================
# 一、边界值
# ============================================================

@pytest.mark.login
@pytest.mark.parametrize(
    "username",
    [
        pytest.param("a", id="1字符"),
        pytest.param("ab", id="2字符"),
        pytest.param("a" * 63, id="63字符"),
        pytest.param("a" * 64, id="64字符"),
        pytest.param("a" * 65, id="65字符"),
        pytest.param("a" * 255, id="255字符"),
        pytest.param("a" * 256, id="256字符"),
        pytest.param("a" * 1000, id="1000字符"),
    ],
)
def test_login_username_length(base_url, username):
    """用户名各种长度：一律 401，绝不允许 500"""
    resp = requests.post(f"{base_url}/login", json={"username": username, "password": "123456"}, timeout=10)
    assert resp.status_code in (400, 401), f"{len(username)} 字符用户名返回 {resp.status_code}"


@pytest.mark.login
@pytest.mark.parametrize(
    "password",
    [
        pytest.param("a", id="1字符"),
        pytest.param("a" * 255, id="255字符"),
        pytest.param("a" * 256, id="256字符"),
        pytest.param("a" * 1000, id="1000字符"),
    ],
)
def test_login_password_length(base_url, password):
    """密码各种长度：一律 401，不允许 500"""
    resp = requests.post(f"{base_url}/login", json={"username": "cheng", "password": password}, timeout=10)
    assert resp.status_code == 401


@pytest.mark.login
def test_login_only_spaces(base_url):
    """全是空格：strip 之后为空，应视为缺失 → 400"""
    resp = requests.post(f"{base_url}/login", json={"username": "   ", "password": "123456"}, timeout=10)
    assert resp.status_code == 400
    assert resp.json()["code"] == 1001


@pytest.mark.login
def test_login_leading_trailing_space(base_url):
    """首尾空格应被 strip：带空格的正确账号依然能登录"""
    resp = requests.post(f"{base_url}/login", json={"username": "  cheng  ", "password": " 123456 "}, timeout=10)
    assert resp.status_code == 200
    assert resp.json()["data"]["username"] == "cheng"


@pytest.mark.login
@pytest.mark.parametrize(
    "username",
    [
        pytest.param("CHENG", id="全大写"),
        pytest.param("Cheng", id="首字母大写"),
        pytest.param("cheng😀", id="带emoji"),
        pytest.param("cheng\ttab", id="带制表符"),
    ],
)
def test_login_username_case_and_charset(base_url, username):
    """大小写敏感、特殊字符：都不能匹配到真实用户 → 401"""
    resp = requests.post(f"{base_url}/login", json={"username": username, "password": "123456"}, timeout=10)
    assert resp.status_code == 401


@pytest.mark.auth
@pytest.mark.parametrize(
    "token",
    [
        pytest.param("", id="空token"),
        pytest.param("0" * 32, id="32位伪造token"),
        pytest.param("Bearer", id="只有Bearer单词"),
    ],
)
def test_profile_token_boundary(base_url, token):
    """token 边界：空/伪造，一律 401，不允许 500"""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    resp = requests.get(f"{base_url}/profile", headers=headers, timeout=10)
    assert resp.status_code == 401
    assert resp.json()["code"] == 1003


@pytest.mark.auth
def test_profile_token_too_long(base_url):
    """超长 token（10000 字符）：请求在 nginx 层就被 400 挡下，根本到不了应用

    实测结论：nginx 默认 large_client_header_buffers 8k，
    请求头超过上限直接返回 400 Bad Request，应用连日志都收不到。
    这告诉我们：测"边界"要先分清拦截发生在哪一层（网关 / 应用）。
    """
    resp = requests.get(
        f"{base_url}/profile",
        headers={"Authorization": "Bearer " + "z" * 10000},
        timeout=10,
    )
    assert resp.status_code == 400, f"超长请求头应由网关拒绝(400)，实际 {resp.status_code}"


# ============================================================
# 二、越权
# ============================================================

@pytest.mark.auth
def test_unauthenticated_access(base_url):
    """未登录访问任何需要鉴权的接口都必须 401"""
    for path in ("/profile", "/balance", "/user/cheng"):
        resp = requests.get(f"{base_url}{path}", timeout=10)
        assert resp.status_code == 401, f"{path} 未登录返回 {resp.status_code}"


@pytest.mark.auth
def test_horizontal_privilege_escalation(base_url, token):
    """水平越权：cheng 的 token 查 zhangwei 的资料，必须 403"""
    resp = requests.get(f"{base_url}/user/zhangwei", headers={"Authorization": f"Bearer {token}"}, timeout=10)
    assert resp.status_code == 403
    assert resp.json()["code"] == 1004


@pytest.mark.auth
def test_escalation_leaks_no_data(base_url, token):
    """越权被拒时，响应里不能带出对方任何敏感字段（防信息泄露）"""
    resp = requests.get(f"{base_url}/user/zhangwei", headers={"Authorization": f"Bearer {token}"}, timeout=10)
    body = resp.text
    for secret in ("13800000002", "张某", "vip_level"):
        assert secret not in body, f"403 响应泄露了字段: {secret}"


@pytest.mark.auth
def test_self_access_ok(base_url, token):
    """查自己应该正常返回"""
    resp = requests.get(f"{base_url}/user/cheng", headers={"Authorization": f"Bearer {token}"}, timeout=10)
    assert resp.status_code == 200
    assert resp.json()["data"]["username"] == "cheng"


@pytest.mark.auth
def test_cannot_read_admin(base_url, token):
    """普通用户不能查管理员资料"""
    resp = requests.get(f"{base_url}/user/admin", headers={"Authorization": f"Bearer {token}"}, timeout=10)
    assert resp.status_code == 403


@pytest.mark.auth
def test_admin_can_read_others(base_url):
    """垂直权限：admin 可以查任何人"""
    r = requests.post(f"{base_url}/login", json={"username": "admin", "password": "admin123"}, timeout=10)
    assert r.status_code == 200, f"admin 登录失败: {r.text}"
    admin_token = r.json()["data"]["token"]
    resp = requests.get(f"{base_url}/user/cheng", headers={"Authorization": f"Bearer {admin_token}"}, timeout=10)
    assert resp.status_code == 200
    assert resp.json()["data"]["username"] == "cheng"


@pytest.mark.auth
def test_token_not_in_other_users_params(base_url, token):
    """把 token 挂在别人的路径上：仍按 token 身份判定，不能越权"""
    resp = requests.get(f"{base_url}/user/zhangwei?token={token}", timeout=10)
    assert resp.status_code == 403


@pytest.mark.auth
def test_forged_token_rejected(base_url):
    """伪造 token 访问他人资料：401"""
    resp = requests.get(f"{base_url}/user/cheng", headers={"Authorization": "Bearer deadbeef" * 4}, timeout=10)
    assert resp.status_code == 401


# ============================================================
# 三、幂等
# ============================================================

@pytest.mark.login
def test_redeem_requires_login(base_url):
    """兑换必须登录"""
    resp = requests.post(f"{base_url}/redeem", json={"code": "WELCOME2026"}, timeout=10)
    assert resp.status_code == 401


@pytest.mark.login
def test_redeem_invalid_code(base_url, token):
    """兑换码不存在 → 404"""
    resp = requests.post(
        f"{base_url}/redeem", json={"code": "NOT-EXIST"}, headers={"Authorization": f"Bearer {token}"}, timeout=10
    )
    assert resp.status_code == 404
    assert resp.json()["code"] == 1006


@pytest.mark.login
@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({}, id="空对象"),
        pytest.param({"code": ""}, id="空字符串"),
        pytest.param({"code": "   "}, id="全空格"),
        pytest.param({"code": 123}, id="数字"),
        pytest.param({"code": None}, id="null"),
    ],
)
def test_redeem_bad_code(base_url, token, payload):
    """兑换码参数边界：一律 400"""
    resp = requests.post(
        f"{base_url}/redeem", json=payload, headers={"Authorization": f"Bearer {token}"}, timeout=10
    )
    assert resp.status_code == 400


@pytest.mark.login
def test_redeem_is_idempotent(base_url, token):
    """同一兑换码连续提交两次：余额只能加一次

    不假设"当前是第几次兑换"，而是对比前后余额，这样重复跑用例也不会假失败。
    """
    headers = {"Authorization": f"Bearer {token}"}
    before = requests.get(f"{base_url}/balance", headers=headers, timeout=10).json()["data"]["balance"]

    r1 = requests.post(f"{base_url}/redeem", json={"code": "WELCOME2026"}, headers=headers, timeout=10)
    r2 = requests.post(f"{base_url}/redeem", json={"code": "WELCOME2026"}, headers=headers, timeout=10)
    assert r1.status_code == 200 and r2.status_code == 200

    after = requests.get(f"{base_url}/balance", headers=headers, timeout=10).json()["data"]["balance"]
    # 首次兑换 +100；再次提交不加
    assert after - before in (0, 100), f"余额异常：{before} → {after}"
    assert r2.json()["data"]["balance"] == after, "第二次响应里的余额与真实余额不一致"


@pytest.mark.login
def test_redeem_concurrent_idempotent(base_url, token):
    """并发 5 个相同请求：余额最多只加一次（防重复发放）"""
    headers = {"Authorization": f"Bearer {token}"}
    before = requests.get(f"{base_url}/balance", headers=headers, timeout=10).json()["data"]["balance"]

    def fire():
        return requests.post(
            f"{base_url}/redeem", json={"code": "WELCOME2026"}, headers=headers, timeout=10
        ).status_code

    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = list(pool.map(lambda _: fire(), range(5)))

    after = requests.get(f"{base_url}/balance", headers=headers, timeout=10).json()["data"]["balance"]
    assert all(c == 200 for c in codes), f"并发请求出现非 200: {codes}"
    assert after - before in (0, 100), f"并发下重复发放：{before} → {after}"