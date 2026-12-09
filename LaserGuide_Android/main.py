"""
Laser Centering — Screw Guide (Android / Kivy Edition)
Converted from Tkinter desktop app with:
  - Keep Screen On (FLAG_KEEP_SCREEN_ON + android.wakelock)
  - Android Camera4Kivy support (+ OpenCV desktop fallback)
  - Full Red + White-Core Halo laser detection & Screw Guide HUD
  - Password-protected Settings (teama123) & JSON persistence
  - Offline HWID/Serial Activation
"""
import hashlib
import json
import os
import threading

import cv2
import numpy as np

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex, platform

from serial_system import check_startup, get_hwid, save_serial, verify_serial

# Optional Arabic shaping for Kivy labels
try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def _ar(text):
        if any("\u0600" <= ch <= "\u06FF" for ch in text):
            return get_display(arabic_reshaper.reshape(text))
        return text
except Exception:
    def _ar(text):
        return text

# Optional camera4kivy for Android Camera2
try:
    from camera4kivy import Preview
    HAS_C4K = True
except Exception:
    Preview = None
    HAS_C4K = False


W, H = 960, 720
RED_LO_1, RED_HI_1 = 0, 12
RED_LO_2, RED_HI_2 = 168, 180

# ---------- Theme ----------
BG       = "#121212"
PANEL    = "#1c1c1c"
PANEL_2  = "#262626"
BORDER   = "#2e2e2e"
ACCENT   = "#00d9ff"
TEXT     = "#e8e8e8"
TEXT_DIM = "#8a8a8a"
GREEN    = "#00cc66"
RED_ERR  = "#ff6060"

SETTINGS_PASSWORD_HASH = hashlib.sha256(b"teama123").hexdigest()

FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "font.ttf")
FONT_NAME = FONT_PATH if os.path.isfile(FONT_PATH) else "Roboto"

Window.clearcolor = get_color_from_hex(BG)

# ---------- Translations ----------
TEXTS = {
    "ar": {
        "title": "الليزر — دليل السنترة",
        "header": "دليل الليزر",
        "settings_btn": "الإعدادات",
        "settings_close": "إغلاق",
        "language": "اللغة",
        "camera": "الكاميرا",
        "mask_preview": "معاينة الليزر",
        "laser_power": "قوة الليزر",
        "filter_section": "إزالة التشوهات",
        "centering": "السنترة",
        "saturation": "التشبع",
        "min_area": "أقل مساحة",
        "roundness": "الاستدارة",
        "filter_check": "تفعيل فلتر الاستدارة",
        "roi_radius": "نصف قطر ROI",
        "deadband": "التسامح",
        "center_x": "المركز X",
        "center_y": "المركز Y",
        "reset_center": "إعادة ضبط المركز",
        "live_data": "البيانات المباشرة",
        "credit": "تصميم المهندس محمد طعيمه",
        "phone": "01093087546",
        "no_laser": "لا يوجد ليزر داخل ROI",
        "waiting_cam": "في انتظار الكاميرا...",
        "no_cam": "No Camera",
        "cam_disconnected": "Camera Disconnected",
        "blobs": "النقاط",
        "enable_white_chk": "تفعيل الأبيض (دقة عالية في الكشف)",
        "white_v": "سطوع الأبيض",
        "white_s": "تشبع الأبيض (أقصى)",
        "halo_r_min": "بداية الهالة",
        "halo_r_max": "نهاية الهالة",
        "halo_coverage": "نسبة الهالة المطلوبة %",
        "pwd_title": "الإعدادات مقفولة",
        "pwd_prompt": "أدخل الباسورد لفتح الإعدادات:",
        "pwd_wrong": "باسورد غلط",
        "pwd_open": "فتح",
        "pwd_cancel": "إلغاء",
        "save_settings": "حفظ الإعدادات",
        "settings_saved": "تم الحفظ",
        "settings_save_fail": "فشل الحفظ",
        "mode_section": "وضع الكشف",
        "white_sub_section": "ضبط الأبيض",
    },
    "en": {
        "title": "Laser Centering — Screw Guide",
        "header": "LASER GUIDE",
        "settings_btn": "Settings",
        "settings_close": "Close",
        "language": "Language",
        "camera": "Camera",
        "mask_preview": "Laser Preview",
        "laser_power": "Laser Power",
        "filter_section": "De-noising",
        "centering": "Centering",
        "saturation": "Saturation",
        "min_area": "Min Area",
        "roundness": "Roundness",
        "filter_check": "Enable roundness filter",
        "roi_radius": "ROI Radius",
        "deadband": "Deadband",
        "center_x": "Center X",
        "center_y": "Center Y",
        "reset_center": "Reset Center",
        "live_data": "LIVE DATA",
        "credit": "Designed by Eng. Mohamed Teama",
        "phone": "01093087546",
        "no_laser": "No laser in ROI",
        "waiting_cam": "Waiting for camera...",
        "no_cam": "No Camera",
        "cam_disconnected": "Camera Disconnected",
        "blobs": "Blobs",
        "enable_white_chk": "Enable white (high detection accuracy)",
        "white_v": "White brightness (V)",
        "white_s": "White saturation max (S)",
        "halo_r_min": "Halo inner radius",
        "halo_r_max": "Halo outer radius",
        "halo_coverage": "Halo coverage needed %",
        "pwd_title": "Settings Locked",
        "pwd_prompt": "Enter password to open settings:",
        "pwd_wrong": "Wrong password",
        "pwd_open": "Open",
        "pwd_cancel": "Cancel",
        "save_settings": "Save Settings",
        "settings_saved": "Saved",
        "settings_save_fail": "Save failed",
        "mode_section": "Detection Mode",
        "white_sub_section": "White Tuning",
    },
}


