# SPDX-License-Identifier: MIT
"""Read UTF-8 text reports and inspect JSON without a web browser."""
import json
from pathlib import Path

from PySide6.QtGui import QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)


class ReportViewer(QMainWindow):
    MAX_FILE_BYTES = 32 * 1024 * 1024

    def __init__(self, filename=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle('GPU Report Viewer')
        self.resize(760, 540)
        area = self.screen().availableGeometry()
        self.resize(min(self.width(), area.width() - 32), min(self.height(), area.height() - 48))
        content = QWidget()
        self.setCentralWidget(content)
        layout = QVBoxLayout(content)

        actions = QHBoxLayout()
        open_button = QPushButton('Open…')
        open_button.clicked.connect(self.open_file)
        actions.addWidget(open_button)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Find in report')
        self.search.returnPressed.connect(self.find_next)
        actions.addWidget(self.search, 1)
        next_button = QPushButton('Find next')
        next_button.clicked.connect(self.find_next)
        actions.addWidget(next_button)
        layout.addLayout(actions)

        self.status = QLabel('Open a TXT or JSON report.')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        layout.addWidget(self.text, 1)
        self.shortcuts = [
            QShortcut(QKeySequence.StandardKey.Open, self, self.open_file),
            QShortcut(QKeySequence.StandardKey.Find, self, self.search.setFocus),
            QShortcut(QKeySequence.StandardKey.FindNext, self, self.find_next),
        ]
        if filename:
            self.load(filename)

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, 'Open report', '', 'Reports (*.txt *.json *.log);;All files (*)'
        )
        if path:
            self.load(path)

    def load(self, filename):
        path = Path(filename)
        try:
            with path.open('rb') as stream:
                raw = stream.read(self.MAX_FILE_BYTES + 1)
            if len(raw) > self.MAX_FILE_BYTES:
                raise ValueError('The report exceeds the 32 MiB viewer limit.')
            source = raw.decode('utf-8-sig')
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, 'Could not open report', str(exc))
            return

        status = path.name
        if path.suffix.casefold() == '.json':
            try:
                json.loads(source, parse_int=str, parse_float=str)
                status += ' · JSON'
            except json.JSONDecodeError as exc:
                status += f' · Invalid JSON at line {exc.lineno}, column {exc.colno}; showing source'
            except RecursionError:
                status += ' · JSON nesting exceeds the validation limit; showing source'
        self.status.setText(status)
        self.setWindowTitle(f'{path.name} — GPU Report Viewer')
        self.text.setPlainText(source)

    def find_next(self):
        query = self.search.text()
        if not query:
            return
        if self.text.find(query):
            self.statusBar().clearMessage()
            return
        cursor = self.text.textCursor()
        self.text.moveCursor(QTextCursor.MoveOperation.Start)
        if self.text.find(query):
            self.statusBar().clearMessage()
        else:
            self.text.setTextCursor(cursor)
            self.statusBar().showMessage('No matches found.')
