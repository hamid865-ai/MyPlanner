# -*- coding: utf-8 -*-
"""Voice reminders for My Planner (PyQt5 / Python 3.8 compatible)."""
import os
import shutil
import uuid
import sqlite3
from datetime import datetime

from PyQt5.QtCore import Qt, QUrl, QTime
from PyQt5.QtMultimedia import (
    QAudioRecorder, QAudioEncoderSettings, QMediaPlayer, QMediaContent
)
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QLineEdit, QTimeEdit, QComboBox,
    QFileDialog, QMessageBox, QCheckBox
)


def ensure_reminder_table(db_path):
    con = sqlite3.connect(db_path)
    con.execute("""CREATE TABLE IF NOT EXISTS voice_reminders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        reminder_time TEXT NOT NULL,
        repeat_rule TEXT NOT NULL DEFAULT '*',
        audio_path TEXT NOT NULL,
        enabled INTEGER NOT NULL DEFAULT 1,
        last_fired TEXT DEFAULT ''
    )""")
    con.commit()
    con.close()


def due_voice_reminders(db_path, now=None):
    """Return reminders due in this minute and mark them fired for today's date."""
    now = now or datetime.now()
    today = now.strftime("%Y-%m-%d")
    minute = now.strftime("%H:%M")
    con = sqlite3.connect(db_path)
    rows = con.execute(
        "SELECT id,title,reminder_time,repeat_rule,audio_path,last_fired "
        "FROM voice_reminders WHERE enabled=1 AND reminder_time=?",
        (minute,)
    ).fetchall()
    due = []
    weekday = now.weekday()
    for reminder_id, title, reminder_time, rule, audio_path, last_fired in rows:
        matches = (rule == "*" or
                   (rule == "weekdays" and weekday < 5) or
                   (rule == "weekends" and weekday >= 5) or
                   (rule.isdigit() and int(rule) == weekday))
        if matches and last_fired != today and os.path.isfile(audio_path):
            due.append((reminder_id, title, audio_path))
            con.execute(
                "UPDATE voice_reminders SET last_fired=? WHERE id=?",
                (today, reminder_id)
            )
    con.commit()
    con.close()
    return due


