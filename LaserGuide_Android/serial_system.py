"""
نظام السيريالات — بدون نت (يدعم أندرويد وويندوز ولينكس)
"""
import hashlib
import hmac
import json
import os
import platform
import subprocess
import uuid


# ⚠⚠⚠ غيّر السطر ده لقيمة عشوائية طويلة (خليه سر) ⚠⚠⚠
SECRET_KEY = b"xK9mP2vL7nQ4wR8tY3uJ6aB1cD5eF0gH_laser_2025_secret"


def _is_android():
    return "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ


def _get_android_id():
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        SettingsSecure = autoclass("android.provider.Settings$Secure")
        activity = PythonActivity.mActivity
        if activity is not None:
            ctx = activity.getApplicationContext()
            aid = SettingsSecure.getString(
                ctx.getContentResolver(), SettingsSecure.ANDROID_ID
            )
            if aid:
                return str(aid)
    except Exception:
        pass
    return None


def get_hwid():
    parts = []
    if _is_android():
        aid = _get_android_id()
        if aid:
            parts.append(f"android_id:{aid}")
        priv = os.environ.get("ANDROID_PRIVATE", "")
        if priv and not aid:
            parts.append(f"priv:{priv}")
    elif platform.system() == "Windows":
        try:
            import winreg
            k = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography",
            )
            v, _ = winreg.QueryValueEx(k, "MachineGuid")
            winreg.CloseKey(k)
            if v:
                parts.append(f"guid:{v}")
        except Exception:
            pass
        for cmd, label in [
            (["wmic", "baseboard", "get", "serialnumber"], "board"),
            (["wmic", "cpu", "get", "processorid"], "cpu"),
            (["wmic", "diskdrive", "get", "serialnumber"], "disk"),
        ]:
            try:
                out = subprocess.check_output(
                    cmd,
                    creationflags=0x08000000,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=5,
                )
                lines = [l.strip() for l in out.splitlines() if l.strip()]
                if len(lines) > 1:
                    parts.append(f"{label}:{lines[1]}")
            except Exception:
                pass

    if not parts:
        parts.append(f"mac:{uuid.getnode():012x}")

    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def generate_serial(hwid):
    digest = hmac.new(SECRET_KEY, hwid.encode(), hashlib.sha256).hexdigest().upper()
    s = digest[:20]
    return "-".join([s[i : i + 4] for i in range(0, 20, 4)])


def verify_serial(serial):
    clean = (serial or "").replace("-", "").replace(" ", "").upper()
    if len(clean) != 20:
        return False
    expected = generate_serial(get_hwid()).replace("-", "")
    return hmac.compare_digest(clean, expected)


def _license_path():
    if _is_android():
        base = os.environ.get("ANDROID_PRIVATE") or os.path.expanduser("~")
        folder = os.path.join(base, "LaserGuide")
    else:
        folder = os.path.join(
            os.environ.get("APPDATA") or os.path.expanduser("~"), "LaserGuide"
        )
    return folder, os.path.join(folder, "license.json")


def save_serial(serial):
    folder, path = _license_path()
    os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"serial": serial, "hwid": get_hwid()}, f)


def check_startup():
    _, path = _license_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if verify_serial(data.get("serial", "")):
            return "ok", data.get("serial")
    except Exception:
        pass
    return "need_serial", None
