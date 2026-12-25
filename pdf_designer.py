# -*- coding: utf-8 -*-
"""PDF page designer for My Planner (PyQt5 5.12 / Python 3.8)."""
import html
import os
import json
import sqlite3

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QTextDocument
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout, QLabel,
    QLineEdit, QSpinBox, QComboBox, QCheckBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame, QPushButton, QFileDialog, QMessageBox, QWidget,
    QInputDialog
)

BORDER_STYLES = [
    # Decorative, floral frames inspired by the user's reference image.
    ("۱ ـ گل و پیچک مشکی", "double", "#242424", 7, "solid", "#242424"),
    ("۲ ـ گل و پیچک طلایی", "double", "#A77B32", 8, "solid", "#D7B66A"),
    ("۳ ـ اسلیمی سرمه‌ای", "double", "#173653", 8, "solid", "#B58A45"),
    ("۴ ـ قاب گل‌دار زرشکی", "double", "#8B3E4B", 8, "solid", "#D6B16A"),
    ("۵ ـ قاب گل‌دار سبز", "double", "#416B52", 8, "solid", "#B9A16B"),
    ("۶ ـ نقش سلطنتی برنزی", "double", "#805B3B", 9, "solid", "#D7BD8A"),
    ("۷ ـ حاشیه ساده خاکستری", "solid", "#8A929B", 2, "solid", "#8A929B"),
    ("۷ ـ حاشیه ساده مشکی", "solid", "#343A40", 2, "solid", "#343A40"),
    ("۸ ـ حاشیه دوبل مشکی", "double", "#343A40", 5, "solid", "#343A40"),
    ("۹ ـ حاشیه ساده آبی", "solid", "#315B7D", 3, "solid", "#315B7D"),
    ("۱۰ ـ حاشیه ساده طلایی", "solid", "#B58A3A", 3, "solid", "#B58A3A"),
    ("۱۱ ـ طلایی کلاسیک دوخط", "double", "#B58A3A", 7, "solid", "#D8BD79"),
    ("۲ ـ سرمه‌ای سلطنتی", "solid", "#173653", 9, "double", "#C9A34E"),
    ("۳ ـ قاب برجسته برنزی", "ridge", "#9A7137", 9, "solid", "#E0C27B"),
    ("۴ ـ نقطه‌چین آبی", "dotted", "#426A8A", 7, "solid", "#B58A3A"),
    ("۵ ـ خط‌چین طلایی", "dashed", "#B58A3A", 7, "dotted", "#D8BD79"),
    ("۶ ـ قاب فرورفته زیتونی", "groove", "#77824B", 9, "solid", "#C4B77B"),
    ("۱۲ ـ قاب دوبل آبی", "double", "#315B7D", 8, "dotted", "#B58A3A"),
    ("۱۳ ـ قاب زرشکی", "solid", "#8B3E4B", 8, "double", "#D6B16A"),
    ("۱۴ ـ قاب فیروزه‌ای", "ridge", "#3B8A88", 8, "solid", "#D4B66A"),
    ("۱۵ ـ قاب قهوه‌ای", "groove", "#805B3B", 10, "double", "#D7BD8A"),
    ("۱۶ ـ قاب بنفش", "dashed", "#75618D", 8, "solid", "#C7A66A"),
    ("۱۷ ـ قاب سبز جنگلی", "double", "#416B52", 8, "solid", "#B9A16B"),
    ("۱۸ ـ قاب مشکی مینیمال", "solid", "#343A40", 5, "solid", "#A9A9A9"),
    ("۱۹ ـ قاب مسی", "outset", "#B66B45", 9, "double", "#E0B68A"),
    ("۲۰ ـ قاب آبی کلاسیک", "inset", "#496F9B", 9, "solid", "#D0B36D"),
    ("۲۱ ـ قاب طلایی نقطه‌ای", "dotted", "#A98232", 10, "double", "#DCC47D"),
    ("۲۲ ـ قاب یاقوتی", "double", "#9A4250", 10, "solid", "#E1B7A0"),
    ("۲۳ ـ قاب نقره‌ای", "ridge", "#89939B", 9, "solid", "#D7DDE1"),
    ("۲۴ ـ قاب لاجوردی", "groove", "#294F86", 10, "double", "#C9A85E"),
    ("۲۵ ـ قاب سلطنتی سه‌لایه", "double", "#8C6A2F", 12, "ridge", "#D9C18A"),
]

