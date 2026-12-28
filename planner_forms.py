# -*- coding: utf-8 -*-
"""Functional planner forms: customizable tables, goals, settings and readable dialogs."""
import json
import sqlite3
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QTextEdit, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QComboBox, QSpinBox, QCheckBox, QDialogButtonBox
)

DIALOG_STYLE = """
QDialog { background:#F4EBD8; color:#172B43; }
QLabel { color:#172B43; background:transparent; }
QLineEdit, QTextEdit, QComboBox, QSpinBox, QTableWidget {
  background:#FFFFFF; color:#172B43; border:1px solid #B99A58;
  border-radius:5px; padding:5px; selection-background-color:#DDB45B;
}
QHeaderView::section { background:#123554; color:#F5EBD4; padding:7px; border:1px solid #DDB45B; }
QPushButton { background:#123554; color:#F5EBD4; border:1px solid #B99A58;
  border-radius:7px; padding:7px 12px; }
QPushButton:hover { background:#DDB45B; color:#091D35; }
"""

def ensure_form_tables(db_path):
    con = sqlite3.connect(db_path)
    con.execute("""CREATE TABLE IF NOT EXISTS planner_tables(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        horizontal_headers TEXT NOT NULL,
        vertical_headers TEXT NOT NULL,
        cell_data TEXT NOT NULL DEFAULT '{}',
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS planner_goals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        note TEXT DEFAULT '',
        target_date TEXT DEFAULT '',
        done INTEGER DEFAULT 0
    )""")
    con.commit()
    con.close()

