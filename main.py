# -*- coding: utf-8 -*-
"""My Planner - initial Persian desktop dashboard.
Target: Python 3.8 + PyQt5; Windows 7 SP1 64-bit baseline.
"""
import os
import sys
import sqlite3
from datetime import datetime

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QPainter, QPen, QFont
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QFrame,
    QVBoxLayout, QHBoxLayout, QGridLayout, QListWidget, QCheckBox,
    QProgressBar, QMessageBox, QSizePolicy
)

APP_NAME = "My Planner"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "MyPlanner")
DB_PATH = os.path.join(APP_DIR, "myplanner.db")
NAVY = "#091D35"
NAVY_LIGHT = "#123554"
GOLD = "#DDB45B"
CREAM = "#F5EBD4"
WHITE = "#F8F5EE"

os.makedirs(APP_DIR, exist_ok=True)


def db_connect():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    )""")
    con.commit()
    return con


class AnalogClock(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(170, 170)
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
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(14, 12, 14, 14)
        self.layout.setSpacing(9)
        heading = QLabel(title)
        heading.setAlignment(Qt.AlignCenter)
        heading.setObjectName("panelTitle")
        self.layout.addWidget(heading)


class Dashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1500, 900)
        self.setMinimumSize(1100, 700)
        self.setStyleSheet("""
            QMainWindow, QWidget#root { background: %s; color: %s; }
            QFrame#panel { background: rgba(13,43,72,245); border: 2px solid %s; border-radius: 17px; }
            QLabel#panelTitle { color: %s; font-size: 18px; font-weight: bold; border: 0; }
            QLabel { color: %s; }
            QPushButton { background: %s; color: %s; border: 1px solid #876D3C;
                border-radius: 9px; padding: 10px; font-size: 14px; }
            QPushButton:hover { background: %s; color: %s; }
            QListWidget { background: transparent; color: %s; border: 0; font-size: 15px; }
            QCheckBox { color: %s; spacing: 9px; padding: 6px; font-size: 15px; }
            QProgressBar { background: #203E59; border: 1px solid %s; border-radius: 7px;
                color: white; text-align: center; height: 18px; }
            QProgressBar::chunk { background: %s; border-radius: 6px; }
        """ % (NAVY, WHITE, GOLD, GOLD, WHITE, NAVY_LIGHT, CREAM,
               GOLD, NAVY, WHITE, CREAM, GOLD, GOLD))
        self._build()
        self._update_clock()

    def _build(self):
        root_widget = QWidget()
        root_widget.setObjectName("root")
        self.setCentralWidget(root_widget)
        root = QVBoxLayout(root_widget)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        header = QFrame()
        header.setFixedHeight(82)
        header.setStyleSheet("background:#102F4D;border:2px solid %s;border-radius:16px;" % GOLD)
        h = QHBoxLayout(header)
        brand = QLabel("✦  My Planner")
        brand.setStyleSheet("font-size:30px;font-weight:bold;color:%s;border:0;" % GOLD)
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

        calendar_panel = Panel("تقویم")
        calendar_hint = QLabel("تقویم شمسی در مرحله بعد به این بخش متصل می‌شود")
        calendar_hint.setWordWrap(True)
        calendar_hint.setAlignment(Qt.AlignCenter)
        calendar_hint.setStyleSheet("background:#F2E6CA;color:#28384A;border:5px double %s;border-radius:12px;padding:24px;font-size:16px;" % GOLD)
        calendar_panel.layout.addWidget(calendar_hint, 1)
        grid.addWidget(calendar_panel, 0, 0)

        clock_panel = Panel("ساعت و تاریخ")
        self.clock = AnalogClock()
        clock_panel.layout.addWidget(self.clock, 1, Qt.AlignCenter)
        self.digital = QLabel("--:--:--")
        self.digital.setAlignment(Qt.AlignCenter)
        self.digital.setStyleSheet("font-size:25px;font-weight:bold;color:%s;border:1px solid %s;border-radius:10px;padding:7px;" % (GOLD, GOLD))
        self.date_label = QLabel("")
        self.date_label.setAlignment(Qt.AlignCenter)
        self.date_label.setStyleSheet("font-size:14px;color:%s;border:0;" % CREAM)
        clock_panel.layout.addWidget(self.digital)
        clock_panel.layout.addWidget(self.date_label)
        grid.addWidget(clock_panel, 0, 1)

        quote_panel = Panel("✦  سخن بزرگان  ✦")
        quote = QLabel("«کارهای بزرگ با قدم‌های کوچک و پیوسته ساخته می‌شوند.»")
        quote.setWordWrap(True)
        quote.setAlignment(Qt.AlignCenter)
        quote.setStyleSheet("background:#F2E6CA;color:#302719;border:6px double %s;border-radius:13px;padding:24px;font-size:21px;font-weight:bold;" % GOLD)
        author = QLabel("— سخن روز")
        author.setAlignment(Qt.AlignCenter)
        author.setStyleSheet("color:%s;border:0;font-size:14px;" % CREAM)
        quote_panel.layout.addWidget(quote, 1)
        quote_panel.layout.addWidget(author)
        grid.addWidget(quote_panel, 0, 2)

        tasks_panel = Panel("برنامه‌های امروز")
        self.task_list = QListWidget()
        tasks_panel.layout.addWidget(self.task_list)
        add_row = QHBoxLayout()
        self.task_input = QLabel("برای افزودن برنامه از دکمه زیر استفاده کنید")
        self.task_input.setStyleSheet("color:%s;border:0;" % CREAM)
        add_button = QPushButton("＋ افزودن برنامه نمونه")
        add_button.clicked.connect(self.add_sample_task)
        add_row.addWidget(self.task_input, 1)
        add_row.addWidget(add_button)
        tasks_panel.layout.addLayout(add_row)
        grid.addWidget(tasks_panel, 1, 0, 1, 2)

        stats_panel = Panel("آمار و گزارش")
        self.stats_label = QLabel("برنامه‌ها: ۰   |   انجام‌شده: ۰")
        self.stats_label.setAlignment(Qt.AlignCenter)
        self.progress = QProgressBar()
        self.progress.setValue(0)
        stats_panel.layout.addWidget(self.stats_label)
        stats_panel.layout.addWidget(self.progress)
        grid.addWidget(stats_panel, 1, 2)

        body.addWidget(content, 1)

        nav = QFrame()
        nav.setFixedWidth(190)
        nav.setStyleSheet("background:#06172B;border:2px solid %s;border-radius:16px;" % GOLD)
        nv = QVBoxLayout(nav)
        nv.setContentsMargins(10, 14, 10, 14)
        nv.setSpacing(8)
        emblem = QLabel("✦")
        emblem.setAlignment(Qt.AlignCenter)
        emblem.setStyleSheet("font-size:42px;color:%s;border:0;" % GOLD)
        nv.addWidget(emblem)
        for label in ["⌂  داشبورد", "▦  برنامه‌ها", "◎  اهداف و عادت‌ها",
                      "▤  آمار و گزارش", "♫  موسیقی", "⚙  تنظیمات", "ⓘ  راهنما"]:
            button = QPushButton(label)
            button.setMinimumHeight(48)
            nv.addWidget(button)
        nv.addStretch()
        exit_button = QPushButton("⏻  خروج")
        exit_button.clicked.connect(self.close)
        nv.addWidget(exit_button)
        body.addWidget(nav)
        root.addLayout(body, 1)

        footer = QFrame()
        footer.setFixedHeight(86)
        footer.setStyleSheet("background:#102F4D;border:2px solid %s;border-radius:15px;" % GOLD)
        f = QHBoxLayout(footer)
        track = QLabel("♫   پخش‌کننده موسیقی     |     هنوز آهنگی انتخاب نشده است")
        track.setStyleSheet("font-size:15px;color:%s;border:0;" % CREAM)
        f.addWidget(track, 1)
        for label in ["|◀", "▶", "▶|", "فهرست پخش"]:
            btn = QPushButton(label)
            btn.setMinimumWidth(58)
            f.addWidget(btn)
        root.addWidget(footer)
        self._load_tasks()

    def _load_tasks(self):
        self.task_list.clear()
        con = db_connect()
        rows = con.execute("SELECT id,title,done FROM tasks ORDER BY id DESC").fetchall()
        con.close()
        for task_id, title, done in rows:
            item = QCheckBox(title)
            item.setChecked(bool(done))
            item.stateChanged.connect(lambda state, tid=task_id: self._set_done(tid, state))
            self.task_list.addItem("")
            self.task_list.setItemWidget(self.task_list.item(self.task_list.count()-1), item)
        self._update_stats()

    def _set_done(self, task_id, state):
        con = db_connect()
        con.execute("UPDATE tasks SET done=? WHERE id=?", (1 if state else 0, task_id))
        con.commit()
        con.close()
        self._update_stats()

    def _update_stats(self):
        con = db_connect()
        total, done = con.execute("SELECT COUNT(*), COALESCE(SUM(done),0) FROM tasks").fetchone()
        con.close()
        self.stats_label.setText("برنامه‌ها: %d   |   انجام‌شده: %d   |   باقی‌مانده: %d" % (total, done, total-done))
        self.progress.setValue(int(done * 100 / total) if total else 0)

    def add_sample_task(self):
        title = "برنامه جدید %s" % datetime.now().strftime("%H:%M")
        con = db_connect()
        con.execute("INSERT INTO tasks(title,created_at) VALUES(?,?)",
                    (title, datetime.now().isoformat()))
        con.commit()
        con.close()
        self._load_tasks()

    def _update_clock(self):
        now = datetime.now()
        self.digital.setText(now.strftime("%H:%M:%S"))
        self.date_label.setText(now.strftime("%Y/%m/%d  |  %A"))
        QTimer.singleShot(1000, self._update_clock)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = Dashboard()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