# ==================== KEEP SCREEN ON (ANDROID) ====================
def set_keep_screen_on(enable=True):
    """Prevent the phone screen from turning off while the app is active."""
    if platform != "android":
        return
    try:
        from android.runnable import run_on_ui_thread
        from jnius import autoclass

        @run_on_ui_thread
        def _apply():
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            LayoutParams = autoclass("android.view.WindowManager$LayoutParams")
            activity = PythonActivity.mActivity
            if activity is not None:
                window = activity.getWindow()
                if enable:
                    window.addFlags(LayoutParams.FLAG_KEEP_SCREEN_ON)
                else:
                    window.clearFlags(LayoutParams.FLAG_KEEP_SCREEN_ON)

        _apply()
    except Exception as e:
        print(f"[KeepScreenOn] error: {e}")


def request_android_camera_permission(callback=None):
    if platform != "android":
        if callback:
            callback(True)
        return
    try:
        from android.permissions import Permission, check_permission, request_permissions

        if check_permission(Permission.CAMERA):
            if callback:
                callback(True)
            return

        def _on_perm(permissions, grants):
            granted = bool(grants and all(grants))
            if callback:
                Clock.schedule_once(lambda _dt: callback(granted), 0)

        request_permissions([Permission.CAMERA], _on_perm)
    except Exception as e:
        print(f"[Permission] error: {e}")
        if callback:
            callback(True)


# ==================== UI HELPERS ====================
def set_bg(widget, hex_color):
    with widget.canvas.before:
        Color(*get_color_from_hex(hex_color))
        rect = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(
        pos=lambda w, v: setattr(rect, "pos", v),
        size=lambda w, v: setattr(rect, "size", v),
    )


def make_label(text="", color=TEXT, size_sp=14, bold=False, halign="left", **kwargs):
    lbl = Label(
        text=_ar(text),
        color=get_color_from_hex(color),
        font_size=f"{size_sp}sp",
        font_name=FONT_NAME,
        bold=bold,
        halign=halign,
        valign="middle",
        **kwargs,
    )
    lbl.bind(size=lambda w, v: setattr(w, "text_size", (v[0], None)))
    return lbl


def make_button(text="", bg=PANEL_2, fg=TEXT, size_sp=14, bold=True, **kwargs):
    btn = Button(
        text=_ar(text),
        background_normal="",
        background_color=get_color_from_hex(bg),
        color=get_color_from_hex(fg),
        font_size=f"{size_sp}sp",
        font_name=FONT_NAME,
        bold=bold,
        **kwargs,
    )
    return btn


# ==================== CAMERA4KIVY BRIDGE ====================
if HAS_C4K:
    class LaserCameraPreview(Preview):
        def __init__(self, frame_callback, **kwargs):
            super().__init__(**kwargs)
            self._frame_callback = frame_callback

        def analyze_pixels_callback(self, pixels, image_size, image_pos, scale, mirror):
            try:
                w, h = image_size
                arr = np.frombuffer(pixels, np.uint8).reshape(h, w, 4)
                bgr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
                if mirror:
                    bgr = cv2.flip(bgr, 1)
                self._frame_callback(bgr)
            except Exception as e:
                print(f"[C4K analyze] {e}")


