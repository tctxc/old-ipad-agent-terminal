#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
old-ipad-agent-terminal
------------------------
轻量 Web 终端，让老 iPad / 老浏览器访问 AI Agent。

设计要点
- 仅用 Python 标准库（http.server + urllib），零依赖
- 前端 chat.html：纯 ES3、零框架、老 Safari 友好
- 后端对接任意 OpenAI 风格 /v1/chat/completions（OpenClaw / Hermes / Ollama / 自建）
- Token 留在后端，前端不接触；可选 Basic Auth

环境变量
- AGENT_URL     后端 OpenAI 兼容根地址，默认 http://127.0.0.1:18789
- AGENT_TOKEN   Bearer token，可空
- AGENT_MODEL   模型名，默认 "openclaw"
- LISTEN_HOST   监听地址，默认 0.0.0.0
- LISTEN_PORT   端口，默认 8788
- AGENT_TIMEOUT 请求超时秒数，默认 180
- MAX_TURNS     保留历史轮数，默认 16
- AUTH_USER / AUTH_PASS  可选 Basic Auth（都设置才启用）
"""
import base64
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
CHAT_HTML = os.path.join(HERE, "chat.html")

AGENT_URL = os.environ.get("AGENT_URL", "http://127.0.0.1:18789").rstrip("/")
AGENT_TOKEN = os.environ.get("AGENT_TOKEN", "")
AGENT_MODEL = os.environ.get("AGENT_MODEL", "openclaw")
LISTEN_HOST = os.environ.get("LISTEN_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("LISTEN_PORT", "8788"))
TIMEOUT = int(os.environ.get("AGENT_TIMEOUT", "180"))
MAX_TURNS = int(os.environ.get("MAX_TURNS", "16"))

AUTH_USER = os.environ.get("AUTH_USER", "")
AUTH_PASS = os.environ.get("AUTH_PASS", "")
AUTH_ENABLED = bool(AUTH_USER and AUTH_PASS)

HISTORY = {}  # user_id -> [ {"role":..,"content":..}, ... ]
HISTORY_LOCK = threading.Lock()

EMPTY_REPLY = "No response from agent."


def call_agent(user_id, text):
    user_id = user_id or "ipad"
    with HISTORY_LOCK:
        hist = HISTORY.get(user_id, [])
        messages = hist + [{"role": "user", "content": text}]
    payload = json.dumps({
        "model": AGENT_MODEL,
        "messages": messages,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(AGENT_URL + "/v1/chat/completions", data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    if AGENT_TOKEN:
        req.add_header("Authorization", "Bearer " + AGENT_TOKEN)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        data = json.loads(r.read().decode("utf-8"))
    try:
        reply = data["choices"][0]["message"]["content"]
    except Exception:
        return "[parse error] " + json.dumps(data)[:500]
    if reply and reply != EMPTY_REPLY:
        with HISTORY_LOCK:
            h = HISTORY.get(user_id, [])
            h.append({"role": "user", "content": text})
            h.append({"role": "assistant", "content": reply})
            if len(h) > MAX_TURNS * 2:
                h = h[-MAX_TURNS * 2:]
            HISTORY[user_id] = h
    return reply


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, code, body, ctype, extra_headers=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _check_auth(self):
        if not AUTH_ENABLED:
            return True
        hdr = self.headers.get("Authorization", "")
        if not hdr.startswith("Basic "):
            return False
        try:
            raw = base64.b64decode(hdr[6:]).decode("utf-8")
            u, p = raw.split(":", 1)
        except Exception:
            return False
        import hmac
        return (hmac.compare_digest(u.encode(), AUTH_USER.encode())
                and hmac.compare_digest(p.encode(), AUTH_PASS.encode()))

    def _require_auth(self):
        if self._check_auth():
            return True
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="old-ipad-agent-terminal"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def do_GET(self):
        if not self._require_auth():
            return
        if self.path in ("/", "/index.html"):
            try:
                with open(CHAT_HTML, "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            except Exception as e:
                self._send(500, "missing chat.html: %s" % e, "text/plain")
        elif self.path.startswith("/api/reset"):
            qs = self.path.split("user=", 1)
            uid = qs[1].split("&")[0] if len(qs) > 1 else None
            with HISTORY_LOCK:
                if uid:
                    HISTORY.pop(uid, None)
                else:
                    HISTORY.clear()
            self._send(200, json.dumps({"ok": 1}), "application/json")
        elif self.path == "/health":
            self._send(200, "ok", "text/plain")
        else:
            self._send(404, "not found", "text/plain")

    def do_POST(self):
        if not self._require_auth():
            return
        if self.path != "/api/send":
            self._send(404, "not found", "text/plain")
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(n)
            req = json.loads(raw.decode("utf-8"))
            text = (req.get("text") or "").strip()
            user_id = req.get("user") or "ipad"
            if not text:
                self._send(400, json.dumps({"error": "empty"}), "application/json")
                return
            reply = call_agent(user_id, text)
            self._send(200, json.dumps({"reply": reply}, ensure_ascii=False),
                       "application/json; charset=utf-8")
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:500]
            self._send(502, json.dumps({"error": "upstream %s" % e.code, "detail": msg}),
                       "application/json")
        except Exception as e:
            self._send(500, json.dumps({"error": str(e)}, ensure_ascii=False),
                       "application/json")

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    srv = ThreadingHTTPServer((LISTEN_HOST, LISTEN_PORT), Handler)
    sys.stderr.write("old-ipad-agent-terminal listening on %s:%d -> %s (auth=%s)\n"
                     % (LISTEN_HOST, LISTEN_PORT, AGENT_URL, "on" if AUTH_ENABLED else "off"))
    srv.serve_forever()


if __name__ == "__main__":
    main()
