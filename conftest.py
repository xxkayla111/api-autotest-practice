"""conftest.py —— pytest 共享配置：读配置、提供 fixture。"""
import configparser
from pathlib import Path

import pytest
import requests

CONFIG_FILE = Path(__file__).parent / "config.ini"


@pytest.fixture(scope="session")
def cfg():
    """读取 config.ini，整个会话只读一次"""
    parser = configparser.ConfigParser()
    parser.read(CONFIG_FILE, encoding="utf-8-sig")
    return parser


@pytest.fixture(scope="session")
def base_url(cfg):
    """被测服务地址，来自配置文件"""
    return cfg["env"]["base_url"]


@pytest.fixture(scope="session")
def account(cfg):
    """登录账号，来自配置文件"""
    return {
        "username": cfg["account"]["username"],
        "password": cfg["account"]["password"],
    }


@pytest.fixture(scope="session")
def token(base_url, account):
    """整个测试会话只登录一次，把 token 交给需要它的用例"""
    resp = requests.post(f"{base_url}/login", json=account, timeout=10)
    assert resp.status_code == 200, f"登录失败，状态码 {resp.status_code}"
    return resp.json()["data"]["token"]
