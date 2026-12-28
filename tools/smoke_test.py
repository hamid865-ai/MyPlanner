# -*- coding: utf-8 -*-
"""Headless smoke test for the dashboard and PDF page designer."""
import os
import sys
import sqlite3
import tempfile
import zipfile
from unittest.mock import patch
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication, QWidget, QHBoxLayout, QPushButton
from PyQt5.QtWidgets import QBoxLayout

from main import Dashboard
from planner_forms import PlannerTableDialog, SettingsDialog
from pdf_designer import PdfPageDesignerDialog, BORDER_STYLES, ART_BORDER_STYLES
from table_visual_editor import VisualTableEditorDialog
from voice_reminders import ensure_reminder_table, due_voice_reminders
from word_editor import WordDocumentEditorDialog

app = QApplication([])
window = Dashboard()

content = window.findChild(QWidget, "contentArea")
nav = window.findChild(QWidget, "navPanel")
body = window.findChild(QHBoxLayout, "bodyLayout")
assert content is not None, "contentArea missing"
assert nav is not None, "navPanel missing"
assert body is not None, "bodyLayout missing"
assert body.direction() == QBoxLayout.RightToLeft, "dashboard body is not RTL"
assert body.itemAt(0).widget() is not None and body.itemAt(0).widget().objectName() == "navPanel", "navigation rail is not the first RTL item"
assert "border-image" not in content.styleSheet(), "dashboard wallpaper should be removed"
voice_button = window.findChild(type(window.voice_reminder_button), "voiceReminderButton")
assert window.voice_reminder_button is not None, "voice reminder navigation button missing"
assert window.voice_reminder_button.text().find("یادآور صوتی") >= 0, "voice reminder label missing"
assert window.findChild(QPushButton, "visualTableEditorButton") is None, "visual table editor menu should be removed"
assert window.findChild(QPushButton, "wordEditorButton") is None, "Word editor menu should be removed"
assert window.current_theme == "روشن", "light theme should remain the default"
window._apply_theme("سبز و طلایی")
assert window.theme_palette["nav"] == "#29483D", "green-gold theme palette missing"
window._apply_theme("قرمز و طلایی")
assert window.theme_palette["nav"] == "#603840", "soft red-gold theme palette missing"
window._apply_theme("روشن")
settings_dialog = SettingsDialog(window, "روشن")
assert [settings_dialog.theme.itemText(i) for i in range(settings_dialog.theme.count())] == [
    "روشن", "سبز و طلایی", "قرمز و طلایی"], "theme choices missing from settings"
settings_dialog.close()

# Double-click header editing updates both the visible table and saved header editor.
with tempfile.TemporaryDirectory() as temp_dir:
    table_dialog = PlannerTableDialog(os.path.join(temp_dir, "headers.db"), window)
    with patch("PyQt5.QtWidgets.QInputDialog.getText", return_value=("جمعه ویژه", True)):
        table_dialog.edit_horizontal_header(6)
    assert table_dialog.table.horizontalHeaderItem(6).text() == "جمعه ویژه", "column header edit failed"
    assert "جمعه ویژه" in table_dialog.horizontal_edit.toPlainText(), "column header edit was not synced"
    with patch("PyQt5.QtWidgets.QInputDialog.getText", return_value=("ساعت دلخواه", True)):
        table_dialog.edit_vertical_header(0)
    assert table_dialog.table.verticalHeaderItem(0).text() == "ساعت دلخواه", "row header edit failed"
    assert "ساعت دلخواه" in table_dialog.vertical_edit.toPlainText(), "row header edit was not synced"
    table_dialog.close()

