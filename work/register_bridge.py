"""Register a single Chrome native host for the current Windows user."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import winreg

ROOT = Path(__file__).resolve().parent
HOST = "org.subtitle_studio.youtube"
MANIFEST = ROOT / "native-host.json"
REG = r"Software\Google\Chrome\NativeMessagingHosts" + "\\" + HOST


def extension_origin():
    manifest = ROOT.parent / "outputs" / "YouTube字幕插件" / "manifest.json"
    key = json.loads(manifest.read_text("utf-8"))["key"]
    digest = hashlib.sha256(base64.b64decode(key, validate=True)).hexdigest()[:32]
    app_id = digest.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
    return f"chrome-extension://{app_id}/"


def register(remove=False):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG) as key:
            old = Path(winreg.QueryValueEx(key, "")[0])
            if old != MANIFEST:
                raise RuntimeError(f"已有其他目录的连接：{old}。请先在原目录解除连接。")
    except FileNotFoundError:
        if remove:
            return
    if remove:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REG)
        MANIFEST.unlink(missing_ok=True)
        print("已移除本机连接。")
        return
    origin = extension_origin()
    spec = dict(name=HOST, description="Local YouTube Subtitle Studio", type="stdio",
                path=str(ROOT / "native.cmd"), allowed_origins=[origin])
    MANIFEST.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG) as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, str(MANIFEST))
    print("已连接本地放映室。扩展来源", origin)


if __name__ == "__main__":
    register("--remove" in sys.argv)
