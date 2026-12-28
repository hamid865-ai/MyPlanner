# -*- coding: utf-8 -*-
"""PDF page designer for My Planner (PyQt5 5.12 / Python 3.8)."""
import html
import os
import json
import sqlite3

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont, QTextDocument, QTextOption
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout, QLabel,
    QLineEdit, QSpinBox, QComboBox, QCheckBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame, QPushButton, QFileDialog, QMessageBox, QWidget,
    QInputDialog
)

BORDER_STYLES = [
    ('۱ ـ خط مشکی ساده', 'solid', '#202020', 2, 'solid', '#202020'),
    ('۲ ـ خط مشکی ضخیم', 'solid', '#000000', 4, 'solid', '#000000'),
    ('۳ ـ قاب دوبل مشکی', 'double', '#202020', 5, 'solid', '#202020'),
    ('۴ ـ خط‌چین مشکی', 'dashed', '#202020', 2, 'solid', '#202020'),
    ('۵ ـ نقطه‌چین مشکی', 'dotted', '#202020', 2, 'solid', '#202020'),
    ('۶ ـ خط سرمه‌ای', 'solid', '#173653', 3, 'solid', '#173653'),
    ('۷ ـ قاب دوبل سرمه‌ای', 'double', '#173653', 5, 'solid', '#173653'),
    ('۸ ـ خط طلایی', 'solid', '#B58A45', 3, 'solid', '#B58A45'),
    ('۹ ـ قاب دوبل طلایی', 'double', '#B58A45', 5, 'solid', '#B58A45'),
    ('۱۰ ـ خط خاکستری', 'solid', '#777777', 2, 'solid', '#777777'),
    ('۱۱ ـ خط زرشکی', 'solid', '#8B3E4B', 3, 'solid', '#8B3E4B'),
    ('۱۲ ـ خط سبز', 'solid', '#416B52', 3, 'solid', '#416B52'),
    ('۱۳ ـ قاب مشکی باریک', 'solid', '#111111', 1, 'solid', '#111111'),
    ('۱۴ ـ قاب مشکی سه‌خط', 'double', '#111111', 7, 'solid', '#111111'),
    ('۱۵ ـ قاب آبی خط‌چین', 'dashed', '#315B7D', 3, 'solid', '#315B7D'),
    ('۱۶ ـ قاب طلایی نقطه‌ای', 'dotted', '#A98232', 3, 'solid', '#A98232'),
    ('۱۷ ـ خط قهوه‌ای', 'solid', '#805B3B', 3, 'solid', '#805B3B'),
    ('۱۸ ـ خط فیروزه‌ای', 'solid', '#3B8A88', 3, 'solid', '#3B8A88'),
    ('۱۹ ـ قاب مشکی و طلایی', 'double', '#202020', 4, 'solid', '#B58A45'),
    ('۲۰ ـ قاب سرمه‌ای و طلایی', 'double', '#173653', 5, 'solid', '#B58A45'),
]