class VoiceReminderDialog(QDialog):
    def __init__(self, db_path, app_dir, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.audio_dir = os.path.join(app_dir, "voice_reminders")
        if not os.path.isdir(self.audio_dir):
            os.makedirs(self.audio_dir)
        self.audio_path = ""
        self.recorder = QAudioRecorder(self)
        self.preview_player = QMediaPlayer(self)
        self.recorder.stateChanged.connect(self._record_state_changed)
        self.recorder.error.connect(self._record_error)
        self.setWindowTitle("یادآور صوتی")
        self.setMinimumSize(570, 520)
        self.setLayoutDirection(Qt.RightToLeft)

        root = QVBoxLayout(self)
        root.addWidget(QLabel("هشدارهای صوتی ذخیره‌شده"))
        self.items = QListWidget()
        self.items.currentItemChanged.connect(self._select_item)
        root.addWidget(self.items, 1)

        form = QFormLayout()
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("مثلاً زمان استراحت یا شروع مطالعه")
        self.time_edit = QTimeEdit(QTime(8, 0))
        self.time_edit.setDisplayFormat("HH:mm")
        self.repeat_combo = QComboBox()
        self.repeat_combo.addItem("هر روز", "*")
        self.repeat_combo.addItem("روزهای کاری (شنبه تا چهارشنبه)", "weekdays")
        self.repeat_combo.addItem("پنجشنبه و جمعه", "weekends")
        weekdays = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
        for index, name in enumerate(weekdays):
            self.repeat_combo.addItem("هر " + name, str(index))
        self.enabled_check = QCheckBox("این هشدار فعال باشد")
        self.enabled_check.setChecked(True)
        form.addRow("عنوان هشدار:", self.title_edit)
        form.addRow("ساعت پخش:", self.time_edit)
        form.addRow("تکرار:", self.repeat_combo)
        form.addRow("", self.enabled_check)
        root.addLayout(form)

        audio_row = QHBoxLayout()
        self.audio_label = QLabel("هنوز پیام صوتی انتخاب نشده است")
        self.audio_label.setWordWrap(True)
        self.record_button = QPushButton("● شروع ضبط")
        self.browse_button = QPushButton("انتخاب فایل صوتی")
        self.test_button = QPushButton("▶ پخش آزمایشی")
        audio_row.addWidget(self.audio_label, 1)
        audio_row.addWidget(self.record_button)
        audio_row.addWidget(self.browse_button)
        audio_row.addWidget(self.test_button)
        root.addLayout(audio_row)

        actions = QHBoxLayout()
        self.save_button = QPushButton("ذخیره هشدار")
        self.new_button = QPushButton("هشدار جدید")
        self.delete_button = QPushButton("حذف انتخاب‌شده")
        close_button = QPushButton("بستن")
        actions.addWidget(self.save_button)
        actions.addWidget(self.new_button)
        actions.addWidget(self.delete_button)
        actions.addWidget(close_button)
        root.addLayout(actions)

        self.record_button.clicked.connect(self.toggle_recording)
        self.browse_button.clicked.connect(self.choose_audio)
        self.test_button.clicked.connect(self.preview_audio)
        self.save_button.clicked.connect(self.save_reminder)
        self.new_button.clicked.connect(self.clear_form)
        self.delete_button.clicked.connect(self.delete_reminder)
        close_button.clicked.connect(self.accept)
        self._style()
        self.reload_items()

    def _style(self):
        self.setStyleSheet("""
            QDialog { background:#F4F1E9; color:#20324B; }
            QLabel { color:#20324B; background:transparent; }
            QLineEdit,QTimeEdit,QComboBox,QListWidget {
                background:#FFFFFF; color:#20324B; border:1px solid #B58A45;
                border-radius:6px; padding:6px;
            }
            QPushButton { background:#20324B; color:#FFFFFF; border:1px solid #B58A45;
                border-radius:7px; padding:7px 10px; }
            QPushButton:hover { background:#B58A45; color:#FFFFFF; }
            QCheckBox { color:#20324B; }
        """)

    def reload_items(self, select_id=None):
        self.items.clear()
        con = sqlite3.connect(self.db_path)
        rows = con.execute(
            "SELECT id,title,reminder_time,repeat_rule,enabled FROM voice_reminders ORDER BY reminder_time,id"
        ).fetchall()
        con.close()
        selected = None
        for reminder_id, title, clock, rule, enabled in rows:
            repeat_text = self._rule_label(rule)
            label = "%s  |  %s  |  %s%s" % (
                clock, title, repeat_text, "" if enabled else "  (غیرفعال)")
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, reminder_id)
            self.items.addItem(item)
            if reminder_id == select_id:
                selected = item
        if selected:
            self.items.setCurrentItem(selected)

    def _rule_label(self, rule):
        if rule == "*":
            return "هر روز"
        if rule == "weekdays":
            return "روزهای کاری"
        if rule == "weekends":
            return "پنجشنبه و جمعه"
        names = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
        return "هر " + names[int(rule)] if rule.isdigit() and int(rule) < 7 else rule

    def _selected_id(self):
        item = self.items.currentItem()
        return item.data(Qt.UserRole) if item else None

    def _select_item(self, current, previous):
        if current is None:
            return
        con = sqlite3.connect(self.db_path)
        row = con.execute(
            "SELECT title,reminder_time,repeat_rule,audio_path,enabled "
            "FROM voice_reminders WHERE id=?", (current.data(Qt.UserRole),)
        ).fetchone()
        con.close()
        if not row:
            return
        title, clock, rule, audio_path, enabled = row
        self.title_edit.setText(title)
        self.time_edit.setTime(QTime.fromString(clock, "HH:mm"))
        index = self.repeat_combo.findData(rule)
        self.repeat_combo.setCurrentIndex(max(0, index))
        self.audio_path = audio_path
        self.audio_label.setText(os.path.basename(audio_path))
        self.enabled_check.setChecked(bool(enabled))

    def clear_form(self):
        self.items.clearSelection()
        self.title_edit.clear()
        self.time_edit.setTime(QTime(8, 0))
        self.repeat_combo.setCurrentIndex(0)
        self.audio_path = ""
        self.audio_label.setText("هنوز پیام صوتی انتخاب نشده است")
        self.enabled_check.setChecked(True)
        self.title_edit.setFocus()

    def _copy_audio(self, source):
        extension = os.path.splitext(source)[1].lower() or ".wav"
        destination = os.path.join(self.audio_dir, uuid.uuid4().hex + extension)
        shutil.copy2(source, destination)
        self.audio_path = destination
        self.audio_label.setText(os.path.basename(destination))

    def choose_audio(self):
        source, _ = QFileDialog.getOpenFileName(
            self, "انتخاب پیام صوتی", "",
            "فایل صوتی (*.wav *.mp3 *.wma *.m4a *.aac);;همه فایل‌ها (*.*)")
        if source:
            try:
                self._copy_audio(source)
            except Exception as exc:
                QMessageBox.critical(self, "خطا", "کپی فایل صوتی انجام نشد:\n%s" % exc)

    def toggle_recording(self):
        if self.recorder.state() == QAudioRecorder.RecordingState:
            self.recorder.stop()
            self.record_button.setText("● شروع ضبط")
            return
        if self.recorder.state() == QAudioRecorder.StoppedState:
            path = os.path.join(self.audio_dir, "recording_" + uuid.uuid4().hex + ".wav")
            settings = QAudioEncoderSettings()
            settings.setCodec("audio/pcm")
            settings.setSampleRate(44100)
            settings.setChannelCount(1)
            settings.setSampleSize(16)
            self.recorder.setEncodingSettings(settings, QVideoEncoderSettings(), "wav") if False else None
            self.recorder.setAudioSettings(settings)
            self.recorder.setContainerFormat("wav")
            self.recorder.setOutputLocation(QUrl.fromLocalFile(path))
            self.recorder.record()
            self._pending_recording = path
            self.record_button.setText("■ توقف ضبط")

    def _record_state_changed(self, state):
        if state == QAudioRecorder.StoppedState:
            self.record_button.setText("● شروع ضبط")
            path = getattr(self, "_pending_recording", "")
            if path and os.path.isfile(path) and os.path.getsize(path) > 44:
                self.audio_path = path
                self.audio_label.setText(os.path.basename(path))
                QMessageBox.information(self, "ضبط پیام", "پیام صوتی ضبط و ذخیره شد.")
            elif path:
                QMessageBox.warning(self, "ضبط پیام", "ضبط انجام نشد. دسترسی میکروفون و دستگاه ورودی را بررسی کنید.")
            self._pending_recording = ""

    def _record_error(self, error):
        if error:
            QMessageBox.warning(self, "خطای ضبط", self.recorder.errorString())

    def preview_audio(self):
        if not self.audio_path or not os.path.isfile(self.audio_path):
            QMessageBox.information(self, "پخش آزمایشی", "ابتدا یک پیام ضبط یا انتخاب کنید.")
            return
        self.preview_player.setMedia(QMediaContent(QUrl.fromLocalFile(self.audio_path)))
        self.preview_player.play()

    def save_reminder(self):
        if self.recorder.state() == QAudioRecorder.RecordingState:
            QMessageBox.information(self, "ضبط پیام", "ابتدا ضبط را متوقف کنید.")
            return
        title = self.title_edit.text().strip() or "یادآور صوتی"
        if not self.audio_path or not os.path.isfile(self.audio_path):
            QMessageBox.warning(self, "پیام صوتی", "ابتدا پیام صوتی را ضبط یا از فایل‌ها انتخاب کنید.")
            return
        reminder_id = self._selected_id()
        values = (title, self.time_edit.time().toString("HH:mm"),
                  self.repeat_combo.currentData(), self.audio_path,
                  1 if self.enabled_check.isChecked() else 0)
        con = sqlite3.connect(self.db_path)
        if reminder_id:
            con.execute(
                "UPDATE voice_reminders SET title=?,reminder_time=?,repeat_rule=?,audio_path=?,enabled=?,last_fired='' WHERE id=?",
                values + (reminder_id,))
        else:
            cur = con.execute(
                "INSERT INTO voice_reminders(title,reminder_time,repeat_rule,audio_path,enabled) VALUES(?,?,?,?,?)",
                values)
            reminder_id = cur.lastrowid
        con.commit()
        con.close()
        self.reload_items(reminder_id)
        QMessageBox.information(self, "یادآور صوتی", "هشدار صوتی ذخیره شد.")

    def delete_reminder(self):
        reminder_id = self._selected_id()
        if not reminder_id:
            QMessageBox.information(self, "حذف هشدار", "ابتدا یک هشدار را انتخاب کنید.")
            return
        answer = QMessageBox.question(
            self, "تأیید حذف", "این هشدار صوتی حذف شود؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes:
            con = sqlite3.connect(self.db_path)
            con.execute("DELETE FROM voice_reminders WHERE id=?", (reminder_id,))
            con.commit()
            con.close()
            self.clear_form()
            self.reload_items()
