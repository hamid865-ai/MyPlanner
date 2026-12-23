# -*- coding: utf-8 -*-
"""Artwork skin for My Planner. Static art is decorative only; all data stays live."""
import os
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QWidget, QLabel, QFrame, QPushButton


def build_artwork_dashboard(window):
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "pieces")
    # Uploaded artwork is JPEG. Accept PNG too for user-replaced assets.
    def find_asset(stem):
        for ext in (".jpg", ".jpeg", ".png"):
            path = os.path.join(root, stem + ext)
            if os.path.isfile(path):
                return path
        return None

    if not find_asset("01_desktop_scenic_background"):
        return False

    # Fail safely when the base dashboard version does not expose every live widget.
    # This prevents an artwork skin from crashing startup on a mismatched/older main.py.
    required_widgets = (
        "calendar", "clock", "digital", "date_label", "quote", "quote_author",
        "task_list", "stats_label", "progress", "day_summary", "track_label"
    )
    if any(getattr(window, name, None) is None for name in required_widgets):
        return False

    # Detach live widgets from the temporary layout before replacing its central widget.
    # Otherwise Qt would destroy them together with the old central widget.
    live_widgets = (
        "calendar", "clock", "digital", "date_label", "quote", "quote_author",
        "task_list", "stats_label", "progress", "day_summary", "track_label"
    )
    for name in live_widgets:
        widget = getattr(window, name, None)
        if widget is not None:
            widget.setParent(None)

    canvas = QWidget()
    canvas.setFixedSize(1536, 864)
    canvas.setStyleSheet("background:#071d35;")
    window.setCentralWidget(canvas)

    def pix(stem):
        path = find_asset(stem)
        return QPixmap(path) if path else QPixmap()

    def art(stem, x, y, w=None, h=None, parent=canvas, z=None):
        label = QLabel(parent)
        pm = pix(stem)
        if pm.isNull():
            label.hide()
            return label
        if w is None or h is None:
            label.setPixmap(pm)
            label.setGeometry(x, y, pm.width(), pm.height())
        else:
            label.setPixmap(pm.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
            label.setGeometry(x, y, w, h)
        label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        if z is not None:
            label.lower()
        return label

    # Background and ornamental artwork only. No dates, tasks, quote text,
    # progress values, buttons or chart data are baked into these images.
    art("01_desktop_scenic_background", 0, 34, 1374, 701)
    art("02_left_garden_and_sunrise", 0, 34, 294, 701)
    art("19_left_bottom_books_and_cup", 0, 490, 640, 245)
    art("20_top_left_blossoms", 0, 34, 300, 226)
    art("10_right_navigation_rail", 1370, 35, 166, 700)
    art("03_top_title_banner", 280, 34, 1095, 91)
    art("27_title_left_gold_ornament", 280, 34, 80, 90)
    art("29_title_right_gold_ornament", 1290, 34, 85, 90)
    art("18_bottom_right_music_ornament", 1380, 730, 156, 120)

    # Live title text, not an image containing a fixed title.
    brand = QLabel("My Planner", canvas)
    brand.setGeometry(420, 42, 270, 58)
    brand.setStyleSheet("background:transparent;color:#F4D17D;border:0;font-family:Tahoma;font-size:34px;font-weight:bold;")
    tagline = QLabel("برنامه‌ریز و همراه همیشگی شما", canvas)
    tagline.setGeometry(690, 48, 350, 45)
    tagline.setAlignment(Qt.AlignCenter)
    tagline.setStyleSheet("background:transparent;color:#F8EBD0;border:0;font-family:Tahoma;font-size:16px;")

    def frame(stem, x, y, w, h, fallback=True):
        # Use the dedicated cropped gold frame as decoration; widgets remain native.
        pm = pix(stem)
        if not pm.isNull():
            return art(stem, x, y, w, h)
        f = QFrame(canvas)
        f.setGeometry(x, y, w, h)
        f.setStyleSheet("QFrame{background:rgba(7,29,53,235);border:2px solid #DDB45B;border-radius:20px;}")
        return f

    def live_heading(parent, title, x, y, w, h=32):
        label = QLabel(title, parent)
        label.setGeometry(x, y, w, h)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("background:transparent;color:#F0CC76;border:0;font-family:Tahoma;font-size:17px;font-weight:bold;")
        return label

    # Calendar: decorative frame only; month, weekdays and dates come from JalaliCalendar.
    cal_frame = frame("21_gold_frame_calendar", 285, 125, 355, 335)
    cal_host = QFrame(canvas)
    cal_host.setGeometry(300, 153, 325, 292)
    cal_host.setStyleSheet("background:rgba(5,28,51,238);border:0;border-radius:12px;")
    live_heading(cal_host, "تقویم شمسی", 8, 3, 309, 30)
    window.calendar.setParent(cal_host)
    window.calendar.setGeometry(5, 35, 315, 250)
    window.calendar.setStyleSheet("background:transparent;color:#F5EBD4;")
    window.calendar.show()

    # Clock remains a real painter widget; do not use the screenshot clock-face crop.
    clock_frame = frame("35_clock_outer_gold_bezel", 645, 125, 230, 225)
    clock_host = QFrame(canvas)
    clock_host.setGeometry(650, 132, 220, 210)
    clock_host.setStyleSheet("background:rgba(5,28,51,245);border:2px solid #DDB45B;border-radius:110px;")
    window.clock.setParent(clock_host)
    window.clock.setGeometry(4, 4, 212, 202)
    date_host = QFrame(canvas)
    date_host.setGeometry(640, 350, 235, 120)
    date_host.setStyleSheet("background:rgba(7,29,53,238);border:2px solid #DDB45B;border-radius:18px;")
    window.digital.setParent(date_host)
    window.digital.setGeometry(12, 12, 207, 42)
    window.digital.setStyleSheet("background:transparent;color:#F4D17D;border:0;font-family:Tahoma;font-size:25px;font-weight:bold;")
    window.date_label.setParent(date_host)
    window.date_label.setGeometry(8, 60, 219, 48)
    window.date_label.setStyleSheet("background:transparent;color:#F5EBD4;border:0;font-family:Tahoma;font-size:13px;")

    # Quote: parchment/frame art is a backing only; quote and author remain database-driven labels.
    quote_frame = frame("22_gold_frame_quote", 875, 135, 495, 325)
    quote_host = QFrame(canvas)
    quote_host.setGeometry(892, 153, 462, 285)
    quote_host.setStyleSheet("background:rgba(237,218,180,248);border:0;border-radius:22px;")
    live_heading(quote_host, "سخن بزرگان", 45, 10, 365, 42)
    window.quote.setParent(quote_host)
    window.quote.setGeometry(28, 62, 405, 155)
    window.quote.setAlignment(Qt.AlignCenter)
    window.quote.setWordWrap(True)
    window.quote.setStyleSheet("background:transparent;color:#261B12;border:0;font-family:Tahoma;font-size:22px;font-weight:bold;")
    window.quote_author.setParent(quote_host)
    window.quote_author.setGeometry(25, 222, 410, 35)
    window.quote_author.setAlignment(Qt.AlignCenter)
    window.quote_author.setStyleSheet("background:transparent;color:#4C3820;border:0;font-family:Tahoma;font-size:14px;")

    # Tasks and statistics: frame art surrounds real lists and live computed values.
    frame("23_gold_frame_tasks", 635, 475, 370, 240)
    tasks_host = QFrame(canvas)
    tasks_host.setGeometry(650, 493, 340, 205)
    tasks_host.setStyleSheet("background:rgba(7,29,53,238);border:0;border-radius:15px;")
    live_heading(tasks_host, "برنامه‌های امروز", 8, 4, 324, 32)
    window.task_list.setParent(tasks_host)
    window.task_list.setGeometry(12, 42, 316, 112)
    window.task_list.setStyleSheet("background:transparent;color:#F8F3E8;border:0;font-family:Tahoma;font-size:13px;")
    for label, callback, x, w in [
        ("برنامه جدید", window.add_task, 7, 88),
        ("ویرایش", window.edit_task, 100, 65),
        ("حذف", window.delete_task, 170, 55),
        ("PDF", window.export_pdf, 230, 100)]:
        btn = QPushButton(label, tasks_host)
        btn.setGeometry(x, 164, w, 31)
        btn.clicked.connect(callback)
        btn.setStyleSheet("QPushButton{background:#123554;color:#F5EBD4;border:1px solid #DDB45B;border-radius:8px;font-family:Tahoma;font-size:11px;}QPushButton:hover{background:#DDB45B;color:#091D35;}")

    frame("24_gold_frame_statistics", 1000, 475, 370, 240)
    stats_host = QFrame(canvas)
    stats_host.setGeometry(1015, 493, 340, 205)
    stats_host.setStyleSheet("background:rgba(7,29,53,238);border:0;border-radius:15px;")
    live_heading(stats_host, "آمار و گزارش‌ها", 8, 4, 324, 32)
    window.stats_label.setParent(stats_host)
    window.stats_label.setGeometry(15, 48, 310, 38)
    window.stats_label.setStyleSheet("background:transparent;color:#F8EBD0;border:0;font-family:Tahoma;font-size:14px;")
    window.progress.setParent(stats_host)
    window.progress.setGeometry(18, 98, 304, 20)
    window.day_summary.setParent(stats_host)
    window.day_summary.setGeometry(15, 130, 310, 65)
    window.day_summary.setStyleSheet("background:transparent;color:#F5EBD4;border:0;font-family:Tahoma;font-size:12px;")

    # Navigation text is native and connected; icons/rail are merely decorative.
    nav_items = [
        ("⌂   داشبورد", window.show_dashboard),
        ("▦   برنامه‌ها و جدول‌ساز", window.show_planner),
        ("◎   اهداف و عادت‌ها", window.show_goals),
        ("▤   گزارش‌ها", window.show_stats),
        ("⚙   تنظیمات", window.show_settings),
        ("ⓘ   درباره برنامه", window.show_help),
        ("؟   راهنما", window.show_help),
        ("⏻   خروج", window.close),
    ]
    for i, (text, callback) in enumerate(nav_items):
        btn = QPushButton(text, canvas)
        btn.setGeometry(1377, 160 + i * 62, 153, 48)
        btn.clicked.connect(callback)
        btn.setStyleSheet("QPushButton{background:transparent;color:#F8EBD0;border:0;border-radius:10px;font-family:Tahoma;font-size:12px;font-weight:bold;text-align:right;padding-right:10px;}QPushButton:hover{background:#DDB45B;color:#091D35;}")

    # Music panel is a native frame: track title, timing, seek and transport are live data.
    music_frame = QFrame(canvas)
    music_frame.setGeometry(15, 730, 1521, 120)
    music_frame.setStyleSheet("background:rgba(5,28,51,248);border:2px solid #DDB45B;border-radius:18px;")
    art("18_bottom_right_music_ornament", 1380, 730, 156, 120)
    music_host = QFrame(canvas)
    music_host.setGeometry(235, 740, 960, 100)
    music_host.setStyleSheet("background:transparent;border:0;")
    window.track_label.setParent(music_host)
    window.track_label.setGeometry(25, 10, 350, 30)
    window.track_label.setStyleSheet("background:transparent;color:#F8EBD0;border:0;font-family:Tahoma;font-size:14px;")
    for text, callback, x, w in [
        ("|◀", window.previous_track, 510, 58),
        ("▶ / ❚❚", window.toggle_music, 580, 68),
        ("▶|", window.next_track, 660, 58),
        ("＋ افزودن آهنگ", window.add_music, 745, 125)]:
        btn = QPushButton(text, music_host)
        btn.setGeometry(x, 23, w, 52)
        btn.clicked.connect(callback)
        btn.setStyleSheet("QPushButton{background:#102F4D;color:#F5D58B;border:2px solid #DDB45B;border-radius:24px;font-family:Tahoma;font-weight:bold;}QPushButton:hover{background:#DDB45B;color:#091D35;}")

    # The source artwork includes a static playlist snapshot, so leave it out:
    # playlist content must reflect the actual media playlist, not a screenshot.
    return True
