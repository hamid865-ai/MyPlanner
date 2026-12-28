# -*- coding: utf-8 -*-
"""Microsoft Word editor embedded in a resizable PyQt5 dialog.

Requires Microsoft Word and pywin32 on Windows. The Word document window is
hosted as a child of the preview frame so Word itself owns layout and pagination.
"""
import os
import json
import sqlite3

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QMessageBox, QInputDialog, QSizePolicy
)


class WordDocumentEditorDialog(QDialog):
    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.word = None
        self.document = None
        self.word_hwnd = None
        self._win32gui = None
        self._win32con = None
        self._word_client = None
        self.current_path = ""
        self._table_dialog = None

        self.setWindowTitle("ویرایشگر اسناد Word")
        self.resize(1250, 850)
        self.setMinimumSize(760, 560)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet("""
            QDialog { background:#F2F4F7; color:#20324B; }
            QLabel { color:#20324B; }
            QPushButton {
                background:#20324B; color:#FFFFFF; border:1px solid #B58A45;
                border-radius:7px; padding:8px 13px; font-family:Tahoma;
            }
            QPushButton:hover { background:#B58A45; color:#FFFFFF; }
            QWidget#wordPreview {
                background:#D8DEE6; border:1px solid #AAB5C2;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        title = QLabel("محیط ویرایش و پیش‌نمایش سند Word")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size:17px;font-weight:bold;color:#173653;padding:5px;")
        root.addWidget(title)

        toolbar = QHBoxLayout()
        self.open_button = QPushButton("باز کردن فایل Word")
        self.new_button = QPushButton("سند جدید")
        self.save_button = QPushButton("ذخیره")
        self.save_as_button = QPushButton("ذخیره با نام جدید")
        self.insert_table_button = QPushButton("درج جدول از جدول‌ساز")
        self.zoom_out_button = QPushButton("−")
        self.zoom_in_button = QPushButton("＋")
        self.status_label = QLabel("برای شروع، یک فایل Word باز کنید یا سند جدید بسازید.")
        self.status_label.setWordWrap(True)
        for button in (self.open_button, self.new_button, self.save_button,
                       self.save_as_button, self.insert_table_button,
                       self.zoom_out_button, self.zoom_in_button):
            toolbar.addWidget(button)
        toolbar.addWidget(self.status_label, 1)
        root.addLayout(toolbar)

        self.preview = QWidget()
        self.preview.setObjectName("wordPreview")
        self.preview.setMinimumSize(500, 350)
        self.preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        root.addWidget(self.preview, 1)

        note = QLabel(
            "ویرایش و صفحه‌بندی توسط خود Microsoft Word انجام می‌شود؛ "
            "اندازه صفحه با تغییر اندازه پنجره متناسب می‌شود و نسبت سند حفظ خواهد شد."
        )
        note.setStyleSheet("color:#64748B;padding:3px;")
        root.addWidget(note)

        self.open_button.clicked.connect(self.open_document)
        self.new_button.clicked.connect(self.new_document)
        self.save_button.clicked.connect(self.save_document)
        self.save_as_button.clicked.connect(self.save_document_as)
        self.insert_table_button.clicked.connect(self.insert_table_from_planner)
        self.zoom_in_button.clicked.connect(lambda: self.change_zoom(10))
        self.zoom_out_button.clicked.connect(lambda: self.change_zoom(-10))

        self._load_win32()
        self._show_empty_state()

    def _load_win32(self):
        if os.name != "nt":
            return
        try:
            import win32gui
            import win32con
            import win32com.client
            self._win32gui = win32gui
            self._win32con = win32con
            self._word_client = win32com.client
        except Exception:
            self._word_client = None

    def _show_empty_state(self):
        if self._word_client is None:
            self.status_label.setText(
                "برای ویرایش داخل فرم، ویندوز، Microsoft Word و مؤلفه pywin32 لازم است."
            )
        else:
            self.status_label.setText("سند Word را باز کنید یا یک سند تازه بسازید.")

    def _ensure_word(self):
        if self._word_client is None:
            raise RuntimeError(
                "ارتباط با Microsoft Word برقرار نشد. نصب بودن Word و pywin32 را بررسی کنید."
            )
        if self.word is None:
            self.word = self._word_client.DispatchEx("Word.Application")
            self.word.Visible = True
            self.word.DisplayAlerts = 0
            self.word.ScreenUpdating = True
        return self.word

    def _detach_word_window(self):
        if self.word_hwnd and self._win32gui:
            try:
                self._win32gui.SetParent(self.word_hwnd, 0)
            except Exception:
                pass
        self.word_hwnd = None

    def _host_word_window(self):
        if not self.word or not self.document:
            return
        try:
            self.word.Visible = True
            self.word.ActiveWindow.View.Type = 3  # Print Layout
            self.word.ActiveWindow.DisplayRulers = False
            self.word.ActiveWindow.DisplayGridlines = False
            self.word.ActiveWindow.View.Zoom.PageFit = 2  # best fit page in preview
            self.word_hwnd = int(self.word.ActiveWindow.Hwnd)
            parent_hwnd = int(self.preview.winId())
            style = self._win32gui.GetWindowLong(
                self.word_hwnd, self._win32con.GWL_STYLE)
            style = (style | self._win32con.WS_CHILD |
                     self._win32con.WS_VISIBLE) & ~self._win32con.WS_POPUP
            style &= ~self._win32con.WS_CAPTION
            style &= ~self._win32con.WS_THICKFRAME
            self._win32gui.SetWindowLong(
                self.word_hwnd, self._win32con.GWL_STYLE, style)
            self._win32gui.SetParent(self.word_hwnd, parent_hwnd)
            self._resize_word_window()
            self.status_label.setText(os.path.basename(self.current_path) if self.current_path
                                      else "سند جدید — تغییرات را ذخیره کنید.")
        except Exception as exc:
            self._detach_word_window()
            raise RuntimeError(
                "نمایش پنجره Word داخل فرم ممکن نشد: %s" % exc
            )

    def _resize_word_window(self):
        if not self.word_hwnd or not self._win32gui:
            return
        try:
            width = max(1, self.preview.width())
            height = max(1, self.preview.height())
            try:
                self.word.ActiveWindow.View.Zoom.PageFit = 2
            except Exception:
                pass
            self._win32gui.SetWindowPos(
                self.word_hwnd, 0, 0, 0, width, height,
                self._win32con.SWP_NOZORDER |
                self._win32con.SWP_NOACTIVATE |
                self._win32con.SWP_SHOWWINDOW
            )
        except Exception:
            pass

    def resizeEvent(self, event):
        QDialog.resizeEvent(self, event)
        QTimer.singleShot(40, self._resize_word_window)

    def open_document(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "باز کردن سند Word", "",
            "اسناد Word (*.docx *.doc);;همه فایل‌ها (*.*)")
        if not path:
            return
        try:
            self._ensure_word()
            if self.document is not None:
                self.document.Close(False)
                self.document = None
            self.document = self.word.Documents.Open(os.path.abspath(path))
            self.current_path = os.path.abspath(path)
            self._host_word_window()
        except Exception as exc:
            QMessageBox.critical(self, "خطای بازکردن Word", str(exc))

    def new_document(self):
        try:
            self._ensure_word()
            if self.document is not None:
                self.document.Close(False)
            self.document = self.word.Documents.Add()
            self.current_path = ""
            self._host_word_window()
        except Exception as exc:
            QMessageBox.critical(self, "خطای سند جدید", str(exc))

    def save_document(self):
        if self.document is None:
            QMessageBox.information(self, "ذخیره سند", "ابتدا یک سند باز یا ایجاد کنید.")
            return
        try:
            if self.current_path:
                self.document.Save()
            else:
                self.save_document_as()
                return
            self.status_label.setText("سند ذخیره شد.")
        except Exception as exc:
            QMessageBox.critical(self, "خطای ذخیره", str(exc))

    def save_document_as(self):
        if self.document is None:
            QMessageBox.information(self, "ذخیره سند", "ابتدا یک سند باز یا ایجاد کنید.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره سند Word", self.current_path or "MyPlanner_Document.docx",
            "سند Word (*.docx)")
        if not path:
            return
        if not path.lower().endswith(".docx"):
            path += ".docx"
        try:
            self.document.SaveAs2(os.path.abspath(path), FileFormat=16)
            self.current_path = os.path.abspath(path)
            self.status_label.setText("ذخیره شد: " + os.path.basename(path))
        except Exception as exc:
            QMessageBox.critical(self, "خطای ذخیره", str(exc))

    def change_zoom(self, delta):
        if self.word is None or self.document is None:
            return
        try:
            view_zoom = self.word.ActiveWindow.View.Zoom
            view_zoom.PageFit = 0
            zoom = int(view_zoom.Percentage)
            view_zoom.Percentage = max(40, min(200, zoom + delta))
        except Exception:
            pass

    def insert_table_from_planner(self):
        if self.document is None:
            QMessageBox.information(self, "درج جدول", "ابتدا یک سند Word باز یا ایجاد کنید.")
            return
        from planner_forms import PlannerTableDialog
        from PyQt5.QtWidgets import QInputDialog

        try:
            dialog = PlannerTableDialog(self.db_path, self)
            dialog.exec_()
            con = sqlite3.connect(self.db_path)
            records = con.execute(
                "SELECT id,title,horizontal_headers,vertical_headers,cell_data "
                "FROM planner_tables ORDER BY updated_at DESC,id DESC"
            ).fetchall()
            con.close()
            if not records:
                QMessageBox.information(
                    self, "جدول‌ساز", "ابتدا جدول را در فرم جدول‌ساز ذخیره کنید.")
                return
            labels = [row[1] for row in records]
            selected, ok = QInputDialog.getItem(
                self, "انتخاب جدول", "جدول ذخیره‌شده برای درج در Word:", labels, 0, False)
            if not ok:
                return
            record = records[labels.index(selected)]
            self._insert_saved_table(record)
            self.status_label.setText("جدول «%s» به سند افزوده شد." % record[1])
        except Exception as exc:
            QMessageBox.critical(self, "خطای درج جدول", str(exc))

    def _insert_saved_table(self, record):
        table_id, title, raw_cols, raw_rows, raw_data = record
        columns = json.loads(raw_cols or "[]")
        rows = json.loads(raw_rows or "[]")
        cells = json.loads(raw_data or "{}")
        if not columns or not rows:
            raise ValueError("ساختار جدول انتخاب‌شده خالی است.")
        word_range = self.document.Content
        word_range.Collapse(0)  # wdCollapseEnd
        table = self.document.Tables.Add(word_range, len(rows) + 1,
                                         len(columns) + 1)
        try:
            table.TableDirection = 1  # right-to-left
        except Exception:
            pass
        table.Borders.Enable = True
        table.Range.Font.Name = "Tahoma"
        table.Range.Font.Size = 9
        table.Range.ParagraphFormat.Alignment = 2
        table.Cell(1, 1).Range.Text = title
        for col_index, heading in enumerate(columns, 2):
            table.Cell(1, col_index).Range.Text = str(heading)
        for row_index, heading in enumerate(rows, 2):
            table.Cell(row_index, 1).Range.Text = str(heading)
        for key, value in cells.items():
            try:
                row, col = [int(part) for part in key.split(":")]
                if row < len(rows) and col < len(columns):
                    table.Cell(row + 2, col + 2).Range.Text = str(value)
            except Exception:
                continue
        for cell in table.Rows(1).Cells:
            cell.Range.Font.Bold = True
            cell.Shading.BackgroundPatternColor = 15132390
        table.AutoFitBehavior(2)  # fit to window
        end_range = self.document.Content
        end_range.Collapse(0)
        end_range.InsertParagraphAfter()

    def closeEvent(self, event):
        try:
            if self.document is not None:
                answer = QMessageBox.question(
                    self, "بستن ویرایشگر",
                    "سند Word بسته شود؟ تغییرات ذخیره‌نشده ممکن است از بین بروند.",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
                if answer != QMessageBox.Yes:
                    event.ignore()
                    return
                self.document.Close(False)
                self.document = None
            self._detach_word_window()
            if self.word is not None:
                self.word.Quit()
                self.word = None
        except Exception:
            pass
        event.accept()