# ==================== MAIN LASER GUIDE VIEW ====================
class LaserGuideView(BoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(orientation="vertical", padding=dp(8), spacing=dp(6), **kwargs)
        self.app = app
        set_bg(self, BG)

        self.lang = "en"
        self._settings_unlocked = False
        self.settings_visible = False

        # Detection state
        self.center_x = W // 2
        self.center_y = H // 2
        self.s_min = 170
        self.min_area = 20
        self.aspect_min = 0.45
        self.filter_shape = True
        self.roi_radius = 330
        self.center_tol = 5

        self.use_white_core = True
        self.white_min = 200
        self.white_s_max = 60
        self.halo_r_min = 6
        self.halo_r_max = 40
        self.halo_coverage = 70

        self.v_min = 80
        self.kernel = np.ones((5, 5), np.uint8)
        self._saved_camera_idx = 0

        # Camera state
        self.cap = None
        self.c4k_preview = None
        self._latest_frame = None
        self._frame_lock = threading.Lock()
        self._running = True

        self._load_settings()
        self._build_ui()
        self._retranslate()

        request_android_camera_permission(self._on_camera_permission)
        self._loop_ev = Clock.schedule_interval(self._loop, 1.0 / 30.0)

    def _settings_file_path(self):
        base = self.app.user_data_dir if self.app else os.path.expanduser("~")
        os.makedirs(base, exist_ok=True)
        return os.path.join(base, "laser_settings.json")

    def _t(self, key):
        return TEXTS[self.lang][key]

    # ==================== SETTINGS SAVE / LOAD ====================
    def _save_settings(self):
        data = {
            "s_min": int(self.s_min),
            "min_area": int(self.min_area),
            "aspect_min": float(self.aspect_min),
            "filter_shape": bool(self.filter_shape),
            "roi_radius": int(self.roi_radius),
            "center_tol": int(self.center_tol),
            "center_x": int(self.center_x),
            "center_y": int(self.center_y),
            "use_white_core": bool(self.use_white_core),
            "white_min": int(self.white_min),
            "white_s_max": int(self.white_s_max),
            "halo_r_min": int(self.halo_r_min),
            "halo_r_max": int(self.halo_r_max),
            "halo_coverage": int(self.halo_coverage),
            "lang": self.lang,
            "camera_idx": int(self._saved_camera_idx),
        }
        try:
            with open(self._settings_file_path(), "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"[Settings] save failed: {e}")
            return False

    def _load_settings(self):
        path = self._settings_file_path()
        if not os.path.isfile(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[Settings] load failed: {e}")
            return

        self.s_min = int(data.get("s_min", self.s_min))
        self.min_area = int(data.get("min_area", self.min_area))
        self.aspect_min = float(data.get("aspect_min", self.aspect_min))
        self.filter_shape = bool(data.get("filter_shape", self.filter_shape))
        self.roi_radius = int(data.get("roi_radius", self.roi_radius))
        self.center_tol = int(data.get("center_tol", self.center_tol))
        self.center_x = int(data.get("center_x", self.center_x))
        self.center_y = int(data.get("center_y", self.center_y))
        self.use_white_core = bool(data.get("use_white_core", self.use_white_core))
        self.white_min = int(data.get("white_min", self.white_min))
        self.white_s_max = int(data.get("white_s_max", self.white_s_max))
        self.halo_r_min = int(data.get("halo_r_min", self.halo_r_min))
        self.halo_r_max = int(data.get("halo_r_max", self.halo_r_max))
        self.halo_coverage = int(data.get("halo_coverage", self.halo_coverage))
        lg = data.get("lang", "en")
        if lg in ("ar", "en"):
            self.lang = lg
        self._saved_camera_idx = int(data.get("camera_idx", 0))

    # ==================== UI BUILD ====================
    def _build_ui(self):
        # Top Header Bar
        header = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        self.lbl_header = make_label("", color=ACCENT, size_sp=18, bold=True)
        header.add_widget(self.lbl_header)

        self.gear_btn = make_button(
            "", bg=PANEL_2, fg=TEXT_DIM, size_sp=14, size_hint_x=None, width=dp(120)
        )
        self.gear_btn.bind(on_release=lambda _x: self._toggle_settings())
        header.add_widget(self.gear_btn)
        self.add_widget(header)

        # Hidden Camera4Kivy Preview (captures frames in background for OpenCV)
        if HAS_C4K and platform == "android":
            self.c4k_preview = LaserCameraPreview(
                self._on_c4k_frame,
                size_hint=(None, None),
                size=(1, 1),
                opacity=0,
            )
            self.add_widget(self.c4k_preview)

        # Main Display Area (Camera Feed)
        self.cam_container = BoxLayout(size_hint_y=0.62)
        set_bg(self.cam_container, "#000000")
        self.video_img = Image(allow_stretch=True, keep_ratio=True)
        self.cam_container.add_widget(self.video_img)
        self.add_widget(self.cam_container)

        # Collapsible Settings Panel (inserted dynamically when open)
        self.settings_scroll = ScrollView(size_hint_y=0.48, do_scroll_x=False)
        set_bg(self.settings_scroll, PANEL)
        self.settings_box = BoxLayout(
            orientation="vertical", size_hint_y=None, padding=dp(10), spacing=dp(8)
        )
        self.settings_box.bind(minimum_height=self.settings_box.setter("height"))
        self._build_settings(self.settings_box)
        self.settings_scroll.add_widget(self.settings_box)

        # Live Data Card
        self.info_card = BoxLayout(
            orientation="vertical", size_hint_y=None, height=dp(130), padding=dp(8), spacing=dp(4)
        )
        set_bg(self.info_card, PANEL)
        self.lbl_live = make_label("", color=ACCENT, size_sp=13, bold=True, size_hint_y=None, height=dp(22))
        self.info_lbl = make_label("—", color=TEXT, size_sp=12, halign="left")
        self.info_card.add_widget(self.lbl_live)
        self.info_card.add_widget(self.info_lbl)
        self.add_widget(self.info_card)

        # Credit Footer
        footer = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(8))
        self.lbl_credit = make_label("", color=ACCENT, size_sp=12, bold=True)
        self.lbl_phone = make_label("", color=TEXT_DIM, size_sp=12, halign="right")
        footer.add_widget(self.lbl_credit)
        footer.add_widget(self.lbl_phone)
        self.add_widget(footer)

    def _build_settings(self, parent):
        self._text_widgets = []

        def add_section(key):
            lbl = make_label("", color=ACCENT, size_sp=14, bold=True, size_hint_y=None, height=dp(28))
            parent.add_widget(lbl)
            self._text_widgets.append((lbl, key))
            return lbl

        def add_slider(key, lo, hi, val, is_float=False, on_change=None):
            row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
            lbl = make_label("", color=TEXT_DIM, size_sp=12, size_hint_x=0.42)
            self._text_widgets.append((lbl, key))
            val_lbl = make_label(
                f"{val:.2f}" if is_float else f"{int(val)}",
                color=ACCENT, size_sp=12, size_hint_x=0.14, halign="right",
            )
            sld = Slider(
                min=lo, max=hi, value=val,
                step=0.05 if is_float else 1,
                size_hint_x=0.44,
            )

            def _upd(_inst, v):
                val_lbl.text = f"{v:.2f}" if is_float else f"{int(v)}"
                if on_change:
                    on_change(v)

            sld.bind(value=_upd)
            row.add_widget(lbl)
            row.add_widget(sld)
            row.add_widget(val_lbl)
            parent.add_widget(row)
            return sld

        # Save Button
        add_section("mode_section")
        self.save_btn = make_button("", bg=PANEL_2, fg=ACCENT, size_sp=14, size_hint_y=None, height=dp(42))
        self.save_btn.bind(on_release=lambda _x: self._save_settings_click())
        parent.add_widget(self.save_btn)

        # White Core Toggle
        white_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        self.chk_white = CheckBox(active=self.use_white_core, size_hint_x=None, width=dp(36))
        self.chk_white.bind(active=lambda _w, v: setattr(self, "use_white_core", bool(v)))
        lbl_white = make_label("", color=ACCENT, size_sp=13, bold=True)
        self._text_widgets.append((lbl_white, "enable_white_chk"))
        white_row.add_widget(self.chk_white)
        white_row.add_widget(lbl_white)
        parent.add_widget(white_row)

        # Language Selector
        add_section("language")
        lang_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        btn_ar = make_button("العربية", bg=PANEL_2, fg=TEXT, size_sp=13)
        btn_en = make_button("English", bg=PANEL_2, fg=TEXT, size_sp=13)
        btn_ar.bind(on_release=lambda _x: self._set_lang("ar"))
        btn_en.bind(on_release=lambda _x: self._set_lang("en"))
        lang_row.add_widget(btn_ar)
        lang_row.add_widget(btn_en)
        parent.add_widget(lang_row)

        # Camera Selector
        add_section("camera")
        self.cam_spinner = Spinner(
            text=f"Camera {self._saved_camera_idx}",
            values=("Camera 0", "Camera 1"),
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=get_color_from_hex(PANEL_2),
            color=get_color_from_hex(TEXT),
            font_name=FONT_NAME,
            font_size="13sp",
        )
        self.cam_spinner.bind(text=self._on_camera_spinner)
        parent.add_widget(self.cam_spinner)

        # Mask Preview
        add_section("mask_preview")
        self.mask_img = Image(size_hint_y=None, height=dp(120), allow_stretch=True, keep_ratio=True)
        parent.add_widget(self.mask_img)

        # Laser Power
        add_section("laser_power")
        add_slider("saturation", 0, 255, self.s_min, on_change=lambda v: setattr(self, "s_min", int(v)))

        # White Tuning
        add_section("white_sub_section")
        add_slider("white_v", 100, 255, self.white_min, on_change=lambda v: setattr(self, "white_min", int(v)))
        add_slider("white_s", 0, 180, self.white_s_max, on_change=lambda v: setattr(self, "white_s_max", int(v)))
        add_slider("halo_r_min", 2, 40, self.halo_r_min, on_change=lambda v: setattr(self, "halo_r_min", int(v)))
        add_slider("halo_r_max", 10, 80, self.halo_r_max, on_change=lambda v: setattr(self, "halo_r_max", int(v)))
        add_slider("halo_coverage", 40, 100, self.halo_coverage, on_change=lambda v: setattr(self, "halo_coverage", int(v)))

        # De-noising
        add_section("filter_section")
        add_slider("min_area", 1, 200, self.min_area, on_change=lambda v: setattr(self, "min_area", int(v)))
        add_slider("roundness", 0.0, 1.0, self.aspect_min, is_float=True, on_change=lambda v: setattr(self, "aspect_min", float(v)))

        filt_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        self.chk_filter = CheckBox(active=self.filter_shape, size_hint_x=None, width=dp(36))
        self.chk_filter.bind(active=lambda _w, v: setattr(self, "filter_shape", bool(v)))
        lbl_filt = make_label("", color=TEXT, size_sp=13)
        self._text_widgets.append((lbl_filt, "filter_check"))
        filt_row.add_widget(self.chk_filter)
        filt_row.add_widget(lbl_filt)
        parent.add_widget(filt_row)

        # Centering
        add_section("centering")
        self.sld_cx = add_slider("center_x", 0, W, self.center_x, on_change=lambda v: setattr(self, "center_x", int(v)))
        self.sld_cy = add_slider("center_y", 0, H, self.center_y, on_change=lambda v: setattr(self, "center_y", int(v)))
        add_slider("roi_radius", 30, 400, self.roi_radius, on_change=lambda v: setattr(self, "roi_radius", int(v)))
        add_slider("deadband", 0, 100, self.center_tol, on_change=lambda v: setattr(self, "center_tol", int(v)))

        self.btn_reset = make_button("", bg=PANEL_2, fg=ACCENT, size_sp=13, size_hint_y=None, height=dp(40))
        self.btn_reset.bind(on_release=lambda _x: self._reset_center())
        parent.add_widget(self.btn_reset)
        self._text_widgets.append((self.btn_reset, "reset_center"))

    def _set_lang(self, lang):
        self.lang = lang
        self._retranslate()

    def _retranslate(self):
        Window.set_title(self._t("title"))
        self.lbl_header.text = _ar(self._t("header"))
        self.lbl_live.text = _ar(self._t("live_data"))
        self.lbl_credit.text = _ar(self._t("credit"))
        self.lbl_phone.text = _ar(self._t("phone"))
        self.save_btn.text = _ar(self._t("save_settings"))

        for widget, key in self._text_widgets:
            widget.text = _ar(self._t(key))

        if self.settings_visible:
            self.gear_btn.text = _ar(self._t("settings_close"))
            self.gear_btn.color = get_color_from_hex(ACCENT)
        else:
            self.gear_btn.text = _ar(self._t("settings_btn"))
            self.gear_btn.color = get_color_from_hex(TEXT_DIM)

    def _reset_center(self):
        self.center_x = W // 2
        self.center_y = H // 2
        self.sld_cx.value = self.center_x
        self.sld_cy.value = self.center_y

    def _save_settings_click(self):
        ok = self._save_settings()
        if ok:
            self.save_btn.text = _ar(self._t("settings_saved"))
            self.save_btn.color = get_color_from_hex(GREEN)
        else:
            self.save_btn.text = _ar(self._t("settings_save_fail"))
            self.save_btn.color = get_color_from_hex(RED_ERR)
        Clock.schedule_once(lambda _dt: self._restore_save_btn(), 1.5)

    def _restore_save_btn(self):
        self.save_btn.text = _ar(self._t("save_settings"))
        self.save_btn.color = get_color_from_hex(ACCENT)

    # ==================== PASSWORD GATE ====================
    def _toggle_settings(self):
        if self.settings_visible:
            self.remove_widget(self.settings_scroll)
            self.cam_container.size_hint_y = 0.62
            self.settings_visible = False
            self._retranslate()
            return

        if not self._settings_unlocked:
            self._ask_password()
            return

        self._open_settings_panel()

    def _open_settings_panel(self):
        self.cam_container.size_hint_y = 0.34
        # Insert settings_scroll right after cam_container
        idx = self.children.index(self.cam_container)
        self.add_widget(self.settings_scroll, index=idx)
        self.settings_visible = True
        self.settings_scroll.scroll_y = 1.0
        self._retranslate()

    def _ask_password(self):
        modal = ModalView(size_hint=(0.88, None), height=dp(230), auto_dismiss=False)
        box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        set_bg(box, BG)

        box.add_widget(make_label(self._t("pwd_title"), color=ACCENT, size_sp=16, bold=True, halign="center"))
        box.add_widget(make_label(self._t("pwd_prompt"), color=TEXT_DIM, size_sp=13, halign="center"))

        pwd_input = TextInput(
            password=True,
            multiline=False,
            halign="center",
            font_size="16sp",
            background_normal="",
            background_color=get_color_from_hex(PANEL_2),
            foreground_color=get_color_from_hex(TEXT),
            cursor_color=get_color_from_hex(ACCENT),
            size_hint_y=None,
            height=dp(42),
        )
        box.add_widget(pwd_input)

        status = make_label("", color=RED_ERR, size_sp=12, halign="center", size_hint_y=None, height=dp(20))
        box.add_widget(status)

        btns = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(10))
        btn_ok = make_button(self._t("pwd_open"), bg=ACCENT, fg="#000000", size_sp=14)
        btn_cancel = make_button(self._t("pwd_cancel"), bg=PANEL_2, fg=TEXT_DIM, size_sp=14)

        def _try_unlock(*_args):
            if hashlib.sha256(pwd_input.text.encode()).hexdigest() == SETTINGS_PASSWORD_HASH:
                self._settings_unlocked = True
                modal.dismiss()
                self._open_settings_panel()
            else:
                status.text = _ar(self._t("pwd_wrong"))
                pwd_input.text = ""

        btn_ok.bind(on_release=_try_unlock)
        pwd_input.bind(on_text_validate=_try_unlock)
        btn_cancel.bind(on_release=lambda _x: modal.dismiss())

        btns.add_widget(btn_ok)
        btns.add_widget(btn_cancel)
        box.add_widget(btns)

        modal.add_widget(box)
        modal.open()

    # ==================== CAMERA ====================
    def _on_camera_permission(self, granted):
        if not granted:
            self.info_lbl.text = _ar("Camera permission denied")
            return
        self._start_camera(self._saved_camera_idx)

    def _on_camera_spinner(self, _spinner, text):
        try:
            idx = int(text.split()[-1])
        except Exception:
            idx = 0
        self._saved_camera_idx = idx
        self._start_camera(idx)

    def _start_camera(self, idx):
        if self.c4k_preview is not None and platform == "android":
            try:
                self.c4k_preview.disconnect_camera()
            except Exception:
                pass
            try:
                cam_id = "back" if idx == 0 else "front"
                self.c4k_preview.connect_camera(
                    camera_id=cam_id,
                    enable_analyze_pixels=True,
                    default_zoom=0.0,
                )
                return
            except Exception as e:
                print(f"[C4K connect] {e}")

        # Desktop / OpenCV fallback
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, W)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
            self.cap = cap

    def _on_c4k_frame(self, bgr):
        with self._frame_lock:
            self._latest_frame = bgr

    # ==================== DETECTION ====================
    def _mask_hsv(self, hsv):
        lo1 = np.array([RED_LO_1, self.s_min, self.v_min])
        hi1 = np.array([RED_HI_1, 255, 255])
        lo2 = np.array([RED_LO_2, self.s_min, self.v_min])
        hi2 = np.array([RED_HI_2, 255, 255])
        m = cv2.bitwise_or(cv2.inRange(hsv, lo1, hi1), cv2.inRange(hsv, lo2, hi2))
        m = cv2.GaussianBlur(m, (5, 5), 0)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, self.kernel)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, self.kernel)
        return m

    def _mask_white(self, hsv):
        lo = np.array([0, 0, self.white_min])
        hi = np.array([180, self.white_s_max, 255])
        m = cv2.inRange(hsv, lo, hi)
        m = cv2.GaussianBlur(m, (3, 3), 0)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, self.kernel, iterations=1)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, self.kernel, iterations=2)
        return m

    def _verify_laser_halo(self, red_mask, cx, cy, _white_area):
        Hh, Ww = red_mask.shape
        r_in = self.halo_r_min
        r_out = self.halo_r_max
        need = self.halo_coverage

        if r_out <= r_in:
            return False, 0.0, r_in, r_out

        n_dirs = 120
        hits = 0
        for i in range(n_dirs):
            theta = (2.0 * np.pi * i) / n_dirs
            dx, dy = np.cos(theta), np.sin(theta)
            found = False
            for r in range(r_in, r_out + 1):
                x = int(round(cx + dx * r))
                y = int(round(cy + dy * r))
                if 0 <= x < Ww and 0 <= y < Hh:
                    if red_mask[y, x] > 0:
                        found = True
                        break
            if found:
                hits += 1

        coverage = 100.0 * hits / n_dirs
        return (coverage >= need), coverage, r_in, r_out

    def _find_white_core(self, white_mask, red_contour, red_mask):
        red_bin = np.zeros(red_mask.shape, dtype=np.uint8)
        cv2.drawContours(red_bin, [red_contour], -1, 255, -1)
        white_in_red = cv2.bitwise_and(white_mask, red_bin)

        wcnts, _ = cv2.findContours(white_in_red, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not wcnts:
            return None

        for wc in sorted(wcnts, key=cv2.contourArea, reverse=True):
            warea = cv2.contourArea(wc)
            if warea < 5:
                continue
            perim = cv2.arcLength(wc, True)
            if perim < 1:
                continue
            circularity = 4.0 * np.pi * warea / (perim * perim)
            if circularity < 0.35:
                continue
            Mw = cv2.moments(wc)
            if Mw["m00"] == 0:
                continue
            wx = Mw["m10"] / Mw["m00"]
            wy = Mw["m01"] / Mw["m00"]
            ok, coverage, _, _ = self._verify_laser_halo(red_mask, wx, wy, warea)
            if ok:
                return (wx, wy, coverage)
        return None

    def _find_beam(self, mask_red, hsv=None):
        cnts, _ = cv2.findContours(mask_red, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return None, (0, 0, 0)

        n_total = len(cnts)
        n_area = 0
        n_shape = 0
        best, best_area = None, 0

        for c in cnts:
            a = cv2.contourArea(c)
            if a < self.min_area:
                continue
            n_area += 1
            if self.filter_shape:
                _, _, w, h = cv2.boundingRect(c)
                if w == 0 or h == 0:
                    continue
                if (min(w, h) / float(max(w, h))) < self.aspect_min:
                    n_shape += 1
                    continue
            if a > best_area:
                best_area, best = a, c

        if best is None:
            return None, (n_total, n_area, n_shape)

        M = cv2.moments(best)
        if M["m00"] == 0:
            return None, (n_total, n_area, n_shape)
        red_cx = M["m10"] / M["m00"]
        red_cy = M["m01"] / M["m00"]

        if hsv is not None and self.use_white_core:
            white = self._mask_white(hsv)
            core = self._find_white_core(white, best, mask_red)
            if core is not None:
                wx, wy, coverage = core
                return (wx, wy, best, best_area, True, coverage), (n_total, n_area, n_shape)

        return (red_cx, red_cy, best, best_area, False, 0.0), (n_total, n_area, n_shape)

    def _get_screw_actions(self, ex, ey, tol):
        if abs(ex) <= tol and abs(ey) <= tol:
            return None, None
        is_left, is_right = ex < -tol, ex > tol
        is_top, is_bottom = ey < -tol, ey > tol
        L, R = None, None
        if is_left and is_top:        L = "CCW"
        elif is_right and is_top:     R = "CCW"
        elif is_left and is_bottom:   L = "CW"
        elif is_right and is_bottom:  R = "CW"
        elif is_top:                  L, R = "CCW", "CCW"
        elif is_bottom:               L, R = "CW", "CW"
        elif is_left:                 L, R = "CW", "CCW"
        elif is_right:                L, R = "CCW", "CW"
        return L, R

    def _draw_screw_arrow(self, frame, center, action, color):
        if not action:
            return
        cx, cy = center
        r, thickness, head_len = 16, 2, 7
        head_angle = np.radians(30)

        if action == "CW":
            cv2.ellipse(frame, (cx, cy), (r, r), 0, 200, 340, color, thickness, cv2.LINE_AA)
            tip_deg = 340
            ar = np.radians(tip_deg)
            dx, dy = -np.sin(ar), np.cos(ar)
        else:
            cv2.ellipse(frame, (cx, cy), (r, r), 0, 200, 340, color, thickness, cv2.LINE_AA)
            tip_deg = 200
            ar = np.radians(tip_deg)
            dx, dy = np.sin(ar), -np.cos(ar)

        tip_x = cx + r * np.cos(np.radians(tip_deg))
        tip_y = cy + r * np.sin(np.radians(tip_deg))
        back_angle = np.arctan2(-dy, -dx)

        p1_x = tip_x + head_len * np.cos(back_angle + head_angle)
        p1_y = tip_y + head_len * np.sin(back_angle + head_angle)
        p2_x = tip_x + head_len * np.cos(back_angle - head_angle)
        p2_y = tip_y + head_len * np.sin(back_angle - head_angle)

        cv2.line(frame, (int(tip_x), int(tip_y)), (int(p1_x), int(p1_y)), color, thickness, cv2.LINE_AA)
        cv2.line(frame, (int(tip_x), int(tip_y)), (int(p2_x), int(p2_y)), color, thickness, cv2.LINE_AA)

    # ==================== MAIN LOOP ====================
    def _loop(self, _dt):
        if not self._running:
            return
        frame = None
        if self.c4k_preview is not None and platform == "android":
            with self._frame_lock:
                if self._latest_frame is not None:
                    frame = self._latest_frame.copy()
        elif self.cap is not None and self.cap.isOpened():
            ok, f = self.cap.read()
            if ok and f is not None:
                frame = f

        if frame is not None:
            frame = cv2.resize(frame, (W, H))
            self._process(frame)
        else:
            self._show_no_camera("no_cam")

    def _update_image_widget(self, img_widget, bgr_or_gray, is_gray=False):
        if is_gray:
            rgb = cv2.cvtColor(bgr_or_gray, cv2.COLOR_GRAY2RGB)
        else:
            rgb = cv2.cvtColor(bgr_or_gray, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        buf = cv2.flip(rgb, 0).tobytes()
        tex = Texture.create(size=(w, h), colorfmt="rgb")
        tex.blit_buffer(buf, colorfmt="rgb", bufferfmt="ubyte")
        img_widget.texture = tex

    def _show_no_camera(self, key):
        frame = np.zeros((H, W, 3), dtype=np.uint8)
        cv2.putText(
            frame, TEXTS["en"][key], (W // 2 - 130, H // 2),
            cv2.FONT_HERSHEY_SIMPLEX, 1.1, (60, 60, 220), 2, cv2.LINE_AA,
        )
        cv2.putText(
            frame, "Open Settings >> Camera", (W // 2 - 150, H // 2 + 40),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (160, 160, 160), 1, cv2.LINE_AA,
        )
        self._update_image_widget(self.video_img, frame)
        self.info_lbl.text = _ar(self._t("waiting_cam"))

    def _process(self, frame):
        cx, cy = self.center_x, self.center_y
        tol, roi_r = self.center_tol, self.roi_radius
        white_mode = self.use_white_core

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = self._mask_hsv(hsv)

        roi = np.zeros_like(mask)
        cv2.circle(roi, (cx, cy), roi_r, 255, -1)
        mask = cv2.bitwise_and(mask, roi)

        cv2.circle(frame, (cx, cy), roi_r, (180, 180, 60), 1, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), tol, (255, 255, 0), 2, cv2.LINE_AA)
        cv2.drawMarker(frame, (cx, cy), (255, 255, 0), cv2.MARKER_CROSS, 15, 1)

        det, stats = self._find_beam(mask, hsv)
        n_total, n_area, n_shape = stats

        if det:
            bx, by, contour, area, core_found, coverage = det
            bi = (int(round(bx)), int(round(by)))
            ex, ey = bx - cx, by - cy
            dist = (ex * ex + ey * ey) ** 0.5
            centered = dist <= tol

            L, R = self._get_screw_actions(ex, ey, tol)
            color = (0, 220, 0) if centered else (0, 60, 255)

            cv2.drawContours(frame, [contour], -1, color, 1)
            (ccx, ccy), cr = cv2.minEnclosingCircle(contour)
            cv2.circle(frame, (int(ccx), int(ccy)), int(cr) + 4, color, 2, cv2.LINE_AA)
            cv2.circle(frame, bi, 3, color, -1)

            if white_mode and core_found:
                cv2.circle(frame, bi, 5, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.circle(frame, bi, 2, (255, 255, 255), -1, cv2.LINE_AA)
                cv2.circle(frame, bi, self.halo_r_max, (0, 220, 0), 1, cv2.LINE_AA)
                cv2.putText(
                    frame, f"Halo {coverage:.0f}%", (bi[0] + 10, bi[1] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 0), 1, cv2.LINE_AA,
                )

            if not centered:
                cv2.arrowedLine(frame, bi, (cx, cy), (0, 200, 255), 2, tipLength=0.20, line_type=cv2.LINE_AA)

            # HUD
            hud_w, hud_h = 480, 100
            hud_x = (W - hud_w) // 2
            hud_y = H - hud_h - 10

            overlay = frame.copy()
            cv2.rectangle(overlay, (hud_x, hud_y), (hud_x + hud_w, hud_y + hud_h), (20, 20, 20), -1)
            cv2.addWeighted(overlay, 0.88, frame, 0.12, 0, frame)
            cv2.rectangle(frame, (hud_x, hud_y), (hud_x + hud_w, hud_y + hud_h), (120, 120, 120), 1)

            if centered:
                cv2.putText(frame, "CENTERED", (hud_x + 130, hud_y + 65),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 220, 0), 3, cv2.LINE_AA)
                cv2.putText(frame, "OK", (hud_x + 380, hud_y + 65),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 220, 0), 2, cv2.LINE_AA)
            else:
                cv2.line(frame, (hud_x + hud_w // 2, hud_y + 10),
                         (hud_x + hud_w // 2, hud_y + hud_h - 10), (80, 80, 80), 1)

                cv2.putText(frame, "LEFT SCREW", (hud_x + 20, hud_y + 30),
                            cv2.FONT_HERSHEY_DUPLEX, 0.6, (180, 180, 180), 1, cv2.LINE_AA)
                l_color = (0, 255, 255) if L else (0, 220, 0)
                if L:
                    cv2.putText(frame, L, (hud_x + 20, hud_y + 70),
                                cv2.FONT_HERSHEY_DUPLEX, 0.85, l_color, 2, cv2.LINE_AA)
                    self._draw_screw_arrow(frame, (hud_x + 130, hud_y + 58), L, l_color)
                else:
                    cv2.putText(frame, "OK", (hud_x + 20, hud_y + 70),
                                cv2.FONT_HERSHEY_DUPLEX, 0.85, l_color, 2, cv2.LINE_AA)

                cv2.putText(frame, "RIGHT SCREW", (hud_x + 260, hud_y + 30),
                            cv2.FONT_HERSHEY_DUPLEX, 0.6, (180, 180, 180), 1, cv2.LINE_AA)
                r_color = (0, 255, 255) if R else (0, 220, 0)
                if R:
                    cv2.putText(frame, R, (hud_x + 260, hud_y + 70),
                                cv2.FONT_HERSHEY_DUPLEX, 0.85, r_color, 2, cv2.LINE_AA)
                    self._draw_screw_arrow(frame, (hud_x + 370, hud_y + 58), R, r_color)
                else:
                    cv2.putText(frame, "OK", (hud_x + 260, hud_y + 70),
                                cv2.FONT_HERSHEY_DUPLEX, 0.85, r_color, 2, cv2.LINE_AA)

            mode_txt = "White+Red" if white_mode else "Red only"
            core_txt = f"OK white + halo {coverage:.0f}%" if core_found else "red only"
            self.info_lbl.text = _ar(
                f"Mode: {mode_txt} | Core: {core_txt}\n"
                f"dx: {ex:+.1f} px | dy: {ey:+.1f} px | Dist: {dist:.1f} px\n"
                f"Area: {int(area)} px2 | {self._t('blobs')}: {n_total} (OK {n_area} / Skip {n_shape})"
            )
        else:
            cv2.putText(frame, "NO LASER IN ROI", (10, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 60, 255), 2, cv2.LINE_AA)
            mode_txt = "White+Red" if white_mode else "Red only"
            self.info_lbl.text = _ar(
                f"Mode: {mode_txt}\n"
                f"{self._t('no_laser')}\n"
                f"{self._t('blobs')}: {n_total} (OK {n_area} / Skip {n_shape})"
            )

        cv2.putText(frame, "M. teama  |  01093087546", (10, H - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 150, 150), 1, cv2.LINE_AA)

        self._update_image_widget(self.video_img, frame)
        if self.settings_visible:
            m_small = cv2.resize(mask, (160, 120))
            self._update_image_widget(self.mask_img, m_small, is_gray=True)

    def cleanup(self):
        self._running = False
        if self.c4k_preview is not None and platform == "android":
            try:
                self.c4k_preview.disconnect_camera()
            except Exception:
                pass
        if self.cap is not None:
            self.cap.release()


# ==================== ACTIVATION VIEW ====================
class ActivationView(BoxLayout):
    def __init__(self, on_success, **kwargs):
        super().__init__(orientation="vertical", padding=dp(24), spacing=dp(12), **kwargs)
        set_bg(self, BG)
        self.on_success = on_success
        hwid = get_hwid()

        self.add_widget(make_label("تفعيل البرنامج", color=ACCENT, size_sp=22, bold=True, halign="center", size_hint_y=None, height=dp(36)))
        self.add_widget(make_label("License Activation", color=TEXT_DIM, size_sp=13, halign="center", size_hint_y=None, height=dp(24)))

        # HWID Card
        card = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None, height=dp(110))
        set_bg(card, PANEL)
        top = BoxLayout(size_hint_y=None, height=dp(32))
        top.add_widget(make_label("1) معرّف جهازك (HWID) — ابعته للبائع:", color=TEXT, size_sp=13, bold=True, halign="right"))

        copy_btn = make_button("نسخ", bg=PANEL_2, fg=ACCENT, size_sp=12, size_hint_x=None, width=dp(70))

        def _copy(_x):
            Clipboard.copy(hwid)
            copy_btn.text = _ar("تم")
            Clock.schedule_once(lambda _dt: setattr(copy_btn, "text", _ar("نسخ")), 1.2)

        copy_btn.bind(on_release=_copy)
        top.add_widget(copy_btn)
        card.add_widget(top)

        hwid_box = TextInput(
            text=hwid,
            readonly=True,
            multiline=False,
            halign="center",
            font_size="14sp",
            background_normal="",
            background_color=get_color_from_hex(PANEL_2),
            foreground_color=get_color_from_hex(ACCENT),
        )
        card.add_widget(hwid_box)
        self.add_widget(card)

        self.add_widget(make_label("2) السيريال (الصقه هنا):", color=TEXT, size_sp=14, bold=True, halign="right", size_hint_y=None, height=dp(28)))

        self.serial_input = TextInput(
            multiline=False,
            halign="center",
            font_size="16sp",
            background_normal="",
            background_color=get_color_from_hex(PANEL_2),
            foreground_color=get_color_from_hex(TEXT),
            cursor_color=get_color_from_hex(ACCENT),
            size_hint_y=None,
            height=dp(48),
        )
        self.add_widget(self.serial_input)

        self.status_lbl = make_label("", color=TEXT_DIM, size_sp=13, halign="center", size_hint_y=None, height=dp(28))
        self.add_widget(self.status_lbl)

        self.btn_act = make_button("تفعيل البرنامج", bg=ACCENT, fg="#000000", size_sp=16, size_hint_y=None, height=dp(48))
        self.btn_act.bind(on_release=lambda _x: self._do_activate())
        self.add_widget(self.btn_act)

        self.add_widget(BoxLayout())  # spacer
        self.add_widget(make_label("Designed by Eng. Mohamed Teama  |  01093087546", color=TEXT_DIM, size_sp=11, halign="center", size_hint_y=None, height=dp(24)))

    def _do_activate(self):
        serial = self.serial_input.text.strip()
        if not serial:
            self.status_lbl.text = _ar("أدخل السيريال أولاً")
            self.status_lbl.color = get_color_from_hex(RED_ERR)
            return

        if verify_serial(serial):
            save_serial(serial)
            self.status_lbl.text = _ar("تم التفعيل بنجاح")
            self.status_lbl.color = get_color_from_hex(GREEN)
            self.btn_act.disabled = True
            Clock.schedule_once(lambda _dt: self.on_success(), 0.8)
        else:
            self.status_lbl.text = _ar("السيريال غير صحيح — تأكد إنه مطابق لجهازك")
            self.status_lbl.color = get_color_from_hex(RED_ERR)


# ==================== APP ENTRY POINT ====================
class LaserGuideApp(App):
    def build(self):
        self.title = "Laser Guide"
        self.icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
        self.root_container = BoxLayout()
        self.main_view = None

        status, _ = check_startup()
        if status == "ok":
            self._launch_main()
        else:
            self.root_container.add_widget(ActivationView(self._launch_main))
        return self.root_container

    def _launch_main(self):
        self.root_container.clear_widgets()
        self.main_view = LaserGuideView(self)
        self.root_container.add_widget(self.main_view)

    def on_start(self):
        set_keep_screen_on(True)

    def on_resume(self):
        set_keep_screen_on(True)
        return True

    def on_stop(self):
        set_keep_screen_on(False)
        if self.main_view is not None:
            self.main_view.cleanup()


if __name__ == "__main__":
    LaserGuideApp().run()
