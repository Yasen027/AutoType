import os
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPlainTextEdit

from app.core.engine import TypingEngine


class BracketTest(unittest.TestCase):
    def test_appends_original_brackets_with_or_without_editor_pairing(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        existing = "keep(this)\n"
        source = "if (check(f(1))) {\n    print（2）;\n}\n"
        pairs = {"{": "}", "(": ")", "（": "）"}

        for auto_pair in (True, False):
            with self.subTest(auto_pair=auto_pair):
                editor = QPlainTextEdit(existing)
                editor.moveCursor(QTextCursor.MoveOperation.Start)
                editor.moveCursor(QTextCursor.MoveOperation.EndOfLine, QTextCursor.MoveMode.KeepAnchor)

                def press(key, **kwargs):
                    keys = {"enter": Qt.Key.Key_Return, "delete": Qt.Key.Key_Delete}
                    QTest.keyClick(editor, keys[key])

                def go_to_end(*keys, **kwargs):
                    self.assertEqual(keys, ("ctrl", "end"))
                    QTest.keyClick(editor, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)

                def type_character(char):
                    editor.insertPlainText(char)
                    if auto_pair and char in pairs:
                        editor.insertPlainText(pairs[char])
                        editor.moveCursor(QTextCursor.MoveOperation.Left)

                with (
                    patch("app.core.engine.pyautogui.failSafeCheck"),
                    patch("app.core.engine.pyautogui.press", side_effect=press),
                    patch("app.core.engine.pyautogui.hotkey", side_effect=go_to_end),
                    patch("app.core.engine.type_unicode", side_effect=type_character),
                ):
                    engine = TypingEngine()
                    self.assertTrue(engine.start(source, interval=0, match_brackets=True))
                self.assertEqual(editor.toPlainText(), existing + source)
                self.assertEqual(engine.sent_count, len(source))
