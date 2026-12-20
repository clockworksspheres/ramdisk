import unittest
import sys
from pathlib import Path
import traceback

from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest

# Get the parent directory of the current file
parent_dir = Path(__file__).resolve().parent.parent
# Add the parent directory to sys.path
sys.path.append(str(parent_dir))

from ui.SimpleConsole import SimpleConsole, ConsoleStream, linkify


class TestSimpleConsole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication([])

    @classmethod
    def tearDownClass(cls):
        # Ensure the QApplication instance is properly destroyed
        if QApplication.instance():
            QApplication.quit()
            QApplication.instance().deleteLater()

    def test_linkify(self):
        text = "Check this link: https://www.python.org"
        expected_html = 'Check this link: <a href="https://www.python.org">https://www.python.org</a>'
        self.assertEqual(linkify(text), expected_html)

    def test_append_html(self):
        simple_console = SimpleConsole()
        simple_console.append_html("Hello, World!")
        self.assertIn("Hello, World!", simple_console.toHtml())

    def test_zoom_in(self):
        simple_console = SimpleConsole()
        initial_font_size = simple_console.font_size
        simple_console.zoom_in()
        self.assertEqual(simple_console.font_size, initial_font_size + 1)

    def test_zoom_out(self):
        simple_console = SimpleConsole()
        initial_font_size = simple_console.font_size
        simple_console.zoom_out()
        self.assertEqual(simple_console.font_size, initial_font_size - 1 if initial_font_size > 6 else initial_font_size)

    def test_clear_console(self):
        simple_console = SimpleConsole()
        simple_console.append_html("Hello, World!")
        simple_console.clear_console()
        self.assertEqual(simple_console.toPlainText(), "")

    def test_console_stream(self):
        simple_console = SimpleConsole()
        stream = ConsoleStream()
        stream.text_emitted.connect(self.assert_emitted)
        self.emitted = False
        stream.write("Test message")
        if not self.emitted:
            print(traceback.format_exc())
        self.assertTrue(self.emitted)

    def assert_emitted(self, html_text, raw_text):
        self.assertEqual(raw_text, "Test message")
        self.emitted = True

if __name__ == "__main__":
    unittest.main()

