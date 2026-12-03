import os
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPlainTextEdit

from app.core.engine import TypingEngine


class IndentationTest(unittest.TestCase):
    def test_preserves_source_indentation_with_or_without_editor_auto_indent(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        source = "if ok:\n    first()\n    second()\n\nlast()\n"

        for auto_indent, match_indentation in ((True, True), (False, True), (False, False)):
            with self.subTest(auto_indent=auto_indent, match_indentation=match_indentation):
                editor = QPlainTextEdit("suffix")

                def press(key, **kwargs):
                    if key == "backspace":
                        QTest.keyClick(editor, Qt.Key.Key_Backspace)
                        return
                    self.assertEqual(key, "enter")
                    cursor = editor.textCursor()
                    cursor.removeSelectedText()
                    before_cursor = cursor.block().text()[:cursor.positionInBlock()]
                    indent = 0
                    if auto_indent:
                        indent = len(before_cursor) - len(before_cursor.lstrip())
                        if before_cursor.endswith(":"):
                            indent += 4
                    cursor.insertText("\n" + " " * indent)
                    editor.setTextCursor(cursor)

                def select_to_line_start(*keys, **kwargs):
                    self.assertEqual(keys, ("shift", "home"))
                    QTest.keyClick(editor, Qt.Key.Key_Home, Qt.KeyboardModifier.ShiftModifier)

                with (
                    patch("app.core.engine.pyautogui.failSafeCheck"),
                    patch("app.core.engine.pyautogui.press", side_effect=press),
                    patch("app.core.engine.pyautogui.hotkey", side_effect=select_to_line_start),
                    patch("app.core.engine.type_unicode", side_effect=editor.insertPlainText),
                ):
                    engine = TypingEngine()
                    self.assertTrue(engine.start(source, interval=0, match_indentation=match_indentation))
                self.assertEqual(editor.toPlainText(), source + "suffix")
                self.assertEqual(engine.sent_count, len(source))


if __name__ == "__main__":
    unittest.main()
