# -*- coding: utf-8 -*-
"""My Planner - Persian desktop planner.
Python 3.8 / PyQt5 5.12 compatible baseline.
"""
import os
import sys
import sqlite3
from datetime import datetime

import jdatetime
from PyQt5 import uic
from PyQt5.QtCore import Qt, QTimer, QUrl
from PyQt5.QtGui import QColor, QPainter, QPen, QFont
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QFrame,
    QVBoxLayout, QHBoxLayout, QGridLayout, QListWidget, QCheckBox,
    QProgressBar, QMessageBox, QSizePolicy, QInputDialog, QFileDialog,
    QDialog, QLineEdit, QComboBox, QCalendarWidget, QDateEdit, QSpinBox,
    QFormLayout, QListWidgetItem, QSplitter
)
from PyQt5.QtMultimedia import QMediaPlayer, QMediaPlaylist, QMediaContent
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtGui import QTextDocument
from planner_forms import PlannerTableDialog, GoalsDialog, SettingsDialog
from pdf_designer import PdfPageDesignerDialog
from voice_reminders import VoiceReminderDialog, ensure_reminder_table, due_voice_reminders

APP_NAME = "My Planner"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "MyPlanner")
DB_PATH = os.path.join(APP_DIR, "myplanner.db")
NAVY = "#20324B"
NAVY_LIGHT = "#EAF0F5"
GOLD = "#B58A45"
CREAM = "#F4F1E9"
WHITE = "#FFFFFF"
MUTED = "#8290A2"
CAL_BG = "#EEF2F6"
CAL_BORDER = "#DCE3EA"
CAL_HOVER = "#DCE9E8"

THEMES = {
    "روشن": {
        "bg": "#F2F4F7", "card": "#FFFFFF", "text": "#26364A",
        "muted": "#718096", "nav": "#20324B", "nav_button": "#354B63",
        "deep": "#173653", "accent": "#B58A45", "accent_hover": "#DCE9E8",
        "soft": "#EAF1EF", "soft_border": "#D5E3DE", "border": "#D7DEE7",
        "progress": "#6D9E96", "cal_bg": "#EEF2F6", "cal_border": "#DCE3EA",
        "cal_hover": "#DCE9E8", "exit": "#A94A50", "exit_hover": "#87363D",
        "header_text": "#20324B"
    },
    "سبز و طلایی": {
        "bg": "#F1F5F0", "card": "#FFFFFF", "text": "#2D3C34",
        "muted": "#738276", "nav": "#29483D", "nav_button": "#365B4D",
        "deep": "#234438", "accent": "#C3A15D", "accent_hover": "#E0EBDD",
        "soft": "#E8F0E8", "soft_border": "#CADBCB", "border": "#D4DED4",
        "progress": "#7D9D82", "cal_bg": "#EEF3EC", "cal_border": "#D6E0D3",
        "cal_hover": "#E0EBDD", "exit": "#A94A50", "exit_hover": "#87363D",
        "header_text": "#29483D"
    },
    "قرمز و طلایی": {
        "bg": "#F6F1EF", "card": "#FFFCFA", "text": "#433437",
        "muted": "#897579", "nav": "#603840", "nav_button": "#75434B",
        "deep": "#693C45", "accent": "#C7A267", "accent_hover": "#EBDDD9",
        "soft": "#F2E8E6", "soft_border": "#E2D0CB", "border": "#E4D7D4",
        "progress": "#B77B78", "cal_bg": "#F5ECEA", "cal_border": "#E6D8D4",
        "cal_hover": "#EBDDD9", "exit": "#A8464E", "exit_hover": "#893840",
        "header_text": "#603840"
    }
}

if not os.path.isdir(APP_DIR):
    os.makedirs(APP_DIR)


