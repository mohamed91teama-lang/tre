# Laser Guide — Android Build Instructions

## What Was Changed for Android
1. **Kivy UI (`main.py`)**: Replaced `tkinter` with Kivy + `camera4kivy` (with OpenCV desktop fallback) while preserving all laser detection, white-core halo verification, screw guide HUD, password-protected settings (`teama123`), and JSON settings persistence.
2. **Keep Screen On (منع إطفاء الشاشة)**:
   - Enabled `android.wakelock = True` and `WAKE_LOCK` permission in `buildozer.spec`.
   - Added `WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON` via `pyjnius` in `on_start()` and `on_resume()` so the phone screen never dims or turns off while the app is open.
3. **Centered Laser Icon (`icon.png`)**:
   - Generated a 512x512 centered cyan crosshair + red/white laser dot icon and configured `icon.filename` and `presplash.filename` in `buildozer.spec`.
4. **Android Serial System (`serial_system.py`)**:
   - Uses Android's `Settings.Secure.ANDROID_ID` for HWID generation and `ANDROID_PRIVATE` for storing `license.json`.

## How to Build the APK (Ubuntu / WSL2 / Google Colab)
```bash
pip install buildozer cython
sudo apt-get update
sudo apt-get install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev

# Inside the extracted LaserGuide_Android folder:
buildozer android debug
```
The compiled `.apk` will be generated inside `bin/`.
