import sys
import unittest
from pathlib import Path

from PySide6.QtWidgets import QTableWidget, QTableWidgetItem
from PySide6.QtGui import QColor

# Get the parent directory of the current file and add it to sys.path
parent_dir = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(parent_dir))

# Replace 'main_file' with the name of the python file containing these classes
from ramdisk.ui.main import _CreateRamdisk

# The QApplication instance must be created before any UI widgets are instantiated
app = sys.executable() if sys.platform == 'win32' else None
from PySide6.QtWidgets import QApplication
QApplication.setApplicationName("RamDisk")
app = QApplication.instance() or QApplication(sys.argv)

class TestRamDiskUI(unittest.TestCase):
    def setUp(self):
        """Setup the widget to be tested before each test method."""
        self.widget = _CreateRamdisk()
        self.ui = self.widget.ui

    def test_add_row_updates_table(self):
        """Verify add_row inserts a new row with the correct device and mount point."""
        initial_count = self.ui.tableWidget.rowCount()
        self.widget.add_row("dev1", "/mnt/ramdisk")
        
        self.assertEqual(self.ui.tableWidget.rowCount(), initial_count + 1)
        self.assertEqual(self.ui.tableWidget.item(initial_count, 0).text(), "dev1")
        self.assertEqual(self.ui.tableWidget.item(initial_count, 1).text(), "/mnt/ramdisk")

    def test_alternating_row_colors(self):
        """Validate the even/odd row background coloring logic in add_row."""
        # Add two rows: even (0) should be light gray, odd (1) should be white
        self.widget.add_row("dev1", "/mnt/ramdisk")
        self.widget.add_row("dev2", "/mnt/ramdisk")
        
        expected_even = QColor("#f0f0f0")  # Light gray
        expected_odd = QColor("#ffffff")  # White

        # Check Row 0
        actual_even = self.ui.tableWidget.item(0, 0).background().color()
        self.assertEqual(actual_even, expected_even)

        # Check Row 1
        actual_odd = self.ui.tableWidget.item(1, 0).background().color()
        self.assertEqual(actual_odd, expected_odd)

    def test_add_multiple_rows_maintains_order(self):
        """Verify that sequentially adding rows appends them in the correct order."""
        data = [
            ("devA", "/mnt/devA"),
            ("devB", "/mnt/devB"),
            ("devC", "/mnt/devC"),
        ]
        for device, mnt in data:
            self.widget.add_row(device, mnt)

        for i, (expected_dev, expected_mnt) in enumerate(data):
            self.assertEqual(self.ui.tableWidget.item(i, 0).text(), expected_dev)
            self.assertEqual(self.ui.tableWidget.item(i, 1).text(), expected_mnt)

    def test_add_row_with_empty_strings(self):
        """Verify the function still inserts a row even when strings are empty."""
        initial_count = self.ui.tableWidget.rowCount()
        self.widget.add_row("", "")
    
        self.assertEqual(self.ui.tableWidget.rowCount(), initial_count + 1)
        self.assertEqual(self.ui.tableWidget.item(initial_count, 0).text(), "")
        self.assertEqual(self.ui.tableWidget.item(initial_count, 1).text(), "")

    def test_alternating_colors_progression(self):
        """
        Deep verify the row_position % 2 coloring logic in Citation 1.
        Expected: Row 0 (even)->#f0f0f0, Row 1 (odd)->#ffffff, Row 2 (even)->#f0f0f0
        """
        self.widget.add_row("d1", "m1")
        self.widget.add_row("d2", "m2")
        self.widget.add_row("d3", "m3")

        colors = [
            QColor("#f0f0f0"),  # Even
            QColor("#ffffff"),  # Odd
            QColor("#f0f0f0"),  # Even
        ]

        for i in range(3):
            actual = self.ui.tableWidget.item(i, 0).background().color()
            self.assertEqual(actual, colors[i], f"Row {i} had wrong color")

