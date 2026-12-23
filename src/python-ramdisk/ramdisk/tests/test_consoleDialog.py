import sys
from pathlib import Path
import unittest

from PySide6.QtWidgets import QApplication, QMainWindow, QPushButton
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence

# Get the parent directory of the current file
parent_dir = Path(__file__).resolve().parent.parent
# Add the parent directory to sys.path
sys.path.append(str(parent_dir))

# Assuming consoleDialog is in a subdirectory named 'ui'
from ui.consoleDialog import ConsoleDialog

class TestConsoleDialog(unittest.TestCase):
    def setUp(self):
        # FIX: Use the already running application instance instead of creating a new one.
        app = QApplication.instance()
        if app:
            self.app = app
        else:
            # Fallback for standalone runs where no instance exists yet.
            self.app = QApplication(sys.argv)

        self.dialog = ConsoleDialog()

    def tearDown(self):
        # Safely delete the dialog created for this test.
        if hasattr(self, 'dialog'):
            self.dialog.deleteLater()
            del self.dialog
    '''
    @classmethod
    def setUpClass(cls):
        # Initialize the QApplication
        cls.app = QApplication(sys.argv)
        cls.dialog = ConsoleDialog()
        # cls.dialog.show()

        # Ensure the dialog is fully initialized
        QApplication.processEvents()

    @classmethod
    def tearDownClass(cls):
        # Clean up
        cls.dialog.close()
        cls.app.quit()

    # commenting out for testing pipeline compatibility
    #def test_open_dialog(self):
    #    # Check if the dialog is open
    #    self.assertTrue(self.dialog.isVisible())
    '''
    def test_append_html(self):
        # Append HTML to the console
        html = "Hello, World!"
        self.dialog.append_html(html)
        text = self.dialog.console.toPlainText()
        self.assertIn(html, text)

    def test_clear_console(self):
        # Append some text
        self.dialog.append_html("<p>Some text to clear</p>")

        # Clear the console
        self.dialog.console.clear_console()
        text = self.dialog.console.toPlainText()
        self.assertEqual(text.strip(), "")

    def test_zoom_in(self):
        # Initial font size
        initial_font_size = self.dialog.console.font().pointSize()

        # Zoom in
        zoom_in_button = self.dialog.findChild(QPushButton, "btn_zoom_in")
        if zoom_in_button is None:
            print("Zoom in button not found")
        else:
            QTest.mouseClick(zoom_in_button, Qt.LeftButton)
            current_font_size = self.dialog.console.font().pointSize()
            self.assertEqual(current_font_size, initial_font_size + 1)

    def test_zoom_out(self):
        # Initial font size
        initial_font_size = self.dialog.console.font().pointSize()

        # Zoom out
        zoom_out_button = self.dialog.findChild(QPushButton, "btn_zoom_out")
        if zoom_out_button is None:
            print("Zoom out button not found")
        else:
            QTest.mouseClick(zoom_out_button, Qt.LeftButton)
            current_font_size = self.dialog.console.font().pointSize()
            self.assertLess(current_font_size, initial_font_size)

    def test_reset_zoom(self):
        # Initial font size
        initial_font_size = self.dialog.console.font().pointSize()

        # Zoom in
        zoom_in_button = self.dialog.findChild(QPushButton, "btn_zoom_in")
        if zoom_in_button is None:
            print("Zoom in button not found")
        else:
            QTest.mouseClick(zoom_in_button, Qt.LeftButton)

        # Reset zoom
        reset_zoom_button = self.dialog.findChild(QPushButton, "btn_reset")
        if reset_zoom_button is None:
            print("Reset zoom button not found")
        else:
            QTest.mouseClick(reset_zoom_button, Qt.LeftButton)
            current_font_size = self.dialog.console.font().pointSize()
            self.assertEqual(current_font_size, initial_font_size)

if __name__ == "__main__":
    import unittest