class PlannerTableDialog(QDialog):
    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.current_table_id = None
        ensure_form_tables(db_path)
        self.setWindowTitle("جدول‌ساز برنامه‌ها")
        self.resize(1000, 680)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(DIALOG_STYLE)
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("عنوان جدول را بنویسید؛ مثلاً برنامه هفتگی")
        top.addWidget(QLabel("عنوان جدول:"))
        top.addWidget(self.title_edit, 1)
        root.addLayout(top)

        headers = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(QLabel("عنوان ستون‌های افقی (هر عنوان در یک خط):"))
        self.horizontal_edit = QTextEdit()
        self.horizontal_edit.setPlainText("شنبه\nیکشنبه\nدوشنبه\nسه‌شنبه\nچهارشنبه\nپنجشنبه\nجمعه")
        self.horizontal_edit.setMaximumHeight(115)
        left.addWidget(self.horizontal_edit)
        right = QVBoxLayout()
        right.addWidget(QLabel("عنوان ردیف‌های عمودی (هر عنوان در یک خط):"))
        self.vertical_edit = QTextEdit()
        self.vertical_edit.setPlainText(
            "۰۸:۰۰ الی ۱۰:۰۰\n"
            "۱۰:۳۰ الی ۱۲:۰۰\n"
            "۱۲:۳۰ الی ۱۴:۰۰\n"
            "۱۴:۰۰ الی ۱۶:۰۰\n"
            "۱۶:۳۰ الی ۱۸:۰۰\n"
            "۱۸:۳۰ الی ۲۰:۰۰\n"
            "۲۰:۳۰ الی ۲۲:۰۰\n"
            "۲۲:۳۰ الی ۰۰:۳۰"
        )
        self.vertical_edit.setMaximumHeight(115)
        right.addWidget(self.vertical_edit)
        self.horizontal_edit.setAlignment(Qt.AlignCenter)
        self.vertical_edit.setAlignment(Qt.AlignCenter)
        headers.addLayout(left)
        headers.addLayout(right)
        root.addLayout(headers)

        actions = QHBoxLayout()
        apply_btn = QPushButton("اعمال عنوان‌ها روی جدول")
        apply_btn.clicked.connect(self.apply_headers)
        load_btn = QPushButton("بارگذاری جدول ذخیره‌شده")
        load_btn.clicked.connect(self.load_table)
        save_btn = QPushButton("ذخیره جدول")
        save_btn.clicked.connect(self.save_table)
        add_row_btn = QPushButton("＋ افزودن سطر")
        add_col_btn = QPushButton("＋ افزودن ستون")
        add_row_btn.clicked.connect(self.add_custom_row)
        add_col_btn.clicked.connect(self.add_custom_column)
        actions.addWidget(add_row_btn)
        actions.addWidget(add_col_btn)
        actions.addWidget(apply_btn)
        actions.addWidget(load_btn)
        actions.addWidget(save_btn)
        root.addLayout(actions)

        self.table = QTableWidget(4, 7)
        self.table.setLayoutDirection(Qt.RightToLeft)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.AllEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().sectionDoubleClicked.connect(self.edit_horizontal_header)
        self.table.verticalHeader().sectionDoubleClicked.connect(self.edit_vertical_header)
        root.addWidget(self.table, 1)
        footer = QHBoxLayout()
        self.status = QLabel("عنوان‌ها را تغییر دهید و روی «اعمال عنوان‌ها» بزنید.")
        footer.addWidget(self.status, 1)
        close_btn = QPushButton("بستن")
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        root.addLayout(footer)
        self.apply_headers()

    def _edit_header_value(self, orientation, section):
        if orientation == "horizontal":
            editor = self.horizontal_edit
            current = self.table.horizontalHeaderItem(section)
            label = "عنوان ستون"
        else:
            editor = self.vertical_edit
            current = self.table.verticalHeaderItem(section)
            label = "عنوان سطر"
        old_text = current.text() if current is not None else ""
        new_text, ok = __import__("PyQt5.QtWidgets", fromlist=["QInputDialog"]).QInputDialog.getText(
            self, "ویرایش عنوان", label + " را وارد کنید:", text=old_text)
        if not ok:
            return
        new_text = new_text.strip()
        if not new_text:
            QMessageBox.warning(self, "عنوان خالی", "عنوان سطر یا ستون نمی‌تواند خالی باشد.")
            return
        lines = editor.toPlainText().splitlines()
        while len(lines) <= section:
            lines.append("")
        lines[section] = new_text
        editor.setPlainText("\n".join(lines))
        self.apply_headers()
        self.status.setText("عنوان %s ویرایش شد." % ("ستون" if orientation == "horizontal" else "سطر"))

    def edit_horizontal_header(self, section):
        self._edit_header_value("horizontal", section)

    def edit_vertical_header(self, section):
        self._edit_header_value("vertical", section)

    def add_custom_row(self):
        lines = self._lines(self.vertical_edit)
        self.vertical_edit.append("سطر " + str(len(lines) + 1))
        self.apply_headers()

    def add_custom_column(self):
        lines = self._lines(self.horizontal_edit)
        self.horizontal_edit.append("ستون " + str(len(lines) + 1))
        self.apply_headers()

    def _lines(self, editor):
        return [line.strip() for line in editor.toPlainText().splitlines() if line.strip()]

    def apply_headers(self):
        cols = self._lines(self.horizontal_edit)
        rows = self._lines(self.vertical_edit)
        if not cols or not rows:
            QMessageBox.warning(self, "عنوان جدول", "حداقل یک عنوان افقی و یک عنوان عمودی وارد کنید.")
            return
        old = {}
        for r in range(self.table.rowCount()):
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                if item:
                    old[(r, c)] = item.text()
        self.table.setRowCount(len(rows))
        self.table.setColumnCount(len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.setVerticalHeaderLabels(rows)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table.verticalHeader().setDefaultAlignment(Qt.AlignCenter)
        # Keep every cell editable and center its text horizontally and vertically.
        for r in range(len(rows)):
            for c in range(len(cols)):
                item = QTableWidgetItem(old.get((r, c), ""))
                item.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
        self.table.verticalHeader().setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
        self.status.setText("%d ستون و %d ردیف آماده است." % (len(cols), len(rows)))

    def save_table(self):
        title = self.title_edit.text().strip()
        cols, rows = self._lines(self.horizontal_edit), self._lines(self.vertical_edit)
        if not title:
            QMessageBox.warning(self, "ذخیره جدول", "برای جدول یک عنوان وارد کنید.")
            return
        if not cols or not rows:
            QMessageBox.warning(self, "ذخیره جدول", "عنوان‌های افقی و عمودی را کامل کنید.")
            return
        data = {}
        for r in range(self.table.rowCount()):
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                if item and item.text():
                    data["%d:%d" % (r, c)] = item.text()
        con = sqlite3.connect(self.db_path)
        values = (title, json.dumps(cols, ensure_ascii=False), json.dumps(rows, ensure_ascii=False), json.dumps(data, ensure_ascii=False))
        if self.current_table_id is None:
            cur = con.execute("INSERT INTO planner_tables(title,horizontal_headers,vertical_headers,cell_data,updated_at) VALUES(?,?,?,?,CURRENT_TIMESTAMP)", values)
            self.current_table_id = cur.lastrowid
        else:
            con.execute("UPDATE planner_tables SET title=?,horizontal_headers=?,vertical_headers=?,cell_data=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                        values + (self.current_table_id,))
        con.commit()
        con.close()
        self.status.setText("جدول «%s» ذخیره شد." % title)
        QMessageBox.information(self, "ذخیره جدول", "جدول با عنوان‌ها و محتوای خانه‌ها ذخیره شد.")

    def load_table(self):
        con = sqlite3.connect(self.db_path)
        records = con.execute("SELECT id,title,horizontal_headers,vertical_headers,cell_data FROM planner_tables ORDER BY updated_at DESC,id DESC").fetchall()
        con.close()
        if not records:
            QMessageBox.information(self, "جدول‌های ذخیره‌شده", "هنوز جدولی ذخیره نشده است.")
            return
        labels = ["%s  (شناسه %s)" % (r[1], r[0]) for r in records]
        selected, ok = __import__("PyQt5.QtWidgets", fromlist=["QInputDialog"]).QInputDialog.getItem(
            self, "بارگذاری جدول", "جدول موردنظر را انتخاب کنید:", labels, 0, False)
        if not ok:
            return
        record = records[labels.index(selected)]
        self.current_table_id = record[0]
        self.title_edit.setText(record[1])
        self.horizontal_edit.setPlainText("\n".join(json.loads(record[2])))
        self.vertical_edit.setPlainText("\n".join(json.loads(record[3])))
        self.apply_headers()
        data = json.loads(record[4] or "{}")
        for key, value in data.items():
            r, c = [int(x) for x in key.split(":")]
            if r < self.table.rowCount() and c < self.table.columnCount():
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
        self.table.verticalHeader().setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
        self.status.setText("جدول «%s» بارگذاری شد." % record[1])

class GoalsDialog(QDialog):
    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        ensure_form_tables(db_path)
        self.setWindowTitle("اهداف و عادت‌ها")
        self.resize(620, 480)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(DIALOG_STYLE)
        root = QVBoxLayout(self)
        form = QFormLayout()
        self.title = QLineEdit()
        self.note = QLineEdit()
        self.date = QLineEdit()
        self.date.setPlaceholderText("مثلاً ۱۴۰۵/۰۱/۳۱")
        form.addRow("عنوان هدف یا عادت:", self.title)
        form.addRow("توضیحات:", self.note)
        form.addRow("مهلت (اختیاری):", self.date)
        root.addLayout(form)
        buttons = QHBoxLayout()
        add = QPushButton("ثبت هدف")
        add.clicked.connect(self.add_goal)
        done = QPushButton("تغییر وضعیت انجام‌شدن")
        done.clicked.connect(self.toggle_goal)
        delete = QPushButton("حذف هدف")
        delete.clicked.connect(self.delete_goal)
        buttons.addWidget(add); buttons.addWidget(done); buttons.addWidget(delete)
        root.addLayout(buttons)
        self.list = QTableWidget(0, 4)
        self.list.setHorizontalHeaderLabels(["شناسه", "هدف / عادت", "مهلت", "انجام‌شده"])
        self.list.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        root.addWidget(self.list, 1)
        self.refresh()

    def refresh(self):
        con = sqlite3.connect(self.db_path)
        rows = con.execute("SELECT id,title,target_date,done FROM planner_goals ORDER BY id DESC").fetchall()
        con.close()
        self.list.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                self.list.setItem(r, c, QTableWidgetItem("بله" if c == 3 and value else "خیر" if c == 3 else str(value)))

    def add_goal(self):
        title = self.title.text().strip()
        if not title:
            QMessageBox.warning(self, "ثبت هدف", "عنوان هدف را وارد کنید.")
            return
        con = sqlite3.connect(self.db_path)
        con.execute("INSERT INTO planner_goals(title,note,target_date) VALUES(?,?,?)",
                    (title, self.note.text().strip(), self.date.text().strip()))
        con.commit(); con.close()
        self.title.clear(); self.note.clear(); self.date.clear()
        self.refresh()

    def _selected_id(self):
        row = self.list.currentRow()
        item = self.list.item(row, 0) if row >= 0 else None
        return int(item.text()) if item else None

    def toggle_goal(self):
        goal_id = self._selected_id()
        if goal_id is None:
            QMessageBox.information(self, "اهداف", "ابتدا یک هدف را انتخاب کنید.")
            return
        con = sqlite3.connect(self.db_path)
        con.execute("UPDATE planner_goals SET done=CASE done WHEN 1 THEN 0 ELSE 1 END WHERE id=?", (goal_id,))
        con.commit(); con.close(); self.refresh()

    def delete_goal(self):
        goal_id = self._selected_id()
        if goal_id is None:
            QMessageBox.information(self, "اهداف", "ابتدا یک هدف را انتخاب کنید.")
            return
        answer = QMessageBox.question(self, "حذف هدف", "هدف انتخاب‌شده حذف شود؟",
                                      QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes:
            con = sqlite3.connect(self.db_path)
            con.execute("DELETE FROM planner_goals WHERE id=?", (goal_id,))
            con.commit(); con.close(); self.refresh()

class SettingsDialog(QDialog):
    def __init__(self, parent=None, current_theme="روشن"):
        super().__init__(parent)
        self.setWindowTitle("تنظیمات برنامه")
        self.setFixedSize(470, 280)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(DIALOG_STYLE)
        root = QVBoxLayout(self)
        form = QFormLayout()
        self.font_size = QSpinBox()
        self.font_size.setRange(9, 20)
        self.font_size.setValue(11)
        self.theme = QComboBox()
        self.theme.addItems(["روشن", "سبز و طلایی", "قرمز و طلایی"])
        self.theme.setCurrentText(current_theme if current_theme in
                                  ["روشن", "سبز و طلایی", "قرمز و طلایی"] else "روشن")
        self.reminders = QCheckBox("نمایش پیام‌های یادآوری")
        self.reminders.setChecked(True)
        form.addRow("اندازه نوشته‌ها:", self.font_size)
        form.addRow("قالب ظاهری:", self.theme)
        form.addRow("", self.reminders)
        root.addLayout(form)
        theme_note = QLabel("قالب انتخاب‌شده پس از تأیید ذخیره می‌شود و در اجرای بعدی نیز فعال خواهد بود.")
        theme_note.setWordWrap(True)
        root.addWidget(theme_note)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject)
        root.addWidget(buttons)