# Verify persistent reminder storage and once-per-day firing without waiting for real time.
with tempfile.TemporaryDirectory() as temp_dir:
    test_db = os.path.join(temp_dir, "reminders.db")
    audio_file = os.path.join(temp_dir, "sample.wav")
    with open(audio_file, "wb") as audio:
        audio.write(b"RIFF-test-audio")
    ensure_reminder_table(test_db)
    con = sqlite3.connect(test_db)
    con.execute(
        "INSERT INTO voice_reminders(title,reminder_time,repeat_rule,audio_path) VALUES(?,?,?,?)",
        ("smoke", "08:30", "*", audio_file))
    con.commit()
    con.close()
    due_time = datetime(2026, 12, 26, 8, 30, 0)
    assert len(due_voice_reminders(test_db, due_time)) == 1, "voice reminder did not fire at its selected time"
    assert len(due_voice_reminders(test_db, due_time)) == 0, "voice reminder fired more than once in one day"

with tempfile.TemporaryDirectory() as temp_dir:
    visual_db = os.path.join(temp_dir, "visual-editor.db")
    visual = VisualTableEditorDialog(visual_db, window)
    assert visual.table.rowCount() == 6, "visual editor default rows missing"
    assert visual.table.columnCount() == 7, "visual editor default columns missing"
    assert visual.table.horizontalHeader().sectionsMovable(), "column drag/reorder is disabled"
    assert visual.table.verticalHeader().sectionsMovable(), "row drag/reorder is disabled"
    visual.add_row()
    visual.add_column()
    assert visual.table.rowCount() == 7 and visual.table.columnCount() == 8, "visual editor row/column insertion failed"
    visual.table.item(0, 0).setText("آزمایش پیش‌نمایش")
    visual.update_preview()
    assert "آزمایش پیش‌نمایش" in visual.preview.toHtml(), "visual editor live preview failed"
    visual.close()

# Word editor shell must remain usable in headless CI without launching Word.
word_dialog = WordDocumentEditorDialog(os.path.join(tempfile.gettempdir(), "word-editor-smoke.db"), window)
assert word_dialog.preview is not None, "Word preview host widget missing"
assert word_dialog.minimumWidth() >= 760, "Word editor minimum width missing"
word_dialog.close()

dialog = PdfPageDesignerDialog(parent=window)
assert len(BORDER_STYLES) >= 20, "expected at least 20 PDF border designs"
assert len(ART_BORDER_STYLES) >= 60, "expected a large Word Art border gallery"
assert dialog.table.rowCount() == 8, "default hour rows not initialized"
assert dialog.table.columnCount() == 8, "default day columns not initialized"
html = dialog._html_document()
assert "برنامه‌ریزی هفتگی من" in html, "editable PDF title missing"
assert "ornate" not in html and "❦" not in html, "ornate frames should be removed"
assert dialog.grid_checkbox.isChecked(), "table gridlines should be enabled by default"
assert "#000000" in html and "border=\"1\"" in html, "black table gridlines missing"
assert "dir=\"rtl\"" in html and "white-space:nowrap" in html, "PDF RTL or single-line cell layout missing"
assert "برای رسیدن به هدف‌های بزرگ" in html, "quote header row missing"
assert "<table" in html and "class=\"footer\"" in html, "PDF layout incomplete"
with tempfile.TemporaryDirectory() as temp_dir:
    docx_path = os.path.join(temp_dir, "planner.docx")
    dialog._build_docx(docx_path)
    assert os.path.isfile(docx_path) and os.path.getsize(docx_path) > 1000, "Word export file missing or empty"

    # Verify the selected Word Art border is written as a native page-border
    # value in the DOCX package (without requiring Microsoft Word in CI).
    dialog.border_mode_combo.setCurrentIndex(1)
    dialog.art_combo.setCurrentIndex(0)
    art_docx = os.path.join(temp_dir, "planner-art.docx")
    dialog._build_docx(art_docx)
    with zipfile.ZipFile(art_docx, "r") as package:
        document_xml = package.read("word/document.xml").decode("utf-8")
    assert "<w:pgBorders" in document_xml, "native Word Art page-border element missing"
    assert 'w:val="apples"' in document_xml, "selected Word Art design was not saved"

dialog.close()
window.close()
app.quit()
print("Smoke test passed: dashboard, reminders, PDF line frames, RTL table layout, Word export, and native Word Art page borders.")
