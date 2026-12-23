# -*- coding: utf-8 -*-
"""My Planner - Persian desktop planner.
Python 3.8 / PyQt5 5.12 compatible baseline.
"""
import os
import sys
import sqlite3
from datetime import datetime

import jdatetime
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
from ui_artwork import build_artwork_dashboard
from planner_forms import PlannerTableDialog, GoalsDialog, SettingsDialog

APP_NAME = "My Planner"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "MyPlanner")
DB_PATH = os.path.join(APP_DIR, "myplanner.db")
NAVY = "#091D35"
NAVY_LIGHT = "#123554"
GOLD = "#DDB45B"
CREAM = "#F5EBD4"
WHITE = "#F8F5EE"
MUTED = "#B8C6D5"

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
        self.month_label.setStyleSheet("font-size:17px;font-weight:bold;color:%s;" % GOLD)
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
            label.setStyleSheet("color:%s;font-weight:bold;padding:5px;" % GOLD)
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
                (GOLD if selected else NAVY_LIGHT, NAVY if selected else CREAM,
                 GOLD if selected else "#34516B", GOLD, NAVY))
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

    def _style(self):
        self.setStyleSheet("""
            QMainWindow, QWidget#root { background: %s; color: %s; }
            QFrame#panel { background: #0D2B48; border: 2px solid %s; border-radius: 17px; }
            QLabel#panelTitle { color: %s; font-size: 18px; font-weight: bold; border: 0; }
            QLabel { color: %s; }
            QPushButton { background: %s; color: %s; border: 1px solid #876D3C;
                border-radius: 9px; padding: 8px; font-size: 13px; }
            QPushButton:hover { background: %s; color: %s; }
            QLineEdit, QComboBox { background:#F5EBD4;color:#26384A;border:1px solid %s;
                border-radius:7px;padding:7px; }
            QListWidget { background: transparent; color: %s; border: 0; font-size: 14px; }
            QCheckBox { color: %s; spacing: 9px; padding: 5px; font-size: 14px; }
            QProgressBar { background: #203E59; border: 1px solid %s; border-radius: 7px;
                color: white; text-align: center; height: 18px; }
            QProgressBar::chunk { background: %s; border-radius: 6px; }
            QMessageBox { background:#F4EBD8; color:#172B43; }
            QMessageBox QLabel { color:#172B43; background:transparent; min-width:260px; }
            QMessageBox QPushButton { background:#123554; color:#F5EBD4; min-width:75px; padding:7px; }
            QDialog { background:#F4EBD8; color:#172B43; }
            QDialog QLabel { color:#172B43; }
        """ % (NAVY, WHITE, GOLD, GOLD, WHITE, NAVY_LIGHT, CREAM,
               GOLD, NAVY, GOLD, WHITE, CREAM, GOLD, GOLD))

    def _build(self):
        # Build every live widget first; the artwork skin reparents these widgets afterward.
        root_widget = QWidget()
        root_widget.setObjectName("root")
        self.setCentralWidget(root_widget)
        root = QVBoxLayout(root_widget)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        header = QFrame()
        header.setFixedHeight(78)
        header.setStyleSheet("background:#102F4D;border:2px solid %s;border-radius:16px;" % GOLD)
        h = QHBoxLayout(header)
        brand = QLabel("✦  My Planner")
        brand.setStyleSheet("font-size:29px;font-weight:bold;color:%s;border:0;" % GOLD)
        h.addWidget(brand)
        h.addStretch()
        slogan = QLabel("برنامه‌ریزی امروز، ساختن فردا")
        slogan.setStyleSheet("font-size:17px;color:%s;border:0;" % CREAM)
        h.addWidget(slogan)
        root.addWidget(header)

        body = QHBoxLayout()
        body.setSpacing(10)
        content = QWidget()
        grid = QGridLayout(content)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(10)
        grid.setColumnStretch(0, 4)
        grid.setColumnStretch(1, 3)
        grid.setColumnStretch(2, 4)

        calendar_panel = Panel("تقویم شمسی")
        self.calendar = JalaliCalendar(self._date_selected)
        calendar_panel.box.addWidget(self.calendar, 1)
        grid.addWidget(calendar_panel, 0, 0)

        clock_panel = Panel("ساعت و تاریخ")
        self.clock = AnalogClock()
        clock_panel.box.addWidget(self.clock, 1, Qt.AlignCenter)
        self.digital = QLabel("--:--:--")
        self.digital.setAlignment(Qt.AlignCenter)
        self.digital.setStyleSheet("font-size:25px;font-weight:bold;color:%s;border:1px solid %s;border-radius:10px;padding:7px;" % (GOLD, GOLD))
        self.date_label = QLabel("")
        self.date_label.setAlignment(Qt.AlignCenter)
        self.date_label.setStyleSheet("font-size:14px;color:%s;border:0;" % CREAM)
        clock_panel.box.addWidget(self.digital)
        clock_panel.box.addWidget(self.date_label)
        grid.addWidget(clock_panel, 0, 1)

        quote_panel = Panel("✦  سخن بزرگان  ✦")
        self.quote = QLabel("«کارهای بزرگ با قدم‌های کوچک و پیوسته ساخته می‌شوند.»")
        self.quote.setWordWrap(True)
        self.quote.setAlignment(Qt.AlignCenter)
        self.quote.setStyleSheet("background:#F2E6CA;color:#302719;border:6px double %s;border-radius:13px;padding:24px;font-size:20px;font-weight:bold;" % GOLD)
        self.quote_author = QLabel("— سخن روز")
        self.quote_author.setAlignment(Qt.AlignCenter)
        self.quote_author.setStyleSheet("color:%s;border:0;font-size:14px;" % CREAM)
        quote_panel.box.addWidget(self.quote, 1)
        quote_panel.box.addWidget(self.quote_author)
        grid.addWidget(quote_panel, 0, 2)

        tasks_panel = Panel("برنامه‌های روز انتخاب‌شده")
        self.task_list = QListWidget()
        self.task_list.itemChanged.connect(self._task_item_changed)
        tasks_panel.box.addWidget(self.task_list, 1)
        actions = QHBoxLayout()
        add_btn = QPushButton("＋ برنامه جدید")
        edit_btn = QPushButton("ویرایش")
        delete_btn = QPushButton("حذف")
        pdf_btn = QPushButton("خروجی PDF")
        add_btn.clicked.connect(self.add_task)
        edit_btn.clicked.connect(self.edit_task)
        delete_btn.clicked.connect(self.delete_task)
        pdf_btn.clicked.connect(self.export_pdf)
        actions.addWidget(add_btn)
        actions.addWidget(edit_btn)
        actions.addWidget(delete_btn)
        actions.addWidget(pdf_btn)
        tasks_panel.box.addLayout(actions)
        grid.addWidget(tasks_panel, 1, 0, 1, 2)

        stats_panel = Panel("آمار برنامه‌ها")
        self.stats_label = QLabel("")
        self.stats_label.setAlignment(Qt.AlignCenter)
        self.progress = QProgressBar()
        stats_panel.box.addWidget(self.stats_label)
        stats_panel.box.addWidget(self.progress)
        self.day_summary = QLabel("برای دیدن برنامه‌های هر روز، یک تاریخ را از تقویم انتخاب کنید.")
        self.day_summary.setWordWrap(True)
        self.day_summary.setAlignment(Qt.AlignCenter)
        stats_panel.box.addWidget(self.day_summary, 1)
        grid.addWidget(stats_panel, 1, 2)

        body.addWidget(content, 1)
        nav = QFrame()
        nav.setFixedWidth(170)
        nav.setStyleSheet("background:#06172B;border:2px solid %s;border-radius:16px;" % GOLD)
        nv = QVBoxLayout(nav)
        nv.setContentsMargins(9, 14, 9, 14)
        nv.setSpacing(8)
        emblem = QLabel("✦")
        emblem.setAlignment(Qt.AlignCenter)
        emblem.setStyleSheet("font-size:42px;color:%s;border:0;" % GOLD)
        nv.addWidget(emblem)
        for label, action in [
            ("⌂  داشبورد", self.show_dashboard),
            ("▦  برنامه‌ها و جدول‌ساز", self.show_planner),
            ("◎  اهداف و عادت‌ها", self.show_goals),
            ("▤  آمار و گزارش", self.show_stats),
            ("♫  موسیقی", self.add_music),
            ("⚙  تنظیمات", self.show_settings),
            ("ⓘ  راهنما", self.show_help)]:
            button = QPushButton(label)
            button.setMinimumHeight(44)
            button.clicked.connect(action)
            nv.addWidget(button)
        nv.addStretch()
        exit_button = QPushButton("⏻  خروج")
        exit_button.clicked.connect(self.close)
        nv.addWidget(exit_button)
        body.addWidget(nav)
        root.addLayout(body, 1)

        footer = QFrame()
        footer.setFixedHeight(76)
        footer.setStyleSheet("background:#102F4D;border:2px solid %s;border-radius:15px;" % GOLD)
        f = QHBoxLayout(footer)
        self.track_label = QLabel("♫   پخش‌کننده موسیقی     |     هنوز آهنگی انتخاب نشده است")
        self.track_label.setStyleSheet("font-size:14px;color:%s;border:0;" % CREAM)
        f.addWidget(self.track_label, 1)
        for label, action in [("＋ افزودن آهنگ", self.add_music),
                              ("|◀", self.previous_track),
                              ("▶ / ❚❚", self.toggle_music),
                              ("▶|", self.next_track)]:
            btn = QPushButton(label)
            btn.setMinimumWidth(66)
            btn.clicked.connect(action)
            f.addWidget(btn)
        root.addWidget(footer)

        # Apply the decorative dashboard only after all live controls exist.
        build_artwork_dashboard(self)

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
        self.digital.setText(now.strftime("%H:%M:%S"))
        self.date_label.setText("%s  |  %s" % (jalali.strftime("%Y/%m/%d"), jalali.strftime("%A")))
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
        dialog = SettingsDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.statusBar().showMessage("تنظیمات نشست جاری تأیید شد.", 3000)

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
