# -*- coding: utf-8 -*-
"""Pixel-positioned My Planner dashboard skin based on the approved reference."""
import os
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (QWidget, QLabel, QFrame, QPushButton, QVBoxLayout,
                             QHBoxLayout, QSlider, QListWidget)


def build_artwork_dashboard(window):
    """Build the reference-sized canvas; live widgets are layered over artwork."""
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "pieces")
    required = os.path.join(root, "00_full_reference.png")
    if not os.path.isfile(required):
        return False

    canvas = QWidget()
    canvas.setFixedSize(1536, 830)
    canvas.setStyleSheet("background:#071d35;")
    window.setCentralWidget(canvas)

    def pix(name):
        return QPixmap(os.path.join(root, name + ".png"))

    def image(name, x, y, w=None, h=None):
        label = QLabel(canvas)
        pm = pix(name)
        if pm.isNull():
            return label
        label.setPixmap(pm if w is None else pm.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
        label.setGeometry(x, y, pm.width() if w is None else w, pm.height() if h is None else h)
        label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        return label

    # Background scene and the separately sliced ornaments.
    image("01_desktop_scenic_background", 0, 0, 1374, 701)
    image("10_right_navigation_rail", 1370, 1, 166, 700)
    image("14_bottom_music_player_full", 15, 696, 1521, 120)
    image("18_bottom_right_music_ornament", 1380, 696, 156, 120)
    image("03_top_title_banner", 280, 0, 1095, 91)
    image("26_app_title_icon", 345, 11, 60, 67)

    def panel(x, y, w, h, title):
        frame = QFrame(canvas)
        frame.setGeometry(x, y, w, h)
        frame.setStyleSheet("QFrame{background:rgba(7,29,53,238);border:2px solid #DDB45B;border-radius:18px;}")
        heading = QLabel(title, frame)
        heading.setGeometry(12, 4, w-24, 34)
        heading.setAlignment(Qt.AlignCenter)
        heading.setStyleSheet("color:#F0CC76;font-family:Tahoma;font-size:17px;font-weight:bold;border:0;background:transparent;")
        return frame

    # Calendar: live Jalali calendar inside the exact panel footprint.
    cal = panel(290, 96, 345, 325, "تقویم شمسی")
    window.calendar.setParent(cal)
    window.calendar.setGeometry(10, 42, 321, 270)
    window.calendar.setStyleSheet("background:transparent;color:#F5EBD4;")
    window.calendar.show()

    # Clock, digital time and Jalali date.
    clock_panel = panel(640, 96, 235, 375, " ")
    window.clock.setParent(clock_panel)
    window.clock.setGeometry(10, 28, 215, 215)
    window.digital.setParent(clock_panel)
    window.digital.setGeometry(18, 245, 199, 48)
    window.date_label.setParent(clock_panel)
    window.date_label.setGeometry(8, 297, 219, 55)

    # Quote card: parchment is kept as a separate visual layer.
    quote = QFrame(canvas)
    quote.setGeometry(880, 106, 485, 315)
    quote.setStyleSheet("QFrame{background:#EAD6AA;border:3px solid #C99A42;border-radius:24px;}")
    window.quote.setParent(quote)
    window.quote.setGeometry(35, 75, 400, 150)
    window.quote.setStyleSheet("background:transparent;color:#261B12;border:0;font-family:Tahoma;font-size:22px;font-weight:bold;")
    window.quote_author.setParent(quote)
    window.quote_author.setGeometry(30, 230, 400, 38)
    window.quote_author.setStyleSheet("background:transparent;color:#4C3820;border:0;font-family:Tahoma;font-size:14px;")

    # Tasks and statistics cards.
    tasks = panel(640, 446, 360, 230, "برنامه‌های امروز")
    window.task_list.setParent(tasks)
    window.task_list.setGeometry(18, 43, 324, 132)
    window.task_list.setStyleSheet("background:transparent;color:#F8F3E8;border:0;font-family:Tahoma;font-size:14px;")
    # Keep native task action buttons and connect them to existing handlers.
    actions = [
        ("برنامه جدید", window.add_task, 8, 180, 90),
        ("ویرایش", window.edit_task, 103, 180, 65),
        ("حذف", window.delete_task, 173, 180, 55),
        ("PDF", window.export_pdf, 233, 180, 90),
    ]
    for text, callback, x, y, w in actions:
        button = QPushButton(text, tasks)
        button.setGeometry(x, y, w, 34)
        button.clicked.connect(callback)
        button.setStyleSheet("QPushButton{background:#123554;color:#F5EBD4;border:1px solid #DDB45B;border-radius:8px;font-family:Tahoma;font-size:11px;}QPushButton:hover{background:#DDB45B;color:#091D35;}")
    stats = panel(1005, 446, 360, 230, "آمار و گزارش‌ها")
    window.stats_label.setParent(stats)
    window.stats_label.setGeometry(24, 50, 312, 45)
    window.progress.setParent(stats)
    window.progress.setGeometry(24, 105, 312, 22)
    window.day_summary.setParent(stats)
    window.day_summary.setGeometry(20, 138, 320, 70)
    window.day_summary.setStyleSheet("color:#F5EBD4;background:transparent;border:0;font-family:Tahoma;font-size:12px;")

    # Right-hand navigation uses native buttons over the sliced rail.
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
        button = QPushButton(text, canvas)
        button.setGeometry(1377, 160 + i*62, 153, 48)
        button.clicked.connect(callback)
        button.setStyleSheet("QPushButton{background:transparent;color:#F8EBD0;border:0;border-radius:10px;font-family:Tahoma;font-size:13px;font-weight:bold;text-align:right;padding-right:14px;}QPushButton:hover{background:#DDB45B;color:#091D35;}")

    # Bottom music area: live track label and working transport controls.
    image("15_music_album_art", 20, 706, 195, 100)
    window.track_label.setParent(canvas)
    window.track_label.setGeometry(285, 718, 415, 32)
    window.track_label.setStyleSheet("color:#F8EBD0;background:transparent;border:0;font-family:Tahoma;font-size:13px;")
    transport = [
        ("|◀", window.previous_track, 720, 728, 62, 58),
        ("▶ / ❚❚", window.toggle_music, 790, 720, 68, 68),
        ("▶|", window.next_track, 866, 728, 62, 58),
        ("＋ آهنگ", window.add_music, 1080, 733, 100, 44),
    ]
    for text, callback, x, y, w, h in transport:
        button = QPushButton(text, canvas)
        button.setGeometry(x, y, w, h)
        button.clicked.connect(callback)
        button.setStyleSheet("QPushButton{background:#102F4D;color:#F5D58B;border:2px solid #DDB45B;border-radius:22px;font-family:Tahoma;font-weight:bold;}QPushButton:hover{background:#DDB45B;color:#091D35;}")
    image("17_playlist_panel", 1215, 706, 170, 105)
    return True
