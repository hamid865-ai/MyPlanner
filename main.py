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
from table_visual_editor import VisualTableEditorDialog
from voice_reminders import VoiceReminderDialog, ensure_reminder_table, due_voice_reminders
from word_editor import WordDocumentEditorDialog

APP_NAME = "My Planner"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "MyPlanner")
DB_PATH = os.path.join(APP_DIR, "myplanner.db")
NAVY = "#20324B"
NAVY_LIGHT = "#EAF0F5"
GOLD = "#B58A45"
CREAM = "#F4F1E9"
WHITE = "#FFFFFF"
MUTED = "#8290A2"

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
            label.setStyleSheet("color:#718096;font-weight:bold;padding:5px;font-size:10px;")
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
                (GOLD if selected else "#EEF2F6", NAVY if selected else "#34465D",
                 GOLD if selected else "#DCE3EA", "#DCE9E8", NAVY))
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
        self._style()
        self._build()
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
        self.setStyleSheet("""
            QMainWindow, QWidget#root { background: #F2F4F7; color: #26364A; }
            QLabel { color: #26364A; font-family: Tahoma; }
            QPushButton {
                background: #EDF1F5; color: #26364A;
                border: 1px solid #D7DEE7; border-radius: 9px;
                padding: 8px 12px; font-family: Tahoma; font-size: 12px;
            }
            QPushButton:hover { background: #DCE9E8; color: #203D4B; border-color: #7FA9A2; }
            QLineEdit, QComboBox {
                background: #FFFFFF; color: #26364A; border: 1px solid #D5DDE6;
                border-radius: 7px; padding: 7px;
            }
            QListWidget { background: #F8FAFC; color: #26364A; border: 1px solid #E0E6ED; font-size: 13px; }
            QCheckBox { color: #26364A; spacing: 9px; padding: 5px; font-size: 13px; }
            QProgressBar { background: #E8EDF2; border: 1px solid #D6DEE7; border-radius: 7px;
                color: #26364A; text-align: center; height: 18px; }
            QProgressBar::chunk { background: #6D9E96; border-radius: 6px; }
            QMessageBox, QMessageBox QWidget, QDialog { background-color: #F7F5F0; color: #26364A; }
            QMessageBox QLabel, QMessageBox QLabel#qt_msgbox_label,
            QMessageBox QLabel#qt_msgboxex_icon, QDialog QLabel {
                color: #26364A; background-color: transparent; min-width: 240px;
            }
            QMessageBox QPushButton, QDialog QPushButton {
                background-color: #20324B; color: #FFFFFF; min-width: 75px; padding: 7px;
            }
        """)
    
    def _build(self):
        # The complete dashboard layout is editable in dashboard.ui with Qt Designer.
        # Python creates only the custom live widgets and connects the existing logic.
        ui_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.ui")
        if not os.path.isfile(ui_path):
            raise RuntimeError("dashboard.ui was not found: " + ui_path)
        uic.loadUi(ui_path, self)
        # Keep the lower dashboard action buttons legible on dark cards.
        for panel_name in ("footerPanel", "tasksPanel", "statsPanel"):
            panel = self.findChild(QFrame, panel_name)
            if panel is not None:
                panel.setStyleSheet(
                    "QPushButton { background:#354B63; color:#FFFFFF; "
                    "border:1px solid #B58A45; border-radius:9px; padding:8px 12px; }"
                    "QPushButton:hover { background:#B58A45; color:#FFFFFF; }"
                )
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

        # Force readable white text on every label inside the statistics card.
        stats_panel = self.findChild(QFrame, "statsPanel")
        if stats_panel is not None:
            stats_panel.setStyleSheet(
                "QFrame#statsPanel { background:#173653; border:2px solid #DDB45B; border-radius:17px; }"
                "QFrame#statsPanel QLabel { color:#FFFFFF; background:transparent; }"
                "QFrame#statsPanel QProgressBar { color:#FFFFFF; background:#263B52; "
                "border:1px solid #DDB45B; border-radius:6px; text-align:center; }"
                "QFrame#statsPanel QProgressBar::chunk { background:#6D9E96; border-radius:5px; }"
            )
        if stats_panel is not None:
            # Apply the text color directly to every label in the card. This
            # overrides old Designer-level label colors that could reappear
            # after the UI is reloaded or a stylesheet is refreshed.
            for stats_widget in stats_panel.findChildren(QLabel):
                stats_widget.setStyleSheet(
                    "QLabel { color: #FFFFFF; background: transparent; "
                    "font-weight: bold; }"
                )
                stats_widget.setAutoFillBackground(False)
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
        self.voice_reminder_button.setStyleSheet(
            "QPushButton { background:#354B63; color:#FFFFFF; "
            "border:1px solid #B58A45; border-radius:9px; padding:8px 12px; }"
            "QPushButton:hover { background:#B58A45; color:#FFFFFF; }"
        )
        if nav_layout is not None:
            nav_layout.insertWidget(3, self.voice_reminder_button)

        # Dedicated visual editor for the existing planner-table database.
        self.visual_table_editor_button = QPushButton("▦  ویرایشگر بصری جدول")
        self.visual_table_editor_button.setObjectName("visualTableEditorButton")
        self.visual_table_editor_button.setMinimumHeight(42)
        self.visual_table_editor_button.clicked.connect(self.show_visual_table_editor)
        self.visual_table_editor_button.setStyleSheet(
            "QPushButton { background:#354B63; color:#FFFFFF; "
            "border:1px solid #B58A45; border-radius:9px; padding:8px 12px; }"
            "QPushButton:hover { background:#B58A45; color:#FFFFFF; }"
        )
        if nav_layout is not None:
            nav_layout.insertWidget(4, self.visual_table_editor_button)

        # Native Microsoft Word editor with responsive in-form document preview.
        self.word_editor_button = QPushButton("▤  ویرایشگر اسناد Word")
        self.word_editor_button.setObjectName("wordEditorButton")
        self.word_editor_button.setMinimumHeight(42)
        self.word_editor_button.clicked.connect(self.show_word_editor)
        self.word_editor_button.setStyleSheet(
            "QPushButton { background:#354B63; color:#FFFFFF; "
            "border:1px solid #B58A45; border-radius:9px; padding:8px 12px; }"
            "QPushButton:hover { background:#B58A45; color:#FFFFFF; }"
        )
        if nav_layout is not None:
            nav_layout.insertWidget(5, self.word_editor_button)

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

    def show_visual_table_editor(self):
        dialog = VisualTableEditorDialog(DB_PATH, self)
        dialog.exec_()

    def show_word_editor(self):
        dialog = WordDocumentEditorDialog(DB_PATH, self)
        dialog.exec_()

    def show_goals(self):
        dialog = GoalsDialog(DB_PATH, self)
        dialog.exec_()

    def show_settings(self):
        dialog = SettingsDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.statusBar().showMessage("تنظیمات نشست جاری تأیید شد.", 3000)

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