ART_BORDER_STYLES = [
    ("سیب‌های قرمز", "apples", "🍎"),
    ("صدف‌های قوسی", "archedScallops", "❧"),
    ("پستانک کودک", "babyPacifier", "◉"),
    ("جغجغه کودک", "babyRattle", "✿"),
    ("بادکنک‌های رنگی", "balloons3Colors", "🎈"),
    ("بالن‌های هوای گرم", "balloonsHotAir", "🎈"),
    ("خفاش‌ها", "bats", "✦"),
    ("پرندگان", "birds", "❧"),
    ("پرواز پرندگان", "birdsFlight", "➤"),
    ("برش کیک", "cakeSlice", "◆"),
    ("آبنبات ذرتی", "candyCorn", "♦"),
    ("گره سلتیک", "celticKnotwork", "❖"),
    ("زنجیری", "chainLink", "∞"),
    ("چهارخانه رنگی", "checkered", "▦"),
    ("درخت کریسمس", "christmasTree", "♠"),
    ("دایره و خط", "circlesLines", "○"),
    ("موج کلاسیک", "classicalWave", "〰"),
    ("ساعت‌ها", "clocks", "◷"),
    ("کاغذرنگی", "confetti", "✦"),
    ("نوارهای جشن", "confettiStreamers", "❋"),
    ("مثلث‌های گوشه", "cornerTriangles", "◢"),
    ("پروانه", "creaturesButterfly", "❀"),
    ("ماهی", "creaturesFish", "≈"),
    ("کفشدوزک", "creaturesLadyBug", "●"),
    ("دوخت ضربدری", "crossStitch", "╳"),
    ("طاق دکو", "decoArch", "⌒"),
    ("طاق رنگی دکو", "decoArchColor", "⌒"),
    ("لوزی خاکستری", "diamondsGray", "◇"),
    ("لوزی‌های دوتایی", "doubleDiamonds", "◇"),
    ("گل چاپی", "flowersBlockPrint", "✿"),
    ("گل مینا", "flowersDaisies", "❀"),
    ("گل مدرن ۱", "flowersModern1", "✽"),
    ("گل مدرن ۲", "flowersModern2", "✾"),
    ("بنفشه", "flowersPansy", "❁"),
    ("رز قرمز", "flowersRedRose", "✿"),
    ("رزها", "flowersRoses", "❀"),
    ("گل‌های ریز", "flowersTiny", "⁕"),
    ("پیچک", "vine", "❧"),
    ("بادکنک قلبی", "heartBalloon", "♥"),
    ("قلب‌ها", "hearts", "♡"),
    ("برگ خاس", "holly", "❦"),
    ("برگ افرا", "mapleLeaf", "🍁"),
    ("نت‌های موسیقی", "musicNotes", "♫"),
    ("نخل‌های رنگی", "palmsColor", "♧"),
    ("پاپیروس", "papyrus", "❧"),
    ("مدادها", "pencils", "✎"),
    ("تمبر پستی", "postageStamp", "▧"),
    ("دانه‌های برف فانتزی", "snowflakeFancy", "❉"),
    ("دانه‌های برف", "snowflakes", "❄"),
    ("ستاره‌ها", "stars", "★"),
    ("ستاره‌های سه‌بعدی", "stars3D", "✧"),
    ("ستاره‌های مشکی", "starsBlack", "✦"),
    ("خورشید", "sun", "☼"),
    ("درختان", "trees", "♣"),
    ("مثلث‌ها", "triangles", "△"),
    ("طرح قبیله‌ای ۱", "tribal1", "⌁"),
    ("خطوط پیچ‌خورده", "twistedLines1", "〰"),
    ("موج", "waveline", "∿"),
    ("بافت حصیری", "weavingBraid", "▤"),
    ("گل‌های سفید", "whiteFlowers", "❀"),
    ("زیگزاگ", "zigZag", "⌁"),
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
        border_row.addWidget(QLabel("نوع حاشیه:"))
        self.border_mode_combo = QComboBox()
        self.border_mode_combo.addItems(["قاب خطی", "حاشیه هنری Word (Art)"])
        border_row.addWidget(self.border_mode_combo)
        border_row.addWidget(QLabel("طرح قاب:"))
        self.border_combo = QComboBox()
        for item in BORDER_STYLES:
            self.border_combo.addItem(item[0])
        self.border_combo.setCurrentIndex(0)
        border_row.addWidget(self.border_combo, 1)
        self.art_combo = QComboBox()
        for label, xml_value, glyph in ART_BORDER_STYLES:
            self.art_combo.addItem(label, (xml_value, glyph))
        self.art_combo.setMinimumWidth(180)
        self.art_combo.setVisible(False)
        border_row.addWidget(self.art_combo, 1)
        self.border_preview = QLabel("پیش‌نمایش قاب")
        self.border_preview.setObjectName("borderPreview")
        self.border_preview.setMinimumSize(210, 42)
        self.border_preview.setMaximumWidth(260)
        self.border_preview.setStyleSheet("QLabel#borderPreview { background:#FFFFFF; color:#202020; border:2px solid #202020; }")
        border_row.addWidget(self.border_preview)
        self.grid_checkbox = QCheckBox("نمایش خطوط افقی و عمودی جدول در PDF")
        self.grid_checkbox.setChecked(True)
        self.grid_checkbox.setEnabled(False)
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
        self.export_word_button = QPushButton("ساخت و ذخیره Word")
        self.export_word_button.clicked.connect(self.export_word)
        buttons.addWidget(self.export_word_button)
        cancel_button = QPushButton("بستن")
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.export_button)
        buttons.addWidget(cancel_button)
        root.addLayout(buttons)

        self.hour_count.valueChanged.connect(self.rebuild_table)
        self.day_count.valueChanged.connect(self.rebuild_table)
        self.days_edit.textChanged.connect(self.update_day_headers)
        self.border_combo.currentIndexChanged.connect(self.update_border_preview)
        self.border_mode_combo.currentIndexChanged.connect(self._border_mode_changed)
        self.art_combo.currentIndexChanged.connect(self.update_border_preview)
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
        try:
            con = sqlite3.connect(self.db_path)
            design_row = con.execute(
                "SELECT design_json FROM planner_table_designs WHERE table_id=?", (record[0],)).fetchone()
            con.close()
            design = json.loads(design_row[0] or "{}") if design_row else {}
        except (sqlite3.Error, ValueError, TypeError):
            design = {}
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

        for key, props in design.get("cells", {}).items():
            try:
                row_index, col_index = [int(x) for x in key.split(":")]
                if row_index >= self.table.rowCount() or col_index >= self.day_count.value():
                    continue
                target = self.table.item(row_index, col_index + 1)
                if target is None:
                    continue
                font = QFont()
                if props.get("font"):
                    font.fromString(props["font"])
                target.setFont(font)
                target.setForeground(QColor(props.get("fg", "#172B43")))
                if props.get("bg"):
                    target.setBackground(QColor(props["bg"]))
                target.setTextAlignment(int(props.get("align", int(Qt.AlignCenter))))
            except (ValueError, TypeError):
                continue

        QMessageBox.information(self, "بارگذاری جدول", "جدول «%s» در صفحه‌ساز PDF بارگذاری شد." % record[1])

    def _border_mode_changed(self, index):
        is_art = index == 1
        self.border_combo.setVisible(not is_art)
        self.art_combo.setVisible(is_art)
        self.update_border_preview()

    def update_border_preview(self):
        self.border_preview.setAlignment(Qt.AlignCenter)
        if self.border_mode_combo.currentIndex() == 1:
            data = self.art_combo.currentData() or ("flowersDaisies", "✿")
            xml_value, glyph = data
            self.border_preview.setText((glyph + "  ") * 4 + "\n" +
                                        "      " + self.title_edit.text()[:12] + "      " +
                                        "\n" + ("  " + glyph) * 4)
            self.border_preview.setStyleSheet(
                "QLabel#borderPreview { background:#FFFFFF; color:#9A6B2F; "
                "font-family:Tahoma; font-size:13px; font-weight:bold; "
                "border:1px solid #B58A45; padding:4px; }")
        else:
            style = BORDER_STYLES[self.border_combo.currentIndex()]
            self.border_preview.setText("پیش‌نمایش قاب خطی")
            self.border_preview.setStyleSheet(
                "QLabel#borderPreview { background:#FFFFFF; color:#202020; "
                "font-family:Tahoma; font-size:11px; border:%dpx %s %s; }" %
                (style[3], style[1], style[2]))

    def _apply_word_art_border(self, document):
        if self.border_mode_combo.currentIndex() != 1:
            return
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        section = document.sections[0]
        sect_pr = section._sectPr
        existing = sect_pr.find(qn("w:pgBorders"))
        if existing is not None:
            sect_pr.remove(existing)
        borders = OxmlElement("w:pgBorders")
        borders.set(qn("w:offsetFrom"), "page")
        borders.set(qn("w:display"), "allPages")
        xml_value, glyph = self.art_combo.currentData()
        for side in ("top", "left", "bottom", "right"):
            edge = OxmlElement("w:" + side)
            edge.set(qn("w:val"), xml_value)
            edge.set(qn("w:sz"), "18")
            edge.set(qn("w:space"), "18")
            edge.set(qn("w:color"), "auto")
            borders.append(edge)
        sect_pr.insert_element_before(
            borders, "w:cols", "w:formProt", "w:vAlign", "w:noEndnote",
            "w:titlePg", "w:textDirection", "w:bidi", "w:rtlGutter",
            "w:docGrid", "w:printerSettings", "w:sectPrChange")

    def _export_art_pdf_with_word(self, output_path):
        import tempfile
        import pythoncom
        import win32com.client
        temp_handle = tempfile.NamedTemporaryFile(suffix=".docx", delete=False)
        temp_docx = temp_handle.name
        temp_handle.close()
        word = None
        doc = None
        pythoncom.CoInitialize()
        try:
            self._build_docx(temp_docx)
            word = win32com.client.DispatchEx("Word.Application")
            word.Visible = False
            word.DisplayAlerts = 0
            doc = word.Documents.Open(os.path.abspath(temp_docx), ReadOnly=True,
                                      AddToRecentFiles=False)
            doc.ExportAsFixedFormat(os.path.abspath(output_path), 17)
        finally:
            if doc is not None:
                try:
                    doc.Close(False)
                except Exception:
                    pass
            if word is not None:
                try:
                    word.Quit()
                except Exception:
                    pass
            try:
                os.unlink(temp_docx)
            except OSError:
                pass
            pythoncom.CoUninitialize()

    def _html_document(self):
        style = BORDER_STYLES[self.border_combo.currentIndex()]
        outer_style, outer_color, width, inner_style, inner_color = (
            style[1], style[2], style[3], style[4], style[5])
        days = self.day_names()
        column_count = len(days)
        base_font = 8 if column_count <= 7 else (7 if column_count <= 10 else 6)
        headers = ["ساعت"] + days
        col_widths = [15.0] + [85.0 / max(1, column_count)] * column_count
        header_cells = []
        for index, name in enumerate(headers):
            safe_name = _safe(name).replace("<br>", " ")
            header_cells.append(
                '<th width="%0.2f%%" align="center" valign="middle" '
                'style="width:%0.2f%%;border:1px solid #000000;white-space:nowrap;">%s</th>' %
                (col_widths[index], col_widths[index], safe_name))

        body_rows = []
        for row in range(self.table.rowCount()):
            cells = []
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                raw = item.text().replace("\n", " ").strip() if item is not None else ""
                value = _safe(raw) if raw else "&nbsp;"
                available = max(5, int(42 / max(1, column_count)))
                cell_font = max(5, min(base_font, int(base_font * available / max(available, len(raw)))))
                cell_width = col_widths[col] if col < len(col_widths) else col_widths[-1]
                font = item.font() if item is not None else QFont("Tahoma", cell_font)
                if font.pointSize() > 0:
                    cell_font = max(5, min(cell_font, font.pointSize()))
                fg = item.foreground().color().name() if item is not None else "#172B43"
                bg = (item.background().color().name()
                      if item is not None and item.background().style() != Qt.NoBrush else "#FFFFFF")
                weight = "bold" if font.bold() else "normal"
                align = "center"
                if item is not None and item.textAlignment() & Qt.AlignRight:
                    align = "right"
                elif item is not None and item.textAlignment() & Qt.AlignLeft:
                    align = "left"
                cells.append(
                    '<td width="%0.2f%%" align="%s" valign="middle" nowrap="nowrap" '
                    'style="width:%0.2f%%;border:1px solid #000000;padding:4px 2px;'
                    'background:%s;color:%s;font-family:%s;font-weight:%s;'
                    'text-align:%s;vertical-align:middle;white-space:nowrap;font-size:%dpt;">%s</td>' %
                    (cell_width, align, cell_width, bg, fg, _safe(font.family()), weight,
                     align, cell_font, value))
            body_rows.append("<tr>%s</tr>" % "".join(cells))

        title = _safe(self.title_edit.text().strip() or "برنامه‌ریزی هفتگی")
        quote = _safe(self.quote_edit.text().strip())
        footer = _safe(self.footer_edit.text().strip())
        inner_width = max(1, width // 3)

        html_text = """
        <html dir="rtl"><head><meta charset="utf-8">
        <style>
          html, body { direction:rtl; text-align:right; font-family:Tahoma; color:#172B43; }
          table { border-collapse:collapse; direction:rtl; }
          .page { width:100%%; border:%dpx %s %s; padding:9px; }
          .inner-frame { border:%dpx %s %s; padding:9px; }
          .header { width:100%%; border:0; direction:rtl; }
          .header td { text-align:center; border:0; }
          .title { font-size:17pt; font-weight:bold; color:#173653; padding:6px 3px; }
          .quote { font-size:9pt; color:#795F2E; padding:4px 3px 8px 3px; }
          .plan { width:100%%; table-layout:fixed; direction:rtl; margin-top:8px;
                  border-collapse:collapse; border:1px solid #000000; }
          .plan th { background:#173653; color:#FFFFFF; font-weight:bold; padding:5px 2px;
                     border:1px solid #000000; white-space:nowrap; text-align:center; }
          .plan td { border:1px solid #000000; padding:4px 2px; text-align:center;
                     vertical-align:middle; white-space:nowrap; }
          .footer { margin-top:8px; padding-top:5px; border-top:1px solid #000000;
                    text-align:center; color:#795F2E; font-size:8pt; }
        </style></head>
        <body dir="rtl" style="direction:rtl;text-align:right;">
          <div class="page">
            <div class="inner-frame">
              <table class="header" dir="rtl">
                <tr><td class="title">%s</td></tr>
                <tr><td class="quote">%s</td></tr>
              </table>
              <table class="plan" dir="rtl" border="1" bordercolor="#000000" cellspacing="0" cellpadding="3">
                <tr>%s</tr>
                %s
              </table>
              <div class="footer">%s</div>
            </div>
          </div>
        </body></html>
        """ % (width, outer_style, outer_color, inner_width, inner_style, inner_color,
               title, quote, "".join(header_cells), "".join(body_rows), footer)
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
        preview_html = self._html_document()
        if self.border_mode_combo.currentIndex() == 1:
            data = self.art_combo.currentData() or ("flowersDaisies", "✿")
            xml_value, glyph = data
            art_line = (glyph + "  ") * 28
            preview_html = preview_html.replace(
                ".page { width:100%%; border:%dpx %s %s; padding:9px; }" %
                (BORDER_STYLES[self.border_combo.currentIndex()][3],
                 BORDER_STYLES[self.border_combo.currentIndex()][1],
                 BORDER_STYLES[self.border_combo.currentIndex()][2]),
                ".page { width:100%%; border:0; padding:9px; }")
            preview_html = preview_html.replace(
                '<div class="inner-frame">',
                '<div class="inner-frame" style="border:0;">'
                '<div style="text-align:center;color:#9A6B2F;font-size:12pt;">%s</div>' % art_line)
            preview_html = preview_html.replace(
                '</div>\n          </div>\n        </body></html>',
                '<div style="text-align:center;color:#9A6B2F;font-size:12pt;">%s</div>'
                '</div>\n          </div>\n        </body></html>' % art_line)
            note = QLabel("این پیش‌نمایش، نمونه نمادین طرح است؛ قاب نهایی PDF و Word با طرح واقعی گالری Art در Microsoft Word ساخته می‌شود.")
            note.setWordWrap(True)
            note.setStyleSheet("color:#795F2E;padding:4px;")
            layout.addWidget(note)
        browser.setHtml(preview_html)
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

    def _build_docx(self, path):
        from docx import Document
        from docx.shared import Mm, Pt, RGBColor
        from docx.enum.section import WD_ORIENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        document = Document()
        section = document.sections[0]
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width, section.page_height = section.page_height, section.page_width
        section.top_margin = Mm(12)
        section.bottom_margin = Mm(12)
        section.left_margin = Mm(12)
        section.right_margin = Mm(12)

        def rtl(paragraph):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph._p.get_or_add_pPr().append(OxmlElement("w:bidi"))

        def borders(cell):
            tc_pr = cell._tc.get_or_add_tcPr()
            edges = OxmlElement("w:tcBorders")
            for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
                tag = OxmlElement("w:" + edge)
                tag.set(qn("w:val"), "single")
                tag.set(qn("w:sz"), "8")
                tag.set(qn("w:color"), "000000")
                edges.append(tag)
            tc_pr.append(edges)

        heading = document.add_paragraph()
        rtl(heading)
        run = heading.add_run(self.title_edit.text().strip() or "برنامه‌ریزی هفتگی")
        run.bold = True
        run.font.name = "Tahoma"
        run.font.size = Pt(17)
        if self.quote_edit.text().strip():
            quote = document.add_paragraph()
            rtl(quote)
            quote.add_run(self.quote_edit.text().strip()).font.name = "Tahoma"

        headers = ["ساعت"] + self.day_names()
        table = document.add_table(rows=1, cols=self.table.columnCount())
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        for col, label in enumerate(headers[:self.table.columnCount()]):
            cell = table.rows[0].cells[col]
            cell.text = label
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"), "173653")
            cell._tc.get_or_add_tcPr().append(shade)
            borders(cell)
            for paragraph in cell.paragraphs:
                rtl(paragraph)
                for run in paragraph.runs:
                    run.bold = True
                    run.font.name = "Tahoma"
                    run.font.size = Pt(8)
                    run.font.color.rgb = RGBColor(255, 255, 255)

        for row in range(self.table.rowCount()):
            cells = table.add_row().cells
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                cells[col].text = item.text().replace("\n", " ") if item else ""
                cells[col].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                borders(cells[col])
                for paragraph in cells[col].paragraphs:
                    rtl(paragraph)
                    for run in paragraph.runs:
                        run.font.name = "Tahoma"
                        run.font.size = Pt(8)
                        if item is not None:
                            cell_font = item.font()
                            run.bold = cell_font.bold()
                            if cell_font.pointSize() > 0:
                                run.font.size = Pt(max(5, min(12, cell_font.pointSize())))
                            text_color = item.foreground().color()
                            if text_color.isValid():
                                run.font.color.rgb = RGBColor(text_color.red(), text_color.green(), text_color.blue())
                if item is not None and item.background().style() != Qt.NoBrush:
                    fill = item.background().color()
                    shade = OxmlElement("w:shd")
                    shade.set(qn("w:fill"), fill.name().replace("#", "").upper())
                    cells[col]._tc.get_or_add_tcPr().append(shade)

        if self.footer_edit.text().strip():
            footer = document.add_paragraph()
            rtl(footer)
            footer.add_run(self.footer_edit.text().strip()).font.name = "Tahoma"
        self._apply_word_art_border(document)
        document.save(path)

    def export_word(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره جدول قابل ویرایش Word",
            "MyPlanner_WeeklyPlan.docx", "Word Document (*.docx)")
        if not path:
            return
        if not path.lower().endswith(".docx"):
            path += ".docx"
        try:
            self._build_docx(path)
        except Exception as exc:
            QMessageBox.critical(self, "خروجی Word", "ساخت فایل Word انجام نشد:\n%s" % exc)
            return
        QMessageBox.information(self, "خروجی Word", "فایل Word قابل ویرایش ذخیره شد:\n" + path)

    def export_pdf(self):
        default_name = "MyPlanner_WeeklyPlan.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره برگه برنامه‌ریزی", default_name, "PDF files (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"

        if self.border_mode_combo.currentIndex() == 1:
            try:
                if os.name != "nt":
                    raise RuntimeError("برای خروجی PDF با حاشیه Art، اجرای Microsoft Word در ویندوز لازم است.")
                self._export_art_pdf_with_word(path)
            except Exception as exc:
                QMessageBox.critical(
                    self, "خروجی PDF هنری",
                    "اعمال حاشیه هنری Word انجام نشد. مطمئن شو Microsoft Word روی همین ویندوز نصب و فعال است.\n\n%s" % exc)
                return
            QMessageBox.information(self, "خروجی PDF", "فایل PDF با حاشیه هنری Word ذخیره شد:\n" + path)
            return

        document = QTextDocument()
        document.setDefaultFont(QFont("Tahoma", 8))
        document.setDocumentMargin(0)
        text_option = QTextOption(Qt.AlignRight)
        text_option.setTextDirection(Qt.RightToLeft)
        document.setDefaultTextOption(text_option)
        document.setHtml(self._html_document())

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setPaperSize(QPrinter.A4)
        printer.setOrientation(QPrinter.Landscape)
        printer.setPageMargins(10, 10, 10, 10, QPrinter.Millimeter)
        printer.setOutputFileName(path)
        document.print_(printer)
        QMessageBox.information(self, "خروجی PDF", "برگه برنامه‌ریزی ذخیره شد:\n" + path)