DEFAULT_DAYS = "شنبه، یکشنبه، دوشنبه، سه‌شنبه، چهارشنبه، پنجشنبه، جمعه"
DEFAULT_HOURS = [
    "۰۸:۰۰ الی ۱۰:۰۰", "۱۰:۳۰ الی ۱۲:۰۰", "۱۲:۳۰ الی ۱۴:۰۰",
    "۱۴:۰۰ الی ۱۶:۰۰", "۱۶:۳۰ الی ۱۸:۰۰", "۱۸:۳۰ الی ۲۰:۰۰",
    "۲۰:۳۰ الی ۲۲:۰۰", "۲۲:۳۰ الی ۰۰:۳۰"
]


def _fa_digits(value):
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def _safe(value):
    return html.escape(str(value or ""), quote=False).replace("\n", "<br>")


class PdfPageDesignerDialog(QDialog):
    """Editable weekly study-plan sheet with 20 selectable page borders."""

    def __init__(self, db_path=None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setWindowTitle("صفحه‌ساز حرفه‌ای خروجی PDF")
        self.resize(1180, 790)
        self.setMinimumSize(900, 650)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet("""
            QDialog { background:#F2EBDD; color:#172B43; }
            QLabel { color:#172B43; }
            QMessageBox, QMessageBox QWidget { background-color:#F4EBD8; color:#172B43; }
            QMessageBox QLabel, QMessageBox QLabel#qt_msgbox_label {
                color:#172B43; background-color:transparent; min-width:260px;
            }
            QMessageBox QPushButton { background:#123554; color:#F5EBD4; }
            QLineEdit, QSpinBox, QComboBox, QTableWidget {
                background:#FFFFFF; color:#172B43; border:1px solid #B99A58;
                border-radius:5px; padding:5px; selection-background-color:#DDB45B;
            }
            QHeaderView::section {
                background:#173653; color:#F5EBD4; padding:7px;
                border:1px solid #B99A58; font-weight:bold;
            }
            QPushButton {
                background:#123554; color:#F5EBD4; border:1px solid #B99A58;
                border-radius:7px; padding:8px 16px;
            }
            QPushButton:hover { background:#DDB45B; color:#091D35; }
        """)

        root = QVBoxLayout(self)
        root.setSpacing(9)

        heading = QLabel("طراحی برگه برنامه‌ریزی و خروجی PDF")
        heading.setAlignment(Qt.AlignCenter)
        heading.setStyleSheet("font-size:18px;font-weight:bold;color:#8A6B2D;padding:5px;")
        root.addWidget(heading)

        form = QGridLayout()
        form.addWidget(QLabel("عنوان هدر (سطر اول):"), 0, 0)
        self.title_edit = QLineEdit("برنامه‌ریزی هفتگی من")
        form.addWidget(self.title_edit, 0, 1, 1, 3)

        form.addWidget(QLabel("سخن بزرگان (سطر دوم):"), 1, 0)
        self.quote_edit = QLineEdit("برای رسیدن به هدف‌های بزرگ، هر روز یک قدم بردار.")
        form.addWidget(self.quote_edit, 1, 1, 1, 3)

        form.addWidget(QLabel("متن فوتر:"), 2, 0)
        self.footer_edit = QLineEdit("")
        self.footer_edit.setPlaceholderText("متن دلخواه پایین صفحه را وارد کنید")
        form.addWidget(self.footer_edit, 2, 1, 1, 3)

        form.addWidget(QLabel("تعداد سطرهای ساعات درسی:"), 3, 0)
        self.hour_count = QSpinBox()
        self.hour_count.setRange(1, 100)
        self.hour_count.setValue(8)
        form.addWidget(self.hour_count, 3, 1)

        form.addWidget(QLabel("تعداد ستون‌های ایام هفته:"), 3, 2)
        self.day_count = QSpinBox()
        self.day_count.setRange(1, 30)
        self.day_count.setValue(7)
        form.addWidget(self.day_count, 3, 3)

        form.addWidget(QLabel("نام روزها (با ویرگول جدا کنید):"), 4, 0)
        self.days_edit = QLineEdit(DEFAULT_DAYS)
        form.addWidget(self.days_edit, 4, 1, 1, 3)
        root.addLayout(form)

        border_row = QHBoxLayout()
        border_row.addWidget(QLabel("طرح قاب و حاشیه صفحه:"))
        self.border_combo = QComboBox()
        for item in BORDER_STYLES:
            self.border_combo.addItem(item[0])
        self.border_combo.setCurrentIndex(0)
        border_row.addWidget(self.border_combo, 1)
        self.border_preview = QLabel("❦   ✥   ❧   ✥   ❦")
        self.border_preview.setObjectName("borderPreview")
        self.border_preview.setMinimumSize(190, 38)
        self.border_preview.setMaximumWidth(230)
        self.border_preview.setStyleSheet("QLabel#borderPreview { background:#FFFFFF; border:7px double #B58A3A; }")
        border_row.addWidget(self.border_preview)
        self.grid_checkbox = QCheckBox("نمایش خطوط افقی و عمودی جدول در PDF")
        self.grid_checkbox.setChecked(True)
        border_row.addWidget(self.grid_checkbox)
        root.addLayout(border_row)

        count_actions = QHBoxLayout()
        add_hour = QPushButton("＋ افزودن سطر")
        remove_hour = QPushButton("− حذف سطر")
        add_day = QPushButton("＋ افزودن ستون")
        remove_day = QPushButton("− حذف ستون")
        add_hour.clicked.connect(lambda: self.hour_count.setValue(self.hour_count.value() + 1))
        remove_hour.clicked.connect(lambda: self.hour_count.setValue(max(1, self.hour_count.value() - 1)))
        add_day.clicked.connect(lambda: self.day_count.setValue(self.day_count.value() + 1))
        remove_day.clicked.connect(lambda: self.day_count.setValue(max(1, self.day_count.value() - 1)))
        for control in (add_hour, remove_hour, add_day, remove_day):
            count_actions.addWidget(control)
        count_actions.addStretch(1)
        root.addLayout(count_actions)

        self.table = QTableWidget()
        self.table.setLayoutDirection(Qt.RightToLeft)
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(True)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table.verticalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table.setMinimumHeight(300)
        self.table.setEditTriggers(QTableWidget.AllEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        root.addWidget(self.table, 1)

        hint = QLabel("خانه‌های جدول، عنوان روزها، ساعت‌ها، هدر و فوتر قابل ویرایش هستند.")
        hint.setStyleSheet("color:#6D5731;")
        root.addWidget(hint)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        load_button = QPushButton("بارگذاری جدول ذخیره‌شده")
        load_button.clicked.connect(self.load_saved_table)
        buttons.addWidget(load_button)
        self.preview_button = QPushButton("پیش‌نمایش PDF")
        self.preview_button.clicked.connect(self.preview_pdf)
        buttons.addWidget(self.preview_button)
        self.export_button = QPushButton("ساخت و ذخیره PDF")
        self.export_button.clicked.connect(self.export_pdf)
        cancel_button = QPushButton("بستن")
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.export_button)
        buttons.addWidget(cancel_button)
        root.addLayout(buttons)

        self.hour_count.valueChanged.connect(self.rebuild_table)
        self.day_count.valueChanged.connect(self.rebuild_table)
        self.days_edit.textChanged.connect(self.update_day_headers)
        self.border_combo.currentIndexChanged.connect(self.update_border_preview)
        self.rebuild_table()
        self.update_border_preview()

    def day_names(self):
        raw = self.days_edit.text().replace("،", ",")
        names = [part.strip() for part in raw.split(",") if part.strip()]
        while len(names) < self.day_count.value():
            names.append("روز " + _fa_digits(len(names) + 1))
        return names[:self.day_count.value()]

    def update_day_headers(self):
        if self.table.columnCount() == self.day_count.value() + 1:
            self.table.setHorizontalHeaderLabels(["ساعت"] + self.day_names())

    def rebuild_table(self):
        old_rows = self.table.rowCount()
        old_cols = self.table.columnCount()
        old_data = {}
        for row in range(old_rows):
            for col in range(old_cols):
                item = self.table.item(row, col)
                if item is not None:
                    old_data[(row, col)] = item.text()

        rows = self.hour_count.value()
        cols = self.day_count.value() + 1
        self.table.blockSignals(True)
        self.table.setRowCount(rows)
        self.table.setColumnCount(cols)
        self.table.setHorizontalHeaderLabels(["ساعت"] + self.day_names())

        for row in range(rows):
            for col in range(cols):
                value = old_data.get((row, col), "")
                if col == 0 and not value:
                    value = DEFAULT_HOURS[row] if row < len(DEFAULT_HOURS) else "ساعت " + _fa_digits(row + 1)
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, col, item)

        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        for col in range(1, cols):
            self.table.horizontalHeader().setSectionResizeMode(col, QHeaderView.Stretch)
        self.table.blockSignals(False)

    def load_saved_table(self):
        if not self.db_path or not os.path.isfile(self.db_path):
            QMessageBox.information(self, "بارگذاری جدول", "پایگاه داده جدول ذخیره‌شده‌ای در دسترس ندارد.")
            return
        try:
            con = sqlite3.connect(self.db_path)
            records = con.execute(
                "SELECT id,title,horizontal_headers,vertical_headers,cell_data "
                "FROM planner_tables ORDER BY updated_at DESC,id DESC").fetchall()
            con.close()
        except sqlite3.Error:
            QMessageBox.information(self, "بارگذاری جدول", "هنوز جدولی در بخش برنامه‌ها ذخیره نشده است.")
            return
        if not records:
            QMessageBox.information(self, "بارگذاری جدول", "هنوز جدولی ذخیره نشده است.")
            return

        labels = ["%s  (شناسه %s)" % (record[1], record[0]) for record in records]
        selected, ok = QInputDialog.getItem(
            self, "بارگذاری جدول ذخیره‌شده", "جدول موردنظر را انتخاب کنید:", labels, 0, False)
        if not ok:
            return
        record = records[labels.index(selected)]
        columns = json.loads(record[2] or "[]")[:14]
        rows = json.loads(record[3] or "[]")[:30]
        cell_data = json.loads(record[4] or "{}")
        if not columns or not rows:
            QMessageBox.warning(self, "بارگذاری جدول", "جدول انتخاب‌شده عنوان سطر یا ستون ندارد.")
            return

        self.day_count.setValue(max(1, len(columns)))
        self.hour_count.setValue(max(1, len(rows)))
        self.days_edit.setText("، ".join(columns))
        self.rebuild_table()
        for row_index, row_title in enumerate(rows):
            time_item = QTableWidgetItem(str(row_title))
            time_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_index, 0, time_item)
            for col_index in range(len(columns)):
                value = cell_data.get("%d:%d" % (row_index, col_index), "")
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row_index, col_index + 1, item)

        QMessageBox.information(self, "بارگذاری جدول", "جدول «%s» در صفحه‌ساز PDF بارگذاری شد." % record[1])

    def update_border_preview(self):
        style = BORDER_STYLES[self.border_combo.currentIndex()]
        self.border_preview.setText("❦   ✥   ❧   ✥   ❦")
        self.border_preview.setAlignment(Qt.AlignCenter)
        self.border_preview.setStyleSheet(
            "QFrame#borderPreview { background:#FFFFFF; color:%s; "
            "font-family:'Segoe UI Symbol'; font-size:17px; border:%dpx %s %s; }" %
            (style[2], style[3], style[1], style[2]))

    def _html_document(self):
        style = BORDER_STYLES[self.border_combo.currentIndex()]
        outer_style, outer_color, width, inner_style, inner_color = (
            style[1], style[2], style[3], style[4], style[5])
        days = self.day_names()
        column_count = len(days)
        font_size = 9 if column_count <= 7 else (8 if column_count <= 10 else 7)

        header_cells = "".join("<th>%s</th>" % _safe(name) for name in (["ساعت"] + days))
        body_rows = []
        for row in range(self.table.rowCount()):
            cells = []
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                value = item.text() if item is not None else ""
                cells.append("<td>%s</td>" % (_safe(value) if value.strip() else "&nbsp;"))
            body_rows.append("<tr>%s</tr>" % "".join(cells))

        title = _safe(self.title_edit.text().strip() or "برنامه‌ریزی هفتگی")
        quote = _safe(self.quote_edit.text().strip())
        footer = _safe(self.footer_edit.text().strip())
        inner_width = max(1, width // 3)
        grid_border = "1px solid #B99A58" if self.grid_checkbox.isChecked() else "none"
        # Ornament glyphs are text/vector-like characters, not a watermarked raster image.
        ornament = "❦"
        center_ornament = "✥  ❧  ✥"
        if self.border_combo.currentIndex() == 1:
            ornament, center_ornament = "❀", "❁  ❦  ❁"
        elif self.border_combo.currentIndex() == 2:
            ornament, center_ornament = "❧", "✥  ❦  ✥"
        elif self.border_combo.currentIndex() == 3:
            ornament, center_ornament = "❦", "❀  ❁  ❀"
        elif self.border_combo.currentIndex() == 4:
            ornament, center_ornament = "❀", "❦  ✥  ❦"
        elif self.border_combo.currentIndex() == 5:
            ornament, center_ornament = "❧", "❦  ❧  ❦"
        decorative = self.border_combo.currentIndex() < 6
        frame_open = ""
        frame_close = ""
        if decorative:
            frame_open = (
                "<table class='ornate' style='border:%dpx double %s;'>"
                "<tr><td class='corner'>%s %s</td><td class='edge'>%s</td><td class='corner'>%s %s</td></tr>"
                "<tr><td class='side'>%s</td><td class='inside'>"
            ) % (width, outer_color, ornament, ornament, center_ornament, ornament, ornament, ornament)
            frame_close = (
                "</td><td class='side'>%s</td></tr>"
                "<tr><td class='corner'>%s %s</td><td class='edge'>%s</td><td class='corner'>%s %s</td></tr></table>"
            ) % (ornament, ornament, ornament, center_ornament, ornament, ornament)

        html_text = """
        <html><head><meta charset="utf-8">
        <style>
          body { font-family: Tahoma; direction: rtl; color:#172B43; }
          table { border-collapse:collapse; width:100%%; }
          .header td { text-align:center; border:0; }
          .title { font-size:19pt; font-weight:bold; color:#173653; padding:7px 4px; }
          .quote { font-size:11pt; color:#795F2E; padding:5px 4px 12px 4px; border-bottom:2px solid #C5A45A; }
          .plan { table-layout:fixed; margin-top:12px; }
          .plan th { background:#173653; color:#F5EBD4; font-weight:bold; padding:7px 3px; border:%s; }
          .plan td { border:%s; padding:7px 3px; text-align:center; vertical-align:middle; }
          .plan td:first-child { background:#F0E5CC; font-weight:bold; width:15%%; }
          .footer { margin-top:13px; padding-top:7px; border-top:1px solid #C5A45A; text-align:center; color:#795F2E; font-size:9pt; }
          .ornate { border-collapse:collapse; width:100%%; }
          .ornate td { border:0; color:%s; font-family:'Segoe UI Symbol'; }
          .ornate .corner { width:13%%; font-size:17pt; text-align:center; padding:3px; }
          .ornate .edge { font-size:13pt; text-align:center; padding:2px; }
          .ornate .side { width:7%%; font-size:18pt; text-align:center; vertical-align:middle; }
          .ornate .inside { padding:8px 5px; vertical-align:middle; }
        </style></head><body>
          %s
            <div style="border:%dpx %s %s; padding:7px;">
              <div style="border:%dpx %s %s; padding:12px;">
                <table class="header">
                  <tr><td class="title">%s</td></tr>
                  <tr><td class="quote">%s</td></tr>
                </table>
                <table class="plan" style="font-size:%dpt;">
                  <tr>%s</tr>
                  %s
                </table>
                <div class="footer">%s</div>
              </div>
            </div>
          %s
        </body></html>
        """ % (grid_border, grid_border, outer_color, frame_open, width, outer_style, outer_color,
               inner_width, inner_style, inner_color, title, quote, font_size, header_cells,
               "".join(body_rows), footer, frame_close)
        return html_text

    def preview_pdf(self):
        from PyQt5.QtWidgets import QTextBrowser
        preview = QDialog(self)
        preview.setWindowTitle("پیش‌نمایش خروجی PDF")
        preview.resize(1050, 720)
        preview.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(preview)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setStyleSheet("QTextBrowser{background:#D9DEE5;border:1px solid #AEB8C4;padding:18px;}")
        browser.setHtml(self._html_document())
        layout.addWidget(browser, 1)
        actions = QHBoxLayout()
        save = QPushButton("ذخیره PDF")
        save.clicked.connect(lambda: (preview.accept(), self.export_pdf()))
        close = QPushButton("بازگشت به ویرایش")
        close.clicked.connect(preview.reject)
        actions.addWidget(save)
        actions.addWidget(close)
        layout.addLayout(actions)
        preview.exec_()

    def export_pdf(self):
        default_name = "MyPlanner_WeeklyPlan.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره برگه برنامه‌ریزی", default_name, "PDF files (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"

        document = QTextDocument()
        document.setDefaultFont(QFont("Tahoma", 9))
        document.setDocumentMargin(0)
        document.setHtml(self._html_document())

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setPaperSize(QPrinter.A4)
        printer.setOrientation(QPrinter.Landscape)
        printer.setPageMargins(10, 10, 10, 10, QPrinter.Millimeter)
        printer.setOutputFileName(path)
        document.print_(printer)
        QMessageBox.information(self, "خروجی PDF", "برگه برنامه‌ریزی ذخیره شد:\n" + path)
