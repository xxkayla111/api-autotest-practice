"""conftest.py —— pytest 共享配置：读配置、探活、提供 fixture。

配置优先级：环境变量 > config.ini
    API_BASE_URL / API_USERNAME / API_PASSWORD

为什么这么设计：
    config.ini 里有服务器地址和密码，不进仓库；
    CI 上没有这个文件，就用环境变量注入。
    同一套用例，本地和流水线都能跑。
"""
import configparser
import os
from pathlib import Path

import pytest
import requests

CONFIG_FILE = Path(__file__).parent / "config.ini"

# 本地默认值：config.ini 不存在时（比如 CI）用它兜底
DEFAULTS = {
    "base_url": "http://120.26.105.183/api",
    "username": "cheng",
    "password": "123456",
}


def load_values():
    values = dict(DEFAULTS)

    if CONFIG_FILE.exists():
        parser = configparser.ConfigParser()
        parser.read(CONFIG_FILE, encoding="utf-8-sig")
        if parser.has_option("env", "base_url"):
            values["base_url"] = parser["env"]["base_url"]
        if parser.has_option("account", "username"):
            values["username"] = parser["account"]["username"]
        if parser.has_option("account", "password"):
            values["password"] = parser["account"]["password"]

    # 环境变量优先级最高：CI 里用这个，覆盖上面所有值
    values["base_url"] = os.getenv("API_BASE_URL", values["base_url"]).rstrip("/")
    values["username"] = os.getenv("API_USERNAME", values["username"])
    values["password"] = os.getenv("API_PASSWORD", values["password"])
    return values


@pytest.fixture(scope="session")
def cfg():
    """配置字典，整个会话只读一次"""
    return load_values()


@pytest.fixture(scope="session")
def base_url(cfg):
    """被测服务地址"""
    return cfg["base_url"]


@pytest.fixture(scope="session")
def account(cfg):
    """登录账号"""
    return {"username": cfg["username"], "password": cfg["password"]}


@pytest.fixture(scope="session", autouse=True)
def check_target_alive(base_url):
    """开跑前先探活：靶子没起来就立刻停下，给出人话提示

    没有这一步，服务挂了你只会看到 64 条用例全红，
    还要一条条翻日志才知道"根本不是代码的问题"。
    """
    try:
        resp = requests.get(f"{base_url}/ping", timeout=10)
    except requests.RequestException as exc:
        pytest.exit(f"被测服务不可达：{base_url}（{exc}）", returncode=2)

    if resp.status_code != 200:
        pytest.exit(f"被测服务异常：{base_url}/ping 返回 {resp.status_code}", returncode=2)


@pytest.fixture(scope="session")
def token(base_url, account):
    """整个测试会话只登录一次，把 token 交给需要它的用例"""
    resp = requests.post(f"{base_url}/login", json=account, timeout=10)
    assert resp.status_code == 200, f"登录失败，状态码 {resp.status_code}"
    return resp.json()["data"]["token"]