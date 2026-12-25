# -*- coding: utf-8 -*-
"""Visual table editor for My Planner (Python 3.8 / PyQt5 5.12)."""
import json
import sqlite3
import html

from PyQt5.QtCore import Qt
from planner_forms import ensure_form_tables
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QSplitter, QGroupBox, QSpinBox, QComboBox, QLineEdit, QTextBrowser,
    QColorDialog, QFontDialog, QMessageBox, QInputDialog, QAbstractItemView
)

STYLE = """
QDialog { background:#F2F4F7; color:#20324B; }
QGroupBox { background:#FFFFFF; border:1px solid #D5DDE6; border-radius:9px;
 margin-top:10px; padding:10px; font-weight:bold; }
QGroupBox::title { subcontrol-origin:margin; right:12px; padding:0 5px; color:#20324B; }
QLabel { color:#26364A; }
QLineEdit,QSpinBox,QComboBox { background:#FFFFFF; color:#20324B;
 border:1px solid #C8D2DE; border-radius:5px; padding:6px; }
QPushButton { background:#20324B; color:#FFFFFF; border:1px solid #B58A45;
 border-radius:7px; padding:7px 11px; }
QPushButton:hover { background:#B58A45; color:#FFFFFF; }
QTableWidget { background:#FFFFFF; color:#172B43; gridline-color:#222222;
 border:1px solid #B58A45; selection-background-color:#DCE8F1; }
QHeaderView::section { background:#20324B; color:#FFFFFF; padding:7px;
 border:1px solid #B58A45; font-weight:bold; }
"""

