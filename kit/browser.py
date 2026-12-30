"""A very small remote control for the Chrome on this computer. It needs no extra package.

Chrome starts without a window and with an empty profile, so your own tabs, cookies and passwords stay untouched."""
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

PLACES = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium"]


class Browser:
    def __init__(self):
        chrome = next((found for place in PLACES if (found := shutil.which(place))), None)
        if chrome is None:
            raise RuntimeError("Chrome was not found. Agent 25 needs it.")
        self.profile = tempfile.mkdtemp(prefix="demostore-chrome-")
        self.process = subprocess.Popen(
            [chrome, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.profile}", "--no-first-run",
             "--no-default-browser-check", "--window-size=900,900", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.number, self.line = 0, None
        try:
            port = self._port()
            pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=10))
            page = next(page for page in pages if page["type"] == "page")
            self._connect(port, page["webSocketDebuggerUrl"].split(str(port), 1)[1])
        except BaseException:
            self.close()
            raise

    def _port(self):
        file = Path(self.profile) / "DevToolsActivePort"
        for _ in range(200):
            if file.exists() and (text := file.read_text()).count("\n"):
                return int(text.splitlines()[0])
            time.sleep(0.1)
        raise RuntimeError("Chrome did not start.")

    def _connect(self, port, path):
        self.line = socket.create_connection(("127.0.0.1", port), timeout=20)
        key = base64.b64encode(os.urandom(16)).decode()
        self.line.sendall((f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        self.stream = self.line.makefile("rb")
        while self.stream.readline() not in (b"\r\n", b""):
            pass

    def _send(self, method, **params):
        """Send one command and wait for its answer."""
        self.number += 1
        data, mask = json.dumps({"id": self.number, "method": method, "params": params}).encode(), os.urandom(4)
        if len(data) < 126:
            size = bytes([0x80 | len(data)])
        else:
            size = b"\xfe" + struct.pack(">H", len(data)) if len(data) < 65536 else b"\xff" + struct.pack(">Q", len(data))
        self.line.sendall(b"\x81" + size + mask + bytes(byte ^ mask[place % 4] for place, byte in enumerate(data)))
        while True:
            answer = json.loads(self._receive())
            if answer.get("id") == self.number:
                return answer.get("result", {})

    def _receive(self):
        whole = b""
        while True:
            head = self.stream.read(2)
            if len(head) < 2:
                raise RuntimeError("Chrome has closed the connection.")
            size = head[1] & 127
            if size == 126:
                size = struct.unpack(">H", self.stream.read(2))[0]
            elif size == 127:
                size = struct.unpack(">Q", self.stream.read(8))[0]
            whole += self.stream.read(size)
            if head[0] & 0x80:
                return whole

    def open(self, address):
        self._send("Page.navigate", url=address)
        for _ in range(100):
            if self.run(f"location.href === {json.dumps(address)} && document.readyState === 'complete'"):
                return
            time.sleep(0.05)
        raise RuntimeError("The page did not load.")

    def run(self, script):
        """Run a line of JavaScript in the page and return its value."""
        result = self._send("Runtime.evaluate", expression=script, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"].get("text", "error in the page"))
        return result.get("result", {}).get("value")

    def picture(self, file):
        """Save a screenshot."""
        Path(file).write_bytes(base64.b64decode(self._send("Page.captureScreenshot", format="png")["data"]))

    def close(self):
        """Stop only the Chrome that we started, and delete its empty profile."""
        try:
            if self.line:
                self._send("Browser.close")
                self.process.wait(timeout=10)
        except Exception:
            pass
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=10)
        if self.line:
            self.line.close()
        for _ in range(20):  # Windows needs a moment until all files are free
            shutil.rmtree(self.profile, ignore_errors=True)
            if not Path(self.profile).exists():
                break
            time.sleep(0.1)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
