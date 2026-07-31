import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = PROJECT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import uvicorn
import webview

from app.main import app


def available_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_until_ready(url: str, timeout: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=0.5) as response:
                if response.status == 200:
                    return True
        except OSError:
            time.sleep(0.15)
    return False


def main() -> int:
    port = available_port()
    url = f"http://127.0.0.1:{port}"
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=port,
            log_config=None,
            access_log=False,
        )
    )
    server_thread = threading.Thread(target=server.run, name="tuimian-local-server", daemon=True)
    server_thread.start()
    if not wait_until_ready(url):
        server.should_exit = True
        webview.create_window("推免申请工作台 · 启动失败", html="<h2 style='font-family:sans-serif;padding:32px'>本地服务启动失败，请重新安装或查看程序目录中的日志。</h2>", width=620, height=260)
        webview.start()
        return 1

    if "--smoke-test" in sys.argv:
        server.should_exit = True
        server_thread.join(timeout=4)
        return 0

    webview.create_window(
        "推免申请工作台",
        url=url,
        width=1400,
        height=900,
        min_size=(1080, 700),
        background_color="#f7f4eb",
        text_select=True,
    )
    try:
        webview.start(debug=False)
    finally:
        server.should_exit = True
        server_thread.join(timeout=4)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