class VisualTableEditorDialog(QDialog):
    """Visual editor: drag/reorder, resize, cell formatting, and live preview."""
    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.current_table_id = None
        self.setWindowTitle("ویرایشگر بصری جدول‌ساز | My Planner")
        self.resize(1420, 850)
        self.setMinimumSize(1050, 680)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(STYLE)
        ensure_form_tables(self.db_path)
        self._ensure_style_table()

        root = QVBoxLayout(self)
        heading = QLabel("ویرایشگر بصری و حرفه‌ای جدول")
        heading.setAlignment(Qt.AlignCenter)
        heading.setStyleSheet("font-size:18px;font-weight:bold;color:#B58A45;padding:5px;")
        root.addWidget(heading)

        split = QSplitter(Qt.Horizontal)
        root.addWidget(split, 1)

        editor_side = QWidget()
        editor_layout = QVBoxLayout(editor_side)
        toolbar = QHBoxLayout()
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("عنوان جدول")
        self.title_edit.textChanged.connect(self.update_preview)
        toolbar.addWidget(QLabel("عنوان:"))
        toolbar.addWidget(self.title_edit, 1)
        load_btn = QPushButton("بارگذاری جدول")
        load_btn.clicked.connect(self.load_table)
        save_btn = QPushButton("ذخیره تغییرات")
        save_btn.clicked.connect(self.save_table)
        toolbar.addWidget(load_btn)
        toolbar.addWidget(save_btn)
        editor_layout.addLayout(toolbar)

        actions = QHBoxLayout()
        for caption, callback in (
            ("＋ سطر", self.add_row), ("− سطر", self.remove_row),
            ("＋ ستون", self.add_column), ("− ستون", self.remove_column),
            ("↕ جابه‌جایی سطرها", self.toggle_row_move),
            ("↔ جابه‌جایی ستون‌ها", self.toggle_column_move),
        ):
            btn = QPushButton(caption)
            btn.clicked.connect(callback)
            actions.addWidget(btn)
        editor_layout.addLayout(actions)

        self.table = QTableWidget(6, 7)
        self.table.setLayoutDirection(Qt.RightToLeft)
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(True)
        self.table.setEditTriggers(QAbstractItemView.AllEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setDefaultSectionSize(125)
        self.table.verticalHeader().setDefaultSectionSize(54)
        self.table.horizontalHeader().setSectionsMovable(True)
        self.table.verticalHeader().setSectionsMovable(True)
        self.table.itemChanged.connect(self.update_preview)
        self.table.itemSelectionChanged.connect(self.sync_properties)
        editor_layout.addWidget(self.table, 1)
        split.addWidget(editor_side)

        side = QWidget()
        side_layout = QVBoxLayout(side)
        format_group = QGroupBox("قالب‌بندی سلول انتخاب‌شده")
        form = QFormLayout(format_group)
        self.font_label = QLabel("Tahoma، ۱۰")
        font_btn = QPushButton("انتخاب قلم و اندازه")
        font_btn.clicked.connect(self.choose_font)
        self.text_color_btn = QPushButton("رنگ نوشته")
        self.text_color_btn.clicked.connect(self.choose_text_color)
        self.fill_color_btn = QPushButton("رنگ پس‌زمینه سلول")
        self.fill_color_btn.clicked.connect(self.choose_fill_color)
        self.align_combo = QComboBox()
        self.align_combo.addItem("وسط‌چین", int(Qt.AlignHCenter | Qt.AlignVCenter))
        self.align_combo.addItem("راست‌چین", int(Qt.AlignRight | Qt.AlignVCenter))
        self.align_combo.addItem("چپ‌چین", int(Qt.AlignLeft | Qt.AlignVCenter))
        self.align_combo.currentIndexChanged.connect(self.apply_alignment)
        bold_btn = QPushButton("پررنگ / معمولی")
        bold_btn.clicked.connect(self.toggle_bold)
        form.addRow("قلم فعلی:", self.font_label)
        form.addRow("", font_btn)
        form.addRow("", self.text_color_btn)
        form.addRow("", self.fill_color_btn)
        form.addRow("تراز متن:", self.align_combo)
        form.addRow("", bold_btn)
        side_layout.addWidget(format_group)

        size_group = QGroupBox("اندازه سطر و ستون")
        size_form = QFormLayout(size_group)
        self.col_width = QSpinBox()
        self.col_width.setRange(35, 700)
        self.col_width.setSuffix(" پیکسل")
        self.row_height = QSpinBox()
        self.row_height.setRange(24, 400)
        self.row_height.setSuffix(" پیکسل")
        apply_size = QPushButton("اعمال اندازه")
        apply_size.clicked.connect(self.apply_size)
        size_form.addRow("عرض ستون:", self.col_width)
        size_form.addRow("ارتفاع سطر:", self.row_height)
        size_form.addRow("", apply_size)
        side_layout.addWidget(size_group)

        side_layout.addWidget(QLabel("پیش‌نمایش زنده"))
        self.preview = QTextBrowser()
        self.preview.setMinimumWidth(330)
        self.preview.setStyleSheet("QTextBrowser{background:#FFFFFF;border:1px solid #B58A45;border-radius:7px;padding:8px;}")
        side_layout.addWidget(self.preview, 1)
        note = QLabel("برای تغییر اندازه، مرز عنوان سطر یا ستون را با موس بکشید. برای جابه‌جایی نیز عنوان‌ها را بکشید.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#64748B;font-size:10px;")
        side_layout.addWidget(note)
        split.addWidget(side)
        split.setSizes([930, 390])

        footer = QHBoxLayout()
        self.status = QLabel("یک جدول را بارگذاری کنید یا از جدول خالی شروع کنید.")
        footer.addWidget(self.status, 1)
        close_btn = QPushButton("بستن")
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        root.addLayout(footer)

        self._make_default_table()
        self.update_preview()

    def _ensure_style_table(self):
        con = sqlite3.connect(self.db_path)
        con.execute("""CREATE TABLE IF NOT EXISTS planner_table_designs(
            table_id INTEGER PRIMARY KEY,
            design_json TEXT NOT NULL DEFAULT '{}',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        con.commit()
        con.close()

    def _make_default_table(self):
        days = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]
        hours = ["۰۸:۰۰ الی ۱۰:۰۰", "۱۰:۳۰ الی ۱۲:۰۰", "۱۲:۳۰ الی ۱۴:۰۰",
                 "۱۴:۰۰ الی ۱۶:۰۰", "۱۶:۳۰ الی ۱۸:۰۰", "۱۸:۳۰ الی ۲۰:۰۰"]
        self.table.setHorizontalHeaderLabels(days)
        self.table.setVerticalHeaderLabels(hours)
        for r in range(self.table.rowCount()):
            for c in range(self.table.columnCount()):
                item = QTableWidgetItem("")
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r, c, item)

    def _selected_cell(self):
        r, c = self.table.currentRow(), self.table.currentColumn()
        if r < 0 or c < 0:
            return None, None, None
        item = self.table.item(r, c)
        if item is None:
            item = QTableWidgetItem("")
            item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r, c, item)
        return r, c, item

    def add_row(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setVerticalHeaderItem(row, QTableWidgetItem("سطر %d" % (row + 1)))
        for c in range(self.table.columnCount()):
            item = QTableWidgetItem("")
            item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, c, item)
        self.update_preview()

    def remove_row(self):
        row = self.table.currentRow()
        if row >= 0 and self.table.rowCount() > 1:
            self.table.removeRow(row)
            self.update_preview()

    def add_column(self):
        col = self.table.columnCount()
        self.table.insertColumn(col)
        self.table.setHorizontalHeaderItem(col, QTableWidgetItem("ستون %d" % (col + 1)))
        for r in range(self.table.rowCount()):
            item = QTableWidgetItem("")
            item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r, col, item)
        self.update_preview()

    def remove_column(self):
        col = self.table.currentColumn()
        if col >= 0 and self.table.columnCount() > 1:
            self.table.removeColumn(col)
            self.update_preview()

    def toggle_row_move(self):
        header = self.table.verticalHeader()
        header.setSectionsMovable(not header.sectionsMovable())
        self.status.setText("جابه‌جایی سطرها با کشیدن عنوان سطر %s." %
                            ("فعال شد" if header.sectionsMovable() else "غیرفعال شد"))

    def toggle_column_move(self):
        header = self.table.horizontalHeader()
        header.setSectionsMovable(not header.sectionsMovable())
        self.status.setText("جابه‌جایی ستون‌ها با کشیدن عنوان ستون %s." %
                            ("فعال شد" if header.sectionsMovable() else "غیرفعال شد"))

    def choose_font(self):
        r, c, item = self._selected_cell()
        if item is None:
            return
        font, ok = QFontDialog.getFont(item.font(), self, "انتخاب قلم سلول")
        if ok:
            item.setFont(font)
            self.font_label.setText("%s، %d" % (font.family(), font.pointSize()))
            self.update_preview()

    def choose_text_color(self):
        r, c, item = self._selected_cell()
        if item is None:
            return
        color = QColorDialog.getColor(item.foreground().color(), self, "رنگ نوشته")
        if color.isValid():
            item.setForeground(color)
            self.update_preview()

    def choose_fill_color(self):
        r, c, item = self._selected_cell()
        if item is None:
            return
        color = QColorDialog.getColor(item.background().color(), self, "رنگ پس‌زمینه")
        if color.isValid():
            item.setBackground(color)
            self.update_preview()

    def apply_alignment(self):
        r, c, item = self._selected_cell()
        if item is not None:
            item.setTextAlignment(self.align_combo.currentData())
            self.update_preview()

    def toggle_bold(self):
        r, c, item = self._selected_cell()
        if item is not None:
            font = item.font()
            font.setBold(not font.bold())
            item.setFont(font)
            self.update_preview()

    def sync_properties(self):
        r, c, item = self._selected_cell()
        if item is None:
            return
        self.col_width.setValue(self.table.columnWidth(c))
        self.row_height.setValue(self.table.rowHeight(r))
        self.font_label.setText("%s، %d" % (item.font().family(), item.font().pointSize()))

    def apply_size(self):
        r, c, item = self._selected_cell()
        if item is None:
            return
        self.table.setColumnWidth(c, self.col_width.value())
        self.table.setRowHeight(r, self.row_height.value())
        self.update_preview()

    def _header_text(self, header, index):
        item = self.table.horizontalHeaderItem(index) if header == "h" else self.table.verticalHeaderItem(index)
        return item.text() if item else ("ستون %d" % (index + 1) if header == "h" else "سطر %d" % (index + 1))

    def update_preview(self, *args):
        rows = []
        for r in range(self.table.rowCount()):
            cells = []
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                value = html.escape(item.text() if item else "").replace("\n", "<br>")
                font = item.font() if item else QFont("Tahoma", 9)
                fg = item.foreground().color().name() if item else "#172B43"
                bg = item.background().color().name() if item and item.background().style() != Qt.NoBrush else "#FFFFFF"
                weight = "bold" if font.bold() else "normal"
                align = "center"
                if item and item.textAlignment() & Qt.AlignRight:
                    align = "right"
                elif item and item.textAlignment() & Qt.AlignLeft:
                    align = "left"
                cells.append('<td style="border:1px solid #111;padding:6px;background:%s;color:%s;'
                             'font-family:%s;font-size:%dpt;font-weight:%s;text-align:%s;">%s</td>' %
                             (bg, fg, html.escape(font.family()), max(6, font.pointSize()), weight, align, value))
            rows.append("<tr>%s</tr>" % "".join(cells))
        headers = "".join('<th style="background:#20324B;color:white;border:1px solid #111;padding:6px;">%s</th>' %
                          html.escape(self._header_text("h", c)) for c in range(self.table.columnCount()))
        vertical = "".join('<th style="background:#20324B;color:white;border:1px solid #111;padding:6px;">%s</th>' %
                           html.escape(self._header_text("v", r)) for r in range(self.table.rowCount()))
        body = []
        for r, row in enumerate(rows):
            body.append("<tr><th style='background:#20324B;color:white;border:1px solid #111;padding:6px;'>%s</th>%s</tr>" %
                        (vertical.split("</th>")[r] if False else html.escape(self._header_text("v", r)),
                         row.replace("<tr>", "").replace("</tr>", "")))
        title = html.escape(self.title_edit.text().strip() or "پیش‌نمایش جدول")
        document = ("<html dir='rtl'><meta charset='utf-8'><body style='font-family:Tahoma;direction:rtl;'>"
                    "<h3 style='text-align:center;color:#20324B;'>%s</h3>"
                    "<table dir='rtl' style='border-collapse:collapse;width:100%%;'><tr>"
                    "<th style='background:#20324B;color:white;border:1px solid #111;'>ردیف</th>%s</tr>%s"
                    "</table></body></html>") % (title, headers, "".join(body))
        self.preview.setHtml(document)

    def load_table(self):
        con = sqlite3.connect(self.db_path)
        try:
            records = con.execute("SELECT id,title,horizontal_headers,vertical_headers,cell_data FROM planner_tables ORDER BY updated_at DESC,id DESC").fetchall()
        except sqlite3.Error:
            records = []
        con.close()
        if not records:
            QMessageBox.information(self, "بارگذاری جدول", "جدولی در جدول‌ساز ذخیره نشده است.")
            return
        labels = ["%s (شناسه %s)" % (r[1], r[0]) for r in records]
        selected, ok = QInputDialog.getItem(self, "بارگذاری جدول", "جدول موردنظر:", labels, 0, False)
        if not ok:
            return
        record = records[labels.index(selected)]
        self.current_table_id = record[0]
        self.title_edit.setText(record[1])
        columns, rows = json.loads(record[2] or "[]"), json.loads(record[3] or "[]")
        data = json.loads(record[4] or "{}")
        self.table.setRowCount(len(rows))
        self.table.setColumnCount(len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.table.setVerticalHeaderLabels(rows)
        for r in range(len(rows)):
            for c in range(len(columns)):
                item = QTableWidgetItem(str(data.get("%d:%d" % (r, c), "")))
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r, c, item)
        con = sqlite3.connect(self.db_path)
        design = con.execute("SELECT design_json FROM planner_table_designs WHERE table_id=?", (self.current_table_id,)).fetchone()
        con.close()
        if design:
            self._apply_design(json.loads(design[0] or "{}"))
        self.update_preview()
        self.status.setText("جدول «%s» بارگذاری شد." % record[1])

    def _design_data(self):
        data = {"column_widths": [self.table.columnWidth(c) for c in range(self.table.columnCount())],
                "row_heights": [self.table.rowHeight(r) for r in range(self.table.rowCount())],
                "cells": {}}
        for r in range(self.table.rowCount()):
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                if item is None:
                    continue
                f = item.font()
                data["cells"]["%d:%d" % (r, c)] = {
                    "text": item.text(), "font": f.toString(),
                    "fg": item.foreground().color().name(),
                    "bg": item.background().color().name() if item.background().style() != Qt.NoBrush else "",
                    "align": int(item.textAlignment())}
        return data

    def _apply_design(self, data):
        for c, width in enumerate(data.get("column_widths", [])):
            if c < self.table.columnCount():
                self.table.setColumnWidth(c, int(width))
        for r, height in enumerate(data.get("row_heights", [])):
            if r < self.table.rowCount():
                self.table.setRowHeight(r, int(height))
        for key, props in data.get("cells", {}).items():
            try:
                r, c = [int(x) for x in key.split(":")]
                if r >= self.table.rowCount() or c >= self.table.columnCount():
                    continue
                item = self.table.item(r, c) or QTableWidgetItem("")
                item.setText(props.get("text", item.text()))
                font = QFont()
                if props.get("font"):
                    font.fromString(props["font"])
                item.setFont(font)
                item.setForeground(QColor(props.get("fg", "#172B43")))
                if props.get("bg"):
                    item.setBackground(QColor(props["bg"]))
                item.setTextAlignment(int(props.get("align", int(Qt.AlignCenter))))
                self.table.setItem(r, c, item)
            except (ValueError, TypeError):
                continue

    def save_table(self):
        title = self.title_edit.text().strip()
        if not title or self.table.rowCount() < 1 or self.table.columnCount() < 1:
            QMessageBox.warning(self, "ذخیره", "عنوان و ساختار جدول را کامل کنید.")
            return
        columns = [self._header_text("h", c) for c in range(self.table.columnCount())]
        rows = [self._header_text("v", r) for r in range(self.table.rowCount())]
        cells = {}
        for r in range(self.table.rowCount()):
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                if item and item.text():
                    cells["%d:%d" % (r, c)] = item.text()
        con = sqlite3.connect(self.db_path)
        values = (title, json.dumps(columns, ensure_ascii=False), json.dumps(rows, ensure_ascii=False),
                  json.dumps(cells, ensure_ascii=False))
        if self.current_table_id is None:
            cur = con.execute("INSERT INTO planner_tables(title,horizontal_headers,vertical_headers,cell_data,updated_at) VALUES(?,?,?,?,CURRENT_TIMESTAMP)", values)
            self.current_table_id = cur.lastrowid
        else:
            con.execute("UPDATE planner_tables SET title=?,horizontal_headers=?,vertical_headers=?,cell_data=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                        values + (self.current_table_id,))
        con.execute("INSERT OR REPLACE INTO planner_table_designs(table_id,design_json,updated_at) VALUES(?,?,CURRENT_TIMESTAMP)",
                    (self.current_table_id, json.dumps(self._design_data(), ensure_ascii=False)))
        con.commit()
        con.close()
        self.status.setText("جدول «%s» همراه با قالب‌بندی ذخیره شد." % title)
        QMessageBox.information(self, "ذخیره جدول", "محتوا و تنظیمات ظاهری جدول ذخیره شد.")
