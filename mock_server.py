"""本地 Mock 接口服务（只用 Python 标准库，不用装任何额外东西）。

启动：python mock_server.py
访问：http://127.0.0.1:8000/api/users
停止：Ctrl + C

它模拟的是一个「用户管理」后端，提供给下面的接口测试用例练手：
  GET  /health              健康检查
  GET  /api/users           用户列表
  GET  /api/users/{id}      用户详情（不存在返回 404）
  POST /api/login           登录（admin / 123456 才能成功）
"""
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

USERS = [
    {"id": 1, "name": "张伟", "age": 32, "email": "zhangwei@example.com", "active": True},
    {"id": 2, "name": "李娜", "age": 28, "email": "lina@example.com", "active": True},
    {"id": 3, "name": "王强", "age": 35, "email": "wangqiang@example.com", "active": False},
]


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"status": "ok"})

        if self.path == "/api/users":
            return self._send(200, {"total": len(USERS), "items": USERS})

        m = re.match(r"^/api/users/(\d+)$", self.path)
        if m:
            uid = int(m.group(1))
            for u in USERS:
                if u["id"] == uid:
                    return self._send(200, u)
            return self._send(404, {"error": "user not found"})

        return self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return self._send(400, {"error": "invalid json"})

        if self.path == "/api/login":
            if data.get("username") == "admin" and data.get("password") == "123456":
                return self._send(200, {"token": "fake-token-abc", "expires_in": 3600})
            return self._send(401, {"error": "用户名或密码错误"})

        return self._send(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        """关掉默认的访问日志，控制台干净一点。"""
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    print("mock server running at http://127.0.0.1:8000")
    server.serve_forever()