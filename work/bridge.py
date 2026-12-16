"""Length-prefixed Chrome native messaging. Only accepts a YouTube video ID."""
import json
import os
import re
import struct
import subprocess
import sys
import time
from pathlib import Path

import requests

from register_bridge import extension_origin

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:18743"
session = requests.Session()
session.trust_env = False


def send(payload):
    data = json.dumps(payload, ensure_ascii=False).encode("utf8")
    if len(data) > 1000000:
        raise ValueError("字幕块过大")
    sys.stdout.buffer.write(struct.pack("<I", len(data)) + data)
    sys.stdout.buffer.flush()


def receive(stream):
    size, = struct.unpack("<I", stream.read(4))
    if not 0 < size <= 256:
        raise ValueError("无效的消息长度")
    msg = json.loads(stream.read(size))
    if not isinstance(msg, dict) or not isinstance(msg.get("id"), str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", msg["id"]):
        raise ValueError("无效的视频 ID")
    return msg["id"]


def status():
    res = session.get(BASE + "/status", timeout=4)
    res.raise_for_status()
    data = res.json()
    if data.get("app") != "nihongo-local-v1":
        raise ValueError("本机 18743 端口已被其他应用占用")
    return data


def ensure_service():
    try:
        return status()
    except requests.ConnectionError:
        pass
    send(dict(type="progress", msg="正在启动本地放映室", progress=0))
    subprocess.Popen(
        [ROOT/"venv/Scripts/pythonw.exe", "-X", "utf8", ROOT/"studio.py", "--quiet"],
        cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        close_fds=True,
    )
    for _ in range(60):
        time.sleep(.25)
        try:
            return status()
        except requests.ConnectionError:
            continue
    raise RuntimeError("本地服务启动超时，请检查运行环境。")


def deliver(vid):
    ensure_service()
    res = session.post(BASE+"/start", headers={"Origin": BASE, "X-Studio": "1"},
                       data=vid.encode("ascii"), timeout=8)
    if res.status_code not in (200, 409):
        raise RuntimeError("本地服务无法创建任务，请确认视频可访问。")
    cached = res.json().get("ready", False)
    if not cached:
        while True:
            st = status()
            if any(item["id"] == vid for item in st["library"]):
                break
            if st["id"] != vid:
                raise RuntimeError("本机正在处理其他视频，请在该任务完成后重试。")
            if st["phase"] == "error":
                raise RuntimeError(st["msg"])
            if st["phase"] != "running":
                raise RuntimeError("未找到生成结果，请重新点击生成。")
            send(dict(type="progress", msg=st["msg"], progress=st["progress"]))
            time.sleep(1.5)
    res = session.get(BASE + "/subs/" + vid, timeout=15)
    res.raise_for_status()
    rows = res.json()
    if not rows:
        raise RuntimeError("没有识别到可显示的对白。")
    for i in range(0, len(rows), 150):
        send(dict(type="chunk", rows=rows[i:i+150]))
    send(dict(type="done", count=len(rows), cached=cached))


if __name__ == "__main__":
    import msvcrt
    msvcrt.setmode(sys.stdin.fileno(), os.O_BINARY)
    msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)
    if len(sys.argv) < 2 or sys.argv[1] != extension_origin():
        sys.exit(1)
    try:
        deliver(receive(sys.stdin.buffer))
    except (BrokenPipeError, EOFError):
        pass
    except (ValueError, RuntimeError) as e:
        send(dict(type="error", msg=str(e)[:200]))
    except Exception:
        send(dict(type="error", msg="本地连接中断，请再次点击插件或运行「连接Chrome插件」。"))
