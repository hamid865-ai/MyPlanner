# -*- coding: utf-8 -*-
"""Headless smoke test for the dashboard and PDF page designer."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication, QWidget, QHBoxLayout
from PyQt5.QtWidgets import QBoxLayout

from main import Dashboard
from pdf_designer import PdfPageDesignerDialog, BORDER_STYLES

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

dialog = PdfPageDesignerDialog(parent=window)
assert len(BORDER_STYLES) >= 20, "expected at least 20 PDF border designs"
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

dialog.close()
window.close()
app.quit()
print("Smoke test passed: clean dashboard, right navigation, straight PDF frames, RTL single-line cells, and black table gridlines.")