def db_connect():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        note TEXT DEFAULT '',
        task_date TEXT NOT NULL,
        priority TEXT DEFAULT 'معمولی',
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS settings(
        key TEXT PRIMARY KEY, value TEXT
    )""")
    con.commit()
    return con


def app_resource_path(relative_path):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)


def today_jalali():
    return jdatetime.date.today()


class AnalogClock(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(150, 150)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(1000)

    def paintEvent(self, event):
        import math
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height()) - 14
        cx, cy = self.width() / 2.0, self.height() / 2.0
        radius = side / 2.0
        painter.setBrush(QColor(NAVY))
        painter.setPen(QPen(QColor(GOLD), 4))
        painter.drawEllipse(int(cx-radius), int(cy-radius), int(side), int(side))
        painter.setPen(QPen(QColor(CREAM), 2))
        for i in range(12):
            angle = math.radians(i * 30 - 90)
            painter.drawLine(int(cx + math.cos(angle)*radius*.82),
                             int(cy + math.sin(angle)*radius*.82),
                             int(cx + math.cos(angle)*radius*.91),
                             int(cy + math.sin(angle)*radius*.91))
        now = datetime.now()
        hands = [
            ((now.hour % 12 + now.minute / 60.0) * 30 - 90, .48, 5, CREAM),
            ((now.minute + now.second / 60.0) * 6 - 90, .70, 3, GOLD),
            (now.second * 6 - 90, .78, 1, "#E36B69")
        ]
        for degrees, length, width, color in hands:
            angle = math.radians(degrees)
            painter.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(int(cx), int(cy),
                             int(cx + math.cos(angle)*radius*length),
                             int(cy + math.sin(angle)*radius*length))
        painter.setBrush(QColor(GOLD))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(int(cx-5), int(cy-5), 10, 10)


class Panel(QFrame):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(14, 12, 14, 14)
        self.box.setSpacing(9)
        heading = QLabel(title)
        heading.setAlignment(Qt.AlignCenter)
        heading.setObjectName("panelTitle")
        self.box.addWidget(heading)


class TaskDialog(QDialog):
    def __init__(self, parent=None, title="", note="", priority="معمولی"):
        super().__init__(parent)
        self.setWindowTitle("ثبت برنامه")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.title_edit = QLineEdit(title)
        self.title_edit.setPlaceholderText("عنوان برنامه را وارد کنید")
        self.note_edit = QLineEdit(note)
        self.note_edit.setPlaceholderText("یادداشت (اختیاری)")
        self.priority = QComboBox()
        self.priority.addItems(["کم", "معمولی", "زیاد", "ضروری"])
        self.priority.setCurrentText(priority)
        form.addRow("عنوان:", self.title_edit)
        form.addRow("یادداشت:", self.note_edit)
        form.addRow("اولویت:", self.priority)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        save = QPushButton("ذخیره")
        cancel = QPushButton("انصراف")
        save.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        layout.addLayout(buttons)

    def values(self):
        return (self.title_edit.text().strip(), self.note_edit.text().strip(),
                self.priority.currentText())


class JalaliCalendar(QWidget):
    def __init__(self, on_date_changed, parent=None):
        super().__init__(parent)
        self.on_date_changed = on_date_changed
        self.current = today_jalali()
        self.selected = today_jalali()
        outer = QVBoxLayout(self)
        top = QHBoxLayout()
        self.month_label = QLabel()
        self.month_label.setAlignment(Qt.AlignCenter)
        self.month_label.setStyleSheet("font-size:16px;font-weight:bold;color:%s;" % NAVY)
        prev = QPushButton("‹")
        nxt = QPushButton("›")
        prev.setFixedWidth(42)
        nxt.setFixedWidth(42)
        prev.clicked.connect(lambda: self.shift_month(-1))
        nxt.clicked.connect(lambda: self.shift_month(1))
        top.addWidget(prev)
        top.addWidget(self.month_label, 1)
        top.addWidget(nxt)
        outer.addLayout(top)
        self.grid = QGridLayout()
        self.grid.setSpacing(4)
        outer.addLayout(self.grid)
        self.draw_month()

    def shift_month(self, delta):
        year, month = self.current.year, self.current.month + delta
        if month < 1:
            year, month = year - 1, 12
        elif month > 12:
            year, month = year + 1, 1
        self.current = jdatetime.date(year, month, 1)
        self.draw_month()

    def draw_month(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        names = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]
        for col, name in enumerate(names):
            label = QLabel(name)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("color:%s;font-weight:bold;padding:5px;font-size:10px;" % MUTED)
            self.grid.addWidget(label, 0, col)
        month_names = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
        digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
        self.month_label.setText("%s  %s" % (month_names[self.current.month - 1], str(self.current.year).translate(digits)))
        # Gregorian weekday: Monday=0; convert to a Saturday-first Persian calendar.
        first_weekday = (self.current.togregorian().weekday() + 2) % 7
        days = jdatetime.j_days_in_month[self.current.month - 1]
        for day in range(1, days + 1):
            date = jdatetime.date(self.current.year, self.current.month, day)
            pos = first_weekday + day - 1
            btn = QPushButton(str(day).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")))
            btn.setFixedHeight(34)
            selected = date == self.selected
            btn.setStyleSheet(
                "QPushButton{background:%s;color:%s;border:1px solid %s;border-radius:7px;padding:3px;}"
                "QPushButton:hover{background:%s;color:%s;}" %
                (GOLD if selected else CAL_BG, "#FFFFFF" if selected else NAVY,
                 GOLD if selected else CAL_BORDER, CAL_HOVER, NAVY))
            btn.clicked.connect(lambda checked=False, d=date: self.choose(d))
            self.grid.addWidget(btn, pos // 7 + 1, pos % 7)

    def choose(self, date):
        self.selected = date
        self.current = jdatetime.date(date.year, date.month, 1)
        self.draw_month()
        self.on_date_changed(date)


class Dashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1500, 900)
        self.setMinimumSize(1120, 720)
        self.selected_date = today_jalali()
        self.playlist = QMediaPlaylist()
        self.player = QMediaPlayer()
        self.player.setPlaylist(self.playlist)
        self.playlist.currentMediaChanged.connect(self._track_changed)
        con = db_connect()
        saved_theme = con.execute("SELECT value FROM settings WHERE key='theme'").fetchone()
        con.close()
        self.current_theme = saved_theme[0] if saved_theme and saved_theme[0] in THEMES else "روشن"
        self._build()
        self._apply_theme(self.current_theme)
        self._update_clock()
        self._load_tasks()
        ensure_reminder_table(DB_PATH)
        self.alert_player = QMediaPlayer(self)
        self._voice_alert_queue = []
        self.alert_player.mediaStatusChanged.connect(self._voice_alert_media_changed)
        self.voice_reminder_timer = QTimer(self)
        self.voice_reminder_timer.timeout.connect(self._check_voice_reminders)
        self.voice_reminder_timer.start(5000)
        QTimer.singleShot(1200, self._check_voice_reminders)

    def _style(self):
        p = self.theme_palette
        self.setStyleSheet("""
            QMainWindow, QWidget#root, QWidget#contentArea { background:%(bg)s; color:%(text)s; }
            QLabel { color:%(text)s; font-family:Tahoma; }
            QFrame#headerPanel, QFrame#footerPanel {
                background:%(card)s; border:1px solid %(border)s; border-radius:16px;
            }
            QFrame#navPanel {
                background:%(nav)s; border:1px solid %(accent)s; border-radius:16px;
            }
            QFrame#navPanel QPushButton {
                background:%(nav_button)s; color:#FFFFFF; border:1px solid %(accent)s;
                border-radius:9px; padding:10px; text-align:right; font-family:Tahoma;
            }
            QFrame#navPanel QPushButton:hover {
                background:%(accent)s; color:#FFFFFF; border:1px solid %(accent)s;
            }
            QFrame#navPanel QPushButton#dashboardButton {
                background:%(accent)s; color:#FFFFFF; border:1px solid #E8D6A9;
            }
            QFrame#navPanel QPushButton#exitButton {
                background:%(exit)s; color:#FFFFFF; border:1px solid %(exit)s;
                font-weight:bold;
            }
            QFrame#navPanel QPushButton#exitButton:hover {
                background:%(exit_hover)s; border-color:%(exit_hover)s;
            }
            QFrame#calendarPanel, QFrame#quotePanel {
                background:%(card)s; border:1px solid %(soft_border)s; border-radius:16px;
            }
            QFrame#quotePanel { background:%(soft)s; }
            QFrame#clockPanel, QFrame#tasksPanel, QFrame#statsPanel {
                background:%(deep)s; border:2px solid %(accent)s; border-radius:17px;
            }
            QFrame#clockPanel QLabel, QFrame#tasksPanel QLabel, QFrame#statsPanel QLabel {
                color:#FFFFFF; background:transparent;
            }
            QLabel#brandLabel { color:%(header_text)s; font-size:27px; font-weight:bold; }
            QLabel#taglineLabel, QLabel#dateLabel { color:#E9E5DD; }
            QLabel#calendarTitle, QLabel#clockTitle, QLabel#tasksTitle, QLabel#statsTitle {
                color:%(accent)s; font-size:16px; font-weight:bold; padding:5px;
            }
            QLabel#quoteTitle { color:%(header_text)s; font-size:16px; font-weight:bold; }
            QLabel#quoteText {
                background:%(card)s; color:%(text)s; border:1px solid %(soft_border)s;
                border-radius:12px; padding:18px; font-size:17px; font-weight:bold;
            }
            QLabel#quoteAuthor { color:%(muted)s; font-size:12px; }
            QLabel#digitalClockLabel { color:%(accent)s; font-size:23px; font-weight:bold; }
            QPushButton {
                background:%(card)s; color:%(text)s; border:1px solid %(border)s;
                border-radius:9px; padding:8px 12px; font-family:Tahoma; font-size:12px;
            }
            QPushButton:hover { background:%(accent_hover)s; color:%(text)s; border-color:%(accent)s; }
            QLineEdit, QComboBox {
                background:%(card)s; color:%(text)s; border:1px solid %(border)s;
                border-radius:7px; padding:7px;
            }
            QListWidget {
                background:%(card)s; color:%(text)s; border:1px solid %(border)s;
                border-radius:10px; padding:6px; font-size:13px;
            }
            QCheckBox { color:%(text)s; spacing:9px; padding:5px; font-size:13px; }
            QProgressBar {
                background:%(nav_button)s; border:1px solid %(accent)s; border-radius:7px;
                color:#FFFFFF; text-align:center; height:18px;
            }
            QProgressBar::chunk { background:%(progress)s; border-radius:6px; }
            QStatusBar { background:%(card)s; color:%(text)s; }
            QMessageBox, QMessageBox QWidget, QDialog { background:%(bg)s; color:%(text)s; }
            QMessageBox QLabel, QDialog QLabel { color:%(text)s; background:transparent; }
            QMessageBox QPushButton, QDialog QPushButton {
                background:%(nav)s; color:#FFFFFF; min-width:75px; padding:7px;
            }
        """ % p)

    def _apply_theme(self, theme_name, persist=False):
        global NAVY, NAVY_LIGHT, GOLD, CREAM, WHITE, MUTED
        global CAL_BG, CAL_BORDER, CAL_HOVER
        if theme_name not in THEMES:
            theme_name = "روشن"
        self.current_theme = theme_name
        self.theme_palette = THEMES[theme_name]
        p = self.theme_palette
        NAVY, GOLD, CREAM, WHITE = p["nav"], p["accent"], p["bg"], p["card"]
        NAVY_LIGHT, MUTED = p["soft"], p["muted"]
        CAL_BG, CAL_BORDER, CAL_HOVER = p["cal_bg"], p["cal_border"], p["cal_hover"]
        # Remove fixed Designer-level colors so the selected palette can style
        # every dashboard surface consistently.
        for child in self.findChildren(QWidget):
            child.setStyleSheet("")
        self._style()
        if hasattr(self, "calendar"):
            self.calendar.draw_month()
        if hasattr(self, "clock"):
            self.clock.update()
        if persist:
            con = db_connect()
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('theme',?)",
                        (theme_name,))
            con.commit()
            con.close()

    def _build(self):
        # The complete dashboard layout is editable in dashboard.ui with Qt Designer.
        # Python creates only the custom live widgets and connects the existing logic.
        ui_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.ui")
        if not os.path.isfile(ui_path):
            raise RuntimeError("dashboard.ui was not found: " + ui_path)
        uic.loadUi(ui_path, self)
        self.setWindowTitle(APP_NAME)
        self.setLayoutDirection(Qt.RightToLeft)

        # Clean dashboard surface: no wallpaper or decorative image behind live widgets.
        self.centralwidget.setObjectName("root")
        content_area = self.findChild(QWidget, "contentArea")

        # Keep the navigation rail on the right in the RTL dashboard.
        body_layout = self.findChild(QHBoxLayout, "bodyLayout")
        nav_panel = self.findChild(QFrame, "navPanel")
        if body_layout is not None and nav_panel is not None and content_area is not None:
            body_layout.removeWidget(nav_panel)
            body_layout.removeWidget(content_area)
            body_layout.setDirection(QHBoxLayout.RightToLeft)
            body_layout.addWidget(nav_panel)
            body_layout.addWidget(content_area, 1)

        self.calendarHost = self.findChild(QWidget, "calendarHost")
        self.clockHost = self.findChild(QWidget, "clockHost")
        if self.calendarHost is None or self.clockHost is None:
            raise RuntimeError("dashboard.ui is missing calendarHost or clockHost.")

        self.calendar = JalaliCalendar(self._date_selected, self.calendarHost)
        self.calendarHost.layout().addWidget(self.calendar)

        self.clock = AnalogClock(self.clockHost)
        self.clockHost.layout().addWidget(self.clock, 0, Qt.AlignCenter)

        self.digital = self.findChild(QLabel, "digitalClockLabel")
        self.date_label = self.findChild(QLabel, "dateLabel")
        self.quote = self.findChild(QLabel, "quoteText")
        self.quote_author = self.findChild(QLabel, "quoteAuthor")
        self.task_list = self.findChild(QListWidget, "taskList")
        self.stats_label = self.findChild(QLabel, "statsLabel")
        self.progress = self.findChild(QProgressBar, "progressBar")
        self.day_summary = self.findChild(QLabel, "daySummary")
        self.track_label = self.findChild(QLabel, "trackLabel")

        required = (self.digital, self.date_label, self.quote, self.quote_author,
                    self.task_list, self.stats_label, self.progress,
                    self.day_summary, self.track_label)
        if any(widget is None for widget in required):
            raise RuntimeError("dashboard.ui is missing one or more required object names.")

        self.task_list.itemChanged.connect(self._task_item_changed)

        # A dedicated voice-reminder entry in the right navigation rail.
        nav_layout = self.findChild(QVBoxLayout, "navLayout")
        self.voice_reminder_button = QPushButton("♫  یادآور صوتی")
        self.voice_reminder_button.setObjectName("voiceReminderButton")
        self.voice_reminder_button.setMinimumHeight(42)
        self.voice_reminder_button.clicked.connect(self.show_voice_reminders)
        if nav_layout is not None:
            nav_layout.insertWidget(3, self.voice_reminder_button)

        connections = {
            "addTaskButton": self.add_task,
            "editTaskButton": self.edit_task,
            "deleteTaskButton": self.delete_task,
            "exportPdfButton": self.export_pdf,
            "exportTasksPdfButton": self.export_tasks_pdf,
            "dashboardButton": self.show_dashboard,
            "plannerButton": self.show_planner,
            "goalsButton": self.show_goals,
            "statsButton": self.show_stats,
            "musicButton": self.add_music,
            "settingsButton": self.show_settings,
            "helpButton": self.show_help,
            "exitButton": self.close,
            "addMusicButton": self.add_music,
            "previousTrackButton": self.previous_track,
            "toggleMusicButton": self.toggle_music,
            "nextTrackButton": self.next_track,
        }
        for object_name, callback in connections.items():
            button = self.findChild(QPushButton, object_name)
            if button is None:
                raise RuntimeError("dashboard.ui is missing button: " + object_name)
            button.clicked.connect(callback)

    def _date_key(self, date):
        return "%04d-%02d-%02d" % (date.year, date.month, date.day)

    def _date_selected(self, date):
        self.selected_date = date
        self._load_tasks()

    def _load_tasks(self):
        self.task_list.blockSignals(True)
        self.task_list.clear()
        key = self._date_key(self.selected_date)
        con = db_connect()
        rows = con.execute("SELECT id,title,note,priority,done FROM tasks WHERE task_date=? ORDER BY CASE priority WHEN 'ضروری' THEN 0 WHEN 'زیاد' THEN 1 WHEN 'معمولی' THEN 2 ELSE 3 END,id DESC", (key,)).fetchall()
        con.close()
        for task_id, title, note, priority, done in rows:
            text = "%s   [%s]" % (title, priority)
            if note:
                text += " — " + note
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, task_id)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            item.setCheckState(Qt.Checked if done else Qt.Unchecked)
            if done:
                item.setForeground(QColor(MUTED))
            self.task_list.addItem(item)
        self.task_list.blockSignals(False)
        self._update_stats()

    def _update_stats(self):
        con = db_connect()
        total, done = con.execute("SELECT COUNT(*),COALESCE(SUM(done),0) FROM tasks WHERE task_date=?",
                                  (self._date_key(self.selected_date),)).fetchone()
        all_total, all_done = con.execute("SELECT COUNT(*),COALESCE(SUM(done),0) FROM tasks").fetchone()
        con.close()
        self.stats_label.setText("این روز: %d برنامه | %d انجام‌شده" % (total, done))
        self.progress.setValue(int(done * 100 / total) if total else 0)
        self.day_summary.setText("کل برنامه‌های ثبت‌شده: %d    |    انجام‌شده: %d    |    باقی‌مانده: %d" %
                                 (all_total, all_done, all_total-all_done))

    def add_task(self):
        dialog = TaskDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            title, note, priority = dialog.values()
            if not title:
                QMessageBox.warning(self, "توجه", "عنوان برنامه را وارد کنید.")
                return
            con = db_connect()
            con.execute("INSERT INTO tasks(title,note,task_date,priority,created_at) VALUES(?,?,?,?,?)",
                        (title, note, self._date_key(self.selected_date), priority, datetime.now().isoformat()))
            con.commit()
            con.close()
            self._load_tasks()

    def _selected_task(self):
        item = self.task_list.currentItem()
        return item.data(Qt.UserRole) if item else None

    def edit_task(self):
        task_id = self._selected_task()
        if not task_id:
            QMessageBox.information(self, "ویرایش", "ابتدا یک برنامه را انتخاب کنید.")
            return
        con = db_connect()
        row = con.execute("SELECT title,note,priority FROM tasks WHERE id=?", (task_id,)).fetchone()
        con.close()
        dialog = TaskDialog(self, row[0], row[1], row[2])
        if dialog.exec_() == QDialog.Accepted:
            title, note, priority = dialog.values()
            if not title:
                QMessageBox.warning(self, "توجه", "عنوان برنامه نمی‌تواند خالی باشد.")
                return
            con = db_connect()
            con.execute("UPDATE tasks SET title=?,note=?,priority=? WHERE id=?", (title,note,priority,task_id))
            con.commit()
            con.close()
            self._load_tasks()

    def delete_task(self):
        task_id = self._selected_task()
        if not task_id:
            QMessageBox.information(self, "حذف", "ابتدا یک برنامه را انتخاب کنید.")
            return
        answer = QMessageBox.question(self, "تأیید حذف", "این برنامه حذف شود؟",
                                      QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes:
            con = db_connect()
            con.execute("DELETE FROM tasks WHERE id=?", (task_id,))
            con.commit()
            con.close()
            self._load_tasks()

    def _task_item_changed(self, item):
        task_id = item.data(Qt.UserRole)
        if task_id is None:
            return
        con = db_connect()
        con.execute("UPDATE tasks SET done=? WHERE id=?",
                    (1 if item.checkState() == Qt.Checked else 0, task_id))
        con.commit()
        con.close()
        self._update_stats()


    def export_pdf(self):
        dialog = PdfPageDesignerDialog(DB_PATH, self)
        dialog.exec_()

    def export_tasks_pdf(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره برنامه‌ها به صورت PDF",
            "MyPlanner_%s.pdf" % self._date_key(self.selected_date),
            "PDF files (*.pdf)")
        if not path:
            return
        con = db_connect()
        rows = con.execute(
            "SELECT title,note,priority,done FROM tasks WHERE task_date=? ORDER BY id",
            (self._date_key(self.selected_date),)).fetchall()
        con.close()
        date_text = self.selected_date.strftime("%Y/%m/%d")
        body = []
        for index, row in enumerate(rows, 1):
            title, note, priority, done = row
            status = "انجام شده" if done else "در انتظار"
            note_html = ("<br><span style='color:#666'>" + note + "</span>") if note else ""
            body.append(
                "<tr><td>%d</td><td>%s%s</td><td>%s</td><td>%s</td></tr>" %
                (index, title, note_html, priority, status))
        if not body:
            body.append("<tr><td colspan='4'>برای این روز برنامه‌ای ثبت نشده است.</td></tr>")
        html = """
        <html><head><meta charset='utf-8'>
        <style>
        body { font-family: Tahoma; direction: rtl; color:#172B43; }
        h1 { color:#173653; text-align:center; }
        .date { text-align:center; color:#8A6B2D; margin-bottom:25px; }
        table { width:100%%; border-collapse:collapse; }
        th { background:#173653; color:#F5EBD4; padding:10px; }
        td { border:1px solid #C9B77F; padding:9px; text-align:right; }
        .footer { margin-top:35px; text-align:center; color:#8A6B2D; }
        </style></head><body>
        <h1>برنامه‌ریز من | My Planner</h1>
        <div class='date'>برنامه‌های روز %s</div>
        <table><tr><th>ردیف</th><th>عنوان و یادداشت</th><th>اولویت</th><th>وضعیت</th></tr>
        %s
        </table><div class='footer'>برنامه‌ریزی امروز، ساختن فردا</div>
        </body></html>
        """ % (date_text, "".join(body))
        document = QTextDocument()
        document.setHtml(html)
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(path)
        document.print_(printer)
        QMessageBox.information(self, "خروجی PDF", "فایل PDF ذخیره شد.")

    def add_music(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "انتخاب فایل‌های موسیقی", "",
                                                "Audio files (*.mp3 *.wav *.wma *.m4a *.aac);;All files (*.*)")
        for path in paths:
            self.playlist.addMedia(QMediaContent(QUrl.fromLocalFile(path)))
        if paths:
            if self.playlist.currentIndex() < 0:
                self.playlist.setCurrentIndex(0)
                self.player.play()
            QMessageBox.information(self, "فهرست پخش", "%d آهنگ به فهرست پخش افزوده شد." % len(paths))

    def toggle_music(self):
        if self.playlist.mediaCount() == 0:
            self.add_music()
        elif self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            if self.playlist.currentIndex() < 0:
                self.playlist.setCurrentIndex(0)
            self.player.play()

    def previous_track(self):
        if self.playlist.mediaCount():
            self.playlist.previous()
            self.player.play()

    def next_track(self):
        if self.playlist.mediaCount():
            self.playlist.next()
            self.player.play()

    def _track_changed(self, media):
        index = self.playlist.currentIndex()
        if index >= 0:
            self.track_label.setText("♫   آهنگ شماره %d از %d" % (index + 1, self.playlist.mediaCount()))
        else:
            self.track_label.setText("♫   پخش‌کننده موسیقی")

    def _update_clock(self):
        now = datetime.now()
        jalali = jdatetime.datetime.now()
        persian_weekdays = {
            0: "دوشنبه", 1: "سه‌شنبه", 2: "چهارشنبه", 3: "پنجشنبه",
            4: "جمعه", 5: "شنبه", 6: "یکشنبه"
        }
        digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
        jalali_date = jalali.strftime("%Y/%m/%d").translate(digits)
        weekday = persian_weekdays[now.weekday()]
        self.digital.setText(now.strftime("%H:%M:%S").translate(digits))
        self.date_label.setText("%s  |  %s" % (jalali_date, weekday))
        QTimer.singleShot(1000, self._update_clock)

    def show_dashboard(self):
        self.statusBar().showMessage("داشبورد اصلی", 2500)

    def focus_tasks(self):
        self.task_list.setFocus()
        self.statusBar().showMessage("برنامه‌های تاریخ انتخاب‌شده", 2500)

    def show_stats(self):
        con = db_connect()
        total, done = con.execute("SELECT COUNT(*),COALESCE(SUM(done),0) FROM tasks").fetchone()
        con.close()
        QMessageBox.information(self, "آمار کلی", "مجموع برنامه‌ها: %d\nانجام‌شده: %d\nباقی‌مانده: %d" %
                                (total, done, total-done))

    def show_planner(self):
        dialog = PlannerTableDialog(DB_PATH, self)
        dialog.exec_()

    def show_goals(self):
        dialog = GoalsDialog(DB_PATH, self)
        dialog.exec_()

    def show_settings(self):
        dialog = SettingsDialog(self, self.current_theme)
        if dialog.exec_() == QDialog.Accepted:
            self._apply_theme(dialog.theme.currentText(), persist=True)
            self.statusBar().showMessage("قالب ظاهری ذخیره و اعمال شد.", 3000)

    def show_voice_reminders(self):
        dialog = VoiceReminderDialog(DB_PATH, APP_DIR, self)
        dialog.exec_()

    def _check_voice_reminders(self):
        try:
            due = due_voice_reminders(DB_PATH)
        except Exception as exc:
            self.statusBar().showMessage("خطا در بررسی یادآورهای صوتی: %s" % exc, 5000)
            return
        for reminder_id, title, audio_path in due:
            self._voice_alert_queue.append((title, audio_path))
        if due:
            self.statusBar().showMessage(
                "زمان پخش %d یادآور صوتی رسیده است." % len(due), 6000)
        if self.alert_player.state() != QMediaPlayer.PlayingState:
            self._play_next_voice_alert()

    def _play_next_voice_alert(self):
        while self._voice_alert_queue:
            title, audio_path = self._voice_alert_queue.pop(0)
            if not os.path.isfile(audio_path):
                continue
            self.alert_player.setMedia(
                QMediaContent(QUrl.fromLocalFile(audio_path)))
            self.alert_player.play()
            self.statusBar().showMessage("در حال پخش یادآور صوتی: " + title, 8000)
            return

    def _voice_alert_media_changed(self, status):
        if status == QMediaPlayer.EndOfMedia:
            self._play_next_voice_alert()

    def show_help(self):
        QMessageBox.information(self, "راهنما",
            "برای ثبت برنامه، تاریخ را از تقویم انتخاب و روی «برنامه جدید» بزنید.\n"
            "وضعیت و اطلاعات برنامه‌ها در پایگاه داده محلی ذخیره می‌شود.\n"
            "برای پخش موسیقی، فایل‌های صوتی را به فهرست پخش اضافه کنید.")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = Dashboard()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
